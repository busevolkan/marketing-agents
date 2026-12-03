"""Check a webinar-to-social draft against the transcript and the brand rules.

Usage:
    python3 check_output.py <draft.md> <transcript.md> [--voice brand-kit/voice-and-tone.md]

Prints each failure and warning on its own line. Exits with code 1 if there are failures.
Warnings don't fail the check: list them in the reviewer notes for a person to decide.
Standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

DISCLAIMER = "Cutsight is a fictional company created for this portfolio."

# piece type: (heading pattern, how many the draft must have)
PIECE_TYPES: dict[str, tuple[str, int]] = {
    "LinkedIn post": (r"LinkedIn post \d+", 3),
    "Instagram carousel": (r"Instagram carousel \d+", 2),
    "Instagram story": (r"Instagram story \d+", 2),
    "X thread": (r"X thread \d+", 2),
    "X single post": (r"X single post \d+", 2),
}
INSIGHTS = 5
REQUIRED_SECTIONS = ["Insights", "LinkedIn", "Instagram", "X", "Notes for the reviewer"]

LINKEDIN_WORDS = (80, 200)
CAROUSEL_SLIDES = (3, 5)
CAPTION_MAX_WORDS = 125  # under this, not counting hashtags and the disclaimer
STORY_FRAMES = (2, 4)
FRAME_MAX_WORDS = 12  # under this
THREAD_POSTS = (3, 6)
X_MAX_CHARS = 280  # under this
X_THREAD_MAX_QUOTES = 1  # quotes live in the Insights section; X single posts have none

CAUSAL = re.compile(r"\b(driv(?:e|es|en|ing)|drove|caus(?:e|es|ed|ing)|boost(?:s|ed|ing)?)\b", re.I)
# A causal word right after "not", "never", "no" or "n't" is a denial ("not caused by"), not a claim.
DENIAL = re.compile(r"(?:\b(?:not|never|no)\b|n't)(?:\W+\w+){0,2}\W*$", re.I)
# Often fine ("spend increased"), so a person decides.
MAYBE_CAUSAL = re.compile(r"\b(increas(?:e|es|ed|ing))\b", re.I)
URL = re.compile(r"https?://\S+|www\.\S+|\b[\w-]+\.(?:com|io|ai|co|net|org|app|ly)\b(?:/\S*)?", re.I)
QUOTE = re.compile(r'"([^"\n]+)"|“([^”\n]+)”')
QUOTE_MARK = re.compile(r'["“”]')
PLACEHOLDER = re.compile(r"\{\{[^}]*\}\}")


@dataclass
class Piece:
    kind: str
    title: str
    lines: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(self.lines).strip()


def sections(draft: str) -> dict[str, str]:
    """Level-2 sections by heading. Text before the first heading is under ''."""
    out: dict[str, list[str]] = {"": []}
    current = ""
    for line in draft.splitlines():
        if m := re.match(r"^## (.+?)\s*$", line):
            current = m.group(1)
            out.setdefault(current, [])
        else:
            out[current].append(line)
    return {name: "\n".join(lines) for name, lines in out.items()}


def pieces(draft: str) -> list[Piece]:
    found: list[Piece] = []
    current: Piece | None = None
    for line in draft.splitlines():
        if line.startswith("## "):
            current = None
        elif m := re.match(r"^### (.+?)\s*$", line):
            title = m.group(1)
            kind = next((k for k, (pattern, _) in PIECE_TYPES.items() if re.fullmatch(pattern, title)), None)
            current = Piece(kind, title) if kind else None
            if current:
                found.append(current)
        elif current:
            current.lines.append(line)
    return found


def plain(text: str) -> str:
    """Text without markdown emphasis, curly apostrophes or extra spaces."""
    text = text.replace("*", "").replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", text).strip()


def words(text: str) -> int:
    """Words, counting a {{placeholder}} as one and ignoring bullets and lone symbols."""
    return sum(1 for token in PLACEHOLDER.sub("link", text).split() if re.search(r"\w", token))


def without_disclaimer(text: str) -> str:
    return "\n".join(l for l in text.splitlines() if DISCLAIMER not in plain(l))


def labelled(text: str, label: str) -> list[str]:
    """Values of lines such as '**Slide 1:** text'."""
    return [m.group(1).strip() for m in re.finditer(rf"^\*\*{label} \d+[^:*]*:\*\*\s*(.*)$", text, re.M)]


def thread_posts(text: str) -> list[str]:
    posts: list[list[str]] = []
    for line in text.splitlines():
        if re.match(r"^\d+/", line.strip()):
            posts.append([line.strip()])
        elif posts and line.strip():
            posts[-1].append(line.strip())
    return ["\n".join(p) for p in posts]


def avoid_list(voice: str) -> tuple[list[str], list[str]]:
    """Words on the '**Avoid:**' line, plus quoted phrases on channel 'Avoid:' lines.

    Returns (always avoid, check by hand). A word with an exception in brackets, such as
    "journey (unless it is a real customer journey)", needs a person to judge it.
    """
    always: list[str] = []
    by_hand: list[str] = []
    for line in voice.splitlines():
        if line.startswith("**Avoid:**"):
            for term in line.removeprefix("**Avoid:**").split(","):
                word = re.sub(r"\([^)]*\)", "", term).strip(" .")
                if word:
                    (by_hand if "(" in term else always).append(word)
        elif re.match(r"^- Avoid:", line):
            always += re.findall(r'"([^"]+)"', line)
    return always, by_hand


def quotes(text: str) -> list[str]:
    return [a or b for a, b in QUOTE.findall(text) if not PLACEHOLDER.fullmatch(a or b)]


def quote_in_transcript(quote: str, transcript: str) -> bool:
    """Word for word, allowing '...' gaps, trimmed end punctuation and a capitalised first letter."""
    for part in re.split(r"\.\.\.|…", plain(quote)):
        part = part.strip(" .,;:!?")
        if not part:
            continue
        if part not in transcript and part[0].swapcase() + part[1:] not in transcript:
            return False
    return True


@dataclass
class Report:
    failures: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def check(draft: str, transcript: str, voice: str) -> Report:
    report = Report()
    failures, warnings = report.failures, report.warnings
    secs = sections(draft)
    found = pieces(draft)

    # sections and counts
    for name in REQUIRED_SECTIONS:
        if name not in secs:
            failures.append(f"Missing section: '## {name}'.")
    insights = re.findall(r"^\d+\.\s", secs.get("Insights", ""), re.M)
    if len(insights) != INSIGHTS:
        failures.append(f"Insights: found {len(insights)}, expected {INSIGHTS}.")
    for kind, (_, expected) in PIECE_TYPES.items():
        n = sum(p.kind == kind for p in found)
        if n != expected:
            failures.append(f"{kind}: found {n}, expected {expected}.")

    # each piece: length and disclaimer
    for p in found:
        body = without_disclaimer(p.text)
        if p.kind == "LinkedIn post":
            n = words(body)
            if not LINKEDIN_WORDS[0] <= n <= LINKEDIN_WORDS[1]:
                failures.append(f"{p.title}: {n} words, must be {LINKEDIN_WORDS[0]} to {LINKEDIN_WORDS[1]}.")
        elif p.kind == "Instagram carousel":
            slides = labelled(p.text, "Slide")
            if not CAROUSEL_SLIDES[0] <= len(slides) <= CAROUSEL_SLIDES[1]:
                failures.append(f"{p.title}: {len(slides)} slides, must be {CAROUSEL_SLIDES[0]} to {CAROUSEL_SLIDES[1]}.")
            caption = body.split("**Caption:**", 1)
            if len(caption) < 2:
                failures.append(f"{p.title}: no '**Caption:**' line.")
            else:
                n = words(re.sub(r"#\w+", "", caption[1]))
                if n >= CAPTION_MAX_WORDS:
                    failures.append(f"{p.title}: caption is {n} words, must be under {CAPTION_MAX_WORDS}.")
        elif p.kind == "Instagram story":
            frames = labelled(p.text, "Frame")
            if not STORY_FRAMES[0] <= len(frames) <= STORY_FRAMES[1]:
                failures.append(f"{p.title}: {len(frames)} frames, must be {STORY_FRAMES[0]} to {STORY_FRAMES[1]}.")
            for i, frame in enumerate(frames, 1):
                if words(frame) >= FRAME_MAX_WORDS:
                    failures.append(f"{p.title}, frame {i}: {words(frame)} words, must be under {FRAME_MAX_WORDS}.")
        elif p.kind == "X thread":
            posts = thread_posts(p.text)
            if not THREAD_POSTS[0] <= len(posts) <= THREAD_POSTS[1]:
                failures.append(f"{p.title}: {len(posts)} posts, must be {THREAD_POSTS[0]} to {THREAD_POSTS[1]}.")
            for i, post in enumerate(posts, 1):
                if len(post) >= X_MAX_CHARS:
                    failures.append(f"{p.title}, post {i}: {len(post)} characters, must be under {X_MAX_CHARS}.")
            n = len(quotes(p.text))
            if n > X_THREAD_MAX_QUOTES:
                failures.append(f"{p.title}: {n} quotes, at most {X_THREAD_MAX_QUOTES}. Paraphrase; quotes live in the Insights section.")
        elif p.kind == "X single post":
            post = "\n".join(l.strip() for l in p.text.splitlines() if l.strip())
            if len(post) >= X_MAX_CHARS:
                failures.append(f"{p.title}: {len(post)} characters, must be under {X_MAX_CHARS}.")
            if QUOTE_MARK.search(post):
                failures.append(f"{p.title}: has quotation marks. X single posts have no quotes; paraphrase and keep the quote in the Insights section.")

        where = thread_posts(p.text)[-1:] if p.kind == "X thread" else [p.text]
        if not any(DISCLAIMER in plain(w) for w in where):
            place = "in the last post" if p.kind == "X thread" else "in the piece"
            failures.append(f"{p.title}: disclaimer missing {place} ('{DISCLAIMER}').")

    # text rules, on everything except the reviewer notes
    published = "\n".join(text for name, text in secs.items() if name != "Notes for the reviewer")
    clean_transcript = plain(transcript)
    for q in quotes(published):
        if not quote_in_transcript(q, clean_transcript):
            failures.append(f'Quote not found word for word in the transcript: "{q}"')
    always, by_hand = avoid_list(voice)
    for term in always:
        for m in re.finditer(rf"\b{re.escape(term)}\b", published, re.I):
            failures.append(f"Avoid-list word or phrase: '{m.group(0)}'.")
    for term in by_hand:
        for m in re.finditer(rf"\b{re.escape(term)}\b", published, re.I):
            warnings.append(f"'{m.group(0)}' is on the Avoid list unless it means a real customer journey. Check it.")
    for m in CAUSAL.finditer(published):
        before = re.split(r"[.!?\n]", published[max(0, m.start() - 40):m.start()])[-1]
        if DENIAL.search(before):
            phrase = " ".join(before.split()[-3:] + [m.group(0)])
            warnings.append(f"Denial with a causal word: '{phrase}'. Check it reads as a denial, not a claim.")
        else:
            failures.append(f"Causal word: '{m.group(0)}'. Use 'linked to' instead.")
    for m in MAYBE_CAUSAL.finditer(published):
        warnings.append(f"'{m.group(0)}' may read as a causal claim. Check it.")
    for m in URL.finditer(draft):
        failures.append(f"URL found: '{m.group(0)}'. Use a {{{{placeholder}}}} instead.")
    return report


def find_voice_file() -> Path:
    for base in (Path.cwd(), *Path(__file__).resolve().parents):
        path = base / "brand-kit" / "voice-and-tone.md"
        if path.exists():
            return path
    raise SystemExit("Can't find brand-kit/voice-and-tone.md. Run from the repo root or pass --voice.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("draft", type=Path)
    parser.add_argument("transcript", type=Path)
    parser.add_argument("--voice", type=Path, help="brand-kit/voice-and-tone.md (found automatically if left out)")
    args = parser.parse_args(argv)

    voice = (args.voice or find_voice_file()).read_text(encoding="utf-8")
    report = check(args.draft.read_text(encoding="utf-8"), args.transcript.read_text(encoding="utf-8"), voice)
    for f in report.failures:
        print(f"FAIL: {f}")
    for w in report.warnings:
        print(f"WARN: {w}")
    summary = f"{len(report.failures)} failure(s), {len(report.warnings)} warning(s)."
    print(summary if report.failures else f"PASS with {len(report.warnings)} warning(s). List them in the reviewer notes." if report.warnings else "PASS: all checks passed.")
    return 1 if report.failures else 0


if __name__ == "__main__":
    sys.exit(main())
