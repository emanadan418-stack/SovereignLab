"""
Evaluations — real benchmark runs on small CPU-feasible subsets.
Adds plain-language explanations of what each benchmark measures.
All backend logic preserved.
"""
from __future__ import annotations

import streamlit as st

from src.runtimes.ollama_client import OllamaClient
from src.evaluation.datasets import (
    load_custom_benchmark,
    load_billsum_subset,
    load_pubmedqa_subset,
    score_custom_response,
)
from src.evaluation.metrics import compute_rouge, compute_accuracy
from src.storage.database import init_db, save_experiment
from views._ui import page_header, section_label, info_box

# ── Benchmark cards CSS ───────────────────────────────────────────────────────
_CSS = """
<style>
.sl-bench-card {
    background:#EAF5FC; border:1.5px solid #cde5f2; border-radius:10px;
    padding:16px 20px; cursor:pointer;
    transition:border-color 0.1s, box-shadow 0.1s;
}
.sl-bench-card.active {
    border-color:#72BCE8; box-shadow:0 2px 10px rgba(114,188,232,0.2);
    background:#FFFFFF;
}
.sl-bench-title { font-size:14px; font-weight:700; color:#263F59; margin-bottom:4px; }
.sl-bench-desc  { font-size:12px; color:#546e82; line-height:1.6; }
.sl-bench-pill  {
    display:inline-block; background:white; border:1px solid #cde5f2;
    border-radius:5px; padding:2px 8px; font-size:11px; color:#3d5c78;
    margin-top:8px;
}
.sl-score-row {
    display:flex; align-items:center; gap:14px; padding:9px 0;
    border-bottom:1px solid #cde5f2;
}
.sl-score-row:last-child { border-bottom:none; }
</style>
"""


def render():
    st.markdown(_CSS, unsafe_allow_html=True)
    page_header(
        "Evaluations",
        "Run standardised benchmarks to measure model quality — results are real but small-sample estimates",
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
        "<strong>What is a benchmark?</strong> A benchmark is a standardised set of tasks with known "
        "correct answers. By running a model on these tasks, you can measure how accurately it performs. "
        "Because running full benchmarks on CPU takes a long time, SovereignLab uses small subsets — "
        "results are labelled as estimates, not official scores."
    )

    # ── Config ────────────────────────────────────────────────────────────────
    section_label("Choose a Benchmark")

    benches = {
        "Custom Instruction-Following": {
            "icon": "✅",
            "desc": "5 built-in tasks testing instruction adherence, structured output, "
                    "information extraction and reasoning. No download required.",
            "pill": "5 tasks · local · no download",
        },
        "BillSum (Legal Summarisation)": {
            "icon": "⚖️",
            "desc": "Summarise US Congressional bills. Measured with ROUGE — a metric that "
                    "compares how much of the reference summary appears in the model's output.",
            "pill": "ROUGE-1/2/L · HuggingFace · ~50 MB download",
        },
        "PubMedQA (Biomedical QA)": {
            "icon": "🔬",
            "desc": "Answer yes/no/maybe questions about biomedical research abstracts. "
                    "Measured with accuracy — the fraction answered correctly.",
            "pill": "accuracy · HuggingFace · ~10 MB download",
        },
    }

    bench_names = list(benches.keys())
    b1, b2, b3 = st.columns(3, gap="medium")
    bench_cols = [b1, b2, b3]
    bench_type = st.radio(
        "Benchmark",
        bench_names,
        label_visibility="collapsed",
        horizontal=True,
    )

    for i, (name, info) in enumerate(benches.items()):
        active = "active" if name == bench_type else ""
        bench_cols[i].markdown(
            f'<div class="sl-bench-card {active}">'
            f'<div class="sl-bench-title">{info["icon"]}  {name}</div>'
            f'<div class="sl-bench-desc">{info["desc"]}</div>'
            f'<span class="sl-bench-pill">{info["pill"]}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

    # Model selector
    cfg_c1, cfg_c2 = st.columns([2, 1])
    selected_model = cfg_c2.selectbox("Model", models, label_visibility="visible")

    st.markdown("---")

    if bench_type == "Custom Instruction-Following":
        _run_custom(client, selected_model)
    elif bench_type == "BillSum (Legal Summarisation)":
        _run_billsum(client, selected_model)
    elif bench_type == "PubMedQA (Biomedical QA)":
        _run_pubmedqa(client, selected_model)


def _run_custom(client: OllamaClient, model: str):
    section_label("Custom Instruction-Following")
    info_box(
        "This benchmark tests whether the model follows explicit instructions: "
        "output formatting, counting, extraction and logical consistency. "
        "Each item has a known expected pattern — responses are checked automatically."
    )

    items = load_custom_benchmark()
    temperature = st.slider("Temperature", 0.0, 1.0, 0.0, 0.05, key="cf_temp",
                            help="Use 0 for deterministic, comparable results.")

    if st.button("▶  Run Custom Benchmark", type="primary"):
        results = []
        progress = st.progress(0)
        for i, item in enumerate(items):
            with st.spinner(f"Running item {i+1} of {len(items)}…"):
                res = client.generate(model=model, prompt=item["prompt"], temperature=temperature, max_tokens=200)
            score = score_custom_response(item, res.response)
            results.append({
                "ID": item["id"],
                "Category": item["category"],
                "Prompt": item["prompt"][:55] + "…",
                "Result": "✅ Pass" if score["passed"] else "❌ Fail",
                "Reason": score["reason"],
                "s": f"{res.total_duration_s:.1f}",
                "TPS": f"{res.tokens_per_second:.0f}",
            })
            progress.progress((i + 1) / len(items))

        passed = sum(1 for r in results if "Pass" in r["Result"])
        pct = passed / len(results) * 100

        section_label("Results")
        m1, m2 = st.columns(2)
        m1.metric("Passed", f"{passed}/{len(results)}")
        m2.metric("Pass Rate", f"{pct:.0f}%")
        st.warning(
            "5-item sample — useful for quick checks but not a statistically valid benchmark.",
            icon="⚠️",
        )

        import pandas as pd
        st.dataframe(pd.DataFrame(results), use_container_width=True, hide_index=True)

        _save_form(
            key_prefix="cf",
            default_name="custom-bench-1",
            save_fn=lambda name: (
                init_db(),
                __import__("src.storage.database", fromlist=["save_experiment"]).save_experiment(
                    name=name, model=model,
                    dataset="custom_instruction_following", subset="5-items",
                    temperature=temperature,
                    raw_response=__import__("json").dumps([{"id": r["ID"], "result": r["Result"]} for r in results]),
                    eval_scores={"passed": passed, "total": len(items), "pct": passed / len(items)},
                ),
            ),
        )


def _run_billsum(client: OllamaClient, model: str):
    section_label("BillSum — Legal Summarisation")
    info_box(
        "<strong>ROUGE</strong> (Recall-Oriented Understudy for Gisting Evaluation) measures how "
        "much of the reference summary appears in the model's output. "
        "<strong>ROUGE-1</strong> = single-word overlap, "
        "<strong>ROUGE-2</strong> = two-word phrase overlap, "
        "<strong>ROUGE-L</strong> = longest matching sequence. "
        "Scores range from 0 to 1 — higher is better. Good summarisation models score 0.4+."
    )

    c1, c2 = st.columns(2)
    n = c1.slider("Number of bills to summarise", 1, 5, 2, key="bs_n",
                  help="More items = more reliable estimate but longer runtime.")
    temperature = c2.slider("Temperature", 0.0, 1.0, 0.0, 0.05, key="bs_temp")

    consent = st.checkbox(
        "I agree to download BillSum from HuggingFace (~50 MB, cached after first run)"
    )
    if not consent:
        st.caption("Tick the box above to enable downloading the dataset.")
        return

    if st.button("▶  Run BillSum Evaluation", type="primary"):
        with st.spinner("Downloading / loading BillSum dataset…"):
            items = load_billsum_subset(n=n, consent=True)
        if not items:
            st.error("Could not load BillSum. Check your internet connection.")
            return

        predictions, references = [], []
        progress = st.progress(0)
        for i, item in enumerate(items):
            prompt = f"Summarise the following bill in 2–3 sentences:\n\n{item['text'][:1500]}"
            with st.spinner(f"Summarising bill {i+1} of {len(items)}…"):
                res = client.generate(model=model, prompt=prompt, temperature=temperature, max_tokens=256)
            predictions.append(res.response)
            references.append(item["summary"])
            progress.progress((i + 1) / len(items))

        scores = compute_rouge(predictions, references)
        st.warning(
            f"Small sample ({n} bill{'s' if n > 1 else ''}) — treat as a rough estimate, not an official score.",
            icon="⚠️",
        )

        section_label("ROUGE Scores")
        s1, s2, s3 = st.columns(3)
        s1.metric("ROUGE-1", f"{scores.get('rouge1', 0):.4f}",
                  help="Single-word overlap between prediction and reference.")
        s2.metric("ROUGE-2", f"{scores.get('rouge2', 0):.4f}",
                  help="Two-word phrase overlap.")
        s3.metric("ROUGE-L", f"{scores.get('rougeL', 0):.4f}",
                  help="Longest common subsequence overlap.")
        st.caption(f"n = {scores.get('n_samples', 0)} sample(s)")

        _save_form(
            key_prefix="bs",
            default_name="billsum-eval-1",
            save_fn=lambda name: (
                init_db(),
                __import__("src.storage.database", fromlist=["save_experiment"]).save_experiment(
                    name=name, model=model, dataset="billsum",
                    subset=f"{n}-items", temperature=temperature, eval_scores=scores,
                ),
            ),
        )


def _run_pubmedqa(client: OllamaClient, model: str):
    section_label("PubMedQA — Biomedical Question Answering")
    info_box(
        "<strong>Accuracy</strong> measures the fraction of questions the model answers correctly. "
        "PubMedQA questions have three possible answers: yes, no, or maybe. "
        "Random guessing would score ~33%. A strong model scores 70–80%. "
        "The model must answer with exactly one word."
    )

    c1, c2 = st.columns(2)
    n = c1.slider("Number of questions", 1, 10, 3, key="pm_n",
                  help="More items = more reliable estimate but longer runtime.")
    temperature = c2.slider("Temperature", 0.0, 1.0, 0.0, 0.05, key="pm_temp")

    consent = st.checkbox(
        "I agree to download PubMedQA from HuggingFace (~10 MB, cached after first run)"
    )
    if not consent:
        st.caption("Tick the box above to enable downloading the dataset.")
        return

    if st.button("▶  Run PubMedQA Evaluation", type="primary"):
        with st.spinner("Downloading / loading PubMedQA dataset…"):
            items = load_pubmedqa_subset(n=n, consent=True)
        if not items:
            st.error("Could not load PubMedQA. Check your internet connection.")
            return

        predictions, references = [], []
        progress = st.progress(0)
        for i, item in enumerate(items):
            prompt = (
                f"Based on the context, answer with exactly one word: yes, no, or maybe.\n\n"
                f"Context: {item['context'][:1000]}\n\nQuestion: {item['question']}\n\nAnswer:"
            )
            with st.spinner(f"Question {i+1} of {len(items)}…"):
                res = client.generate(model=model, prompt=prompt, temperature=temperature, max_tokens=10)
            pred = res.response.strip().lower().split()[0] if res.response.strip() else "unknown"
            if pred not in ("yes", "no", "maybe"):
                pred = "unknown"
            predictions.append(pred)
            references.append(item["answer"].lower())
            progress.progress((i + 1) / len(items))

        scores = compute_accuracy(predictions, references)
        st.warning(
            f"Small sample ({n} question{'s' if n > 1 else ''}) — treat as a rough estimate.",
            icon="⚠️",
        )

        section_label("Accuracy")
        a1, a2 = st.columns(2)
        a1.metric("Accuracy", f"{scores.get('accuracy', 0):.1%}",
                  help="Fraction of questions answered correctly.")
        a2.metric("Correct", f"{scores.get('n_correct', 0)} / {scores.get('n_samples', 0)}")

        import pandas as pd
        df = pd.DataFrame({"Question": [i+1 for i in range(len(predictions))],
                           "Predicted": predictions, "Reference": references,
                           "Correct": ["✅" if p == r else "❌" for p, r in zip(predictions, references)]})
        st.dataframe(df, use_container_width=True, hide_index=True)

        _save_form(
            key_prefix="pm",
            default_name="pubmedqa-eval-1",
            save_fn=lambda name: (
                init_db(),
                __import__("src.storage.database", fromlist=["save_experiment"]).save_experiment(
                    name=name, model=model, dataset="pubmedqa",
                    subset=f"{n}-items", temperature=temperature, eval_scores=scores,
                ),
            ),
        )


def _save_form(key_prefix: str, default_name: str, save_fn) -> None:
    section_label("Save Result")
    sc, sb = st.columns([3, 1])
    exp_name = sc.text_input(
        "Experiment name",
        placeholder=default_name,
        key=f"{key_prefix}_name",
        label_visibility="collapsed",
    )
    if sb.button("Save", key=f"{key_prefix}_save", type="secondary"):
        if exp_name.strip():
            save_fn(exp_name.strip())
            st.success("Saved to History!")
        else:
            st.warning("Enter a name first.")
