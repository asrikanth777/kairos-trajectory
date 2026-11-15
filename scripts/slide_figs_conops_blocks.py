"""CONOPS block diagram (nominal flow): solid phase-coloured event blocks, outlined checkout gates, white background. Times from Stage2Sim.
Writes results/figs/slides/slide_conops_blocks.png (white) and slide_conops_blocks_dark.png.
Run: python -X utf8 scripts/slide_figs_conops_blocks.py
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parent))
import slide_figs_conops as C

THEMES = {
    "light": dict(bg="#ffffff", ink="#1f2328", muted="#59636e", box="#ffffff", arrow="#8c959f"),
    "dark": dict(bg="#0b1020", ink="#f2f4f8", muted="#9aa4b5", box="#151c30", arrow="#6e7891"),
}
PHASE = {1: ("Phase 1 · Ascent", "#d9822b"), 2: ("Phase 2 · Parking orbit", "#2f6fd6"),
         3: ("Phase 3 · TMI and separation", "#1a7f37")}        # solid fills, white text (PowerPoint style)
BW, BH, DH, GAP = 2.3, 1.4, 0.72, 0.32      # block width/height, diamond half-size, gap [axes units]
SEP2_AFTER_SEP1_S = 300.0                  # S/C 2 separation after S/C 1 [s]: placeholder (not from analysis)


def items(g):
    H = g["B"]["H"]
    iq = int(np.argmax(H["q"]))
    km = (g["r_t"] - g["Rp"]) / 1e3
    coast = (g["t_tmi_ign"] - g["t_seco"]) / 60
    sep_dt = g["t_sep"] - g["t_teco"]
    row1 = [("b", 1, "Lift-off", "T+0 s · LC-48"),
            ("b", 1, "Max-q", f"T+{H['t'][iq]:.0f} s · {H['q'][iq] / 1e3:.1f} kPa"),
            ("b", 1, "MECO + staging", f"T+{H['t'][-1]:.0f} s"),
            ("b", 2, "SES-1 + fairing", f"T+{g['t_ign_s2']:.0f} s / {g['t_jett']:.0f} s"),
            ("b", 2, "SECO-1", f"{C.mmss(g['t_seco'])} · {km:.0f} km"),
            ("d", 2, "Orbit\ncheck", "")]
    row2 = [("b", 2, "Coast + checkout", f"{coast:.0f} min\nreorient for TMI"),
            ("d", 2, "Restart\ngo/no-go", ""),
            ("b", 3, "TMI burn", f"{C.mmss(g['t_tmi_ign'])} → {C.mmss(g['t_teco'])[2:]}\nC3 {g['C3']:.2f} km²/s²"),
            ("d", 3, "Burn\ncheck", ""),
            ("b", 3, "Separation S/C 1", f"{C.mmss(g['t_sep'])}\nTECO + {sep_dt:.0f} s"),
            ("d", 3, "S/C 1\nclear", ""),
            ("b", 3, "Separation S/C 2", f"{C.mmss(g['t_sep'] + SEP2_AFTER_SEP1_S)}\nS/C 1 + {SEP2_AFTER_SEP1_S / 60:.0f} min")]
    return row1, row2


def layout(row, y, x0):
    out, x = [], x0
    for kind, *rest in row:
        w = BW if kind == "b" else 2 * DH
        out.append((kind, x + w / 2, y, w, *rest))
        x += w + GAP
    return out


def draw(g, theme):
    T = THEMES[theme]
    fig = plt.figure(figsize=(13.333, 7.5), facecolor=T["bg"])
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_facecolor(T["bg"])
    ax.set_xlim(0, 16); ax.set_ylim(0, 9); ax.set_aspect("equal"); ax.axis("off")
    r1, r2 = items(g)
    row_w = lambda r: sum(BW if k == "b" else 2 * DH for k, *_ in r) + GAP * (len(r) - 1)
    L1 = layout(r1, 6.2, (16 - row_w(r1)) / 2)
    L2 = layout(r2, 2.6, (16 - row_w(r2)) / 2)

    # phase labels: coloured text and thin rule above each group; plain white background
    for L, y in ((L1, 6.2), (L2, 2.6)):
        for ph in sorted({it[4] for it in L}):
            xs = [(it[1] - it[3] / 2, it[1] + it[3] / 2) for it in L if it[4] == ph]
            a, b = min(x for x, _ in xs), max(x for _, x in xs)
            label = PHASE[ph][0]
            if L is L2 and ph == 2:                           # continued group: start right of the return arrow
                a, label = L2[0][1] + 0.25, "Phase 2 (cont.)"
            col = PHASE[ph][1]
            ax.plot([a, b], [y + 1.0, y + 1.0], color=col, lw=1.6, zorder=1)
            ax.text(a, y + 1.08, label, color=col, fontsize=13, fontweight="bold", va="bottom", zorder=1)

    def arrow(x1, y1, x2, y2):
        ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="-|>", color=T["arrow"], lw=1.8,
                                                            shrinkA=0, shrinkB=0), zorder=2)

    for L in (L1, L2):
        for (k1, x1, y1, w1, *_), (k2, x2, y2, w2, *_) in zip(L, L[1:]):
            arrow(x1 + w1 / 2, y1, x2 - w2 / 2, y2)
    # row 1 end -> row 2 start: down, left, down
    (_, xe, ye, we, *_), (_, xs, ys, ws, *_) = L1[-1], L2[0]
    ymid = (ye + ys) / 2 + 0.05
    ax.plot([xe, xe, xs], [ye - DH, ymid, ymid], color=T["arrow"], lw=1.8, zorder=2)
    arrow(xs, ymid, xs, ys + BH / 2)

    for kind, x, y, w, ph, title, sub in L1 + L2:
        if kind == "b":
            ax.add_patch(FancyBboxPatch((x - w / 2, y - BH / 2), w, BH, boxstyle="round,pad=0,rounding_size=0.06",
                                        fc=PHASE[ph][1], ec="none", zorder=3))
            ax.text(x, y + 0.2, title, color="white", fontsize=12, fontweight="bold", ha="center", va="center",
                    zorder=5)
            ax.text(x, y - 0.28, sub, color="white", fontsize=10.5, ha="center", va="center", zorder=5,
                    linespacing=1.15, alpha=0.92)
        else:
            ax.add_patch(Polygon([(x, y + DH), (x + DH, y), (x, y - DH), (x - DH, y)], closed=True,
                                 fc=T["bg"], ec=PHASE[ph][1], lw=2.2, zorder=3))
            ax.text(x, y, title, color=PHASE[ph][1], fontsize=10, fontweight="bold", ha="center", va="center",
                    linespacing=1.05, zorder=5)

    ax.text(0.35, 0.35, f"◇ checkout / go-no-go · times: Apr 6 2033 baseline · restart no-go → next opportunity one "
            f"orbit later (+{g['P_min']:.0f} min coast)", color=T["muted"], fontsize=10, va="bottom")
    name = "slide_conops_blocks.png" if theme == "light" else "slide_conops_blocks_dark.png"
    fig.savefig(C.OUT / name, dpi=200, facecolor=T["bg"])
    plt.close(fig)
    return name


if __name__ == "__main__":
    C.OUT.mkdir(parents=True, exist_ok=True)
    g = C.load()
    print("wrote", draw(g, "light"), draw(g, "dark"))
