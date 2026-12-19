# The Throne of Wisdom — Posting Pack

Prepared Instagram content for **The Throne of Wisdom**: three carousel packages (exact slide copy, per-slide art prompts, captions, hashtags, accessibility descriptions, loop-animation specs) and **twenty Upanishad reels** with seamless fine-etch particle-animation loops, ready-to-paste copy packages, and text covers.

## Carousel schedule

| Post | Date | Theme | Hook | Visual mode | Animation |
|---|---|---|---|---|---|
| 01 — The Midnight Replay | 2026-12-19 | Emotional patterns | Why do you win the argument in your head at midnight? | Fine-etch engraving | Yes — rise |
| 02 — The Return | 2026-12-20 | Meditation | What if a wandering mind isn't meditation failing? | Cinematic | No |
| 03 — The One-Word Year | 2026-12-30 | Conscious living / seasonal | What if the new year didn't need a resolution? | Hybrid | Yes — regional flow |

## Reel schedule — the Upanishads, twenty topics

Every reel is a 24-frame seamless fine-etch particle loop (MP4 + GIF) with a full copy package in [`content/reels/`](content/reels/): hook, voiceover script, on-screen beats, reference verse, caption, audience question, hashtags, accessibility description, and the animation spec.

| Reel | Slot | Theme | Reference | Flow |
|---|---|---|---|---|
| 01 — The Fourth State | 2026-12-22 | Rest & awareness | Māṇḍūkya 3–7 | still halo |
| 02 — Neti Neti | 2026-12-25 | Identity | Bṛhadāraṇyaka 2.3.6 | slow rise |
| 03 — Tat Tvam Asi | 2026-12-28 | Oneness & belonging | Chāndogya 6.8.7 | radial out |
| 04 — The Two Birds | 2026-12-31 | The witness | Muṇḍaka 3.1.1–2 | gentle rise |
| 05 — The Chariot | 2027-01-03 | Self-mastery | Kaṭha 3.3–3.5 | slow swirl |
| 06 — The Unborn | 2027-01-06 | Loss & change | Kaṭha 1.2.18 | rise |
| 07 — Lead Me to the Real | 2027-01-09 | Seeking clarity | Bṛhadāraṇyaka 1.3.28 | converge |
| 08 — The Space Within | 2027-01-12 | Inner calm | Chāndogya 8.1.1–3 | radial in |
| 09 — The Salt in the Water | 2027-01-15 | Knowing the invisible | Chāndogya 6.13 | rise |
| 10 — Arise, Awake | 2027-01-18 | Waking up | Kaṭha 1.3.14 | rise & fan |
| 11 — The Tiny Seed | 2027-01-21 | Potential | Chāndogya 6.12 | rise & spread |
| 12 — Hold the World Lightly | 2027-01-24 | Non-grasping | Īśā 1 | drift up |
| 13 — The Knot of the Heart | 2027-01-27 | Doubt & release | Kaṭha 6.15 / Muṇḍaka 2.2.8 | slow swirl |
| 14 — The Sound of Everything | 2027-01-30 | Sacred sound | Māṇḍūkya 1–2 | radial out |
| 15 — Where Duality Ends | 2027-02-02 | Conflict & connection | Bṛhadāraṇyaka 2.4.14 | converge |
| 16 — The Boy Who Asked Death | 2027-02-05 | The real question | Kaṭha 1.1.20–21 | still halo |
| 17 — Rivers into the Sea | 2027-02-08 | Letting go of labels | Muṇḍaka 3.2.8 | downstream converge |
| 18 — The Spider's Web | 2027-02-11 | The one source | Bṛhadāraṇyaka 2.5.19 / Muṇḍaka 1.1.7 | slow swirl |
| 19 — The Golden Lid | 2027-02-14 | What covers clarity | Īśā 15 | drift up |
| 20 — The Whole | 2027-02-17 | Enoughness | Īśā · pūrṇamadaḥ | still halo |

## Files

- [Post 01 — The Midnight Replay](content/post-01-midnight-replay.md)
- [Post 02 — The Return](content/post-02-the-return.md)
- [Post 03 — The One-Word Year](content/post-03-one-word-year.md)
- [Reel copy packages — 20 files](content/reels/) — `reel-01-the-fourth-state.md` … `reel-20-the-whole.md`
- [Shared production guide](content/production-guide.md)
- [Open the interactive Carousel Studio](studio/index.html)
- Generated carousel graphics: `assets/carousels/`
- Generated reel packages: `assets/reels/<slug>/` — `reel-base.png`, `reel-loop.mp4`, `reel-loop.gif`, `reel-cover.jpg`
- Reel hero art sources and art prompts: `assets/reel-art/` + the "Art prompt (as used)" note in each reel file

## Reel deliverables

Each `assets/reels/<slug>/` folder contains:

- `reel-loop.mp4` — 720 × 1280 (9:16), 25 fps, a seamless 24-frame / 0.96-second base loop repeated for 5.76 seconds. Clean particle animation, no text burned in — drop it under your own voiceover/typography in the editor.
- `reel-loop.gif` — 400 × 711 preview loop of the same animation.
- `reel-base.png` — 720 × 1280 clean still (the particle blueprint, `@thethroneofwisdom` footer only).
- `reel-cover.jpg` — 1080 × 1920 text cover: hook headline, Upanishad reference line, brand line, `@thethroneofwisdom`, `REEL nn / 20`.

The copy packages give everything needed to publish: hook (first 3 seconds), a 45–60 second voiceover script, on-screen text beats, closing line + save CTA, caption, audience question, six hashtags, and per-reel accessibility descriptions. Verse renderings are labelled "rendered" — check them against your preferred translation before quoting on screen.

## Rebuild

Requires Python 3, Node.js, and npm. From the repository root:

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
npm ci
npm run build:art     # carousel slides + the two carousel loops
npm run build:reels   # all 20 reel packages
```

`python tools/build_reels.py --only 11-20` rebuilds a subset — useful when a hero artwork is regenerated (`assets/reel-art/<slug>.png` is picked up automatically; without it the builder draws a procedural fine-etch motif so every reel is always complete).

## Production notes

- Carousel canvas: portrait **1080 × 1350 px (4:5)**. Reel loop canvas: **720 × 1280 px (9:16)**; covers: **1080 × 1920 px**.
- The loops follow the [shared animation specification](content/production-guide.md): the particles form the artwork; marks are crisp, 1–3 px, independently phased with 12/24-frame lifetimes; travel 1.5–4.8 px per lifetime (dense/detail regions protected at ~17% speed); ~3.5% sparse escaping embers; seamless 24-frame loops.
- Image generators can garble lettering. The reel art is generated text-free; all copy is typeset from the copy packages in Canva, Photoshop, or Figma using Cormorant Garamond, Playfair Display, or EB Garamond in ivory `#F3EBDD` — or simply use the provided covers and loops.
- Vermilion `#D9381E` remains the single, restrained accent across the whole pack.
- Voiceover scripts are ready to record (or to hand to a voice artist); keep the gentle, non-dogmatic tone, and keep the small care/safety notes where the script includes them.
