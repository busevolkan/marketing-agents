# Evals

> Cutsight is a fictional company created for this portfolio. All data is synthetic or from public datasets.

**Agents being evaluated must never read anything in this folder.** It holds the answers.

| Folder | What it holds |
| --- | --- |
| `answer_keys/` | Planted themes, events and counts, used to score outputs |
| `notes/` | What each dataset contains, and what a good answer looks like |
| `generators/` | Scripts that create the reviews, metrics, web analytics and Slack export. They write inputs to `data/` and keys to `answer_keys/` |

Detection evals (find the anomalies in `data/metrics/` and `data/web_analytics/`) run without `data/slack/`, because Slack names the causes. Evals that ask the agent to explain a cause run with it.

A written rule is not enforcement. Run evals in a clean folder that contains only `company/`, `brand-kit/`, the input files in `data/` and the plugin being tested, without this folder or the git history.
