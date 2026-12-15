"""Ollama runtime client — real inference, no mocks."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Generator, Optional

import httpx

from src.config import get_settings


@dataclass
class ModelInfo:
    name: str
    size_gb: Optional[float] = None
    quantization: Optional[str] = None
    family: Optional[str] = None
    parameter_size: Optional[str] = None
    raw: dict = field(default_factory=dict)

    def display_name(self) -> str:
        parts = [self.name]
        if self.quantization:
            parts.append(f"[{self.quantization}]")
        if self.parameter_size:
            parts.append(f"({self.parameter_size})")
        return " ".join(parts)


@dataclass
class InferenceResult:
    model: str
    prompt: str
    response: str
    total_duration_s: float
    load_duration_s: float
    prompt_eval_tokens: int
    eval_tokens: int
    tokens_per_second: float
    time_to_first_token_s: Optional[float]
    error: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "model": self.model,
            "prompt": self.prompt,
            "response": self.response,
            "total_duration_s": round(self.total_duration_s, 3),
            "load_duration_s": round(self.load_duration_s, 3),
            "prompt_eval_tokens": self.prompt_eval_tokens,
            "eval_tokens": self.eval_tokens,
            "tokens_per_second": round(self.tokens_per_second, 2),
            "time_to_first_token_s": round(self.time_to_first_token_s, 3) if self.time_to_first_token_s else None,
            "error": self.error,
        }


class OllamaClient:
    """Thin client around the Ollama HTTP API."""

    def __init__(self, host: Optional[str] = None):
        self.host = host or get_settings().ollama_host
        self._http = httpx.Client(base_url=self.host, timeout=120.0)

    # ------------------------------------------------------------------
    # Availability
    # ------------------------------------------------------------------

    def is_available(self) -> bool:
        try:
            r = self._http.get("/api/version", timeout=5.0)
            return r.status_code == 200
        except Exception:
            return False

    def version(self) -> Optional[str]:
        try:
            r = self._http.get("/api/version", timeout=5.0)
            return r.json().get("version")
        except Exception:
            return None

    # ------------------------------------------------------------------
    # Model discovery
    # ------------------------------------------------------------------

    def list_models(self) -> list[ModelInfo]:
        """Return actually installed models. Empty list on error."""
        try:
            r = self._http.get("/api/tags", timeout=10.0)
            r.raise_for_status()
            models = []
            for m in r.json().get("models", []):
                details = m.get("details", {})
                size_bytes = m.get("size", 0)
                models.append(ModelInfo(
                    name=m.get("name", ""),
                    size_gb=round(size_bytes / (1024 ** 3), 2) if size_bytes else None,
                    quantization=details.get("quantization_level"),
                    family=details.get("family"),
                    parameter_size=details.get("parameter_size"),
                    raw=m,
                ))
            return models
        except Exception:
            return []

    def model_names(self) -> list[str]:
        return [m.name for m in self.list_models()]

    # ------------------------------------------------------------------
    # Inference
    # ------------------------------------------------------------------

    def generate(
        self,
        model: str,
        prompt: str,
        system: str = "",
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
    ) -> InferenceResult:
        """Run a single generation. Returns InferenceResult with real metrics."""
        payload: dict = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": temperature},
        }
        if system:
            payload["system"] = system
        if max_tokens:
            payload["options"]["num_predict"] = max_tokens

        t_start = time.perf_counter()
        try:
            r = self._http.post("/api/generate", json=payload, timeout=300.0)
            t_end = time.perf_counter()
            r.raise_for_status()
            data = r.json()

            total_ns = data.get("total_duration", 0)
            load_ns = data.get("load_duration", 0)
            eval_count = data.get("eval_count", 0)
            eval_duration_ns = data.get("eval_duration", 0)
            prompt_eval_count = data.get("prompt_eval_count", 0)

            tps = (eval_count / (eval_duration_ns / 1e9)) if eval_duration_ns > 0 else 0.0

            return InferenceResult(
                model=model,
                prompt=prompt,
                response=data.get("response", ""),
                total_duration_s=total_ns / 1e9 if total_ns else (t_end - t_start),
                load_duration_s=load_ns / 1e9,
                prompt_eval_tokens=prompt_eval_count,
                eval_tokens=eval_count,
                tokens_per_second=round(tps, 2),
                time_to_first_token_s=None,  # not exposed by non-stream generate
            )
        except httpx.HTTPStatusError as e:
            return InferenceResult(
                model=model, prompt=prompt, response="",
                total_duration_s=time.perf_counter() - t_start,
                load_duration_s=0, prompt_eval_tokens=0, eval_tokens=0,
                tokens_per_second=0, time_to_first_token_s=None,
                error=f"HTTP {e.response.status_code}: {e.response.text}",
            )
        except Exception as e:
            return InferenceResult(
                model=model, prompt=prompt, response="",
                total_duration_s=time.perf_counter() - t_start,
                load_duration_s=0, prompt_eval_tokens=0, eval_tokens=0,
                tokens_per_second=0, time_to_first_token_s=None,
                error=str(e),
            )

    def generate_stream(
        self,
        model: str,
        prompt: str,
        system: str = "",
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> Generator[tuple[str, dict], None, None]:
        """Stream generation. Yields (token_text, final_stats_or_empty_dict)."""
        import json

        payload: dict = {
            "model": model,
            "prompt": prompt,
            "stream": True,
            "options": {"temperature": temperature},
        }
        if system:
            payload["system"] = system
        if max_tokens:
            payload["options"]["num_predict"] = max_tokens

        t_start = time.perf_counter()
        first_token_time: Optional[float] = None

        with self._http.stream("POST", "/api/generate", json=payload, timeout=300.0) as resp:
            resp.raise_for_status()
            for line in resp.iter_lines():
                if not line:
                    continue
                try:
                    chunk = json.loads(line)
                except json.JSONDecodeError:
                    continue

                token = chunk.get("response", "")
                if token and first_token_time is None:
                    first_token_time = time.perf_counter() - t_start

                if chunk.get("done"):
                    total_ns = chunk.get("total_duration", 0)
                    eval_count = chunk.get("eval_count", 0)
                    eval_duration_ns = chunk.get("eval_duration", 0)
                    tps = (eval_count / (eval_duration_ns / 1e9)) if eval_duration_ns > 0 else 0.0
                    stats = {
                        "total_duration_s": total_ns / 1e9 if total_ns else time.perf_counter() - t_start,
                        "load_duration_s": chunk.get("load_duration", 0) / 1e9,
                        "prompt_eval_tokens": chunk.get("prompt_eval_count", 0),
                        "eval_tokens": eval_count,
                        "tokens_per_second": round(tps, 2),
                        "time_to_first_token_s": round(first_token_time, 3) if first_token_time else None,
                    }
                    yield token, stats
                else:
                    yield token, {}

    def close(self):
        self._http.close()


def get_client() -> OllamaClient:
    return OllamaClient()
