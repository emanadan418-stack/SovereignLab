"""Fine-Tuning — educational workflow, Colab-first."""
from __future__ import annotations

import streamlit as st

from src.hardware.detector import detect_hardware
from views._ui import page_header, section_label


def render():
    page_header("Fine-Tuning", "LoRA/QLoRA concepts and optional Google Colab workflow")

    hw = detect_hardware()

    # Hardware assessment banner
    if hw.cuda_available:
        st.success("CUDA available — local fine-tuning may be possible with appropriate VRAM.", icon="✅")
    else:
        st.warning(
            f"No CUDA detected ({hw.total_ram_gb:.0f} GB RAM, CPU-only). "
            "Local LoRA/QLoRA training is not practical here. The Google Colab workflow is recommended.",
            icon="⚠️",
        )

    left, right = st.columns([5, 5], gap="large")

    with left:
        section_label("LoRA / QLoRA Concepts")
        with st.expander("What is LoRA?", expanded=True):
            st.markdown("""
**Low-Rank Adaptation** adds small trainable matrices to a frozen model instead of updating all weights.

| Method | VRAM needed | CPU-only |
|--------|------------|---------|
| Full fine-tune (7B) | ~40+ GB | ❌ |
| LoRA (7B) | 8–16 GB | ❌ |
| QLoRA (7B, 4-bit) | 4–8 GB | ❌ |

**Key takeaway:** Even QLoRA requires a GPU. Use Colab for this hardware.
""")

        with st.expander("Dataset preparation"):
            st.markdown("""
- Instruction-response pairs in a consistent format (Alpaca, ChatML)
- Minimum 100–500 high-quality examples for domain adaptation
- Clean, deduplicated, manually reviewed
- Never include private data without explicit authorization
- Keep a held-out evaluation set separate from training data
""")

        with st.expander("Pre-Training Checklist"):
            st.markdown("""
- [ ] You own or have permission to use the training data
- [ ] Data reviewed and cleaned — no PII
- [ ] Base model license permits fine-tuning and redistribution
- [ ] Hardware requirements are met (use Colab if CPU-only)
- [ ] Evaluation set is separate from training data
- [ ] Plan for before/after evaluation is in place
""")

    with right:
        section_label("Google Colab Workflow")
        st.markdown(
            '<div style="background:#EAF5FC;border:1.5px solid #cde5f2;border-radius:10px;'
            'padding:16px 18px;font-size:13px;line-height:1.9;color:#546e82;">'
            'The included notebook walks through:<br><br>'
            '<strong style="color:#263F59;">1. Environment</strong> — transformers, peft, trl, bitsandbytes on T4/A100<br>'
            '<strong style="color:#263F59;">2. Dataset prep</strong> — format instruction data<br>'
            '<strong style="color:#263F59;">3. QLoRA config</strong> — 4-bit NF4, r=16, alpha=32<br>'
            '<strong style="color:#263F59;">4. Training</strong> — SFTTrainer with memory-efficient settings<br>'
            '<strong style="color:#263F59;">5. Evaluation</strong> — before/after comparison<br>'
            '<strong style="color:#263F59;">6. Export</strong> — adapter weights, optional GGUF conversion<br><br>'
            '<code>notebooks/optional_lora_colab.ipynb</code>'
            '</div>',
            unsafe_allow_html=True,
        )

        section_label("After Fine-Tuning")
        st.markdown(
            '<div style="background:#EAF5FC;border:1.5px solid #cde5f2;border-radius:10px;'
            'padding:16px 18px;font-size:13px;line-height:1.9;color:#546e82;">'
            '<strong style="color:#263F59;">1. Merge weights</strong> — merge adapter into base model<br>'
            '<strong style="color:#263F59;">2. Convert to GGUF</strong> — llama.cpp convert script<br>'
            '<strong style="color:#263F59;">3. Import to Ollama</strong> — create a Modelfile and run<br>'
            '<code>ollama create my-model -f Modelfile</code><br><br>'
            '<strong style="color:#263F59;">4. Evaluate</strong> — use the Evaluations page to compare before/after'
            '</div>',
            unsafe_allow_html=True,
        )

        section_label("Privacy")
        st.info(
            "SovereignLab never uploads datasets automatically. "
            "Any upload to Colab is entirely under your control. "
            "Delete your dataset from Colab session storage when finished.",
            icon="🔒",
        )
