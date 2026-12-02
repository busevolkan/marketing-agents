# Cutsight: metrics

> Cutsight is a fictional company created for this portfolio. All data is synthetic or from public datasets.

These are the KPIs Cutsight tracks. The reporting agent (planned) will use these definitions. The figures come from the synthetic data in [`data/metrics/`](../data/metrics/): **November 2026** is the latest full month, and the **12-month average** covers December 2025 to November 2026. Cutsight grew a lot over the year, so the latest month is usually higher than the average.

## Business metrics

| Metric | Definition | November 2026 | 12-month average |
| --- | --- | --- | --- |
| ARR | Annualised recurring revenue from active subscriptions | 6.23M EUR | (2.64M EUR a year earlier) |
| Customers | Paying customers at month end | 235 | (154 a year earlier) |
| New customers | Customers won in the month | 12 | 9.2 |
| New MRR | MRR from new customers in the month | 25.8k EUR | 21.6k EUR |
| Average contract value (ACV) | Average annual contract value of new customers | 25.8k EUR | 28.3k EUR |
| Gross logo churn | Customers lost in the month divided by customers at the start of the month | 0% (no churn in November) | 1.3% / month |
| Net revenue retention (NRR) | MRR today from customers who were customers 12 months ago, divided by their MRR then (expansion from newer customers not counted) | 109% (over the 12 months) | |

## Funnel metrics

| Metric | Definition | November 2026 | 12-month average |
| --- | --- | --- | --- |
| Website visitors | Unique visitors to the Cutsight website per month | 17,979 | 14,659 |
| Trial signups | New 14-day trials per month | 69 | 56.5 |
| Demo requests | Inbound demo requests per month | 39 | 36.5 |
| Qualified opportunities | Demo requests that sales qualifies | 16 | 14.9 |
| Activation rate | Trials that connect an ad account and view an element report within 7 days | 35% (1 to 24 Nov; later trials not known yet) | 36% |
| Trial to paid | Trials that convert to a paid plan (same-month ratio: in the synthetic data trials convert in the month they start, so real conversion lags are not derivable from it) | 13% | 9% |
| Opportunity win rate | Qualified opportunities that become customers (same-month ratio, as above) | 19% | 27% |
| Sales cycle | Days from first demo to signed contract (Growth and Scale) | 34 days median (not in the synthetic data) | |

## Marketing metrics

| Metric | Definition | November 2026 | 12-month average |
| --- | --- | --- | --- |
| Marketing-sourced pipeline | Qualified opportunities × ACV | About 410k EUR | About 420k EUR / month |
| CAC | Sales and marketing cost divided by new customers | 20.1k EUR | 23.1k EUR |
| CAC payback | Months of gross margin (about 80%) needed to recover CAC | About 12 months | About 12 months |
| Paid spend by channel | LinkedIn, Meta, Google Search, review sites, events | See `daily_marketing_spend.csv` | |

## How the numbers fit together (November 2026)
9 customers came from trials (69 trials, 13% converted) and 3 from sales-led deals (16 qualified opportunities, 19% won), so 12 in total. They added 25.8k EUR of new MRR. CAC of 20.1k EUR, with a 25.8k EUR ACV and about 80% gross margin, gives a payback of about 12 months.

New MRR and ACV are both 25.8k EUR this month only because ACV is new MRR × 12 ÷ new customers, and there were exactly 12 new customers.

Monthly counts are small, so rates like win rate and trial to paid swing from month to month. Use the 12-month average when judging whether a month is unusual.

## Product and customer metrics

| Metric | Definition | November 2026 | 12-month average |
| --- | --- | --- | --- |
| Weekly active accounts | Accounts with at least one user active in the week | 78% (last full week) | 77% |
| Briefs created | Creative briefs generated per active Growth or Scale account per month (Starter has no briefs) | About 6.5 (not derivable from the synthetic data: `weekly_product.csv` has no plan split) | |
| NPS | Net promoter score from the quarterly survey | 41 (not in the synthetic data) | |
| Time to first insight | Days from contract to first element report | 9 days median (not in the synthetic data) | |
