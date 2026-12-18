"""
glass-deck -- mockup CAD (FreeCAD 1.1, headless)

Builds three assemblies and writes them to this folder:
  glass_deck_mockup.FCStd   all three, one App::Part each (open in FreeCAD)
  glass_deck_mockup.step    same, neutral format (opens in SOLIDWORKS / Onshape / Fusion)
  renders/*.png             shaded preview renders with callouts

  GLASSES  -- acetate frame, monocular left-eye glance HUD in the brow (down-fold engine:
              micro-OLED -> lens -> 45 deg combiner -> eye), right-temple counterweight pod.
              Optics sized from docs/OPTICS.md "path to the compact build".
  GAUNTLET -- forearm cuff: main pod (battery, MCU, IMU, wrist screen), forward IR emitter head
              (fist targeting), hardware HALT button, ventral NFC pad, EMG band with electrodes.
  BENCH    -- Milestone 1 rig: 0.96" SSD1306 on a fine-focus sled, f=50 mm plano-convex lens at
              o=48.8 mm, 50/50 plate beamsplitter at 45 deg, eye position, Uno R3.

Run (from anywhere):
  "C:\\Program Files\\FreeCAD 1.1\\bin\\python.exe" build_mockup.py            (~7 min with renders)
  ... build_mockup.py --no-render                       (CAD files only, seconds)
  ... build_mockup.py --only glasses_front.png,bench_m1.png

Units: mm. Axes: X = wearer's right, Y = toward the back of the head (the wearer looks along -Y),
Z = up. It's a mockup: geometry is plausible and to scale, not toleranced for manufacture.
"""
import math
import os
import sys

FC_BIN = r"C:\Program Files\FreeCAD 1.1\bin"
if FC_BIN not in sys.path:
    sys.path.append(FC_BIN)
if hasattr(os, "add_dll_directory"):
    os.add_dll_directory(FC_BIN)

import FreeCAD as App  # noqa: E402
import Part  # noqa: E402
from FreeCAD import Vector as V, Rotation, Placement  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

# ----------------------------------------------------------------------------------------------
# Parameters
# ----------------------------------------------------------------------------------------------
IPD = 64.0                 # interpupillary distance
EYE_IMG_DIST = 2000.0      # virtual image distance (mm) -- OPTICS.md target

# Compact build (glasses): 0.39" micro-OLED, ~20 deg horizontal FOV (OPTICS.md example)
MICRO_W = 8.6              # active width of a 0.39" micro-OLED
GLASSES_FOV_DEG = 20.0
O_COMPACT = MICRO_W / (2 * math.tan(math.radians(GLASSES_FOV_DEG) / 2))   # display->lens
F_COMPACT = 1.0 / (1.0 / O_COMPACT - 1.0 / EYE_IMG_DIST)                     # lens focal length

# Bench (M1): 0.96" SSD1306, f = 50 mm (OPTICS.md recommended)
SSD_W, SSD_H = 21.74, 10.86
F_BENCH = 50.0
O_BENCH = 1.0 / (1.0 / F_BENCH + 1.0 / EYE_IMG_DIST)                        # 48.78 mm
BENCH_FOV_DEG = math.degrees(SSD_W / O_BENCH)


# ----------------------------------------------------------------------------------------------
# Geometry helpers
# ----------------------------------------------------------------------------------------------
def box(lx, ly, lz, c=(0, 0, 0)):
    """Box of size lx,ly,lz centred on c."""
    return Part.makeBox(lx, ly, lz, V(c[0] - lx / 2, c[1] - ly / 2, c[2] - lz / 2))


def rbox(lx, ly, lz, r, c=(0, 0, 0)):
    """Box with every edge filleted."""
    b = box(lx, ly, lz, c)
    r = min(r, min(lx, ly, lz) / 2 - 0.01)
    return b.makeFillet(r, b.Edges) if r > 0.05 else b


def edges_along(shape, axis):
    out = []
    for e in shape.Edges:
        if len(e.Vertexes) != 2:
            continue
        d = e.Vertexes[1].Point - e.Vertexes[0].Point
        comp = [abs(d.x), abs(d.y), abs(d.z)]
        if comp[axis] > 1e-6 and sum(comp) - comp[axis] < 1e-6:
            out.append(e)
    return out


def rrect(lx, ly, lz, r, axis, c=(0, 0, 0)):
    """Box whose 4 edges parallel to `axis` (0=x,1=y,2=z) are rounded: a rounded-rect plate."""
    b = box(lx, ly, lz, c)
    return b.makeFillet(r, edges_along(b, axis))


def cyl(r, h, base, d):
    return Part.makeCylinder(r, h, V(*base), V(*d))


def tube(r_out, r_in, h, base, d):
    return cyl(r_out, h, base, d).cut(cyl(r_in, h + 0.2, tuple(b - 0.1 * x for b, x in zip(base, d)), d))


def ray(points, r=0.35):
    """Thin polyline of cylinders -- used for light paths and wires."""
    segs = []
    for a, b in zip(points[:-1], points[1:]):
        va, vb = V(*a), V(*b)
        L = (vb - va).Length
        if L < 1e-6:
            continue
        segs.append(Part.makeCylinder(r, L, va, vb - va))
        segs.append(Part.makeSphere(r, vb))
    out = segs[0]
    for s in segs[1:]:
        out = out.fuse(s)
    return out


def moved(shape, rot_axis=None, deg=0.0, about=(0, 0, 0), to=(0, 0, 0)):
    s = shape.copy()
    if rot_axis is not None and deg:
        s.rotate(V(*about), V(*rot_axis), deg)
    s.translate(V(*to))
    return s


def plano_convex(dia, center_t, f, base, d, n=1.5):
    """Plano-convex lens: flat disc + spherical cap, convex side toward +d."""
    R = (n - 1.0) * f
    r = dia / 2
    sag = R - math.sqrt(max(R * R - r * r, 0.0))
    dvec = V(*d)
    dvec.normalize()
    flat = Part.makeCylinder(r, center_t, V(*base), dvec)
    cap_base = V(*base) + dvec * center_t
    sphere_c = cap_base + dvec * (sag - R)
    cap = Part.makeSphere(R, sphere_c).common(Part.makeCylinder(r, sag + 0.01, cap_base, dvec))
    return flat.fuse(cap)


# Every part: (name, shape, colour, alpha, label-or-None)
# ----------------------------------------------------------------------------------------------
# GLASSES
# ----------------------------------------------------------------------------------------------
def build_glasses():
    P = []
    ACETATE = "#2b2b30"
    FT = 6.0                                    # frame front thickness (Y)
    EW, EH = 54.0, 42.0                         # rim outer size per eye
    OW, OH = 46.0, 34.0                         # lens opening
    ez = 2.0                                    # eye-rim centre height

    front = None
    for sx in (-1, 1):
        rim = rrect(EW, FT, EH, 12.0, 1, (sx * IPD / 2, FT / 2, ez))
        front = rim if front is None else front.fuse(rim)
    front = front.fuse(box(14, FT, 7, (0, FT / 2, ez + 10)))                  # bridge
    brow = rrect(2 * (IPD / 2 + EW / 2) - 6, FT, 9, 3.0, 1, (0, FT / 2, ez + EH / 2 - 4.5))
    front = front.fuse(brow)                                                   # thick brow bar
    for sx in (-1, 1):
        end = rbox(8, 12, 12, 2.0, (sx * (IPD / 2 + EW / 2 + 2), 5, ez + 12))
        front = front.fuse(end)                                                # end pieces
    for sx in (-1, 1):
        front = front.cut(rrect(OW, FT + 4, OH, 9.0, 1, (sx * IPD / 2, FT / 2, ez)))
    P.append(("Frame front (acetate)", front, ACETATE, 1.0, None))

    for sx, nm in ((-1, "Lens L"), (1, "Lens R")):
        P.append((nm, rrect(OW + 1, 2.0, OH + 1, 9.0, 1, (sx * IPD / 2, 3.0, ez)), "#bcd7e8", 0.18, None))

    # temples: straight arm + ear bend
    tx = IPD / 2 + EW / 2 + 3.5
    for sx, nm in ((-1, "Temple L"), (1, "Temple R")):
        arm = rbox(4.0, 100, 8.5, 1.6, (sx * tx, 10 + 50, ez + 12))
        bend = rbox(4.0, 38, 7.5, 1.6, (0, 19, 0))
        bend = moved(bend, (1, 0, 0), -35, (0, 0, 0), (sx * tx, 108, ez + 12 - 2))
        P.append((nm, arm.fuse(bend), ACETATE, 1.0, None))

    # --- HUD engine, left eye, upper-outer corner, down-fold --------------------------------
    cx, cy, cz = -IPD / 2 - 13.0, 10.8, ez + 11.0          # combiner centre
    comb = moved(box(9.0, 9.0, 0.8), (1, 0, 0), -45)      # normal -> (0,1,1)/sqrt2
    P.append(("Combiner 50/50 (L)", moved(comb, to=(cx, cy, cz)), "#7fe3ff", 0.45,
              "45 deg combiner\n(upper-outer corner, glance up)"))
    lens_z = cz + 6.5
    P.append(("HUD lens (L)", plano_convex(9.0, 1.0, F_COMPACT, (cx, cy, lens_z), (0, 0, 1)),
              "#9fd8ff", 0.6, None))
    oled_z = lens_z + O_COMPACT
    oled = box(11.6, 9.4, 1.8, (cx, cy, oled_z + 0.9))
    P.append(("Micro-OLED 0.39in", oled, "#101014", 1.0,
              f"0.39in micro-OLED\nfacing down, o = {O_COMPACT:.1f} mm"))
    P.append(("Micro-OLED active area", box(MICRO_W, 4.9, 0.2, (cx, cy, oled_z - 0.05)), "#33ff88", 1.0, None))
    P.append(("Driver flex", box(6, 4, 0.3, (cx + 7, cy, oled_z + 2.2)), "#c98a2b", 1.0, None))
    hz0, hz1 = cz - 5.5, oled_z + 4.5
    housing = rbox(16, 11.5, hz1 - hz0, 3.0, (cx, cy, (hz0 + hz1) / 2))
    housing = housing.cut(box(12, 20, 9.5, (cx, cy + 3, cz)))                 # combiner window
    P.append(("Optical engine housing", housing, "#3a3a44", 0.22,
              f"rigid optical block (display+lens+combiner)\nstands {hz1 - (ez + EH / 2):.0f} mm above the brow"))
    eye_back = cy + 7.5
    P.append(("HUD light path", ray([(cx, cy, oled_z), (cx, cy, cz), (cx, eye_back + 1, cz)], 0.3),
              "#ffd23f", 1.0, None))

    # --- right-temple counterweight pod (BLE board + small cell) ----------------------------
    pod_c = (tx + 4.8, 74, ez + 11.0)
    P.append(("Counterweight pod (R)", rbox(6.5, 36, 13, 2.8, pod_c), "#3a3a44", 0.3,
              "R-temple pod: BLE SoC +\ncell (counterweight)"))
    P.append(("BLE module", box(1.6, 16, 10, (pod_c[0] - 1.4, pod_c[1] - 7, pod_c[2])), "#1f7a3a", 1.0, None))
    P.append(("Glasses cell", box(3.0, 14, 10, (pod_c[0] + 1.2, pod_c[1] + 8, pod_c[2])), "#b8b8c0", 1.0, None))
    P.append(("Brow flex (L engine <-> R pod)",
              ray([(cx + 7, cy, oled_z + 2.2), (cx + 7, FT + 0.6, ez + EH / 2 - 3),
                   (tx - 2.5, FT + 0.6, ez + EH / 2 - 3), (tx - 2.5, 20, ez + 13), (pod_c[0] - 2, 60, pod_c[2])], 0.5),
              "#c98a2b", 1.0, None))

    # eyes for reference
    for sx in (-1, 1):
        P.append((f"Eye ref {'L' if sx < 0 else 'R'}", Part.makeSphere(12, V(sx * IPD / 2, eye_back + 12, ez)),
                  "#f2efe8", 0.35, None))
    return P


# ----------------------------------------------------------------------------------------------
# GAUNTLET  (forearm along +X, wrist at x=0, palm down, dorsal side = +Z)
# ----------------------------------------------------------------------------------------------
def build_gauntlet():
    P = []
    L, RW, RE = 250.0, 28.0, 42.0

    def rf(x):                                            # forearm radius at x
        return RW + (RE - RW) * x / L

    P.append(("Forearm (ref)", Part.makeCone(RW, RE, L, V(0, 0, 0), V(1, 0, 0)), "#d9b99b", 0.28, None))
    P.append(("Fist (ref)", rbox(78, 88, 56, 20, (-40, 0, -2)), "#d9b99b", 0.28, None))

    x0, x1 = 12.0, 190.0
    outer = Part.makeCone(rf(x0) + 4, rf(x1) + 4, x1 - x0, V(x0, 0, 0), V(1, 0, 0))
    inner = Part.makeCone(rf(x0) + 1, rf(x1) + 1, x1 - x0 + 2, V(x0 - 1, 0, 0), V(1, 0, 0))
    shell = outer.cut(inner).common(box(400, 200, 200, (100, 0, 100 - 14)))   # keep dorsal ~240 deg
    P.append(("Cuff shell", shell, "#23232a", 1.0, None))

    for xs, nm in ((38.0, "Strap wrist"), (165.0, "Strap / EMG band")):
        ring = Part.makeCone(rf(xs) + 3, rf(xs + 22) + 3, 22, V(xs, 0, 0), V(1, 0, 0)).cut(
            Part.makeCone(rf(xs) + 0.6, rf(xs + 22) + 0.6, 24, V(xs - 1, 0, 0), V(1, 0, 0)))
        P.append((nm, ring, "#4a4f57", 1.0, None))

    # main pod, saddled onto the cuff
    px0, px1 = 52.0, 136.0
    pc = ((px0 + px1) / 2, 0, rf((px0 + px1) / 2) + 11)
    pod = rbox(px1 - px0, 50, 24, 6, pc)
    pod = pod.cut(Part.makeCone(rf(0) + 3.8, rf(L) + 3.8, L, V(0, 0, 0), V(1, 0, 0)))
    P.append(("Deck pod", pod, "#2e3440", 0.3, "deck pod: MCU + IMU +\nLiPo (all power on the wrist)"))
    top = pc[2] + 12
    P.append(("LiPo 603450", box(50, 34, 6, (pc[0] + 4, 0, top - 14.5)), "#b8b8c0", 1.0, None))
    P.append(("MCU board (ESP32-S3 / nRF52)", box(42, 26, 1.6, (pc[0] - 2, 0, top - 9.5)), "#1f7a3a", 1.0, None))
    P.append(("IMU", box(4, 4, 1.2, (pc[0] + 12, 6, top - 8.1)), "#111", 1.0, None))
    P.append(("MCU module can", box(18, 14, 3, (pc[0] - 10, -3, top - 7.2)), "#9aa0a6", 1.0, None))
    P.append(("Wrist screen", box(30, 28, 1.2, (pc[0] - 18, 0, top - 0.4)), "#0b1a14", 1.0, "1.3in wrist screen"))
    P.append(("Wrist screen glow", box(24, 22, 0.2, (pc[0] - 18, 0, top + 0.9)), "#33ff88", 1.0, None))

    # hardware HALT button
    hb = (px1 - 16, 0, top)
    P.append(("HALT guard", tube(10, 7.2, 4.5, hb, (0, 0, 1)), "#f2c200", 1.0, None))
    P.append(("HALT button", cyl(6.8, 5.5, hb, (0, 0, 1)).fuse(Part.makeSphere(6.8, V(hb[0], 0, hb[2] + 3.6)).common(
        cyl(7, 7, (hb[0], 0, hb[2] + 5.5), (0, 0, 1)))), "#e0262b", 1.0, "HALT (hardware broadcast)"))

    # forward emitter head: point to lock
    ex = 26.0
    ez_ = rf(ex) + 9
    head = rbox(26, 34, 15, 4, (ex + 8, 0, ez_))
    head = head.cut(Part.makeCone(rf(0) + 3.8, rf(L) + 3.8, L, V(0, 0, 0), V(1, 0, 0)))
    P.append(("Emitter head", head, "#2e3440", 1.0, "targeting head: IR blaster +\nIR rx, aims where you point"))
    for yy in (-9, 0, 9):
        led = cyl(2.5, 3.2, (ex - 5, yy, ez_ + 1.5), (-1, 0, 0)).fuse(Part.makeSphere(2.5, V(ex - 8.2, yy, ez_ + 1.5)))
        P.append((f"IR LED {yy:+d}", led, "#3a2a60", 1.0, None))
    P.append(("IR receiver window", box(1, 8, 5, (ex - 5.3, 0, ez_ - 4.2)), "#111", 1.0, None))
    P.append(("IR beam (aim)", ray([(ex - 10.7, 0, ez_ + 1.5), (-160, 0, ez_ + 1.5)], 0.5), "#b07cff", 0.55, None))

    # ventral NFC pad at the wrist
    nz = -(rf(26) + 3.5)
    P.append(("NFC pad", rbox(32, 34, 4, 3, (26, 0, nz)), "#23232a", 1.0, "NFC pad (palm side: tap tags)"))
    P.append(("NFC coil", tube(12, 10, 0.6, (26, 0, nz - 2.2), (0, 0, -1)), "#c98a2b", 1.0, None))

    # EMG electrodes on the flexor side, under the EMG band
    xe = 176.0
    for ang in (-60.0, -90.0, -120.0):
        a = math.radians(ang)
        d = (0, math.cos(a), math.sin(a))
        r0 = rf(xe) - 0.2
        base = (xe, d[1] * r0, d[2] * r0)
        P.append((f"EMG electrode {int(ang)}", cyl(6, 1.4, base, d), "#c0c4cc", 1.0, None))
    P.append(("EMG amp", rbox(26, 18, 6, 2, (xe, 0, -(rf(xe) + 6.5))), "#2e3440", 1.0,
              "EMG amp + electrodes\n(flex to fire)"))
    return P


# ----------------------------------------------------------------------------------------------
# BENCH -- Milestone 1  (optical axis along +X, eye on +Y side, world toward -Y)
# ----------------------------------------------------------------------------------------------
def build_bench():
    P = []
    H = 70.0                                     # optical axis height
    x_oled = 60.0
    x_lens = x_oled + O_BENCH
    x_comb = x_lens + 30.0
    eye_y = 32.0

    bb = box(300, 160, 12.7, (150, 0, -6.35))
    for i in range(12):
        for j in range(6):
            bb = bb.cut(cyl(3.2, 14, (12.5 + 25 * i, -62.5 + 25 * j, -13.5), (0, 0, 1)))
    P.append(("Breadboard 300x160", bb, "#3b3f46", 1.0, None))
    rail = box(205, 20, 20, (122.5, 0, 10)).cut(box(207, 6, 8, (122.5, 0, 17)))
    P.append(("Rail (2020)", rail, "#a9b0b8", 1.0, None))

    def sled(x, h_top, nm):
        s = box(24, 30, 8, (x, 0, 24)).fuse(box(24, 6, h_top - 28, (x, 0, 28 + (h_top - 28) / 2)))
        P.append((nm, s, "#e8e8ea", 1.0, None))

    # OLED on fine-focus sled
    sled(x_oled - 4, H - 10, "OLED sled (printed)")
    pcb = box(1.6, 27.3, 27.8, (x_oled - 2.6, 0, H + 1.5))
    glass = box(1.4, 26.0, 14.5, (x_oled - 0.7, 0, H))
    act = box(0.2, SSD_W, SSD_H, (x_oled + 0.05, 0, H))
    P.append(("SSD1306 PCB", pcb, "#1d4fa0", 1.0, None))
    P.append(("SSD1306 glass", glass, "#101014", 1.0, None))
    P.append(("SSD1306 active area", act, "#33ff88", 1.0,
              f"0.96in SSD1306\n(MIRROR_X 1 for this fold)"))
    for k in range(4):
        P.append((f"Header pin {k}", box(2.5, 2.5, 6, (x_oled - 4, -3.81 + 2.54 * k, H + 17)), "#d4af37", 1.0, None))
    P.append(("Focus lead screw M3", cyl(1.5, x_oled - 4 - 30, (30, 0, 26), (1, 0, 0)), "#9aa0a6", 1.0, None))
    P.append(("Focus end block", box(10, 30, 22, (25, 0, 31)), "#e8e8ea", 1.0, None))
    knob = cyl(9, 8, (12, 0, 26), (1, 0, 0))
    for k in range(12):
        a = 2 * math.pi * k / 12
        knob = knob.cut(cyl(1.2, 10, (11, 9.4 * math.cos(a), 26 + 9.4 * math.sin(a)), (1, 0, 0)))
    P.append(("Focus knob", knob, "#d23a2a", 1.0, "fine-focus knob\n(~2.4 mm = 1 m..inf)"))

    # lens
    sled(x_lens, H - 17, "Lens sled (printed)")
    P.append(("Lens cell", tube(19, 13, 8, (x_lens - 4, 0, H), (1, 0, 0)), "#e8e8ea", 1.0, None))
    P.append(("Lens f50 plano-convex", plano_convex(25.0, 1.8, F_BENCH, (x_lens - 2.5, 0, H), (1, 0, 0)),
              "#9fd8ff", 0.55, f"f = 50 mm lens\no = {O_BENCH:.1f} mm from OLED"))

    # combiner
    sled(x_comb, H - 15, "Combiner sled (printed)")
    plate = moved(box(1.0, 30, 30), (0, 0, 1), -45)
    P.append(("Beamsplitter 50/50", moved(plate, to=(x_comb, 0, H)), "#7fe3ff", 0.4,
              "50/50 plate beamsplitter\nat 45 deg"))
    clip = moved(box(4, 34, 6), (0, 0, 1), -45, to=(x_comb, 0, H - 17.5))
    P.append(("Combiner clip", clip, "#e8e8ea", 1.0, None))

    # eye + light paths
    P.append(("Eye position (ref)", Part.makeSphere(12, V(x_comb, eye_y + 12, H)), "#f2efe8", 0.45,
              "eye ~30 mm from combiner"))
    P.append(("Display light path", ray([(x_oled, 0, H), (x_comb, 0, H), (x_comb, eye_y, H)], 0.45),
              "#ffd23f", 1.0, None))
    P.append(("World light path", ray([(x_comb, -150, H + 4), (x_comb, eye_y, H + 4)], 0.45),
              "#58c46d", 0.85, None))

    # Uno R3 + jumpers
    ux, uy = 236.0, -45.0
    P.append(("Arduino Uno R3", box(68.6, 53.4, 1.6, (ux, uy, 9.8)), "#0f7b8a", 1.0, "Uno R3 (COM5)\nA4=SDA  A5=SCL"))
    P.append(("Uno USB-B", box(16, 12, 11, (ux - 30, uy + 12, 16)), "#c0c4cc", 1.0, None))
    P.append(("Uno headers", box(52, 2.5, 8.5, (ux, uy + 24.5, 14.9)).fuse(box(44, 2.5, 8.5, (ux + 4, uy - 24.5, 14.9))),
              "#111", 1.0, None))
    for x in (ux - 30, ux + 30):
        for y in (uy - 22, uy + 22):
            P.append((f"Standoff {x:.0f},{y:.0f}", cyl(2.5, 9, (x, y, 0), (0, 0, 1)), "#d4af37", 1.0, None))
    wire_cols = ["#e0262b", "#111111", "#1d6fe0", "#f2c200"]   # VCC GND SDA SCL
    for k, col in enumerate(wire_cols):
        y0 = -3.81 + 2.54 * k
        P.append((f"Jumper {k}", ray([(x_oled - 4, y0, H + 20), (x_oled - 4, y0, H + 36 + 2 * k),
                                      (ux - 10 + 4 * k, y0 - 20, H + 36 + 2 * k), (ux - 10 + 4 * k, uy - 24.5, 22)], 0.7),
                  col, 1.0, None))
    return P


# ----------------------------------------------------------------------------------------------
# Document + export
# ----------------------------------------------------------------------------------------------
ASSEMBLIES = [
    ("Glasses", build_glasses, (0, 0, 0)),
    ("Gauntlet", build_gauntlet, (0, 260, -40)),
    ("Bench_M1", build_bench, (-150, -330, -120)),
]


def safe(n):
    return "".join(ch if ch.isalnum() else "_" for ch in n)


def main():
    doc = App.newDocument("glass_deck_mockup")
    built = {}
    step_objs = []
    for name, fn, offset in ASSEMBLIES:
        parts = fn()
        built[name] = parts
        grp = doc.addObject("App::Part", name)
        grp.Placement = Placement(V(*offset), Rotation())
        for pname, shape, col, alpha, _ in parts:
            o = doc.addObject("Part::Feature", safe(f"{name}_{pname}"))
            o.Label = pname
            o.Shape = shape
            grp.addObject(o)
        step_objs.append(grp)
    doc.recompute()
    fcstd = os.path.join(HERE, "glass_deck_mockup.FCStd")
    doc.saveAs(fcstd)

    import Import
    Import.export(step_objs, os.path.join(HERE, "glass_deck_mockup.step"))

    print(f"compact HUD: o = {O_COMPACT:.2f} mm, f = {F_COMPACT:.2f} mm (FOV {GLASSES_FOV_DEG} deg)")
    print(f"bench: o = {O_BENCH:.2f} mm, FOV = {BENCH_FOV_DEG:.1f} deg")
    for name, parts in built.items():
        print(name, len(parts), "parts")

    if "--no-render" not in sys.argv:
        import render
        only = None
        if "--only" in sys.argv:
            only = sys.argv[sys.argv.index("--only") + 1].split(",")
        render.render_all(built, os.path.join(HERE, "renders"), only)


if __name__ == "__main__":
    main()
