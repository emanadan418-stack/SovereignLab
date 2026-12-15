"""Tests for privacy and secret redaction."""
import pytest
from src.config import Settings


def test_api_keys_not_leaked_in_redacted():
    s = Settings(
        OLLAMA_HOST="http://localhost:11434",
        OPENAI_API_KEY="sk-secret-key-12345",
        ANTHROPIC_API_KEY="sk-ant-secret-key-12345",
    )
    redacted = s.redacted()
    assert redacted["openai_api_key"] == "***"
    assert redacted["anthropic_api_key"] == "***"
    # Must not contain the real key anywhere
    assert "sk-secret-key-12345" not in str(redacted)
    assert "sk-ant-secret-key-12345" not in str(redacted)


def test_no_key_shown_as_none():
    s = Settings(OLLAMA_HOST="http://localhost:11434")
    redacted = s.redacted()
    assert redacted["openai_api_key"] is None
    assert redacted["anthropic_api_key"] is None


def test_telemetry_disabled_by_default():
    s = Settings(OLLAMA_HOST="http://localhost:11434")
    assert s.telemetry_enabled is False
