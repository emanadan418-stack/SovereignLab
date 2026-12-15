"""Tests for dataset loading and custom benchmark scoring."""
import pytest
from src.evaluation.datasets import (
    load_custom_benchmark,
    load_billsum_subset,
    load_pubmedqa_subset,
    score_custom_response,
)


def test_custom_benchmark_loads():
    items = load_custom_benchmark()
    assert len(items) == 5
    for item in items:
        assert "id" in item
        assert "prompt" in item
        assert "check" in item


def test_billsum_requires_consent():
    result = load_billsum_subset(n=2, consent=False)
    assert result is None


def test_pubmedqa_requires_consent():
    result = load_pubmedqa_subset(n=2, consent=False)
    assert result is None


def test_score_numbered_list_pass():
    item = {"check": "numbered_list_3"}
    result = score_custom_response(item, "1. Apple\n2. Banana\n3. Cherry")
    assert result["passed"] is True


def test_score_numbered_list_fail():
    item = {"check": "numbered_list_3"}
    result = score_custom_response(item, "Apple, Banana, Cherry")
    assert result["passed"] is False


def test_score_valid_json_pass():
    item = {"check": "valid_json_name_age"}
    result = score_custom_response(item, 'Here is the person: {"name": "Alice", "age": 30}')
    assert result["passed"] is True


def test_score_valid_json_fail():
    item = {"check": "valid_json_name_age"}
    result = score_custom_response(item, "Name is Alice and age is 30")
    assert result["passed"] is False


def test_score_extraction_pass():
    item = {"check": "extraction_company_year"}
    result = score_custom_response(item, "Company: OpenAI, Year: 2015")
    assert result["passed"] is True


def test_score_extraction_fail():
    item = {"check": "extraction_company_year"}
    result = score_custom_response(item, "Company: Google, Year: 1998")
    assert result["passed"] is False


def test_score_exact_done_pass():
    item = {"check": "exact_done"}
    result = score_custom_response(item, "DONE")
    assert result["passed"] is True


def test_score_exact_done_fail():
    item = {"check": "exact_done"}
    result = score_custom_response(item, "DONE! Great job.")
    assert result["passed"] is False
