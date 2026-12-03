---
name: webinar-to-social
description: Turns a webinar transcript into social posts for LinkedIn, Instagram (carousels and stories) and X (threads and single posts). Picks out the insights most useful to Cutsight's customers and writes each post in that channel's brand voice, with every quote traceable to the transcript. Use after a webinar has taken place, when someone asks to repurpose or summarise its recording or transcript as social posts. Not for promoting an upcoming webinar.
---

# Webinar to social

## Goal
Ready-to-review drafts, so the content team edits instead of starting from a blank page.

## Input
A webinar transcript. If none is given, ask for it. Don't write posts from a title, an agenda or memory.

Also read:
- `company/product.md`: what Cutsight does and doesn't do
- Product release notes (files named `release_notes_*.md`, next to the transcript or in `data/content/`): what has shipped and when
- `brand-kit/voice-and-tone.md`: voice, word lists and the "Social by channel" section
- `brand-kit/templates/social.md`: the format for each piece
- `brand-kit/checklist.md`: checks every output must pass

## Steps
1. Read the whole transcript. Note each speaker and their role.
2. Pick 5 insights. Each one must be:
   - one claim, not two joined with "and" or a semicolon
   - useful to a growth or creative team this week
   - specific: a number, an example or a rule of thumb
   - said in the webinar, not added by you. Don't add advice the speakers didn't give.

   Include product news only when it answers a known customer need, and frame it around the problem. Skip small talk, general pitches and any customer who hasn't agreed to be named.
3. Check each insight against `company/product.md`. Drop anything that contradicts it, and list it in the reviewer notes.

   If the transcript mentions a product status or fix (for example "it's in testing" or "coming next month"), check it against `company/product.md` and the release notes. State it only if they confirm it, and use their wording and dates, not the transcript's. If they don't confirm it, leave it out and say so in the reviewer notes.
4. Match insights to channels:
   - LinkedIn: the insights with the clearest evidence
   - Instagram: insights that work as a list or as steps
   - X: the most surprising insights

   Don't use the same insight twice within a channel.
5. Write the pieces, following "Social by channel" and the templates:
   - LinkedIn: 3 posts
   - Instagram: 2 carousels and 2 stories
   - X: 2 threads and 2 single posts

   Use `{{placeholders}}` for links, such as `{{webinar recording link}}`. Never write a URL.
6. Save the draft, then run the check script that comes with this skill, from the folder that holds `brand-kit/`:

   ```
   python3 "${CLAUDE_SKILL_DIR}/scripts/check_output.py" <draft.md> <transcript.md>
   ```

   Fix every FAIL line and run it again until it passes. Don't change WARN lines just to silence them: copy each one into the reviewer notes for a person to judge. Then do the final check below.

## Output
One markdown file. Save it where the user asks, or else as `examples/webinar-to-social/<webinar date>-<short name>.md`.

Use these headings exactly, because the check script reads them:

```
# Social posts: <webinar title>
Source: <transcript file>, <webinar date>

## Insights
1. <One claim in one sentence>. "<short quote>" (<speaker>, <timestamp>)

## LinkedIn
### LinkedIn post 1
## Instagram
### Instagram carousel 1
### Instagram story 1
## X
### X thread 1
### X single post 1

## Notes for the reviewer
```

- Number the pieces 1, 2, 3 within each type.
- Write carousel slides as `**Slide 1:**`, story frames as `**Frame 1:**` and thread posts as `1/`, as in the templates.
- In the insights, give the speaker and timestamp for each quote. If the transcript has no timestamps, give the speaker only.
- Under "Notes for the reviewer", list anything you dropped and why, anything you weren't sure about, and every WARN line from the check script. If there is nothing, say so.

## Rules
- Every quote and every number appears in the transcript. Quote word for word; don't tidy the wording inside quotation marks.
- Use double quotation marks only for quotes from the transcript.
- Posts may paraphrase. Quotes live in the Insights section, which is the proof for every post. An X thread has at most one quote; an X single post has none.
- Leave out jokes that could read as mocking a group of people, even if they're in the transcript. List them in the reviewer notes.
- No causal claims. Say "linked to" or "tend to do better", not "drives", "causes", "boosts" or "increases".
- No words or phrases from the Avoid lists in `brand-kit/voice-and-tone.md`.
- Add the fictional-company disclaimer where the templates say.
- Name only Cutsight staff who speak in the webinar. Leave out any customer who hasn't agreed to be named.

## Final check
The script can't judge everything. Before you finish, check each piece yourself:
- It passes every item in `brand-kit/checklist.md` that applies to text.
- It matches its channel in "Social by channel": tone, opening, ending, emoji and hashtag limits.
- X posts end with a real question, or nothing. Never a link plus a question.
- No advice the speakers didn't give, and no jokes at a group's expense.
- Each insight states one claim.
- No insight appears twice within a channel.
- Each number means what it meant in the transcript: same scope, same time frame, no rounding up.
- The reviewer notes list everything you dropped or weren't sure about, and every WARN line.
