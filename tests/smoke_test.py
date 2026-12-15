"""Live smoke test — real hardware, real Ollama, real experiment save and export."""
import sys
import json
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.hardware.detector import detect_hardware, get_current_ram_usage
from src.runtimes.ollama_client import OllamaClient
from src.storage.database import init_db, save_experiment, list_experiments
from src.exports.exporter import to_csv, to_json, to_markdown
from src.costing.calculator import CostInputs, calculate
from src.evaluation.datasets import load_custom_benchmark, score_custom_response


def header(title: str):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print('='*60)


def run():
    header("1. Hardware Detection")
    hw = detect_hardware()
    print(f"  OS:        {hw.os_name} {hw.os_version[:30]}")
    print(f"  CPU:       {hw.cpu_model}")
    print(f"  Cores:     {hw.cpu_logical_cores} logical / {hw.cpu_physical_cores} physical")
    print(f"  RAM:       {hw.total_ram_gb:.1f} GB total, {hw.available_ram_gb:.1f} GB available")
    print(f"  GPU:       {'Yes: ' + ', '.join(hw.gpu_info) if hw.gpu_available else 'None detected'}")
    print(f"  CUDA:      {hw.cuda_available}")
    assert hw.total_ram_gb > 0

    header("2. Ollama Runtime Connection")
    client = OllamaClient()
    assert client.is_available(), "Ollama must be running"
    print(f"  Ollama:    {client.host} — v{client.version()}")

    header("3. Model Discovery")
    models = client.list_models()
    assert len(models) > 0, "Must have at least one model"
    for m in models:
        quant = m.quantization or "unknown quant"
        size = f"{m.size_gb:.1f} GB" if m.size_gb else "size unknown"
        print(f"  {m.name:<35} {quant:<15} {size}")
    model = models[0].name

    header("4. Real Inference")
    result = client.generate(
        model=model,
        prompt="In exactly 3 words, name the capital of France.",
        temperature=0.0,
        max_tokens=20,
    )
    assert result.error is None, f"Inference error: {result.error}"
    assert len(result.response) > 0
    print(f"  Model:     {model}")
    print(f"  Response:  {result.response!r}")
    print(f"  Duration:  {result.total_duration_s:.2f}s")
    print(f"  TPS:       {result.tokens_per_second:.1f}")
    print(f"  Tokens:    {result.eval_tokens}")

    header("5. Custom Benchmark (no download)")
    items = load_custom_benchmark()
    bench_results = []
    for item in items[:2]:  # just first 2 for speed
        r = client.generate(model=model, prompt=item["prompt"], temperature=0.0, max_tokens=100)
        score = score_custom_response(item, r.response)
        bench_results.append(score)
        print(f"  [{item['id']}] {item['category']}: {'PASS' if score['passed'] else 'FAIL'} — {score['reason']}")

    header("6. Experiment Save")
    import uuid, shutil, os
    tmp = Path(tempfile.gettempdir()) / f"sl_smoke_{uuid.uuid4().hex[:8]}"
    tmp.mkdir()
    try:
        db = tmp / "test.db"
        init_db(db)
        exp_id = save_experiment(
            name="smoke-test",
            model=model,
            user_prompt="In exactly 3 words, name the capital of France.",
            raw_response=result.response,
            perf_metrics=result.to_dict(),
            eval_scores={"custom_pass_rate": sum(1 for r in bench_results if r["passed"]) / len(bench_results)},
            db_path=db,
        )
        exps = list_experiments(db_path=db)
        assert len(exps) == 1
        assert exps[0]["name"] == "smoke-test"
        print(f"  Saved experiment #{exp_id}: {exps[0]['name']}")

        header("7. Export")
        csv_out = to_csv(exps)
        json_out = to_json(exps)
        md_out = to_markdown(exps)
        assert "smoke-test" in csv_out
        assert "smoke-test" in json_out
        assert "smoke-test" in md_out
        print(f"  CSV:       {len(csv_out)} chars")
        print(f"  JSON:      {len(json_out)} chars")
        print(f"  Markdown:  {len(md_out)} chars")
    finally:
        # Flush WAL and close SQLite before cleanup
        import sqlite3, gc
        gc.collect()
        try:
            with sqlite3.connect(str(db)) as c:
                c.execute("PRAGMA wal_checkpoint(FULL)")
        except Exception:
            pass
        import time; time.sleep(0.2)
        shutil.rmtree(tmp, ignore_errors=True)

    header("8. Cost Calculator")
    result_cost = calculate(CostInputs())
    assert result_cost.is_estimate
    print(f"  Monthly API:   ${result_cost.monthly_api_cost:.2f}")
    print(f"  Monthly local: ${result_cost.monthly_local_total:.2f}")
    print(f"  Break-even:    {result_cost.break_even_months:.1f} months" if result_cost.break_even_months else "  Break-even: N/A")

    header("SMOKE TEST COMPLETE")
    print("  All checks passed. SovereignLab is working end-to-end.")
    print(f"  Real inference: {result.tokens_per_second:.1f} TPS on {model}")
    print()


if __name__ == "__main__":
    run()
