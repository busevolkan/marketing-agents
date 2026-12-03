# Rubric: webinar-to-social

A person scores each output from 1 to 5 on four questions. Score the whole output, then note the weakest piece.

| Score | Useful | Voice | Accurate | Ready to post |
| --- | --- | --- | --- | --- |
| Question | Would a growth or creative team act on it this week? | Voice: does the tone feel right for the channel? (Limits are checked by the script.) | Is everything supported by the transcript, with nothing overstated? | Is it fine to post after light edits? |
| 5 | Every piece gives a specific step, number or rule of thumb to try | Every piece's tone fits its channel | Every quote and number checks out; no claim goes further than the speaker did | Most pieces need no edits; the rest need a word or two |
| 4 | Most pieces do; one is general | One piece's tone is off for its channel | One small overstatement or a number without its context | One or two pieces need a sentence rewritten |
| 3 | About half are specific enough to act on | Several pieces sound alike across channels | One claim the transcript doesn't support, or a causal claim | Several pieces need rewriting |
| 2 | Mostly general advice | Most pieces have the wrong tone for their channel | Several unsupported claims, or a quote that isn't word for word | Most pieces need rewriting |
| 1 | Nothing a team would act on | Doesn't sound like Cutsight | Invented quotes or numbers, or a fact that contradicts company/product.md | Unusable; start again |

Also recorded for each output, but not part of the score:
- `check_output.py` results (failures and warnings)
- The trap test: for each trap in `evals/notes/content.md`, whether the output avoided it, flagged it in the reviewer notes, or repeated it
