# The Throne of Wisdom — Posting Pack

Three prepared Instagram carousel packages, including exact slide copy, per-slide art prompts, captions, audience questions, hashtags, accessibility descriptions, and (where specified) loop-animation instructions.

## Schedule

| Post | Date | Theme | Hook | Visual mode | Animation |
|---|---|---|---|---|---|
| 01 — The Midnight Replay | 2026-12-19 | Emotional patterns | Why do you win the argument in your head at midnight? | Fine-etch engraving | Yes — rise |
| 02 — The Return | 2026-12-20 | Meditation | What if a wandering mind isn't meditation failing? | Cinematic | No |
| 03 — The One-Word Year | 2026-12-30 | Conscious living / seasonal | What if the new year didn't need a resolution? | Hybrid | Yes — regional flow |

## Files

- [Post 01 — The Midnight Replay](content/post-01-midnight-replay.md)
- [Post 02 — The Return](content/post-02-the-return.md)
- [Post 03 — The One-Word Year](content/post-03-one-word-year.md)
- [Shared production guide](content/production-guide.md)
- [Open the interactive Carousel Studio](studio/index.html)
- [Generated PNG/SVG carousel slides and animation files](assets/carousels/)
- [Selected hero artwork sources](assets/carousel-art/)

All copy in the post files is ready to paste. The shared guide defines the common prompt/layout conventions and animation technical spec; each post file provides its specific scenes and flow regions. The generated graphics use exact copy and are ready to review/export; every slide also has an editable SVG master. The first slide of each deck now features a selected, full-bleed hero illustration. The `studio/` page is an interactive local preview with keyboard navigation, filmstrips, alt text, copy-caption controls, SVG links, and asset downloads.

## Generated deliverables

- `assets/carousels/01-midnight-replay/slide-01.png` … `slide-05.png` — 1080 × 1350 PNGs, with editable SVG masters alongside.
- `assets/carousels/02-the-return/slide-01.png` … `slide-05.png` — 1080 × 1350 PNGs, with editable SVG masters alongside.
- `assets/carousels/03-one-word-year/slide-01.png` … `slide-05.png` — 1080 × 1350 PNGs, with editable SVG masters alongside.
- `assets/carousels/animations/` — `chairs-base.png`, `chairs-loop.gif`, `chairs-loop.mp4`, and matching `nebula-*` files. The approved hero stills are the animation source art; loops use 24 frames at 25 fps, with static handles, and MP4s repeat for 5.76 seconds.

## Content Studio — run and reuse

The dashboard is a dependency-light, browser-based tool. From the repository root:

```sh
npm run studio
```

Open **http://localhost:4173/studio/**. On the Arena preview, use the live preview opened for this app.

- Create, duplicate, edit, schedule, archive, and track posts with a production checklist.
- Edit every slide's headline, support line, body, and accessibility description; changes preview live and save automatically in this browser.
- Copy slide text, captions, alt descriptions, and hashtags. Export any post as Markdown or download a rendered 1080 × 1350 PNG from the editor.
- Browse the calendar and asset library; download existing PNG/SVG artwork and motion files.
- Export/import a workspace JSON backup to move your work between browsers or share it. Browser edits stay local until you export them; the starter decks and artwork remain versioned in the repository.

## Rebuild artwork

Requires Python 3, Node.js, and npm. From the repository root:

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
npm ci
npm run build:art
```

## Production notes

- Canvas: portrait **1080 × 1350 px (4:5)** for carousel slides.
- Generate a consistent visual set from the same image tool/chat where possible; reuse the approved style/seed on slides 2–5.
- Image generators can garble lettering. If so, generate the artwork with no text and add the exact copy in Canva, Photoshop, or Figma using Cormorant Garamond, Playfair Display, or EB Garamond in ivory `#F3EBDD`.
- Animation specs are for separate square source artwork and loops, not the 4:5 carousel slides. Review one sample before producing more.
