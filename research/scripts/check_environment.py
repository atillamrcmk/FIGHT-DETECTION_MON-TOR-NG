"""Donanım ve PyTorch durumunu yazar. CUDA yoksa çökmez."""

from __future__ import annotations

import platform
import subprocess
import sys


def main() -> int:
    print(f"python={platform.python_version()}")
    print(f"platform={platform.platform()}")
    print(f"processor={platform.processor()}")
    try:
        import psutil

        print(f"cpu_physical={psutil.cpu_count(logical=False)}")
        print(f"cpu_logical={psutil.cpu_count(logical=True)}")
        print(f"ram_bytes={psutil.virtual_memory().total}")
    except ImportError:
        print("psutil=MISSING")
    try:
        import torch
    except ImportError:
        print("torch=MISSING")
        print("cuda_available=false")
        print("cpu_option=available")
        print("tensor_check=SKIPPED")
        return 0
    print(f"torch={torch.__version__}")
    print(f"cuda_available={bool(torch.cuda.is_available())}")
    print(f"cuda_runtime={torch.version.cuda}")
    if torch.cuda.is_available():
        print(f"gpu_count={torch.cuda.device_count()}")
        for index in range(torch.cuda.device_count()):
            props = torch.cuda.get_device_properties(index)
            print(f"gpu_{index}_name={torch.cuda.get_device_name(index)}")
            print(f"gpu_{index}_memory_bytes={int(props.total_memory)}")
        tensor = torch.ones(2, 2, device="cuda") + 1
        print(f"cuda_tensor_sum={float(tensor.sum().item())}")
    else:
        print("gpu_name=")
        print("gpu_memory_bytes=")
        print("cpu_option=available")
        print("gpu_status=NOT_RUN")
    cpu_tensor = torch.ones(2, 2) + 1
    print(f"cpu_tensor_sum={float(cpu_tensor.sum().item())}")
    try:
        completed = subprocess.run(["nvidia-smi", "-L"], check=False, capture_output=True, text=True, timeout=15)
        text = (completed.stdout or completed.stderr or "").strip()
        print("nvidia_smi_L=" + text.replace("\n", " | "))
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"nvidia_smi_L=ERROR {exc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
