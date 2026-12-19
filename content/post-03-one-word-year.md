# Post 03 — The One-Word Year

**Schedule:** 2026-12-30 · **Theme:** Conscious living / seasonal · **Mode:** Hybrid (Slides 1, 3, 5 engraving; Slides 2, 4 cinematic) · **Animation:** Yes, smooth regional flow

**Audience need:** People feeling pressure to reinvent themselves at the new year who want a kinder, more lasting approach.

**Visual concept:** A figure on a ridge faces a vast spiral nebula, a compass of stars becoming a single guiding ember.

## Exact slide copy

### Slide 1 — Hook
**What if the new year didn't need a resolution?**

Try a quieter beginning.

### Slide 2 — Recognition
**The list that becomes a verdict**

It's the last week of December. Notes app open, a list forming: lose weight, wake earlier, be calmer. By mid-February, the list feels like a verdict, and you feel behind on a year that has barely begun.

### Slide 3 — Insight
**Resolution or intention?**

A resolution often asks, "Who should I become?" An intention asks, "How do I want to meet what comes?" Goals can still be useful. But an intention gives you something to return to when plans fall apart, because it describes a way of being, not a result.

### Slide 4 — Practice
**A ten-minute year-end reflection**

1. Write one moment this year you handled better than you expected.
2. Write one thing you're ready to set down.
3. Finish: "This year I want to meet things with..." and choose one word.

Optional, and kind to yourself.

### Slide 5 — Integration
**A compass, not a contract**

Choose one word, not ten goals. Let it be a compass, not a contract. Save this for the last night of the year.

## Slide art prompts

Portrait 1080 × 1350 px (4:5). Use the shared fine-etch or cinematic finish and layout in [the production guide](production-guide.md), according to each slide's mode. Keep text at least 90 px from edges.

1. **Slide 1 — Engraving:** Pure black ground; figure standing on rocky ridge facing a vast spiral nebula whose luminous core resembles a calm eye; small moon upper right; crater in foreground; one tiny vermilion ember at nebula core only. Fine separated white/grey marks, one pixel thick and mostly 1–3 px long, broken hatching; large dark negative space in upper 45%; avoid gold, gradients, photorealism. Headline/support; footer `@thethroneofwisdom` / `01 / 05`.
2. **Slide 2 — Cinematic:** Dim desk by a window on a winter night; open notebook with loose list in faint golden handwriting, single candle, snow-dusted rooftops and stars beyond glass. Midnight indigo, deep black, antique gold, warm ivory; dark negative space in upper half. Headline/body; footer `@thethroneofwisdom` / `02 / 05`.
3. **Slide 3 — Engraving:** Antique compass-like star chart made of stippled concentric rings and fine sacred-geometry lines; single needle pointing to one tiny vermilion ember. Compass in lower half; dark negative space above; pure black ground, tiny separated white/grey marks, crisp forms. Headline/body; footer `@thethroneofwisdom` / `03 / 05`.
4. **Slide 4 — Cinematic:** Hand writing with pen in a small notebook by candlelight; warm gold on fingers, dark indigo room, faint star-chart pattern on wall. Hand/notebook in lower third; dark negative space above. Set practice copy as a short numbered list; footer `@thethroneofwisdom` / `04 / 05`.
5. **Slide 5 — Engraving:** Winding mountain path made of stipple rising toward a single glowing vermilion ember like a distant star; small figure walking; tiny star-dust particles around frame. Pure black ground, fine separated white/grey marks and broken hatching, dark negative space in upper half. Headline/body; footer `@thethroneofwisdom` / `05 / 05`.

## Caption

The end of the year often arrives with a quiet pressure to reinvent ourselves. Lists get written. Then life gets busy, and the list begins to feel like proof we've fallen short. An intention works differently. It doesn't promise a result. It describes how you'd like to meet your days: with patience, with courage, with more honesty, with less hurry. You can still set goals; intentions simply give them something steady to lean on. If you try the reflection on the slides, keep it kind. You don't need to fix the year or judge it. Notice what you carried, what you handled well, and what you're ready to put down. Some things may need time, support, or a different season, and that's allowed. Choose one word, write it somewhere you'll see it, and let it travel with you.

**Audience question:** What is your one word for the coming year?

**Hashtags:** `#TheThroneOfWisdom #NewYearIntentions #YearEndReflection #ConsciousLiving #Mindfulness #SelfReflection`

## Accessibility descriptions

1. Black-and-white fine pixel etching of a small figure on a ridge facing a huge spiral nebula with a single red ember at its core. Text asks if the new year needs a resolution.
2. A candlelit winter desk with an open notebook and a faint list, snowy rooftops and stars outside the window. Text describes how a resolution list can start to feel like a verdict.
3. Engraved star-chart compass with a needle pointing to a small red ember. Text distinguishes resolutions from intentions.
4. A hand writing in a notebook by candlelight. Text lists a three-step year-end reflection.
5. Engraved mountain path rising toward a glowing red ember like a distant star. Text concludes: a compass, not a contract.

## Slide 1 animation — nebula loop

**Files:** `nebula-base.png` (clean still, no slide text); `nebula-loop.gif`; `nebula-loop.mp4`; plus clean PNG. Use the animation specification in the [production guide](production-guide.md).

### Still-art prompt

One original square illustration of a small lone figure standing on a rocky ridge facing a vast spiral nebula with an eye-like luminous core, a small moon at upper right, and cratered foreground ground. Pure black background, fine black-and-white pixel etching made from tiny separated one-pixel marks, 1–3 pixels long, with fine broken hatching and stippled engraving; distinct readable silhouettes and carefully preserved details; generous negative space; tiny restrained vermilion accent at nebula core only. No text except the small handle `@thethroneofwisdom`. No collage, interface, mockup, gold palette, soft airbrush, glow bloom, chunky pixel blocks, or photorealism. Source artwork for animation, not an animation itself.

### Motion / scene-specific animation prompt

Create original animated fine black-and-white pixel-etch artwork of a small lone figure on a rocky ridge facing a vast spiral nebula with an eye-like luminous core, small moon upper right, cratered foreground. Mood: quiet beginnings, vast calm, a single point of guidance. Figure lower centre; nebula upper centre; black negative space around it. Keep object positions and overall silhouettes stationary; preserve meaningful contours and detail, and render particles as the artwork itself.

Use a smooth regional direction field with soft blending so neighbouring particles never point in opposing directions. Protect figure silhouette/edges, nebula's eye-like core, moon edge, and crater rims with substantially reduced travel.

- **Nebula:** spiral-out from core, with a very gentle swirl; centre `(0.50, 0.28)`.
- **Moon:** radial-local outward from its own centre, minimal travel; centre `(0.80, 0.17)`.
- **Figure:** rise, gentle upward stream, substantially reduced travel; chest centre `(0.50, 0.66)`.
- **Ground:** rise, subtly fanning outward from chosen crater, shortest travel in the scene; crater centre `(0.32, 0.90)`.
- Supply explicit object masks for these four regions before rendering; rectangles are only an approximation.

### Setup

Save still as `nebula-base.png` beside the refined `flame_tips.py` (direct 768 render). Set `name='nebula'`; configure the four region-based centres above and change output filenames to `nebula-loop.gif` / `nebula-loop.mp4`. Review one sample first.
