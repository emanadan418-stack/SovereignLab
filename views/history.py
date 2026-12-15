"""
Experiment History — SQLite-backed, with CSV/JSON/Markdown export.
Improved layout: card-based summary + clean detail view.
All backend logic preserved.
"""
from __future__ import annotations

import json
import pandas as pd
import streamlit as st

from src.storage.database import init_db, list_experiments, get_experiment
from src.exports.exporter import to_csv, to_json, to_markdown
from views._ui import page_header, section_label, empty_state

_CSS = """
<style>
.sl-exp-summary-row {
    display:flex; align-items:center; gap:14px;
    padding:11px 16px; border-bottom:1px solid #cde5f2;
    transition:background 0.1s;
}
.sl-exp-summary-row:hover { background:#EAF5FC; }
.sl-exp-summary-row:last-child { border-bottom:none; }
.sl-exp-name { flex:2; font-size:13.5px; font-weight:600; color:#263F59; }
.sl-exp-model { flex:1.5; font-size:12.5px; color:#7a97a8; font-family:monospace; }
.sl-exp-ds { min-width:90px; }
.sl-exp-tps { min-width:60px; text-align:right; font-weight:600; }
.sl-exp-ts { min-width:72px; text-align:right; font-size:11.5px; color:#b0c8d6; }
.sl-type-pill {
    display:inline-block; background:#EAF5FC; border:1px solid #cde5f2;
    border-radius:5px; padding:2px 8px; font-size:11px; color:#3d5c78;
    white-space:nowrap;
}
.sl-detail-row {
    display:flex; justify-content:space-between;
    padding:8px 0; border-bottom:1px solid #cde5f2;
    font-size:13px;
}
.sl-detail-row:last-child { border-bottom:none; }
</style>
"""


def render():
    st.markdown(_CSS, unsafe_allow_html=True)
    page_header(
        "Experiment History",
        "All saved experiments stored locally in SQLite — never sent anywhere",
    )

    init_db()
    experiments = list_experiments()

    if not experiments:
        empty_state(
            "No experiments yet.",
            "Use the <strong>Playground</strong> to run a prompt, then save it. "
            "Or run an <strong>Evaluation</strong> and save the results.",
        )
        return

    # ── Summary table ─────────────────────────────────────────────────────────
    section_label(f"All Experiments  ·  {len(experiments)} total")

    summary_rows = []
    for exp in experiments:
        perf = exp.get("perf_metrics", {}) or {}
        tps_raw = perf.get("tokens_per_second") if isinstance(perf, dict) else None
        summary_rows.append({
            "#":        exp["id"],
            "Name":     exp["name"],
            "Created":  exp["created_at"][:16].replace("T", " "),
            "Model":    (exp.get("model") or "—")[:30],
            "Type":     exp.get("dataset") or "inference",
            "Runtime":  exp.get("runtime") or "—",
            "Tok/s":    f"{tps_raw:.1f}" if tps_raw else "—",
        })

    df = pd.DataFrame(summary_rows)
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "#":       st.column_config.NumberColumn(width="small"),
            "Name":    st.column_config.TextColumn(width="large"),
            "Created": st.column_config.TextColumn(width="medium"),
            "Model":   st.column_config.TextColumn(width="large"),
        },
    )

    # ── Detail view ───────────────────────────────────────────────────────────
    section_label("Experiment Detail")
    exp_ids = [e["id"] for e in experiments]
    selected_id = st.selectbox(
        "Select an experiment to inspect",
        exp_ids,
        format_func=lambda x: f"#{x} — {next((e['name'] for e in experiments if e['id'] == x), '')}",
        label_visibility="visible",
    )
    exp = get_experiment(selected_id)
    if exp:
        d1, d2 = st.columns(2, gap="large")

        with d1:
            st.markdown(
                '<div style="background:#EAF5FC;border:1.5px solid #cde5f2;border-radius:10px;padding:4px 16px;">'
                + "".join(
                    f'<div class="sl-detail-row">'
                    f'<span style="color:#7a97a8;">{label}</span>'
                    f'<span style="color:#263F59;font-weight:{"600" if bold else "400"};'
                    f'font-family:{"monospace" if mono else "inherit"};'
                    f'font-size:{"12.5px" if mono else "13px"};">{value}</span>'
                    f'</div>'
                    for label, value, bold, mono in [
                        ("Model",       exp.get("model") or "—",                    True,  True),
                        ("Runtime",     exp.get("runtime") or "—",                  False, False),
                        ("Dataset",     exp.get("dataset") or "—",                  False, False),
                        ("Subset",      exp.get("subset") or "—",                   False, False),
                    ]
                )
                + "</div>",
                unsafe_allow_html=True,
            )

        with d2:
            st.markdown(
                '<div style="background:#EAF5FC;border:1.5px solid #cde5f2;border-radius:10px;padding:4px 16px;">'
                + "".join(
                    f'<div class="sl-detail-row">'
                    f'<span style="color:#7a97a8;">{label}</span>'
                    f'<span style="color:#263F59;font-weight:{"600" if bold else "400"};">{value}</span>'
                    f'</div>'
                    for label, value, bold in [
                        ("Temperature", str(exp.get("temperature") or "—"),        False),
                        ("Max tokens",  str(exp.get("max_tokens") or "default"),   False),
                        ("Created",     (exp.get("created_at", "")[:19]).replace("T", " "), False),
                    ]
                )
                + "</div>",
                unsafe_allow_html=True,
            )

        # Content expanders
        if exp.get("system_prompt"):
            with st.expander("System prompt"):
                st.code(exp["system_prompt"], language=None)
        if exp.get("user_prompt"):
            with st.expander("User prompt"):
                st.code(exp["user_prompt"], language=None)
        if exp.get("raw_response"):
            with st.expander("Response"):
                st.markdown(
                    f'<div style="color:#263F59;font-size:13.5px;line-height:1.75;">'
                    f'{exp["raw_response"][:3000]}</div>',
                    unsafe_allow_html=True,
                )

        perf = exp.get("perf_metrics", {})
        scores = exp.get("eval_scores", {})
        if perf or scores:
            p1, p2 = st.columns(2)
            if perf and isinstance(perf, dict) and perf:
                with p1.expander("Performance metrics"):
                    st.json(perf)
            if scores and isinstance(scores, dict) and scores:
                with p2.expander("Evaluation scores"):
                    st.json(scores)

        errs = exp.get("errors", [])
        if errs and isinstance(errs, list) and errs:
            st.warning(f"Recorded errors: {errs}")

    # ── Export ────────────────────────────────────────────────────────────────
    section_label("Export All Experiments")
    st.caption(f"Download all {len(experiments)} experiment{'s' if len(experiments) != 1 else ''} in your preferred format.")
    ex1, ex2, ex3, _ = st.columns([1, 1, 1, 2])
    ex1.download_button(
        "⬇️  CSV",
        to_csv(experiments),
        "experiments.csv",
        "text/csv",
        help="Spreadsheet format, opens in Excel or Google Sheets.",
    )
    ex2.download_button(
        "⬇️  JSON",
        to_json(experiments),
        "experiments.json",
        "application/json",
        help="Full structured data for programmatic use.",
    )
    ex3.download_button(
        "⬇️  Markdown",
        to_markdown(experiments),
        "experiments.md",
        "text/markdown",
        help="Human-readable report.",
    )
