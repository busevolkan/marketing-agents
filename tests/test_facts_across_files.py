"""Facts mentioned across the data and company files match evals/facts.yaml.

Each test finds mentions with a pattern, requires at least one match (so a test can't
pass by finding nothing), and compares every match with facts.yaml.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import yaml

from conftest import ROOT, read_csv, read_text

FACTS = yaml.safe_load(read_text("evals/facts.yaml"))
PRODUCT, ACCOUNTS = FACTS["product"], FACTS["accounts"]
PLANS = PRODUCT["plans"]
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "ten": 10, "half": 50}


@dataclass
class Doc:
    path: str
    day: date | None
    text: str
    plan: str | None = None  # reviews only


def front_matter_date(text: str) -> date | None:
    m = re.search(r"^date: (\d{4}-\d{2}-\d{2})$", text, re.M)
    return date.fromisoformat(m.group(1)) if m else None


def load_documents() -> list[Doc]:
    docs = []
    for path in sorted((ROOT / "data/transcripts").glob("call_*.md")):
        text = path.read_text(encoding="utf-8")
        docs.append(Doc(str(path.relative_to(ROOT)), front_matter_date(text), text))
    for path in sorted((ROOT / "data/slack").glob("*/*.json")):
        for m in json.loads(path.read_text(encoding="utf-8")):
            when = datetime.fromtimestamp(float(m["ts"]), ZoneInfo("Europe/Helsinki"))
            docs.append(Doc(f"{path.relative_to(ROOT)} {when:%H:%M}", when.date(), m["text"]))
    for path in sorted((ROOT / "data/content").glob("*.md")) + sorted((ROOT / "company").glob("*.md")):
        text = path.read_text(encoding="utf-8")
        docs.append(Doc(str(path.relative_to(ROOT)), front_matter_date(text), text))
    for r in read_csv("data/reviews/reviews.csv"):
        docs.append(Doc(f"data/reviews/reviews.csv {r['review_id']}", date.fromisoformat(r["date"]), r["text"], r["plan"]))
    return docs


DOCS = load_documents()
CALLS = {re.search(r"^call_id: (\S+)$", d.text, re.M).group(1): d for d in DOCS if "/transcripts/" in d.path}
SLACK = [d for d in DOCS if d.path.startswith("data/slack/")]


def number(raw: str) -> float:
    raw = raw.strip().lower().replace(",", "")
    if raw in WORDS:
        return WORDS[raw]
    if raw.endswith("k"):
        return float(raw[:-1]) * 1_000
    if raw.endswith("m"):
        return float(raw[:-1]) * 1_000_000
    return float(raw)


def find(pattern: str, docs: list[Doc] | None = None) -> list[tuple[Doc, re.Match]]:
    found = [(d, m) for d in (docs or DOCS) for m in re.finditer(pattern, d.text)]
    assert found, f"pattern found nothing, so the check would be empty: {pattern!r}"
    return found


def check_numbers(pattern: str, expected: float, docs: list[Doc] | None = None) -> None:
    for doc, m in find(pattern, docs):
        assert number(m.group(1)) == expected, f"{doc.path}: {m.group(0)!r} should be {expected:g}"


def sentences(doc: Doc) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+|\n", doc.text) if s.strip()]


def plan_at(account: dict, day: date) -> str:
    current = None
    for step in account["plan_history"]:
        if step["as_of"] <= day:
            current = step["plan"]
    assert current, f"{account['name']} has no plan on {day}"
    return current


def account_called(name: str) -> dict:
    return next(a for a in ACCOUNTS.values() if a["name"] == name)


# ---------- plans, prices and limits ----------

def test_profile_pricing_table_matches_facts() -> None:
    rows = {r.split("|")[1].strip(): r for r in read_text("company/profile.md").splitlines() if r.startswith("| ")}
    assert number(re.search(r"([\d,]+) EUR / month", rows["Starter"]).group(1)) == PLANS["starter"]["price_eur_per_month"]
    assert number(re.search(r"([\d,]+) EUR / month", rows["Growth"]).group(1)) == PLANS["growth"]["price_eur_per_month"]
    assert number(re.search(r"from ([\d,]+) EUR", rows["Scale"]).group(1)) == PLANS["scale"]["price_from_eur_per_month"]
    assert number(re.search(r"Up to (\d+k)", rows["Starter"]).group(1)) == PLANS["starter"]["ad_spend_limit_eur_per_month"]
    assert number(re.search(r"Up to (\d+k)", rows["Growth"]).group(1)) == PLANS["growth"]["ad_spend_limit_eur_per_month"]
    assert "Unlimited" in rows["Scale"]
    assert re.search(rf"{PLANS['starter']['ad_accounts']} ad accounts, Meta only, {PLANS['starter']['seats']} seats", rows["Starter"])
    assert re.search(rf"{PLANS['growth']['ad_accounts']} ad accounts, Meta \+ TikTok \+ YouTube, {PLANS['growth']['seats']} seats", rows["Growth"])


def test_growth_price_is_the_same_everywhere_it_is_quoted() -> None:
    price = PLANS["growth"]["price_eur_per_month"]
    check_numbers(r"Growth (?:is|at) ([\d,]+)", price)
    check_numbers(r"It's ([\d,]+) euros a month, or two months free", price)


def test_annual_price_equals_ten_months_and_two_months_are_free() -> None:
    free = PRODUCT["billing"]["annual_months_free"]
    check_numbers(r"or ([\d,]+) a year if you pay annually", PLANS["growth"]["price_eur_per_month"] * (12 - free))
    check_numbers(r"(\w+) months free", free)


def test_scale_starting_price_is_the_same_everywhere_it_is_quoted() -> None:
    check_numbers(r"Scale starts at ([\d,]+)", PLANS["scale"]["price_from_eur_per_month"])


def test_plan_spend_limits_are_the_same_everywhere_they_are_quoted() -> None:
    starter, growth = PLANS["starter"]["ad_spend_limit_eur_per_month"], PLANS["growth"]["ad_spend_limit_eur_per_month"]
    check_numbers(r"Starter (?:covers|is for) up to (\d+k)", starter)
    check_numbers(r"over the (\d+k) ad spend limit on Starter", starter)
    check_numbers(r"Growth covers up to (\d+k)", growth)
    check_numbers(r"the (\d+k) limit on Growth", growth)


def test_seats_and_ad_accounts_are_the_same_everywhere_they_are_quoted() -> None:
    for doc, m in find(r"Meta only, (\w+) ad accounts and (\w+) seats"):
        assert (number(m.group(1)), number(m.group(2))) == (PLANS["starter"]["ad_accounts"], PLANS["starter"]["seats"]), doc.path
    for doc, m in find(r"YouTube, (\w+) ad accounts, (\w+) seats"):
        assert (number(m.group(1)), number(m.group(2))) == (PLANS["growth"]["ad_accounts"], PLANS["growth"]["seats"]), doc.path
    check_numbers(r"You have (\w+) seats on Growth", PLANS["growth"]["seats"])


def test_starter_is_never_described_with_tiktok_or_youtube_included() -> None:
    assert PLANS["starter"]["channels"] == ["meta"]
    for doc, m in find(r"Starter (?:only includes|is|only covering) (Meta|TikTok|YouTube)\b"):
        assert m.group(1).lower() == "meta", f"{doc.path}: {m.group(0)!r}"
    included = re.compile(r"Starter(?:(?!n't|\bnot\b)[^.])*\b(?:includes?|covers?|supports?|comes with)\b[^.]*\b(?:TikTok|YouTube)"
                          r"|(?:TikTok|YouTube)[^.]*\b(?:is|are) (?:included|available) (?:on|in) (?:the )?Starter")
    checked = 0
    for doc in DOCS:
        for s in sentences(doc):
            if re.search(r"\bStarter", s) and re.search(r"TikTok|YouTube", s):
                checked += 1
                assert not included.search(s), f"{doc.path}: says Starter includes TikTok or YouTube: {s!r}"
    assert checked


def test_growth_includes_tiktok_and_youtube_everywhere_it_is_described() -> None:
    assert set(PLANS["growth"]["channels"]) == {"meta", "tiktok", "youtube"}
    find(r"Growth covers up to \d+k, includes Meta, TikTok and YouTube")
    find(r"TikTok and YouTube are on the Growth plan")


def test_no_review_on_starter_mentions_briefs_fatigue_alerts_or_tiktok_tags() -> None:
    assert not PLANS["starter"]["creative_briefs"] and not PLANS["starter"]["fatigue_alerts"]
    features = re.compile(r"\bbriefs\b|\bthe brief\b|brief feature|creative briefs?|fatigue alert|TikTok[- ]?(?:tag|hook|ads|creatives)|TikTok coverage|Väsymishälytykset", re.I)
    reviews = [d for d in DOCS if d.plan]
    hits = [d for d in reviews if features.search(d.text)]
    assert hits
    for d in hits:
        assert d.plan != "Starter", f"{d.path} is on Starter but mentions a feature Starter doesn't have: {d.text!r}"


def test_trial_length_and_plans_match_facts() -> None:
    check_numbers(r"A (\d+)-day trial is available", PRODUCT["billing"]["trial_days"])
    for doc, m in find(r"trial is available on (\w+) and (\w+)"):
        assert [m.group(1).lower(), m.group(2).lower()] == PRODUCT["billing"]["trial_plans"], doc.path


# ---------- TikTok tagging dates ----------

def test_tiktok_tagging_update_date_is_the_same_everywhere() -> None:
    update = PRODUCT["tiktok_tagging"]["update_released"]
    check_numbers(r"(\d{1,2}) Sep(?:tember)? (?:tagging )?update", update.day)
    check_numbers(r"update (?:went out )?on (\d{1,2}) September", update.day)
    for doc, m in find(r"released a tagging update yesterday"):
        assert doc.day - timedelta(days=1) == update, doc.path


def test_tiktok_fix_dates_are_the_same_everywhere() -> None:
    audio, fast = PRODUCT["tiktok_tagging"]["audio_fix_live"], PRODUCT["tiktok_tagging"]["fast_cut_and_overlay_fix_live"]
    check_numbers(r"audio fix from (\d{1,2}) October", audio.day)
    check_numbers(r"Fixed on (\d{1,2}) October", audio.day)
    check_numbers(r"fast-cut fix shipped on (\d{1,2}) Nov", fast.day)
    for doc, _ in find(r"TikTok audio tagging fix is live", SLACK):
        assert doc.day == audio, doc.path
    for doc, _ in find(r"Fast-cut and text overlay fixes for TikTok are live", SLACK):
        assert doc.day == fast, doc.path
    for doc, _ in find(r"Fixed today", [d for d in DOCS if d.path.endswith("release_notes_tiktok_fix.md")]):
        assert doc.day == fast, doc.path
    for doc, _ in find(r"fix for audio tags went live last week"):
        start_of_this_week = doc.day - timedelta(days=doc.day.weekday())
        assert start_of_this_week - timedelta(days=7) <= audio < start_of_this_week, doc.path


def test_reviews_that_mention_the_tagging_update_are_dated_after_it() -> None:
    update = PRODUCT["tiktok_tagging"]["update_released"]
    hits = [d for d in DOCS if d.plan and re.search(r"update|Update|since September|for two months", d.text)]
    assert hits
    for d in hits:
        assert d.day >= update, f"{d.path} on {d.day} mentions the update: {d.text!r}"


def test_hook_accuracy_after_the_fix_is_the_same_everywhere() -> None:
    accuracy = PRODUCT["tiktok_tagging"]["hook_accuracy_after_fix_percent"]
    check_numbers(r"hook accuracy is back to (\d+)%", accuracy)
    for doc, m in find(r"correct on (\d+) \((\d+)%\)"):
        assert number(m.group(2)) == accuracy and round(100 * number(m.group(1)) / 50) == accuracy, doc.path


# ---------- roadmap ----------

def resolve_timing(phrase: str, said_on: date | None) -> str:
    phrase, year = phrase.lower(), (said_on or date(2026, 12, 1)).year
    if m := re.search(r"q1 (\d{4})", phrase):
        return f"Q1 {m.group(1)}"
    if "q1" in phrase or "first quarter of next year" in phrase:
        return f"Q1 {year + 1}"
    if m := re.search(r"early (\d{4})", phrase):
        return f"early {m.group(1)}"
    if "early next year" in phrase:
        return f"early {year + 1}"
    if "january" in phrase:
        return f"January {year + 1}"
    raise AssertionError(f"unknown timing {phrase!r}")


TIMING = r"(Q1(?: \d{4})?|first quarter of next year|early next year|early \d{4}|in January)"


def test_brand_workspaces_timing_is_the_same_everywhere() -> None:
    expected = PRODUCT["roadmap"]["brand_workspaces"]["timing"]
    checked = 0
    for doc in DOCS:
        for s in sentences(doc):
            if re.search(r"brand workspaces", s, re.I) and (m := re.search(TIMING, s)):
                checked += 1
                assert resolve_timing(m.group(1), doc.day) == expected, f"{doc.path}: {s!r}"
    assert checked


def test_static_tagging_timing_is_the_same_everywhere() -> None:
    roadmap = PRODUCT["roadmap"]["static_tagging_update"]
    checked = 0
    for doc in DOCS:
        for s in sentences(doc):
            if re.search(r"static tagging", s, re.I) and (m := re.search(TIMING, s)):
                checked += 1
                assert resolve_timing(m.group(1), doc.day) == roadmap["timing"], f"{doc.path}: {s!r}"
    assert checked
    for doc, _ in find(r"early access in January"):
        assert resolve_timing("January", doc.day) == roadmap["early_access_from"], doc.path


def test_brand_workspaces_early_access_count_and_first_customer_match_facts() -> None:
    roadmap = PRODUCT["roadmap"]["brand_workspaces"]
    check_numbers(r"a version that (\w+) early access customers can use", roadmap["early_access_customers"])
    check_numbers(r"one of (\w+) early access customers", roadmap["early_access_customers"])
    find(rf"starting with {roadmap['first_early_access_customer'].split()[0]}")


def test_onboarding_times_quoted_anywhere_stay_within_facts() -> None:
    onboarding = PRODUCT["onboarding"]
    low, high = (int(x) for x in onboarding["messy_naming_weeks"].split(" to "))
    worst, clean = onboarding["worst_case_weeks"], onboarding["clean_naming_under_weeks"]
    pattern = r"(?:took us almost|took|It was|spent|dragged on for|Mapping our old campaigns took|nightmare and took|setup took) (\w+) weeks"
    for doc, m in find(pattern):
        assert low <= number(m.group(1)) <= worst, f"{doc.path}: {m.group(0)!r} is outside {low} to {worst} weeks"
    for doc, m in find(r"(?:can take|take) (\w+) to (\w+) weeks"):
        assert (number(m.group(1)), number(m.group(2))) == (low, high), doc.path
    check_numbers(r"Live in under (\d+) weeks", clean)
    product = [d for d in DOCS if d.path == "company/product.md"]
    for doc, m in find(r"Onboarding takes (\d+) to (\d+) weeks[^.]*up to (\d+) weeks[^.]*\. Brands with clean naming are live in under (\d+) weeks", product):
        assert [int(x) for x in m.groups()] == [low, high, worst, clean], doc.path


# ---------- accounts ----------

def account_docs(name: str) -> list[Doc]:
    return [d for d in DOCS if name in d.text]


def test_account_ad_spend_matches_facts() -> None:
    k, n, a = ACCOUNTS["kotiin"], ACCOUNTS["nordbloom"], ACCOUNTS["arka"]
    check_numbers(r"We spend around (\d+k) euros a month", n["monthly_ad_spend"][0]["eur"], [CALLS["C01"]])
    check_numbers(r"ad spend is around ([\d,]+) euros a month", k["monthly_ad_spend"][0]["eur"], [CALLS["C05"]])
    check_numbers(r"total ad spend is about ([\d,]+) a month", k["monthly_ad_spend"][1]["eur"], [CALLS["C06"]])
    check_numbers(r"About ([\d.]+) million euros a month", a["monthly_ad_spend"][0]["eur"] / 1_000_000, [CALLS["C11"]])
    check_numbers(r"about ([\d.]+M) EUR a month", a["monthly_ad_spend"][0]["eur"], account_docs("Arka"))


def test_account_tiktok_share_matches_facts() -> None:
    for key, call, pattern in [
        ("nordbloom", "C01", r"maybe (\d+) percent TikTok"),
        ("kotiin", "C05", r"About (half) of that is TikTok"),
        ("kotiin", "C06", r"TikTok is now about (\d+) percent"),
        ("pixel_tavern", "C04", r"TikTok is now (\d+) percent of our spend"),
        ("lumo_fit", "C10", r"TikTok is only about (\d+) percent"),
    ]:
        doc = CALLS[call]
        share = next(s for s in reversed(ACCOUNTS[key]["tiktok_share"]) if s["as_of"] <= doc.day)
        check_numbers(pattern, share["percent"], [doc])
    # Slack: the Pixel Tavern figure is in a thread reply that doesn't repeat the account name.
    for key, pattern in [("kotiin", r"Kotiin Home \(Starter\) is a churn risk\. TikTok is now about (\d+)%"),
                         ("pixel_tavern", r"TikTok is (\d+)% of their spend and they renew in March"),
                         ("lumo_fit", r"Lumo Fit \(Growth\).*TikTok is about (\d+)% of their spend")]:
        for doc, m in find(pattern, SLACK):
            share = next(s for s in reversed(ACCOUNTS[key]["tiktok_share"]) if s["as_of"] <= doc.day)
            assert number(m.group(1)) == share["percent"], doc.path


def test_account_markets_match_facts() -> None:
    m = re.search(r"selling direct in the (\w+) and (\w+)", CALLS["C01"].text)
    assert [m.group(1), m.group(2)] == ACCOUNTS["nordbloom"]["markets"]
    m = re.search(r"mostly in (\w+) and (\w+)", CALLS["C05"].text)
    assert [m.group(1), m.group(2)] == ACCOUNTS["kotiin"]["markets"]


def test_account_renewals_match_facts() -> None:
    assert ACCOUNTS["pixel_tavern"]["renewal"].startswith("March")
    find(r"renewal is in March", [CALLS["C04"]])
    find(r"TikTok is \d+% of their spend and they renew in March", SLACK)
    kotiin = ACCOUNTS["kotiin"]
    assert kotiin["renewal"] == "mid-December 2026"
    find(r"six-month Starter term ends in mid-December", [CALLS["C06"]])
    signed = kotiin["plan_history"][0]["as_of"]
    ends = date(signed.year + (signed.month + 6 > 12), (signed.month + 5) % 12 + 1, signed.day)
    assert date(2026, 12, 10) <= ends <= date(2026, 12, 20), ends
    weeks_ago = re.search(r"signed up for the Starter plan about (\w+) weeks ago", CALLS["C05"].text).group(1)
    assert abs((CALLS["C05"].day - timedelta(weeks=number(weeks_ago)) - signed).days) <= 3


def test_call_headers_and_slack_show_the_plan_each_account_had_on_that_day() -> None:
    for call_id, doc in CALLS.items():
        account = account_called(re.search(r"^account: (.+)$", doc.text, re.M).group(1))
        plan = re.search(r"^plan: (\w+)", doc.text, re.M).group(1)
        assert plan == plan_at(account, doc.day), call_id
    for doc, m in find(r"(Pixel Tavern|Lumo Fit|Kotiin Home) \((Starter|Growth|Scale)\)", SLACK):
        name = {"Pixel Tavern": "Pixel Tavern Games"}.get(m.group(1), m.group(1))
        assert m.group(2) == plan_at(account_called(name), doc.day), doc.path


def test_arka_scale_signing_date_is_the_same_everywhere() -> None:
    signed = ACCOUNTS["arka"]["plan_history"][-1]["as_of"]
    for doc, _ in find(r"Arka signed Scale for all four brands this week"):
        assert doc.day.isocalendar()[:2] == signed.isocalendar()[:2], doc.path
    for doc, _ in find(r"Arka signed Scale for all four brands this month"):
        assert (doc.day.year, doc.day.month) == (signed.year, signed.month), doc.path
    for doc, m in find(r"Scale upgrade for four brands landed in (\w+)"):
        assert m.group(1) == signed.strftime("%B"), doc.path
    for doc, _ in find(r"thank you for signing the Scale agreement last week"):
        assert (doc.day - timedelta(days=7)).isocalendar()[:2] == signed.isocalendar()[:2], doc.path
    for doc, m in find(r"Signed Scale for all four brands in (\w+)"):
        assert m.group(1) == signed.strftime("%B"), doc.path


def test_arka_upgrade_matches_c11_c12_slack_and_the_metrics() -> None:
    upgrade = ACCOUNTS["arka"]["upgrade"]
    signed, old, new = upgrade["signed_week_of"], upgrade["from"], upgrade["to"]
    assert signed.weekday() == 0, "signed_week_of should be a Monday"
    assert old["eur_per_month"] == PLANS["growth"]["price_eur_per_month"]
    assert new["eur_per_month"] >= PLANS["scale"]["price_from_eur_per_month"]
    assert plan_at(ACCOUNTS["arka"], CALLS["C11"].day) == old["plan"] and plan_at(ACCOUNTS["arka"], CALLS["C12"].day) == new["plan"]
    # C11 (before signing): the Scale estimate covers the agreed price.
    m = re.search(r"in the range of ([\d,]+) to ([\d,]+) euros a month", CALLS["C11"].text)
    assert number(m.group(1)) <= new["eur_per_month"] <= number(m.group(2))
    assert CALLS["C11"].day < signed
    # C12 (after signing): signed "last week".
    find(r"thank you for signing the Scale agreement last week", [CALLS["C12"]])
    assert (CALLS["C12"].day - timedelta(days=7)).isocalendar()[:2] == signed.isocalendar()[:2]
    # Slack: signed "this week", and the upgrade landed in the month its MRR starts.
    for doc, _ in find(r"Arka signed Scale for all four brands this week", SLACK):
        assert doc.day.isocalendar()[:2] == signed.isocalendar()[:2], doc.path
    for doc, m in find(r"Arka's Scale upgrade for four brands landed in (\w+)", SLACK):
        assert m.group(1) == date.fromisoformat(f"{upgrade['mrr_from_month']}-01").strftime("%B"), doc.path
    # Metrics: November expansion MRR is the usual 1.65 to 1.95% of starting MRR plus Arka's upgrade.
    row = next(r for r in read_csv("data/metrics/monthly_revenue.csv") if r["month"] == upgrade["mrr_from_month"])
    usual = (int(row["expansion_mrr_eur"]) - (new["eur_per_month"] - old["eur_per_month"])) / int(row["starting_mrr_eur"])
    assert 0.0165 <= usual <= 0.0195, f"expansion without Arka is {usual:.4f} of starting MRR"


def test_people_and_roles_match_facts_everywhere_they_are_named() -> None:
    roles = {p["name"]: p["role"] for p in FACTS["staff"]}
    company_of = {}
    for a in ACCOUNTS.values():
        for c in a["contacts"]:
            roles[c["name"]] = c["role"]
            company_of[c["name"]] = a["name"]
    normalise = lambda role: re.sub(r" \((\w+)\)", r", \1", role.strip())  # noqa: E731
    checked = 0
    for doc in DOCS:
        for m in re.finditer(r"^\s*(?:- |from: |author: |interviewee: )([A-Z]\w+ [A-Z][\wäöåı]+), ([^\n]+)$", doc.text, re.M):
            name, rest = m.group(1), m.group(2).strip()
            if name not in roles:
                continue
            checked += 1
            if name in company_of:
                assert rest in (roles[name], f"{roles[name]}, {company_of[name]}"), f"{doc.path}: {m.group(0).strip()!r}"
            else:
                rest = re.sub(r", Cutsight(?: \(\w+\))?$", "", rest)
                assert normalise(rest) == roles[name], f"{doc.path}: {m.group(0).strip()!r}"
    assert checked
    for u in json.loads(read_text("data/slack/users.json")):
        assert roles.get(u["real_name"]) == u["profile"]["title"], u["real_name"]


def test_every_customer_on_a_call_is_a_contact_of_that_account() -> None:
    for call_id, doc in CALLS.items():
        account = account_called(re.search(r"^account: (.+)$", doc.text, re.M).group(1))
        contacts = {c["name"] for c in account["contacts"]}
        for name, org in re.findall(r"^  - ([^,]+), [^\n]+, ([^\n]+)$", doc.text, re.M):
            if org != "Cutsight":
                assert org == account["name"] and name in contacts, f"{call_id}: {name}, {org}"
    for doc, m in find(r"(\w+) at (Pixel Tavern|Lumo Fit)", SLACK):
        account = account_called({"Pixel Tavern": "Pixel Tavern Games"}.get(m.group(2), m.group(2)))
        assert any(c["name"].split()[0] == m.group(1) for c in account["contacts"]), doc.path


# ---------- dates and order ----------

def test_calls_fall_on_weekdays() -> None:
    for call_id, doc in CALLS.items():
        assert doc.day.weekday() < 5, f"{call_id} is on a {doc.day:%A}"


def test_slack_messages_fall_on_weekdays_except_the_named_exception() -> None:
    allowed = {f"{e['file']} {e['time']}" for e in FACTS["exceptions"]["slack_weekend_messages"]}
    weekend = {d.path for d in SLACK if d.day.weekday() >= 5}
    assert weekend == allowed, f"weekend messages {sorted(weekend)} should be exactly the exceptions {sorted(allowed)}"


def test_facts_yaml_lists_no_open_disagreements() -> None:
    assert FACTS["disagreements"] == []


def test_each_accounts_calls_are_in_date_order() -> None:
    for key, account in ACCOUNTS.items():
        days = [CALLS[c].day for c in account["calls"]]
        assert days == sorted(days) and len(set(days)) == len(days), key


def test_slack_mentions_of_an_account_come_after_its_first_call() -> None:
    checked = 0
    for account in ACCOUNTS.values():
        first = min(CALLS[c].day for c in account["calls"])
        short = account["name"].split()[0]
        for doc in SLACK:
            if short in doc.text:
                checked += 1
                assert doc.day >= first, f"{doc.path} mentions {short} before its first call on {first}"
    assert checked


def test_slack_messages_about_a_call_are_dated_the_same_day() -> None:
    for call_id, phrase in [("C04", "Escalation from Pixel Tavern"), ("C10", "Lumo Fit (Growth) raised"),
                            ("C06", "Kotiin Home (Starter) is a churn risk"), ("C08", "Freshfold Meals has asked to join")]:
        for doc, _ in find(re.escape(phrase), SLACK):
            assert doc.day == CALLS[call_id].day, f"{doc.path} vs {call_id} on {CALLS[call_id].day}"
