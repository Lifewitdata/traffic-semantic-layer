# traffic-semantic-layer

**One trusted answer for Zillow home-search traffic — for BI and for AI.**

Marketing reported one bounce rate, Product reported another, and
both were "right" under their own definition. This project ends
that: one dbt + MetricFlow semantic layer, one definition per
metric, consumed by the dashboard and by the AI assistant alike.

Built for an **Analytics Engineer** role at Zillow. It is a
portfolio project — it is not Zillow internal data, and it does not
claim Zillow employment.

## Verified headline numbers (Q1 2025, 2025-01-01–2025-03-31)

Every number below comes from the built DuckDB marts
(`dbt_project/traffic.duckdb`). Reproduce them with
`dbt seed && dbt build`, then the queries in `before_after_demo/`.

| Metric | Value |
|---|---|
| Sessions | **2,600** (1,400 users) |
| Events | **11,143** |
| Bounce rate — governed (`1 − engaged/sessions`) | **29.54%** |
| Bounce rate — legacy, retired (`single-page/sessions`) | 45.15% |
| Engaged session rate | **70.46%** (1,832 engaged) |
| Conversion rate — lead (`contact_agent` or `tour_request`) | **7.62%** (198 sessions) |
| Saved-home rate | **13.96%** (363 sessions) |
| Avg session duration | 69.3s · avg pageviews 2.1 |

By channel:

| Channel | Sessions | Bounce (gov.) | Bounce (legacy) | Engaged | Conversion |
|---|---:|---:|---:|---:|---:|
| Organic Search | 711 | 26.44% | 38.12% | 73.56% | 6.61% |
| Paid Search | 554 | 27.44% | 54.51% | 72.56% | 12.64% |
| Direct | 433 | 18.48% | 32.56% | 81.52% | 10.85% |
| Organic Social | 249 | 48.59% | 60.64% | 51.41% | 0.80% |
| Paid Social | 220 | 45.00% | 55.45% | 55.00% | 2.73% |
| Referral | 158 | 26.58% | 43.04% | 73.42% | 3.80% |
| Email | 157 | 11.46% | 25.48% | 88.54% | 12.74% |
| Display | 118 | 57.63% | 66.95% | 42.37% | 0.00% |

By home-value tier (ZHVI, see below):

| Tier | Sessions | Bounce (gov.) | Conversion | Avg duration |
|---|---:|---:|---:|---:|
| High | 1,122 | 26.74% | 7.22% | 77.0s |
| Mid | 1,017 | 30.78% | 7.28% | 65.6s |
| Low | 461 | 33.62% | 9.33% | 58.6s |

Top states: CA 302 sessions (bounce 25.17%), TX 249 (32.13%),
FL 233 (32.62%), NY 162 (25.93%), WA 110 (28.18%).

## The conflict this project settles

Overall the two bounce definitions differ by **15.61 pp**
(29.54% governed vs 45.15% legacy). Paid Search is the worst case:
**27.44% vs 54.51%** — a 27.08 pp gap. A Paid Search visitor who
lands on one listing, spends 40 seconds and contacts the agent was
called a bounce by the old definition. That is a lead, not a bounce.
Full case study: `docs/metric_conflict_case_study.md`. Reproduce it:
`before_after_demo/comparison.ipynb` (executed, outputs saved).

## Data — read this first

### GA4 traffic: SYNTHETIC stand-in (not real Zillow traffic)

The public GA4 sample dataset is a Google Merchandise Store
(ecommerce). It cannot stand in for a home-search journey, so this
project uses a realistic synthetic GA4-like seed instead:
**11,143 events / 2,600 sessions, 2025-01-01–2025-03-31**,
deterministic (seed 42, `scripts/generate_ga4_seed.py`).
It is **not** real Zillow traffic and **not** a real GA4 export.
The seed is already flattened to the shape of a GA4 BigQuery
export (one row per event); in production, `stg_ga4__events`
would additionally unnest `event_params` — that step is documented
in the model header rather than faked.

Event mapping to the Zillow journey:

| GA4 event in the seed | Zillow meaning |
|---|---|
| `page_view` (home_page) | Zillow home page view |
| `page_view` + `view_search_results` | Search results page |
| `page_view` + `view_listing_detail` | Listing detail page |
| `save_home` | Saved a home (secondary conversion) |
| `contact_agent` | Contacted the listing agent (lead) |
| `tour_request` | Requested a tour (lead) |
| `scroll` | Scroll engagement |

### ZHVI: REAL Zillow Research data

Zillow Home Value Index, state level, all homes (SFR + condo),
middle tier, smoothed and seasonally adjusted, monthly. Public file:
`https://files.zillowstatic.com/research/public_csvs/zhvi/State_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv`
Trimmed to **2023-04–2025-03 (24 months, 1,224 rows)** by
`scripts/load_zillow_seed.py` (vintage downloaded 2026-12-04;
the upstream file then ran through 2026-10-31).
March 2025 ZHVI ranges **$172,812.61 (West Virginia) to
$837,478.64 (Hawaii)**. Home-value tiers are the tertiles of
March-2025 ZHVI across all 51 states + DC:
**Low < $294,609 · Mid $294,609–$417,026 · High > $417,026**
(17 / 17 / 17 states).

## Architecture

```
raw (GA4 seed + ZHVI seed)
  → staging (stg_ga4__events, stg_zillow__zhvi)
  → intermediate (sessionize, engagement flags)
  → marts (fct_sessions, fct_events, dim_date/channel/device/geo)
  → semantic layer (MetricFlow: sem_sessions, sem_events, metrics_traffic, time_spine)
  → BI dashboard + AI assistant
```

Full diagram and design decisions: `docs/architecture.md`.
Metric definitions, owners, caveats: `docs/metric_catalog.md`.
Stakeholder questions: `docs/stakeholder_discovery.md`.

Key rules: channel logic lives **once** in
`macros/channel_grouping.sql`; engagement is decided **once** in
`int_ga4__session_engagement.sql` under the GA4 rule
(duration > 10s OR 2+ pageviews OR a conversion event);
a session is dated by its first event and counted once even if it
crosses midnight; facts are incremental
(BigQuery `insert_overwrite` partitioned by date, DuckDB local
`delete+insert`, same `unique_key`).

## How to run locally (5 steps)

```bash
# 1. Create the venv and install (dbt 1.9 pinned — dbt-core and
#    dbt-duckdb must match; do not upgrade one without the other)
python3 -m venv venv
venv/bin/pip install -r requirements.txt

# 2. Install dbt packages (dbt_utils, dbt_expectations)
cd dbt_project && ../venv/bin/dbt deps

# 3. Load the seeds (synthetic GA4 + real ZHVI + state mapping)
../venv/bin/dbt seed --profiles-dir .

# 4. Build everything (models + tests)
../venv/bin/dbt build --profiles-dir .

# 5. Check the headline numbers
../venv/bin/dbt show --profiles-dir . --select fct_sessions
# or: python -c "import duckdb; ..."
```

Verified on 2026-12-04: `dbt seed` **3/3**, `dbt build`
**71/71 PASS** (11 models, 57 data tests, 10 metrics,
2 semantic models, 2 exposures). `dbt docs generate` also works
from `dbt_project/` (see below).

Reproduce the seeds any time:

```bash
python scripts/load_zillow_seed.py        # re-downloads + trims ZHVI
python scripts/generate_ga4_seed.py       # regenerates the synthetic GA4 seed (seed 42)
python scripts/generate_metric_registry.py  # regenerates ai_interface/metric_registry.json from the metrics YAML
```

## DuckDB vs BigQuery — what is claimed

| | DuckDB (local) | BigQuery (prod) |
|---|---|---|
| Status | **Verified — this is the run in this repo** | Documented profile only, **NOT run live** |
| Profile | `dbt_project/profiles.yml` (dev) | `dbt_project/profiles.yml.example` (prod) — fill in your own project, no credentials committed |
| Incremental | `delete+insert`, `unique_key` | `insert_overwrite`, partitioned by date, `fct_events` clustered by `event_name` |
| MetricFlow | YAML validated by `dbt parse` (10 metrics, 2 semantic models, daily time spine). The `mf` CLI is **not** installed in the default venv, so `mf validate-configs` / `mf query` were **not** run live. The AI client (`ai_interface/semantic_client.py`) runs the MetricFlow-equivalent governed SQL on the built DuckDB marts and labels that path as such; with `mf` installed and `METRICFLOW_AVAILABLE=1` it calls `mf query` instead. | `mf` is the intended engine |

No live BigQuery run, no live Snowflake run, and no Zillow
employment are claimed anywhere in this repo.

## The semantic layer

`dbt_project/models/semantic/`:

- `sem_sessions.yml` / `sem_events.yml` — MetricFlow semantic
  models (entities, dimensions, measures).
- `metrics_traffic.yml` — the governed metrics: `sessions`,
  `bounce_rate`, `engaged_session_rate`, `conversion_rate`
  (lead), `saved_home_rate`, plus `bounce_rate_legacy` (retired).
- `time_spine.sql` + `_time_spine.yml` — daily time spine
  (dbt 1.9 `time_spine:` configuration).

## AI interface

`ai_interface/` — a Streamlit app + CLI that answers ONLY from
the governed metric registry (`metric_registry.json`, generated
from the metrics YAML — never hand-edited). It calls MetricFlow
via `semantic_client.py` and **never queries raw tables**.
The system prompt (`prompts/system_prompt.md`) forces
registry-only answers and refusal outside the registry.
Eval set: `eval_questions.yml` — 19 questions (18 in-scope with
expected answers computed from the built marts, 1 out-of-scope
that must be refused: "What is our revenue by channel?").

```bash
# CLI (no Streamlit needed)
venv/bin/python ai_interface/semantic_client.py --metric bounce_rate --group-by channel
venv/bin/python ai_interface/semantic_client.py --metric conversion_rate
# Streamlit
venv/bin/streamlit run ai_interface/app.py
```

## BI

`bi/metabase_or_looker_studio_setup.md` — dashboard spec (5 pages)
with the verified numbers each tile must show. The dashboard reads
only the governed metrics. Screenshots go in `bi/screenshots/`
(none committed yet).

## CI

`.github/workflows/dbt_ci.yml` — Slim CI on PRs
(`dbt build --select state:modified+`, with a full-build fallback
when no prior manifest exists).
`.github/workflows/dbt_nightly.yml` — nightly seed + build + test
at 02:00 UTC, with a failure-alert job (wire a Slack webhook
secret to enable it).

## Repo map

```
traffic-semantic-layer/
├── README.md
├── requirements.txt            # dbt-core 1.9.6, dbt-duckdb 1.9.6, ...
├── docs/                       # architecture, metric_catalog,
│                               # metric_conflict_case_study, stakeholder_discovery
├── dbt_project/                # dbt_project.yml, packages.yml,
│   ├── profiles.yml.example    # BigQuery prod (no credentials)
│   ├── profiles.yml            # DuckDB local (gitignored in a real repo;
│   │                           # kept here so the 5-step run works as written)
│   ├── seeds/                  # ga4_events_raw, zillow_zhvi_state, state_code_mapping
│   ├── models/staging/ga4/     # sources + staging models
│   ├── models/intermediate/    # sessionize + engagement
│   ├── models/marts/           # fct_* (incremental), dim_*
│   ├── models/semantic/        # MetricFlow models + metrics + time_spine
│   ├── tests/                  # generic + 2 singular tests
│   ├── macros/channel_grouping.sql
│   └── exposures.yml           # dashboard + AI assistant
│                               # (dbt also loads models/_exposures.yml — dbt
│                               # only parses exposures under models/)
├── before_after_demo/          # analyst A/B SQL, governed definition,
│                               # comparison.ipynb (executed)
├── bi/                         # dashboard setup + screenshots/
├── ai_interface/               # app.py, semantic_client.py,
│                               # metric_registry.json (generated), prompts/, eval_questions.yml
├── scripts/                    # load_zillow_seed.py, generate_ga4_seed.py,
│                               # generate_metric_registry.py
└── .github/workflows/          # dbt_ci.yml, dbt_nightly.yml
```

## Limits (stated plainly)

- Traffic is synthetic. The numbers are real outputs of a real
  build, but they describe the synthetic stand-in, not Zillow.
- BigQuery and MetricFlow CLI were not run live (see the table
  above). The semantic YAML is validated by `dbt parse` (which
  enforces semantic-model, metric and time-spine rules — it caught
  real errors during the build), by `dbt compile`, and by a manual
  cross-check that every measure, metric and dimension references
  a real model column and that `metric_registry.json` matches
  `metrics_traffic.yml` exactly. The `mf` CLI itself is not
  available here: `metricflow` 0.214.0 is installed only as a dbt
  library dependency, with no `mf` console script (`/usr/bin/mf`
  is TeX Metafont, not MetricFlow). The MetricFlow-equivalent SQL
  path is verified against the DuckDB marts for every eval question.
- The dashboard has a written spec, not committed screenshots yet.
- `dbt_expectations` 0.10.4 is used (0.10.9 is not compatible with
  dbt 1.9); the package is deprecated upstream in favour of
  `metaplane/dbt_expectations` — noted in `packages.yml`.
