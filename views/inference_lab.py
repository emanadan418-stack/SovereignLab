"""
Inference Lab — real latency and concurrency measurements.
Preserves all backend logic; adds metric explanations and cleaner UI.
"""
from __future__ import annotations

import streamlit as st
import pandas as pd

from src.runtimes.ollama_client import OllamaClient
from src.inference.load_tester import run_load_test
from src.storage.database import init_db, save_experiment
from views._ui import page_header, section_label, info_box

_CSS = """
<style>
.sl-metric-card {
    background:#EAF5FC; border:1.5px solid #cde5f2; border-radius:10px;
    padding:16px 18px; text-align:center;
}
.sl-metric-label {
    font-size:10px; text-transform:uppercase; letter-spacing:0.1em;
    color:#b0c8d6; font-weight:700; margin-bottom:4px;
}
.sl-metric-value { font-size:1.6rem; font-weight:700; color:#263F59; }
.sl-metric-explain { font-size:11.5px; color:#7a97a8; margin-top:4px; line-height:1.5; }
</style>
"""


def render():
    st.markdown(_CSS, unsafe_allow_html=True)
    page_header(
        "Inference Lab",
        "Measure real latency, throughput and tokens/sec under repeated load",
    )

    client = OllamaClient()
    if not client.is_available():
        st.error("Ollama is not running. Start it with `ollama serve` then refresh.", icon="⚠️")
        return

    models = client.model_names()
    if not models:
        st.warning("No models installed. Run `ollama pull llama3.2:3b` first.", icon="📥")
        return

    info_box(
        "<strong>What does this measure?</strong> This lab sends the same prompt multiple times and "
        "records how long each request takes. <strong>Latency</strong> = how long each response "
        "takes. <strong>Throughput</strong> = how many requests complete per minute. "
        "<strong>Tokens/sec</strong> = how fast the model generates text. "
        "All measurements are client-side wall-clock time — Ollama processes CPU requests "
        "sequentially, so concurrency &gt; 1 adds queueing time."
    )

    # ── Config ────────────────────────────────────────────────────────────────
    section_label("Test Configuration")

    c0, c1, c2 = st.columns([3, 1, 1])
    selected_model = c0.selectbox("Model", models, label_visibility="visible")
    n_requests = c1.number_input(
        "Requests",
        1, 10, 3, step=1,
        help="Total number of times to send the prompt.",
    )
    concurrency = c2.number_input(
        "Concurrency",
        1, 4, 1, step=1,
        help="How many requests to send simultaneously. On CPU, Ollama queues them — higher concurrency measures total throughput.",
    )

    c3, c4 = st.columns(2)
    timeout = c3.number_input("Timeout (s)", 10, 300, 90, step=10,
                               help="Abort a request if it takes longer than this.")
    temperature = c4.number_input("Temperature", 0.0, 1.0, 0.0, 0.1,
                                   help="Use 0 for consistent, comparable results.")

    prompt = st.text_area(
        "Test prompt",
        value="What is the capital of France? Answer in one sentence.",
        height=72,
    )

    if st.button("▶  Run Load Test", type="primary"):
        if not prompt.strip():
            st.warning("Enter a test prompt.")
            return

        with st.spinner(
            f"Running {n_requests} request{'s' if n_requests > 1 else ''} "
            f"(concurrency = {concurrency})…"
        ):
            result = run_load_test(
                model=selected_model,
                prompt=prompt,
                concurrency=int(concurrency),
                n_requests=int(n_requests),
                temperature=float(temperature),
                timeout_s=float(timeout),
                ollama_host=client.host,
            )

        # ── Metric grid ───────────────────────────────────────────────────────
        section_label("Results")

        m = [
            ("Successful",  f"{result.successful}/{result.total_requests}",
             "requests that completed without error"),
            ("Avg latency",  f"{result.avg_latency_s:.2f}s",
             "average time per request"),
            ("Min latency",  f"{result.min_latency_s:.2f}s",
             "fastest single request"),
            ("Max latency",  f"{result.max_latency_s:.2f}s",
             "slowest single request"),
            ("Req/min",      f"{result.requests_per_minute:.1f}",
             "requests completed per minute"),
            ("Avg tok/s",    f"{result.avg_tps:.1f}",
             "average tokens per second"),
        ]

        cols = st.columns(6, gap="small")
        for i, (label, value, explain) in enumerate(m):
            with cols[i]:
                st.markdown(
                    f'<div class="sl-metric-card">'
                    f'<div class="sl-metric-label">{label}</div>'
                    f'<div class="sl-metric-value">{value}</div>'
                    f'<div class="sl-metric-explain">{explain}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

        if result.ram_before_gb and result.ram_after_gb:
            diff = result.ram_after_gb - result.ram_before_gb
            sign = "+" if diff >= 0 else ""
            st.markdown(
                f'<div style="margin-top:12px;font-size:13px;color:#546e82;">'
                f'RAM change during test: <strong style="color:#263F59;">{sign}{diff:.2f} GB</strong>'
                f'  ·  Total wall time: <strong style="color:#263F59;">{result.total_wall_time_s:.2f}s</strong>'
                f'</div>',
                unsafe_allow_html=True,
            )

        # Interpretation
        tps = result.avg_tps
        if tps > 0:
            if tps > 20:
                interp = "🟢 Fast — this model runs well on your hardware."
            elif tps > 8:
                interp = "🟡 Moderate — usable but noticeable generation delay."
            else:
                interp = "🔴 Slow — consider a smaller or more quantised model."
            st.info(interp)

        if result.errors:
            with st.expander(f"⚠️  {len(result.errors)} error(s)"):
                for e in result.errors[:5]:
                    st.code(e)

        # ── Save ──────────────────────────────────────────────────────────────
        section_label("Save Result")
        sc, sb = st.columns([3, 1])
        exp_name = sc.text_input(
            "Experiment name",
            placeholder="load-test-1",
            key="lt_name",
            label_visibility="collapsed",
        )
        if sb.button("Save", key="lt_save", type="secondary") and exp_name.strip():
            init_db()
            save_experiment(
                name=exp_name.strip(),
                model=selected_model,
                user_prompt=prompt,
                temperature=float(temperature),
                perf_metrics=result.to_dict(),
            )
            st.success("Saved to History!")
