"""Answer keys for reviews and transcripts agree with the data they describe."""

from __future__ import annotations

import re
from collections import Counter

from conftest import ROOT, read_csv, read_json

reviews = read_csv("data/reviews/reviews.csv")
review_key = read_csv("evals/answer_keys/reviews/answer_key.csv")
review_summary = read_json("evals/answer_keys/reviews/summary.json")
call_key = read_csv("evals/answer_keys/transcripts/answer_key.csv")
call_files = sorted((ROOT / "data/transcripts").glob("call_*.md"))


def themes(row: dict[str, str], column: str = "themes") -> list[str]:
    return [t for t in row.get(column, "").split("|") if t]


def unique_review_ids() -> set[str]:
    return {k["review_id"] for k in review_key if not k["edge_case"].startswith("duplicate_of_")}


def test_review_answer_key_has_exactly_the_review_ids_in_the_data() -> None:
    ids = [r["review_id"] for r in reviews]
    assert len(ids) == len(set(ids))
    assert sorted(k["review_id"] for k in review_key) == sorted(ids)


def test_review_duplicates_point_to_a_review_with_the_same_text() -> None:
    text = {r["review_id"]: r["text"] for r in reviews}
    duplicates = [k for k in review_key if k["edge_case"].startswith("duplicate_of_")]
    assert duplicates
    for k in duplicates:
        assert text[k["review_id"]] == text[k["edge_case"].removeprefix("duplicate_of_")]


def test_review_summary_counts_match_the_answer_key_and_data() -> None:
    keep = unique_review_ids()
    by_id = {r["review_id"]: r for r in reviews}
    counts = Counter(t for k in review_key if k["review_id"] in keep for t in themes(k))
    assert review_summary["n_rows_in_file"] == len(reviews)
    assert review_summary["n_unique_reviews"] == len(keep)
    assert {t: v["count"] for t, v in review_summary["themes"].items()} == {t: counts[t] for t in review_summary["themes"]}
    edge = Counter("duplicate" if k["edge_case"].startswith("duplicate_of_") else k["edge_case"] for k in review_key if k["edge_case"])
    assert review_summary["edge_cases"] == dict(edge)
    assert review_summary["plan_distribution"] == dict(Counter(by_id[i]["plan"] for i in keep))
    ratings = Counter(int(by_id[i]["rating"]) for i in keep)
    assert {int(k): v for k, v in review_summary["rating_distribution"].items()} == dict(ratings)
    assert review_summary["reviews_with_no_planted_theme"] == sum(not themes(k) for k in review_key if k["review_id"] in keep)


def test_review_answer_key_uses_only_theme_names_from_the_summary() -> None:
    known = set(review_summary["themes"])
    assert {t for k in review_key for t in themes(k)} <= known


def test_transcript_answer_key_has_one_row_for_every_call_file() -> None:
    ids = [re.search(r"^call_id: (\S+)$", f.read_text(encoding="utf-8"), re.M).group(1) for f in call_files]
    assert sorted(k["call_id"] for k in call_key) == sorted(ids)


def test_transcript_answer_key_dates_and_accounts_match_each_call() -> None:
    headers = {}
    for f in call_files:
        text = f.read_text(encoding="utf-8")
        field = lambda name: re.search(rf"^{name}: (.+)$", text, re.M).group(1)  # noqa: E731
        headers[field("call_id")] = (field("date"), field("account"))
    for k in call_key:
        assert headers[k["call_id"]] == (k["date"], k["account"]), k["call_id"]


def test_transcript_answer_key_uses_only_review_themes_and_no_theme_twice() -> None:
    known = set(review_summary["themes"])
    for k in call_key:
        required, optional = set(themes(k)), set(themes(k, "optional_themes"))
        assert required | optional <= known, k["call_id"]
        assert not required & optional, k["call_id"]
