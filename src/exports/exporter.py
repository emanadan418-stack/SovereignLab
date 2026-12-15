"""Export experiments to CSV, JSON, and Markdown."""
from __future__ import annotations

import csv
import io
import json
from typing import Any


def to_csv(experiments: list[dict]) -> str:
    """Return CSV string of experiments."""
    if not experiments:
        return ""
    buf = io.StringIO()
    # Flatten nested dicts for CSV
    flat = []
    for exp in experiments:
        row = {}
        for k, v in exp.items():
            if isinstance(v, (dict, list)):
                row[k] = json.dumps(v)
            else:
                row[k] = v
        flat.append(row)
    writer = csv.DictWriter(buf, fieldnames=flat[0].keys())
    writer.writeheader()
    writer.writerows(flat)
    return buf.getvalue()


def to_json(experiments: list[dict]) -> str:
    """Return pretty-printed JSON string."""
    return json.dumps(experiments, indent=2, default=str)


def to_markdown(experiments: list[dict]) -> str:
    """Return Markdown table of experiments (summary columns)."""
    if not experiments:
        return "_No experiments found._"

    cols = ["id", "name", "created_at", "model", "runtime", "dataset"]
    header = "| " + " | ".join(cols) + " |"
    sep = "| " + " | ".join(["---"] * len(cols)) + " |"
    rows = []
    for exp in experiments:
        cells = [str(exp.get(c, "")) for c in cols]
        rows.append("| " + " | ".join(cells) + " |")

    return "\n".join([header, sep] + rows)
