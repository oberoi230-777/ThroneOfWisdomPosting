# Posting Guide — The Upanishad Carousels

20 carousels × 5 slides (1080×1350), one per reel, in `assets/carousels/<slug>/`.
Pair each carousel with its viral caption from `content/reels/viral-captions.md`
(same section number) and post the matching reel (`assets/reels/<slug>/reel-4k.mp4`)
as a follow-up or reel-link on the same day.

## Slide flow (every carousel)

1. **Hook** — the scroll-stopper + verse reference
2. **The Idea** — the teaching in plain language
3. **Why It Matters** — the story/context + what it means for you
4. **The Verse** — the exact on-reel lines + Upanishad & verse number
5. **Practice This** — one concrete action + CTA

## Posting order (one per day; keep the mix of purple/gold alternating)

| Day | Carousel | Hue | Reel caption § |
|---|---|---|---|
| 1 | 01 The Fourth State | purple | 01 |
| 2 | 03 Tat Tvam Asi | gold | 03 |
| 3 | 02 Neti Neti | purple | 02 |
| 4 | 05 The Chariot | gold | 05 |
| 5 | 04 The Two Birds | gold | 04 |
| 6 | 08 The Space Within | purple | 08 |
| 7 | 07 Lead Me to the Real | gold | 07 |
| 8 | 09 The Salt in the Water | purple | 09 |
| 9 | 10 Arise, Awake | gold | 10 |
| 10 | 12 Hold the World Lightly | purple | 12 |
| 11 | 11 The Tiny Seed | gold | 11 |
| 12 | 13 The Knot of the Heart | purple | 13 |
| 13 | 14 The Sound of Everything | gold | 14 |
| 14 | 15 Where Duality Ends | purple | 15 |
| 15 | 06 The Unborn | gold | 06 |
| 16 | 16 The Boy Who Asked Death | purple | 16 |
| 17 | 17 Rivers into the Sea | purple | 17 |
| 18 | 19 The Golden Lid | gold | 19 |
| 19 | 18 The Spider's Web | purple | 18 |
| 20 | 20 The Whole | gold | 20 |

## Mechanics that help reach

- **First slide must stop the scroll** — the headline is the whole bet. Don't cover it with UI text.
- **Slide 4 is the save-magnet** — the verse + source line is what people screenshot. Keep it clean.
- **CTA slide last** — ask for exactly one thing (save / comment / share / follow).
- **Post the reel 2–6 hours after the carousel**, with the same caption minus its first hook line (avoid duplicate-text penalties).
- **Story-share** each carousel when it goes live; story reshares of carousels are the cheapest reach.
- **Reply to the first 3 comments** within the hour — early velocity decides distribution.

## Where things live

- Slides: `assets/carousels/<slug>/slide-1..5.png` (+ `strip.png` preview)
- Overview sheet: `assets/carousels/overview.png`
- Vignette sources: `assets/carousel-art/` (white etchings, tinted per reel at build time)
- Copy source of truth: `content/carousels/slides.json`
- Build: `python tools/build_carousels.py [--only 1-10]`
