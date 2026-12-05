#!/usr/bin/env python3
"""
Download the real public Zillow Research ZHVI (state) file and reshape it
into the long-format seed used by this project.

Source (public, no key required):
  https://files.zillowstatic.com/research/public_csvs/zhvi/State_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv
  File: State ZHVI, all homes (SFR + condo), middle tier (0.33-0.67),
  smoothed, seasonally adjusted, monthly.

What this script does:
  1. Downloads the wide ZHVI CSV (one row per state, one column per month).
  2. Keeps months 2023-04-30 to 2025-03-31 inclusive (24 months, ending
     on the last traffic month in this project).
  3. Melts it to long format: state_code, state_name, zhvi_month, zhvi_value.
  4. Writes dbt_project/seeds/zillow_zhvi_state.csv
     and dbt_project/seeds/state_code_mapping.csv (all 50 states + DC).

Vintage: the upstream file is updated monthly by Zillow Research. The
version used for the verified build in this repo was downloaded
2026-12-04; at that date the file ran through 2026-10-31. Re-running
this script will fetch the newest vintage — the 2023-04..2025-03
window itself is unchanged, so values in that window should be stable
apart from Zillow's own revisions.

Run from the repo root:
  python scripts/load_zillow_seed.py [--out-dir dbt_project/seeds]
  python scripts/load_zillow_seed.py --from-file /path/to/downloaded.csv
"""
from __future__ import annotations

import argparse
import csv
import sys
import urllib.request
from pathlib import Path

ZHVI_URL = (
    "https://files.zillowstatic.com/research/public_csvs/zhvi/"
    "State_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv"
)
START_MONTH = "2023-04-30"
END_MONTH = "2025-03-31"

STATE_CODES = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR",
    "California": "CA", "Colorado": "CO", "Connecticut": "CT",
    "Delaware": "DE", "District of Columbia": "DC", "Florida": "FL",
    "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID", "Illinois": "IL",
    "Indiana": "IN", "Iowa": "IA", "Kansas": "KS", "Kentucky": "KY",
    "Louisiana": "LA", "Maine": "ME", "Maryland": "MD",
    "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN",
    "Mississippi": "MS", "Missouri": "MO", "Montana": "MT",
    "Nebraska": "NE", "Nevada": "NV", "New Hampshire": "NH",
    "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY",
    "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH",
    "Oklahoma": "OK", "Oregon": "OR", "Pennsylvania": "PA",
    "Rhode Island": "RI", "South Carolina": "SC",
    "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX",
    "Utah": "UT", "Vermont": "VT", "Virginia": "VA",
    "Washington": "WA", "West Virginia": "WV", "Wisconsin": "WI",
    "Wyoming": "WY",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=ZHVI_URL)
    parser.add_argument("--from-file", default=None,
                        help="Use a local copy of the wide ZHVI CSV instead of downloading.")
    parser.add_argument("--out-dir", default="dbt_project/seeds")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.from_file:
        text = Path(args.from_file).read_text(encoding="utf-8")
    else:
        print(f"Downloading {args.url} ...")
        with urllib.request.urlopen(args.url, timeout=120) as resp:
            text = resp.read().decode("utf-8")
        print(f"Downloaded {len(text):,} characters.")

    rows = list(csv.DictReader(text.splitlines()))
    month_cols = [c for c in rows[0].keys()
                  if len(c) == 10 and c[4] == "-" and START_MONTH <= c <= END_MONTH]
    month_cols.sort()
    print(f"States in file: {len(rows)}; months kept: {month_cols[0]}..{month_cols[-1]} "
          f"({len(month_cols)} months)")

    long_rows = []
    missing_codes = []
    for r in rows:
        state_name = r["RegionName"].strip()
        code = STATE_CODES.get(state_name)
        if code is None:
            missing_codes.append(state_name)
            continue
        for m in month_cols:
            v = (r.get(m) or "").strip()
            if v == "":
                continue
            long_rows.append({
                "state_code": code,
                "state_name": state_name,
                "zhvi_month": m,
                "zhvi_value": f"{float(v):.2f}",
            })
    if missing_codes:
        print(f"WARNING: no code for {missing_codes}", file=sys.stderr)

    zhvi_path = out_dir / "zillow_zhvi_state.csv"
    with zhvi_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["state_code", "state_name", "zhvi_month", "zhvi_value"])
        w.writeheader()
        w.writerows(long_rows)
    print(f"Wrote {zhvi_path} ({len(long_rows)} rows)")

    map_path = out_dir / "state_code_mapping.csv"
    with map_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["state_name", "state_code"])
        w.writeheader()
        for name in sorted(STATE_CODES):
            w.writerow({"state_name": name, "state_code": STATE_CODES[name]})
    print(f"Wrote {map_path} ({len(STATE_CODES)} rows: 50 states + DC)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
