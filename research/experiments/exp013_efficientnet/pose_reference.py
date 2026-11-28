"""Seçim gruplarında uydurulan poz modeli, onay gruplarında bir kez. Dondurulmuş joblib kullanılmaz."""

from __future__ import annotations

import json

from research.experiments.exp007_regularized.train import matrix
from research.experiments.phase23.protocol import development_rows, fit_score, labels_of, load_assignment, repo_root, subset


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-013-EFFICIENTNET-OPT" / "pose_reference.json"
    if out.exists():
        raise SystemExit(f"Sonuç korunuyor: {out}")
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    confirm = subset(train_rows, set(assignment["confirm_groups"]))
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "frame_metrics"
    names, selection_x, _y, _g = matrix(source, selection)
    _names, confirm_x, _cy, _cg = matrix(source, confirm, names)
    metrics = fit_score(selection_x, labels_of(selection), confirm_x, labels_of(confirm))
    out.write_text(json.dumps({"model": "logistic on pose summaries, fit on selection groups only", "confirm_once": metrics, "test_used": False}, indent=2), encoding="utf-8")
    print(metrics["balanced_accuracy"], metrics["f1"], metrics["mcc"])


if __name__ == "__main__":
    main()
