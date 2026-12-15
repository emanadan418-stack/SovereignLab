"""Tests for Ollama client — availability, model discovery, error handling."""
import pytest
from unittest.mock import patch, MagicMock
from src.runtimes.ollama_client import OllamaClient, ModelInfo, InferenceResult


# --- Unit tests (no real Ollama required) ---

def test_model_info_display_name():
    m = ModelInfo(name="llama3.2:3b", quantization="Q4_K_M", parameter_size="3B")
    assert "llama3.2:3b" in m.display_name()
    assert "Q4_K_M" in m.display_name()


def test_inference_result_to_dict():
    r = InferenceResult(
        model="test",
        prompt="hello",
        response="world",
        total_duration_s=1.5,
        load_duration_s=0.1,
        prompt_eval_tokens=5,
        eval_tokens=10,
        tokens_per_second=6.6,
        time_to_first_token_s=0.3,
    )
    d = r.to_dict()
    assert d["model"] == "test"
    assert d["response"] == "world"
    assert d["tokens_per_second"] == 6.6
    assert d["time_to_first_token_s"] == 0.3


def test_client_unavailable_on_bad_host():
    client = OllamaClient("http://localhost:19999")
    assert client.is_available() is False
    assert client.version() is None


def test_client_model_list_empty_on_error():
    client = OllamaClient("http://localhost:19999")
    models = client.list_models()
    assert models == []


def test_generate_returns_error_result_on_bad_host():
    client = OllamaClient("http://localhost:19999")
    result = client.generate(model="nonexistent", prompt="hi")
    assert result.error is not None
    assert result.response == ""


# --- Integration tests (require real Ollama) ---

@pytest.mark.integration
def test_ollama_availability():
    client = OllamaClient()
    available = client.is_available()
    # We just assert it's a bool — pass or fail tells us real status
    assert isinstance(available, bool)
    if available:
        ver = client.version()
        assert ver is not None
        print(f"\nOllama version: {ver}")


@pytest.mark.integration
def test_ollama_model_discovery():
    client = OllamaClient()
    if not client.is_available():
        pytest.skip("Ollama not running")
    models = client.list_models()
    print(f"\nFound {len(models)} models: {[m.name for m in models]}")
    for m in models:
        assert m.name, "Model name must not be empty"


@pytest.mark.integration
def test_real_inference():
    """Run a real short inference if Ollama and a model are available."""
    client = OllamaClient()
    if not client.is_available():
        pytest.skip("Ollama not running")
    models = client.model_names()
    if not models:
        pytest.skip("No models installed")
    model = models[0]
    result = client.generate(
        model=model,
        prompt="Reply with exactly one word: hello",
        temperature=0.0,
        max_tokens=10,
    )
    print(f"\nModel: {model}")
    print(f"Response: {result.response!r}")
    print(f"TPS: {result.tokens_per_second}")
    print(f"Duration: {result.total_duration_s:.2f}s")
    assert result.error is None, f"Inference error: {result.error}"
    assert len(result.response) > 0
