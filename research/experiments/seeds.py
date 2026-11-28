from __future__ import annotations

import random
from typing import Any


def apply_seeds(seed: int, deterministic: bool) -> dict[str, Any]:
    """Tohumları yazar. Deterministik mod GPU tepe hızından farklı bir hedeftir."""
    import numpy as np
    import torch

    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    report: dict[str, Any] = {
        "seed": int(seed),
        "python": True,
        "numpy": True,
        "torch": True,
        "deterministic_requested": bool(deterministic),
        "deterministic_applied": False,
        "cudnn_deterministic": None,
        "cudnn_benchmark": None,
        "note": (
            "Deterministik çalışma tekrar üretilebilirlik içindir. "
            "cuDNN benchmark ve nondeterministik çekirdekler daha yüksek GPU hızı verebilir. "
            "İki hedef aynı koşuda birden seçilmez."
        ),
    }
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
        report["cuda_seed"] = True
    if not deterministic:
        return report
    try:
        torch.use_deterministic_algorithms(True)
        report["deterministic_applied"] = True
    except Exception as exc:
        report["deterministic_error"] = str(exc)
    if torch.cuda.is_available():
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False
        report["cudnn_deterministic"] = True
        report["cudnn_benchmark"] = False
    return report
