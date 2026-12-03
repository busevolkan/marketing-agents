# marketing-agents

[![Tests](https://github.com/busevolkan/marketing-agents/actions/workflows/tests.yml/badge.svg)](https://github.com/busevolkan/marketing-agents/actions/workflows/tests.yml)
![Fictional company](https://img.shields.io/badge/company-fictional-lightgrey)

Claude Code skills and agents for marketing and customer teams, all running on one fictional B2B SaaS company: **Cutsight**, a creative analytics platform for B2C brands.

> Cutsight is a fictional company created for this portfolio. All data is synthetic or from public datasets.

> Work in progress. First workflows are being built now.

## Workflows

| Workflow | What it does | Type | Status |
| --- | --- | --- | --- |
| Content engine | Copywriting and repurposing (notes or transcripts into blog drafts, social posts, email sequences, video scripts), following one brand guide | Skills | In progress: [webinar to social](docs/webinar-to-social.md) done |
| Customer insights | Turns reviews and call transcripts into themes and action items, with every insight linked to its source | Agent | Planned |
| Reporting | Weekly metrics summary, slides and action items, produced on a schedule | Agent | Planned |
| Market intelligence | Competitor and trend briefs with sources, plus a company-level prospect list | Agent | Planned |

## About the data

All company data in this repo is fictional or comes from public datasets. No real employer or client data is used. See [`data/README.md`](data/README.md) for what each dataset holds.

## Repo layout

```
company/       the fictional company: profile, product, customers, competitors
brand-kit/     voice, messaging, visual tokens and templates
plugins/       Claude Code plugins (skills and subagents), one per workflow
agents/        Claude Agent SDK programs for scheduled runs
data/          sample datasets: the inputs agents read
examples/      committed outputs from each workflow
evals/         checks that each workflow does what it claims, with answer keys and data generators
docs/          design notes per workflow
```

## Running the tests

The tests check that the sample data is consistent and that every generator recreates the committed files. They need [uv](https://docs.astral.sh/uv/):

```
uv run pytest
```

## Author

Buse Volkan · [LinkedIn](https://www.linkedin.com/in/busevolkan)
