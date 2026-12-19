# Shared Production Guide

## Carousel slide layout

Use portrait 1080 × 1350 px (4:5). Keep all text at least 90 px inside the edges. Use the same approved style/seed or previous-slide reference throughout each set. If the image model garbles text, generate the artwork with the text instruction or request the same image with no text and generous dark negative space; typeset the exact copy afterward in Canva, Photoshop, or Figma with Cormorant Garamond, Playfair Display, or EB Garamond, in ivory `#F3EBDD`.

Unless a post's prompt specifies otherwise, use this layout:

- Top centre: small letter-spaced ivory serif caps, **THE THRONE OF WISDOM**.
- Main copy: elegant, large ivory serif headline; left aligned with generous line spacing.
- Support line/body: smaller or medium ivory serif, with generous leading and clear separation from the headline.
- Footer: `@thethroneofwisdom` at lower left and slide count (`01 / 05` … `05 / 05`) at lower right, both inset 90 px.
- No interface, mockup, watermark, or collage. Preserve high contrast and dark negative space.

## Fine-etch finish (engraving slides)

Pure black ground; fine white and grey pixel-etching/stipple; tiny separated marks one output pixel thick and generally 1–3 px long; fine broken hatching; crisp readable forms and generous black negative space. Do not use chunky pixel blocks, solid white masses, thick outlines, smooth painting, soft gradients, airbrush, glow bloom, blur, or photorealism. Vermilion is `#D9381E` and should remain a sparse, restrained accent only where the post prompt says.

## Cinematic finish

Midnight indigo, deep black, antique gold, and warm ivory. Rich atmospheric depth, soft mist/light as appropriate to the scene, but retain generous dark negative space for legible ivory serif text. No collage, interface, mockup, or watermark. Avoid photorealistic faces.

## Animation production specification

Applies to the two square loop animations only (Post 01 chairs; Post 03 nebula), not the 4:5 carousel slides.

### Source still and output

Create one original 768 × 768 square source illustration, saved as the named `*-base.png` file in the same folder as `flame_tips.py`. Use the post-specific still-art prompt and retain the discreet static `@thethroneofwisdom` footer. Deliver a clean PNG still, a seamless 768 × 768 GIF at 25 fps, and an MP4 repeating for approximately 5–6 seconds. Aim for a 24-frame / 0.96-second base loop. Set the script's `name` and output filenames as specified in the post file. Review one sample before rendering more.

### Particle rendering and motion

- Render directly at 768 × 768; do not simulate tiny then enlarge. Marks are crisp, generally one output pixel thick and 1–3 px long, with no motion blur or soft feathering.
- The particles themselves form the artwork. Treat the still as a fixed spatial blueprint; keep camera, composition, object positions, and silhouettes stationary. Do not put unrelated particles over a static finished image.
- Independently phase particles with varied 12- and 24-frame lifetimes: appear near their source, move briefly along a shared smooth local direction field, dim/disappear, then replenish at source. Synchronize local direction, not particle birth/death timing.
- Typical travel: 1.5–4.8 px per lifetime; traces about 1–3 px. Reduce movement substantially on recognition-critical edges/details identified in the post prompt. Around 3–4% of suitable particles may peel 7–15 px as sparse, source-connected escaping embers.
- Keep neighbouring directions coherent. No random neighbouring directions, whole-image waves/warping, shake, zoom, pan, global pulsing/flicker, scrolling noise, scan lines, randomly oriented trails, thick/hooked/bird/check-mark particles, long overlapping streaks, large displacement, or thinning that destroys legibility.
- If motion harms clarity, shorten travel/traces first. Check recognisability, preserved details, stroke sharpness, coherent flow, stable silhouettes, restrained embers, and a seamless loop.

## Publishing / accessibility

Use the exact slide copy in each post file. Add the matching alt description per slide. Captions, audience questions, and hashtags are provided at the end of each post file. Suggested dates are in the root README.
