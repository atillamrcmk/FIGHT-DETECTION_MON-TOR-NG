"""CHAD olaylarını sınıflandırmak için görüntü tabloları. Hiçbir model skoru kullanmaz."""

from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np

from research.long_video.data_v2 import RAW, chad_intervals
from research.long_video.video import motion_boxes

COLUMNS, SIZE, ROWS = 7, 270, 6


_DETECTOR = None


def focus(frames: list[np.ndarray]) -> list[tuple[int, int, int, int]]:
    """Kişi kutularından, en çok yer değiştiren kişilerin çevresini seçer. Kimlik tanıma yapılmaz."""
    global _DETECTOR
    from ultralytics import YOLO

    if _DETECTOR is None:
        _DETECTOR = YOLO("project/yolov8n-pose.pt")
    found = [r.boxes.xyxy.cpu().numpy() for r in _DETECTOR(frames, verbose=False, classes=[0], conf=0.25, imgsz=1280)]
    boxes = []
    for index in range(1, len(frames), 2):
        here = found[index]
        if len(here) == 0:
            boxes.append(None)
            continue
        before = found[index - 1]
        centre = (here[:, :2] + here[:, 2:]) / 2
        shift = np.array([np.min(np.linalg.norm(((before[:, :2] + before[:, 2:]) / 2) - c, axis=1)) if len(before) else 0.0 for c in centre])
        keep = here[np.argsort(-shift)[:2]]
        boxes.append((keep[:, 0].min(), keep[:, 1].min(), keep[:, 2].max(), keep[:, 3].max()))
    last = None
    for index, box in enumerate(boxes):
        boxes[index] = box if box is not None else last
        last = boxes[index]
    return boxes


def crop(frame: np.ndarray, box) -> np.ndarray:
    height, width = frame.shape[:2]
    if box is None:
        return frame
    x0, y0, x1, y1 = box
    side = max(x1 - x0, y1 - y0) * 1.5 + 40
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    side = min(max(side, 160), height)
    left = int(np.clip(cx - side / 2, 0, width - side))
    top = int(np.clip(cy - side / 2, 0, height - side))
    return frame[top : top + int(side), left : left + int(side)]


def strip(path: Path, start: float, end: float) -> np.ndarray:
    reader = cv2.VideoCapture(str(path))
    fps = reader.get(cv2.CAP_PROP_FPS) or 30.0
    frames = []
    for time_s in np.linspace(start + 0.1, end - 0.1, COLUMNS * 2):
        reader.set(cv2.CAP_PROP_POS_FRAMES, int(time_s * fps))
        ok, frame = reader.read()
        if ok:
            frames.append(frame)
    tiles = [cv2.resize(crop(frame, box), (SIZE, SIZE), interpolation=cv2.INTER_AREA) for frame, box in zip(frames[1::2], focus(frames))]
    while len(tiles) < COLUMNS:
        tiles.append(np.zeros((SIZE, SIZE, 3), np.uint8))
    return np.hstack(tiles)


def main(root: Path, number: str) -> None:
    rows = []
    for path in sorted((root / RAW / "chad/videos").glob(f"{number}_*_1.mp4")):
        for order, (start, end) in enumerate(chad_intervals(root, path.stem)):
            image = strip(path, start, end)
            cv2.putText(image, f"{path.stem}#{order} {start:.1f}-{end:.1f}", (5, 18), 0, 0.6, (0, 255, 255), 2)
            rows.append(image)
    for page, low in enumerate(range(0, len(rows), ROWS)):
        cv2.imwrite(str(root / f"research/results/LONG-VIDEO/chad_sheets/cam{number}_{page}.jpg"), np.vstack(rows[low : low + ROWS]), [1, 82])
    print(number, len(rows))


if __name__ == "__main__":
    main(Path.cwd(), sys.argv[1])
