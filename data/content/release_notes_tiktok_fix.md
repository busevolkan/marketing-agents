---
type: Product release notes (internal draft, for customers)
title: TikTok tagging fixes are live
date: 2026-11-06
author: Tomas Berg, Product Manager, Tagging
audience: All customers using TikTok (Growth and Scale)
---

> Cutsight is a fictional company created for this portfolio. All data is synthetic or from public datasets.

## Summary
Two fixes for TikTok tagging are now live. Together with the audio fix from 21 October, they address the main problems some of you saw after our tagging update on 15 September.

## What was wrong
After the 15 September update, which improved tagging for Meta ads, some TikTok ads were tagged incorrectly:
- **Trending sounds** were sometimes tagged as voiceover. *(Fixed on 21 October.)*
- **Fast-cut videos** (shots shorter than about one second) often got the wrong hook type, for example gameplay hooks tagged as character intros. *(Fixed today.)*
- **Text overlays** that appear only briefly were often missed. *(Fixed today.)*

## What's fixed today
- Hook type detection now handles fast cuts. On a sample of 50 customer TikTok ads that we re-checked by hand, hook tags were correct on 46 (92%).
- Short on-screen text is now detected, including text that appears for less than a second.
- All TikTok ads from the last 90 days are being re-tagged automatically. This will finish within 48 hours. Your reports will update on their own.

## What you might notice
- Element reports for TikTok may change, because older ads now have corrected tags. If a pattern looked surprising in October, it's worth checking again.
- If your CSM turned on the high-confidence filter for your TikTok reports, you can now turn it off. Ask them, or find it under Report settings.

## What we're changing so this doesn't happen again
- We're building a TikTok test set: ads hand-tagged by our team across formats like fast cuts, trending audio and text-heavy ads. Every future tagging update must pass it before release.
- Platform-specific accuracy checks will be part of every release, not only overall accuracy.

## Thank you
Several of you reported these problems with detailed examples and spot-checks. That made the fix faster. If you still see wrong tags, reply to this email or tell your CSM, and include an example ad if you can.
