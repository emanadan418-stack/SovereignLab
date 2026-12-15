"""Real hardware detection — no invented values."""
from __future__ import annotations

import platform
import sys
from dataclasses import dataclass, field
from typing import Optional

import psutil


@dataclass
class HardwareInfo:
    os_name: str
    os_version: str
    python_version: str
    cpu_model: str
    cpu_logical_cores: int
    cpu_physical_cores: int
    total_ram_gb: float
    available_ram_gb: float
    gpu_info: list[str] = field(default_factory=list)
    gpu_available: bool = False
    cuda_available: bool = False

    def to_dict(self) -> dict:
        return {
            "os_name": self.os_name,
            "os_version": self.os_version,
            "python_version": self.python_version,
            "cpu_model": self.cpu_model,
            "cpu_logical_cores": self.cpu_logical_cores,
            "cpu_physical_cores": self.cpu_physical_cores,
            "total_ram_gb": round(self.total_ram_gb, 2),
            "available_ram_gb": round(self.available_ram_gb, 2),
            "gpu_info": self.gpu_info,
            "gpu_available": self.gpu_available,
            "cuda_available": self.cuda_available,
        }


def _get_cpu_model() -> str:
    """Read CPU model from platform or registry on Windows."""
    # Try platform.processor() first
    proc = platform.processor()
    if proc:
        return proc

    if platform.system() == "Windows":
        try:
            import winreg  # type: ignore[import]
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
            )
            name, _ = winreg.QueryValueEx(key, "ProcessorNameString")
            winreg.CloseKey(key)
            return name.strip()
        except Exception:
            pass
    return "Unknown CPU"


def _get_gpu_info() -> tuple[list[str], bool, bool]:
    """Return (gpu_names, any_gpu, cuda_available). Never invents values."""
    gpu_names: list[str] = []
    cuda_available = False

    # Try torch (optional)
    try:
        import torch  # type: ignore[import]
        cuda_available = torch.cuda.is_available()
        if cuda_available:
            for i in range(torch.cuda.device_count()):
                gpu_names.append(torch.cuda.get_device_name(i))
    except ImportError:
        pass

    # Try wmi on Windows for broader GPU detection
    if platform.system() == "Windows" and not gpu_names:
        try:
            import subprocess
            result = subprocess.run(
                ["wmic", "path", "win32_VideoController", "get", "name"],
                capture_output=True, text=True, timeout=5
            )
            lines = [l.strip() for l in result.stdout.splitlines() if l.strip() and l.strip() != "Name"]
            if lines:
                gpu_names = lines
        except Exception:
            pass

    return gpu_names, bool(gpu_names), cuda_available


def detect_hardware() -> HardwareInfo:
    """Detect real hardware. Never returns invented values."""
    mem = psutil.virtual_memory()
    gpu_names, gpu_available, cuda_available = _get_gpu_info()

    return HardwareInfo(
        os_name=platform.system(),
        os_version=platform.version(),
        python_version=sys.version,
        cpu_model=_get_cpu_model(),
        cpu_logical_cores=psutil.cpu_count(logical=True) or 0,
        cpu_physical_cores=psutil.cpu_count(logical=False) or 0,
        total_ram_gb=mem.total / (1024 ** 3),
        available_ram_gb=mem.available / (1024 ** 3),
        gpu_info=gpu_names,
        gpu_available=gpu_available,
        cuda_available=cuda_available,
    )


def get_current_ram_usage() -> dict:
    """Return current RAM snapshot."""
    mem = psutil.virtual_memory()
    return {
        "total_gb": round(mem.total / (1024 ** 3), 2),
        "available_gb": round(mem.available / (1024 ** 3), 2),
        "used_gb": round(mem.used / (1024 ** 3), 2),
        "percent": mem.percent,
    }
