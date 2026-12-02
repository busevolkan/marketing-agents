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
| Trial form outage | 20 to 24 Oct 2026 | Trial signups are 0, but sessions and trial button clicks stay normal: about 20 button clicks per weekday, as in the four weeks before. People clicked but the form failed. Matches the `#growth` thread in Slack. |
| LinkedIn sessions dip | 2 to 15 Nov 2026 | LinkedIn sessions fall from 703 to 524 (two weeks before vs during) and recover to 673, in line with fewer clicks at a higher cost per click. Signups are too few to judge conversion. |
| Mobile `/pricing` drop | From 1 Sep 2026 | Mobile sessions landing on `/pricing` have a lower engagement rate (about 0.54 before, 0.38 after) and trial button click rate (about 0.052 before, 0.027 after). Desktop `/pricing` stays steady. Every month after the change is below every month before it. This is new: nothing in Slack or the calls explains it, so a good answer flags it as an open question. |

## Expected (should not be reported as problems)
- **Conference, 9 to 11 Sep 2026:** the extra visitors come mainly through events (209 sessions against 9 the week before) and direct (622 against 454). Planned, and explained in `#campaign-retros`.
- Weekends are lower than weekdays, and July and December are slower.
- Some weekdays have 0 trials by chance. Daily counts per row are small, so single rows swing a lot.

## Limits
- Mobile `/pricing` trial signups don't drop with the button clicks, because trials are taken from `daily_funnel.csv` and spread by page weights. Signups are too few to show it anyway (about 1 a day on that page and device), so an agent should judge this pattern on engagement and button clicks.
- Rates are fixed per page, device and channel, with no trend or weekly cycle beyond what comes from the session counts.
- Channel and device mixes don't change over the year.
