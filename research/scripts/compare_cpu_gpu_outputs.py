"""Aynı karelerde CPU FP32, GPU FP32 ve GPU FP16 kutu çıktılarını karşılaştırır."""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
import torch
from ultralytics import YOLO
from ultralytics.utils import SETTINGS

from app.pipeline import Pipeline


def _boxes(processed) -> list[list[float]]:
    if not processed or processed[0] is None or processed[0].boxes is None:
        return []
    boxes = processed[0].boxes.xyxy
    if boxes is None or len(boxes) == 0:
        return []
    return boxes.detach().float().cpu().numpy().tolist()


def _iou(a: list[float], b: list[float]) -> float:
    x1 = max(a[0], b[0])
    y1 = max(a[1], b[1])
    x2 = min(a[2], b[2])
    y2 = min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    return inter / union if union else 0.0


def _match(left: list[list[float]], right: list[list[float]]) -> float | None:
    if not left and not right:
        return 1.0
    if not left or not right:
        return 0.0
    used = set()
    scores = []
    for box in left:
        best = 0.0
        best_index = None
        for index, other in enumerate(right):
            if index in used:
                continue
            value = _iou(box, other)
            if value > best:
                best = value
                best_index = index
        if best_index is not None:
            used.add(best_index)
            scores.append(best)
    return sum(scores) / max(len(left), len(right))


def main() -> None:
    SETTINGS.update({"sync": False})
    video = Path(r"C:\Users\Atilla\Downloads\1.mp4")
    model = YOLO("project/yolov8n-pose.pt")
    capture = cv2.VideoCapture(str(video))
    frames = []
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        frames.append(Pipeline._resize_letterbox(None, frame, (1280, 720)))
    capture.release()
    modes = (("cpu_fp32", "cpu", False), ("gpu_fp32", "cuda", False), ("gpu_fp16", "cuda", True))
    outputs: dict[str, list[list[list[float]]]] = {}
    for name, device, half in modes:
        model.predict(frames[0], imgsz=640, conf=0.25, iou=0.45, device=device, verbose=False)
        if half:
            model.predictor.model.half()
            model.predictor.model.fp16 = True
        else:
            model.predictor.model.float()
            model.predictor.model.fp16 = False
        rows = []
        for frame in frames:
            tensor = model.predictor.preprocess([frame])
            preds = model.predictor.inference(tensor)
            processed = model.predictor.postprocess(preds, tensor, [frame])
            rows.append(_boxes(processed))
        outputs[name] = rows
        if device == "cuda":
            torch.cuda.synchronize()
    pairs = (("cpu_fp32", "gpu_fp32"), ("gpu_fp32", "gpu_fp16"), ("cpu_fp32", "gpu_fp16"))
    report = {"frames": len(frames), "pairs": {}}
    for left_name, right_name in pairs:
        count_equal = 0
        ious = []
        for left, right in zip(outputs[left_name], outputs[right_name]):
            if len(left) == len(right):
                count_equal += 1
            ious.append(_match(left, right))
        report["pairs"][f"{left_name}_vs_{right_name}"] = {
            "frames_with_same_box_count": count_equal,
            "mean_matched_iou": sum(ious) / len(ious) if ious else None,
            "min_matched_iou": min(ious) if ious else None,
        }
    report["note"] = "Bu karşılaştırma kutu sayısı ve eşleşen IoU ölçer. Doğruluk yüzdesi değildir. FP16 bit düzeyinde aynı olmak zorunda değildir."
    out = Path("research/results/cpu_gpu_output_consistency.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
