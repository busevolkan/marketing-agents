"""Generate a synthetic GA4-style web analytics dataset for Cutsight, a fictional company.

The data is built on top of data/metrics/ (which it reads but never changes), so that
daily trial signups, demo requests, visitors, paid clicks and paid leads all agree.
It also contains planted patterns with known dates, so the reporting agent can be tested.
Nothing here is copied or fitted from Google's GA4 sample dataset: only the style of the
field names is borrowed.

Run:  uv run evals/generators/generate_web_analytics.py
      (or: python3 evals/generators/generate_web_analytics.py)

Outputs:
  data/web_analytics/daily_channel.csv        date x channel x device
  data/web_analytics/daily_landing_page.csv   date x landing page x device
  evals/answer_keys/web_analytics/planted_events.json   answer key (never for the agent)

Both tables are sums of one hidden table at date x channel x device x landing page, so
their totals per day and device always match.
"""

from __future__ import annotations

import csv
import json
import random
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

SEED = 20261202
ROOT = Path(__file__).resolve().parents[2]
METRICS_DIR = ROOT / "data" / "metrics"
OUT_DIR = ROOT / "data" / "web_analytics"
KEY_DIR = ROOT / "evals" / "answer_keys" / "web_analytics"

START = date(2025, 12, 1)
END = date(2026, 11, 30)

PAID = ["linkedin", "google_search", "meta", "review_sites"]
UNPAID = ["organic_search", "direct", "referral", "email"]
CHANNELS = PAID + ["events"] + UNPAID
DEVICES = ["desktop", "mobile"]
PAGES = ["/", "/pricing", "/product", "/blog", "/demo"]

# Planted patterns (the answer key).
OUTAGE = (date(2026, 10, 20), date(2026, 10, 24))  # comes from daily_funnel: trials are 0
# During the outage, people who would have signed up still clicked the trial button.
# Normally they are about 15% of button clicks, so other clicks are raised to make up for them.
OUTAGE_BUTTON_FACTOR = 1.18
LINKEDIN_SPIKE = (date(2026, 11, 2), date(2026, 11, 15))  # comes from the spend file: fewer clicks
CONFERENCE = (date(2026, 9, 9), date(2026, 9, 11))
CONFERENCE_VISITOR_LIFT = 1.15  # the lift already in daily_funnel (see generate_metrics.py)
CONFERENCE_EVENTS_SHARE = 0.6  # share of the extra sessions that come through events; the rest are direct
MOBILE_PRICING_DROP_FROM = date(2026, 9, 1)
MOBILE_PRICING_ENGAGEMENT_FACTOR = 0.70
MOBILE_PRICING_BUTTON_FACTOR = 0.45

SESSIONS_PER_VISITOR = (1.08, 1.20)  # a visitor can have several sessions
PAID_SESSIONS_PER_CLICK = (0.80, 0.90)  # some clicks never become a session (bounces before load, blockers)
UNPAID_SHARES = {"organic_search": 0.48, "direct": 0.30, "referral": 0.12, "email": 0.10}

MOBILE_SHARE = {
    "linkedin": 0.45, "google_search": 0.35, "meta": 0.75, "review_sites": 0.25, "events": 0.55,
    "organic_search": 0.35, "direct": 0.30, "referral": 0.35, "email": 0.45,
}
PAGE_MIX = {  # share of each channel's sessions per landing page, in PAGES order
    "linkedin": (0.25, 0.20, 0.30, 0.15, 0.10),
    "google_search": (0.20, 0.25, 0.30, 0.15, 0.10),
    "meta": (0.35, 0.15, 0.30, 0.15, 0.05),
    "review_sites": (0.15, 0.40, 0.25, 0.05, 0.15),
    "events": (0.40, 0.15, 0.20, 0.05, 0.20),
    "organic_search": (0.15, 0.10, 0.15, 0.55, 0.05),
    "direct": (0.50, 0.20, 0.15, 0.05, 0.10),
    "referral": (0.30, 0.15, 0.25, 0.25, 0.05),
    "email": (0.15, 0.15, 0.20, 0.40, 0.10),
}
ENGAGEMENT = {"/": 0.55, "/pricing": 0.62, "/product": 0.60, "/blog": 0.50, "/demo": 0.66}
BUTTON_RATE = {"/": 0.020, "/pricing": 0.060, "/product": 0.030, "/blog": 0.008, "/demo": 0.015}
MOBILE_ENGAGEMENT_FACTOR = 0.88
MOBILE_BUTTON_FACTOR = 0.85
CHANNEL_ENGAGEMENT_FACTOR = {"meta": 0.85, "direct": 1.05}
UNPAID_CONVERSION_WEIGHT = {"organic_search": 1.0, "direct": 1.3, "referral": 1.0, "email": 1.5}
TRIAL_PAGE_WEIGHT = {"/": 1.0, "/pricing": 3.0, "/product": 2.0, "/blog": 0.3, "/demo": 0.5}
DEMO_PAGE_WEIGHT = {"/": 0.5, "/pricing": 1.5, "/product": 1.0, "/blog": 0.2, "/demo": 4.0}
TRIAL_MOBILE_WEIGHT = 0.6

MEASURES = ["sessions", "engaged_sessions", "trial_button_clicks", "trial_signups", "demo_requests"]


def binomial(rng: random.Random, n: int, p: float) -> int:
    return sum(rng.random() < p for _ in range(n))


def multinomial(rng: random.Random, n: int, weights: list[float]) -> list[int]:
    """Split n into len(weights) parts with sequential binomial draws."""
    out, left, rest = [], n, sum(weights)
    for w in weights[:-1]:
        k = binomial(rng, left, w / rest) if rest > 0 else 0
        out.append(k)
        left -= k
        rest -= w
    out.append(left)
    return out


def in_range(d: date, r: tuple[date, date]) -> bool:
    return r[0] <= d <= r[1]


def read_csv(name: str) -> list[dict[str, str]]:
    with open(METRICS_DIR / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> None:
    rng = random.Random(SEED)
    funnel = {r["date"]: r for r in read_csv("daily_funnel.csv")}
    spend: dict[str, dict[str, dict[str, str]]] = defaultdict(dict)
    for r in read_csv("daily_marketing_spend.csv"):
        spend[r["date"]][r["channel"]] = r

    # cells[(date, channel, device, page)] = {measure: value}
    cells: dict[tuple[str, str, str, str], dict[str, int]] = {}
    d = START
    while d <= END:
        day = d.isoformat()
        f = funnel[day]
        visitors = int(f["website_visitors"])
        total = round(visitors * rng.uniform(*SESSIONS_PER_VISITOR))

        # 1. Sessions per channel.
        sessions: dict[str, int] = {}
        leads = {ch: int(spend[day][ch]["leads"]) for ch in PAID + ["events"]}
        for ch in PAID:
            clicks = int(spend[day][ch]["clicks"])
            if leads[ch] > clicks:
                raise SystemExit(f"{day} {ch}: more leads than clicks, cannot keep sessions <= clicks")
            sessions[ch] = max(binomial(rng, clicks, rng.uniform(*PAID_SESSIONS_PER_CLICK)), leads[ch])
        sessions["events"] = max(binomial(rng, 12, 0.15), leads["events"])
        conference_extra = 0
        if in_range(d, CONFERENCE):
            conference_extra = total - round(total / CONFERENCE_VISITOR_LIFT)
            to_events = round(conference_extra * CONFERENCE_EVENTS_SHARE)
            sessions["events"] += to_events
        rest = total - sum(sessions.values()) - (conference_extra - (to_events if conference_extra else 0))
        if rest < 0:
            raise SystemExit(f"{day}: paid and event sessions exceed total sessions")
        for ch, n in zip(UNPAID, multinomial(rng, rest, [UNPAID_SHARES[c] for c in UNPAID])):
            sessions[ch] = n
        if conference_extra:
            sessions["direct"] += conference_extra - to_events

        # 2. Split each channel into device x landing page.
        for ch in CHANNELS:
            mobile = binomial(rng, sessions[ch], MOBILE_SHARE[ch])
            for dev, n in (("desktop", sessions[ch] - mobile), ("mobile", mobile)):
                for page, k in zip(PAGES, multinomial(rng, n, list(PAGE_MIX[ch]))):
                    cells[(day, ch, dev, page)] = {m: 0 for m in MEASURES} | {"sessions": k}

        # 3. Trials and demos. Paid channels get exactly their leads; the rest go to unpaid channels.
        signups = ["trial_signups"] * int(f["trial_signups"]) + ["demo_requests"] * int(f["demo_requests"])
        rng.shuffle(signups)
        # Event leads come mostly from people who met the team at a stand, so they are demo requests where possible.
        event_kinds = []
        for _ in range(leads["events"]):
            kind = "demo_requests" if "demo_requests" in signups else "trial_signups"
            signups.remove(kind)
            event_kinds.append(kind)
        owner: list[str] = []
        for ch in PAID:
            owner += [ch] * leads[ch]
        unpaid_weights = [sessions[c] * UNPAID_CONVERSION_WEIGHT[c] for c in UNPAID]
        for _ in range(len(signups) - len(owner)):
            owner.append(rng.choices(UNPAID, weights=unpaid_weights)[0])
        signups = event_kinds + signups
        owner = ["events"] * leads["events"] + owner
        for kind, ch in zip(signups, owner):
            options = [(dev, page) for dev in DEVICES for page in PAGES
                       if cells[(day, ch, dev, page)]["sessions"]
                       > cells[(day, ch, dev, page)]["trial_signups"] + cells[(day, ch, dev, page)]["demo_requests"]]
            if not options:
                raise SystemExit(f"{day} {ch}: no session left for a {kind}")
            page_w = TRIAL_PAGE_WEIGHT if kind == "trial_signups" else DEMO_PAGE_WEIGHT
            weights = [cells[(day, ch, dev, page)]["sessions"] * page_w[page]
                       * (TRIAL_MOBILE_WEIGHT if kind == "trial_signups" and dev == "mobile" else 1.0)
                       for dev, page in options]
            dev, page = rng.choices(options, weights=weights)[0]
            cells[(day, ch, dev, page)][kind] += 1

        # 4. Engagement and trial button clicks. Converting sessions count as engaged.
        for ch in CHANNELS:
            for dev in DEVICES:
                for page in PAGES:
                    c = cells[(day, ch, dev, page)]
                    engage = ENGAGEMENT[page] * CHANNEL_ENGAGEMENT_FACTOR.get(ch, 1.0)
                    button = BUTTON_RATE[page] * (OUTAGE_BUTTON_FACTOR if in_range(d, OUTAGE) else 1.0)
                    if dev == "mobile":
                        engage *= MOBILE_ENGAGEMENT_FACTOR
                        button *= MOBILE_BUTTON_FACTOR
                        if page == "/pricing" and d >= MOBILE_PRICING_DROP_FROM:
                            engage *= MOBILE_PRICING_ENGAGEMENT_FACTOR
                            button *= MOBILE_PRICING_BUTTON_FACTOR
                    converted = c["trial_signups"] + c["demo_requests"]
                    c["engaged_sessions"] = converted + binomial(rng, c["sessions"] - converted, min(engage, 1.0))
                    c["trial_button_clicks"] = c["trial_signups"] + binomial(rng, c["sessions"] - c["trial_signups"], button)
        d += timedelta(days=1)

    # Aggregate to the two published tables.
    by_channel: dict[tuple[str, str, str], dict[str, int]] = defaultdict(lambda: {m: 0 for m in MEASURES})
    by_page: dict[tuple[str, str, str], dict[str, int]] = defaultdict(lambda: {m: 0 for m in MEASURES})
    for (day, ch, dev, page), c in cells.items():
        for m in MEASURES:
            by_channel[(day, ch, dev)][m] += c[m]
            by_page[(day, page, dev)][m] += c[m]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    KEY_DIR.mkdir(parents=True, exist_ok=True)

    def write(name: str, key_cols: list[str], table: dict[tuple[str, str, str], dict[str, int]], order: list[str]) -> None:
        with open(OUT_DIR / name, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(key_cols + MEASURES)
            for day in sorted({k[0] for k in table}):
                for item in order:
                    for dev in DEVICES:
                        w.writerow([day, item, dev] + [table[(day, item, dev)][m] for m in MEASURES])

    write("daily_channel.csv", ["date", "channel", "device"], by_channel, CHANNELS)
    write("daily_landing_page.csv", ["date", "landing_page", "device"], by_page, PAGES)

    # Answer key, computed from the published tables.
    def total(table: dict, keep, m: str, a: date, b: date, weekdays_only: bool = False) -> int:
        out = 0
        for (day, item, dev), c in table.items():
            dd = date.fromisoformat(day)
            if a <= dd <= b and keep(item, dev) and not (weekdays_only and dd.weekday() >= 5):
                out += c[m]
        return out

    def weekdays(a: date, b: date) -> int:
        return sum((a + timedelta(i)).weekday() < 5 for i in range((b - a).days + 1))

    every = lambda item, dev: True  # noqa: E731
    pre = (OUTAGE[0] - timedelta(days=28), OUTAGE[0] - timedelta(days=1))
    per_weekday = lambda m, r: round(total(by_channel, every, m, *r, weekdays_only=True) / weekdays(*r), 1)  # noqa: E731

    li = lambda item, dev: item == "linkedin"  # noqa: E731
    li_before = (LINKEDIN_SPIKE[0] - timedelta(days=14), LINKEDIN_SPIKE[0] - timedelta(days=1))
    li_after = (LINKEDIN_SPIKE[1] + timedelta(days=1), LINKEDIN_SPIKE[1] + timedelta(days=14))

    conf_week_before = (CONFERENCE[0] - timedelta(days=7), CONFERENCE[1] - timedelta(days=7))

    def rates(dev: str, a: date, b: date) -> dict[str, float]:
        keep = lambda item, dv: item == "/pricing" and dv == dev  # noqa: E731
        s = total(by_page, keep, "sessions", a, b)
        return {"sessions": s,
                "engagement_rate": round(total(by_page, keep, "engaged_sessions", a, b) / s, 3),
                "trial_button_click_rate": round(total(by_page, keep, "trial_button_clicks", a, b) / s, 4)}

    def monthly_range(dev: str, a: date, b: date) -> dict[str, list[float]]:
        months, m = [], date(a.year, a.month, 1)
        while m <= b:
            nxt = date(m.year + (m.month == 12), m.month % 12 + 1, 1)
            months.append(rates(dev, m, nxt - timedelta(days=1)))
            m = nxt
        return {"engagement_rate": [min(x["engagement_rate"] for x in months), max(x["engagement_rate"] for x in months)],
                "trial_button_click_rate": [min(x["trial_button_click_rate"] for x in months),
                                            max(x["trial_button_click_rate"] for x in months)]}

    before = (START, MOBILE_PRICING_DROP_FROM - timedelta(days=1))
    after = (MOBILE_PRICING_DROP_FROM, END)
    events = {
        "note": "Answer key for the web analytics eval. The agent being evaluated must never read this file.",
        "events": [
            {"key": "trial_form_outage", "type": "anomaly", "start": OUTAGE[0].isoformat(), "end": OUTAGE[1].isoformat(),
             "what": "Trial signups were 0 while sessions and trial button clicks stayed normal: people clicked the button but the form failed.",
             "expected_finding": "During 20-24 Oct 2026 trial button clicks continued at a normal level but no trial signups were recorded, which points to a broken trial form rather than lower demand.",
             "per_weekday_before": {m: per_weekday(m, pre) for m in ("sessions", "trial_button_clicks", "trial_signups")},
             "per_weekday_during": {m: per_weekday(m, OUTAGE) for m in ("sessions", "trial_button_clicks", "trial_signups")}},
            {"key": "linkedin_fewer_sessions", "type": "anomaly", "start": LINKEDIN_SPIKE[0].isoformat(), "end": LINKEDIN_SPIKE[1].isoformat(),
             "what": "LinkedIn sessions fell in line with its clicks while its cost per click was high, then recovered.",
             "expected_finding": "LinkedIn sessions dropped in the first half of November and recovered after. Its signups are too few to judge conversion.",
             "linkedin_sessions_two_weeks_before": total(by_channel, li, "sessions", *li_before),
             "linkedin_sessions_during": total(by_channel, li, "sessions", *LINKEDIN_SPIKE),
             "linkedin_sessions_two_weeks_after": total(by_channel, li, "sessions", *li_after)},
            {"key": "conference_traffic", "type": "expected", "start": CONFERENCE[0].isoformat(), "end": CONFERENCE[1].isoformat(),
             "what": "The extra visitors during the conference came mainly through the events and direct channels, and events brought several demo requests.",
             "expected_finding": "Events and direct sessions rose on 9-11 Sep 2026 because of a planned conference. Not a problem.",
             "events_sessions_week_before": total(by_channel, lambda i, d_: i == "events", "sessions", *conf_week_before),
             "events_sessions_during": total(by_channel, lambda i, d_: i == "events", "sessions", *CONFERENCE),
             "direct_sessions_week_before": total(by_channel, lambda i, d_: i == "direct", "sessions", *conf_week_before),
             "direct_sessions_during": total(by_channel, lambda i, d_: i == "direct", "sessions", *CONFERENCE),
             "events_demo_requests_during": total(by_channel, lambda i, d_: i == "events", "demo_requests", *CONFERENCE),
             "events_trial_signups_during": total(by_channel, lambda i, d_: i == "events", "trial_signups", *CONFERENCE)},
            {"key": "mobile_pricing_drop", "type": "anomaly", "start": MOBILE_PRICING_DROP_FROM.isoformat(), "end": END.isoformat(),
             "what": "From 1 Sep 2026, mobile sessions landing on /pricing have a lower engagement rate and trial button click rate. Desktop is unchanged.",
             "expected_finding": "Mobile /pricing engagement and trial button clicks per session dropped from September 2026 while desktop /pricing stayed steady, which points to a mobile problem on the pricing page.",
             "mobile_before": rates("mobile", *before), "mobile_after": rates("mobile", *after),
             "desktop_before": rates("desktop", *before), "desktop_after": rates("desktop", *after),
             "mobile_monthly_range_before": monthly_range("mobile", *before),
             "mobile_monthly_range_after": monthly_range("mobile", *after)},
            {"key": "expected_noise", "type": "expected", "start": None, "end": None,
             "what": "Weekends are lower than weekdays, July and December are slower, some weekdays have 0 trials by chance, and daily counts per row are small.",
             "expected_finding": "None of these should be reported as anomalies."},
        ],
    }
    (KEY_DIR / "planted_events.json").write_text(json.dumps(events, indent=2) + "\n", encoding="utf-8")
    print(f"{len(by_channel)} channel rows, {len(by_page)} landing page rows")


if __name__ == "__main__":
    main()
