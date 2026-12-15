"""Tests for evaluation metrics."""
import pytest
from src.evaluation.metrics import compute_rouge, compute_accuracy


def test_rouge_perfect_match():
    scores = compute_rouge(["hello world"], ["hello world"])
    assert scores["rouge1"] == 1.0
    assert scores["rouge2"] == 1.0
    assert scores["rougeL"] == 1.0


def test_rouge_zero_overlap():
    scores = compute_rouge(["foo bar"], ["completely different text here"])
    assert scores["rouge1"] < 0.5


def test_rouge_empty():
    scores = compute_rouge([], [])
    assert scores.get("n_samples", 0) == 0 or scores.get("rouge1", 0) == 0.0


def test_rouge_multiple():
    preds = ["The cat sat", "Dogs are great"]
    refs = ["The cat sat on the mat", "Dogs are amazing pets"]
    scores = compute_rouge(preds, refs)
    assert 0.0 <= scores["rouge1"] <= 1.0
    assert scores["n_samples"] == 2


def test_accuracy_exact():
    scores = compute_accuracy(["yes", "no", "maybe"], ["yes", "no", "maybe"])
    assert scores["accuracy"] == 1.0
    assert scores["n_correct"] == 3


def test_accuracy_none_match():
    scores = compute_accuracy(["yes"], ["no"])
    assert scores["accuracy"] == 0.0
    assert scores["n_correct"] == 0


def test_accuracy_case_insensitive():
    scores = compute_accuracy(["Yes"], ["yes"])
    assert scores["accuracy"] == 1.0


def test_accuracy_empty():
    scores = compute_accuracy([], [])
    assert scores["n_samples"] == 0
