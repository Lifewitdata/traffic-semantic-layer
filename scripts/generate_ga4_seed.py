#!/usr/bin/env python3
"""
Generate the SYNTHETIC GA4-like events seed for this project.

This is NOT real Zillow traffic and NOT a real GA4 export. The public
GA4 sample dataset is a Google Merchandise Store (ecommerce), so it
cannot stand in for a home-search journey. Instead this script builds a
realistic, deterministic stand-in with the same shape as a flattened
GA4 BigQuery export (one row per event), mapped explicitly to the
Zillow journey — see the event-mapping table in README.md and in
dbt_project/models/staging/ga4/_ga4__models.yml.

Design (seed = 42, so re-running reproduces the file exactly):
  * 2,600 sessions, 2025-01-01 to 2025-03-31, ~1,800 users (some repeat).
  * Channels: Organic Search, Paid Search, Direct, Organic Social,
    Paid Social, Email, Referral, Display — each with its own
    single-page rate and long-visit rate, so the two bounce
    definitions genuinely diverge by channel (see
    docs/metric_conflict_case_study.md for the measured divergence).
  * Devices: mobile / desktop / tablet.
  * States: weighted toward large Zillow markets (CA, TX, FL, NY, ...).
    The state is the join key to ZHVI in dim_geo, so home-value tier
    also shifts behaviour: high-tier states research longer
    (longer durations, a little more pageviews, slightly lower
    contact rate — expensive homes take more research).
  * Page types: home_page, search_results, listing_detail,
    saved_homes, agent_profile, mortgage_calculator.
  * Events: page_view, view_search_results, view_listing_detail,
    save_home, contact_agent, tour_request, scroll.
    contact_agent / tour_request are the primary conversion
    (lead). save_home is the secondary conversion.

Engagement (GA4 rule, applied in the dbt intermediate layer, not here):
  engaged = session duration > 10s OR pageviews >= 2 OR a conversion
  event (save_home, contact_agent, tour_request) occurred.

Run from the repo root:
  python scripts/generate_ga4_seed.py [--out dbt_project/seeds/ga4_events_raw.csv]
"""
from __future__ import annotations

import argparse
import csv
import random
from datetime import date, datetime, time, timedelta
from pathlib import Path

SEED = 42
N_SESSIONS = 2600
START = date(2025, 1, 1)
END = date(2025, 3, 31)

# channel -> (weight, source, medium, p_single_pageview, p_long_if_single)
CHANNELS = {
    "Organic Search": (0.28, "google", "organic", 0.38, 0.30),
    "Paid Search": (0.22, "google", "cpc", 0.55, 0.45),
    "Direct": (0.16, "(direct)", "(none)", 0.30, 0.35),
    "Organic Social": (0.10, "facebook", "social", 0.62, 0.12),
    "Paid Social": (0.08, "facebook", "cpc", 0.58, 0.18),
    "Email": (0.06, "email", "email", 0.28, 0.40),
    "Referral": (0.06, "zillow-partner", "referral", 0.42, 0.25),
    "Display": (0.04, "google", "display", 0.68, 0.08),
}

# state_code -> traffic weight (sums to ~1.0; remaining states share a small weight)
STATE_WEIGHTS = {
    "CA": 0.12, "TX": 0.09, "FL": 0.08, "NY": 0.07, "WA": 0.045,
    "GA": 0.04, "NC": 0.035, "AZ": 0.035, "IL": 0.035, "CO": 0.035,
    "PA": 0.025, "OH": 0.025, "VA": 0.025, "MA": 0.025, "NJ": 0.025,
    "TN": 0.015, "MI": 0.015, "OR": 0.015, "MD": 0.015, "NV": 0.015,
    "MN": 0.012, "WI": 0.012, "SC": 0.012, "MO": 0.012, "IN": 0.008,
    "UT": 0.008, "CT": 0.008,
}
ALL_STATES = ["AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL",
              "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME",
              "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH",
              "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI",
              "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY"]

DEVICE_WEIGHTS = [("mobile", 0.58), ("desktop", 0.34), ("tablet", 0.08)]

# contact-agent probability if engaged, by channel; tour-request is ~40% of that.
CONTACT_P = {"Paid Search": 0.12, "Organic Search": 0.08, "Direct": 0.10,
             "Email": 0.11, "Referral": 0.06, "Organic Social": 0.02,
             "Paid Social": 0.03, "Display": 0.01}
SAVE_P = {"Paid Search": 0.20, "Organic Search": 0.18, "Direct": 0.22,
          "Email": 0.20, "Referral": 0.14, "Organic Social": 0.10,
          "Paid Social": 0.12, "Display": 0.06}


def weighted(rng, items):
    total = sum(w for _, w in items)
    x = rng.random() * total
    acc = 0.0
    for v, w in items:
        acc += w
        if x <= acc:
            return v
    return items[-1][0]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="dbt_project/seeds/ga4_events_raw.csv")
    args = parser.parse_args()
    rng = random.Random(SEED)

    channel_items = [(k, v[0]) for k, v in CHANNELS.items()]
    # state weights: listed states + a small equal share for the rest
    rest = [s for s in ALL_STATES if s not in STATE_WEIGHTS]
    rest_w = (1.0 - sum(STATE_WEIGHTS.values())) / len(rest)
    state_items = [(k, w) for k, w in STATE_WEIGHTS.items()] + [(s, rest_w) for s in rest]

    # users: 1,800 users, sessions assigned with replacement so some repeat
    users = [f"user_{i:05d}" for i in range(1, 1801)]

    rows = []
    n_days = (END - START).days + 1
    for i in range(1, N_SESSIONS + 1):
        channel = weighted(rng, channel_items)
        _, source, medium, p_single, p_long_single = CHANNELS[channel]
        device = weighted(rng, DEVICE_WEIGHTS)
        state = weighted(rng, state_items)
        user = rng.choice(users)
        day = START + timedelta(days=rng.randrange(n_days))
        # weekends a little quieter, mornings/evenings busier — simple hour draw
        hour = rng.choices(range(7, 23), weights=[2, 3, 4, 5, 6, 7, 8, 8, 7, 6, 6, 7, 8, 7, 5, 4])[0]
        start = datetime.combine(day, time(hour, rng.randrange(60), rng.randrange(60)))
        session_id = 1735689600 + i * 997  # GA4-style numeric session id (synthetic)

        # --- pageview count & duration, channel + tier behaviour ---
        # High-value tier states (CA, NY, WA, MA, CO, NJ, HI, DC, CT, UT, OR, MD...)
        # research longer. We approximate tier here by a fixed high-tier set
        # that matches the ZHVI tertiles in the seed (see dim_geo); the dbt
        # layer computes the tier from ZHVI, this is only the generator's
        # behavioural nudge and is documented as such.
        high_tier = state in {"CA", "NY", "WA", "MA", "CO", "NJ", "HI", "DC",
                              "CT", "UT", "OR", "MD", "NH", "RI", "MT", "ID", "VA"}
        low_tier = state in {"WV", "MS", "OK", "LA", "AR", "IA", "KY", "AL",
                             "OH", "KS", "MI", "MO", "IN", "NE", "ND", "SD"}
        if rng.random() < p_single:
            n_pv = 1
            long_visit = rng.random() < p_long_single * (1.25 if high_tier else 0.9 if low_tier else 1.0)
            duration = rng.randint(11, 90) if long_visit else rng.randint(3, 9)
        else:
            n_pv = rng.choices([2, 3, 4, 5], weights=[0.45, 0.30, 0.15, 0.10])[0]
            if high_tier:
                n_pv = min(5, n_pv + (1 if rng.random() < 0.3 else 0))
            duration = rng.randint(25, 180)
            if high_tier:
                duration = int(duration * 1.25)

        engaged_hint = duration > 10 or n_pv >= 2
        contact_p = CONTACT_P[channel] * (0.8 if high_tier else 1.15 if low_tier else 1.0)
        save_p = SAVE_P[channel]
        has_contact = engaged_hint and rng.random() < contact_p
        has_tour = (not has_contact) and engaged_hint and rng.random() < contact_p * 0.4
        has_save = rng.random() < (save_p if engaged_hint else save_p * 0.3)
        has_search = rng.random() < 0.72
        has_listing = rng.random() < (0.75 if n_pv >= 2 else 0.35)

        # --- build events, in time order ---
        events = []  # (offset_seconds, event_name, page_type, engagement_ms)
        t = 0
        first_page = rng.choice(["search_results", "home_page", "listing_detail"])
        events.append((t, "page_view", first_page, min(duration, 30) * 1000))
        if has_search:
            events.append((t + rng.randint(2, 8), "view_search_results", "search_results", 5000))
        for j in range(1, n_pv):
            t += rng.randint(8, 40)
            page = "listing_detail" if (has_listing or rng.random() < 0.6) else "search_results"
            events.append((t, "page_view", page, rng.randint(5000, 30000)))
            if page == "listing_detail" and rng.random() < 0.7:
                events.append((t + 2, "view_listing_detail", "listing_detail", 8000))
        if has_listing and not any(e[1] == "view_listing_detail" for e in events):
            events.append((t + 3, "view_listing_detail", "listing_detail", 8000))
        if has_save:
            events.append((t + rng.randint(5, 20), "save_home", "listing_detail", 2000))
        if has_contact:
            events.append((t + rng.randint(5, 25), "contact_agent", "listing_detail", 3000))
        if has_tour:
            events.append((t + rng.randint(5, 25), "tour_request", "listing_detail", 3000))
        if rng.random() < 0.35:
            events.append((t + rng.randint(3, 15), "scroll", events[-1][2], 1000))

        events.sort(key=lambda e: e[0])
        # stretch / squeeze so last - first ~= duration (within a few seconds)
        if events:
            span = events[-1][0]
            if span > 0 and abs(span - duration) > 5:
                scale = duration / span
                events = [(int(e[0] * scale), e[1], e[2], e[3]) for e in events]

        for offset, event_name, page_type, eng_ms in events:
            ts = start + timedelta(seconds=offset)
            page_location = f"https://www.zillow.com/{page_type}/" if page_type != "home_page" else "https://www.zillow.com/"
            rows.append({
                "event_date": ts.strftime("%Y%m%d"),
                "event_timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "event_name": event_name,
                "user_pseudo_id": user,
                "ga_session_id": session_id,
                "source": source,
                "medium": medium,
                "device_category": device,
                "geo_state_code": state,
                "geo_state_name": "",
                "page_type": page_type,
                "page_location": page_location,
                "engagement_time_msec": eng_ms,
            })

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fields = ["event_date", "event_timestamp", "event_name", "user_pseudo_id",
              "ga_session_id", "source", "medium", "device_category",
              "geo_state_code", "geo_state_name", "page_type",
              "page_location", "engagement_time_msec"]
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {out} ({len(rows)} events, {N_SESSIONS} sessions, "
          f"{START}..{END}, seed={SEED})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
