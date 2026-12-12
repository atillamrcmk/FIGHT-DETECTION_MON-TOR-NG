"""Eğitim kliplerinin ve geliştirme videolarının fusion_v2 özelliklerini çıkarır. Kaldığı yerden sürer."""

from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from research.long_video.data_v2 import clip_rows, development
from research.long_video.job import extract
from research.long_video.models import load_extractor, pick_device
from research.long_video.video import FrameReader, iter_windows

CONFIG = {"model_id": "fusion_v2", "window_s": 2.0, "stride_s": 1.0}
JOBS = Path("research/results/LONG-VIDEO/jobs_v2")
CLIPS = Path("research/datasets/embedding_cache/long_video_v2_clips")


def middle_window(path: str, extractor) -> np.ndarray:
    """Klibin ortasındaki iki saniye. Klip etiketi bütün klip içindir, orta bölüm en güvenilir yerdir."""
    reader = FrameReader(Path(path))
    windows = list(iter_windows(reader, window_s=2.0, stride_s=1.0, sample_fps=extractor.sample_fps))
    return extractor.prepare(windows[(len(windows) - 1) // 2])


def videos_stage(root: Path, videos: list[dict], extractor) -> None:
    for video in videos:
        state = extract(root / video["path"], root / JOBS / video["video_id"], CONFIG, extractor=extractor)
        print(video["video_id"], f"{state['video_end_s'] / state['extract_seconds']:.1f}x", flush=True)


def clips_stage(root: Path, extractor) -> None:
    folder = root / CLIPS
    folder.mkdir(parents=True, exist_ok=True)
    rows = [row for row in clip_rows(root) if not (folder / f"{row['id']}.npy").is_file()]
    with ThreadPoolExecutor(6) as pool:
        for start in range(0, len(rows), 12):
            part = rows[start : start + 12]
            ready = list(pool.map(lambda row: middle_window(row["path"], extractor), part))
            for low in range(0, len(part), 4):
                for row, value in zip(part[low : low + 4], extractor.infer(np.stack(ready[low : low + 4]))):
                    np.save(folder / f"{row['id']}.npy", value)
            if start % 240 == 0:
                print("klip", start, len(rows), flush=True)


if __name__ == "__main__":
    base = Path.cwd()
    model = load_extractor(CONFIG, pick_device())
    if sys.argv[1] == "clips":
        clips_stage(base, model)
    else:
        videos_stage(base, development(base), model)
