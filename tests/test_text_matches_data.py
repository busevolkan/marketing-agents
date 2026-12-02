"""Figures quoted in company/metrics.md and in Slack messages match data/metrics/.

Each test reads the number from the text and recomputes it from the CSVs, so a change to
either side makes the test fail.
"""

from __future__ import annotations

import json
import re
from datetime import date, timedelta

import pytest

from conftest import ROOT, read_csv, read_json, read_text

funnel = read_csv("data/metrics/daily_funnel.csv")
spend = read_csv("data/metrics/daily_marketing_spend.csv")
revenue = read_csv("data/metrics/monthly_revenue.csv")
weekly = read_csv("data/metrics/weekly_product.csv")
summary = read_json("data/metrics/summary.json")
nov, months = revenue[-1], len(revenue)


# ---------- helpers ----------

def shown(text: str) -> tuple[float, float, bool]:
    """First number in a cell, its rounding step, and whether it says 'about'."""
    m = re.search(r"(\d[\d,]*(?:\.\d+)?)\s*([kM%]?)", text)
    assert m, f"no number in {text!r}"
    raw, unit = m.group(1).replace(",", ""), m.group(2)
    decimals = len(raw.split(".")[1]) if "." in raw else 0
    scale = {"k": 1_000, "M": 1_000_000}.get(unit, 1)
    return float(raw) * scale, 0.5 * 10 ** -decimals * scale, "about" in text.lower()


def assert_matches(text: str, actual: float) -> None:
    value, step, about = shown(text)
    tolerance = max(step, 0.05 * value) if about else step + 1e-9
    assert abs(actual - value) <= tolerance, f"{text!r} shows {value}, data gives {actual:.4f}"


def table_row(metric: str) -> list[str]:
    for line in read_text("company/metrics.md").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] == metric:
            return cells
    raise AssertionError(f"no row for {metric!r} in company/metrics.md")


def total(rows: list[dict[str, str]], column: str) -> int:
    return sum(int(r[column]) for r in rows)


def new_customers(rows: list[dict[str, str]]) -> int:
    return total(rows, "new_customers_trial") + total(rows, "new_customers_sales")


def days(first: str, last: str) -> list[dict[str, str]]:
    return [f for f in funnel if first <= f["date"] <= last]


def month(m: str) -> list[dict[str, str]]:
    return [f for f in funnel if f["date"].startswith(m)]


def revenue_row(m: str) -> dict[str, str]:
    return next(r for r in revenue if r["month"] == m)


def cpc(channel: str, first: str, last: str) -> float:
    rows = [r for r in spend if r["channel"] == channel and first <= r["date"] <= last]
    return sum(float(r["spend_eur"]) for r in rows) / sum(int(r["clicks"]) for r in rows)


def active_share(week_start: str) -> float:
    w = next(r for r in weekly if r["week_start"] == week_start)
    return 100 * int(w["active_accounts"]) / int(w["total_accounts"])


def slack(phrase: str) -> str:
    found = []
    for path in sorted((ROOT / "data/slack").glob("*/*.json")):
        found += [m["text"] for m in json.loads(path.read_text(encoding="utf-8")) if phrase in m["text"]]
    assert len(found) == 1, f"expected one Slack message containing {phrase!r}, found {len(found)}"
    return found[0]


def number_after(text: str, pattern: str) -> float:
    m = re.search(pattern, text)
    assert m, f"{pattern!r} not found in {text!r}"
    return float(m.group(1).replace(",", ""))


# ---------- company/metrics.md ----------

year_cac = sum(int(r["sales_marketing_cost_eur"]) for r in revenue) / new_customers(revenue)
year_acv = 12 * total(revenue, "new_mrr_eur") / new_customers(revenue)
nov_acv = 12 * int(nov["new_mrr_eur"]) / new_customers([nov])
nov_funnel = month(nov["month"])
nov_known = [f for f in nov_funnel if f["activations_7d"] != ""]
year_known = [f for f in funnel if f["activations_7d"] != ""]

COMPANY_METRICS = {  # metric: (November figure, 12-month figure); None means the cell has no number to check
    "ARR": (int(nov["arr_eur"]), 12 * int(revenue[0]["starting_mrr_eur"])),
    "Customers": (int(nov["ending_customers"]), int(revenue[0]["starting_customers"])),
    "New customers": (new_customers([nov]), new_customers(revenue) / months),
    "New MRR": (int(nov["new_mrr_eur"]), total(revenue, "new_mrr_eur") / months),
    "Average contract value (ACV)": (nov_acv, year_acv),
    "Gross logo churn": (100 * int(nov["churned_customers"]) / int(nov["starting_customers"]),
                         100 * sum(int(r["churned_customers"]) / int(r["starting_customers"]) for r in revenue) / months),
    "Net revenue retention (NRR)": (100 * summary["year"]["nrr"], None),
    "Website visitors": (total(nov_funnel, "website_visitors"), total(funnel, "website_visitors") / months),
    "Trial signups": (total(nov_funnel, "trial_signups"), total(funnel, "trial_signups") / months),
    "Demo requests": (total(nov_funnel, "demo_requests"), total(funnel, "demo_requests") / months),
    "Qualified opportunities": (int(nov["qualified_opportunities"]), total(revenue, "qualified_opportunities") / months),
    "Activation rate": (100 * total(nov_known, "activations_7d") / total(nov_known, "trial_signups"),
                        100 * total(year_known, "activations_7d") / total(year_known, "trial_signups")),
    "Trial to paid": (100 * int(nov["new_customers_trial"]) / total(nov_funnel, "trial_signups"),
                      100 * total(revenue, "new_customers_trial") / total(funnel, "trial_signups")),
    "Opportunity win rate": (100 * int(nov["new_customers_sales"]) / int(nov["qualified_opportunities"]),
                             100 * total(revenue, "new_customers_sales") / total(revenue, "qualified_opportunities")),
    "Marketing-sourced pipeline": (int(nov["qualified_opportunities"]) * nov_acv,
                                   total(revenue, "qualified_opportunities") / months * year_acv),
    "CAC": (int(nov["cac_eur"]), year_cac),
    "CAC payback": (int(nov["cac_eur"]) / (nov_acv / 12 * 0.8), year_cac / (year_acv / 12 * 0.8)),
    "Weekly active accounts": (100 * int(weekly[-1]["active_accounts"]) / int(weekly[-1]["total_accounts"]),
                               100 * total(weekly, "active_accounts") / total(weekly, "total_accounts")),
}


@pytest.mark.parametrize("metric", COMPANY_METRICS)
def test_company_metrics_table_matches_the_data(metric: str) -> None:
    cells = table_row(metric)
    november, twelve_months = COMPANY_METRICS[metric]
    assert_matches(cells[2], november)
    if twelve_months is not None:
        assert_matches(cells[3], twelve_months)


def test_company_metrics_november_explanation_matches_the_data() -> None:
    text = read_text("company/metrics.md").split("## How the numbers fit together")[1].split("##")[0]
    trials = total(nov_funnel, "trial_signups")
    assert number_after(text, r"(\d+) customers came from trials") == int(nov["new_customers_trial"])
    assert number_after(text, r"\((\d+) trials") == trials
    assert_matches(re.search(r"trials, (\d+%) converted", text).group(1), 100 * int(nov["new_customers_trial"]) / trials)
    assert number_after(text, r"(\d+) from sales-led deals") == int(nov["new_customers_sales"])
    assert number_after(text, r"\((\d+) qualified opportunities") == int(nov["qualified_opportunities"])
    assert number_after(text, r"so (\d+) in total") == new_customers([nov])
    assert_matches(re.search(r"added ([\d.]+k) EUR of new MRR", text).group(1), int(nov["new_mrr_eur"]))
    assert_matches(re.search(r"CAC of ([\d.]+k) EUR", text).group(1), int(nov["cac_eur"]))
    assert_matches(re.search(r"payback of (about \d+) months", text).group(1), int(nov["cac_eur"]) / (nov_acv / 12 * 0.8))


# ---------- Slack ----------

@pytest.mark.parametrize("phrase,m", [("September numbers:", "2026-09"), ("October numbers:", "2026-10"), ("November close:", "2026-11")])
def test_slack_monthly_numbers_match_the_data(phrase: str, m: str) -> None:
    text, rows, rev = slack(phrase), month(m), revenue_row(m)
    assert number_after(text, r"([\d,]+) (?:website )?visitors") == total(rows, "website_visitors")
    assert number_after(text, r"(\d+) trials") == total(rows, "trial_signups")
    assert number_after(text, r"(\d+) demo requests") == total(rows, "demo_requests")
    assert number_after(text, r"(\d+) new customers") == new_customers([rev])
    assert_matches(re.search(r"ARR (?:at )?([\d.]+M)", text).group(1), int(rev["arr_eur"]))
    if "no churn" in text:
        assert int(rev["churned_customers"]) == 0


def test_slack_august_visitors_match_the_data() -> None:
    assert number_after(slack("Visitors were up from"), r"up from ([\d,]+) in August") == total(month("2026-08"), "website_visitors")


def test_slack_conference_demo_requests_match_the_data() -> None:
    text = slack("Retro for the September conference")
    assert number_after(text, r"We had (\d+) demo requests during the three days") == total(days("2026-09-09", "2026-09-11"), "demo_requests")
    assert number_after(text, r"against (\d+) in the same three days") == total(days("2026-09-02", "2026-09-04"), "demo_requests")
    september = total(month("2026-09"), "demo_requests")
    assert number_after(text, r"closed with (\d+) demo requests") == september
    assert september == max(total(month(r["month"]), "demo_requests") for r in revenue if r["month"].startswith("2026"))


def test_slack_outage_visitors_and_lost_trials_match_the_data() -> None:
    assert number_after(slack("zero trial signups yesterday"), r"(\d+) on Tuesday") == int(days("2026-10-20", "2026-10-20")[0]["website_visitors"])
    text = slack("We lost five days of trials")
    assert number_after(text, r"a week earlier we had (\d+) trials") == total(days("2026-10-13", "2026-10-17"), "trial_signups")
    start = date(2026, 10, 20)  # the outage ran Tuesday 20 to Saturday 24 October
    weeks = [total(days(str(start - timedelta(7 * k)), str(start - timedelta(7 * k) + timedelta(4))), "trial_signups") for k in range(1, 5)]
    assert_matches(re.search(r"four-week average points to (about \d+)", text).group(1), sum(weeks) / 4)
    assert number_after(text, r"ranged from (\d+) to") == min(weeks)
    assert number_after(text, r"ranged from \d+ to (\d+) in recent weeks") == max(weeks)


@pytest.mark.parametrize("phrase,pattern,week_start", [
    ("weekly active accounts dropped", r"from ([\d.]+)% the week of 21 Sep", "2026-09-21"),
    ("weekly active accounts dropped", r"to ([\d.]+)% the week after", "2026-09-28"),
    ("Weekly active was", r"was ([\d.]+)% and", "2026-10-19"),
    ("Weekly active was", r"and ([\d.]+)% for", "2026-10-26"),
    ("weekly active jumped back", r"back to ([\d.]+)% last week", "2026-11-09"),
])
def test_slack_weekly_active_shares_match_the_data(phrase: str, pattern: str, week_start: str) -> None:
    value = re.search(pattern, slack(phrase)).group(1)
    assert_matches(value, active_share(week_start))


def test_slack_mid_october_weekly_active_range_matches_the_data() -> None:
    m = re.search(r"around ([\d.]+) to ([\d.]+)% into mid-October", slack("weekly active accounts dropped"))
    low, high = float(m.group(1)), float(m.group(2))
    for week in ("2026-10-05", "2026-10-12"):
        assert low - 0.05 <= active_share(week) <= high + 0.05, week


def range_holds(text: str, values: list[float], slack_eur: float = 0.1) -> None:
    m = re.search(r"([\d.]+) to ([\d.]+) EUR", text)
    low, high = float(m.group(1)), float(m.group(2))
    for v in values:
        assert low - slack_eur <= v <= high + slack_eur, f"{v:.2f} outside {low} to {high}"


def test_slack_linkedin_cost_per_click_figures_match_the_data() -> None:
    text = slack("LinkedIn cost per click jumped")
    range_holds(text, [cpc("linkedin", "2026-10-19", "2026-10-25"), cpc("linkedin", "2026-10-26", "2026-11-01")])
    assert_matches(re.search(r"EUR in late October, (about [\d.]+) last week", text).group(1), cpc("linkedin", "2026-11-02", "2026-11-08"))
    assert_matches(re.search(r"(about \d+) EUR yesterday", text).group(1), cpc("linkedin", "2026-11-09", "2026-11-09"))
    after = slack("LinkedIn update: cost per click")
    assert_matches(re.search(r"(about [\d.]+) EUR yesterday", after).group(1), cpc("linkedin", "2026-11-16", "2026-11-16"))


def test_slack_google_search_cost_per_click_range_matches_the_data() -> None:
    weeks = [str(date(2026, 10, 5) + timedelta(7 * k)) for k in range(5)]
    values = [cpc("google_search", w, str(date.fromisoformat(w) + timedelta(6))) for w in weeks]
    range_holds(slack("Google Search is steady at"), values)
