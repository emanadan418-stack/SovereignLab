# SovereignLab

**Run it privately. Measure it properly. Optimize it intelligently.**

A local-first AI model deployment and optimization platform for Windows 11, CPU-first. No GPU required. No cloud. No telemetry.

---

## What is SovereignLab?

SovereignLab is a Streamlit application that connects to your local [Ollama](https://ollama.com) installation and gives you a complete workstation for running, evaluating, and comparing local LLMs. Every metric displayed is a real measurement — no invented numbers, no fabricated benchmarks.

---

## Features

| Module | Description |
|--------|-------------|
| 🏠 Overview | Hardware readiness, model registry, recent experiments |
| 🎮 Playground | Streaming inference with temperature control and performance metrics |
| 📊 Evaluations | BillSum ROUGE scoring, PubMedQA accuracy, custom benchmark |
| ⚖️ Comparison | Run identical prompts across multiple models side-by-side |
| 🔬 Inference Lab | Concurrency and throughput load testing |
| 💰 Cost Analysis | Local vs hosted API cost calculator |
| 📚 History | SQLite-backed experiment log with CSV / JSON / Markdown export |
| 🧠 Fine-Tuning | LoRA/QLoRA concepts + Google Colab notebook |
| ⚙️ Settings | Ollama connection, privacy defaults, configuration |

---

## Requirements

- **Windows 11** (also works on Windows 10)
- **Python 3.11 or later** (tested on Python 3.14)
- **[Ollama](https://ollama.com/download)** — download and install from ollama.com
- At least one model pulled via `ollama pull`

> No CUDA, no GPU, no cloud account needed.

---

## Installation

```powershell
# 1. Enter the project folder
cd SovereignLab

# 2. Create a virtual environment (recommended)
python -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Install dependencies
python -m pip install -r requirements.txt

# 4. Copy the environment template
copy .env.example .env
# Edit .env only if your Ollama runs on a non-default host/port
```

---

## Running the app

```powershell
# 1. Make sure Ollama is running
ollama serve

# 2. Install at least one model (first time only)
ollama pull llama3.2:3b

# 3. Launch SovereignLab
streamlit run app.py
```

The app opens at **http://localhost:8501**.

---

## Running Tests

```powershell
# Unit tests — no Ollama required
python -m pytest

# Integration tests — Ollama must be running with at least one model
python -m pytest -m integration -v

# Full live smoke test
python tests/smoke_test.py
```

Current baseline: **45 unit tests pass**, 3 integration tests pass with a live Ollama.

---

## Environment Variables

All variables are optional. Copy `.env.example` to `.env` to configure them.

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama API endpoint |
| `DB_PATH` | `data/sovereignlab.db` | SQLite database path |
| `DATASET_CACHE_DIR` | `data/cache` | HuggingFace dataset cache |
| `OPENAI_API_KEY` | — | Optional, cost comparison only |
| `ANTHROPIC_API_KEY` | — | Optional, cost comparison only |

API keys are never logged or displayed in the UI.

---

## Privacy

- **Local-first by default.** No telemetry, no analytics.
- No external API calls without your explicit action.
- Datasets (BillSum, PubMedQA) ask for download consent before fetching.
- API keys are stored in `.env` only — never in source code or logs.
- No automatic model downloads.
- No user data uploaded automatically.

---

## Project Structure

```
SovereignLab/
├── app.py                      # Streamlit entry point + navigation
├── .streamlit/
│   └── config.toml             # Light theme configuration
├── views/                      # One file per page
│   ├── _ui.py                  # Shared UI helpers
│   ├── overview.py             # Home dashboard
│   ├── playground.py           # Model inference UI
│   ├── evaluations.py          # ROUGE / accuracy benchmarks
│   ├── comparison.py           # Side-by-side model comparison
│   ├── inference_lab.py        # Load testing UI
│   ├── cost_analysis.py        # Cost calculator UI
│   ├── history.py              # Experiment history browser
│   ├── finetuning.py           # Fine-tuning guide
│   └── settings.py             # Settings and diagnostics
├── src/
│   ├── config.py               # Pydantic Settings (env-driven)
│   ├── hardware/               # Real CPU / RAM detection (psutil)
│   ├── runtimes/               # Ollama HTTP client (httpx, no SDK)
│   ├── evaluation/             # ROUGE metrics, dataset loaders
│   ├── inference/              # Threading-based load tester
│   ├── costing/                # Cost comparison calculator
│   ├── storage/                # SQLite WAL persistence
│   └── exports/                # CSV / JSON / Markdown export
├── tests/                      # pytest unit + integration tests
├── notebooks/
│   └── optional_lora_colab.ipynb
├── data/                       # Runtime data — gitignored
│   ├── sovereignlab.db         # Experiment database
│   └── cache/                  # Dataset cache
├── requirements.txt
├── requirements-optional.txt   # LoRA / llama-cpp extras (commented out)
├── .env.example
└── .gitignore
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "Ollama is not running" banner | Run `ollama serve` in a terminal |
| No models listed | Run `ollama pull llama3.2:3b` |
| Slow inference | Expected on CPU. llama3.2:3b is fastest for CPU-only setups. |
| `ModuleNotFoundError` | Activate your venv: `.venv\Scripts\Activate.ps1`, then `pip install -r requirements.txt` |
| Port 8501 already in use | `streamlit run app.py --server.port 8502` |
| Datasets won't load | The consent gate must be accepted in the Evaluations page UI |

---

## Known Limitations

- **Streaming TTFT**: Available in streaming mode only. Non-streaming `/api/generate` does not expose time-to-first-token.
- **GPU detection**: Uses `wmic` on Windows — detects display adapters, not compute GPUs. Intel Arc and AMD GPUs show as CPU-only.
- **BillSum / PubMedQA**: Small subsets (2–10 items) for CPU feasibility. Results are estimates, not official benchmark scores.
- **Concurrency**: Ollama's default CPU mode processes requests sequentially. `concurrency > 1` queues at the backend.
- **Local fine-tuning**: Not practical on CPU-only hardware. Use the Google Colab notebook instead.
- **llama.cpp**: Not included (optional; requires a manual Windows build).

---

## Stack

| Layer | Technology |
|-------|-----------|
| UI | Streamlit 1.68+ |
| Inference | Ollama (HTTP API via httpx — no Python SDK) |
| Config | Pydantic Settings + python-dotenv |
| Storage | SQLite with WAL mode |
| Evaluation | rouge-score, HuggingFace datasets |
| Hardware | psutil |
| Tests | pytest |

---

## License

MIT
