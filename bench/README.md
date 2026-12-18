# bench — Milestone 1 firmware

Display-only mock HUD for the bench optics rig. The Uno drives a 0.96" SSD1306 and shows a fake
menu so you have sharp, alive text to focus through while tuning the lens. No radios yet.

Sketch: [`glass_deck_hud_m1/glass_deck_hud_m1.ino`](glass_deck_hud_m1/glass_deck_hud_m1.ino)

## Wiring (Arduino Uno R3, hardware I2C)
| OLED pin | Uno pin |
|----------|---------|
| VCC | 5V (or 3V3 if the module says 3.3V only) |
| GND | GND |
| SDA | A4 |
| SCL | A5 |

I2C address is `0x3C` by default. If the screen stays blank, set `OLED_ADDR` to `0x3D` and re-upload.

## Libraries
Install via Arduino Library Manager (or `arduino-cli lib install`):
- `Adafruit SSD1306`
- `Adafruit GFX Library`

## Flash it (arduino-cli)
From this `bench/` folder, with the Uno on **COM5**:

```powershell
arduino-cli lib install "Adafruit SSD1306" "Adafruit GFX Library"
arduino-cli compile --fqbn arduino:avr:uno glass_deck_hud_m1
arduino-cli upload  --fqbn arduino:avr:uno -p COM5 glass_deck_hud_m1
```

(Or just open the `.ino` in the Arduino IDE, pick **Arduino Uno** + **COM5**, and upload.)

## What you should see
A title row (`ROBOT 02` left, `ARMED` right), a divider, and four menu items (`SPIN / PATROL /
RETURN / HALT`). The `>` caret blinks and the selection auto-cycles every ~1.2 s.

**Looking at the bare OLED, the text reads backwards — that's on purpose.** The combiner reflects
the display once, which mirrors it; the sketch pre-mirrors it so it reads correctly *through the
combiner*. Which axis flips depends on how the light path is folded:

| Fold at the combiner | Set in the sketch |
|----------------------|-------------------|
| sideways (display beside the eye line — typical bench layout) | `MIRROR_X 1`, `MIRROR_Y 0` (default) |
| up/down (display above, pointing down — the brow mount from M2 on) | `MIRROR_X 0`, `MIRROR_Y 1` |
| no combiner (looking at the OLED straight on) | both `0` |

If the text still reads wrong through the combiner, flip the other flag and re-upload.

## Then: the optics
Mount OLED -> lens -> combiner per [../docs/OPTICS.md](../docs/OPTICS.md), set the display ~48.8 mm
from an f=50 mm lens, and adjust in fractions of a mm until the menu is sharp at ~1-2 m. Success
criteria are in [../docs/MILESTONES.md](../docs/MILESTONES.md).
