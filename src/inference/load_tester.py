"""Concurrency and load testing for Ollama. Real measurements only."""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Optional

from src.runtimes.ollama_client import OllamaClient, InferenceResult


@dataclass
class LoadTestResult:
    model: str
    prompt: str
    concurrency: int
    total_requests: int
    successful: int
    failed: int
    total_wall_time_s: float
    avg_latency_s: float
    min_latency_s: float
    max_latency_s: float
    requests_per_minute: float
    avg_tps: float
    errors: list[str] = field(default_factory=list)
    ram_before_gb: Optional[float] = None
    ram_after_gb: Optional[float] = None

    def to_dict(self) -> dict:
        return {
            "model": self.model,
            "prompt_preview": self.prompt[:80],
            "concurrency": self.concurrency,
            "total_requests": self.total_requests,
            "successful": self.successful,
            "failed": self.failed,
            "success_rate": round(self.successful / self.total_requests, 3) if self.total_requests else 0,
            "total_wall_time_s": round(self.total_wall_time_s, 2),
            "avg_latency_s": round(self.avg_latency_s, 2),
            "min_latency_s": round(self.min_latency_s, 2),
            "max_latency_s": round(self.max_latency_s, 2),
            "requests_per_minute": round(self.requests_per_minute, 2),
            "avg_tps": round(self.avg_tps, 2),
            "errors": self.errors[:5],
            "ram_before_gb": self.ram_before_gb,
            "ram_after_gb": self.ram_after_gb,
        }


def run_load_test(
    model: str,
    prompt: str,
    concurrency: int = 1,
    n_requests: int = 3,
    temperature: float = 0.0,
    timeout_s: float = 120.0,
    ollama_host: Optional[str] = None,
) -> LoadTestResult:
    """
    Run n_requests in batches of concurrency.
    Conservative defaults. All measurements are real.
    NOTE: Ollama manages its own queue; we measure end-to-end wall time.
    """
    from src.hardware.detector import get_current_ram_usage

    ram_before = get_current_ram_usage().get("available_gb")
    latencies: list[float] = []
    tps_list: list[float] = []
    errors: list[str] = []
    results_lock = threading.Lock()

    def _one_request():
        client = OllamaClient(ollama_host)
        t0 = time.perf_counter()
        res = client.generate(
            model=model,
            prompt=prompt,
            temperature=temperature,
        )
        elapsed = time.perf_counter() - t0
        with results_lock:
            if res.error:
                errors.append(res.error)
            else:
                latencies.append(elapsed)
                if res.tokens_per_second > 0:
                    tps_list.append(res.tokens_per_second)
        client.close()

    t_wall_start = time.perf_counter()
    threads_done = 0

    # Fire requests in batches of `concurrency`
    for batch_start in range(0, n_requests, concurrency):
        batch_size = min(concurrency, n_requests - batch_start)
        threads = [threading.Thread(target=_one_request) for _ in range(batch_size)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=timeout_s)
        threads_done += batch_size

    t_wall = time.perf_counter() - t_wall_start
    ram_after = get_current_ram_usage().get("available_gb")

    successful = len(latencies)
    failed = n_requests - successful
    rpm = (successful / t_wall * 60) if t_wall > 0 else 0

    return LoadTestResult(
        model=model,
        prompt=prompt,
        concurrency=concurrency,
        total_requests=n_requests,
        successful=successful,
        failed=failed,
        total_wall_time_s=t_wall,
        avg_latency_s=sum(latencies) / successful if successful else 0,
        min_latency_s=min(latencies) if latencies else 0,
        max_latency_s=max(latencies) if latencies else 0,
        requests_per_minute=rpm,
        avg_tps=sum(tps_list) / len(tps_list) if tps_list else 0,
        errors=errors,
        ram_before_gb=ram_before,
        ram_after_gb=ram_after,
    )
