"""
Playground — real Ollama inference with streaming.
Preserves all backend logic; adds example prompts and inline explanations.
"""
from __future__ import annotations

import streamlit as st

from src.runtimes.ollama_client import OllamaClient
from src.storage.database import init_db, save_experiment
from views._ui import page_header, section_label, info_box

# ── Page CSS ──────────────────────────────────────────────────────────────────
_CSS = """
<style>
.sl-response-box {
    background:#FFFFFF; border:1.5px solid #cde5f2; border-radius:10px;
    padding:20px 22px; min-height:260px;
    color:#263F59; font-size:14px; line-height:1.75;
}
.sl-response-empty {
    background:#EAF5FC; border:1.5px dashed #b2d5e8; border-radius:10px;
    padding:48px 24px; text-align:center;
    color:#7a97a8; font-size:13.5px; line-height:1.7;
}
.sl-example-btn {
    background:#EAF5FC; border:1px solid #cde5f2; border-radius:7px;
    padding:7px 12px; cursor:pointer; font-size:12px; color:#3d5c78;
    transition:background 0.1s, border-color 0.1s;
    white-space:nowrap; overflow:hidden; text-overflow:ellipsis;
    text-align:left; width:100%;
}
.sl-example-btn:hover { background:#d4ecf7; border-color:#72BCE8; }
.sl-perf-strip {
    display:flex; gap:16px; background:#EAF5FC; border:1.5px solid #cde5f2;
    border-radius:10px; padding:14px 20px; margin:12px 0;
}
.sl-perf-item { flex:1; }
.sl-perf-label { font-size:10px; text-transform:uppercase; letter-spacing:0.08em; color:#b0c8d6; font-weight:600; }
.sl-perf-value { font-size:1.2rem; font-weight:700; color:#263F59; margin-top:2px; }
.sl-perf-note  { font-size:11px; color:#7a97a8; margin-top:1px; }
.sl-explain {
    font-size:11.5px; color:#7a97a8; line-height:1.6; margin-top:4px;
    padding-left:2px;
}
</style>
"""

_EXAMPLES = [
    ("Explain something",   "What is machine learning, explained in simple terms for a beginner?"),
    ("Creative writing",    "Write a short haiku about autumn rain."),
    ("Practical advice",    "I need to focus better while working from home. Give me 3 practical tips."),
    ("Summarise briefly",   "In two sentences, what are the key ideas of Stoicism?"),
    ("Write code",          "Write a Python function that checks if a string is a palindrome."),
    ("Brainstorm ideas",    "Give me 5 creative names for a coffee shop that specialises in cold brew."),
]


def render():
    st.markdown(_CSS, unsafe_allow_html=True)
    page_header(
        "Playground",
        "Type a prompt and get a real response from any installed model — text generation only, powered by Ollama",
    )

    client = OllamaClient()

    if not client.is_available():
        st.error(
            "**Ollama is not running.** Start it with `ollama serve` in your terminal, then refresh.",
            icon="⚠️",
        )
        return

    models = client.model_names()
    if not models:
        st.warning(
            "No models installed. Run `ollama pull llama3.2:3b` in your terminal to get a small 3B model.",
            icon="📥",
        )
        return

    # ── Two-pane layout ───────────────────────────────────────────────────────
    ctrl, out = st.columns([2, 3], gap="large")

    with ctrl:
        section_label("Model")
        selected_model = st.selectbox(
            "Model",
            models,
            label_visibility="collapsed",
            help="Select which Ollama model to generate text with.",
        )

        section_label("Generation Settings")
        temperature = st.slider(
            "Temperature",
            0.0, 2.0, 0.7, 0.05,
            help="Controls randomness. 0 = deterministic. 1+ = more creative.",
        )
        st.markdown(
            '<div class="sl-explain">'
            '<strong>0.0–0.3</strong> = focused, predictable answers.<br>'
            '<strong>0.7–1.0</strong> = balanced creativity.<br>'
            '<strong>1.5+</strong> = experimental, may be incoherent.'
            '</div>',
            unsafe_allow_html=True,
        )

        col_a, col_b = st.columns(2)
        max_tokens = col_a.number_input(
            "Max tokens", 0, 4096, 0, step=64,
            help="Maximum number of tokens to generate. 0 = model default (usually 2048+).",
        )
        use_stream = col_b.checkbox(
            "Stream",
            value=True,
            help="When on, text appears word-by-word as it's generated rather than all at once.",
        )

        section_label("System Prompt")
        st.markdown(
            '<div class="sl-explain" style="margin-bottom:6px;">'
            'Instructions that shape the model\'s behaviour for the whole conversation.'
            '</div>',
            unsafe_allow_html=True,
        )
        system_prompt = st.text_area(
            "system",
            value="You are a helpful AI assistant.",
            height=80,
            label_visibility="collapsed",
        )

        section_label("User Prompt")
        # Example prompts
        st.markdown(
            '<div style="font-size:11.5px;color:#7a97a8;margin-bottom:6px;">Try an example:</div>',
            unsafe_allow_html=True,
        )
        ex_cols = st.columns(2)
        for i, (ex_label, ex_text) in enumerate(_EXAMPLES):
            with ex_cols[i % 2]:
                if st.button(ex_label, key=f"ex_{i}", use_container_width=True,
                             help=ex_text[:80]):
                    st.session_state["_example_prompt"] = ex_text

        default_prompt = st.session_state.pop("_example_prompt", "")
        user_prompt = st.text_area(
            "prompt",
            value=default_prompt,
            height=140,
            placeholder="Type your prompt here, or click an example above…",
            label_visibility="collapsed",
        )

        run_clicked = st.button("▶  Generate", type="primary", use_container_width=True)

    with out:
        section_label("Response")
        st.markdown(
            '<div class="sl-explain" style="margin-bottom:10px;">'
            'This is <strong>text generation</strong> — the model predicts the most likely '
            'continuation of your prompt. It does not browse the web, run code, or generate images.'
            '</div>',
            unsafe_allow_html=True,
        )

        if run_clicked:
            if not user_prompt.strip():
                st.warning("Please enter a prompt above.")
            else:
                response_box = st.empty()
                result_response = ""
                result_stats: dict = {}

                with st.spinner("Generating…"):
                    if use_stream:
                        full_response = ""
                        try:
                            for token, stats in client.generate_stream(
                                model=selected_model,
                                prompt=user_prompt,
                                system=system_prompt,
                                temperature=temperature,
                                max_tokens=int(max_tokens) if max_tokens > 0 else None,
                            ):
                                full_response += token
                                response_box.markdown(
                                    f'<div class="sl-response-box">{full_response}▌</div>',
                                    unsafe_allow_html=True,
                                )
                                if stats:
                                    result_stats = stats
                        except Exception as e:
                            st.error(f"Streaming error: {e}")
                        else:
                            response_box.markdown(
                                f'<div class="sl-response-box">{full_response}</div>',
                                unsafe_allow_html=True,
                            )
                            result_response = full_response
                    else:
                        result = client.generate(
                            model=selected_model,
                            prompt=user_prompt,
                            system=system_prompt,
                            temperature=temperature,
                            max_tokens=int(max_tokens) if max_tokens > 0 else None,
                        )
                        if result.error:
                            st.error(f"Inference error: {result.error}")
                        else:
                            response_box.markdown(
                                f'<div class="sl-response-box">{result.response}</div>',
                                unsafe_allow_html=True,
                            )
                            result_response = result.response
                            result_stats = result.to_dict()

                # ── Performance strip ─────────────────────────────────────────
                if result_stats:
                    section_label("Performance")

                    dur = result_stats.get("total_duration_s", 0)
                    toks = result_stats.get("eval_tokens") or "—"
                    tps = result_stats.get("tokens_per_second", 0)
                    ttft = result_stats.get("time_to_first_token_s")

                    tps_note = (
                        "great for CPU-only" if tps > 15
                        else "normal for large models" if tps > 5
                        else "slow — consider a smaller model"
                    )
                    ttft_note = "time before first word appeared" if ttft else "non-streaming"

                    st.markdown(
                        f'<div class="sl-perf-strip">'
                        f'<div class="sl-perf-item">'
                        f'<div class="sl-perf-label">Duration</div>'
                        f'<div class="sl-perf-value">{dur:.2f}s</div>'
                        f'<div class="sl-perf-note">total generation time</div>'
                        f'</div>'
                        f'<div class="sl-perf-item">'
                        f'<div class="sl-perf-label">Tokens</div>'
                        f'<div class="sl-perf-value">{toks}</div>'
                        f'<div class="sl-perf-note">words generated (approx)</div>'
                        f'</div>'
                        f'<div class="sl-perf-item">'
                        f'<div class="sl-perf-label">Tokens / sec</div>'
                        f'<div class="sl-perf-value">{tps:.1f}</div>'
                        f'<div class="sl-perf-note">{tps_note}</div>'
                        f'</div>'
                        f'<div class="sl-perf-item">'
                        f'<div class="sl-perf-label">TTFT</div>'
                        f'<div class="sl-perf-value">{f"{ttft:.3f}s" if ttft else "—"}</div>'
                        f'<div class="sl-perf-note">{ttft_note}</div>'
                        f'</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

                    # Save form
                    section_label("Save this Experiment")
                    sc1, sc2 = st.columns([3, 1])
                    exp_name = sc1.text_input(
                        "name",
                        placeholder="e.g. summarization-test-1",
                        label_visibility="collapsed",
                    )
                    if sc2.button("Save", type="secondary"):
                        if exp_name.strip():
                            init_db()
                            exp_id = save_experiment(
                                name=exp_name.strip(),
                                model=selected_model,
                                runtime="ollama",
                                system_prompt=system_prompt,
                                user_prompt=user_prompt,
                                temperature=temperature,
                                max_tokens=int(max_tokens) if max_tokens > 0 else None,
                                raw_response=result_response,
                                perf_metrics=result_stats,
                            )
                            st.success(f"Saved as experiment #{exp_id}")
                        else:
                            st.warning("Enter a name first.")

                st.session_state["last_response"] = result_response
                st.session_state["last_stats"] = result_stats

        else:
            st.markdown(
                '<div class="sl-response-empty">'
                '✨ Your response will appear here.<br>'
                '<span style="font-size:12.5px;">Choose a model, type a prompt on the left, then click <strong>Generate</strong>.</span>'
                '</div>',
                unsafe_allow_html=True,
            )
