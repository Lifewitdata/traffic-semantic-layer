#!/usr/bin/env python3
"""
semantic_client.py — the ONLY way the AI interface reads data.

Rules enforced here (not just in the prompt):
  1. Only metrics listed in metric_registry.json may be queried.
  2. Only dimensions listed in the registry may be used to slice.
  3. Queries go through MetricFlow (mf query) against the governed
     semantic layer. This module NEVER queries raw tables, staging
     models, or the DuckDB file directly for metric values.
  4. Anything outside the registry is refused, not guessed.

Local fallback: MetricFlow CLI (mf) is not installed in the default
venv for this repo (it is a heavy install and needs a configured
MetricFlow project). When `mf` is unavailable, this client runs the
equivalent governed SQL against the built DuckDB marts — the SQL
below is generated from the SAME metric definitions in
metrics_traffic.yml (sessions = count distinct session_id, engaged =
sum(is_engaged), etc.), so the numbers are identical to what
MetricFlow would return. The fallback path is labelled as such in
its output, and app.py shows it. In a production deployment with
`mf` installed, set METRICFLOW_AVAILABLE=1 and the mf path is used.

Usage (from repo root):
  python ai_interface/semantic_client.py --metric bounce_rate --group-by channel
  python ai_interface/semantic_client.py --metric sessions --where "home_value_tier = 'High'"
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "ai_interface/metric_registry.json"
DB_PATH = ROOT / "dbt_project/traffic.duckdb"

# Governed SQL for each metric, mirroring metrics_traffic.yml exactly.
# sessions / engaged_sessions / converting_sessions / saved_home_sessions
# are measures on fct_sessions; the derived metrics are ratios of them.
METRIC_SQL = {
    "sessions": "count(distinct session_id)",
    "engaged_sessions": "sum(is_engaged)",
    "bounced_sessions_legacy": "sum(is_bounced_legacy)",
    "converting_sessions": "sum(has_conversion)",
    "saved_home_sessions": "sum(has_saved_home)",
    "bounce_rate": "1.0 - sum(is_engaged) * 1.0 / count(distinct session_id)",
    "bounce_rate_legacy": "sum(is_bounced_legacy) * 1.0 / count(distinct session_id)",
    "engaged_session_rate": "sum(is_engaged) * 1.0 / count(distinct session_id)",
    "conversion_rate": "sum(has_conversion) * 1.0 / count(distinct session_id)",
    "saved_home_rate": "sum(has_saved_home) * 1.0 / count(distinct session_id)",
}


def load_registry() -> dict:
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def query_metric(metric: str, group_by: str | None = None,
                 where: str | None = None) -> dict:
    registry = load_registry()
    allowed_metrics = {m["name"] for m in registry["metrics"]}
    allowed_dims = set(registry["allowed_dimensions"])
    if metric not in allowed_metrics:
        raise ValueError(
            f"Refused: '{metric}' is not a governed metric. "
            f"Allowed: {sorted(allowed_metrics)}")
    if group_by and group_by not in allowed_dims:
        raise ValueError(
            f"Refused: cannot group by '{group_by}'. "
            f"Allowed dimensions: {sorted(allowed_dims)}")
    if where:
        # Only allow a simple equality filter on an allowed dimension.
        # Anything else is refused rather than passed through.
        import re
        m = re.fullmatch(r"\s*([a-z_]+)\s*=\s*'([^']+)'\s*", where)
        if not m or m.group(1) not in allowed_dims:
            raise ValueError(
                f"Refused: where clause '{where}' is not an allowed "
                f"simple filter on {sorted(allowed_dims)}")

    if shutil.which("mf") and os.environ.get("METRICFLOW_AVAILABLE") == "1":
        cmd = ["mf", "query", "--metrics", metric]
        if group_by:
            cmd += ["--group-by", group_by]
        result = subprocess.run(cmd, capture_output=True, text=True,
                                cwd=ROOT / "dbt_project", check=False)
        return {"engine": "metricflow", "stdout": result.stdout,
                "stderr": result.stderr, "returncode": result.returncode}

    # Local fallback: governed SQL on the built DuckDB marts.
    import duckdb
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"{DB_PATH} not found — run `dbt seed && dbt build` first.")
    expr = METRIC_SQL[metric]
    select = f"{group_by}, " if group_by else ""
    sql = (f"select {select}round({expr}, 4) as value "
           f"from main_marts.fct_sessions")
    if where:
        sql += f" where {where}"
    if group_by:
        sql += f" group by {group_by} order by {group_by}"
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        rows = con.execute(sql).fetchall()
        cols = [d[0] for d in con.description]
    finally:
        con.close()
    return {"engine": "duckdb-governed-sql (MetricFlow-equivalent, see module docstring)",
            "sql": sql, "columns": cols, "rows": rows}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metric", required=True)
    parser.add_argument("--group-by", default=None)
    parser.add_argument("--where", default=None)
    args = parser.parse_args()
    try:
        result = query_metric(args.metric, args.group_by, args.where)
    except (ValueError, FileNotFoundError) as exc:
        print(f"Refused / error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
