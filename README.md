# SovereignLab

**Run it privately. Measure it properly. Optimize it intelligently.**

A local-first AI model deployment and optimization platform. No GPU required. No cloud. No telemetry.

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

## Stack

| Layer | Technology |
|-------|-----------|
| UI | Streamlit 1.35+ |
| Inference | Ollama (HTTP API via httpx — no Python SDK) |
| Config | Pydantic Settings + python-dotenv |
| Storage | SQLite with WAL mode |
| Evaluation | rouge-score, HuggingFace datasets |
| Hardware | psutil |
| Tests | pytest |

---

## Requirements

- **Python 3.10 or later** (tested on 3.12 and 3.14)
- **[Ollama](https://ollama.com/download)** installed and running (required for inference features)
- At least one model pulled via `ollama pull`

> **Local-first by design.** The Playground, Evaluations, Comparison and Inference Lab pages all require a running Ollama instance. The Cost Analysis, Fine-Tuning and History pages work without Ollama.

---

## Local Installation (Windows / macOS / Linux)

```bash
# 1. Enter the project folder
cd SovereignLab

# 2. Create a virtual environment (Python 3.10+)
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy the environment template
cp .env.example .env
# Edit .env only if your Ollama runs on a non-default host/port

# 5. Start Ollama (in a separate terminal)
ollama serve

# 6. Install at least one model (first time only)
ollama pull llama3.2:3b

# 7. Launch SovereignLab
streamlit run app.py
```

The app opens at **http://localhost:8501**.

---

## Running Tests

Tests require the development dependencies. Install them before running:

```bash
pip install -r requirements-dev.txt
```

```bash
# Unit tests — no Ollama required
python -m pytest

# Integration tests — Ollama must be running with at least one model
python -m pytest -m integration -v

# Full live smoke test
python tests/smoke_test.py
```

Current baseline: **45 unit tests pass**, 3 integration tests pass with live Ollama.

> **Production vs development install:** `requirements.txt` contains only the runtime dependencies used by the application. `requirements-dev.txt` adds `pytest` and `pytest-asyncio` on top. Docker and Streamlit Community Cloud use `requirements.txt` only.

---

## Deployment

### Option 1 — Docker Compose (recommended for self-hosted)

This is the cleanest way to run SovereignLab with Ollama on a VM or home server.

```bash
# Start both Ollama and SovereignLab
docker compose up -d

# Pull a model into the Ollama container (first time only)
docker exec sovereignlab-ollama ollama pull llama3.2:3b

# View logs
docker compose logs -f sovereignlab
```

The app is available at `http://<your-server-ip>:8501`.

**How it works:** `docker-compose.yml` starts Ollama as a sidecar service. The app container connects to it via `OLLAMA_HOST=http://ollama:11434`. Both containers share a named Docker network. Model weights are persisted in a named volume (`ollama_models`). Experiment data is persisted in `sovereignlab_data`.

**Scaling / GPU:** To enable GPU inference inside the Ollama container, add `deploy.resources.reservations.devices` to the `ollama` service in `docker-compose.yml` per the [Ollama Docker documentation](https://hub.docker.com/r/ollama/ollama).

### Option 2 — Docker only (no Compose)

```bash
# Build the image
docker build -t sovereignlab .

# Run, connecting to a host-side Ollama
docker run -p 8501:8501 \
  -e OLLAMA_HOST=http://host.docker.internal:11434 \
  -v sovereignlab_data:/app/data \
  sovereignlab
```

### Option 3 — Streamlit Community Cloud

> ⚠️ **Deployment blocker: Ollama cannot run on Streamlit Community Cloud.**
>
> Streamlit's shared infrastructure does not allow running arbitrary system binaries. The Playground, Evaluations, Comparison and Inference Lab pages will display "Ollama is not running" unless `OLLAMA_HOST` points to an accessible external Ollama endpoint.

**If you have an external Ollama endpoint** (e.g., Ollama running on a home server or VPS with a public address):

1. Fork / push this repo to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io) → New app.
3. Select `app.py` as the entry point.
4. Under **Advanced settings → Secrets**, add:
   ```toml
   OLLAMA_HOST = "http://your-server:11434"
   ```
5. Deploy.

**If you do not have an external Ollama endpoint:** Deploy on a VM instead (Option 1 or 2 above).

**What works on Community Cloud without Ollama:**
- Home page (shows "Ollama offline" status)
- Cost Analysis (pure calculator)
- Fine-Tuning guide (static content)
- Experiment History (empty on fresh deployment, since the database is ephemeral)

### Option 4 — Bare VM / VPS

```bash
# On the server: install Ollama
curl -fsSL https://ollama.com/install.sh | sh
ollama serve &
ollama pull llama3.2:3b

# Install Python 3.12
apt install python3.12 python3.12-venv -y

# Clone and run
git clone <your-repo> SovereignLab
cd SovereignLab
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

For production, run behind a reverse proxy (nginx/Caddy) with HTTPS.

---

## Environment Variables

All variables are optional. Copy `.env.example` to `.env` to configure them.
In Docker / Streamlit Cloud, set them as environment variables or secrets.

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
- API keys are stored in `.env` or environment variables only — never in source code or logs.
- No automatic model downloads.
- No user data uploaded automatically.

---

## Project Structure

```
SovereignLab/
├── app.py                      # Streamlit entry point + navigation
├── .streamlit/
│   └── config.toml             # Light theme + server settings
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
│   ├── runtimes/               # Ollama HTTP client (httpx)
│   ├── evaluation/             # ROUGE metrics, dataset loaders
│   ├── inference/              # Threading-based load tester
│   ├── costing/                # Cost comparison calculator
│   ├── storage/                # SQLite WAL persistence
│   └── exports/                # CSV / JSON / Markdown export
├── tests/                      # pytest unit + integration tests
├── notebooks/
│   └── optional_lora_colab.ipynb
├── Dockerfile                  # Container image
├── docker-compose.yml          # App + Ollama stack
├── runtime.txt                 # Python 3.12 for Streamlit Cloud
├── packages.txt                # No OS packages required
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
| `ModuleNotFoundError` | Activate your venv, then `pip install -r requirements.txt` |
| Port 8501 already in use | `streamlit run app.py --server.port 8502` |
| Datasets won't load | The consent gate must be accepted in the Evaluations page UI |
| Docker: can't reach Ollama | Set `OLLAMA_HOST=http://ollama:11434` when using docker-compose |

---

## Known Limitations

- **Streaming TTFT**: Available in streaming mode only.
- **GPU detection**: Uses `wmic` on Windows — detects display adapters, not compute GPUs.
- **BillSum / PubMedQA**: Small subsets (2–10 items). Results are estimates, not official scores.
- **Concurrency**: Ollama's default CPU mode processes requests sequentially.
- **Local fine-tuning**: Not practical on CPU-only hardware. Use the Colab notebook.
- **SQLite on cloud**: The experiment database is ephemeral on Streamlit Community Cloud.

---

## Dataset Citations

Both BillSum and PubMedQA are **optional, on-demand evaluation datasets**. They are not bundled with this repository. Each is downloaded from HuggingFace Hub only after the user ticks an explicit consent checkbox in the Evaluations page. After the first download, a small subset is cached in `data/cache/` (which is git-ignored). The datasets are used solely for inference evaluation — no model weights are modified.

> **Licence note:** The HuggingFace packaging of these datasets carries its own licence. That licence does not automatically establish rights over all underlying source material (journal articles, legislative texts). Users are responsible for reviewing the terms of any dataset they download.

**BillSum**
Green, N., Luu, K., Thai, K., & Garg, N. (2019). Neural Summarization of Legislative Bills. HuggingFace dataset [`billsum`](https://huggingface.co/datasets/billsum).

**PubMedQA**
Jin, Q., Dhingra, B., Liu, Z., Cohen, W., & Lu, X. (2019). PubMedQA: A Dataset for Biomedical Research Question Answering. HuggingFace dataset [`pubmed_qa`](https://huggingface.co/datasets/pubmed_qa).

**Custom benchmark**
The five custom instruction-following prompts embedded in `src/evaluation/datasets.py` are entirely synthetic. They were written as part of this project and carry no external provenance.

**Colab notebook**
`notebooks/optional_lora_colab.ipynb` contains two synthetic toy examples (2+2=4, capital of France) used only to demonstrate dataset formatting. No real or proprietary data is included.

---

## License

[MIT](LICENSE)
