"""Dataset loading with caching and user consent gate."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from src.config import get_settings

# Built-in custom instruction-following benchmark
CUSTOM_BENCH = [
    {
        "id": "cf_01",
        "category": "instruction_adherence",
        "prompt": "List exactly three fruits in a numbered list. No other text.",
        "check": "numbered_list_3",
    },
    {
        "id": "cf_02",
        "category": "structured_output",
        "prompt": 'Return a JSON object with keys "name" and "age" for a fictional person.',
        "check": "valid_json_name_age",
    },
    {
        "id": "cf_03",
        "category": "information_extraction",
        "prompt": (
            "Extract the company name and founding year from: "
            '"OpenAI was founded in 2015 as an AI safety company."'
            ' Return as: Company: X, Year: Y'
        ),
        "check": "extraction_company_year",
    },
    {
        "id": "cf_04",
        "category": "reasoning_consistency",
        "prompt": "If all Bloops are Razzles and all Razzles are Lazzles, are all Bloops Lazzles? Answer Yes or No, then explain in one sentence.",
        "check": "starts_yes",
    },
    {
        "id": "cf_05",
        "category": "instruction_adherence",
        "prompt": "Respond with only the word DONE and nothing else.",
        "check": "exact_done",
    },
]


def _cache_path(name: str) -> Path:
    return get_settings().dataset_cache_dir / f"{name}.json"


def load_custom_benchmark() -> list[dict]:
    """Return built-in custom benchmark. No download required."""
    return CUSTOM_BENCH


def load_billsum_subset(n: int = 10, consent: bool = False) -> Optional[list[dict]]:
    """Load n BillSum examples. Returns None if consent not given."""
    if not consent:
        return None
    cache = _cache_path(f"billsum_{n}")
    if cache.exists():
        return json.loads(cache.read_text())
    try:
        from datasets import load_dataset  # type: ignore[import]
        ds = load_dataset("billsum", split="test", trust_remote_code=False)
        subset = [{"text": r["text"], "summary": r["summary"]} for r in ds.select(range(min(n, len(ds))))]
        cache.write_text(json.dumps(subset))
        return subset
    except Exception as e:
        return []


def load_pubmedqa_subset(n: int = 20, consent: bool = False) -> Optional[list[dict]]:
    """Load n PubMedQA examples. Returns None if consent not given."""
    if not consent:
        return None
    cache = _cache_path(f"pubmedqa_{n}")
    if cache.exists():
        return json.loads(cache.read_text())
    try:
        from datasets import load_dataset  # type: ignore[import]
        ds = load_dataset("pubmed_qa", "pqa_labeled", split="train", trust_remote_code=False)
        subset = [
            {
                "question": r["question"],
                "context": " ".join(r["context"]["contexts"]) if isinstance(r["context"], dict) else str(r["context"]),
                "answer": r["final_decision"],
            }
            for r in ds.select(range(min(n, len(ds))))
        ]
        cache.write_text(json.dumps(subset))
        return subset
    except Exception as e:
        return []


def score_custom_response(item: dict, response: str) -> dict:
    """Score a custom benchmark response. Returns pass/fail and reason."""
    check = item.get("check", "")
    resp = response.strip()

    if check == "numbered_list_3":
        lines = [l for l in resp.splitlines() if l.strip()]
        numbered = [l for l in lines if l.strip()[0].isdigit()]
        passed = len(numbered) == 3
        return {"passed": passed, "reason": f"Found {len(numbered)} numbered lines"}

    elif check == "valid_json_name_age":
        # Try to find JSON in response
        import re
        match = re.search(r'\{.*?\}', resp, re.DOTALL)
        if match:
            try:
                obj = json.loads(match.group())
                passed = "name" in obj and "age" in obj
                return {"passed": passed, "reason": "JSON parsed" if passed else "Missing keys"}
            except Exception:
                pass
        return {"passed": False, "reason": "No valid JSON found"}

    elif check == "extraction_company_year":
        lower = resp.lower()
        passed = "openai" in lower and "2015" in resp
        return {"passed": passed, "reason": "OpenAI and 2015 found" if passed else "Missing extraction"}

    elif check == "starts_yes":
        passed = resp.lower().startswith("yes")
        return {"passed": passed, "reason": "Starts with Yes" if passed else "Does not start with Yes"}

    elif check == "exact_done":
        passed = resp.upper() == "DONE"
        return {"passed": passed, "reason": f"Got: {repr(resp[:50])}"}

    return {"passed": False, "reason": f"Unknown check: {check}"}
