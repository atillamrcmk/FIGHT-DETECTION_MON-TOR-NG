"""fusion_v2 başlığını eğitir ve ayarı "bir alanı dışarıda bırak" yöntemiyle seçer.

Kural, yeni testte skor üretilmeden yazıldı:
1. Her katta bir alan (BEHAVE, CAVIAR, UT-Interaction) ve MEVA kameralarının üçte biri eğitimden çıkar.
   Model yalnızca görmediği alanda puanlanır. Katların tahminleri tek listede birleşir.
2. Ayar, birleşik listede ortalama zamansal AP ile seçilir.
3. `v2_dengeli` eşiği olay F1 (tIoU 0.3) değerini en büyük yapar.
   `v2_tarama` eşiği, önerilen süre kaydın en çok yüzde 20'si iken en çok olaya değen eşiktir.
4. Son başlık seçilen ayarla bütün geliştirme verisinde eğitilir.
Uzun videoda etiket pencereye aittir, görünüme değil. Bu yüzden olaylı pencerede her adımda
en yüksek skorlu görünüm olumlu sayılır (çoklu örnekle öğrenme), normal pencerede üç görünüm de olumsuzdur.
"""

from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np
import torch

from research.long_video import protocol
from research.long_video.data_v2 import clip_rows, development
from research.long_video.events import EventParams, detect, timeline
from research.long_video.extract_v2 import CLIPS, JOBS
from research.long_video.job import load_features, now, read_json, write_json
from research.long_video.metrics import evaluate, temporal_map, tiou
from research.long_video.models import PACKAGE, FusionExtractor, combine

BLOCKS = {"slowfast": slice(0, FusionExtractor.SLOWFAST_DIM), "videomae": slice(FusionExtractor.SLOWFAST_DIM, None), "both": slice(0, None)}
PENALTIES = (1e-4, 1e-3, 1e-2, 1e-1)
SMOOTH = (1.0, 3.0)
AGGREGATE = ("max", "mean")
ADAPT = (0.0, 0.5)
LOGITS = [float(x) for x in np.linspace(-6, 8, 57)]
FOLDS = {"behave": ("behave",), "caviar": ("caviar",), "ut": ("ut_set1", "ut_set2")}
OUT = Path("research/results/LONG-VIDEO/development_v2.json")


def window_labels(data: dict, video: dict) -> np.ndarray:
    """1 olay, 0 normal, -1 kullanılmaz (etiketsiz süre veya olay sınırı)."""
    labels = np.full(len(data["start"]), -1)
    for index, (start, end) in enumerate(zip(data["start"], data["end"])):
        if not data["valid"][index]:
            continue
        cover = sum(max(0.0, min(end, b) - max(start, a)) for a, b in video["references"]) / (end - start)
        if cover >= 0.5:
            labels[index] = 1
        elif cover == 0 and any(a - 1e-6 <= start and end <= b + 1.0 for a, b in video["scored"]):
            labels[index] = 0
    return labels


class Fit:
    """Dengeli ağırlıklı lojistik regresyon. LBFGS, GPU."""

    def __init__(self, x: np.ndarray, y: np.ndarray, source: np.ndarray, block: str, penalty: float, device: torch.device) -> None:
        # x: (pencere, görünüm, boyut)
        part = torch.tensor(x[:, :, BLOCKS[block]], device=device)
        target = torch.tensor(y, device=device).float()
        weight = np.zeros(len(y))
        for label in (0, 1):
            names = np.unique(source[y == label])
            for name in names:
                mask = (y == label) & (source == name)
                # Kare kök: büyük küme baskın olmaz, çok küçük küme de aşırı ağırlık almaz.
                weight[mask] = 1.0 / np.sqrt(mask.sum())
            weight[y == label] /= weight[y == label].sum() * 2
        weight = torch.tensor(weight, device=device).float()
        self.mean = part.mean((0, 1))
        self.scale = part.std((0, 1)).clamp_min(1e-6)
        part = (part - self.mean) / self.scale
        coef = torch.zeros(part.shape[2], device=device, requires_grad=True)
        bias = torch.zeros(1, device=device, requires_grad=True)
        choice = None
        for _step in range(3):
            solver = torch.optim.LBFGS([coef, bias], max_iter=150, history_size=20, line_search_fn="strong_wolfe")

            def closure():
                solver.zero_grad()
                logits = part @ coef + bias
                loss_all = torch.nn.functional.binary_cross_entropy_with_logits(
                    logits, target[:, None].expand_as(logits), reduction="none"
                )
                if choice is None:
                    positive = loss_all[:, :2].mean(1)
                else:
                    positive = loss_all.gather(1, choice[:, None])[:, 0]
                loss = torch.where(target > 0, positive, loss_all.mean(1))
                total = (loss * weight).sum() + penalty * coef.square().sum()
                total.backward()
                return total

            solver.step(closure)
            with torch.no_grad():
                choice = (part @ coef + bias).argmax(1)
        self.coef, self.bias = coef.detach(), bias.detach()
        self.block, self.device = block, device

    @torch.inference_mode()
    def logits(self, features: np.ndarray) -> np.ndarray:
        part = torch.tensor(features[:, :, BLOCKS[self.block]], device=self.device)
        return (((part - self.mean) / self.scale) @ self.coef + self.bias).cpu().numpy()


def to_curve(data: dict, value: np.ndarray, end_s: float) -> np.ndarray:
    """Eğri logit değil olasılık taşır. Eşik ve ürün kodu aynı ölçeği kullanır."""
    score = 1.0 / (1.0 + np.exp(-np.clip(value, -30, 30)))
    return timeline(data["start"], np.minimum(data["end"], end_s), score, 1.0)[1]


def thresholds() -> list[float]:
    return [float(1 / (1 + np.exp(-x))) for x in LOGITS]


def proposals(values: np.ndarray, end_s: float, smooth_s: float) -> list[dict]:
    pool = []
    for enter in thresholds():
        pool += detect(values, 1.0, EventParams(enter=enter, smooth_s=smooth_s), duration_s=end_s)
    pool.sort(key=lambda item: (-item["mean_score"], item["start_s"]))
    kept: list[dict] = []
    for item in pool:
        if all(tiou((item["start_s"], item["end_s"]), (o["start_s"], o["end_s"])) < 0.5 for o in kept):
            kept.append({**item, "score": item["mean_score"]})
    return kept


def load_all(root: Path):
    videos = development(root)
    for video in videos:
        folder = root / JOBS / video["video_id"]
        video["data"] = load_features(folder)
        video["end_s"] = float(read_json(folder / "job.json")["video_end_s"])
        video["labels"] = window_labels(video["data"], video)
        video["source"] = "meva" if video["dataset"].startswith("meva") else "ut" if video["dataset"].startswith("ut_") else video["dataset"]
    cameras = sorted({camera(v) for v in videos if v["source"] == "meva"})
    for video in videos:
        video["fold"] = video["source"] if video["source"] != "meva" else list(FOLDS)[cameras.index(camera(video)) % 3]
    rows = clip_rows(root)
    x = np.stack([np.load(root / CLIPS / f"{row['id']}.npy") for row in rows])
    y = np.array([row["label"] for row in rows])
    return videos, (x, y, np.array([row["dataset"] for row in rows]))


def camera(video: dict) -> str:
    return video.get("camera") or video["video_id"].split(".")[-1]


def stack(videos: list[dict], clips) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    x, y, source = [clips[0]], [clips[1]], [clips[2]]
    for video in videos:
        keep = video["labels"] >= 0
        x.append(video["data"]["features"][keep])
        y.append(video["labels"][keep])
        source.append(np.array([video["source"]] * int(keep.sum())))
    return np.concatenate(x), np.concatenate(y), np.concatenate(source)


def pack(videos: list[dict], predictions: list[list[dict]]) -> list[dict]:
    return [{"references": v["references"], "scored": v["scored"], "predictions": p} for v, p in zip(videos, predictions)]


def save_head(fit: Fit, path: Path, meta: dict) -> None:
    np.savez(
        path,
        mean=fit.mean.cpu().numpy().astype(np.float32),
        scale=fit.scale.cpu().numpy().astype(np.float32),
        coef=fit.coef.cpu().numpy().astype(np.float32),
        intercept=np.float32(fit.bias.item()),
        meta=json.dumps(meta, ensure_ascii=False),
    )


def select(root: Path) -> dict:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    videos, clips = load_all(root)
    hours = sum(b - a for v in videos for a, b in v["scored"]) / 3600
    held: dict[tuple, dict[str, np.ndarray]] = {}
    for fold in FOLDS:
        train = [v for v in videos if v["fold"] != fold]
        x, y, source = stack(train, clips)
        print(fold, x.shape, int(y.sum()), flush=True)
        for block, penalty in itertools.product(BLOCKS, PENALTIES):
            fit = Fit(x, y, source, block, penalty, device)
            store = held.setdefault((block, penalty), {})
            for video in videos:
                if video["fold"] == fold:
                    store[video["video_id"]] = fit.logits(video["data"]["features"])
        del x
    table = []
    for (block, penalty), store in held.items():
        for aggregate, adapt in itertools.product(AGGREGATE, ADAPT):
            curves = [to_curve(v["data"], combine(store[v["video_id"]], v["data"]["valid"], aggregate, adapt), v["end_s"]) for v in videos]
            for smooth_s in SMOOTH:
                ranked = pack(videos, [proposals(c, v["end_s"], smooth_s) for c, v in zip(curves, videos)])
                row = {"block": block, "penalty": penalty, "aggregate": aggregate, "adapt": adapt, "smooth_s": smooth_s}
                table.append({**row, "temporal_map": temporal_map(ranked), "_curves": curves})
        print(block, penalty, max(r["temporal_map"]["mean"] for r in table if (r["block"], r["penalty"]) == (block, penalty)), flush=True)
    best = max(table, key=lambda row: row["temporal_map"]["mean"])
    points = []
    for enter in thresholds():
        found = [detect(c, 1.0, EventParams(enter=enter, smooth_s=best["smooth_s"]), duration_s=v["end_s"]) for c, v in zip(best["_curves"], videos)]
        points.append({"enter": enter, **evaluate(pack(videos, found), 0.3)})
    total = sum(v["end_s"] for v in videos)
    balanced = max(points, key=lambda p: (p["f1"], -p["false_alarms"], p["enter"]))
    inside = [p for p in points if p["suggested_review_s"] <= 0.20 * total]
    scan = max(inside, key=lambda p: (p["any_overlap_recall"], -p["false_alarms"], p["enter"]))
    result = {
        "selected_at": now(),
        "rules": __doc__,
        "videos": len(videos),
        "events": sum(len(v["references"]) for v in videos),
        "scored_hours": hours,
        "best": {k: v for k, v in best.items() if k != "_curves"},
        "dengeli": balanced,
        "tarama": scan,
        "points": points,
        "grid": [{k: v for k, v in row.items() if k != "_curves"} for row in table],
    }
    write_json(root / OUT, result)
    x, y, source = stack(videos, clips)
    fit = Fit(x, y, source, best["block"], best["penalty"], device)
    save_head(fit, PACKAGE / "heads" / "fusion_v2.npz", {"block": best["block"], "penalty": best["penalty"], "windows": int(len(y)), "violent_windows": int(y.sum()), "trained_on": sorted(set(source.tolist())), "sealed_test_used": False})
    return {k: result[k] for k in ("videos", "events", "scored_hours", "best", "dengeli", "tarama")}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(select(Path.cwd()), ensure_ascii=False, indent=1))
