# Stakeholder discovery

Questions asked before building, by stakeholder. The answers shaped
the metric definitions in `metric_catalog.md` — in particular, the
governed bounce rate and the lead definition of conversion.

## Marketing — Paid Search

The team that spends the money and is judged on the traffic it buys.

1. When you say "bounce rate" in your weekly report, what do you
   mean by it — a session that left after one page, or a session
   that did nothing?
2. Which channel do you defend most often when its bounce rate is
   questioned, and what would you show to defend it?
3. Is a visitor who lands on one listing and contacts the agent a
   bounce or a success in your reporting?
4. What does a "good" week look like for Paid Search — more
   sessions, a lower bounce rate, or more leads?
5. Do you compare bounce rate across channels, or only within a
   channel over time? (Cross-channel comparison is what made the
   legacy definition dangerous — see the case study.)
6. How quickly do you need the numbers after a campaign change —
   daily, or is weekly enough? (This sets the freshness SLA.)

What we took from it: Marketing needed a bounce rate that does not
punish high-intent single-listing visits, and a lead metric they
could tie to spend. Conversion is therefore defined as a lead
(contact_agent / tour_request), not a pageview.

## Product — Home Search

The team that owns the search results and listing pages.

1. What does a good home-search session look like to you — many
   listings viewed, or one listing viewed carefully?
2. When a session has exactly one pageview, how often is that a
   satisfied user (found the listing, saved it, contacted the
   agent) versus a lost user?
3. Which page matters more for engagement: the search results page
   or the listing detail page?
4. Do you care more about saved homes or about agent contacts, and
   should they count equally as "conversion"?
5. Does home price change how people search — do high-value
   markets behave differently from low-value ones?
6. What would you change on the listing page if you knew bounce
   was 27% instead of 55% for Paid Search?

What we took from it: a single pageview is not a failure signal on
a listing page, and price tier changes search behaviour — which is
why `dim_geo` joins traffic to ZHVI tiers, and why saved-home rate
is kept as a separate secondary metric instead of being folded
into the lead rate.

## Agent Partnerships (agent teams)

The team that receives the leads and judges their quality.

1. What counts as a lead for you — a contact_agent event, a tour
   request, or both? Are they equal?
2. Is a lead from Paid Search worth the same as a lead from
   Organic Search?
3. Do leads from high-value markets behave differently — do they
   convert to tours at a different rate?
4. What lead volume per week would you notice going missing?
5. If traffic goes up but leads stay flat, is that a traffic
   problem or a listing problem — and which number would tell you?

What we took from it: contact_agent and tour_request both count as
a lead, a session with both counts once, and the lead rate is
reported by channel and by home-value tier — not as a single
overall number.

## Decisions recorded

| Decision | Decided with | Where it lives |
|---|---|---|
| Bounce = 1 − engaged / sessions (GA4 rule) | Marketing + Product | `int_ga4__session_engagement.sql`, `metrics_traffic.yml` |
| Conversion = lead (contact_agent or tour_request) | Agent Partnerships | `metric_catalog.md`, `metrics_traffic.yml` |
| Saved-home rate kept separate (secondary) | Product | `metrics_traffic.yml` |
| Home-value tier from ZHVI tertiles | Product | `dim_geo.sql`, `metric_catalog.md` |
| One channel definition, in the macro | All | `macros/channel_grouping.sql` |
| Freshness: GA4 daily, ZHVI monthly | Analytics Engineering | `_ga4__sources.yml`, nightly workflow |
