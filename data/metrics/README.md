# Synthetic business metrics

> Cutsight is a fictional company created for this portfolio. All data is synthetic or from public datasets.

12 months of Cutsight metrics, from 1 December 2025 to 30 November 2026. Definitions are in [company/metrics.md](../../company/metrics.md). DuckDB can query the CSVs directly, for example `SELECT * FROM 'data/metrics/daily_funnel.csv'`.

| File | Grain | Columns |
| --- | --- | --- |
| `daily_funnel.csv` | Day | website_visitors, trial_signups, demo_requests, activations_7d (blank for the last 6 days: not known yet) |
| `daily_marketing_spend.csv` | Day × channel | channel, spend_eur, clicks, leads |
| `monthly_revenue.csv` | Month | customers, qualified_opportunities, MRR movements, ARR, paid media, sales and marketing cost, CAC |
| `weekly_product.csv` | Full weeks (Mon to Sun) | total_accounts (customers at the start of the week, moving evenly within each month), active_accounts, briefs_created, fatigue_alerts_sent |
| `summary.json` | | End-of-period levels and yearly figures, computed from the tables |

Leads are trial signups and demo requests attributed to a paid channel. Trials convert in the same month they start, with no lag.
