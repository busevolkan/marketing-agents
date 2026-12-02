"""The six rules for data/web_analytics/, checked against data/metrics/ without using the generator."""

from __future__ import annotations

from collections import defaultdict

from conftest import read_csv

MEASURES = ["sessions", "engaged_sessions", "trial_button_clicks", "trial_signups", "demo_requests"]
PAID = ["linkedin", "google_search", "meta", "review_sites"]
CHANNELS = PAID + ["events", "organic_search", "direct", "referral", "email"]
PAGES = ["/", "/pricing", "/product", "/blog", "/demo"]
DEVICES = ["desktop", "mobile"]

by_channel = read_csv("data/web_analytics/daily_channel.csv")
by_page = read_csv("data/web_analytics/daily_landing_page.csv")
funnel = {r["date"]: r for r in read_csv("data/metrics/daily_funnel.csv")}
spend = {(r["date"], r["channel"]): r for r in read_csv("data/metrics/daily_marketing_spend.csv")}


def totals(rows: list[dict[str, str]], key: tuple[str, ...]) -> dict[tuple[str, ...], dict[str, int]]:
    out: dict[tuple[str, ...], dict[str, int]] = defaultdict(lambda: {m: 0 for m in MEASURES})
    for r in rows:
        for m in MEASURES:
            out[tuple(r[k] for k in key)][m] += int(r[m])
    return out


def test_both_tables_have_one_row_for_every_day_item_and_device() -> None:
    days = sorted(funnel)
    assert [(r["date"], r["channel"], r["device"]) for r in by_channel] == [(d, c, v) for d in days for c in CHANNELS for v in DEVICES]
    assert [(r["date"], r["landing_page"], r["device"]) for r in by_page] == [(d, p, v) for d in days for p in PAGES for v in DEVICES]


def test_rule_1_daily_trials_and_demos_match_daily_funnel_in_both_tables() -> None:
    for rows in (by_channel, by_page):
        day = totals(rows, ("date",))
        for d, f in funnel.items():
            assert day[(d,)]["trial_signups"] == int(f["trial_signups"]), d
            assert day[(d,)]["demo_requests"] == int(f["demo_requests"]), d


def test_rule_2_paid_and_events_signups_equal_that_channels_leads() -> None:
    chan = totals(by_channel, ("date", "channel"))
    for d in funnel:
        for c in PAID + ["events"]:
            got = chan[(d, c)]["trial_signups"] + chan[(d, c)]["demo_requests"]
            assert got == int(spend[(d, c)]["leads"]), (d, c)


def test_rule_3_both_tables_have_the_same_totals_per_day_and_device() -> None:
    assert totals(by_channel, ("date", "device")) == totals(by_page, ("date", "device"))


def test_rule_4_every_row_has_non_negative_integers_and_valid_inequalities() -> None:
    for r in by_channel + by_page:
        v = {m: int(r[m]) for m in MEASURES}
        assert all(str(v[m]) == r[m] and v[m] >= 0 for m in MEASURES), r
        assert v["engaged_sessions"] <= v["sessions"], r
        assert v["trial_button_clicks"] <= v["sessions"], r
        assert v["trial_signups"] <= v["trial_button_clicks"], r
        assert v["trial_signups"] + v["demo_requests"] <= v["sessions"], r


def test_rule_5_daily_sessions_are_5_to_25_percent_above_visitors() -> None:
    day = totals(by_channel, ("date",))
    for d, f in funnel.items():
        ratio = day[(d,)]["sessions"] / int(f["website_visitors"])
        assert 1.05 <= ratio <= 1.25, (d, ratio)


def test_rule_6_paid_sessions_never_exceed_clicks_on_any_day() -> None:
    chan = totals(by_channel, ("date", "channel"))
    for d in funnel:
        for c in PAID:
            assert chan[(d, c)]["sessions"] <= int(spend[(d, c)]["clicks"]), (d, c)


def test_rule_6_paid_sessions_are_75_to_95_percent_of_clicks_each_month() -> None:
    chan = totals(by_channel, ("date", "channel"))
    month: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])
    for d in funnel:
        for c in PAID:
            month[(d[:7], c)][0] += chan[(d, c)]["sessions"]
            month[(d[:7], c)][1] += int(spend[(d, c)]["clicks"])
    for key, (sessions, clicks) in month.items():
        assert 0.75 <= sessions / clicks <= 0.95, (key, sessions / clicks)
