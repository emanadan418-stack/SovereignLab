"""
SovereignLab Home — welcoming overview with product intro and live status.
All data is real (hardware, Ollama, experiments). No fabricated values.
"""
from __future__ import annotations

import json

import psutil
import streamlit as st

from src.hardware.detector import detect_hardware, get_current_ram_usage
from src.runtimes.ollama_client import OllamaClient
from src.storage.database import init_db, list_experiments

# ── Page-level CSS ────────────────────────────────────────────────────────────

_CSS = """
<style>
/* ── Feature cards ── */
.sl-feature-card {
    background:#EAF5FC; border:1.5px solid #cde5f2; border-radius:12px;
    padding:20px 20px 16px; height:100%;
    transition:border-color 0.15s, box-shadow 0.15s;
}
.sl-feature-card:hover {
    border-color:#72BCE8; box-shadow:0 2px 12px rgba(114,188,232,0.18);
}
.sl-feature-icon { font-size:24px; margin-bottom:10px; display:block; }
.sl-feature-title {
    font-size:14px; font-weight:700; color:#263F59; margin-bottom:5px;
}
.sl-feature-desc { font-size:12.5px; color:#546e82; line-height:1.6; }

/* ── Status pill ── */
.sl-status-pill {
    display:inline-flex; align-items:center; gap:5px;
    padding:5px 12px; border-radius:20px;
    font-size:12.5px; font-weight:600;
    margin-right:8px;
}
.sl-status-ok  { background:#e6f7f1; color:#2a9d7f; border:1px solid #b6e8d7; }
.sl-status-err { background:#fce8e8; color:#c94040; border:1px solid #f4c6c6; }
.sl-status-mid { background:#fef4e9; color:#d4821a; border:1px solid #f9d9a6; }
.sl-status-info{ background:#EAF5FC; color:#3d5c78; border:1px solid #cde5f2; }

/* ── Model rows ── */
.sl-model-card {
    background:#FFFFFF; border:1.5px solid #cde5f2; border-radius:10px;
    padding:14px 18px; margin-bottom:8px;
}
.sl-model-name {
    font-size:14px; font-weight:700; color:#263F59; font-family:monospace;
    margin-bottom:8px;
}
.sl-model-fields { display:flex; flex-wrap:wrap; gap:8px; }
.sl-field {
    background:#EAF5FC; border:1px solid #cde5f2; border-radius:6px;
    padding:4px 10px; font-size:12px; color:#263F59;
}
.sl-field-label { color:#7a97a8; font-size:10.5px; font-weight:600; text-transform:uppercase; letter-spacing:0.06em; }
.sl-field-value { color:#263F59; font-weight:600; margin-top:1px; }

/* ── Quant explanation badge ── */
.sl-quant-badge {
    display:inline-block; background:#EAF5FC; border:1px solid #b2d5e8;
    border-radius:5px; padding:2px 8px; font-size:11.5px; font-weight:600;
    color:#3d5c78;
}

/* ── Size bar ── */
.sl-size-bar { height:4px; background:#cde5f2; border-radius:2px; margin:6px 0 2px; overflow:hidden; }
.sl-size-fill { height:4px; background:#72BCE8; border-radius:2px; }

/* ── Recent experiments ── */
.sl-exp-row {
    display:flex; align-items:center; gap:12px;
    padding:10px 0; border-bottom:1px solid #cde5f2;
    font-size:13px;
}
.sl-exp-row:last-child { border-bottom:none; }

/* ── Section header ── */
.sl-section {
    font-size:10.5px; text-transform:uppercase; letter-spacing:0.1em;
    font-weight:700; color:#b0c8d6; margin:28px 0 12px;
    display:flex; align-items:center; gap:10px;
}
.sl-section::after { content:""; flex:1; height:1px; background:#cde5f2; }
</style>
"""

_QUANT_NOTES = {
    "Q2": "heavily compressed — fastest, lowest quality",
    "Q3": "very compressed — fast but noticeable quality loss",
    "Q4": "4-bit — good balance of speed and quality",
    "Q5": "5-bit — better quality, slightly slower",
    "Q6": "6-bit — near full quality",
    "Q8": "8-bit — almost full precision",
    "FP16": "half precision — full quality, largest",
}


def _quant_note(q: str) -> str:
    if not q:
        return ""
    prefix = q.split("_")[0].upper()
    return _QUANT_NOTES.get(prefix, "")


def _navigate(dest: str) -> None:
    st.session_state["_pending_nav"] = dest
    st.rerun()


def _dot(ok: bool) -> str:
    color = "#2a9d7f" if ok else "#c94040"
    return (f'<span style="display:inline-block;width:7px;height:7px;border-radius:50%;'
            f'background:{color};box-shadow:0 0 4px {color}60;vertical-align:middle;margin-right:4px;"></span>')


def _build_model_usage_lookup(exps: list[dict]) -> dict:
    lookup: dict[str, dict] = {}
    for e in exps:
        model = e.get("model", "")
        if not model:
            continue
        ts = e.get("created_at", "")
        perf = e.get("perf_metrics") or {}
        if isinstance(perf, str):
            try:
                perf = json.loads(perf)
            except Exception:
                perf = {}
        tps = perf.get("tokens_per_second") if isinstance(perf, dict) else None
        entry = lookup.get(model)
        if entry is None:
            lookup[model] = {"last_ts": ts[:10] if ts else "", "last_tps": tps, "run_count": 1}
        else:
            entry["run_count"] = entry.get("run_count", 0) + 1
            if ts > entry.get("last_ts", ""):
                entry["last_ts"] = ts[:10] if ts else ""
                if tps is not None:
                    entry["last_tps"] = tps
    return lookup


# ── Sections ──────────────────────────────────────────────────────────────────

def _render_hero(hw, ram, client, ollama_ok, models):
    """Welcoming header with product description and live status."""
    n_models = len(models)
    version_str = client.version() if ollama_ok else None

    # Status pills
    ollama_pill = (
        f'<span class="sl-status-pill sl-status-ok">{_dot(True)}Ollama {version_str}</span>'
        if ollama_ok else
        f'<span class="sl-status-pill sl-status-err">{_dot(False)}Ollama offline</span>'
    )
    model_pill = (
        f'<span class="sl-status-pill sl-status-info">🗂️ {n_models} model{"s" if n_models != 1 else ""} installed</span>'
        if n_models > 0 else
        f'<span class="sl-status-pill sl-status-mid">⚠️ No models installed</span>'
    )
    mode_pill = (
        f'<span class="sl-status-pill sl-status-info">{"🖥️ GPU" if hw.gpu_available else "💻 CPU-only"}</span>'
    )

    st.markdown(
        f'<div style="background:linear-gradient(135deg,#EAF5FC 0%,#FFFFFF 60%);'
        f'border:1.5px solid #cde5f2;border-radius:14px;padding:28px 32px 24px;margin-bottom:28px;">'
        f'<div style="display:flex;align-items:flex-start;justify-content:space-between;gap:20px;">'
        f'<div style="flex:1;">'
        f'<h1 style="margin:0 0 8px;font-size:1.6rem;color:#263F59;font-weight:700;'
        f'letter-spacing:-0.03em;">Welcome to SovereignLab 🧪</h1>'
        f'<p style="margin:0 0 14px;color:#546e82;font-size:14px;line-height:1.65;max-width:600px;">'
        f'Run AI language models directly on your machine — no cloud, no subscriptions, '
        f'no data leaving your computer. Experiment freely with real local inference.'
        f'</p>'
        f'<div>{ollama_pill}{model_pill}{mode_pill}</div>'
        f'</div>'
        f'<div style="text-align:right;min-width:160px;">'
        f'<div style="font-size:11px;color:#b0c8d6;text-transform:uppercase;letter-spacing:0.08em;margin-bottom:4px;">Hardware</div>'
        f'<div style="font-size:13px;color:#546e82;line-height:1.9;">'
        f'{hw.cpu_physical_cores} cores · {hw.total_ram_gb:.0f} GB RAM<br>'
        f'{hw.os_name}'
        f'</div>'
        f'</div>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    if not ollama_ok:
        st.error(
            "**Ollama is not running.** Start it with `ollama serve` in your terminal, "
            "then refresh this page.",
            icon="⚠️",
        )
    elif n_models == 0:
        st.warning(
            "No models installed yet. Run `ollama pull llama3.2:3b` to download a 3B model (≈2 GB).",
            icon="📥",
        )


def _render_what_is_it():
    """Brief plain-language explanation of local AI."""
    with st.expander("ℹ️  What is a local AI model?", expanded=False):
        c1, c2 = st.columns(2)
        c1.markdown("""
**Large language models (LLMs)** are AI systems trained on vast amounts of text. They can answer
questions, write, summarise, translate and reason. You may know them from ChatGPT or Claude.

**Running locally** means the model runs on *your hardware* — not on a remote server. Your prompts
never leave your machine, and there are no usage fees or rate limits.

**Ollama** is the open-source runtime that downloads and runs these models. SovereignLab is a
studio built on top of Ollama to help you experiment, benchmark and compare them.
""")
        c2.markdown("""
**Why run models locally?**

- 🔒 **Privacy** — prompts stay on your machine
- 💰 **No cost** — free after model download
- ✈️ **Works offline** — no internet needed after setup
- 🔬 **Full control** — test, benchmark, compare freely
- ⚡ **Low latency** — no network round-trip

**What can you do here?**

Type a prompt → Playground · Score quality → Evaluations ·
Compare side-by-side → Comparison · Measure speed → Inference Lab
""")


def _render_feature_cards():
    """4 feature entry-point cards."""
    st.markdown('<div class="sl-section">Main Features</div>', unsafe_allow_html=True)

    features = [
        ("Playground",    "🎮", "Playground",
         "Type a prompt and get a real response from any installed model. "
         "Adjust temperature and streaming settings."),
        ("Evaluations",   "📊", "Evaluations",
         "Run standard benchmarks to measure how well models follow instructions, "
         "summarise legal text, or answer biomedical questions."),
        ("Comparison",    "⚖️",  "Comparison",
         "Send the same prompt to multiple models and see their responses and "
         "speed side-by-side."),
        ("Inference Lab", "🔬", "Inference Lab",
         "Measure real latency, throughput and tokens/sec under load. "
         "Useful for understanding how fast models run on your hardware."),
    ]

    cols = st.columns(4, gap="medium")
    for i, (label, icon, page, desc) in enumerate(features):
        with cols[i]:
            st.markdown(
                f'<div class="sl-feature-card">'
                f'<span class="sl-feature-icon">{icon}</span>'
                f'<div class="sl-feature-title">{label}</div>'
                f'<div class="sl-feature-desc">{desc}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
            if st.button(f"Open {label}", key=f"feat_{label}", use_container_width=True):
                _navigate(page)


def _render_model_registry(models, available_ram_gb: float, model_usage: dict):
    """Installed models with explained fields."""
    n = len(models)
    total_gb = sum(m.size_gb or 0 for m in models)
    st.markdown(
        f'<div class="sl-section">Your Installed Models'
        f'<span style="margin-left:8px;font-size:11px;color:#7a97a8;text-transform:none;letter-spacing:0;">'
        f'{n} model{"s" if n != 1 else ""} · {total_gb:.1f} GB total</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    if not models:
        st.markdown(
            '<div style="background:#EAF5FC;border:1.5px dashed #b2d5e8;border-radius:10px;'
            'padding:32px 24px;text-align:center;">'
            '<div style="color:#7a97a8;font-size:14px;">No models installed yet.</div>'
            '<div style="color:#b0c8d6;font-size:12.5px;margin-top:8px;">'
            'Run <code>ollama pull llama3.2:3b</code> in your terminal to get started.'
            '</div>'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    # Field explanation row
    st.markdown(
        '<div style="display:flex;gap:8px;padding:0 2px 10px;flex-wrap:wrap;">'
        '<span style="font-size:11.5px;color:#7a97a8;">Field guide:</span>'
        '<span style="font-size:11.5px;color:#546e82;"><strong>Size</strong> = disk & RAM needed</span>'
        '<span style="color:#cde5f2;">·</span>'
        '<span style="font-size:11.5px;color:#546e82;"><strong>Quant</strong> = compression level (Q4 = good balance)</span>'
        '<span style="color:#cde5f2;">·</span>'
        '<span style="font-size:11.5px;color:#546e82;"><strong>Params</strong> = model size (more = smarter but slower)</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    max_size = max((m.size_gb or 0) for m in models) or 1.0

    for m in models:
        size = m.size_gb or 0
        bar_pct = (size / max_size) * 100
        fits = size < available_ram_gb * 0.85
        fit_color = "#2a9d7f" if fits else "#d4821a"
        fit_label = f"{'fits in RAM' if fits else 'tight on RAM'}"

        # Quantization note
        q_note = _quant_note(m.quantization) if m.quantization else ""
        q_html = (
            f'<span class="sl-quant-badge">{m.quantization}'
            f'{"  ·  " + q_note if q_note else ""}</span>'
            if m.quantization else '<span style="color:#b0c8d6;">—</span>'
        )

        # Last used
        usage = model_usage.get(m.name, {})
        last_ts = usage.get("last_ts", "")
        last_tps = usage.get("last_tps")
        run_count = usage.get("run_count", 0)
        if run_count > 0:
            used_html = (
                f'<span style="font-size:11.5px;color:#7a97a8;">'
                f'Last run {last_ts}'
                f'{f"  · {last_tps:.0f} t/s" if last_tps else ""}'
                f'</span>'
            )
        else:
            used_html = '<span style="font-size:11.5px;color:#b0c8d6;">Not run yet</span>'

        st.markdown(
            f'<div class="sl-model-card">'
            f'<div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:10px;">'
            f'<div class="sl-model-name">{m.name}</div>'
            f'<div>{used_html}</div>'
            f'</div>'
            f'<div style="display:grid;grid-template-columns:120px 1fr 120px 100px;gap:12px;align-items:center;">'
            # Size
            f'<div>'
            f'<div style="font-size:10px;color:#b0c8d6;text-transform:uppercase;letter-spacing:0.07em;font-weight:600;">Size</div>'
            f'<div style="font-size:14px;font-weight:700;color:#263F59;margin:1px 0;">'
            f'{size:.1f} GB</div>'
            f'<div class="sl-size-bar"><div class="sl-size-fill" style="width:{bar_pct:.0f}%;"></div></div>'
            f'</div>'
            # Quantization
            f'<div>'
            f'<div style="font-size:10px;color:#b0c8d6;text-transform:uppercase;letter-spacing:0.07em;font-weight:600;margin-bottom:4px;">Quantization</div>'
            f'{q_html}'
            f'</div>'
            # Family
            f'<div>'
            f'<div style="font-size:10px;color:#b0c8d6;text-transform:uppercase;letter-spacing:0.07em;font-weight:600;">Architecture</div>'
            f'<div style="font-size:13px;color:#263F59;font-weight:600;margin-top:2px;">'
            f'{m.family or "—"}</div>'
            f'</div>'
            # Parameters + RAM fit
            f'<div>'
            f'<div style="font-size:10px;color:#b0c8d6;text-transform:uppercase;letter-spacing:0.07em;font-weight:600;">Parameters</div>'
            f'<div style="font-size:13px;color:#263F59;font-weight:600;margin-top:2px;">'
            f'{m.parameter_size or "—"}</div>'
            f'<div style="font-size:11px;color:{fit_color};font-weight:600;margin-top:2px;">{fit_label}</div>'
            f'</div>'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True,
        )


def _render_recent_experiments(exps: list[dict]):
    """Brief recent experiments list with quick navigation."""
    st.markdown('<div class="sl-section">Recent Experiments</div>', unsafe_allow_html=True)

    if not exps:
        st.markdown(
            '<div style="background:#EAF5FC;border:1.5px dashed #b2d5e8;border-radius:10px;'
            'padding:24px;text-align:center;">'
            '<div style="color:#7a97a8;font-size:13.5px;">'
            'No experiments yet. Use the Playground to run your first prompt, then save it.'
            '</div>'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    rows_html = ""
    for e in exps[:6]:
        perf = e.get("perf_metrics") or {}
        if isinstance(perf, str):
            try:
                import json as _json
                perf = _json.loads(perf)
            except Exception:
                perf = {}
        tps = perf.get("tokens_per_second") if isinstance(perf, dict) else None
        tps_str = f"{tps:.0f} t/s" if tps else "—"
        tps_color = "#2a9d7f" if tps and tps > 15 else "#d4821a" if tps and tps > 5 else "#7a97a8"

        scores = e.get("eval_scores") or {}
        has_scores = isinstance(scores, dict) and scores

        ds = e.get("dataset")
        type_badge = (
            f'<span style="background:#EAF5FC;border:1px solid #cde5f2;border-radius:5px;'
            f'padding:2px 8px;font-size:11px;color:#546e82;">{ds}</span>'
            if ds else
            f'<span style="background:#EAF5FC;border:1px solid #cde5f2;border-radius:5px;'
            f'padding:2px 8px;font-size:11px;color:#546e82;">inference</span>'
        )

        ts = e.get("created_at", "")[:10]
        name = (e.get("name") or "Unnamed")[:40]
        model = (e.get("model") or "—")[:25]

        rows_html += (
            f'<div class="sl-exp-row">'
            f'<div style="flex:2;color:#263F59;font-weight:500;white-space:nowrap;'
            f'overflow:hidden;text-overflow:ellipsis;">{name}</div>'
            f'<div style="flex:1.5;color:#7a97a8;font-family:monospace;font-size:12.5px;'
            f'white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{model}</div>'
            f'<div style="min-width:80px;">{type_badge}</div>'
            f'<div style="min-width:60px;text-align:right;font-weight:600;color:{tps_color};">{tps_str}</div>'
            f'<div style="min-width:72px;text-align:right;color:#b0c8d6;font-size:12px;">{ts}</div>'
            f'</div>'
        )

    st.markdown(
        f'<div style="background:#FFFFFF;border:1.5px solid #cde5f2;border-radius:10px;padding:4px 16px;">'
        f'{rows_html}'
        f'</div>',
        unsafe_allow_html=True,
    )

    if len(exps) > 6:
        c1, _ = st.columns([1, 4])
        if c1.button("View all experiments →", key="go_history"):
            _navigate("History")


def _render_system_summary(hw, ram, client, ollama_ok):
    """Compact system status table in sidebar-style."""
    st.markdown('<div class="sl-section">System Status</div>', unsafe_allow_html=True)

    cpu_pct = psutil.cpu_percent(interval=0.3)
    ram_color = "#c94040" if ram["percent"] > 85 else "#d4821a" if ram["percent"] > 65 else "#2a9d7f"
    cpu_color = "#c94040" if cpu_pct > 85 else "#d4821a" if cpu_pct > 60 else "#2a9d7f"

    version_str = client.version() if ollama_ok else None

    # Mini 3-col layout
    s1, s2, s3 = st.columns(3, gap="medium")

    with s1:
        st.markdown(
            f'<div style="background:#EAF5FC;border:1.5px solid #cde5f2;border-radius:10px;padding:14px 16px;">'
            f'<div style="font-size:10px;text-transform:uppercase;letter-spacing:0.08em;color:#b0c8d6;font-weight:600;margin-bottom:6px;">CPU</div>'
            f'<div style="font-size:1.3rem;font-weight:700;color:{cpu_color};">{cpu_pct:.0f}%</div>'
            f'<div style="background:#cde5f2;border-radius:3px;height:5px;margin:7px 0 4px;overflow:hidden;">'
            f'<div style="width:{min(cpu_pct,100):.0f}%;height:5px;background:{cpu_color};border-radius:3px;"></div>'
            f'</div>'
            f'<div style="font-size:11.5px;color:#7a97a8;">{hw.cpu_physical_cores}P / {hw.cpu_logical_cores}L cores</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    with s2:
        st.markdown(
            f'<div style="background:#EAF5FC;border:1.5px solid #cde5f2;border-radius:10px;padding:14px 16px;">'
            f'<div style="font-size:10px;text-transform:uppercase;letter-spacing:0.08em;color:#b0c8d6;font-weight:600;margin-bottom:6px;">RAM</div>'
            f'<div style="font-size:1.3rem;font-weight:700;color:{ram_color};">{ram["used_gb"]:.1f} GB</div>'
            f'<div style="background:#cde5f2;border-radius:3px;height:5px;margin:7px 0 4px;overflow:hidden;">'
            f'<div style="width:{min(ram["percent"],100):.0f}%;height:5px;background:{ram_color};border-radius:3px;"></div>'
            f'</div>'
            f'<div style="font-size:11.5px;color:#7a97a8;">{ram["available_gb"]:.1f} GB free of {ram["total_gb"]:.0f} GB</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    with s3:
        ok_color = "#2a9d7f" if ollama_ok else "#c94040"
        st.markdown(
            f'<div style="background:#EAF5FC;border:1.5px solid #cde5f2;border-radius:10px;padding:14px 16px;">'
            f'<div style="font-size:10px;text-transform:uppercase;letter-spacing:0.08em;color:#b0c8d6;font-weight:600;margin-bottom:6px;">Ollama</div>'
            f'<div style="font-size:1.3rem;font-weight:700;color:{ok_color};">'
            f'{"v" + version_str if version_str else "Offline"}</div>'
            f'<div style="height:5px;margin:7px 0 4px;"></div>'
            f'<div style="font-size:11.5px;color:#7a97a8;">{"CPU-only inference" if not hw.gpu_available else "GPU layers active"}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )


# ── Main render ───────────────────────────────────────────────────────────────

def render():
    st.markdown(_CSS, unsafe_allow_html=True)

    # Collect real data
    hw = detect_hardware()
    ram = get_current_ram_usage()
    client = OllamaClient()
    ollama_ok = client.is_available()
    models = client.list_models() if ollama_ok else []
    init_db()
    exps = list_experiments()
    model_usage = _build_model_usage_lookup(exps)

    _render_hero(hw, ram, client, ollama_ok, models)
    _render_what_is_it()
    _render_feature_cards()

    st.markdown('<div style="height:4px;"></div>', unsafe_allow_html=True)

    # Two-column lower section: models + recent activity
    left, right = st.columns([3, 2], gap="large")
    with left:
        _render_model_registry(models, ram["available_gb"], model_usage)
    with right:
        _render_system_summary(hw, ram, client, ollama_ok)
        _render_recent_experiments(exps)

    st.markdown(
        f'<div style="margin-top:28px;padding-top:12px;border-top:1.5px solid #cde5f2;'
        f'display:flex;justify-content:space-between;align-items:center;">'
        f'<span style="color:#b0c8d6;font-size:11px;">SovereignLab · Local-first · No telemetry · No cloud</span>'
        f'<span style="color:#b0c8d6;font-size:11px;">'
        f'{len(exps)} experiment{"s" if len(exps) != 1 else ""} · '
        f'{len(models)} model{"s" if len(models) != 1 else ""} · '
        f'{ram["total_gb"]:.0f} GB RAM</span>'
        f'</div>',
        unsafe_allow_html=True,
    )
