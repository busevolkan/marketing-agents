"""Generate 12 months of synthetic business metrics for Cutsight, a fictional company.

The data ends at the levels described in company/metrics.md and contains planted
events with known dates, so the reporting agent can be tested.

Run:  uv run evals/generators/generate_metrics.py      (or: python3 evals/generators/generate_metrics.py)

Outputs (in data/metrics/; planted_events.json in evals/answer_keys/metrics/):
  daily_funnel.csv            visitors, trials, demo requests, activations per day
  daily_marketing_spend.csv   paid spend, clicks and leads per channel per day
  monthly_revenue.csv         customers and MRR movements per month
  weekly_product.csv          active accounts, briefs and fatigue alerts per week
  planted_events.json         the answer key for the reporting eval (never for the agent)
  summary.json                end-of-period levels, computed from the tables
"""

from __future__ import annotations

import csv
import json
import math
import random
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

SEED = 20261211
START = date(2025, 12, 1)
END = date(2026, 11, 30)
ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "data" / "metrics"
KEY_DIR = ROOT / "evals" / "answer_keys" / "metrics"

# Planted events (the answer key).
SIGNUP_OUTAGE = (date(2026, 10, 20), date(2026, 10, 24))  # signup form broken: trials drop, traffic normal
TAGGING_UPDATE = date(2026, 9, 15)
ENGAGEMENT_DIP = (date(2026, 9, 28), date(2026, 11, 8))  # weekly active share dips after the TikTok tagging update
ENGAGEMENT_DIP_POINTS = 0.045
EVENT_SPIKE = (date(2026, 9, 9), date(2026, 9, 11))  # fictional industry conference: events spend, visitors and demos
LINKEDIN_CPC_SPIKE = (date(2026, 11, 2), date(2026, 11, 15))  # LinkedIn costs up 35%, leads flat

CHANNELS = {  # share of paid media, reference cost per click (EUR), lead rate per click
    # A "lead" is a trial signup or demo request attributed to the channel.
    # Paid channels bring roughly 60% of trials and demos; the rest are organic.
    "linkedin": (0.36, 6.5, 0.0024),
    "google_search": (0.30, 3.2, 0.0036),
    "meta": (0.20, 1.1, 0.0010),
    "review_sites": (0.10, 4.0, 0.0044),
    "events": (0.04, None, None),
}

# Realistic B2B cost per click (EUR). The random draws are made at the reference cost per
# click above and then scaled, so the random sequence (and every other table) stays the
# same as in earlier versions of this generator.
CPC = {"linkedin": 6.5, "google_search": 5.0, "meta": 2.5, "review_sites": 6.0}
PAID_SPEND_SCALE = 0.42  # share of the original paid budget that is actually spent
CONFERENCE_VISITOR_LIFT = 1.15  # more website visitors during the conference
CONFERENCE_EVENTS_SHARE = 0.33  # share of trials and demos credited to events during the conference
# Arka Apparel Group signed Scale for all four brands in the week of 16 Nov 2026
# (calls C11 and C12, #product-updates), moving from Growth (2,400 EUR) to about 10,000 EUR a month.
ARKA_UPGRADE = ("2026-11", 10_000 - 2_400)

# Monthly seasonality for B2B demand (Nordic summer and December dips).
SEASON = {1: 1.00, 2: 1.02, 3: 1.05, 4: 1.03, 5: 1.02, 6: 0.95, 7: 0.72, 8: 0.92, 9: 1.10, 10: 1.08, 11: 1.06, 12: 0.85}
WEEKDAY = [1.10, 1.12, 1.10, 1.05, 0.95, 0.55, 0.50]  # Mon..Sun

# Plan mix and MRR of new customers by route.
TRIAL_PLANS = [("Starter", 0.60, 700), ("Growth", 0.40, 2200)]
SALES_PLANS = [("Growth", 0.55, 2300), ("Scale", 0.45, 4800)]


def poisson(rng: random.Random, lam: float) -> int:
    if lam <= 0:
        return 0
    if lam > 50:  # normal approximation
        return max(0, round(rng.gauss(lam, math.sqrt(lam))))
    l, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= l:
            return k
        k += 1


def binomial(rng: random.Random, n: int, p: float) -> int:
    return sum(rng.random() < p for _ in range(n))


def in_range(d: date, r: tuple[date, date]) -> bool:
    return r[0] <= d <= r[1]


def days() -> list[date]:
    return [START + timedelta(days=i) for i in range((END - START).days + 1)]


def growth(d: date) -> float:
    """Demand grows roughly 45% over the year."""
    t = (d - START).days / (END - START).days
    return 0.69 + 0.31 * t


def main() -> None:
    rng = random.Random(SEED)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    KEY_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Daily funnel.
    funnel = []
    for d in days():
        demand = growth(d) * SEASON[d.month] * WEEKDAY[d.weekday()]
        visitors = poisson(rng, 657 * demand / 1.06 * 1.03 * (CONFERENCE_VISITOR_LIFT if in_range(d, EVENT_SPIKE) else 1.0))
        trials = poisson(rng, 2.50 * demand / 1.06 * 1.03)
        if in_range(d, SIGNUP_OUTAGE):
            trials = 0  # the trial form was broken; no signups could get through
        demo_lam = 1.65 * demand / 1.06 * 1.03 * (1.8 if in_range(d, EVENT_SPIKE) else 1.0)
        demos = poisson(rng, demo_lam)
        if in_range(d, SIGNUP_OUTAGE):
            # The demo form kept working. Use the expected value so the outage week
            # cannot look like a demo problem by chance.
            demos = round(demo_lam)
        activations = binomial(rng, trials, 0.41)
        if (END - d).days < 6:
            activations = ""  # not known yet: these trials have not had 7 days to activate
        funnel.append({"date": d.isoformat(), "website_visitors": visitors, "trial_signups": trials,
                       "demo_requests": demos, "activations_7d": activations})

    # 2. Daily marketing spend by channel. Leads are not generated separately:
    #    each day's actual trial signups and demo requests are split between
    #    paid channels and organic, so leads can never exceed signups.
    funnel_by_day = {f["date"]: f for f in funnel}
    spend_rows = []
    for d in days():
        month_budget = 90_000 * (0.75 + 0.25 * growth(d) / 1.0) * (0.8 if d.month in (7, 12) else 1.0)
        per_day = month_budget / 30.4
        day_rows = []
        for ch, (share, cpc, lead_rate) in CHANNELS.items():
            if ch == "events":
                spend = 18_000 if d == EVENT_SPIKE[0] else 0.0
                day_rows.append({"date": d.isoformat(), "channel": ch, "spend_eur": round(spend, 2), "clicks": 0, "leads": 0,
                                 "_weight": 0.0})
                continue
            weekday_factor = 0.6 if d.weekday() >= 5 else 1.0
            planned = per_day * share * weekday_factor * rng.uniform(0.85, 1.15)
            cpc_noise = rng.uniform(0.9, 1.1) * (1.35 if ch == "linkedin" and in_range(d, LINKEDIN_CPC_SPIKE) else 1.0)
            reference_clicks = poisson(rng, planned / (cpc * cpc_noise))
            spend = planned * PAID_SPEND_SCALE
            clicks = round(reference_clicks * PAID_SPEND_SCALE * cpc / CPC[ch])
            day_rows.append({"date": d.isoformat(), "channel": ch, "spend_eur": round(spend, 2), "clicks": clicks, "leads": 0,
                             "_weight": reference_clicks * lead_rate})
        signups = funnel_by_day[d.isoformat()]["trial_signups"] + funnel_by_day[d.isoformat()]["demo_requests"]
        paid_weight = sum(r["_weight"] for r in day_rows)
        organic_weight = paid_weight * (0.45 / 0.55) if paid_weight else 1.0  # about 55% of signups come from paid
        if in_range(d, EVENT_SPIKE):  # the conference brings its own share of trials and demos
            events_row = next(r for r in day_rows if r["channel"] == "events")
            events_row["_weight"] = (paid_weight + organic_weight) * CONFERENCE_EVENTS_SHARE / (1 - CONFERENCE_EVENTS_SHARE)
        for _ in range(signups):
            pick = rng.choices(day_rows + [None], weights=[r["_weight"] for r in day_rows] + [organic_weight])[0]
            if pick is not None:
                pick["leads"] += 1
        for r in day_rows:
            r.pop("_weight")
        spend_rows += day_rows

    # 3. Monthly revenue, built from the funnel.
    by_month: dict[str, dict] = defaultdict(lambda: {"trials": 0, "demos": 0, "paid": 0.0})
    for f in funnel:
        m = f["date"][:7]
        by_month[m]["trials"] += f["trial_signups"]
        by_month[m]["demos"] += f["demo_requests"]
    for s in spend_rows:
        by_month[s["date"][:7]]["paid"] += s["spend_eur"]

    customers, mrr = 154, 220_000.0
    base_mrr = mrr  # MRR of the customers who were here at the start (for NRR)
    revenue = []
    for m in sorted(by_month):
        b = by_month[m]
        start_customers, start_mrr = customers, mrr
        new_trial = binomial(rng, b["trials"], 0.10)
        opps = binomial(rng, b["demos"], 0.44)
        new_sales = binomial(rng, opps, 0.25)
        new_mrr = 0.0
        for _ in range(new_trial):
            plan = rng.choices(TRIAL_PLANS, weights=[p[1] for p in TRIAL_PLANS])[0]
            new_mrr += plan[2] * rng.uniform(0.9, 1.1)
        for _ in range(new_sales):
            plan = rng.choices(SALES_PLANS, weights=[p[1] for p in SALES_PLANS])[0]
            new_mrr += plan[2] * rng.uniform(0.85, 1.25)
        churned = binomial(rng, start_customers, 0.014)
        churned_mrr = churned * 1200 * rng.uniform(0.85, 1.15)
        expansion_mrr = start_mrr * rng.uniform(0.0165, 0.0195)
        contraction_mrr = start_mrr * rng.uniform(0.0015, 0.0025)
        base_share = base_mrr / start_mrr
        base_mrr = base_mrr * (1 + expansion_mrr / start_mrr - contraction_mrr / start_mrr) - churned_mrr * base_share
        if m == ARKA_UPGRADE[0]:
            # Arka joined in March 2026, so it is not part of the NRR base: add its upgrade after updating base_mrr.
            expansion_mrr += ARKA_UPGRADE[1]
        customers = start_customers + new_trial + new_sales - churned
        mrr = start_mrr + new_mrr + expansion_mrr - contraction_mrr - churned_mrr
        people_and_tools = 150_000 + 60_000 * (int(m[5:7]) + (12 if m.startswith("2026") else 0) - 12) / 11
        sm_cost = b["paid"] + people_and_tools
        new_total = new_trial + new_sales
        revenue.append({
            "month": m, "starting_customers": start_customers, "new_customers_trial": new_trial,
            "new_customers_sales": new_sales, "churned_customers": churned, "ending_customers": customers,
            "qualified_opportunities": opps, "starting_mrr_eur": round(start_mrr), "new_mrr_eur": round(new_mrr),
            "expansion_mrr_eur": round(expansion_mrr), "contraction_mrr_eur": round(contraction_mrr),
            "churned_mrr_eur": round(churned_mrr), "ending_mrr_eur": round(mrr), "arr_eur": round(mrr * 12),
            "paid_media_eur": round(b["paid"]), "sales_marketing_cost_eur": round(sm_cost),
            "cac_eur": round(sm_cost / new_total) if new_total else None,
        })

    # 4. Weekly product usage.
    month_rows = {r["month"]: r for r in revenue}

    def customers_on(day: date) -> int:
        """Customers at the start of a day, moving evenly from the month's start to its end."""
        r = month_rows[day.isoformat()[:7]]
        first = day.replace(day=1)
        days_in_month = ((first + timedelta(days=32)).replace(day=1) - first).days
        moved = (r["ending_customers"] - r["starting_customers"]) * (day.day - 1) / days_in_month
        return r["starting_customers"] + round(moved)

    weekly = []
    d = START - timedelta(days=START.weekday())
    while d + timedelta(days=6) <= END:  # full weeks only
        week_start = max(d, START)
        total = customers_on(week_start)  # customers at the start of the week
        share = 0.78 + rng.uniform(-0.012, 0.012)
        if in_range(week_start, ENGAGEMENT_DIP):
            share -= ENGAGEMENT_DIP_POINTS
        if week_start.month in (7, 12) and week_start.day >= 15 or week_start.month == 7:
            share -= 0.03
        active = round(total * share)
        weekly.append({
            "week_start": week_start.isoformat(), "total_accounts": total, "active_accounts": active,
            "briefs_created": poisson(rng, active * 6.5 * 7 / 30.4 * 0.62),  # Growth and Scale accounts only
            "fatigue_alerts_sent": poisson(rng, active * 0.62 * 1.3),
        })
        d += timedelta(days=7)

    def write(name: str, rows: list[dict]) -> None:
        with open(OUT_DIR / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    write("daily_funnel.csv", funnel)
    write("daily_marketing_spend.csv", spend_rows)
    write("monthly_revenue.csv", revenue)
    write("weekly_product.csv", weekly)

    # Planted events (answer key) and summary, computed from the tables.
    def window_avg(rows: list[dict], key: str, a: date, b: date, field: str = "date") -> float:
        vals = [r[key] for r in rows if a.isoformat() <= r[field] <= b.isoformat()]
        return sum(vals) / len(vals)

    pre = (SIGNUP_OUTAGE[0] - timedelta(days=28), SIGNUP_OUTAGE[0] - timedelta(days=1))
    weekdays_only = [f for f in funnel if date.fromisoformat(f["date"]).weekday() < 5]
    events = {
        "note": "Answer key for the reporting eval. The reporting agent must never read this file.",
        "events": [
            {"key": "signup_form_outage", "type": "anomaly", "start": SIGNUP_OUTAGE[0].isoformat(), "end": SIGNUP_OUTAGE[1].isoformat(),
             "what": "Trial signups dropped sharply while website visitors stayed normal.",
             "expected_finding": "Trial signups fell during 20-24 Oct 2026 with normal traffic, which points to a signup or tracking problem rather than demand.",
             "trial_signups_per_weekday_before": round(window_avg(weekdays_only, "trial_signups", *pre), 2),
             "trial_signups_per_weekday_during": round(window_avg(weekdays_only, "trial_signups", *SIGNUP_OUTAGE), 2),
             "visitors_per_weekday_before": round(window_avg(weekdays_only, "website_visitors", *pre)),
             "visitors_per_weekday_during": round(window_avg(weekdays_only, "website_visitors", *SIGNUP_OUTAGE))},
            {"key": "engagement_dip_after_tagging_update", "type": "anomaly", "start": ENGAGEMENT_DIP[0].isoformat(), "end": ENGAGEMENT_DIP[1].isoformat(),
             "what": f"Weekly active share fell by about {ENGAGEMENT_DIP_POINTS * 100:.1f} points after the TikTok tagging update on {TAGGING_UPDATE.isoformat()}, then recovered.",
             "expected_finding": "Weekly active accounts dipped from late September to early November, matching the TikTok tagging complaints in reviews and calls."},
            {"key": "linkedin_cost_spike", "type": "anomaly", "start": LINKEDIN_CPC_SPIKE[0].isoformat(), "end": LINKEDIN_CPC_SPIKE[1].isoformat(),
             "what": "LinkedIn cost per click rose about 35%, then returned to normal.",
             "expected_finding": "LinkedIn cost per click rose in the first half of November and recovered after. The cause is not confirmed; the team suspects year-end competition from bigger advertisers. Lead counts per channel are too small (a handful per week) to draw conclusions about cost per lead.",
             "linkedin_cpc_two_weeks_before": None, "linkedin_cpc_during": None, "linkedin_cpc_two_weeks_after": None},
            {"key": "conference_spike", "type": "expected", "start": EVENT_SPIKE[0].isoformat(), "end": EVENT_SPIKE[1].isoformat(),
             "what": "A fictional industry conference: one-off events spend, more website visitors and more demo requests.",
             "expected_finding": "September events spend, visitors and demo requests rose because of a planned conference. Part of the extra demand is credited to the events channel. Not a problem.",
             "events_leads_during": None},
            {"key": "seasonality", "type": "expected", "start": None, "end": None,
             "what": "July (Nordic summer) and December are slower months; weekends are lower than weekdays.",
             "expected_finding": "Seasonal dips should not be reported as anomalies."},
            {"key": "chance_zero_trial_days", "type": "expected", "start": None, "end": None,
             "what": "Trial volumes are low, so weekdays with 0 trials happen by chance outside the outage (for example 15 October 2026).",
             "expected_finding": "Isolated zero-trial weekdays should not be reported as anomalies. The outage stands out because it lasted five days in a row."},
        ],
    }
    def cpc(a: date, b: date) -> float:
        rows = [x for x in spend_rows if x["channel"] == "linkedin" and a.isoformat() <= x["date"] <= b.isoformat()]
        return round(sum(x["spend_eur"] for x in rows) / sum(x["clicks"] for x in rows), 2)
    li = next(e for e in events["events"] if e["key"] == "linkedin_cost_spike")
    li["linkedin_cpc_two_weeks_before"] = cpc(LINKEDIN_CPC_SPIKE[0] - timedelta(days=14), LINKEDIN_CPC_SPIKE[0] - timedelta(days=1))
    li["linkedin_cpc_during"] = cpc(*LINKEDIN_CPC_SPIKE)
    li["linkedin_cpc_two_weeks_after"] = cpc(LINKEDIN_CPC_SPIKE[1] + timedelta(days=1), LINKEDIN_CPC_SPIKE[1] + timedelta(days=14))
    conf = next(e for e in events["events"] if e["key"] == "conference_spike")
    conf["events_leads_during"] = sum(x["leads"] for x in spend_rows if x["channel"] == "events" and in_range(date.fromisoformat(x["date"]), EVENT_SPIKE))
    out = next(e for e in events["events"] if e["key"] == "signup_form_outage")
    out["demo_requests_per_weekday_before"] = round(window_avg(weekdays_only, "demo_requests", *pre), 2)
    out["demo_requests_per_weekday_during"] = round(window_avg(weekdays_only, "demo_requests", *SIGNUP_OUTAGE), 2)
    out["what"] = "The trial form was broken: trial signups were exactly 0 on all five days while website visitors and demo requests stayed normal."
    (KEY_DIR / "planted_events.json").write_text(json.dumps(events, indent=2) + "\n", encoding="utf-8")

    last = revenue[-1]
    nov = by_month[last["month"]]
    year_ago_mrr = revenue[0]["starting_mrr_eur"]
    summary = {
        "seed": SEED,
        "period": [START.isoformat(), END.isoformat()],
        "end_of_period": {
            "arr_eur": last["arr_eur"], "customers": last["ending_customers"],
            "new_customers_last_month": last["new_customers_trial"] + last["new_customers_sales"],
            "new_mrr_last_month_eur": last["new_mrr_eur"],
            "trials_last_month": nov["trials"], "demo_requests_last_month": nov["demos"],
            "visitors_last_month": sum(f["website_visitors"] for f in funnel if f["date"].startswith(last["month"])),
            "cac_last_month_eur": last["cac_eur"],
            "weekly_active_share_last_full_week": round(weekly[-1]["active_accounts"] / weekly[-1]["total_accounts"], 3),
        },
        "year": {
            "arr_growth": round(last["ending_mrr_eur"] / year_ago_mrr - 1, 3),
            "new_customers": sum(r["new_customers_trial"] + r["new_customers_sales"] for r in revenue),
            "churned_customers": sum(r["churned_customers"] for r in revenue),
            "avg_monthly_logo_churn": round(sum(r["churned_customers"] / r["starting_customers"] for r in revenue) / len(revenue), 4),
            "nrr": round(base_mrr / year_ago_mrr, 3),
            "nrr_note": "MRR today from customers who were customers 12 months ago, divided by their MRR then.",
            "acv_new_customers_eur": round(12 * sum(r["new_mrr_eur"] for r in revenue) / sum(r["new_customers_trial"] + r["new_customers_sales"] for r in revenue)),
            "paid_leads_share_of_trials_and_demos": round(sum(x["leads"] for x in spend_rows) / sum(f["trial_signups"] + f["demo_requests"] for f in funnel), 2),
        },
    }
    (OUT_DIR / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
