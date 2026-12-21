# Wildworks — Brand Guidelines v1.0

Wildworks (mode: GENESIS) is a calm first-person game: you arrive with nothing, build a factory, and heal a planet.
The interface is the field instrument of a survey engineer: quiet, exact, readable in daylight and in rain.

## Quick Reference
| Token | Value | Use |
|---|---|---|
| Ink | #0B1114 at 88–96 % | every panel background |
| Slate | #18242A | rows, cells, inactive buttons |
| Line | #2B3D44 | 2 px frames and dividers |
| Bone | #E6ECE8 | primary text |
| Mist | #8FA3A6 | secondary text, hints |
| Ember | #F28A3C | the one accent: selection, primary button, progress |
| Moss | #5FD3A0 | "you can": affordable, powered, healthy |
| Rust | #E5533A | "you cannot": missing material, no power |

## 1. Colour rules
- One accent. Ember marks what is selected or what the main action is, never decoration. At most one Ember-filled element per panel.
- Moss and Rust are state only (can / cannot). They never colour headings or frames.
- Panels are flat Ink; no gradients, glows, or drop shadows. Depth comes from the world behind the panel.
- Text on Ember is near-black (#0B0703). Bone on Ink is 13:1; Mist on Ink is 6:1 — nothing smaller than Mist contrast.

## 2. Typography
- One family (the engine's Roboto), two weights by size, not by colour.
- Scale in 1080-high units: title 1.5, row 1.0, body 0.88, label 0.76. Nothing below 0.72.
- Labels are sentence case. Capitals only for the single primary button and three-letter section tags.
- The HUD font has no capital "Ə": never start an Azerbaijani string with it.
- Numbers that the player compares (have / need, kW) are right-aligned in their row.

## 3. Layout
- 8-unit grid; panel padding 24, row height 52, gap 4, frame 2.
- A 4-unit bar on a row's left edge carries its state (Ember selected, Moss possible, Line otherwise).
- Square corners everywhere. The world is organic; the instrument is not.
- The play view stays clear: persistent HUD only in the corners, never across the centre.

## 4. Voice
- Short imperative, second person, no exclamation marks: "Collect 3 fibre", not "You should now collect fibre!".
- Name the thing and the key: "E  Pick up". Key first, two spaces, verb.
- Failure says what is missing, not that something failed: "Wood 1 / 2".
- Three languages (az, en, tr) always ship together.

## 5. Don'ts
- No second accent colour, no rainbow rarity tiers.
- No full-screen overlays while the world keeps running, except the title screen.
- No decorative index numbers ("01", "02") unless they are the key to press.

## Changelog
- 2026-12-20: first version; craft window follows it; HUD panels to be migrated.
