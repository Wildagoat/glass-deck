"""Shaded matplotlib previews of the glass-deck mockup (called by build_mockup.py)."""
import os

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import to_rgb  # noqa: E402
from mpl_toolkits.mplot3d import proj3d  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

BG = "#f4f2ee"

# (assembly, file, elev, azim, title, zoom, {label prefix: (fig x, fig y)} callout overrides)
VIEWS = [
    ("Glasses", "glasses_front.png", 16, -122, "Glasses: front 3/4 (wearer's left side)", 1.12,
     {"0.39in": (0.30, 0.80), "rigid": (0.16, 0.55), "45 deg": (0.22, 0.25), "R-temple": (0.85, 0.72)}),
    ("Glasses", "glasses_eyeside.png", 22, 118, "Glasses: eye side, left HUD engine + right counterweight pod", 1.12,
     {"0.39in": (0.80, 0.86), "rigid": (0.88, 0.66), "45 deg": (0.86, 0.36), "R-temple": (0.14, 0.66)}),
    ("Gauntlet", "gauntlet_dorsal.png", 30, -128, "Gauntlet (the deck): dorsal 3/4", 1.18,
     {"HALT": (0.80, 0.86), "1.3in": (0.42, 0.88), "deck pod": (0.86, 0.66), "targeting": (0.20, 0.72),
      "NFC": (0.30, 0.16), "EMG": (0.86, 0.32)}),
    ("Gauntlet", "gauntlet_ventral.png", -36, -70, "Gauntlet: palm side (NFC pad, EMG band)", 1.18,
     {"HALT": (0.80, 0.88), "1.3in": (0.45, 0.90), "deck pod": (0.86, 0.70), "targeting": (0.18, 0.72),
      "NFC": (0.30, 0.16), "EMG": (0.86, 0.30)}),
    ("Bench_M1", "bench_m1.png", 32, 62, "Milestone 1 bench rig, true f = 50 mm geometry", 1.3,
     {"0.96in": (0.86, 0.80), "f = 50": (0.62, 0.86), "50/50": (0.30, 0.82), "fine-focus": (0.90, 0.52),
      "eye": (0.70, 0.22), "Uno": (0.14, 0.30)}),
]


def _subdivide(T, C, A, lmax):
    """Split long triangles (longest edge first) so painter's-algorithm depth sorting behaves."""
    for _ in range(14):
        e = np.stack([np.linalg.norm(T[:, 1] - T[:, 0], axis=1), np.linalg.norm(T[:, 2] - T[:, 1], axis=1),
                      np.linalg.norm(T[:, 0] - T[:, 2], axis=1)], 1)
        k = e.argmax(1)
        big = e[np.arange(len(T)), k] > lmax
        if not big.any():
            break
        kb = k[big]
        idx = np.stack([kb, (kb + 1) % 3, (kb + 2) % 3], 1)
        R = np.take_along_axis(T[big], idx[:, :, None], 1)
        m = (R[:, 0] + R[:, 1]) / 2
        t1 = np.stack([R[:, 0], m, R[:, 2]], 1)
        t2 = np.stack([m, R[:, 1], R[:, 2]], 1)
        T = np.concatenate([T[~big], t1, t2])
        C = np.concatenate([C[~big], C[big], C[big]])
        A = np.concatenate([A[~big], A[big], A[big]])
    return T, C, A


def _tris(parts, tol):
    tris, cols, alphas, owners = [], [], [], []
    for i, (_, shape, col, alpha, _) in enumerate(parts):
        verts, faces = shape.tessellate(tol)
        if not faces:
            continue
        P = np.array([[v.x, v.y, v.z] for v in verts])
        T = P[np.array(faces)]
        tris.append(T)
        cols.append(np.repeat(np.array(to_rgb(col))[None, :], len(T), 0))
        alphas.append(np.full(len(T), alpha))
        owners.append(np.full(len(T), i))
    return np.concatenate(tris), np.concatenate(cols), np.concatenate(alphas), np.concatenate(owners)


def render_view(parts, path, elev, azim, title, zoom=1.2, label_pos=None):
    allpts = np.concatenate([np.array([[v.x, v.y, v.z] for v in s.tessellate(5.0)[0]]) for _, s, *_ in parts])
    lo, hi = allpts.min(0), allpts.max(0)
    tol = max(float(np.linalg.norm(hi - lo)) / 900.0, 0.08)
    T, C, A, _ = _tris(parts, tol)
    T, C, A = _subdivide(T, C, A, float(np.linalg.norm(hi - lo)) / 40.0)

    e, a = np.radians(elev), np.radians(azim)
    cam = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    key = cam + np.array([0.35, -0.25, 0.9])
    key /= np.linalg.norm(key)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    shade = 0.38 + 0.47 * np.abs(n @ key) + 0.15 * np.abs(n @ cam)
    fc = np.clip(C * shade[:, None], 0, 1)
    fc = np.concatenate([fc, A[:, None]], 1)

    fig = plt.figure(figsize=(13, 8.5), dpi=140, facecolor=BG)
    ax = fig.add_axes([0, 0, 1, 0.94], projection="3d", facecolor=BG)
    ax.add_collection3d(Poly3DCollection(T, facecolors=fc, edgecolors=fc, linewidths=0.05))
    span = hi - lo
    pad = span.max() * 0.04
    ax.set_xlim(lo[0] - pad, hi[0] + pad)
    ax.set_ylim(lo[1] - pad, hi[1] + pad)
    ax.set_zlim(lo[2] - pad, hi[2] + pad)
    ax.set_box_aspect(span + 2 * pad, zoom=zoom)
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    fig.text(0.02, 0.965, title, fontsize=15, weight="bold", color="#222")
    fig.text(0.02, 0.94, "glass-deck mockup CAD  ·  mm  ·  build_mockup.py", fontsize=9, color="#666")

    label_pos = label_pos or {}
    if True:
        fig.canvas.draw()
        M = ax.get_proj()
        cx2, cy2 = 0.5, 0.47
        placed = []
        for _, shape, _, _, lab in parts:
            if not lab:
                continue
            bb = shape.BoundBox
            p = np.array([bb.Center.x, bb.Center.y, bb.Center.z])
            x2, y2, _ = proj3d.proj_transform(*p, M)
            fx, fy = fig.transFigure.inverted().transform(ax.transData.transform((x2, y2)))
            dx, dy = fx - cx2, fy - cy2
            norm = np.hypot(dx, dy) or 1.0
            tx, ty = fx + 0.17 * dx / norm, fy + 0.15 * dy / norm
            for (px, py) in placed:                  # nudge apart overlapping callouts
                if abs(px - tx) < 0.14 and abs(py - ty) < 0.06:
                    ty += 0.065 if ty >= py else -0.065
            tx, ty = min(max(tx, 0.08), 0.92), min(max(ty, 0.05), 0.9)
            for pref, pos in label_pos.items():
                if lab.startswith(pref):
                    tx, ty = pos
            placed.append((tx, ty))
            ax.annotate(lab, xy=(x2, y2), xycoords="data", xytext=(tx, ty), textcoords="figure fraction",
                        fontsize=9, ha="center", va="center", color="#111",
                        bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="#999", lw=0.6, alpha=0.95),
                        arrowprops=dict(arrowstyle="-", color="#555", lw=0.8, shrinkA=0, shrinkB=2))
    fig.savefig(path, facecolor=BG)
    plt.close(fig)
    print("wrote", path)


def render_all(built, outdir, only=None):
    os.makedirs(outdir, exist_ok=True)
    for asm, fname, elev, azim, title, zoom, label_pos in VIEWS:
        if only and fname not in only:
            continue
        render_view(built[asm], os.path.join(outdir, fname), elev, azim, title, zoom, label_pos)
