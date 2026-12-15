"""
Model Comparison — run identical prompts across multiple models.
Preserves all backend logic; improves layout and adds explanations.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from src.runtimes.ollama_client import OllamaClient
from src.storage.database import init_db, save_experiment
from views._ui import page_header, section_label, info_box

_CSS = """
<style>
.sl-fastest-badge {
    display:inline-block; background:#e6f7f1; border:1px solid #b6e8d7;
    border-radius:6px; padding:4px 12px; color:#2a9d7f; font-size:13px;
    font-weight:600;
}
.sl-response-card {
    background:#FFFFFF; border:1.5px solid #cde5f2; border-radius:10px;
    padding:16px 18px; color:#263F59; font-size:13.5px; line-height:1.75;
}
</style>
"""


def render():
    st.markdown(_CSS, unsafe_allow_html=True)
    page_header(
        "Model Comparison",
        "Send the same prompt to multiple models at once and compare their responses and speed",
    )

    client = OllamaClient()
    if not client.is_available():
        st.error("Ollama is not running. Start it with `ollama serve` then refresh.", icon="⚠️")
        return

    all_models = client.model_names()
    if not all_models:
        st.warning("No models installed. Run `ollama pull llama3.2:3b` first.", icon="📥")
        return

    info_box(
        "<strong>How it works:</strong> You write one prompt, and SovereignLab sends it to each "
        "selected model in sequence. You get responses and timing data side-by-side — "
        "useful for choosing which model fits your use case."
    )

    # ── Config ────────────────────────────────────────────────────────────────
    section_label("Configuration")

    selected = st.multiselect(
        "Models to compare",
        all_models,
        default=all_models[:min(2, len(all_models))],
        placeholder="Select two or more models…",
    )

    cfg1, cfg2 = st.columns(2)
    temperature = cfg1.number_input(
        "Temperature", 0.0, 2.0, 0.0, 0.1,
        help="0 = deterministic — best for fair comparison.",
    )
    max_tokens = cfg2.number_input(
        "Max tokens per response", 0, 1024, 200, 32,
        help="Keep this equal across models for a fair comparison.",
    )

    system_prompt = st.text_input(
        "System prompt",
        value="You are a helpful assistant.",
    )
    prompt = st.text_area(
        "Prompt — identical for all selected models",
        height=100,
        placeholder="Enter a prompt to send to all models at once…",
    )

    if not selected:
        st.info("Select at least one model above to begin.")
        return

    if st.button(
        f"▶  Compare {len(selected)} model{'s' if len(selected) != 1 else ''}",
        type="primary",
        disabled=not selected,
    ):
        if not prompt.strip():
            st.warning("Enter a prompt above.")
            return

        rows = []
        full_responses: dict[str, str] = {}
        prog = st.progress(0)
        for idx, mdl in enumerate(selected):
            with st.spinner(f"Running {mdl} ({idx+1}/{len(selected)})…"):
                res = client.generate(
                    model=mdl, prompt=prompt, system=system_prompt,
                    temperature=temperature,
                    max_tokens=int(max_tokens) if max_tokens > 0 else None,
                )
            rows.append({
                "Model": mdl,
                "Time (s)": round(res.total_duration_s, 2),
                "Tokens": res.eval_tokens,
                "Tok/s": round(res.tokens_per_second, 1),
                "Load (s)": round(res.load_duration_s, 2),
                "Error": res.error or "",
            })
            full_responses[mdl] = res.response
            prog.progress((idx + 1) / len(selected))

        # ── Results table ─────────────────────────────────────────────────────
        section_label("Speed Comparison")
        df = pd.DataFrame(rows)
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Model":    st.column_config.TextColumn(width="large"),
                "Time (s)": st.column_config.NumberColumn(format="%.2f",
                             help="Total generation time in seconds. Lower is faster."),
                "Tok/s":    st.column_config.NumberColumn(format="%.1f",
                             help="Tokens generated per second. Higher is faster."),
                "Load (s)": st.column_config.NumberColumn(format="%.2f",
                             help="Time to load the model weights into memory."),
            },
        )

        valid = [r for r in rows if not r["Error"]]
        if valid:
            fastest = min(valid, key=lambda x: x["Time (s)"])
            st.markdown(
                f'<span class="sl-fastest-badge">⚡ Fastest: {fastest["Model"]} '
                f'— {fastest["Time (s)"]}s</span>',
                unsafe_allow_html=True,
            )

        # ── Responses ─────────────────────────────────────────────────────────
        section_label("Responses")
        st.caption("Read and compare what each model said for the same prompt.")

        if len(full_responses) <= 2:
            # Side-by-side for 2 models
            resp_cols = st.columns(len(full_responses), gap="medium")
            for i, (mdl, resp) in enumerate(full_responses.items()):
                with resp_cols[i]:
                    st.markdown(f"**{mdl}**")
                    st.markdown(
                        f'<div class="sl-response-card">{resp or "_No response_"}</div>',
                        unsafe_allow_html=True,
                    )
        else:
            for mdl, resp in full_responses.items():
                with st.expander(f"📝  {mdl}"):
                    st.markdown(resp or "_No response_")

        # ── Export + Save ─────────────────────────────────────────────────────
        section_label("Export & Save")
        ex1, _ = st.columns([1, 3])
        ex1.download_button(
            "⬇️  Export CSV",
            df.to_csv(index=False),
            "comparison.csv",
            "text/csv",
        )

        sc, sb = st.columns([3, 1])
        exp_name = sc.text_input(
            "Save as",
            placeholder="model-comparison-1",
            key="cmp_name",
            label_visibility="collapsed",
        )
        if sb.button("Save", key="cmp_save", type="secondary") and exp_name.strip():
            import json
            init_db()
            save_experiment(
                name=exp_name.strip(),
                model=",".join(selected),
                user_prompt=prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=int(max_tokens) if max_tokens > 0 else None,
                raw_response=json.dumps(rows),
                perf_metrics={"models_compared": len(selected)},
            )
            st.success("Saved to History!")
