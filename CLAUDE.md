# Project rules for Claude Code

## What this repo is
A public portfolio of marketing automation built with Claude Code: skills, subagents and Claude Agent SDK programs. Everything runs on one fictional B2B SaaS company defined in `company/` and `brand-kit/`. Hiring managers will read this repo, so clarity matters more than cleverness.

## Data rules
- Use only fictional data or public datasets with a clear licence. Never add real employer, client or personal data.
- Prospect lists stay at company level: no names, emails or other personal data of individuals.
- Do not scrape sites whose terms forbid it. Prefer official APIs, RSS and licensed datasets.
- Agents and skills must never read `evals/`: it holds the answer keys. Only eval scripts and people use it.

## Secrets
- Never commit secrets. API keys live only in `.env` (git-ignored) locally and in GitHub Secrets for Actions.
- `.env.example` lists the variable names with empty values.

## Code style
- Python 3.12, managed with uv (`uv add`, `uv run`). Type hints on public functions. Tests with pytest.
- Exact numbers (counts, percentages, metrics) are computed in Python or SQL, never by the model.
- Any quote or statistic in an output must be traceable to the source data.

## Where things go
- Skills: `plugins/<plugin>/skills/<skill>/SKILL.md`
- Subagents: `plugins/<plugin>/agents/<name>.md`
- Scheduled programs: `agents/<name>/`
- Sample outputs: `examples/<workflow>/`
- Design notes: `docs/<workflow>.md`

## Writing style for docs and outputs
Plain, specific language. No buzzwords (leverage, orchestrate, spearhead, unlock, end-to-end, holistic). Short sentences.

## Before finishing a task
Run tests if any exist, and show me what changed.
