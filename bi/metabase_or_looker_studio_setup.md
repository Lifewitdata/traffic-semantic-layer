# BI setup — traffic overview dashboard

The dashboard reads **only the governed metrics** in
`dbt_project/models/semantic/metrics_traffic.yml`. It never queries
raw events, staging, or seeds. If you are building it in Looker
Studio or Metabase, point it at the marts (`fct_sessions` joined to
`dim_channel`, `dim_device`, `dim_geo`, `dim_date`) and use the
metric definitions in `docs/metric_catalog.md` — do not re-derive
any metric in the BI tool.

## Data source

- **Local (DuckDB):** `dbt_project/traffic.duckdb`, schema
  `main_marts` — tables `fct_sessions`, `fct_events`, `dim_date`,
  `dim_channel`, `dim_device`, `dim_geo`. Metabase can connect to
  DuckDB directly; Looker Studio cannot, so for Looker Studio
  export the marts to BigQuery (prod profile) or to a CSV extract
  and use that as the source.
- **Prod (BigQuery):** dataset `traffic_marts` (see
  `dbt_project/profiles.yml.example`). Same table names.

## Pages / tiles

1. **Overview (scorecards, Q1 2025):** Sessions **2,600** ·
   Bounce rate (governed) **29.54%** · Engaged session rate
   **70.46%** · Conversion rate (lead) **7.62%** · Saved-home rate
   **13.96%**. Period filter: session_date.
2. **By channel (table + bar):** sessions, bounce_rate, engaged
   rate, conversion_rate per channel. Sort by sessions desc.
   Organic Search 711 · Paid Search 554 · Direct 433 ·
   Organic Social 249 · Paid Social 220 · Referral 158 ·
   Email 157 · Display 118.
3. **By home-value tier:** sessions, bounce, conversion per tier.
   High 1,122 sessions / 26.74% bounce / 7.22% conversion ·
   Mid 1,017 / 30.78% / 7.28% · Low 461 / 33.62% / 9.33%.
4. **By state (map / table, top 10):** CA 302 · TX 249 · FL 233 ·
   NY 162 · WA 110 · GA 106 · CO 95 · AZ 91 · NC 89 · VA 73.
   Colour by bounce_rate; tooltip shows ZHVI (March 2025) and tier.
5. **Trend (monthly line):** sessions and bounce_rate by month.
   Jan 850 / 30.59% · Feb 819 / 27.84% · Mar 931 / 30.08%.

## Definitions on the dashboard

Put the governed definition under each tile, in plain words:

- Bounce rate = 1 − engaged sessions / sessions. Engaged =
  >10s or 2+ pageviews or a conversion event.
- Conversion rate = sessions with a lead (contact_agent or
  tour_request) / sessions. A lead, not a purchase.
- Home-value tier = Low / Mid / High from March-2025 ZHVI
  tertiles ($294,609 / $417,026).

## Screenshots

`bi/screenshots/` — add screenshots of the built dashboard here
once it is published, and name them by page
(`01-overview.png`, `02-by-channel.png`, ...). No screenshots are
committed yet; the numbers above are the verified values the
screenshots must show. If a screenshot ever disagrees with the
catalog, the dashboard is wrong, not the catalog.
