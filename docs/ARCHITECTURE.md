# Architecture

## The split: thin-client glasses, host gauntlet

```
┌─ GLASSES (dumb terminal) ─┐        ┌─ GAUNTLET (the deck / OS) ──────────┐
│ micro-OLED + corner prism │        │ compute + state machine ("the OS")  │
│ BLE receiver              │◄─BLE──►│ big rechargeable battery            │
│ coin-scale battery        │ frames │ IMU + EMG  -> gesture engine        │
│ (optional glance sensor)  │ /events│ radios OUT: IR / ESP-NOW / BLE / NFC│
│ counterweight (R temple)  │        │ (optional small wrist screen)       │
└───────────────────────────┘        └─────────────────────────────────────┘
        displays INTENT                        EXECUTES the command
```

The glasses render frames and report glances. The gauntlet runs the menu, reads gestures, and is
the only thing that actually transmits a command to a device.

## Device responsibilities

| | Glasses (terminal) | Gauntlet (deck) |
|---|---|---|
| Compute | minimal (draw frames) | state machine / "OS", gesture engine |
| Power | coin-scale, sips power | main rechargeable battery |
| Input | optional glance/proximity | IMU (wrist pose/flick) + EMG (forearm flex) |
| Output | monocular HUD | IR blaster, ESP-NOW, BLE, NFC |
| Job | show intent | execute command on an owned device |

Keeping compute off the face is what lets the glasses be small, light, and discreet.

## The link (gauntlet <-> glasses)
Short BLE hop carrying tiny payloads. The glasses are a BLE peripheral; the gauntlet is the host.

**Gauntlet -> glasses (render):** a compact frame description, e.g.
```
{ "title":"ROBOT 02", "lines":["> SPIN","  PATROL","  RETURN"], "state":"ARMED", "ttl_ms":4000 }
```
**Glasses -> gauntlet (events):** `GLANCE_UP`, `GLANCE_AWAY`, `WAKE`, `BTN` (if any).

Design rules:
- Payloads are a few bytes/short JSON — never a pixel stream. Glasses own the font/rendering.
- Glasses **fail to black** on link loss and re-pair instantly when it returns.
- Updates are sent on change; the HUD sleeps black between glances (power + comfort).

## Gesture -> intent -> command pipeline (lives on the gauntlet)
```
sensors            recognition          UI state             command
IMU + EMG   ->   gesture classifier  -> menu / selection  -> radio TX to owned device
(point)          (flick / flex /        (what the glasses     (IR code, ESP-NOW packet,
                  tilt)                  echo as "intent")      BLE write, NFC trigger)
```
- **Point** (arm) selects a target, **tilt/flick** (wrist) scrolls the menu, **flex** (EMG) fires.
- Every step is echoed to the glasses so you *see* the intent before it executes.
- Start with crude thresholds for gesture detection; add a small classifier later. This is the
  hardest software part — separating a deliberate flick/flex from ordinary arm motion.

## Command layer — owned devices only
| Channel | Talks to | Example |
|---|---|---|
| IR blaster | your IR appliances | turn your TV/AC off |
| ESP-NOW | your ESP32 robots / prop nodes | `ROBOT 02: SPIN`, `ALL UNITS: HALT` |
| BLE | your smart bulbs/speakers | toggle a bulb you own |
| NFC | tagged objects you placed | tap to run a scripted sequence |

Nothing here forces its way into a device it doesn't own. Each channel is a language the device
*broadcasts* — that is the whole legality.

## Safety (build in from the start)
- **HALT is hardware.** A broadcast `HALT` cuts motor power on robots via a hardwired path, not a
  software flag.
- **Failsafe on signal loss.** A robot that hasn't heard from the deck in ~1-2 s stops on its own.
- **Ramp into motion** near people; a servo snapping to a pose can pinch.
- **Battery:** protected LiPo + proper charge IC, fully enclosed. The big cell lives on the wrist,
  never near the face.

## Open decisions
1. **Targeting — eyes vs. fist.**
   - *Eyes:* IR receiver / tiny camera on the glasses sees what you look at. Natural, but adds
     hardware to the thing we want discreet.
   - *Fist:* targeting sensor on the gauntlet; you point your arm. Keeps glasses pure; "point to
     lock, flex to fire" is the better theater. **Leaning this way.**
2. **OS depth — MCU vs. Linux.**
   - *MCU* (nRF52 / ESP32-S3): menu + gesture + command engine. Low power, all-day. Enough for
     everything above. **Start here.**
   - *Linux* (Pi Zero 2 / Luckfox / Milk-V): a real OS with room for on-board computer vision.
     Heavier/hungrier; graduate to it only if targeting needs vision.
