# Optics — monocular left-eye HUD

## Locked parameters
- **Monocular**, over the **left (dominant) eye**.
- **Upper corner** of the lens — a *glance* HUD. Central vision stays clear; you look up to read.
  This is what makes it both discreet (no screen over the eye) and comfortable.
- **Glance-to-wake:** HUD sleeps black, shows for a few seconds, sleeps again. (Power + the right
  way to use a monocular display without eye fatigue.)
- **Bench display:** 0.96" SSD1306 OLED. Swap to a micro-OLED for the compact build (same math,
  smaller numbers).

## How the image reaches the eye — the combiner
You do not project onto the lens like a screen (the eye can't focus 2 cm away, and a diffuse image
washes out). You magnify the tiny display into a **virtual image** a meter or two away and fold it
into the eye with a **combiner** — a partially reflective surface that also passes the real world.

DIY-friendly layout (flat beamsplitter + a separate lens):
```
 display ──► lens ──►  ╲ combiner (50/50 beamsplitter, ~45 deg)
 (emissive)  (magnify   ╲
              + focus)   ╲──► into the eye
 world ───────────────────╲──► also reaches the eye
```
- The **lens** does the optical work (magnify + set focus distance).
- The **combiner** just reflects the display path toward the eye and passes the world. A flat
  **50/50 plate beamsplitter** is the bright, easy starting point.
- Emissive OLED is essential: black pixels emit nothing, so they read as *transparent* in the
  overlay. (Backlit LCD's "black" is a glowing gray panel — don't use it.)

## The display (bench)
0.96" SSD1306, 128x64, I2C. Active area ~ **21.74 mm (W) x 10.86 mm (H)**. Call the width `w`.

## The governing math
Single plano-convex lens used as a magnifier. Put the display *just inside* the focal point `f`.

Thin-lens (Cartesian; display at distance `o` from lens, virtual image at distance `v`):
```
1/v = 1/f - 1/o        (o < f  ->  v negative  ->  upright, magnified, virtual image)
```
Two design shortcuts:
```
angular FOV (horizontal) ~= w / o        (radians, small-angle)
image apparent distance  ~= |v|
magnification |m|         = |v| / o
```
So: **the lens sets focus distance; the display size sets how long the assembly must be for a
given FOV.** Making it compact later is really "shrink the display and re-run this."

## Bench design — pick `f`, target image ~2 m

Targeting a comfortable image distance of ~2 m (`v = -2000 mm`), with `w = 21.74 mm`:

| lens f | object dist `o` | horiz FOV `w/o` | mag |m| | notes |
|-------:|----------------:|----------------:|-------:|-------|
| 25 mm  | 24.69 mm        | ~50 deg         | ~81x   | big FOV, very short path, touchy focus |
| 40 mm  | 39.22 mm        | ~32 deg         | ~51x   | middle ground |
| **50 mm** | **48.78 mm** | **~25 deg**     | **~41x** | **recommended bench starting point** |

**Recommended bench build: f ≈ 45-50 mm.** A Google Cardboard aspheric lens (~45 mm fl, 25 mm dia,
a few dollars) is a great cheap match. With f = 50 mm:
- Display at **o ≈ 48.8 mm** from the lens -> image at ~2 m.
- FOV ≈ **25 deg x 13 deg** (horizontal x vertical). Easily readable for a menu.
- Magnification ≈ 41x (a 21.7 mm display becomes a ~0.9 m image at 2 m).

### Focus is sensitive — plan for a fine adjust
With f = 50 mm, the display travel that spans the whole usable focus range is tiny:
- `o = 47.6 mm` -> image at **1 m**
- `o = 48.8 mm` -> image at **2 m**
- `o = 50.0 mm` -> image at **infinity** (collimated, relaxed eye)

That's only ~**2.4 mm of travel** from 1 m to infinity. So the mount needs a **fine focus adjust**
(a screw thread or a sliding dovetail), set once, then **locked**. Don't rely on friction.

## Eyebox / eye relief
- The **eyebox** (how far the eye can move and still see the full image) is small — a few mm with a
  25 mm lens. This is why alignment dominates robustness.
- Keep the eye roughly **20-40 mm** from the combiner on the bench; refine when head-mounting.
- The lens clear aperture must be large enough to pass the whole beam footprint to the combiner.

## The rigid optical block
Mount **display + lens + combiner as ONE rigid part** so their relative geometry never drifts (a
drift of <1 mm moves the image off the pupil and the HUD "disappears"). Align the optics *inside*
this block once; the block then clips to the frame with a single adjustment you lock after fitting.

```
  [brow of frame, LEFT side]  ┌ display + lens (points down)
                              │
  lens (upper-left corner) ───╲ combiner ──► left eye glances up to read
  ────────────────────────────────────────  normal view straight ahead
```

## Mounting in a full frame (later milestones)
- Engine lives in the **brow over the left lens**, pointing down into a combiner at the lens's
  upper-left corner.
- **Weight balance:** all mass is on the left, so put the glasses' little BLE board + coin battery
  in the **right temple** as a counterweight. (In the thin-client design the glasses hold almost
  nothing, so this is a small problem — but do it.)
- Use an acetate frame with a **thick brow** to hide the engine and give the combiner a ledge.

## Path to the compact build
Re-run the table with a micro-OLED. Example: a 0.39" OLED (~8 mm wide) at 20 deg FOV needs
`o ≈ 8 / tan(20deg) ... ≈ 23 mm` object distance -> a much shorter, lighter engine. Smaller display
is the whole key to "blend-in." Prove the optics on the 0.96" first, then shrink.
