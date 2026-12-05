# Metric catalog

One definition per metric. This file is the human-readable catalog;
the machine-readable definitions are in
`dbt_project/models/semantic/metrics_traffic.yml`. If the two ever
disagree, the YAML is wrong and must be fixed to match this file —
never the other way round.

Period for all verified values below: **2025-01-01–2025-03-31**,
2,600 sessions, 11,143 events, from the built DuckDB marts.
Traffic is synthetic (see README.md); ZHVI is real.

## sessions

- **Definition:** Count of distinct sessions (`session_id`).
- **Formula:** `count(distinct session_id)` on `fct_sessions`.
- **Grain:** One row per session; metric is additive over date,
  channel, device, state, tier.
- **Owner:** Analytics Engineering.
- **Verified value:** 2,600 sessions (1,400 distinct users).
- **Caveats:** A session is dated by its first event, even if it
  crosses midnight. GA4's own session id is used (see
  `architecture.md`).

## engaged_sessions

- **Definition:** Sessions meeting the GA4 engaged rule.
- **Formula:** `sum(is_engaged)` on `fct_sessions`, where
  `is_engaged = 1` if duration > 10s OR pageviews ≥ 2 OR a
  conversion event (save_home, contact_agent, tour_request).
- **Grain:** Session.
- **Owner:** Analytics Engineering.
- **Verified value:** 1,832 engaged sessions.
- **Caveats:** A single-event session has duration 0 by the
  first-minus-last measure, but can still be engaged via a
  conversion event. Duration is first-to-last event, not total
  time on page.

## bounce_rate (governed)

- **Definition:** Share of sessions that are NOT engaged.
- **Formula:** `1 - engaged_sessions / sessions`.
- **Grain:** Session; rate, not additive — always recompute the
  ratio, never average bounce rates.
- **Owner:** Analytics Engineering (agreed with Marketing and
  Product — see `stakeholder_discovery.md`).
- **Verified value:** **29.54%** overall.
  By channel: Email 11.46%, Direct 18.48%, Organic Search 26.44%,
  Referral 26.58%, Paid Search 27.44%, Paid Social 45.00%,
  Organic Social 48.59%, Display 57.63%.
  By home-value tier: High 26.74%, Mid 30.78%, Low 33.62%.
- **Caveats:** This is NOT the single-page rate. Do not compare
  it with any bounce rate computed the legacy way.

## bounce_rate_legacy (RETIRED — do not use for reporting)

- **Definition:** Single-page sessions / sessions.
- **Formula:** `sum(is_bounced_legacy) / sessions`, where
  `is_bounced_legacy = 1` if `pageview_count = 1`.
- **Owner:** Analytics Engineering (retired).
- **Verified value:** 45.15% overall; Paid Search 54.51%,
  Display 66.95%, Email 25.48%.
- **Caveats:** Kept ONLY so the case study can show why it was
  retired. It calls a one-listing, 40-second, contact-the-agent
  visit a bounce. Never put it on a dashboard.

## engaged_session_rate

- **Definition:** Engaged sessions / sessions.
- **Formula:** `engaged_sessions / sessions` (= 1 − bounce_rate).
- **Owner:** Analytics Engineering.
- **Verified value:** **70.46%** overall. By channel: Email 88.54%,
  Direct 81.52%, Organic Search 73.56%, Referral 73.42%,
  Paid Search 72.56%, Paid Social 55.00%, Organic Social 51.41%,
  Display 42.37%.
- **Caveats:** Complement of bounce_rate by construction; the
  singular test `assert_bounce_plus_engaged_equals_total` enforces
  engaged + governed-bounced = total, per channel.

## conversion_rate (lead)

- **Definition:** Share of sessions with a lead — a
  `contact_agent` OR `tour_request` event.
- **Formula:** `converting_sessions / sessions`, where
  `converting_sessions = sum(has_conversion)`.
- **Grain:** Session.
- **Owner:** Analytics Engineering, with Agent Partnerships.
- **Verified value:** **7.62%** overall (198 converting sessions).
  By channel: Email 12.74%, Paid Search 12.64%, Direct 10.85%,
  Organic Search 6.61%, Referral 3.80%, Paid Social 2.73%,
  Organic Social 0.80%, Display 0.00%.
  By home-value tier: Low 9.33%, Mid 7.28%, High 7.22%.
- **Caveats:** This is a **lead**, not a purchase, booking, or
  revenue. Do not call it a purchase conversion rate. A session
  with both a contact and a tour request counts once.

## saved_home_rate (secondary conversion)

- **Definition:** Share of sessions with a `save_home` event.
- **Formula:** `saved_home_sessions / sessions`.
- **Owner:** Product (Home Search).
- **Verified value:** **13.96%** overall (363 sessions).
  By channel: Direct 21.94%, Email 21.02%, Paid Search 15.88%,
  Referral 13.92%, Organic Search 13.22%, Paid Social 7.27%,
  Organic Social 4.42%, Display 3.39%.
- **Caveats:** Saving a home is also a conversion event for the
  engaged rule, so every saved-home session is engaged by
  definition.

## home_value_tier (dimension, not a metric)

- **Definition:** Low / Mid / High, from the real ZHVI.
- **Derivation:** Tertiles of ZHVI on 2025-03-31 across all 51
  states + DC: p33 = $294,609.41, p67 = $417,025.82.
  Low: ZHVI < $294,609. Mid: $294,609–$417,026.
  High: ZHVI > $417,026.
- **Verified values:** ZHVI March 2025 ranges $172,812.61
  (West Virginia) to $837,478.64 (Hawaii). Top 5: Hawaii
  $837,478.64, California $771,160.17, Massachusetts $639,644.44,
  Washington $593,318.18, District of Columbia $588,818.52.
  Tiers split the 51 states 17 / 17 / 17.
  Traffic by tier: High 1,122 sessions, Mid 1,017, Low 461.
  Average session duration: High 77.0s, Mid 65.6s, Low 58.6s.
- **Caveats:** Tiers are fixed to the March-2025 tertiles so they
  are stable and auditable. If the ZHVI vintage changes, recompute
  the tertiles and update `dim_geo.sql` and this catalog together.
  ZHVI is monthly and state-level; it is joined to daily sessions
  by state and by the latest month in the traffic quarter.
