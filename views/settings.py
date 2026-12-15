"""Settings — configuration, privacy status, Ollama test."""
from __future__ import annotations

import streamlit as st

from src.config import get_settings
from src.runtimes.ollama_client import OllamaClient
from views._ui import page_header, section_label


def render():
    page_header("Settings", "Configuration and privacy status")

    settings = get_settings()
    redacted = settings.redacted()
    client = OllamaClient()

    left, right = st.columns([5, 5], gap="large")

    with left:
        section_label("Current Configuration")
        rows_html = ""
        for k, v in redacted.items():
            val = str(v) if v is not None else "not set"
            rows_html += (
                f'<div style="display:flex;justify-content:space-between;border-bottom:1px solid #cde5f2;'
                f'padding:8px 0;font-size:13px;">'
                f'<span style="color:#7a97a8;">{k}</span>'
                f'<span style="color:#263F59;font-family:monospace;font-size:12px;">{val}</span>'
                f'</div>'
            )
        st.markdown(
            f'<div style="background:#EAF5FC;border:1.5px solid #cde5f2;'
            f'border-radius:10px;padding:4px 16px;">{rows_html}</div>',
            unsafe_allow_html=True,
        )

        section_label("Ollama Connection")
        new_host = st.text_input("Host", value=client.host)
        if st.button("Test Connection", type="secondary"):
            test_client = OllamaClient(new_host)
            if test_client.is_available():
                ver = test_client.version()
                models = test_client.model_names()
                st.success(f"Connected — Ollama {ver} · {len(models)} models")
            else:
                st.error(f"Cannot connect to {new_host}")

    with right:
        section_label("Privacy Defaults")
        checks = [
            ("Local-first inference by default", True),
            ("No telemetry", True),
            ("No external API calls without permission", True),
            ("Datasets require download consent", True),
            ("API keys stored in .env only, never logged", True),
            ("No automatic model downloads", True),
            ("No user data uploaded automatically", True),
        ]
        rows_html2 = ""
        for label, ok in checks:
            icon = "✓" if ok else "✗"
            color = "#2a9d7f" if ok else "#c94040"
            rows_html2 += (
                f'<div style="display:flex;align-items:center;gap:10px;border-bottom:1px solid #cde5f2;'
                f'padding:9px 0;font-size:13px;">'
                f'<span style="color:{color};font-weight:700;">{icon}</span>'
                f'<span style="color:#546e82;">{label}</span>'
                f'</div>'
            )
        st.markdown(
            f'<div style="background:#EAF5FC;border:1.5px solid #cde5f2;'
            f'border-radius:10px;padding:4px 16px;">{rows_html2}</div>',
            unsafe_allow_html=True,
        )

        section_label("Fine-Tuning")
        st.markdown(
            '<div style="background:#EAF5FC;border:1.5px solid #cde5f2;border-radius:10px;'
            'padding:14px 18px;color:#546e82;font-size:13px;line-height:1.6;">'
            'Local LoRA/QLoRA training is not recommended on CPU-only hardware.<br>'
            'Use the included Colab notebook for a cloud-based workflow.<br>'
            '<code>notebooks/optional_lora_colab.ipynb</code>'
            '</div>',
            unsafe_allow_html=True,
        )

        section_label("About")
        st.markdown(
            '<div style="background:#EAF5FC;border:1.5px solid #cde5f2;border-radius:10px;'
            'padding:14px 18px;font-size:13px;line-height:1.9;color:#546e82;">'
            '<strong style="color:#263F59;">SovereignLab v0.1</strong><br>'
            'Local-first AI model experimentation studio.<br>'
            'All metrics come from real measurements — no invented numbers.'
            '</div>',
            unsafe_allow_html=True,
        )
