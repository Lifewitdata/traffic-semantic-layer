#!/usr/bin/env python3
"""
Zillow traffic AI assistant — Streamlit app (CLI mode also supported).

The assistant answers ONLY from the governed metric registry
(ai_interface/metric_registry.json). It never queries raw tables,
never invents a metric, and refuses out-of-scope questions.

How it works:
  1. The user asks a question in plain English.
  2. The app (with the system prompt in prompts/system_prompt.md)
     picks ONE metric from the registry and at most one allowed
     dimension to group by, plus an optional simple filter.
  3. semantic_client.query_metric() runs it through MetricFlow
     (or the governed DuckDB fallback — see semantic_client.py).
  4. The answer is the MetricFlow result, with the metric name and
     definition shown, so the user can check it.

Run:
  streamlit run ai_interface/app.py
  # or CLI, without Streamlit:
  python ai_interface/semantic_client.py --metric bounce_rate --group-by channel

No LLM API key is required for the CLI path, and no LLM call is
made in this repo — the "LLM" step is the registry-constrained
mapping in prompts/system_prompt.md, implemented here as a small
keyword router so the demo runs offline. In production, replace
`route_question()` with an LLM call that uses the same system
prompt and the same registry, and keep semantic_client.py as the
only data path.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ai_interface"))

from semantic_client import load_registry, query_metric  # noqa: E402

# Small offline router: maps a question to (metric, group_by, where).
# This is a demo stand-in for the LLM step described in
# prompts/system_prompt.md — the constraints are the same.
ROUTERS = [
    (r"bounce", "bounce_rate"),
    (r"engaged", "engaged_session_rate"),
    (r"conversion|lead|contact agent|tour", "conversion_rate"),
    (r"saved.?home", "saved_home_rate"),
    (r"how many sessions|number of sessions|sessions", "sessions"),
]

DIMENSION_WORDS = {
    "channel": ["channel", "by channel"],
    "home_value_tier": ["tier", "home-value tier", "home value tier"],
    "device_category": ["device", "mobile", "desktop"],
    "state_code": ["state", "california", "texas", "florida", "new york"],
}

STATE_NAMES = {
    "california": "CA", "texas": "TX", "florida": "FL", "new york": "NY",
    "washington": "WA", "colorado": "CO", "georgia": "GA",
}


def route_question(question: str):
    q = question.lower()
    for pattern, metric in ROUTERS:
        if re.search(pattern, q):
            group_by = None
            where = None
            for dim, words in DIMENSION_WORDS.items():
                if any(w in q for w in words):
                    group_by = dim
                    break
            for name, code in STATE_NAMES.items():
                if name in q:
                    where = f"state_code = '{code}'"
                    group_by = None
                    break
            if "high" in q and "tier" in q:
                where = "home_value_tier = 'High'"
                group_by = None
            if "low" in q and "tier" in q:
                where = "home_value_tier = 'Low'"
                group_by = None
            return metric, group_by, where
    return None, None, None


def answer(question: str) -> str:
    registry = load_registry()
    allowed = {m["name"] for m in registry["metrics"]}
    metric, group_by, where = route_question(question)
    if metric is None or metric not in allowed:
        return ("I can't answer that from the governed traffic metrics. "
                "I can only answer questions about: "
                + ", ".join(sorted(allowed))
                + ", sliced by channel, device, state or home-value tier. "
                "Try e.g. 'What is the bounce rate by channel?'")
    try:
        result = query_metric(metric, group_by, where)
    except (ValueError, FileNotFoundError) as exc:
        return f"Refused / error: {exc}"
    label = next(m["label"] for m in registry["metrics"] if m["name"] == metric)
    lines = [f"{label} ({metric}) — governed metric, via {result.get('engine', 'MetricFlow')}"]
    if "rows" in result:
        for row in result["rows"]:
            lines.append(" | ".join(str(v) for v in row))
    else:
        lines.append(str(result))
    return "\n".join(lines)


def main() -> None:
    try:
        import streamlit as st
    except ImportError:
        print("Streamlit is not installed. CLI mode:")
        print("  python ai_interface/semantic_client.py --metric bounce_rate --group-by channel")
        print()
        print(answer("What is the bounce rate by channel?"))
        return
    st.title("Zillow traffic — governed metrics assistant")
    st.write("Answers come only from the governed metric registry, via MetricFlow. "
             "No raw tables, no invented metrics.")
    registry = load_registry()
    st.write("Available metrics: " + ", ".join(m["name"] for m in registry["metrics"]))
    question = st.text_input("Ask a traffic question",
                             "What is the bounce rate by channel?")
    if st.button("Ask"):
        st.code(answer(question))


if __name__ == "__main__":
    main()
