"""Real evaluation metrics — ROUGE and accuracy. No invented scores."""
from __future__ import annotations

from typing import Optional


def compute_rouge(predictions: list[str], references: list[str]) -> dict:
    """Compute ROUGE-1, ROUGE-2, ROUGE-L using rouge-score library."""
    try:
        from rouge_score import rouge_scorer
        scorer = rouge_scorer.RougeScorer(["rouge1", "rouge2", "rougeL"], use_stemmer=True)
        r1_list, r2_list, rl_list = [], [], []
        for pred, ref in zip(predictions, references):
            scores = scorer.score(ref, pred)
            r1_list.append(scores["rouge1"].fmeasure)
            r2_list.append(scores["rouge2"].fmeasure)
            rl_list.append(scores["rougeL"].fmeasure)
        n = len(r1_list)
        return {
            "rouge1": round(sum(r1_list) / n, 4) if n else 0.0,
            "rouge2": round(sum(r2_list) / n, 4) if n else 0.0,
            "rougeL": round(sum(rl_list) / n, 4) if n else 0.0,
            "n_samples": n,
        }
    except ImportError:
        return {"error": "rouge-score not installed", "n_samples": 0}


def compute_accuracy(predictions: list[str], references: list[str]) -> dict:
    """Exact-match accuracy (case-insensitive strip)."""
    if not predictions:
        return {"accuracy": 0.0, "exact_match": 0.0, "n_samples": 0}
    matches = sum(
        p.strip().lower() == r.strip().lower()
        for p, r in zip(predictions, references)
    )
    n = len(predictions)
    return {
        "accuracy": round(matches / n, 4),
        "exact_match": round(matches / n, 4),
        "n_samples": n,
        "n_correct": matches,
    }
