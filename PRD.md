# SovereignLab
### Run it privately. Measure it properly. Optimize it intelligently.

**Project:** 4  
**Type:** Local-first AI model deployment and optimization platform  
**Primary environment:** Windows 11, CPU-first, approximately 32 GB RAM  
**Default runtime:** Ollama

---

## 1. Vision

Build a practical AI engineering laboratory for running, evaluating, comparing, and optimizing open-weight language models locally.

The platform should answer:

- Which local model performs best for a particular task?
- How do different models and quantization levels compare?
- What are their actual inference speeds and memory requirements?
- How does concurrency affect performance?
- When is local inference more economical than hosted APIs?
- How can model quality be improved through fine-tuning?

This is an engineering platform, not simply another chatbot.

**Core principle:** Every metric must come from a real measurement or be clearly labelled as an estimate.

## 2. Target environment

- Windows 11.
- Approximately 32 GB RAM.
- Intel CPU, CPU-first execution.
- No assumption of CUDA or NVIDIA GPU availability.
- Ollama as the default inference runtime.
- Existing installed models should be detected automatically.

### Hardware constraints

- Core functionality must work without a GPU.
- Detect actual hardware and available RAM.
- Do not automatically download large models.
- Never start a second Ollama server if one is already running.
- Do not require vLLM on Windows.
- Avoid impractical local model training.
- Offer optional Google Colab workflows for LoRA/QLoRA.

## 3. Main application modules

Create a polished Streamlit application with these sections:

1. Overview
2. Model Playground
3. Evaluations
4. Model Comparison
5. Inference Lab
6. Cost Analysis
7. Experiment History
8. Settings

Each section must perform real work. Do not create static mock dashboards or decorative controls.

## 4. System and model inspection

Automatically detect and display:

- Operating system and Python version.
- CPU model and logical cores.
- Total and available RAM.
- GPU information when available.
- Ollama availability and endpoint.
- Installed model names.
- Model sizes and quantization metadata when actually provided.

Handle missing runtimes, unavailable models, and errors gracefully.

Never invent hardware or model information.

## 5. Model Playground

Allow users to:

- Select an installed local model.
- Enter system and user prompts.
- Generate responses with streaming where supported.
- Configure temperature and supported generation parameters.
- View inference duration.
- Measure time to first token where possible.
- Measure generated tokens and tokens per second where possible.
- Save prompts, settings, and results as experiments.

All inference must remain local by default.

Hosted APIs must require explicit configuration and user approval.

## 6. Benchmarking and evaluation

Support three evaluation categories:

### A. BillSum
Legal-document summarization.

Measure:
- ROUGE-1
- ROUGE-2
- ROUGE-L

### B. PubMedQA
Question answering using biomedical research questions.

Measure:
- Accuracy
- Exact match where applicable

### C. Custom instruction-following benchmark
A small built-in dataset testing:
- Instruction adherence
- Structured output
- Information extraction
- Reasoning consistency

Requirements:

- Use small subsets suitable for CPU hardware.
- Ask before downloading datasets.
- Show dataset source, license information where known, and subset size.
- Cache downloaded datasets locally.
- Save raw model responses.
- Record evaluation settings and failures.
- Make experiments reproducible.
- Clearly distinguish small sample results from full benchmark results.

Never fabricate benchmark scores.

## 7. Model and quantization comparison

Compare genuinely available models and quantized variants.

Measure:

- Task quality.
- Response latency.
- Time to first token.
- Tokens per second.
- Memory usage.
- Error rate.

Requirements:

- Run identical prompts and settings across compared models.
- Identify actual quantization metadata when available.
- Never infer quantization from a model nickname alone.
- Highlight differences in hardware, settings, or dataset versions.
- Provide comparison tables and exportable results.

## 8. Inference and concurrency laboratory

Measure real inference behavior under different workloads.

Track:

- Request latency.
- Time to first token.
- Input and output token counts.
- Tokens per second.
- Requests per minute.
- Concurrent request success and failure rates.
- Queue time when measurable.
- RAM usage before, during, and after tests.

Allow controlled concurrency tests with conservative defaults, timeouts, and cancellation.

Important:

Do not pretend to implement continuous batching, KV-cache optimization, or an inference scheduler if the backend does not expose those controls.

For Ollama, distinguish backend-managed functionality from measurements performed by SovereignLab.

## 9. Fine-tuning and adaptation

Include an optional LoRA/QLoRA learning and workflow module.

Cover:

- LoRA and QLoRA concepts.
- Dataset preparation.
- Training configuration.
- Evaluation before and after fine-tuning.
- Hardware requirements.
- Model export and deployment considerations.

Local training must not launch automatically.

If the computer is unsuitable, explain why and provide an optional Google Colab notebook workflow.

Never upload private datasets without explicit approval.

## 10. Local versus hosted cost calculator

Allow users to enter:

- Hosted API input-token price.
- Hosted API output-token price.
- Monthly input and output token volume.
- Local hardware purchase cost.
- Hardware useful lifetime.
- Electricity price.
- Estimated power consumption.
- Maintenance and hosting expenses.

Calculate:

- Estimated monthly hosted API cost.
- Estimated monthly local operating cost.
- Hardware amortization.
- Estimated break-even usage.
- Local-versus-hosted cost comparison.

Display formulas and assumptions.

All prices must be editable. Label results as estimates, not guaranteed savings or live provider quotations.

## 11. Experiment history

Use SQLite to save experiments locally.

Store:

- Experiment name.
- Timestamp.
- Model and runtime.
- Dataset and subset.
- Prompt settings.
- Raw outputs.
- Evaluation scores.
- Performance measurements.
- Warnings and errors.

Support exports:

- CSV
- JSON
- Markdown

Never silently overwrite previous experiments.

## 12. Privacy and security

- Local-first by default.
- No telemetry by default.
- No external API calls without explicit permission.
- Ask before downloading models or datasets.
- Never expose API keys in logs.
- Keep secrets out of source code.
- Use environment variables or local secrets configuration.
- Do not upload user data automatically.

## 13. Technical architecture

Use:

- Python.
- Streamlit.
- Ollama integration.
- SQLite.
- Pydantic for configuration and validation.
- Pandas where useful.
- Modular service architecture.
- Pytest for automated testing.

Suggested structure:

```text
SovereignLab/
├── app.py
├── pages/
│   ├── overview.py
│   ├── playground.py
│   ├── evaluations.py
│   ├── comparison.py
│   ├── inference_lab.py
│   ├── cost_analysis.py
│   ├── history.py
│   └── settings.py
├── src/
│   ├── hardware/
│   ├── runtimes/
│   ├── models/
│   ├── evaluation/
│   ├── benchmarking/
│   ├── inference/
│   ├── costing/
│   ├── storage/
│   └── exports/
├── data/
│   ├── cache/
│   └── evaluations/
├── notebooks/
│   └── optional_lora_colab.ipynb
├── tests/
├── requirements.txt
├── requirements-optional.txt
├── .env.example
├── .gitignore
└── README.md
```

Keep UI, runtime, evaluation, and storage logic separate.

Ollama is the first supported backend. Optional llama.cpp integration can be added if stable on Windows.

Do not require vLLM.

## 14. UI and visual identity

Create a professional, technical interface.

Visual direction:

- Graphite and slate.
- Warm off-white surfaces.
- Restrained copper and amber accents.
- Clear typography.
- Subtle borders.
- Clean charts and readable tables.
- Minimal unnecessary cards.

Avoid:

- All-black interfaces.
- Neon gradients.
- Generic blue/purple AI styling.
- Excessive animations.
- Decorative metrics without real data.

The product should feel like an actual AI engineering workstation.

## 15. Testing requirements

Create automated tests for:

- Hardware detection.
- Ollama availability.
- Model discovery.
- Runtime errors and timeouts.
- Streaming responses.
- Evaluation metric calculations.
- Dataset parsing.
- Benchmark reproducibility.
- Concurrency measurements.
- Cost calculations.
- SQLite persistence.
- CSV, JSON, and Markdown exports.
- Secret redaction.
- Privacy defaults.

Mocks are acceptable in unit tests but must never be presented as real model results.

### Live smoke test

After automated tests:

1. Detect the actual hardware.
2. Connect to the real Ollama runtime.
3. Discover installed models.
4. Run a real prompt.
5. Run a small evaluation if dataset access is approved.
6. Save an experiment.
7. Export the results.

Report actual measurements and limitations.

## 16. Build order

Build incrementally:

1. Project structure, configuration, logging, database.
2. Hardware detection and Ollama integration.
3. Working model playground.
4. Experiment history and exports.
5. Evaluation datasets and metrics.
6. Model comparison.
7. Inference and concurrency laboratory.
8. Cost calculator.
9. Optional fine-tuning workflow.
10. UI refinement, documentation, testing.

Keep the application runnable after every phase.

Do not build all modules as mockups before connecting the services.

## 17. Definition of done

SovereignLab is complete only when:

- It runs locally without requiring a GPU.
- It detects real hardware and installed models.
- The playground completes real local inference.
- At least one real small evaluation runs.
- Performance measurements are genuine.
- Available models can be compared fairly.
- Concurrency tests produce real measurements.
- Cost calculations are validated.
- Experiments persist in SQLite.
- Exports work.
- Automated tests pass.
- README includes exact Windows setup instructions.
- Known limitations are documented.

A working interface alone does not count as completion.

## 18. Final deliverables

- Complete working source code.
- This `prd.md`.
- README.md.
- Core and optional requirements files.
- `.env.example`.
- `.gitignore`.
- Automated tests.
- Optional Colab notebook.
- Actual test results.
- Live smoke-test report.
- List of completed features and known limitations.

**Final principle:** Build a real, measurable, reproducible local AI laboratory. Never substitute simulated functionality or invented metrics for working engineering.
