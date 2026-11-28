"""Eğitim ve doğrulama videolarının pose önbelleği. Test kümesine girmez."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

from research.experiments.exp002_threshold.search import load_split


def main() -> None:
    root = Path(__file__).resolve().parents[3]
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    cache = root / "research" / "datasets" / "pose_cache" / "yolov8n-pose-imgsz640-exp001"
    cache.mkdir(parents=True, exist_ok=True)
    rows = load_split(source / "train_predictions.csv") + load_split(source / "validation_predictions.csv")
    manifest = root / "research" / "datasets" / "manifests" / "airtlab.jsonl"
    by_id = {json.loads(line)["sample_id"]: json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip()}
    from ultralytics.utils import SETTINGS
    SETTINGS.update({"sync": False})
    from app.detection.pose_detector import PoseDetector
    from app.pipeline import Pipeline
    from app.config import AppConfig

    app = AppConfig()
    pose = PoseDetector(str(root / "project" / "yolov8n-pose.pt"), conf=0.25, iou=0.45, imgsz=640, device="cuda")
    model_sha = json.loads((source / "environment.json").read_text(encoding="utf-8"))["hashes"]["model"]
    import cv2
    done = 0
    for row in rows:
        target = cache / f"{row['sample_id']}.npz"
        if target.exists():
            done += 1
            continue
        meta = by_id[row["sample_id"]]
        if meta["split"] == "test":
            raise RuntimeError("Test videosu önbelleğe alınamaz.")
        path = root / "research" / "datasets" / "raw" / "airtlab" / meta["relative_path"]
        capture = cv2.VideoCapture(str(path))
        frames_xy = []
        frames_conf = []
        small_frames = []
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            small_frames.append(cv2.resize(frame, (160, 90), interpolation=cv2.INTER_AREA))
            resized = Pipeline._resize_letterbox(None, frame, app.resize_to)
            detections = pose.detect(resized)
            people = sorted(detections, key=lambda item: float(item.conf), reverse=True)[:4]
            xy = np.zeros((4, 17, 2), dtype=np.float32)
            conf = np.zeros((4, 17), dtype=np.float32)
            for index, detection in enumerate(people):
                if detection.keypoints_xy is None:
                    continue
                count = min(17, len(detection.keypoints_xy))
                xy[index, :count] = np.asarray(detection.keypoints_xy[:count], dtype=np.float32)
                if detection.keypoints_conf is not None:
                    conf[index, :count] = np.asarray(detection.keypoints_conf[:count], dtype=np.float32)
            frames_xy.append(xy)
            frames_conf.append(conf)
        capture.release()
        if small_frames:
            indexes = [int(round(i * (len(small_frames) - 1) / 7)) for i in range(8)] if len(small_frames) > 1 else [0]
            rgb = np.stack([small_frames[index] for index in indexes]).astype(np.uint8)
        else:
            rgb = np.zeros((0, 90, 160, 3), dtype=np.uint8)
        np.savez_compressed(
            target,
            xy=np.stack(frames_xy) if frames_xy else np.zeros((0, 4, 17, 2), dtype=np.float32),
            conf=np.stack(frames_conf) if frames_conf else np.zeros((0, 4, 17), dtype=np.float32),
            sha256=np.array(meta["sha256"]),
            model_sha256=np.array(model_sha),
            config=np.array("imgsz=640,conf=0.25,iou=0.45,resize=1280x720,device=cuda,fp32"),
            rgb=rgb,
        )
        done += 1
        if done % 20 == 0:
            print(f"cache {done}/{len(rows)}", flush=True)
    print(f"cache tamam {done}", flush=True)


if __name__ == "__main__":
    main()
