# glass-deck

A wearable, two-part command system with a cyberpunk "netrunner" feel — built entirely
around hardware you own and interfaces devices openly expose, so every function is legal.

- **Glasses** — normal-looking acetate frame with a **monocular HUD over the left (dominant) eye**,
  in the upper corner, that you **glance up** to read. It is a thin display terminal: it only shows
  what the deck tells it to.
- **Gauntlet ("the deck")** — a forearm unit that holds the compute/OS, the battery, the gesture
  sensing (IMU + EMG), and all the command radios (IR, ESP-NOW, BLE, NFC). It does the actual
  commanding.

The glasses display your *intent*; the gauntlet *executes* it.

## Why split it this way
The moment the glasses stop computing, they stop needing a big battery — which is the only thing
that made them hard to make small and discreet. Compute, power, and gesture input all move to the
wrist, where bulk reads as a normal watch/cuff. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Legal scope (hard boundary)
This system **only commands devices you own** (your robots, your IR appliances, your smart-home
gear, your own ESP-NOW nodes) over channels those devices advertise on purpose. It contains:

- **No RF jamming and no spoofing.** Anything that radiates energy to deny or fake a signal is an
  illegal transmitting device. Not in scope, not in this repo.
- Any RF *sensing* (e.g. spectrum/GPS-integrity awareness) is **receive-only** — listen and
  visualize, never transmit.

That boundary is also what makes it a strong, honest portfolio piece.

## Status
Design phase. Optics spec locked for the bench rig; first build milestone is a clamped bench
prototype that puts sharp, focused text in mid-air. See [docs/MILESTONES.md](docs/MILESTONES.md).
The M1 mock-HUD firmware is written ([bench/](bench/README.md)); the optics parts are next.

### Locked so far
- Monocular, **left eye**, upper-corner **glance HUD** (central vision stays clear)
- Thin-client **glasses** + host **gauntlet** over BLE
- Bench display: **0.96" SSD1306 OLED** (swap to a micro-OLED for the compact build)
- Commands target **owned devices only**

### Open decisions (see ARCHITECTURE.md)
1. **Targeting** — eyes (IR/camera on glasses) vs. fist (IR/camera on gauntlet)
2. **OS depth** — MCU state machine vs. a small Linux board in the gauntlet

## Layout
```
glass-deck/
  README.md              <- you are here
  docs/
    ARCHITECTURE.md      <- two-device split, BLE link, gesture->intent->command, safety
    OPTICS.md            <- monocular left-eye optical design + bench math
    MILESTONES.md        <- staged roadmap + Milestone 1 bench BOM & success criteria
  cad/
    README.md            <- mockup CAD: glasses, gauntlet, M1 bench rig (FreeCAD + STEP + renders)
  bench/
    README.md            <- M1 wiring, libraries, flashing (Uno R3 on COM5)
    glass_deck_hud_m1/   <- M1 mock-HUD sketch for the 0.96" SSD1306
```
