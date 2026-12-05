# Architecture

## Business problem

Zillow's traffic is reported in three different places — a marketing
dashboard, a product dashboard, and ad-hoc analyst queries — and the
three disagree. The most visible disagreement is bounce rate:
Marketing reports one number, Product reports another, and both are
"right" under their own definition. The same risk applies to every
traffic metric, and it gets worse when an AI assistant answers
questions from raw tables instead of from a governed definition.

This project fixes that with one semantic layer: **one definition
per metric, computed once in dbt + MetricFlow, and consumed by BI
and by AI alike.** If the definition changes, it changes in one
place and every consumer moves together.

## Diagram

```mermaid
flowchart LR
    subgraph raw["Raw"]
        GA4["GA4 export<br/>(BigQuery events_*)<br/>synthetic seed locally"]
        ZHVI["Zillow ZHVI<br/>public file<br/>state, monthly"]
    end
    subgraph staging["Staging"]
        S1["stg_ga4__events<br/>cast, dedupe,<br/>channel macro"]
        S2["stg_zillow__zhvi<br/>cast, long format"]
    end
    subgraph inter["Intermediate"]
        I1["int_ga4__sessions_built<br/>sessionize:<br/>user + ga_session_id"]
        I2["int_ga4__session_engagement<br/>engaged / conversion<br/>flags — once"]
    end
    subgraph marts["Marts (star schema)"]
        F1["fct_sessions<br/>incremental"]
        F2["fct_events<br/>incremental"]
        D1["dim_date"]
        D2["dim_channel"]
        D3["dim_device"]
        D4["dim_geo<br/>+ ZHVI tier"]
    end
    subgraph sem["Semantic layer"]
        SM["MetricFlow<br/>sem_sessions / sem_events<br/>metrics_traffic.yml"]
        TS["time_spine<br/>daily"]
    end
    subgraph consume["Consumers"]
        BI["BI dashboard<br/>Looker Studio / Metabase"]
        AI["AI assistant<br/>registry-only"]
    end
    GA4 --> S1
    ZHVI --> S2
    S1 --> I1
    S1 --> I2
    I1 --> I2
    I2 --> F1
    S1 --> F2
    S2 --> D4
    F1 --> SM
    F2 --> SM
    D1 --> SM
    D2 --> SM
    D3 --> SM
    D4 --> SM
    TS --> SM
    SM --> BI
    SM --> AI
```

## Layers

| Layer | Models | Grain | Materialisation |
|---|---|---|---|
| Seeds | ga4_events_raw, zillow_zhvi_state, state_code_mapping | event / state-month / state | seed |
| Staging | stg_ga4__events, stg_zillow__zhvi | event / state-month | view |
| Intermediate | int_ga4__sessions_built, int_ga4__session_engagement | session | view |
| Marts | fct_sessions, fct_events, dim_date, dim_channel, dim_device, dim_geo | session / event / day / channel / device / state | table (facts incremental) |
| Semantic | sem_sessions, sem_events, metrics_traffic, time_spine | — | table (time_spine only) |

## Key design decisions

1. **Sessionization uses GA4's own session id** (`user_pseudo_id` +
   `ga_session_id`). GA4 assigns the session and ends it after 30
   minutes of inactivity, so re-deriving sessions from a gap would
   double-count. A session is dated by its first event and counted
   once, even if it crosses midnight.
2. **Channel logic lives once**, in `macros/channel_grouping.sql`.
   No model, test, or demo query re-implements it.
3. **Engagement is decided once**, in
   `int_ga4__session_engagement.sql`, under the GA4 rule. Every
   downstream model carries the flags; none re-decides them.
4. **Facts are incremental.** `fct_sessions` is partitioned by
   `session_date` and `fct_events` by `event_date`, clustered by
   `event_name` (BigQuery: `insert_overwrite`; DuckDB local:
   `delete+insert`, same `unique_key`). Re-runs only process dates
   after the current max date.
5. **Home-value tier comes from real ZHVI.** `dim_geo` joins
   traffic state to the March-2025 ZHVI tertiles
   ($294,609 / $417,026). The thresholds are distribution-derived,
   not round numbers — see `metric_catalog.md`.
6. **The semantic layer is the contract.** MetricFlow models
   (`sem_sessions.yml`, `sem_events.yml`) + governed metrics
   (`metrics_traffic.yml`) are the only definitions BI and AI may
   use. `metric_registry.json` is generated from that YAML, so the
   AI allow-list can never drift from the governed set.
7. **Tests at every layer.** 57 data tests in the verified build
   (unique/not_null, accepted values, relationships, and the two
   singular tests: every session has events; bounce + engaged =
   total). A failing test fails the build — see `.github/workflows/`.

## Data

- **GA4 traffic: synthetic, 11,143 events / 2,600 sessions,
  2025-01-01–2025-03-31, 1,400 users, 51 states.** The public GA4
  sample is an ecommerce store, so it cannot stand in for a
  home-search journey. The seed is a deterministic stand-in
  (seed 42, `scripts/generate_ga4_seed.py`) with an explicit
  event-mapping table in the README. It is NOT real Zillow traffic.
- **ZHVI: real.** Zillow Research public file, state level, all
  homes, middle tier, smoothed/seasonally adjusted, monthly.
  Trimmed to 2023-04–2025-03 (24 months, 1,224 rows) by
  `scripts/load_zillow_seed.py`. Vintage downloaded 2026-12-04.

## Verified build (DuckDB, local)

`dbt seed` 3/3, `dbt build` 71/71 PASS (11 models, 57 tests).
Headline numbers are in the README — every one ties to
`dbt_project/traffic.duckdb`.
