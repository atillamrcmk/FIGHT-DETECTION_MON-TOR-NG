"""Aktif, dondurulmuş ve emekli model kaydı."""

from __future__ import annotations

import json
from pathlib import Path


def load_registry(root: Path | None = None) -> dict:
    base = Path(__file__).resolve().parents[3] if root is None else Path(root)
    return json.loads((base / "research" / "models" / "registry" / "registry.json").read_text(encoding="utf-8"))
