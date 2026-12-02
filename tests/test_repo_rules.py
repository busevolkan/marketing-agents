"""Repo-wide rules from CLAUDE.md and the brand kit."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from conftest import ROOT, read_text

SKIP_DIRS = {".git", ".venv", "__pycache__", "node_modules"}
TEXT_SUFFIXES = {".md", ".py", ".json", ".yaml", ".yml", ".csv", ".sql", ".html", ".css", ".toml", ".txt", ""}


def repo_files(suffixes: set[str] = TEXT_SUFFIXES) -> list[Path]:
    out = []
    for path in ROOT.rglob("*"):
        if path.is_file() and not SKIP_DIRS & set(path.relative_to(ROOT).parts) and path.suffix in suffixes:
            if path.name not in ("uv.lock", ".DS_Store") and not path.name.startswith(".env"):
                out.append(path)
    return sorted(out)


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


# ---------- no answers in data/ ----------

ANSWER_WORDS = re.compile(r"planted|outage|anomal|answer[ _]key|expected finding|should find|ground truth|\btraps?\b|\bevals?\b", re.I)


def test_data_readmes_contain_no_answer_words() -> None:
    readmes = sorted((ROOT / "data").rglob("README.md"))
    assert readmes
    for path in readmes:
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            assert not ANSWER_WORDS.search(line), f"{rel(path)}:{n}: {line.strip()!r}"


# ---------- writing style ----------

def buzzwords() -> list[str]:
    m = re.search(r"No buzzwords \(([^)]+)\)", read_text("CLAUDE.md"))
    assert m, "CLAUDE.md no longer lists buzzwords"
    return [w.strip() for w in m.group(1).split(",")]


def docs_and_readmes() -> list[Path]:
    paths = [p for p in repo_files({".md"}) if p.name == "README.md"]
    for folder in ("docs", "evals", "company", "brand-kit"):
        paths += [p for p in (ROOT / folder).rglob("*.md")]
    return sorted(set(paths))


def test_docs_and_readmes_contain_no_buzzwords_from_claude_md() -> None:
    pattern = re.compile(r"\b(" + "|".join(re.escape(w) for w in buzzwords()) + r")\b", re.I)
    for path in docs_and_readmes():
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("**Avoid:**"):  # the brand kit's own list of words to avoid
                continue
            assert not pattern.search(line), f"{rel(path)}:{n}: {line.strip()!r}"


# ---------- private data and real companies ----------

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]*[A-Za-z]{2,}")
PHONE = re.compile(r"(?<![\w.])\+\d[\d ()-]{7,}\d|\(\d{3}\) ?\d{3}-\d{4}")
# Competitors and their products. Ad and data platforms (Meta, TikTok, Google, Snowflake...)
# are allowed everywhere, because Cutsight integrates with them.
REAL_COMPANIES = ["Motion", "Segwise", "Superads", "Superside", "Foreplay", "Vidmob", "VidMob", "Runneth"]
ALLOWED_TO_NAME_COMPANIES = {"company/competitors.md", "plugins/market-intel/sources.yaml"}


def scanned_files() -> list[Path]:
    return [p for p in repo_files() if not rel(p).startswith("tests/")]


def test_no_email_addresses_or_phone_numbers_in_the_repo() -> None:
    for path in scanned_files():
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            assert not EMAIL.search(line), f"{rel(path)}:{n}: email address"
            assert not PHONE.search(line), f"{rel(path)}:{n}: phone number"


def test_real_company_names_appear_only_in_competitors_and_sources() -> None:
    pattern = re.compile(r"\b(" + "|".join(REAL_COMPANIES) + r")\b")
    for path in scanned_files():
        if rel(path) in ALLOWED_TO_NAME_COMPANIES:
            continue
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            assert not pattern.search(line), f"{rel(path)}:{n}: {line.strip()[:120]!r}"


SECRETS = re.compile(
    r"sk-ant-[A-Za-z0-9_-]{10,}|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
    r"|xox[abprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|(?i:(?:api[_-]?key|secret|token|password)\s*[:=]\s*['\"][^'\"\s]{12,}['\"])"
)


def test_no_secrets_in_the_repo() -> None:
    for path in scanned_files():
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            assert not SECRETS.search(line), f"{rel(path)}:{n}: looks like a secret"


def test_env_example_lists_variable_names_with_empty_values() -> None:
    for line in read_text(".env.example").splitlines():
        if line and not line.startswith("#"):
            name, _, value = line.partition("=")
            assert name.isupper() and value == "", line


# ---------- brand kit contrast (WCAG AA) ----------

def luminance(hex_colour: str) -> float:
    channels = [int(hex_colour.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a: str, b: str) -> float:
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


TOKENS = json.loads(read_text("brand-kit/tokens.json"))["color"]


def contrast_table() -> list[tuple[str, str, float, str]]:
    rows = []
    for line in read_text("brand-kit/visual.md").splitlines():
        if m := re.match(r"\| (\w+) on (\w+) \| ([\d.]+):1 \| (.+?) \|$", line):
            rows.append((m.group(1).lower(), m.group(2).lower(), float(m.group(3)), m.group(4)))
    assert len(rows) >= 10
    return rows


@pytest.mark.parametrize("text,background,stated,use", contrast_table())
def test_brand_kit_contrast_pair_is_correct_and_passes_wcag_aa(text: str, background: str, stated: float, use: str) -> None:
    ratio = contrast(TOKENS[text], TOKENS[background])
    assert abs(ratio - stated) <= 0.05, f"{text} on {background}: visual.md says {stated}, actual {ratio:.2f}"
    large_only = re.search(r"large text|graphics only", use, re.I)
    assert ratio >= (3.0 if large_only else 4.5), f"{text} on {background} is {ratio:.2f}:1, too low for {use!r}"


def test_brand_kit_pairs_marked_not_allowed_really_fail_wcag_aa() -> None:
    line = next(l for l in read_text("brand-kit/visual.md").splitlines() if l.startswith("**Not allowed:**"))
    for background, stated in [("ivory", r"([\d.]+):1 on Ivory"), ("white", r"([\d.]+):1 on White")]:
        ratio = contrast(TOKENS["sunflower"], TOKENS[background])
        assert ratio < 4.5
        assert abs(ratio - float(re.search(stated, line).group(1))) <= 0.05, background
    assert contrast(TOKENS["white"], TOKENS["sunflower"]) < 4.5


def css_rules(css: str) -> dict[str, dict[str, str]]:
    rules = {}
    for selectors, body in re.findall(r"([^{}]+)\{([^}]*)\}", re.sub(r"^@import[^\n]*$", "", re.sub(r"/\*.*?\*/", "", css, flags=re.S), flags=re.M)):
        props = dict(re.findall(r"([\w-]+)\s*:\s*([^;]+);", body))
        for selector in selectors.split(","):
            rules.setdefault(selector.strip(), {}).update({k: v.strip() for k, v in props.items()})
    return rules


def test_slide_theme_text_colours_pass_wcag_aa() -> None:
    rules = css_rules(read_text("brand-kit/templates/cutsight-marp.css"))
    page, title = rules["section"]["background"], rules["section.title"]["background"]
    pairs = {
        "body text": (rules["section"]["color"], page),
        "headings": (rules["h1"]["color"], page),
        "links": (rules["a"]["color"], page),
        "table headers": (rules["th"]["color"], page),
        "footer": (rules["footer"]["color"], page),
        "highlight box": (rules["blockquote"]["color"], rules["blockquote"]["background"]),
        "marked text": (rules["mark"]["color"], rules["mark"]["background"]),
        "title slide text": (rules["section.title"]["color"], title),
        "title slide heading": (rules["section.title h1"]["color"], title),
        "title slide footer": (rules["section.title footer"]["color"], title),
    }
    for name, (text, background) in pairs.items():
        assert contrast(text, background) >= 4.5, f"{name}: {text} on {background} is {contrast(text, background):.2f}:1"
