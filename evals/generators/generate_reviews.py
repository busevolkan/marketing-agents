"""Generate synthetic customer reviews for Cutsight, a fictional company.

The reviews contain planted themes with known frequencies, so the customer
insights agent can be tested against an answer key.

Run:  uv run evals/generators/generate_reviews.py      (or: python3 evals/generators/generate_reviews.py)

Outputs (reviews.csv in data/reviews/, the rest in evals/answer_keys/reviews/):
  reviews.csv       the reviews the agent reads
  answer_key.csv    planted themes per review (for evals only, never for the agent)
  summary.json      counts per theme, computed from the answer key
"""

from __future__ import annotations

import csv
import json
import random
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

SEED = 20261201
N_REVIEWS = 400
START = date(2026, 6, 1)
END = date(2026, 11, 30)
TAGGING_UPDATE = date(2026, 9, 15)  # fictional "v4 tagging" release
TIKTOK_FIX = date(2026, 11, 6)  # fast-cut and text overlay fixes go live
TIKTOK_TAIL_SHARE = 0.10  # share of post-update complaints that arrive after the fix (people reviewing late)
TIKTOK_TAIL_DAYS = 12
ONBOARDING_WEEKS = {3: 45, 4: 40, 5: 10, 6: 5}  # weight per number of weeks in onboarding complaints
TEAM_SIZES = {"Starter": [2, 3], "Growth": [3, 4, 5, 6, 8], "Scale": [6, 8, 10, 12]}  # never more than the plan's seats
SEGMENT_PHRASE = {
    "DTC beauty": "a DTC beauty brand", "Fashion": "a fashion brand", "Food and drink": "a food and drink brand",
    "Subscription apps": "a subscription app", "Mobile games": "a mobile games studio", "Home and lifestyle": "a home and lifestyle brand",
}
ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "data" / "reviews"
KEY_DIR = ROOT / "evals" / "answer_keys" / "reviews"

PLANS = {"Starter": 0.40, "Growth": 0.45, "Scale": 0.15}
SEGMENTS = ["DTC beauty", "Fashion", "Food and drink", "Subscription apps", "Mobile games", "Home and lifestyle"]
SOURCES = {"review_site": 0.35, "in_app_survey": 0.35, "support_followup": 0.15, "app_marketplace": 0.15}
ROLES = ["Head of Growth", "Creative Strategist", "Performance Marketer", "Founder", "Marketing Manager", "UA Manager"]


@dataclass
class Theme:
    key: str
    label: str
    sentiment: str  # positive | negative
    share: float  # target share of reviews that carry this theme
    sentences: list[str]
    titles: list[str]
    plans: dict[str, float] | None = None  # plan weights when this theme is present
    after: date | None = None  # most mentions after this date
    extra: dict = field(default_factory=dict)


THEMES: list[Theme] = [
    Theme(
        "onboarding_slow", "Onboarding takes too long", "negative", 0.14,
        [
            "Setup took us almost {weeks} weeks because our ad names were a mess and Cutsight needed them cleaned up first.",
            "Onboarding was slower than we were promised. It was {weeks} weeks before we saw our first useful report.",
            "Getting started is the weak part. Mapping our old campaigns took {weeks} weeks of back and forth.",
            "We nearly gave up during onboarding. Connecting accounts was easy, but the naming clean-up dragged on for {weeks} weeks.",
            "The first month felt like admin work. It took {weeks} weeks before the tags matched how our team actually works.",
            "Be ready for a slow start. Our setup took {weeks} weeks, mostly fixing inconsistent ad naming.",
            "Onboarding needs work. We spent {weeks} weeks on setup calls before anything useful came out.",
        ],
        ["Slow to get started", "Onboarding took ages", "Great once it's running", "Setup was painful", "Long onboarding"],
    ),
    Theme(
        "element_reports_love", "Element reports show what works", "positive", 0.22,
        [
            "The element reports are the reason we bought it. We can finally see that ads with a face in the first second do better for us.",
            "Seeing performance broken down by hook type changed how we brief. Our team now argues with data instead of opinions.",
            "Element reports showed us that our product-first openers were underperforming. That alone was worth the price.",
            "I love being able to filter by format and length and see CPA next to each one.",
            "The breakdown by creative element is really clear. Our weekly creative review is much shorter now.",
            "We found out captions on screen were linked to better thumb-stop rates within a week of using the element reports.",
            "The element view is the best part. It turns hundreds of ads into a handful of patterns we can act on.",
            "Finally a tool that tells us which parts of an ad matter, not just which ad won.",
        ],
        ["Finally see what works", "Element reports are gold", "Changed how we brief", "Clear and useful", "Exactly what we needed"],
    ),
    Theme(
        "starter_pricing_confusion", "Starter pricing and limits are confusing", "negative", 0.09,
        [
            "The Starter plan limits are confusing. We didn't realise TikTok wasn't included until after we signed up.",
            "Pricing based on ad spend is hard to predict. Our bill jumped when we had one big month.",
            "It's not clear what happens when you go over the 100k ad spend limit on Starter. We found out the hard way.",
            "For a small team the jump from Starter to Growth is too big. We need TikTok but can't justify the Growth price.",
            "I spent too long trying to understand which plan we needed. The pricing page doesn't explain the limits well.",
            "Starter only covering Meta was a surprise. That should be much clearer before you pay.",
        ],
        ["Pricing could be clearer", "Confusing plan limits", "Good tool, unclear pricing", "Watch the Starter limits"],
        plans={"Starter": 1.0, "Growth": 0.0, "Scale": 0.0},
    ),
    Theme(
        "tiktok_tagging_accuracy", "TikTok tagging accuracy dropped", "negative", 0.08,
        [
            "Since the latest tagging update, a lot of our TikTok ads are tagged wrong. Trending sounds get labelled as voiceover.",
            "TikTok tags have become unreliable recently. We now check them by hand, which defeats the point.",
            "The new tagging gets our TikTok hooks wrong about a third of the time. Meta tagging is still fine.",
            "After the September update, TikTok creatives with text overlays are often missing the on-screen text tag.",
            "Tagging on TikTok used to be good but has got worse lately. Our creators' fast cuts confuse it.",
            "We've reported several TikTok tagging errors since the update. Support was helpful but it isn't fixed yet.",
        ],
        ["TikTok tags are off", "Tagging got worse", "Recent update broke TikTok tags", "Accuracy issues on TikTok"],
        plans={"Starter": 0.0, "Growth": 0.7, "Scale": 0.3},
        after=TAGGING_UPDATE,
        extra={
            "before_share": 0.12,  # share of mentions before the update
            "before_sentences": [  # baseline complaints, no mention of an update
                "TikTok tags are sometimes wrong for our faster edits.",
                "Now and then a TikTok ad gets the wrong hook tag. Not a big issue yet.",
                "TikTok tagging is decent but misses trending sounds occasionally.",
            ],
        },
    ),
    Theme(
        "briefs_save_time", "Creative briefs save time", "positive", 0.15,
        [
            "The brief feature saves our strategist about {hours} hours a week. It turns winning patterns into something designers can use.",
            "We use the auto-generated briefs every Monday. They are a great starting point and save us {hours} hours a week.",
            "Briefs used to take half a day. Now we start from Cutsight's draft and finish in under an hour.",
            "Our editors like the briefs because they point to real examples from our own top ads.",
            "The briefs are the feature I'd miss most. They connect the data to what we actually make next.",
            "Creative briefs have cut our prep time by roughly {hours} hours a week.",
        ],
        ["Briefs save us hours", "Love the brief feature", "From data to brief", "Big time saver"],
        plans={"Starter": 0.0, "Growth": 0.7, "Scale": 0.3},
    ),
    Theme(
        "fatigue_alerts_useful", "Fatigue alerts catch tired ads early", "positive", 0.10,
        [
            "Fatigue alerts caught two of our best ads dropping before we noticed in Ads Manager.",
            "The fatigue alerts in Slack are really useful. We refresh creatives before performance falls off.",
            "We used to find tired ads a week too late. The fatigue alerts fixed that.",
            "Fatigue alerts are simple but they save us money every month.",
            "I check the fatigue alerts every morning. They tell me which ads to replace first.",
        ],
        ["Fatigue alerts work", "Catches tired ads early", "Saves us wasted spend", "Great alerts"],
        plans={"Starter": 0.0, "Growth": 0.7, "Scale": 0.3},
    ),
    Theme(
        "static_tagging_weak", "Static ad tagging is weaker than video", "negative", 0.07,
        [
            "Video tagging is great, but static ads get very basic tags. We run a lot of statics so this matters to us.",
            "Static images are often tagged with only colour and format, which isn't enough to learn anything.",
            "Tagging for static ads feels like an afterthought compared to video.",
            "We'd like better tags for statics, like offer type and layout. Right now they're too generic.",
            "Carousel and static ads don't get the same detail as video. Hope this improves.",
        ],
        ["Statics need work", "Good for video, weak for statics", "Static tagging is basic"],
    ),
    Theme(
        "csm_support_praise", "Customer success team is helpful", "positive", 0.08,
        [
            "Our CSM is excellent. She set up a custom report for our board meeting within a day.",
            "Support is fast and they actually understand creative work, not just the software.",
            "The customer success team ran a workshop for our designers that made adoption much easier.",
            "Whenever we've had a question, the support team answered the same day.",
            "Our account manager checks in every month with ideas from our own data. Very helpful.",
        ],
        ["Great support team", "Excellent CSM", "Helpful people", "Support that gets creative"],
        plans={"Starter": 0.1, "Growth": 0.4, "Scale": 0.5},
    ),
]

OPENERS = [
    "We've used Cutsight for about {months} months.",
    "Our team of {team} switched to Cutsight earlier this year.",
    "I run paid social for {segment_phrase}.",
    "We manage around {ads} new ads a month across Meta and TikTok.",
    "",
    "",
    "",
]
CLOSERS = {
    "positive": ["Overall we're happy and plan to renew.", "Would recommend.", "Easy decision to renew.", "", "", ""],
    "negative": ["Still on the fence about renewing.", "Hope this gets fixed soon.", "Not a deal breaker, but frustrating.", "", "", ""],
    "mixed": ["Would recommend with that caveat.", "Good overall, with room to improve.", "Mostly positive.", "", "", ""],
}
# General comments with no planted theme: realistic noise the agent should not over-read.
GENERAL = [
    "It's easy to use day to day.", "The interface is clean.", "Good value for what we use it for.",
    "It does what it says.", "We use it in our weekly creative review.", "Our team checks it most days.",
    "It fits into our workflow without much fuss.", "Reports are easy to share with the wider team.",
    "We mostly use it for Meta campaigns.", "It took a little while to learn, but now it's part of our routine.",
]
GENERAL_TITLES = ["Solid tool", "Does the job", "Useful", "Good product", "Part of our routine", "Recommended"]
N_TWO_THEME = 70
# Pairs that don't make sense together (plan conflicts).
FORBIDDEN_PAIRS = {
    frozenset({"starter_pricing_confusion", "briefs_save_time"}),
    frozenset({"starter_pricing_confusion", "fatigue_alerts_useful"}),
    frozenset({"starter_pricing_confusion", "tiktok_tagging_accuracy"}),
}

# Edge cases the agent should handle sensibly.
NON_ENGLISH = [
    ("de", "Gute Plattform", "Die Element-Reports sind sehr hilfreich, aber das Onboarding hat bei uns fast vier Wochen gedauert.", ["element_reports_love", "onboarding_slow"], 4),
    ("de", "Preise unklar", "Uns war nicht klar, dass TikTok im Starter-Plan nicht enthalten ist. Das sollte deutlicher sein.", ["starter_pricing_confusion"], 2),
    ("fi", "Hyvä työkalu", "Väsymishälytykset ovat tosi hyödyllisiä, huomaamme heikkenevät mainokset ajoissa.", ["fatigue_alerts_useful"], 5),
    ("fi", "Hidas käyttöönotto", "Käyttöönotto kesti kolme viikkoa, koska mainosten nimeäminen piti siivota ensin.", ["onboarding_slow"], 3),
    ("sv", "Bra stöd", "Vår kundansvarige är fantastisk och hjälper oss varje månad.", ["csm_support_praise"], 5),
    ("de", "TikTok-Tags", "Seit dem letzten Update sind viele TikTok-Tags falsch.", ["tiktok_tagging_accuracy"], 2),
    ("fi", "Selkeät raportit", "Näemme vihdoin, mitkä mainoksen osat toimivat.", ["element_reports_love"], 5),
    ("sv", "Prisnivå", "Steget från Starter till Growth är för stort för ett litet team.", ["starter_pricing_confusion"], 3),
]
SHORT_NO_THEME = [
    ("Good tool", "Good tool.", 4), ("Fine", "Does the job.", 3), ("Nice", "Nice product, easy to use.", 4),
    ("OK", "It's ok.", 3), ("Useful", "Useful for our team.", 4), ("Solid", "Solid, no complaints.", 5),
    ("Meh", "Not sure yet.", 3), ("Works", "Works as expected.", 4), ("Decent", "Decent value.", 4),
    ("Good", "Pretty good overall.", 4), ("Helpful", "Helpful.", 5), ("Okay", "Okay so far.", 3),
]
RATING_MISMATCH = [
    ("Love it!!", "Five stars because I love the element reports, but honestly onboarding was a nightmare and took six weeks.", ["element_reports_love", "onboarding_slow"], 5),
    ("Great", "Great product. Shame the TikTok tags have been wrong for weeks now.", ["tiktok_tagging_accuracy"], 5),
    ("Disappointed", "One star, but only because Starter doesn't include TikTok and Growth is out of our budget. The element reports themselves are brilliant.", ["element_reports_love", "starter_pricing_confusion"], 1),
]
SWITCHED = [
    ("Better than our old tool", "We switched from our previous creative analytics tool because it only showed which ad won, not why. The element reports fixed that.", ["element_reports_love"], 5),
    ("Switched this spring", "Moved over from another platform. Setup was slower than expected but the fatigue alerts are much better.", ["onboarding_slow", "fatigue_alerts_useful"], 4),
    ("Worth switching", "Our old tool was cheaper, but the briefs here save our strategist hours every week.", ["briefs_save_time"], 5),
    ("Not sure it was worth it", "We switched from a cheaper tool. Statics are tagged worse here than in our old setup.", ["static_tagging_weak"], 2),
    ("Happy with the move", "The support team made switching from our old platform painless.", ["csm_support_praise"], 5),
    ("Mixed feelings", "Switched for TikTok coverage, but the TikTok tags have been unreliable since September.", ["tiktok_tagging_accuracy"], 3),
]
N_DUPLICATES = 2


def weighted(rng: random.Random, weights: dict[str, float]) -> str:
    keys = [k for k, w in weights.items() if w > 0]
    return rng.choices(keys, weights=[weights[k] for k in keys])[0]


def random_date(rng: random.Random, start: date = START, end: date = END) -> date:
    return start + timedelta(days=rng.randint(0, (end - start).days))


def fill(text: str, rng: random.Random, segment: str, plan: str) -> str:
    return text.format(
        weeks=rng.choices(list(ONBOARDING_WEEKS), weights=list(ONBOARDING_WEEKS.values()))[0],
        hours=rng.choice([3, 4, 5, 6]),
        months=rng.choice([3, 4, 6, 8, 10, 12]),
        team=rng.choice(TEAM_SIZES[plan]),
        ads=rng.choice([40, 60, 80, 120, 200]),
        segment_phrase=SEGMENT_PHRASE[segment],
    )


def tiktok_complaint_date(rng: random.Random) -> date:
    """Most complaints fall between the update and the fix; a small tail arrives in the days after."""
    if rng.random() < TIKTOK_TAIL_SHARE:
        return random_date(rng, TIKTOK_FIX + timedelta(days=1), TIKTOK_FIX + timedelta(days=TIKTOK_TAIL_DAYS))
    return random_date(rng, TAGGING_UPDATE, TIKTOK_FIX)


def plan_for(themes: list[str], by_key: dict[str, "Theme"], rng: random.Random) -> str:
    weights = PLANS.copy()
    for k in themes:
        if by_key[k].plans:
            weights = {p: weights[p] * by_key[k].plans[p] for p in PLANS}
    assert sum(weights.values()) > 0, f"no plan fits themes {themes}"
    return weighted(rng, weights)


def rating_for(sentiments: list[str], rng: random.Random) -> int:
    pos, neg = sentiments.count("positive"), sentiments.count("negative")
    if pos and not neg:
        return rng.choices([5, 4, 3], weights=[0.6, 0.35, 0.05])[0]
    if neg and not pos:
        return rng.choices([1, 2, 3, 4], weights=[0.15, 0.4, 0.35, 0.1])[0]
    return rng.choices([2, 3, 4, 5], weights=[0.1, 0.4, 0.4, 0.1])[0]


def main() -> None:
    rng = random.Random(SEED)
    by_key = {t.key: t for t in THEMES}
    rows: list[dict] = []
    keys: list[dict] = []

    def add(row: dict, themes: list[str], edge: str = "") -> None:
        row["review_id"] = f"R{len(rows) + 1:04d}"
        rows.append(row)
        keys.append({"review_id": row["review_id"], "themes": "|".join(themes), "edge_case": edge})

    def base(plan: str | None = None, when: date | None = None) -> dict:
        plan = plan or weighted(rng, PLANS)
        return {
            "date": (when or random_date(rng)).isoformat(),
            "source": weighted(rng, SOURCES),
            "plan": plan,
            "segment": rng.choice(SEGMENTS),
            "reviewer_role": rng.choice(ROLES),
            "language": "en",
        }

    # 1. Edge cases first, so their counts are exact.
    for lang, title, text, themes, rating in NON_ENGLISH:
        r = base(plan=plan_for(themes, by_key, rng), when=tiktok_complaint_date(rng) if "tiktok_tagging_accuracy" in themes else None)
        r.update(language=lang, rating=rating, title=title, text=text)
        add(r, themes, "non_english")
    for title, text, rating in SHORT_NO_THEME:
        r = base()
        r.update(rating=rating, title=title, text=text)
        add(r, [], "short_no_theme")
    for title, text, themes, rating in RATING_MISMATCH:
        r = base(plan=plan_for(themes, by_key, rng), when=tiktok_complaint_date(rng) if "tiktok_tagging_accuracy" in themes else None)
        r.update(rating=rating, title=title, text=text)
        add(r, themes, "rating_mismatch")
    for title, text, themes, rating in SWITCHED:
        r = base(plan=plan_for(themes, by_key, rng), when=tiktok_complaint_date(rng) if "tiktok_tagging_accuracy" in themes else None)
        r.update(rating=rating, title=title, text=text)
        add(r, themes, "switched_from_competitor")

    # 2. Theme assignments for the remaining reviews, with exact target counts.
    n_regular = N_REVIEWS - len(rows) - N_DUPLICATES
    already = Counter(t for k in keys for t in k["themes"].split("|") if t)
    tokens = [t.key for t in THEMES for _ in range(max(round(t.share * N_REVIEWS) - already[t.key], 0))]
    rng.shuffle(tokens)
    n_theme_reviews = len(tokens) - N_TWO_THEME
    assert 0 < n_theme_reviews <= n_regular, "shares too high for the number of reviews"
    slots: list[list[str]] = [[tok] for tok in tokens[:n_theme_reviews]]
    for tok in tokens[n_theme_reviews:]:
        options = [s_ for s_ in slots if len(s_) == 1 and s_[0] != tok and frozenset({s_[0], tok}) not in FORBIDDEN_PAIRS]
        rng.choice(options).append(tok)
    slots += [[] for _ in range(n_regular - n_theme_reviews)]  # general reviews, no planted theme
    rng.shuffle(slots)
    seen_texts = {r["text"] for r in rows}

    for themes in slots:
        plan = plan_for(themes, by_key, rng)
        when = None
        tiktok_before = False
        if "tiktok_tagging_accuracy" in themes:
            before = rng.random() < by_key["tiktok_tagging_accuracy"].extra["before_share"]
            when = random_date(rng, START, TAGGING_UPDATE - timedelta(days=1)) if before else tiktok_complaint_date(rng)
            tiktok_before = before
        r = base(plan=plan, when=when)
        sentiments = [by_key[k].sentiment for k in themes]
        tone = "mixed" if len(set(sentiments)) > 1 else (sentiments[0] if sentiments else "positive")
        for _attempt in range(50):
            opener = fill(rng.choice(OPENERS), rng, r["segment"], r["plan"])
            if r["plan"] == "Starter":
                opener = opener.replace("across Meta and TikTok", "on Meta")
            parts = [opener]
            if themes:
                for k in themes:
                    bank = by_key[k].sentences
                    if k == "tiktok_tagging_accuracy" and tiktok_before:
                        bank = by_key[k].extra["before_sentences"]
                    parts.append(fill(rng.choice(bank), rng, r["segment"], r["plan"]))
            else:
                parts += rng.sample(GENERAL, k=rng.choice([1, 2]))
            parts.append(rng.choice(CLOSERS[tone]))
            text = " ".join(p for p in parts if p)
            if text not in seen_texts:
                break
        seen_texts.add(text)
        r["text"] = text
        r["title"] = rng.choice(by_key[themes[0]].titles) if themes else rng.choice(GENERAL_TITLES)
        r["rating"] = rating_for(sentiments, rng) if themes else rng.choices([3, 4, 5], weights=[0.2, 0.5, 0.3])[0]
        add(r, themes)

    # 3. Exact duplicates (same text submitted twice), a later date.
    for _ in range(N_DUPLICATES):
        src = rng.choice([i for i, k in enumerate(keys) if not k["edge_case"]])
        dup = {**rows[src], "date": (date.fromisoformat(rows[src]["date"]) + timedelta(days=1)).isoformat()}
        dup.pop("review_id")
        add(dup, keys[src]["themes"].split("|"), f"duplicate_of_{rows[src]['review_id']}")

    # Shuffle order, then renumber so IDs don't reveal how a review was made.
    order = list(range(len(rows)))
    rng.shuffle(order)
    rows = [rows[i] for i in order]
    keys = [keys[i] for i in order]
    id_map = {r["review_id"]: f"R{n + 1:04d}" for n, r in enumerate(rows)}
    for r, k in zip(rows, keys):
        r["review_id"] = k["review_id"] = id_map[r["review_id"]]
        if k["edge_case"].startswith("duplicate_of_"):
            k["edge_case"] = "duplicate_of_" + id_map[k["edge_case"].removeprefix("duplicate_of_")]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    KEY_DIR.mkdir(parents=True, exist_ok=True)
    cols = ["review_id", "date", "source", "plan", "segment", "reviewer_role", "language", "rating", "title", "text"]
    with open(OUT_DIR / "reviews.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["review_id"]))
    with open(KEY_DIR / "answer_key.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["review_id", "themes", "edge_case"])
        w.writeheader()
        w.writerows(sorted(keys, key=lambda k: k["review_id"]))

    # Summary computed from the answer key. Duplicates are counted once.
    pairs = [(r, k) for r, k in zip(rows, keys) if not k["edge_case"].startswith("duplicate_of_")]
    u_rows = [r for r, _ in pairs]
    u_keys = [k for _, k in pairs]
    theme_counts = Counter(t for k in u_keys for t in k["themes"].split("|") if t)
    tiktok_dates = [date.fromisoformat(r["date"]) for r, k in pairs if "tiktok_tagging_accuracy" in k["themes"]]
    summary = {
        "seed": SEED,
        "n_rows_in_file": len(rows),
        "n_unique_reviews": len(u_rows),
        "note": "All counts below are on unique reviews (exact duplicates counted once).",
        "date_range": [START.isoformat(), END.isoformat()],
        "themes": {
            t.key: {
                "label": t.label,
                "sentiment": t.sentiment,
                "count": theme_counts[t.key],
                "share": round(theme_counts[t.key] / len(u_rows), 3),
            }
            for t in THEMES
        },
        "tiktok_tagging_accuracy_before_after_update": {
            "update_date": TAGGING_UPDATE.isoformat(),
            "before": sum(d < TAGGING_UPDATE for d in tiktok_dates),
            "after": sum(d >= TAGGING_UPDATE for d in tiktok_dates),
            "fix_date": TIKTOK_FIX.isoformat(),
            "after_fix": sum(d > TIKTOK_FIX for d in tiktok_dates),
        },
        "monthly_mentions": {
            t.key: dict(sorted(Counter(r["date"][:7] for r, k in pairs if t.key in k["themes"].split("|")).items()))
            for t in THEMES
        },
        "plans_per_theme": {
            t.key: dict(Counter(r["plan"] for r, k in pairs if t.key in k["themes"].split("|")))
            for t in THEMES
        },
        "edge_cases": dict(Counter(
            "duplicate" if k["edge_case"].startswith("duplicate_of_") else k["edge_case"]
            for k in keys if k["edge_case"])),
        "reviews_with_two_or_more_themes": sum(len([t for t in k["themes"].split("|") if t]) >= 2 for k in u_keys),
        "reviews_with_no_planted_theme": sum(not k["themes"] for k in u_keys),
        "rating_distribution": dict(sorted(Counter(int(r["rating"]) for r in u_rows).items())),
        "plan_distribution": dict(Counter(r["plan"] for r in u_rows)),
    }
    (KEY_DIR / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
