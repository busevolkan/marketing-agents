# Synthetic web analytics

> Cutsight is a fictional company created for this portfolio. All data is synthetic or from public datasets.

Daily website sessions for Cutsight in a GA4-style layout, from 1 December 2025 to 30 November 2026. The data is synthetic. No values come from Google's GA4 sample dataset, and there are no user IDs, IP addresses or other personal data.

| File | One row per | Rows |
| --- | --- | --- |
| `daily_channel.csv` | date, channel, device | 6,570 |
| `daily_landing_page.csv` | date, landing page, device | 3,650 |
| `queries/` | BigQuery SQL examples | |

Every combination appears, including rows where all values are 0.

## Columns

| Column | Meaning |
| --- | --- |
| `date` | Day of the session (Helsinki time) |
| `channel` | How the session arrived: `linkedin`, `google_search`, `meta`, `review_sites` (paid ads), `events` (event links and QR codes), `organic_search`, `direct`, `referral`, `email` |
| `landing_page` | First page of the session: `/`, `/pricing`, `/product`, `/blog`, `/demo` |
| `device` | `desktop` or `mobile` (tablets count as mobile) |
| `sessions` | Visits to the website. One visitor can have several sessions |
| `engaged_sessions` | Sessions that lasted over 10 seconds, viewed 2 or more pages, or ended in a signup or demo request |
| `trial_button_clicks` | Sessions in which someone clicked "Start free trial" |
| `trial_signups` | Sessions that ended in a completed trial signup |
| `demo_requests` | Sessions that ended in a demo request |

## How it fits the other data
- **Both tables** describe the same sessions, so their totals per day and device match.
- **Trials and demos** per day equal `trial_signups` and `demo_requests` in [`../metrics/daily_funnel.csv`](../metrics/daily_funnel.csv).
- **Paid channels:** trials plus demos for `linkedin`, `google_search`, `meta`, `review_sites` and `events` equal that channel's `leads` in [`../metrics/daily_marketing_spend.csv`](../metrics/daily_marketing_spend.csv).
- **Sessions and visitors:** each day has 5 to 25% more sessions than `website_visitors` in `daily_funnel.csv`, because a visitor can come back the same day.
- **Sessions and ad clicks:** paid sessions are lower than the ad clicks in the spend file, because some clicks never load the page (people leave early, or browser privacy tools block tracking).

## Loading into BigQuery
Load each CSV as a table with `date` as `DATE` and the measures as `INT64`. The queries assume a dataset called `your_project.cutsight`.
