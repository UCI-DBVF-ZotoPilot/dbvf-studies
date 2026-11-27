"""Localization-pattern diagrams for the 50 x 50 mm board: red-LED variant and retro-tape variant.

usage: python -m experiments.diagram_beacon   -> figs/fig16_pattern_led_5cm.png, figs/fig17_pattern_tape_5cm.png
"""
import itertools
import os

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Rectangle

from experiments.analyze import FIG, INK, INK2, SERIES
from mc.beacon import NAMES, P_NOM

FX = 914.0
P = P_NOM * 1000                                     # mm
PLAN_MIN = min(np.hypot(*(P[i, :2] - P[j, :2])) for i, j in itertools.combinations(range(5), 2))   # E-B from above
FLAT_MIN = min(np.hypot(*(P[i, :2] - P[j, :2])) for i, j in itertools.combinations(range(4), 2))   # among A-D
OFF = {0: (8, 8), 1: (-8, 10), 2: (-8, -16), 3: (8, -16), 4: (-8, 12)}
HA = {0: "left", 1: "right", 2: "right", 3: "left", 4: "right"}


def layout(title):
    fig = plt.figure(figsize=(12, 6.4))
    ax = fig.add_axes([0.05, 0.1, 0.56, 0.82])
    tx = fig.add_axes([0.63, 0.1, 0.36, 0.82])
    tx.axis("off")
    ax.set_axisbelow(True)
    ax.add_patch(Rectangle((-25, -25), 50, 50, fc="#1f1f1f", ec=INK, lw=1.5, zorder=1))
    ax.set_xlim(-45, 45); ax.set_ylim(-34, 36); ax.set_aspect("equal")
    ax.set_xticks(range(-25, 26, 5)); ax.set_yticks(range(-25, 26, 5))
    ax.tick_params(labelsize=7); ax.grid(True, color="#e4e3df", lw=0.6)
    ax.set_xlabel("x (mm), board centre = 0"); ax.set_ylabel("y (mm)")
    ax.set_title(title, loc="left", fontsize=9.5)
    for i, j in itertools.combinations(range(4), 2):
        ax.plot(*P[[i, j], :2].T, color="#8a8a8a", lw=0.6, ls=":", zorder=2)
    return fig, ax, tx


def label(ax, k, text):
    x, y = P[k, :2]
    ax.annotate(text, (x, y), xytext=OFF[k], textcoords="offset points", fontsize=7.5, ha=HA[k], color=INK,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9), zorder=6)


def sep_table(tx, size_mm=None):
    head = f"{'height':>8s} {'closest':>8s}" + (f" {'disc':>7s}" if size_mm else "")
    rows = [head]
    for h in (9.144, 5.0, 3.0, 1.0, 0.3):
        r = f"{h:>6g} m {PLAN_MIN * FX / (h * 1000):6.1f} px"
        if size_mm:
            r += f" {size_mm * FX / (h * 1000):5.1f} px"
        rows.append(r)
    tx.text(0, 0.0, "In the image (fx 914 px). Closest pair = E-B,\n19 mm apart seen from above:\n" + "\n".join(rows),
            fontsize=8, family="monospace", va="bottom", color=INK2)


def led():
    fig, ax, tx = layout("50 x 50 mm beacon, red-LED variant (layout v0.2.1): five 660 nm LEDs, one shared code")
    for k, (x, y, z) in enumerate(P):
        c = SERIES[1] if z > 0 else "#e34948"
        ax.add_patch(Rectangle((x - 1.5, y - 1.5), 3, 3, fc=c, ec="white", lw=0.8, zorder=4))
        ax.add_patch(Circle((x, y), 4.2, fc="none", ec=c, lw=0.8, alpha=0.7, zorder=3))
        label(ax, k, f"{NAMES[k]} ({x:+.1f}, {y:+.1f})" + ("  z = +15 mm (post)" if z > 0 else ""))
    ax.text(0, 29, "front: LEDs (OSLON SSL 120 hyper red, 3 x 3 mm); back: XIAO ESP32-C6 + 350 mAh LiPo",
            ha="center", fontsize=7.5, color=INK2)
    ax.text(0, -28, f"A-D flat, one per quadrant (closest flat pair {FLAT_MIN:.0f} mm); E raised 15 mm: non-coplanar\n"
                    "identity from geometry (best of 120 assignments); all five share one blink code",
            ha="center", fontsize=7.5, color=INK2, va="top")
    sep_table(tx)
    tx.text(0, 1.0, "Drive needed at the field edge, 9.1 m, full sun\n(rendered, Section 13; QE(660) 0.55 assumed):\n"
                    "  no filter:      ~80-160 mA per LED\n"
                    "  660/30 filter:  ~5-10 mA per LED\n"
                    "  (design point: 20 mA per LED)\n\n"
                    "How it is used:\n"
                    "  far (above ~2.7 m): the 5 dots blur into one\n"
                    "    cluster -> centroid -> bearing x rangefinder\n"
                    "  near (below ~2.7 m): 5 separate dots -> PnP\n"
                    "    (gravity-aided) -> position and yaw",
            fontsize=8.5, va="top", color=INK, family="monospace")
    fig.savefig(os.path.join(FIG, "fig16_pattern_led_5cm.png"), dpi=150); plt.close(fig)


def tape(size=10.0):
    fig, ax, tx = layout(f"50 x 50 mm passive tag, retroreflective-tape variant: five {size:g} mm diamond-grade discs")
    for k, (x, y, z) in enumerate(P):
        ax.add_patch(Circle((x, y), size / 2, fc="#f2f2f2" if z > 0 else "#d9d9d9",
                            ec=SERIES[0] if z > 0 else "#9a9a9a", lw=1.2, zorder=4))
        label(ax, k, NAMES[k] + ("  disc on 15 mm post" if z > 0 else ""))
    ax.text(0, 29, "same five positions as the LED board; no battery; light: ~10 W 850 nm ring on the drone",
            ha="center", fontsize=7.5, color=INK2)
    ax.text(0, -28, "matte black between discs; E's disc on the post keeps the layout non-coplanar\n"
                    "identity from geometry; ON-OFF gated on the drone's own light switching",
            ha="center", fontsize=7.5, color=INK2, va="top")
    sep_table(tx, size)
    tx.text(0, 1.0, "What to expect (extrapolated, NOT simulated\non a 5 cm board):\n"
                    "  a disc needs >= 2 px in the image:\n"
                    "  a 10 mm disc reaches ~4.5 m, not 9 m\n"
                    "  at 9 m each disc is ~1 px\n\n"
                    "Proven tape envelope (Section 12.1):\n"
                    "  4 cm diamond-grade patches, 30 x 30 cm,\n"
                    "  10 W light in +/-30 deg: 0.95-1.00 to 12 m\n"
                    "  2 cm patches: OK at 9 m, fail at 12 m",
            fontsize=8.5, va="top", color=INK, family="monospace")
    fig.savefig(os.path.join(FIG, "fig17_pattern_tape_5cm.png"), dpi=150); plt.close(fig)


if __name__ == "__main__":
    led()
    tape()
    print("wrote figs/fig16_pattern_led_5cm.png, figs/fig17_pattern_tape_5cm.png")
