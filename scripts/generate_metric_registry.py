#!/usr/bin/env python3
"""
Generate ai_interface/metric_registry.json FROM the governed metrics
YAML — never hand-edit the JSON.

The registry is the allow-list the AI interface may use. If a metric
is added, renamed or redefined, re-run this script and commit the
regenerated JSON with the YAML change, so the two can never drift.

  python scripts/generate_metric_registry.py

Reads:  dbt_project/models/semantic/metrics_traffic.yml
        dbt_project/models/semantic/sem_sessions.yml (dimensions)
Writes: ai_interface/metric_registry.json

The JSON keeps: name, label, description, type, and the dimensions
a question may slice by (channel, device_category, state_code,
home_value_tier, session_date). It deliberately does NOT include
formulas as free text for the LLM to re-derive — the LLM picks a
metric by name and MetricFlow computes it.
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
METRICS_YML = ROOT / "dbt_project/models/semantic/metrics_traffic.yml"
SESSIONS_YML = ROOT / "dbt_project/models/semantic/sem_sessions.yml"
OUT = ROOT / "ai_interface/metric_registry.json"

ALLOWED_DIMENSIONS = [
    "channel",
    "device_category",
    "state_code",
    "home_value_tier",
    "session_date",
]


def main() -> None:
    metrics = yaml.safe_load(METRICS_YML.read_text())["metrics"]
    sessions = yaml.safe_load(SESSIONS_YML.read_text())["semantic_models"][0]
    dims = [d["name"] for d in sessions.get("dimensions", [])]
    allowed = [d for d in ALLOWED_DIMENSIONS if d in dims]

    registry = {
        "generated_from": "dbt_project/models/semantic/metrics_traffic.yml",
        "note": "Generated file — do not hand-edit. Re-run scripts/generate_metric_registry.py after any metric change.",
        "allowed_dimensions": allowed,
        "metrics": [
            {
                "name": m["name"],
                "label": m.get("label", m["name"]),
                "description": m.get("description", ""),
                "type": m.get("type", ""),
            }
            for m in metrics
        ],
    }
    OUT.write_text(json.dumps(registry, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT} ({len(registry['metrics'])} metrics, "
          f"dimensions: {', '.join(allowed)})")


if __name__ == "__main__":
    main()
