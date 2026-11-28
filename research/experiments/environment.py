from __future__ import annotations

import platform
import subprocess
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any


def _package(name: str) -> str | None:
    try:
        return version(name)
    except PackageNotFoundError:
        return None


def _git(root: Path) -> dict[str, str]:
    def run(*args: str) -> str:
        completed = subprocess.run(
            ["git", "-C", str(root), *args],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
        if completed.returncode != 0:
            return ""
        return completed.stdout.strip()

    commit = run("rev-parse", "HEAD")
    dirty = run("status", "--porcelain")
    return {
        "commit": commit or "UNKNOWN",
        "dirty": "true" if dirty else "false" if commit else "UNKNOWN",
    }


def collect_environment(root: Path) -> dict[str, Any]:
    cuda: dict[str, Any] = {"available": False, "runtime": None, "device_count": 0, "devices": []}
    torch_version = None
    try:
        import torch

        torch_version = torch.__version__
        cuda["available"] = bool(torch.cuda.is_available())
        cuda["runtime"] = torch.version.cuda
        if cuda["available"]:
            cuda["device_count"] = int(torch.cuda.device_count())
            for index in range(cuda["device_count"]):
                props = torch.cuda.get_device_properties(index)
                cuda["devices"].append(
                    {
                        "name": torch.cuda.get_device_name(index),
                        "total_memory_bytes": int(props.total_memory),
                    }
                )
    except ImportError:
        torch_version = None
    smi = ""
    try:
        completed = subprocess.run(["nvidia-smi"], check=False, capture_output=True, text=True, timeout=15)
        smi = (completed.stdout or completed.stderr or "").strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        smi = f"nvidia-smi çalışmadı: {exc}"
    return {
        "platform": platform.platform(),
        "python": platform.python_version(),
        "processor": platform.processor(),
        "torch": torch_version,
        "cuda": cuda,
        "numpy": _package("numpy"),
        "opencv": _package("opencv-python-headless") or _package("opencv-python"),
        "ultralytics": _package("ultralytics"),
        "nvidia_smi": smi,
        "git": _git(root),
    }
