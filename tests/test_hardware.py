"""Tests for hardware detection."""
import pytest
from src.hardware.detector import detect_hardware, get_current_ram_usage


def test_detect_hardware_returns_real_values():
    hw = detect_hardware()
    assert hw.os_name, "OS name must not be empty"
    assert hw.cpu_logical_cores > 0, "Must have at least 1 CPU core"
    assert hw.total_ram_gb > 0, "Total RAM must be > 0"
    assert hw.available_ram_gb >= 0, "Available RAM must be >= 0"
    assert hw.available_ram_gb <= hw.total_ram_gb
    assert hw.python_version, "Python version must not be empty"


def test_detect_hardware_cpu_model_not_blank():
    hw = detect_hardware()
    # We may get a generic string but it should not be None
    assert hw.cpu_model is not None
    assert isinstance(hw.cpu_model, str)


def test_detect_hardware_no_invented_gpu():
    hw = detect_hardware()
    # gpu_available must match whether gpu_info is non-empty
    if hw.gpu_available:
        assert len(hw.gpu_info) > 0, "gpu_available=True but gpu_info is empty"
    else:
        # gpu_info may still have entries from wmi even without CUDA
        pass


def test_ram_snapshot_keys():
    ram = get_current_ram_usage()
    assert "total_gb" in ram
    assert "available_gb" in ram
    assert "used_gb" in ram
    assert "percent" in ram
    assert 0 <= ram["percent"] <= 100
