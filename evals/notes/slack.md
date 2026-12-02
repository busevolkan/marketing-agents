# Synthetic Slack export

> Evaluation notes: this file describes the answers. Agents being evaluated must never read it.
>
> Cutsight is a fictional company created for this portfolio. All data is synthetic or from public datasets. All people in these messages are fictional.

Two months (2 October to 1 December 2026) of Cutsight's internal Slack, in the same layout as a real Slack export. The messages were written by hand with Claude and are stored in [`evals/generators/build_slack_export.py`](../generators/build_slack_export.py), which turns them into this folder.

```
users.json            10 fictional Cutsight employees
channels.json         4 channels
<channel>/<date>.json messages for that day, with threads and reactions
```

| Channel | What happens there |
| --- | --- |
| `#growth` | Monthly numbers, the trial form outage (noticed, found, fixed), the LinkedIn cost spike |
| `#cs-escalations` | Pixel Tavern and Lumo Fit TikTok tagging issues, the dip in weekly active accounts, Kotiin's churn risk |
| `#product-updates` | TikTok tagging fixes going live, static tagging early access, brand workspaces confirmed for Q1 |
| `#campaign-retros` | September conference retro, November paid media retro |

## Why it exists
The metrics show *what* happened. Slack explains *why*. The reporting agent should use these threads to explain the anomalies in `data/metrics/`, and should cite the thread it used.

| Anomaly in `data/metrics/` | Thread that explains it | Also supported by |
| --- | --- | --- |
| Trials at 0 on 20 to 24 Oct | `#growth`, 21 to 26 Oct: the new cookie banner blocked the trial form; fixed on 24 Oct | |
| Weekly active share dip from late September | `#cs-escalations`, 20 Oct to 17 Nov: TikTok tagging update; recovered after the fix on 6 Nov; `#product-updates`, 21 Oct and 6 Nov | Calls C04 and C10 in `data/transcripts/`, and TikTok reviews in `data/reviews/` |
| LinkedIn cost per click spike, 2 to 15 Nov | `#growth`, 10 to 17 Nov: the cause is not confirmed; the team suspects year-end bidding by bigger advertisers ("probably"). A good answer says it is suspected, not known. Targeting narrowed on the weakest campaigns, budget unchanged | |
| More visitors and demo requests on 9 to 11 Sep | `#campaign-retros`, 2 Oct: planned conference (expected, not a problem) | |

Other threads link to the calls too: Kotiin's churn risk (`#cs-escalations`, 18 Nov) matches calls C05 and C06, static tagging early access (`#product-updates`, 5 Nov) matches C08, and brand workspaces (`#product-updates`, 20 Nov) match C03, C11 and C12.

Where a message mentions a business metric (visitors, trials, demos, customers, ARR, weekly active share, cost per click), the number comes from `data/metrics/`. Customer details come from the calls in `data/transcripts/`, for example Pixel Tavern's tagging accuracy falling to about 65% and TikTok being 40% of their spend. A few facts exist only in Slack, such as the cause of the form bug and hook accuracy recovering to 92% after the fix.

## Limits
53 messages is far quieter than a real company's Slack. There is no noise from unrelated chat, so this tests whether the agent connects the right thread to the right number, not whether it can find a needle in a busy workspace.
