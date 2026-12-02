"""Internal consistency of data/metrics/."""

from __future__ import annotations

from collections import defaultdict

from conftest import read_csv, read_json

PAID = ["linkedin", "google_search", "meta", "review_sites"]

funnel = read_csv("data/metrics/daily_funnel.csv")
spend = read_csv("data/metrics/daily_marketing_spend.csv")
revenue = read_csv("data/metrics/monthly_revenue.csv")
weekly = read_csv("data/metrics/weekly_product.csv")
summary = read_json("data/metrics/summary.json")


def new_customers(row: dict[str, str]) -> int:
    return int(row["new_customers_trial"]) + int(row["new_customers_sales"])


def test_monthly_paid_media_equals_sum_of_daily_spend() -> None:
    daily = defaultdict(float)
    for r in spend:
        daily[r["date"][:7]] += float(r["spend_eur"])
    for r in revenue:
        assert abs(int(r["paid_media_eur"]) - daily[r["month"]]) <= 1, r["month"]


def test_cac_equals_sales_and_marketing_cost_divided_by_new_customers() -> None:
    for r in revenue:
        cac = int(r["sales_marketing_cost_eur"]) / new_customers(r)
        assert abs(int(r["cac_eur"]) - cac) <= 1, r["month"]


def test_customers_and_mrr_reconcile_every_month() -> None:
    for i, r in enumerate(revenue):
        n = {k: int(v) for k, v in r.items() if k != "month"}
        assert n["starting_customers"] + n["new_customers_trial"] + n["new_customers_sales"] - n["churned_customers"] == n["ending_customers"]
        movement = n["starting_mrr_eur"] + n["new_mrr_eur"] + n["expansion_mrr_eur"] - n["contraction_mrr_eur"] - n["churned_mrr_eur"]
        assert abs(movement - n["ending_mrr_eur"]) <= 3, r["month"]
        if i:
            assert revenue[i - 1]["ending_customers"] == r["starting_customers"]


def test_paid_leads_never_exceed_trials_plus_demos() -> None:
    leads = defaultdict(int)
    for r in spend:
        leads[r["date"]] += int(r["leads"])
    for f in funnel:
        assert leads[f["date"]] <= int(f["trial_signups"]) + int(f["demo_requests"]), f["date"]


def test_paid_leads_never_exceed_clicks_on_any_ad_channel() -> None:
    for r in spend:
        if r["channel"] in PAID:
            assert int(r["leads"]) <= int(r["clicks"]), (r["date"], r["channel"])


def test_paid_clicks_are_at_most_85_percent_of_visitors_every_day() -> None:
    clicks = defaultdict(int)
    for r in spend:
        if r["channel"] in PAID:
            clicks[r["date"]] += int(r["clicks"])
    for f in funnel:
        assert clicks[f["date"]] <= 0.85 * int(f["website_visitors"]), f["date"]


def test_activations_are_blank_only_for_the_last_six_days() -> None:
    blanks = [f["date"] for f in funnel if f["activations_7d"] == ""]
    assert blanks == [f["date"] for f in funnel[-6:]]
    for f in funnel[:-6]:
        assert 0 <= int(f["activations_7d"]) <= int(f["trial_signups"])


def test_summary_end_of_period_matches_the_csvs() -> None:
    last = revenue[-1]
    month = last["month"]
    in_month = [f for f in funnel if f["date"].startswith(month)]
    end = summary["end_of_period"]
    assert end["arr_eur"] == int(last["arr_eur"])
    assert end["customers"] == int(last["ending_customers"])
    assert end["new_customers_last_month"] == new_customers(last)
    assert end["new_mrr_last_month_eur"] == int(last["new_mrr_eur"])
    assert end["trials_last_month"] == sum(int(f["trial_signups"]) for f in in_month)
    assert end["demo_requests_last_month"] == sum(int(f["demo_requests"]) for f in in_month)
    assert end["visitors_last_month"] == sum(int(f["website_visitors"]) for f in in_month)
    assert end["cac_last_month_eur"] == int(last["cac_eur"])
    w = weekly[-1]
    assert end["weekly_active_share_last_full_week"] == round(int(w["active_accounts"]) / int(w["total_accounts"]), 3)


def test_summary_yearly_figures_match_the_csvs() -> None:
    year = summary["year"]
    total_new = sum(new_customers(r) for r in revenue)
    assert year["new_customers"] == total_new
    assert year["churned_customers"] == sum(int(r["churned_customers"]) for r in revenue)
    assert year["arr_growth"] == round(int(revenue[-1]["ending_mrr_eur"]) / int(revenue[0]["starting_mrr_eur"]) - 1, 3)
    churn = sum(int(r["churned_customers"]) / int(r["starting_customers"]) for r in revenue) / len(revenue)
    assert year["avg_monthly_logo_churn"] == round(churn, 4)
    assert year["acv_new_customers_eur"] == round(12 * sum(int(r["new_mrr_eur"]) for r in revenue) / total_new)
    paid_leads = sum(int(r["leads"]) for r in spend)
    signups = sum(int(f["trial_signups"]) + int(f["demo_requests"]) for f in funnel)
    assert year["paid_leads_share_of_trials_and_demos"] == round(paid_leads / signups, 2)
