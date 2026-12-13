"""CCTV-01 geliştirme özelliklerinden kalıcı lojistik başlık üretir.

Yeni özellik çıkarılmaz. Yalnızca eğitilebilir satırların mevcut önbelleği okunur.
Kilitli test satırları `vid_rows` ve `bus_rows` içindeki denetimlerden geçemez.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from research.evaluation.locks import load_json
from research.long_video.models import BACKBONES, PACKAGE
from research.models.video.classify import _choose_c
from research.runner.cctv01 import _matrix, bus_rows, vid_rows


SOURCES = ("bus", "vid", "busvid")


def fit_heads(root: Path, seed: int = 31) -> list[dict]:
    protocol = load_json(root / "research/datasets/splits/vid_development_protocol_v2.json")
    rows = {"bus_violence": bus_rows(root), "vid_blurred": vid_rows(root, protocol)}
    (PACKAGE / "heads").mkdir(exist_ok=True)
    report = []
    for model_id in BACKBONES:
        data = {name: _matrix(root, items, model_id, name) for name, items in rows.items()}
        for source in SOURCES:
            names = {"bus": ["bus_violence"], "vid": ["vid_blurred"], "busvid": ["bus_violence", "vid_blurred"]}[source]
            x = np.concatenate([data[name][0] for name in names])
            y = np.concatenate([data[name][1] for name in names])
            groups = np.concatenate([data[name][2] for name in names])
            c_value = _choose_c(x, y, groups, seed)
            scaler = StandardScaler().fit(x)
            model = LogisticRegression(C=c_value, max_iter=2000, random_state=seed).fit(scaler.transform(x), y)
            meta = {
                "model_id": model_id,
                "trained_on": names,
                "clips": int(len(y)),
                "violent_clips": int(y.sum()),
                "c": float(c_value),
                "seed": seed,
                "sealed_test_used": False,
                "note": "Kısa kliplerde öğrenildi. Uzun video başarısı ayrıca ölçülür.",
            }
            np.savez(
                PACKAGE / "heads" / f"{model_id}_{source}.npz",
                mean=scaler.mean_.astype(np.float32),
                scale=scaler.scale_.astype(np.float32),
                coef=model.coef_[0].astype(np.float32),
                intercept=np.float32(model.intercept_[0]),
                meta=json.dumps(meta, ensure_ascii=False),
            )
            report.append(meta)
    return report
