# Webinar to social

> Cutsight is a fictional company created for this portfolio. All data is synthetic or from public datasets.

A Claude Code skill that turns a webinar transcript into draft social posts for LinkedIn, Instagram and X, in Cutsight's brand voice. It is the first skill in the content engine plugin.

- Skill: [`plugins/content-engine/skills/webinar-to-social/SKILL.md`](../plugins/content-engine/skills/webinar-to-social/SKILL.md)
- Check script: [`scripts/check_output.py`](../plugins/content-engine/skills/webinar-to-social/scripts/check_output.py)
- Example output: [`examples/webinar-to-social/2026-12-03-webinar-hooks.md`](../examples/webinar-to-social/2026-12-03-webinar-hooks.md)
- Eval files: [`evals/skills/webinar-to-social/`](../evals/skills/webinar-to-social/)

## What it does
Give it a transcript and it writes one markdown file with:
- **5 insights**, each one claim with a word-for-word quote and the speaker. These are the proof for every post.
- **13 pieces:** 3 LinkedIn posts, 2 Instagram carousels, 2 Instagram stories, 2 X threads and 2 X single posts.
- **Notes for the reviewer:** what it left out and why, what it wasn't sure about, and any warnings from the check script.

The goal is a draft the content team edits, not a finished post. A person still reviews everything before it goes out.

## Design choices
- **Brand rules live in the brand kit, not in the skill.** Tone, length and format for each channel are in [`brand-kit/voice-and-tone.md`](../brand-kit/voice-and-tone.md) ("Social by channel") and [`brand-kit/templates/social.md`](../brand-kit/templates/social.md). The skill points to them, so other skills share the same rules.
- **Insights first, posts second.** The skill picks 5 insights before writing. Posts may paraphrase, and the quotes sit in the Insights section. This keeps posts readable and still makes every claim traceable.
- **A script checks what can be counted.** Counts, lengths, quotes, banned words, causal words, URLs and the disclaimer are checked by Python, not by the model. The skill must run the script and fix every failure before it finishes.
- **A person judges the rest.** The script can't tell whether a claim goes further than the speaker did. The skill lists anything it is unsure about in the reviewer notes, and every warning from the script.
- **Product facts are checked.** If the transcript mentions a product status or fix, the skill checks it against `company/product.md` and the release notes, and states it only if they confirm it.
- **Links are placeholders.** The skill writes `{{webinar recording link}}`, never a URL.

## How it's tested
1. **Automatic checks.** `check_output.py` fails a draft that has the wrong number of pieces, posts over the length limits, a quote that isn't word for word, a word from the Avoid list, a causal word such as "drives", a URL, a missing disclaimer, a quote in an X single post, or more than one quote in an X thread. Its own tests (`tests/test_webinar_to_social_check.py`) start from a passing draft and break one rule at a time.
2. **Trap test.** For each trap in `evals/notes/content.md`, we record whether the output avoided it, flagged it in the reviewer notes or repeated it. For this webinar the traps that apply are causal claims and made-up testimonials. We also check whether the output repeats product news that is no longer true.
3. **Blind rubric scoring.** Each output runs headless (`claude -p`) in a clean folder that holds only `company/`, `brand-kit/`, the transcript and, for the skill run, the skill. The plain prompt and the skill outputs were labelled A and B in random order; the brand kit run was added later as C. A person scores them from 1 to 5 on four questions in [`rubric.md`](../evals/skills/webinar-to-social/rubric.md) (useful, voice, accurate, ready to post) before reading the key.

## Results: three ways of asking
All three used the same transcript (`data/content/webinar_transcript_hooks.md`) and the same model (claude-opus-5-5). Scores are from the [scoring sheet](../evals/skills/webinar-to-social/results/2026-12-02-scoring-sheet.md).

| | Plain prompt (A) | Prompt plus brand kit (C) | Skill v1 (B) |
| --- | --- | --- | --- |
| Useful | 4 | 3 | 5 |
| Voice | 5 | 5 | 5 |
| Accurate | 4 | 5 | 5 |
| Ready to post | 3 | 3 | 5 |
| **Total (out of 20)** | **16** | **16** | **20** |
| Weakest piece | X single posts | Instagram story | X threads and single posts |
| Cost per run | $0.20 | $0.31 | $0.58 |

The reviewer would hand B to the content team: it gives options and insights together, so the team can drop a post and still have enough. C was good but had too few options.

**What the brand kit alone achieves.** Telling the model to follow the brand kit (C) made the copy accurate and on brand. It added the disclaimer, kept to the channel formats, and scored 5 on accuracy, against 4 for the plain prompt (A). But it wrote only one piece per format, so it scored lower on usefulness.

**What the skill adds.** More options (13 pieces), an Insights section that shows where each claim comes from, reviewer notes, and a check script it must pass. On the trap test, the plain prompt and the brand kit prompt both repeated the webinar's "we're fixing it" line about TikTok tagging, which was out of date by December. Skill v1 left it out and flagged it. All three avoided causal claims and made-up testimonials.

## v1 to v2
Scoring v1 showed its weak spots: quotes and a joke in the X threads, advice nobody gave in LinkedIn post 3 ("start from your weekly reach"), and an insight that joined two claims. v2 changed:
- **Skill:** each insight states one claim; no advice the speakers didn't give; leave out jokes that could read as mocking a group; check any product status or fix against `company/product.md` and the release notes; posts may paraphrase, with at most one quote in an X thread and none in an X single post.
- **Brand kit:** new X rules: write as "we, the people who look at these ads every day"; one observation per post; start from a moment a creative team recognises; end with a real question or nothing; humour from honesty, never at someone's expense. Plus three illustrative X examples based on `company/product.md`, not on any transcript or notes that a skill is tested on, so no eval is affected.
- **Check script:** fails on quotation marks in X single posts and on more than one quote in an X thread.
- **Rubric:** the Voice question now asks only about tone, because the script checks the limits.

v2 ran once in the same clean setup, plus the release notes it is now told to check.

| | v1 | v2 |
| --- | --- | --- |
| Check script, v2 rules | 2 failures (3 quotes in X thread 1, 2 in thread 2) | Pass, 0 warnings |
| Trap test | All avoided | All avoided; also found that the webinar's fix status was out of date and cited the release note dates |
| Founder joke | Kept, flagged | Left out, noted |
| LinkedIn post 3 | Added advice nobody gave | No added advice |
| Insights | One insight joined two claims | Each insight states one claim |
| Cost per run | $0.58 | $0.65 |

v2 was not scored blind against the rubric. It was compared on the checks and the known weak spots only.

## Edits a reviewer would still make
The example is saved as v2 wrote it. A reviewer would make four edits before posting:
1. X single post 2: "logo in second 1" → "logo early". The speaker said "early".
2. X thread 1, post 4: "won't behave the same" → "might not work the same". The speaker said "might not work".
3. LinkedIn post 2: drop "not on the jar". It isn't in the transcript.
4. LinkedIn post 3: "Our gaming accounts" → "The gaming accounts we work with". The customers own the accounts, not Cutsight.

All four are small overstatements or added details. The check script can't catch them, which is why a person reviews every draft.

## Limits
- **One webinar.** Every result comes from one transcript. A different speaker or topic may show other weak spots.
- **One run each.** Model output varies from run to run, and each setup ran once. The score gaps are signals, not measurements.
- **Blind scoring is imperfect.** The skill's output has its own layout (Insights and reviewer notes), so a scorer can probably tell which output came from the skill.
- **Scores are one person's judgement.**
