"""Build a synthetic Slack export for Cutsight, a fictional company.

The messages were written by hand (with Claude) and are stored below. This script
only turns them into the same folder and JSON layout as a real Slack export:

  data/slack/
    users.json
    channels.json
    <channel>/<YYYY-MM-DD>.json

Run:  uv run evals/generators/build_slack_export.py      (or: python3 evals/generators/build_slack_export.py)
"""

from __future__ import annotations

import json
import random
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

SEED = 20261203  # used only to pick who reacts to each message
OUT_DIR = Path(__file__).resolve().parents[2] / "data" / "slack"
TZ = ZoneInfo("Europe/Helsinki")

USERS = {
    "U01MATTI": ("matti.salo", "Matti Salo", "CEO"),
    "U02NINA": ("nina.kallio", "Nina Kallio", "Head of Marketing"),
    "U03JARI": ("jari.makinen", "Jari Mäkinen", "Growth Marketing Manager"),
    "U04EVA": ("eva.brandt", "Eva Brandt", "Web Developer"),
    "U05LENA": ("lena.virtanen", "Lena Virtanen", "Account Executive"),
    "U06OMAR": ("omar.haddad", "Omar Haddad", "Customer Success Manager"),
    "U07SOFIA": ("sofia.lindqvist", "Sofia Lindqvist", "Support Specialist"),
    "U08TOMAS": ("tomas.berg", "Tomas Berg", "Product Manager, Tagging"),
    "U09INES": ("ines.costa", "Ines Costa", "Head of Customer Success"),
    "U10AKSELI": ("akseli.nurmi", "Akseli Nurmi", "Product Manager, Platform"),
}

CHANNELS = {
    "growth": "Funnel, campaigns and weekly numbers",
    "cs-escalations": "Customer issues that need attention from more than one team",
    "product-updates": "What shipped and what is coming",
    "campaign-retros": "What we learned from campaigns and events",
}

# (channel, local time "YYYY-MM-DD HH:MM", user, text, thread_parent_key or None, own_key or None, reactions)
M = [
    # ---------------- October: growth ----------------
    ("campaign-retros", "2026-10-02 10:15", "U02NINA", "Retro for the September conference (9 to 11 Sep). Spend was 18k EUR for the stand and travel. We had 11 demo requests during the three days, against 5 in the same three days the week before. September closed with 55 demo requests, our best month this year.", None, "conf", {"eyes": 3}),
    ("campaign-retros", "2026-10-02 10:22", "U05LENA", "Quality was good too. Most of the conference demos were Growth-sized brands, a few Scale. Two are already in late-stage talks.", "conf", None, {}),
    ("campaign-retros", "2026-10-02 10:31", "U01MATTI", "Good result. Let's not judge it on September alone though. Check again in December how many of those demos closed.", "conf", None, {"+1": 2}),
    ("campaign-retros", "2026-10-02 10:40", "U02NINA", "Agreed. I'll add a December follow-up to the retro doc.", "conf", None, {}),

    ("growth", "2026-10-05 09:05", "U03JARI", "September numbers: 18,428 website visitors, 64 trials, 55 demo requests. Only 7 new customers, but several conference deals are still open. ARR at 5.34M EUR.", None, "sep", {"tada": 4}),
    ("growth", "2026-10-05 09:12", "U02NINA", "Good top of funnel. Visitors were up from 14,555 in August, mostly because people are back from summer. Let's watch how many of those demos close in October.", "sep", None, {}),

    ("growth", "2026-10-19 17:40", "U04EVA", "Website release is live: new cookie consent banner and a refreshed pricing page. Shout if you see anything odd.", None, "release", {"rocket": 2}),

    ("growth", "2026-10-21 09:20", "U03JARI", "Weird one: zero trial signups yesterday. Visitors look normal, 754 on Tuesday. Probably a tracking issue after the release? @Eva can you check the analytics tag?", None, "zero", {"eyes": 2}),
    ("growth", "2026-10-21 09:48", "U04EVA", "Analytics tag is firing fine. I can see page views and clicks on the trial button. Will dig more after lunch.", "zero", None, {}),
    ("growth", "2026-10-21 16:05", "U03JARI", "Still zero today. Demo form is working, we got one demo request this morning.", "zero", None, {}),
    ("growth", "2026-10-22 10:10", "U02NINA", "Third day with no trials. This is not tracking anymore, people are clicking but nothing is coming through. Let's treat it as a bug.", "zero", None, {"+1": 3}),
    ("growth", "2026-10-23 11:32", "U04EVA", "Found it. The new cookie banner blocks the script that submits the trial form until consent is given, and if people close the banner without choosing, the form silently fails. Demo form uses a different script, so it was fine.", "zero", None, {"face_palm": 4}),
    ("growth", "2026-10-23 11:40", "U01MATTI", "Good catch Eva. How fast can we fix it?", "zero", None, {}),
    ("growth", "2026-10-23 11:46", "U04EVA", "Fix is ready, testing now. I want to deploy carefully since it touches consent. Aiming for tomorrow.", "zero", None, {}),
    ("growth", "2026-10-24 19:15", "U04EVA", "Fix deployed. Tested the trial form with the banner closed, accepted and rejected. All three work.", "zero", None, {"white_check_mark": 5}),
    ("growth", "2026-10-26 09:30", "U03JARI", "Trials are back: 1 on Sunday, and the first ones are coming in this morning. We lost five days of trials. On the same days a week earlier we had 7 trials, and the four-week average points to about 10, though the same days ranged from 3 to 18 in recent weeks.", "zero", None, {}),
    ("growth", "2026-10-26 09:45", "U02NINA", "Let's add an alert for three weekdays in a row with zero trials while visitors are normal. A single zero day happens by chance, but three in a row would have flagged this by the 22nd without anyone having to notice.", "zero", None, {"+1": 4}),
    ("growth", "2026-10-26 10:02", "U04EVA", "I'll set up the alert today. Also adding the trial form to our release checklist.", "zero", None, {}),

    ("growth", "2026-11-02 09:10", "U03JARI", "October numbers: 18,515 visitors, 56 trials (down because we lost five days to the form bug), 53 demo requests. 11 new customers, ARR 5.73M EUR.", None, "oct", {"chart_with_upwards_trend": 3}),
    ("growth", "2026-11-02 09:18", "U01MATTI", "Traffic and demos held up, so demand is fine. The trial dip is the bug, not the market. Good that the alert is in place now.", "oct", None, {}),

    # ---------------- November: growth ----------------
    ("growth", "2026-11-10 09:25", "U03JARI", "Heads up: LinkedIn cost per click jumped. It was around 6.50 to 7.20 EUR in late October, about 8.80 last week and about 10 EUR yesterday. LinkedIn only brings a few leads a week, so the cost per click is the clearest signal: we're paying more for the same traffic.", None, "li", {"eyes": 3}),
    ("growth", "2026-11-10 09:40", "U02NINA", "Probably bigger B2B advertisers spending their year-end budgets. Same thing happened last November. What do you suggest?", "li", None, {}),
    ("growth", "2026-11-10 09:52", "U03JARI", "Keep the budget as it is but narrow the targeting on our two weakest campaigns, so we stop competing for the most expensive audiences. Google Search is steady at about 5.00 to 5.40 EUR per click, so no change there.", "li", None, {}),
    ("growth", "2026-11-10 10:05", "U02NINA", "Agreed. Let's review on the 17th.", "li", None, {"+1": 2}),
    ("growth", "2026-11-17 09:15", "U03JARI", "LinkedIn update: cost per click was back to about 6.90 EUR yesterday. Widening the targeting again on the two campaigns.", "li", None, {"white_check_mark": 2}),

    ("growth", "2026-12-01 09:10", "U03JARI", "November close: 17,979 visitors, 69 trials, 39 demo requests. 12 new customers, no churn, ARR 6.23M EUR. Arka's Scale upgrade for four brands landed in November.", None, "nov", {"eyes": 2}),
    ("growth", "2026-12-01 09:21", "U01MATTI", "Good month. Fewer demo requests than October though. And zero churn won't last: Ines, can we review the at-risk accounts next week?", "nov", None, {}),
    ("growth", "2026-12-01 09:32", "U09INES", "Yes. The biggest risk group is Starter customers who need TikTok, like Kotiin. I'll bring the list.", "nov", None, {}),

    # ---------------- cs-escalations ----------------
    ("cs-escalations", "2026-10-14 14:05", "U06OMAR", "Escalation from Pixel Tavern (Scale). Since the 15 Sep tagging update their TikTok tags are wrong on about a third of ads: trending sounds tagged as voiceover, fast-cut gameplay hooks tagged as character intros, missing text overlays. Ravi spot-checked 50 ads and estimates accuracy dropped from 94% in June to about 65%. They nearly changed a launch brief because of wrong tags.", None, "pixel", {"rotating_light": 3}),
    ("cs-escalations", "2026-10-14 14:20", "U08TOMAS", "We've seen similar reports. Audio fix is in testing, should be live within two weeks. Fast cuts and overlays need more work, 4 to 6 weeks.", "pixel", None, {}),
    ("cs-escalations", "2026-10-14 14:31", "U09INES", "TikTok is 40% of their spend and they renew in March. Omar, I approve one month of credit. Please also turn on the high-confidence filter for their TikTok reports.", "pixel", None, {"+1": 2}),
    ("cs-escalations", "2026-10-14 14:40", "U06OMAR", "Done. Tomas's team will re-tag their last month of TikTok ads this week, about 300 ads.", "pixel", None, {}),

    ("cs-escalations", "2026-10-15 11:10", "U07SOFIA", "Third support ticket this week about TikTok tags since the update. All Growth customers. Should I link them to the Pixel Tavern escalation?", None, "tickets", {}),
    ("cs-escalations", "2026-10-15 11:18", "U08TOMAS", "Yes please, same root cause. Tag them 'v4-tiktok' so we can count them.", "tickets", None, {"+1": 1}),

    ("cs-escalations", "2026-10-20 10:00", "U09INES", "Something to watch: weekly active accounts dropped from 77.8% the week of 21 Sep to 74.2% the week after, and stayed around 73.3 to 74% into mid-October. Timing matches the tagging update. My guess is TikTok-heavy customers have stopped logging in because they don't trust the tags.", None, "engagement", {"eyes": 4}),
    ("cs-escalations", "2026-10-20 10:15", "U08TOMAS", "That fits what we're hearing. Let's see if it recovers after the fixes.", "engagement", None, {}),
    ("cs-escalations", "2026-10-28 15:30", "U06OMAR", "Lumo Fit (Growth) raised the same TikTok issues today. Less severe for them, TikTok is about 20% of their spend. They noticed the audio fix already helped. Turned on the confidence filter for them too.", None, None, {}),
    ("cs-escalations", "2026-11-03 09:40", "U09INES", "Weekly active was 73.1% and 74.7% for the last two weeks of October. Still low.", "engagement", None, {}),
    ("cs-escalations", "2026-11-17 09:30", "U09INES", "Good news: weekly active jumped back to 77.9% last week, right after the fast-cut fix shipped on 6 Nov. Looks like the dip was the tagging issue.", "engagement", None, {"tada": 5}),
    ("cs-escalations", "2026-11-17 09:41", "U01MATTI", "Good. Let's write a short postmortem on the v4 tagging update, and make sure the TikTok test set Tomas started is finished before the next model release.", "engagement", None, {"+1": 3}),

    ("cs-escalations", "2026-11-18 16:20", "U05LENA", "Kotiin Home (Starter) is a churn risk. TikTok is now about 60% of their spend and Starter is Meta only. They'd pay 1,000 to 1,200 EUR a month for Meta plus TikTok, but Growth at 2,400 is too much for them. Moved them to monthly billing so they're not locked in. They'll probably leave after January unless we have a smaller TikTok option.", None, "kotiin", {"disappointed": 2}),
    ("cs-escalations", "2026-11-18 16:35", "U09INES", "This is the third Starter customer this quarter with the same story. Akseli, is the Starter vs Growth gap on your list?", "kotiin", None, {}),
    ("cs-escalations", "2026-11-18 16:48", "U10AKSELI", "It is. We're looking at a 'Starter plus TikTok' option for Q1 pricing. No promises yet, but these cases help. Lena, can you put the price range they mentioned in the CRM?", "kotiin", None, {}),
    ("cs-escalations", "2026-11-18 16:55", "U05LENA", "Done.", "kotiin", None, {}),

    # ---------------- product-updates ----------------
    ("product-updates", "2026-10-21 13:00", "U08TOMAS", "TikTok audio tagging fix is live. Trending sounds should no longer be tagged as voiceover. Fast-cut hook and text overlay fixes are still in progress.", None, None, {"white_check_mark": 4}),
    ("product-updates", "2026-11-05 16:10", "U10AKSELI", "Static tagging update is planned for early next year: offer type, price shown, layout (single product, grid, before and after). Looking for 5 customers for early access in January. Freshfold Meals has asked to join.", None, "static", {"eyes": 3}),
    ("product-updates", "2026-11-05 16:22", "U06OMAR", "Nordbloom sent static examples back in July too. I'll ask if they want to join.", "static", None, {}),
    ("product-updates", "2026-11-06 14:45", "U08TOMAS", "Fast-cut and text overlay fixes for TikTok are live, earlier than planned. We re-checked Pixel Tavern's 50 sample ads: hook accuracy is back to 92%.", None, "fastcut", {"tada": 6}),
    ("product-updates", "2026-11-06 14:58", "U06OMAR", "Messaged Ravi at Pixel Tavern and Marco at Lumo Fit. Both are happy.", "fastcut", None, {"heart": 2}),
    ("product-updates", "2026-11-20 11:00", "U10AKSELI", "Brand workspaces are confirmed for Q1: separate spaces per brand with their own users, tag sets and alerts, plus a group view. This came up in two calls this year, with Pixel Tavern in June and Arka in September. Arka will be an early access customer.", None, "brands", {"rocket": 5}),
    ("product-updates", "2026-11-20 11:12", "U05LENA", "This is a big deal for multi-brand groups. Arka signed Scale for all four brands this week, partly because of this.", "brands", None, {"tada": 3}),
    ("product-updates", "2026-11-20 11:20", "U06OMAR", "Pixel Tavern asked for the same thing in June. They mentioned they might bring another label's games onto Cutsight if we had it.", "brands", None, {}),

    # ---------------- campaign-retros: November ----------------
    ("campaign-retros", "2026-11-27 10:00", "U02NINA", "Quick retro on November paid: LinkedIn costs spiked for two weeks (see #growth), we narrowed targeting on the weakest campaigns and costs recovered once the year-end rush ended. Google Search was steady all month. Lesson: plan for higher LinkedIn costs in November next year and shift more budget to search early in the month.", None, None, {"+1": 3}),
]


def ts(local: str) -> str:
    dt = datetime.strptime(local, "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
    return f"{dt.timestamp():.6f}"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    users = [{"id": uid, "name": n, "real_name": rn, "profile": {"title": t, "real_name": rn}, "is_bot": False}
             for uid, (n, rn, t) in USERS.items()]
    (OUT_DIR / "users.json").write_text(json.dumps(users, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    channels = [{"id": f"C{i:02d}", "name": name, "purpose": {"value": purpose}, "members": list(USERS)}
                for i, (name, purpose) in enumerate(CHANNELS.items(), start=1)]
    (OUT_DIR / "channels.json").write_text(json.dumps(channels, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    rng = random.Random(SEED)
    parent_ts: dict[str, str] = {}
    for ch, when, user, text, parent, key, _ in M:
        if key:
            parent_ts[key] = ts(when)
    replies: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for ch, when, user, text, parent, key, _ in M:
        if parent:
            replies[parent].append((user, ts(when)))

    by_file: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for ch, when, user, text, parent, key, reactions in M:
        msg = {"type": "message", "user": user, "text": text, "ts": ts(when)}
        if parent:
            msg["thread_ts"] = parent_ts[parent]
            msg["parent_user_id"] = next(u for c, w, u, t, p, k, r in M if k == parent)
        if key and replies.get(key):
            msg["thread_ts"] = parent_ts[key]
            msg["reply_count"] = len(replies[key])
            msg["reply_users"] = sorted({u for u, _ in replies[key]})
            msg["replies"] = [{"user": u, "ts": t} for u, t in replies[key]]
        if reactions:
            others = [u for u in USERS if u != user]
            msg["reactions"] = [{"name": n, "count": c, "users": sorted(rng.sample(others, c), key=list(USERS).index)}
                                for n, c in reactions.items()]
        by_file[(ch, when[:10])].append(msg)

    for ch in CHANNELS:  # remove old daily files so a moved message leaves nothing behind
        for old in (OUT_DIR / ch).glob("*.json"):
            old.unlink()
    for (ch, day), msgs in by_file.items():
        (OUT_DIR / ch).mkdir(exist_ok=True)
        msgs.sort(key=lambda m: float(m["ts"]))
        (OUT_DIR / ch / f"{day}.json").write_text(json.dumps(msgs, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(M)} messages, {len(by_file)} channel-day files, {len(CHANNELS)} channels, {len(USERS)} users")


if __name__ == "__main__":
    main()
