"""The webinar-to-social check script passes a good draft and catches each kind of mistake."""

from __future__ import annotations

import importlib.util
import subprocess
import sys

import pytest

from conftest import ROOT

SCRIPT = ROOT / "plugins/content-engine/skills/webinar-to-social/scripts/check_output.py"
FIXTURES = ROOT / "tests/fixtures/webinar_to_social"
spec = importlib.util.spec_from_file_location("check_output", SCRIPT)
check_output = importlib.util.module_from_spec(spec)
sys.modules["check_output"] = check_output  # dataclasses need the module registered
spec.loader.exec_module(check_output)

TRANSCRIPT = (FIXTURES / "transcript.md").read_text(encoding="utf-8")
GOOD = (FIXTURES / "passing_draft.md").read_text(encoding="utf-8")
VOICE = (ROOT / "brand-kit/voice-and-tone.md").read_text(encoding="utf-8")
DISCLAIMER = "Cutsight is a fictional company created for this portfolio."
LONG_X = "1/ " + "We kept testing and kept seeing the same thing across accounts. " * 5


def replace_once(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, f"sample text not found exactly once: {old!r}"
    return text.replace(old, new)


def drop_piece(text: str, heading: str) -> str:
    start = text.index(f"### {heading}\n")
    end = text.index("\n#", start + 1)
    return text[:start] + text[end + 1:]


def test_good_draft_passes_with_no_warnings() -> None:
    report = check_output.check(GOOD, TRANSCRIPT, VOICE)
    assert report.failures == [] and report.warnings == []


# each bad draft: (name, how to make it from the good draft, words the failure message must contain)
BAD_DRAFTS = [
    ("missing LinkedIn post", lambda d: drop_piece(d, "LinkedIn post 3"), "LinkedIn post: found 2, expected 3"),
    ("extra X single post", lambda d: d.replace("## Notes for the reviewer", f"### X single post 3\nOne more. What do you think?\n{DISCLAIMER}\n\n## Notes for the reviewer"), "X single post: found 3, expected 2"),
    ("missing reviewer notes", lambda d: d.split("## Notes for the reviewer")[0], "Missing section: '## Notes for the reviewer'"),
    ("only 4 insights", lambda d: replace_once(d, '5. Design for sound off. "About 70% of views in our sample started with sound off." (Tomas Berg)\n', ""), "Insights: found 4, expected 5"),
    ("X post too long", lambda d: replace_once(d, "3/ So test both, and give each version at least 5 days before you call it.", LONG_X.replace("1/", "3/")), "X thread 1, post 3"),
    ("X single post too long", lambda d: replace_once(d, "We design for that now.", "We design for that now. " * 12), "X single post 2:"),
    ("LinkedIn post too short", lambda d: d.replace(d[d.index("### LinkedIn post 3\n") + 20:d.index("*Cutsight", d.index("### LinkedIn post 3"))], "3 hooks per concept.\n\n"), "LinkedIn post 3: 4 words"),
    ("carousel with 2 slides", lambda d: replace_once(replace_once(d, "**Slide 3:** Static images last longer: around 3 weeks.\n", ""), "**Slide 4:** Plan new versions before day 9, not after.\n", ""), "Instagram carousel 1: 2 slides"),
    ("caption too long", lambda d: replace_once(d, "Save this for your next brief.\n\n#creativestrategy", "Save this for your next brief. " + "Plan ahead and keep testing new hooks. " * 18 + "\n\n#creativestrategy"), "Instagram carousel 1: caption is"),
    ("story frame too long", lambda d: replace_once(d, "**Frame 2:** So design every ad for sound off.", "**Frame 2:** So design every single ad you make for sound off from the first frame."), "Instagram story 1, frame 2"),
    ("invented quote", lambda d: replace_once(d, '"plan new versions before day 9, not after."', '"always plan new versions before day 9."'), 'Quote not found word for word in the transcript: "always plan new versions before day 9."'),
    ("reworded quote", lambda d: replace_once(d, '"Three hooks per concept is a good rule of thumb," said', '"Three hooks per idea is a good rule of thumb," said'), "Quote not found"),
    ("avoid-list word", lambda d: replace_once(d, "This is a simple rule for creative testing.", "This is a game-changer for creative testing."), "Avoid-list word or phrase: 'game-changer'"),
    ("channel avoid phrase", lambda d: replace_once(d, "Your UGC isn't broken", "Swipe to learn more. Your UGC isn't broken"), "Avoid-list word or phrase: 'Swipe to learn more'"),
    ("causal word", lambda d: replace_once(d, "This is a pattern linked to lower costs", "Early captions drive lower costs"), "Causal word: 'drive'"),
    ("URL instead of placeholder", lambda d: replace_once(d, "Full webinar: {{webinar recording link}}", "Full webinar: https://cutsight.example/webinar"), "URL found"),
    ("LinkedIn disclaimer missing", lambda d: replace_once(d, f"How many hooks do you test today?\n\n*{DISCLAIMER}*", "How many hooks do you test today?"), "LinkedIn post 3: disclaimer missing"),
    ("quote in an X single post", lambda d: replace_once(d, "More than 5 and the budget gets too thin to tell them apart.", '"Three hooks per concept is a good rule of thumb."'), "X single post 1: has quotation marks"),
    ("curly quotes in an X single post", lambda d: replace_once(d, "We design for that now.", "We design for “sound off” now."), "X single post 2: has quotation marks"),
    ("two quotes in an X thread", lambda d: replace_once(replace_once(d, "2/ Which means the refresh", '2/ "Most UGC formats start to fatigue after about 9 days." Which means the refresh'), "3/ What's your refresh", '3/ "Static images last longer, around 3 weeks." What\'s your refresh'), "X thread 2: 2 quotes, at most 1"),
    ("thread disclaimer not in last post", lambda d: replace_once(d, f"3/ What's your refresh cycle right now?\n{DISCLAIMER}", f"3/ What's your refresh cycle right now?"), "X thread 2: disclaimer missing in the last post"),
]


@pytest.mark.parametrize("name,make,expected", BAD_DRAFTS, ids=[b[0] for b in BAD_DRAFTS])
def test_bad_draft_fails_with_a_clear_message(name: str, make, expected: str) -> None:
    failures = check_output.check(make(GOOD), TRANSCRIPT, VOICE).failures
    assert any(expected in f for f in failures), failures


@pytest.mark.parametrize("word", ["drives", "drove", "driving", "causes", "caused", "boosts", "boosted"])
def test_drive_cause_and_boost_forms_fail(word: str) -> None:
    report = check_output.check(replace_once(GOOD, "This is a pattern linked to lower costs", f"Early captions {word} lower costs"), TRANSCRIPT, VOICE)
    assert f"Causal word: '{word}'. Use 'linked to' instead." in report.failures


# ---------- warnings: listed for a person to judge, they don't fail the check ----------

WARNING_DRAFTS = [
    ("increase", lambda d: replace_once(d, "Static images last longer, around 3 weeks.", "Static images last longer, around 3 weeks, so increase their share."), "'increase' may read as a causal claim"),
    ("increased", lambda d: replace_once(d, "This is a simple rule for creative testing.", "Our test budgets increased this year."), "'increased' may read as a causal claim"),
    ("journey", lambda d: replace_once(d, "Your UGC isn't broken", "Map the customer journey. Your UGC isn't broken"), "'journey' is on the Avoid list unless it means a real customer journey"),
    ("not caused by", lambda d: replace_once(d, "This is a pattern linked to lower costs, not a rule.", "This is a pattern linked to lower costs, not caused by them."), "Denial with a causal word: 'lower costs, not caused'"),
    ("not proven to cause", lambda d: replace_once(d, "This is a pattern linked to lower costs, not a rule.", "Captions are linked to lower costs, not proven to cause them."), "Denial with a causal word: 'not proven to cause'"),
    ("doesn't drive", lambda d: replace_once(d, "This is a pattern linked to lower costs, not a rule.", "A caption alone doesn't drive lower costs."), "Denial with a causal word: 'caption alone doesn't drive'"),
]


def test_a_not_further_back_in_the_sentence_is_not_a_denial() -> None:
    draft = replace_once(GOOD, "This is a pattern linked to lower costs, not a rule.", "Not everyone knows this, but captions drive lower costs.")
    report = check_output.check(draft, TRANSCRIPT, VOICE)
    assert "Causal word: 'drive'. Use 'linked to' instead." in report.failures and report.warnings == []


@pytest.mark.parametrize("name,make,expected", WARNING_DRAFTS, ids=[w[0] for w in WARNING_DRAFTS])
def test_word_gives_a_warning_not_a_failure(name: str, make, expected: str) -> None:
    report = check_output.check(make(GOOD), TRANSCRIPT, VOICE)
    assert report.failures == []
    assert len(report.warnings) == 1 and expected in report.warnings[0], report.warnings


def test_only_journey_is_a_warning_on_the_avoid_list() -> None:
    always, by_hand = check_output.avoid_list(VOICE)
    assert by_hand == ["journey"]
    assert "seamless" in always and "excited to share" in always and "Swipe to learn more" in always


def test_quote_check_allows_gaps_trimmed_punctuation_and_a_capital_first_letter() -> None:
    transcript = check_output.plain(TRANSCRIPT)
    assert check_output.quote_in_transcript("Static images last longer, around 3 weeks", transcript)
    assert check_output.quote_in_transcript("most UGC formats start to fatigue", transcript)
    assert check_output.quote_in_transcript("Ads with on-screen captions ... had a 14% lower cost per install", transcript)
    assert not check_output.quote_in_transcript("Ads with captions ... had a 20% lower cost per install", transcript)


def test_quotes_in_the_reviewer_notes_are_not_checked() -> None:
    draft = GOOD.replace("- Nothing contradicted company/product.md.", '- product.md says "TikTok Shop is not supported".')
    assert check_output.check(draft, TRANSCRIPT, VOICE).failures == []


def test_command_line_exit_codes(tmp_path) -> None:
    bad = tmp_path / "bad.md"
    bad.write_text(GOOD.replace("{{webinar recording link}}", "www.example.org"), encoding="utf-8")
    ok = subprocess.run([sys.executable, str(SCRIPT), str(FIXTURES / "passing_draft.md"), str(FIXTURES / "transcript.md")], capture_output=True, text=True, cwd=ROOT)
    fail = subprocess.run([sys.executable, str(SCRIPT), str(bad), str(FIXTURES / "transcript.md")], capture_output=True, text=True, cwd=ROOT)
    assert ok.returncode == 0 and "PASS" in ok.stdout
    assert fail.returncode == 1 and "FAIL: URL found" in fail.stdout


def test_command_line_warnings_alone_exit_0(tmp_path) -> None:
    draft = tmp_path / "warn.md"
    draft.write_text(WARNING_DRAFTS[1][1](GOOD), encoding="utf-8")
    out = subprocess.run([sys.executable, str(SCRIPT), str(draft), str(FIXTURES / "transcript.md")], capture_output=True, text=True, cwd=ROOT)
    assert out.returncode == 0
    assert "WARN: 'increased' may read as a causal claim" in out.stdout and "PASS with 1 warning(s)" in out.stdout


def test_one_quote_in_an_x_thread_is_allowed() -> None:
    draft = replace_once(GOOD, "2/ Which means the refresh", '2/ "Most UGC formats start to fatigue after about 9 days." Which means the refresh')
    assert check_output.check(draft, TRANSCRIPT, VOICE).failures == []
