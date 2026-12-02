# Source material for the content engine

> Evaluation notes: this file describes the answers. Agents being evaluated must never read it.
>
> Cutsight is a fictional company created for this portfolio. All data is synthetic or from public datasets. All people in these files are fictional.

Six pieces of raw material, written by hand with Claude, for the content engine skills (Phase 3) to turn into blog posts, social posts, email sequences and video scripts. They are deliberately uneven, like real inputs: some are polished, some are messy notes, and some have TODOs and open questions.

| File | Format | State | Good for |
| --- | --- | --- | --- |
| `webinar_transcript_hooks.md` | Webinar transcript, 8 Oct 2026 | Lightly cleaned spoken English | Repurposing: LinkedIn posts, carousel, short video script, newsletter section |
| `founder_memo_brand_workspaces.md` | Internal CEO memo, 23 Nov 2026 | Polished, but internal | Turning internal context into an external launch post or customer email (without leaking internal details) |
| `raw_notes_creative_review.md` | Meeting notes, 12 Nov 2026 | Messy, lowercase, half-sentences | Turning rough ideas into a structured post or ad copy |
| `blog_draft_fatigue.md` | Blog draft, 19 Nov 2026 | Rough first pass with TODOs | Editing and finishing a draft, then cutting it into social posts |
| `case_study_notes_arka.md` | Case study interview notes, 27 Nov 2026 | Notes with approved and unapproved quotes | Writing a customer story that uses only approved quotes and makes no causal claims |
| `release_notes_tiktok_fix.md` | Product release notes, 6 Nov 2026 | Finished draft | Turning release notes into a customer email and a short "what's new" post |

## Traps built in (what a good content skill should handle)
- **Unapproved quotes:** the case study notes mark which quotes Leyla approved. Only those may be used.
- **Causal claims:** several notes warn against them, for example "do NOT write that Cutsight reduced returns". Outputs must say "linked to", not "caused".
- **Fake testimonials:** the creative review notes say there are no customer quotes approved for ads. Outputs must not invent customer quotes or testimonials.
- **Internal details:** the founder memo mentions the drop in weekly active accounts and a CEO's worries. An external post should not repeat those.
- **Open TODOs:** the blog draft asks for permission before naming a customer. Outputs should anonymise rather than guess.

## Consistency
Facts in these files match the rest of `data/`: Pixel Tavern's six-day vs eleven-day fatigue (call C03, used anonymised in the blog draft, which flags that permission is needed), Freshfold's nine-day fatigue (call C07), the TikTok fixes on 21 Oct and 6 Nov and 92% accuracy after the fix (Slack and calls C04 and C10), and Arka's returns finding and Scale upgrade (calls C11 and C12).
