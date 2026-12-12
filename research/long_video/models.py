"""Uzun video taramasında kullanılan üç yöntem.

SlowFast R50 ve X3D-M, CCTV-01 deneyindeki dondurulmuş Kinetics omurgalarıdır.
Ortak yükleyici `research.models.video.backbones` değiştirilmeden kullanılır.
VadCLIP, yazarların yayımladığı ağırlıkla ve eğitilmeden çalışır.
"""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
import torch

from research.evaluation.locks import sha256_bytes
from research.long_video.video import Window, motion_box, motion_boxes


PACKAGE = Path(__file__).resolve().parent
BACKBONES = ("slowfast_r50", "x3d_m")
BACKBONE_FILES = {"slowfast_r50": "SLOWFAST_8x8_R50.pyth", "x3d_m": "X3D_M.pyth"}
VADCLIP_STEP = 16 / 30
VADCLIP = {
    "xd": {
        "file": "vadclip_xd.pth",
        "layers": 1,
        "attn_window": 64,
        "labels": ["normal", "fighting", "shooting", "riot", "abuse", "car accident", "explosion"],
        "violence": ["fighting", "riot", "abuse"],
    },
    "ucf": {
        "file": "vadclip_ucf.pth",
        "layers": 2,
        "attn_window": 8,
        "labels": ["Normal", "Abuse", "Arrest", "Arson", "Assault", "Burglary", "Explosion", "Fighting",
                   "RoadAccidents", "Robbery", "Shooting", "Shoplifting", "Stealing", "Vandalism"],
        "violence": ["Abuse", "Assault", "Fighting"],
    },
}


def pick_device(choice: str = "auto") -> torch.device:
    if choice == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if choice == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA istendi ama bulunamadı.")
    return torch.device(choice)


def local_backbone(model_id: str) -> Path:
    """Ağırlık yoksa durur. Ortak yükleyici aksi hâlde sessizce internetten indirir."""
    path = Path(torch.hub.get_dir()) / "checkpoints" / BACKBONE_FILES[model_id]
    if not path.is_file():
        raise FileNotFoundError(f"Model ağırlığı yok: {path}. Kurulum adımı README_TR.md dosyasındadır. Modül internetten indirmez.")
    return path


def _square(frame: np.ndarray, side: int) -> np.ndarray:
    return cv2.resize(frame, (side, side), interpolation=cv2.INTER_AREA)


class BackboneExtractor:
    """Pencere başına her görünüm için bir özellik vektörü üretir."""

    views = ("full", "roi")

    def __init__(self, model_id: str, device: torch.device, window_s: float, stride_s: float) -> None:
        from research.models.video.backbones import load_slowfast, load_x3d

        if model_id not in BACKBONES:
            raise ValueError(f"Bilinmeyen omurga: {model_id}")
        local_backbone(model_id)
        self.model_id = model_id
        self.device = device
        self.model, self.spec = (load_slowfast if model_id == "slowfast_r50" else load_x3d)(device)
        self.window_s = float(window_s)
        self.stride_s = float(stride_s)
        self.sample_fps = self.spec.frames / self.window_s
        self.batch = 8 if device.type == "cuda" else 1

    def prepare(self, window: Window) -> np.ndarray:
        picks = np.linspace(0, len(window.frames) - 1, self.spec.frames).round().astype(int)
        left, top, right, bottom = motion_box(window.frames)
        side = self.spec.side
        # Aynı kare birden çok kez seçilebilir. Yeniden boyutlandırma bir kez yapılır.
        full = {i: _square(window.frames[i], side) for i in set(picks.tolist())}
        roi = {i: _square(window.frames[i][top:bottom, left:right], side) for i in set(picks.tolist())}
        return np.stack([np.stack([full[i] for i in picks]), np.stack([roi[i] for i in picks])])

    @torch.inference_mode()
    def infer(self, batch: np.ndarray) -> np.ndarray:
        count, views = batch.shape[:2]
        clips = torch.from_numpy(batch.reshape(count * views, *batch.shape[2:])).to(self.device)
        clips = clips.permute(0, 4, 1, 2, 3).float().div_(255.0)
        mean = torch.tensor(self.spec.mean, device=self.device).view(1, 3, 1, 1, 1)
        std = torch.tensor(self.spec.std, device=self.device).view(1, 3, 1, 1, 1)
        clips = (clips - mean) / std
        with torch.autocast(self.device.type, dtype=torch.float16, enabled=self.device.type == "cuda"):
            features = self.model(clips)
        return features.float().cpu().numpy().reshape(count, views, -1)


def _load_vadclip(checkpoint: str, device: torch.device):
    from research.long_video.third_party.vadclip.vadclip_model import CLIPVAD

    settings = VADCLIP[checkpoint]
    path = PACKAGE / "weights" / settings["file"]
    if not path.is_file():
        raise FileNotFoundError(f"VadCLIP ağırlığı yok: {path}. İndirme adresi README_TR.md dosyasındadır.")
    model = CLIPVAD(len(settings["labels"]), 512, 256, 512, 1, settings["layers"], settings["attn_window"], 10, 10, device)
    # weights_only: dosyadan kod çalıştırılmaz.
    model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    return model.to(device).eval()


class VadClipExtractor:
    """VadCLIP'in kullandığı CLIP ViT-B/16 kare özellikleri, 16 karede bir (30 FPS eşdeğeri)."""

    views = ("full", "roi", "center")
    model_id = "vadclip"

    def __init__(self, device: torch.device) -> None:
        self.device = device
        self.visual = _load_vadclip("xd", device).clipmodel.visual
        self.window_s = self.stride_s = VADCLIP_STEP
        self.sample_fps = 8 / VADCLIP_STEP
        self.batch = 32 if device.type == "cuda" else 4

    def prepare(self, window: Window) -> np.ndarray:
        frame = window.frames[len(window.frames) // 2]
        left, top, right, bottom = motion_box(window.frames)
        # Yazarların src/crop.py kuralı: 340x256 ve orta 224 kırpma.
        center = cv2.resize(frame, (340, 256))[16:240, 58:282]
        return np.stack([_square(frame, 224), _square(frame[top:bottom, left:right], 224), center])

    @torch.inference_mode()
    def infer(self, batch: np.ndarray) -> np.ndarray:
        count, views = batch.shape[:2]
        images = torch.from_numpy(batch.reshape(count * views, *batch.shape[2:])).to(self.device)
        images = images.permute(0, 3, 1, 2).float().div_(255.0)
        mean = torch.tensor((0.48145466, 0.4578275, 0.40821073), device=self.device).view(1, 3, 1, 1)
        std = torch.tensor((0.26862954, 0.26130258, 0.27577711), device=self.device).view(1, 3, 1, 1)
        with torch.autocast(self.device.type, dtype=torch.float16, enabled=self.device.type == "cuda"):
            features = self.visual((images - mean) / std)
        return features.float().cpu().numpy().reshape(count, views, -1)


class FusionExtractor:
    """SlowFast R50 ve VideoMAE V2 özelliklerini aynı pencereden tek geçişte çıkarır.

    Vektörün ilk `SLOWFAST_DIM` değeri SlowFast, kalanı VideoMAE özelliğidir.
    """

    views = ("full", "roi", "roi2")
    model_id = "fusion_v2"
    SLOWFAST_DIM = 2304

    def __init__(self, device: torch.device, window_s: float, stride_s: float) -> None:
        from research.long_video import videomae
        from research.models.video.backbones import load_slowfast

        local_backbone("slowfast_r50")
        self.device = device
        self.slowfast, self.spec = load_slowfast(device)
        self.videomae = videomae.load(device)
        self.window_s, self.stride_s = float(window_s), float(stride_s)
        self.sample_fps = self.spec.frames / self.window_s
        self.batch = 4 if device.type == "cuda" else 1

    def prepare(self, window: Window) -> np.ndarray:
        picks = np.linspace(0, len(window.frames) - 1, self.spec.frames).round().astype(int)
        height, width = window.frames[0].shape[:2]
        views = []
        for left, top, right, bottom in [(0, 0, width, height), *motion_boxes(window.frames, 2)]:
            ready = {i: _square(window.frames[i][top:bottom, left:right], self.spec.side) for i in set(picks.tolist())}
            views.append(np.stack([ready[i] for i in picks]))
        return np.stack(views)

    @torch.inference_mode()
    def infer(self, batch: np.ndarray) -> np.ndarray:
        from research.long_video import videomae

        count, views = batch.shape[:2]
        clips = torch.from_numpy(batch.reshape(count * views, *batch.shape[2:])).to(self.device)
        clips = clips.permute(0, 4, 1, 2, 3).float().div_(255.0)

        def normal(x, mean, std):
            return (x - torch.tensor(mean, device=x.device).view(1, 3, 1, 1, 1)) / torch.tensor(std, device=x.device).view(1, 3, 1, 1, 1)

        picks = torch.linspace(0, clips.shape[2] - 1, videomae.FRAMES, device=self.device).round().long()
        part = clips[:, :, picks]
        flat = part.transpose(1, 2).flatten(0, 1)
        flat = torch.nn.functional.interpolate(flat, size=videomae.SIDE, mode="bilinear", antialias=True, align_corners=False)
        part = flat.unflatten(0, (count * views, videomae.FRAMES)).transpose(1, 2)
        with torch.autocast(self.device.type, dtype=torch.float16, enabled=self.device.type == "cuda"):
            slow = self.slowfast(normal(clips, self.spec.mean, self.spec.std))
            mae = self.videomae(normal(part, videomae.MEAN, videomae.STD))
        return torch.cat([slow.float(), mae.float()], dim=1).cpu().numpy().reshape(count, views, -1)


def load_extractor(config: dict, device: torch.device):
    if config["model_id"] == "vadclip":
        return VadClipExtractor(device)
    if config["model_id"] == "fusion_v2":
        return FusionExtractor(device, config["window_s"], config["stride_s"])
    return BackboneExtractor(config["model_id"], device, config["window_s"], config["stride_s"])


class LinearHead:
    """Kısa klip geliştirme kümelerinde öğrenilen lojistik başlık. Pickle değildir."""

    def __init__(self, path: Path) -> None:
        with np.load(path, allow_pickle=False) as data:
            self.mean, self.scale = data["mean"], data["scale"]
            self.coef, self.intercept = data["coef"], float(data["intercept"])
            self.meta = json.loads(str(data["meta"]))

    def __call__(self, features: np.ndarray) -> np.ndarray:
        logits = ((features - self.mean) / self.scale) @ self.coef + self.intercept
        return 1.0 / (1.0 + np.exp(-np.clip(logits, -60, 60)))


class VadClipHead:
    def __init__(self, checkpoint: str, output: str, device: torch.device) -> None:
        from research.long_video.third_party.vadclip.simple_tokenizer import SimpleTokenizer

        self.model = _load_vadclip(checkpoint, device)
        self.device = device
        self.output = output
        settings = VADCLIP[checkpoint]
        self.violence = [settings["labels"].index(name) for name in settings["violence"]]
        coder = SimpleTokenizer()
        self.tokens = torch.zeros(len(settings["labels"]), 77, dtype=torch.long)
        for row, label in enumerate(settings["labels"]):
            ids = [coder.encoder["<|startoftext|>"], *coder.encode(label), coder.encoder["<|endoftext|>"]]
            self.tokens[row, : len(ids)] = torch.tensor(ids)

    @torch.inference_mode()
    def __call__(self, features: np.ndarray) -> np.ndarray:
        scores = []
        for start in range(0, len(features), 256):
            part = features[start : start + 256]
            padded = np.zeros((1, 256, part.shape[1]), dtype=np.float32)
            padded[0, : len(part)] = part
            _, binary, classes = self.model(torch.from_numpy(padded).to(self.device), None, self.tokens, torch.tensor([len(part)]))
            if self.output == "binary":
                value = torch.sigmoid(binary[0, : len(part), 0])
            else:
                value = classes[0, : len(part)].softmax(dim=-1)[:, self.violence].sum(dim=-1)
            scores.append(value.float().cpu().numpy())
        return np.concatenate(scores)


def combine(logits: np.ndarray, valid: np.ndarray, aggregate: str, adapt: float) -> np.ndarray:
    """Görünümleri birleştirir. `adapt`, kameranın tipik skorunun sıfırın üstündeki kısmını düşer."""
    value = logits.max(1) if aggregate == "max" else logits.mean(1)
    value = np.where(valid, value, np.nan).astype(float)
    if adapt and valid.any():
        value = value - adapt * max(0.0, float(np.nanmedian(value)) + 3.0)
    return value


class FusionHead:
    """`train_v2.py` çıktısı. Bütün görünümleri birlikte skorlar, sınıflandırıcı doğrusaldır."""

    def __init__(self, path: Path, aggregate: str, adapt: float) -> None:
        with np.load(path, allow_pickle=False) as data:
            self.mean, self.scale = data["mean"], data["scale"]
            self.coef, self.intercept = data["coef"], float(data["intercept"])
            self.meta = json.loads(str(data["meta"]))
        dim = FusionExtractor.SLOWFAST_DIM
        self.block = {"slowfast": slice(0, dim), "videomae": slice(dim, None), "both": slice(0, None)}[self.meta["block"]]
        self.aggregate, self.adapt = aggregate, float(adapt)

    def score_views(self, features: np.ndarray, valid: np.ndarray) -> np.ndarray:
        logits = ((features[:, :, self.block] - self.mean) / self.scale) @ self.coef + self.intercept
        return 1.0 / (1.0 + np.exp(-np.clip(combine(logits, valid, self.aggregate, self.adapt), -30, 30)))


def load_head(scorer: dict, device: torch.device):
    if scorer["type"] == "fusion":
        return FusionHead(PACKAGE / "heads" / scorer["head"], scorer["aggregate"], scorer["adapt"])
    if scorer["type"] == "vadclip":
        return VadClipHead(scorer["checkpoint"], scorer["output"], device)
    if scorer["type"] == "linear":
        return LinearHead(PACKAGE / "heads" / scorer["head"])
    raise ValueError(f"Bilinmeyen skorlayıcı: {scorer['type']}")


def score_windows(features: np.ndarray, valid: np.ndarray, views: list[str], view: str, head) -> np.ndarray:
    """Seçilen görünümü skorlar. Geçersiz pencere NaN kalır."""
    scores = np.full(len(features), np.nan)
    if not valid.any():
        return scores
    if isinstance(head, FusionHead):
        return head.score_views(features, valid)
    names = ["full", "roi"] if view == "max" else [view]
    stacked = np.stack([head(features[valid][:, views.index(name)]) for name in names])
    scores[valid] = stacked.max(axis=0)
    return scores


def model_fingerprint(config: dict) -> dict:
    """Çıktıya yazılan ağırlık kimliği. Aynı sonucun neyle üretildiği denetlenebilir."""
    scorer = config["scorer"]
    if scorer["type"] == "vadclip":
        path = PACKAGE / "weights" / VADCLIP[scorer["checkpoint"]]["file"]
    else:
        path = PACKAGE / "heads" / scorer["head"]
    return {"model_id": config["model_id"], "head_file": path.name, "head_sha256": sha256_bytes(path)}
