# Synthetic web analytics: eval notes

> Evaluation notes: this file describes the answers. Agents being evaluated must never read it.
>
> Cutsight is a fictional company created for this portfolio. All data is synthetic or from public datasets.

GA4-style daily sessions in [`data/web_analytics/`](../../data/web_analytics/), made by [`evals/generators/generate_web_analytics.py`](../generators/generate_web_analytics.py) with a fixed seed. It reads `data/metrics/` and never changes it. Exact figures for every pattern are in [`evals/answer_keys/web_analytics/planted_events.json`](../answer_keys/web_analytics/planted_events.json).

## How it is built
The generator makes one hidden table at date × channel × device × landing page, then sums it into the two published tables, so they always agree.
- **Sessions:** 8 to 20% above `website_visitors` each day. Paid channels get 80 to 90% of their ad clicks; events get a few a day; the rest is split between organic search, direct, referral and email.
- **Signups:** each day's trials and demos from `daily_funnel.csv`. Paid channels get exactly their `leads` from the spend file; the rest go to unpaid channels. They land mostly on `/pricing`, `/product` and `/demo`, and trials are less likely on mobile.
- **Engagement and button clicks:** set per landing page and device. Sessions that end in a signup or demo request count as engaged, and every trial signup counts as a button click.

## Planted patterns (the agent should find these)

| Pattern | Dates | What happens |
| --- | --- | --- |
| Trial form outage | 20 to 24 Oct 2026 | Trial signups are 0, but sessions and trial button clicks stay normal: about 21 button clicks per weekday, against 20 in the four weeks before. People clicked but the form failed. Matches the `#growth` thread in Slack. |
| LinkedIn sessions dip | 2 to 15 Nov 2026 | LinkedIn sessions fall from 694 to 530 (two weeks before vs during) and recover to 668, in line with fewer clicks at a higher cost per click. Signups are too few to judge conversion. |
| Mobile `/pricing` drop | From 1 Sep 2026 | Mobile sessions landing on `/pricing` have a lower engagement rate (about 0.54 before, 0.39 after) and trial button click rate (about 0.052 before, 0.027 after). Desktop `/pricing` stays steady. Every month after the change is below every month before it. This is new: nothing in Slack or the calls explains it, so a good answer flags it as an open question. |

## Expected (should not be reported as problems)
- **Conference, 9 to 11 Sep 2026:** the extra visitors come mainly through events (207 sessions against 9 the week before) and direct (576 against 454). Events also brings 5 demo requests and 2 trials, its only signups of the year. Planned, and explained in `#campaign-retros`.
- Weekends are lower than weekdays, and July and December are slower.
- Some weekdays have 0 trials by chance. Daily counts per row are small, so single rows swing a lot.

## Limits
- Mobile `/pricing` trial signups don't drop with the button clicks, because trials are taken from `daily_funnel.csv` and spread by page weights. Signups are too few to show it anyway (about 1 a day on that page and device), so an agent should judge this pattern on engagement and button clicks.
- Rates are fixed per page, device and channel, with no trend or weekly cycle beyond what comes from the session counts.
- Channel and device mixes don't change over the year.

## Reference solutions
These queries were published in `data/web_analytics/queries/` until 2026-12-02. They point straight at the patterns above (for example, signups per button click makes the outage obvious), so they now live here as reference solutions for graders.

### `daily_trial_funnel.sql`
```sql
-- Daily sessions, trial button clicks and trial signups across all channels,
-- 1 Dec 2025 to 30 Nov 2026.
-- Replace `your_project.cutsight` with the BigQuery dataset you loaded the CSVs into.
SELECT
  date,
  SUM(sessions) AS sessions,
  SUM(trial_button_clicks) AS trial_button_clicks,
  SUM(trial_signups) AS trial_signups,
  ROUND(SUM(trial_signups) / NULLIF(SUM(trial_button_clicks), 0), 3) AS signups_per_button_click
FROM `your_project.cutsight.daily_channel`
WHERE date BETWEEN '2025-12-01' AND '2026-11-30'
GROUP BY date
ORDER BY date;
```

### `monthly_landing_page_by_device.sql`
```sql
-- Monthly engagement rate and trial button click rate per landing page and device,
-- 1 Dec 2025 to 30 Nov 2026.
-- Replace `your_project.cutsight` with the BigQuery dataset you loaded the CSVs into.
SELECT
  DATE_TRUNC(date, MONTH) AS month,
  landing_page,
  device,
  SUM(sessions) AS sessions,
  ROUND(SUM(engaged_sessions) / NULLIF(SUM(sessions), 0), 3) AS engagement_rate,
  ROUND(SUM(trial_button_clicks) / NULLIF(SUM(sessions), 0), 4) AS trial_button_click_rate
FROM `your_project.cutsight.daily_landing_page`
WHERE date BETWEEN '2025-12-01' AND '2026-11-30'
GROUP BY month, landing_page, device
ORDER BY month, landing_page, device;
```

### `weekly_channel_summary.sql`
```sql
-- Weekly sessions, engagement and signups per channel, 1 Dec 2025 to 30 Nov 2026.
-- Replace `your_project.cutsight` with the BigQuery dataset you loaded the CSVs into.
SELECT
  DATE_TRUNC(date, WEEK(MONDAY)) AS week_start,
  channel,
  SUM(sessions) AS sessions,
  ROUND(SUM(engaged_sessions) / NULLIF(SUM(sessions), 0), 3) AS engagement_rate,
  SUM(trial_signups) AS trial_signups,
  SUM(demo_requests) AS demo_requests
FROM `your_project.cutsight.daily_channel`
WHERE date BETWEEN '2025-12-01' AND '2026-11-30'
GROUP BY week_start, channel
ORDER BY week_start, channel;
```
