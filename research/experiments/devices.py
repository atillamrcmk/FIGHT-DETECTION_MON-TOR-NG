from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class DeviceDecision:
    requested: str
    status: str
    device_used: str | None
    cpu_option: str
    message: str


def decide_device(requested: str, cuda_available: Callable[[], bool] | bool = None) -> DeviceDecision:
    name = (requested or "cpu").strip().lower()
    if name not in {"cpu", "cuda"}:
        raise ValueError("device yalnızca cpu veya cuda olabilir.")
    if cuda_available is None:
        available = _torch_cuda()
    elif isinstance(cuda_available, bool):
        available = cuda_available
    else:
        available = bool(cuda_available())
    if name == "cpu":
        return DeviceDecision("cpu", "READY", "cpu", "cpu", "CPU seçildi.")
    if available:
        return DeviceDecision("cuda", "READY", "cuda", "cpu", "CUDA kullanılabilir.")
    return DeviceDecision(
        "cuda",
        "NOT_RUN",
        None,
        "cpu",
        "CUDA yok. GPU ölçümü yapılmadı. CPU seçeneği kullanılabilir. Sessiz geçiş yok.",
    )


def _torch_cuda() -> bool:
    try:
        import torch
    except ImportError:
        return False
    return bool(torch.cuda.is_available())
