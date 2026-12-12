"""Kontrast politikasının eşleştirilmiş farkı. Sonuç dosyasını değiştirmez."""

from __future__ import annotations

import json

from research.experiments.phase23.protocol import development_rows, groups_of, labels_of, load_assignment, repo_root, subset
from research.experiments.phase26.paired_surveillance import paired
from research.experiments.phase33.run import cache_matrix, fold_mean


def main() -> None:
    root = repo_root()
    target = root / "research" / "results" / "EXP-033-AUGMENT" / "contrast_paired.json"
    if target.exists():
        raise SystemExit(f"Sonuç korunuyor: {target}")
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    labels = labels_of(selection)
    groups = groups_of(selection)
    cache = root / "research" / "datasets" / "embedding_cache" / "phase33" / "efficientnet_b0"
    clean = cache_matrix(cache, selection, "clean")
    contrast = cache_matrix(cache, selection, "contrast")
    clean_scores, clean_ba, _bundle = fold_mean(clean, clean, labels, groups)
    contrast_clean_scores, contrast_clean_ba, _bundle = fold_mean(contrast, clean, labels, groups)
    contrast_matched_scores, contrast_matched_ba, _bundle = fold_mean(contrast, contrast, labels, groups)
    clean_on_contrast_scores, clean_on_contrast_ba, _bundle = fold_mean(clean, contrast, labels, groups)
    payload = {
        "backbone": "efficientnet_b0",
        "clean_policy_on_clean_ba": clean_ba,
        "contrast_policy_on_clean_ba": contrast_clean_ba,
        "paired_contrast_minus_clean_on_clean_videos": paired(
            labels, groups, (contrast_clean_scores >= 0.5).astype(float), (clean_scores >= 0.5).astype(float)
        ),
        "contrast_policy_on_contrast_ba": contrast_matched_ba,
        "clean_policy_on_contrast_ba": clean_on_contrast_ba,
        "paired_contrast_minus_clean_on_contrast_videos": paired(
            labels,
            groups,
            (contrast_matched_scores >= 0.5).astype(float),
            (clean_on_contrast_scores >= 0.5).astype(float),
        ),
        "selection_only": True,
        "external_test_used": False,
    }
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload["paired_contrast_minus_clean_on_clean_videos"]))
    print(json.dumps(payload["paired_contrast_minus_clean_on_contrast_videos"]))


if __name__ == "__main__":
    main()
