# Milestones

Build the system in stages that each de-risk the next. The glasses are the hard optical/mechanical
part, so prove the optics **ugly first**, then make it wearable, then shrink it, then add the deck.

## Roadmap
| # | Name | Goal | Proves |
|---|------|------|--------|
| **M1** | **Bench rig** | Sharp, focused text floating ~1-2 m away on a clamped rig | the optics work |
| M2 | Head-mount (ugly) | Rigid optical block on a frame, over the left eye | wearable + alignment holds |
| M3 | In-frame | Move the engine into an acetate frame, upper-left corner | discreet-ish fit |
| M4 | Thin-client link | Gauntlet -> BLE -> glasses shows a menu | the two-device split |
| M5 | Gesture + command | IMU/EMG gesture -> fire one IR command to an owned device | the full loop |
| M6 | Shrink | Micro-OLED + custom PCB + weight balance | compact / blend-in |

## Milestone 1 — bench rig (do this first)

**Goal:** on a table, get clear, readable text (e.g. a mock menu) appearing as a virtual image
~1-2 m away, seen through the combiner with the real world still visible. Measure the FOV and
confirm it matches the ~25 deg prediction in [OPTICS.md](OPTICS.md).

### Bill of materials
| Item | Spec | Amazon | Notes |
|------|------|--------|-------|
| OLED | 0.96" SSD1306, 128x64, I2C | [search](https://www.amazon.com/s?k=ssd1306+0.96+inch+oled+i2c+128x64) | white or green; emissive |
| Driver board | Arduino Uno R3 (COM5, on hand) | — (on hand) | just draws text for M1; ESP32 comes at M4 |
| Lens | plano-convex / aspheric, **f ~ 45-50 mm**, ~25 mm dia | [search](https://www.amazon.com/s?k=google+cardboard+replacement+lens+25mm) | a Google Cardboard replacement lens (~25 mm dia, ~45 mm fl) works great |
| Combiner | 50/50 plate beamsplitter, ~25-30 mm | [search](https://www.amazon.com/s?k=50+50+beam+splitter+plate+glass) | ultra-cheap first look: glass slide + window film |
| Rig | optical breadboard / lab clamps / helping-hands, or a printed rail + sleds | [search](https://www.amazon.com/s?k=helping+hands+soldering+third+hand+tool) | must allow fine, lockable focus travel (~mm); helping-hands is the cheap route, or print a rail |
| Metrology | calipers + ruler | [search](https://www.amazon.com/s?k=digital+caliper+6+inch) | to set `o` and measure image size/FOV |

> Links are **Amazon search queries**, not fixed listings — they resolve to current products at
> current prices/stock. Check the spec column before buying (especially the lens focal length and
> the OLED being SSD1306/I2C, not SH1106/SPI). The Uno is already on hand.

### Build steps
1. Mount OLED, lens, and combiner in a line on the rig: **OLED -> lens -> combiner(45 deg) -> eye**,
   with the world visible through the combiner.
2. Set display-to-lens distance `o ≈ 48.8 mm` (for f = 50 mm, image at ~2 m). Expect ~2.4 mm of
   travel to sweep 1 m -> infinity, so move it slowly and in fractions of a mm.
3. Drive the OLED to show large text / a mock menu (see firmware note).
4. Look through the combiner; adjust `o` until the text is sharp and comfortable, then lock it.
5. Measure the apparent image width at a known distance and back out the FOV; compare to ~25 deg.

### Success criteria
- Text is **sharp and single** (not doubled/blurred) and sits at a comfortable focus (~1-2 m).
- The real world is still clearly visible through the combiner.
- Measured horizontal FOV is within ~20% of the ~25 deg prediction.
- You can identify, on the bench, how tight the eyebox is (how far the eye can move before the
  image clips) — this informs the M2 mount.

### Firmware note (M1)
All the Uno needs to do is render large text / a static mock menu on the SSD1306 (Adafruit SSD1306
+ GFX). No radios yet. The sketch is in [`bench/`](../bench/README.md), with wiring and flashing
steps. It pre-mirrors the text (`MIRROR_X` / `MIRROR_Y`) so it reads correctly after the
combiner's reflection — set the flag to match how your rig folds the light path.

## Notes carried forward
- Keep the **rigid optical block** idea from M2 onward: display + lens + combiner as one part.
- Weight/counterweight and the acetate-frame brow come in at M3 (see OPTICS.md).
- The gauntlet (deck) design, BLE message format, and gesture pipeline are in
  [ARCHITECTURE.md](ARCHITECTURE.md); they land at M4-M5.
- Two open decisions (targeting eyes-vs-fist, OS MCU-vs-Linux) only need answering by M4.
