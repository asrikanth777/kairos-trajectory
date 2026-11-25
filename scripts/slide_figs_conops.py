"""Full-slide CONOPS graphic: Earth, the simulated flight path (Apr 6 baseline) and numbered event callouts.
Run: python -X utf8 scripts/slide_figs_conops.py   (~20 s, executes Stage2Sim's code cells)"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "figs" / "slides"
sys.path.insert(0, str(ROOT / "src"))

FIGSIZE_IN = (13.333, 7.5)
ALT_GAIN = 6.0
ALT_BLEND_M = 400e3
PAD_SCREEN_DEG = 203.0
CENTER = (-0.30, -0.42)
XLIM, YLIM = (-2.05, 3.30), (-1.505, 1.505)
INSET = (1.02, -1.38, 2.18, 1.12)

THEMES = {
    "dark": dict(bg="#0b1020", ink="#f2f4f8", muted="#9aa4b5", grid="#232b40",
                 earth_in="#3b78c4", earth_out="#0f2f63", glow="#5fa8ff", star=True),
    "light": dict(bg="#ffffff", ink="#1f2328", muted="#59636e", grid="#e6e8eb",
                  earth_in="#5b93d6", earth_out="#1d4d8f", glow="#8fbcf0", star=False),
}
PHASE_COL = {1: "#f0883e", 2: "#58a6ff", 3: "#3fb950"}
LW = 3.6


def load():
    """Baseline flight (kairos.flight.baseline) plus the few constants the figures label."""
    from kairos import flight
    F = dict(flight.baseline())
    mis = F["mis"]
    F.update(Rp=mis.earth.r_m, mu=mis.earth.mu, C3=mis.c3_km2s2, T_KICK=mis.t_kick_s,
             P_min=2 * np.pi * np.sqrt(F["r_t"]**3 / mis.earth.mu) / 60)
    return F


def display_r(r_m, Rp):
    """Display radius [Earth radii] for a true radius [m]: gain ALT_GAIN at low altitude, true scale far out."""
    h = np.maximum(np.asarray(r_m) - Rp, 0.0)
    return 1.0 + (h + (ALT_GAIN - 1.0) * ALT_BLEND_M * (1.0 - np.exp(-h / ALT_BLEND_M))) / Rp


def to_xy(r_m, phi_rad, Rp):
    th = np.radians(PAD_SCREEN_DEG) - np.asarray(phi_rad)
    rd = display_r(r_m, Rp)
    return CENTER[0] + rd * np.cos(th), CENTER[1] + rd * np.sin(th)


def hyperbola(y_end, mu, r_max_m, n=600):
    """Two-body arc from the TECO polar state out to r_max_m. Returns (t from TECO [s], r [m], phi [rad])."""
    r, ph, vr, vt, _ = y_end
    R_ = np.array([r * np.cos(ph), r * np.sin(ph)])
    V_ = np.array([vr * np.cos(ph) - vt * np.sin(ph), vr * np.sin(ph) + vt * np.cos(ph)])
    h = R_[0] * V_[1] - R_[1] * V_[0]
    e_vec = ((V_ @ V_ - mu / r) * R_ - (R_ @ V_) * V_) / mu
    e, w = np.linalg.norm(e_vec), np.arctan2(e_vec[1], e_vec[0])
    p, a = h**2 / mu, h**2 / mu / (e**2 - 1)
    nu0 = np.arctan2(np.sin(ph - w), np.cos(ph - w))
    nu = np.linspace(nu0, np.arccos((p / r_max_m - 1) / e), n)
    F = 2 * np.arctanh(np.sqrt((e - 1) / (e + 1)) * np.tan(nu / 2))
    t = np.sqrt(a**3 / mu) * (e * np.sinh(F) - F)
    return t - t[0], p / (1 + e * np.cos(nu)), ph + (nu - nu0)


def paths(g):
    H, B, h_tmi = g["B"]["H"], g["B"], g["h_tmi"]
    ph_c = np.linspace(g["phi_ins"], g["phi_ign"], 300)
    t_h, r_h, ph_h = hyperbola(g["y_end"], g["mu"], 4.4 * g["Rp"])
    return dict(s1=(H["t"], H["r"], H["phi"]),
                s2=(g["t_ign_s2"] + B["hist"][:, 0], B["hist"][:, 1], B["hist"][:, 2]),
                coast=(None, np.full_like(ph_c, g["r_t"]), ph_c),
                tmi=(g["t_tmi_ign"] + h_tmi[:, 0], h_tmi[:, 1], h_tmi[:, 2]),
                dep=(g["t_teco"] + t_h, r_h, ph_h))


def at_time(path, t):
    tt, r, ph = path
    return float(np.interp(t, tt, r)), float(np.interp(t, tt, ph))


def mmss(t_s):
    m, s = divmod(int(round(t_s)), 60)
    return f"T+{m}:{s:02d}"


def badge(ax, x, y, num, col, size=0.062, fs=13, z=8):
    ax.add_patch(Circle((x, y), size, fc=col, ec="none", zorder=z))
    ax.text(x, y, str(num), color="white", fontsize=fs, fontweight="bold", ha="center", va="center", zorder=z + 1)


def callout(ax, T, x, y, title, detail, ha="left"):
    ax.text(x, y + 0.03, title, color=T["ink"], fontsize=14.5, fontweight="bold", ha=ha, va="bottom", zorder=9)
    ax.text(x, y - 0.015, detail, color=T["muted"], fontsize=13, ha=ha, va="top", zorder=9)


def draw_earth(ax, T):
    cx, cy = CENTER
    for k, a in zip(np.linspace(1.10, 1.01, 8), np.linspace(0.02, 0.10, 8)):
        ax.add_patch(Circle(CENTER, k, color=T["glow"], alpha=a, lw=0, zorder=1))
    gx, gy = np.meshgrid(np.linspace(cx - 1, cx + 1, 500), np.linspace(cy - 1, cy + 1, 500))
    lit = np.clip(1.0 - np.hypot(gx - (cx - 0.35), gy - (cy + 0.35)) / 1.9, 0, 1)
    cmap = LinearSegmentedColormap.from_list("earth", [T["earth_out"], T["earth_in"]])
    im = ax.imshow(lit, extent=(cx - 1, cx + 1, cy - 1, cy + 1), origin="lower", cmap=cmap, zorder=2)
    im.set_clip_path(Circle(CENTER, 1.0, transform=ax.transData))
    ax.add_patch(Circle(CENTER, 1.0, fill=False, ec=T["glow"], lw=1.2, alpha=0.8, zorder=3))


def draw_inset(fig, g, P, T):
    """Lift-off to insertion: altitude [km] vs time [s], true scale, events 1-7."""
    x0, y0, w, h = INSET
    W, Hh = XLIM[1] - XLIM[0], YLIM[1] - YLIM[0]
    ax = fig.add_axes([(x0 - XLIM[0]) / W, (y0 - YLIM[0]) / Hh, w / W, h / Hh])
    ax.set_facecolor("none")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(T["muted"])
    ax.tick_params(colors=T["muted"], labelsize=11)
    ax.grid(True, color=T["grid"], lw=0.8); ax.set_axisbelow(True)
    H, Rp = g["B"]["H"], g["Rp"]
    t1, h1 = P["s1"][0], (P["s1"][1] - Rp) / 1e3
    t2, h2 = P["s2"][0], (P["s2"][1] - Rp) / 1e3
    ax.plot(t1, h1, color=PHASE_COL[1], lw=LW, solid_capstyle="round")
    ax.plot(t2, h2, color=PHASE_COL[2], lw=LW, solid_capstyle="round")
    ax.set_xlim(-12, t2[-1] + 15); ax.set_ylim(-8, 330)
    ax.set_xticks([0, 100, 200, 300, 400]); ax.set_yticks([0, 100, 200])
    ax.set_xticklabels(["T+0", "100 s", "200 s", "300 s", "400 s"])
    ax.set_yticklabels(["0", "100", "200 km"])
    ax.text(0.0, 1.06, "Ascent to parking orbit", transform=ax.transAxes, color=T["ink"], fontsize=15,
            fontweight="bold", ha="left", va="bottom")

    iq = int(np.argmax(H["q"]))
    t_meco = H["t"][-1]
    h_park_km = (g["r_t"] - Rp) / 1e3
    alt = lambda t: float(np.interp(t, np.r_[t1, t2], np.r_[h1, h2]))
    from kairos.pad import PAD_NAME
    ev = [(1, 1, 0.0, "Lift-off", PAD_NAME, (25, 190)),
          (2, 1, g["T_KICK"], "Pitch-over", f"T+{g['T_KICK']:.0f} s", (25, 130)),
          (3, 1, H["t"][iq], "Max-q", f"T+{H['t'][iq]:.0f} s · {H['q'][iq] / 1e3:.1f} kPa", (25, 72)),
          (4, 1, t_meco, "MECO + staging", f"T+{t_meco:.0f} s", (265, 15)),
          (5, 2, g["t_ign_s2"], "Stage 2 ignition", f"T+{g['t_ign_s2']:.0f} s", (265, 70)),
          (6, 2, g["t_jett"], "Fairing jettison", f"T+{g['t_jett']:.0f} s · {g['h_jett']:.0f} km", (265, 125)),
          (7, 2, g["t_seco"], "Orbit insertion", f"{mmss(g['t_seco'])} · {h_park_km:.0f} km", (450, 300))]
    for num, ph, t, title, detail, (lx, ly) in ev:
        a = alt(t)
        ax.plot(t, a, "o", ms=8, mfc=T["bg"], mec=PHASE_COL[ph], mew=2.2, zorder=6)
        ax.plot([t, lx], [a, ly], color=T["muted"], lw=0.8, alpha=0.7, zorder=4)
        ax.plot(lx, ly, "o", ms=17, color=PHASE_COL[ph], zorder=7)
        ax.text(lx, ly, str(num), color="white", fontsize=10.5, fontweight="bold", ha="center", va="center",
                zorder=8)
        dx, ha = (-13, "right") if num == 7 else (13, "left")
        ax.text(lx + dx, ly + 3, title, color=T["ink"], fontsize=12.5, fontweight="bold", va="bottom", ha=ha,
                zorder=8)
        ax.text(lx + dx, ly - 3, detail, color=T["muted"], fontsize=11.5, va="top", ha=ha, zorder=8)
    return ax


def draw(g, theme_name):
    T = THEMES[theme_name]
    Rp = g["Rp"]
    P = paths(g)
    fig = plt.figure(figsize=FIGSIZE_IN, facecolor=T["bg"])
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor(T["bg"])
    ax.set_xlim(*XLIM); ax.set_ylim(*YLIM); ax.set_aspect("equal"); ax.axis("off")

    if T["star"]:
        rng = np.random.default_rng(7)
        n = 260
        ax.scatter(rng.uniform(*XLIM, n), rng.uniform(*YLIM, n), s=rng.uniform(0.3, 3.0, n),
                   c="white", alpha=rng.uniform(0.15, 0.7, n), lw=0, zorder=0)
    draw_earth(ax, T)

    def line(path, col, **kw):
        x, y = to_xy(path[1], path[2], Rp)
        ax.plot(x, y, color=col, lw=kw.pop("lw", LW), solid_capstyle="round", zorder=5, **kw)
        return x, y
    line(P["s1"], PHASE_COL[1])
    line(P["s2"], PHASE_COL[2])
    line(P["coast"], PHASE_COL[2], alpha=0.6, ls=(0, (2.5, 1.6)))
    line(P["tmi"], PHASE_COL[3], lw=LW * 1.8)
    xd, yd = line(P["dep"], PHASE_COL[3])
    k = int(np.argmax(xd > XLIM[1] - 0.12)) or len(xd) - 1
    ax.annotate("", (xd[k], yd[k]), (xd[k - 8], yd[k - 8]),
                arrowprops=dict(arrowstyle="-|>,head_length=0.9,head_width=0.45", color=PHASE_COL[3], lw=LW),
                zorder=6)
    ax.text(xd[k] - 0.08, yd[k] - 0.07, "to Mars", color=PHASE_COL[3], fontsize=18, fontweight="bold",
            ha="right", va="top", zorder=6)

    xa, ya = to_xy(*at_time(P["s2"], g["t_ign_s2"]), Rp)
    ax.add_patch(Circle((xa, ya), 0.17, fill=False, ec=T["muted"], lw=1.1, ls=(0, (3, 2)), zorder=6))
    ax.text(xa - 0.22, ya, "ascent\n1 – 7", color=T["muted"], fontsize=12, ha="right", va="center", zorder=6)

    ph_mid = g["phi_ins"] + 0.47 * (g["phi_ign"] - g["phi_ins"])
    xm, ym = to_xy(g["r_t"] + 330e3, ph_mid, Rp)
    ax.text(xm, ym, f"parking orbit · {(g['t_tmi_ign'] - g['t_seco']) / 60:.0f} min coast + checkout",
            color=T["muted"], fontsize=13, rotation=PAD_SCREEN_DEG - np.degrees(ph_mid) - 90,
            ha="center", va="center", rotation_mode="anchor", zorder=6)

    xs, ys = to_xy(g["h_tmi"][0, 1], g["h_tmi"][0, 2], Rp)
    xe, ye = to_xy(g["y_end"][0], g["y_end"][1], Rp)
    xp, yp = to_xy(*at_time(P["dep"], g["t_sep"]), Rp)
    main = [(8, xs, ys, (-1.89, 1.20), "TMI burn start (SES-2)", f"{mmss(g['t_tmi_ign'])} · stage 2 restart"),
            (9, xe, ye, (-0.20, 1.30), "TMI cutoff (SECO-2)",
             f"{mmss(g['t_teco'])} · C3 {g['C3']:.2f} km²/s²"),
            (10, xp, yp, (1.05, 1.30), "Spacecraft separation",
             f"{mmss(g['t_sep'])} · TECO + {g['t_sep'] - g['t_teco']:.0f} s (TBR)")]
    for num, x, y, (bx, by), title, detail in main:
        ax.plot([x, bx], [y, by], color=T["muted"], lw=0.9, alpha=0.8, zorder=4)
        ax.add_patch(Circle((x, y), 0.032, fc=T["bg"], ec=PHASE_COL[3], lw=2.2, zorder=7))
        badge(ax, bx, by, num, PHASE_COL[3])
        callout(ax, T, bx + 0.10, by, title, detail)

    draw_inset(fig, g, P, T)

    t_meco = g["B"]["H"]["t"][-1]
    keys = [(1, "Phase 1  Ascent", f"T+0 – {t_meco:.0f} s · stage 1, expended"),
            (2, "Phase 2  Parking orbit", f"to {mmss(g['t_tmi_ign'])} · stage 2"),
            (3, "Phase 3  Trans-Mars injection", f"to {mmss(g['t_sep'])} · restart, separation")]
    kx, ky = 0.95, 0.42
    for i, (ph, name, sub) in enumerate(keys):
        yy = ky - i * 0.205
        ax.plot([kx, kx + 0.15], [yy, yy], color=PHASE_COL[ph], lw=5, solid_capstyle="round")
        ax.text(kx + 0.21, yy + 0.012, name, color=T["ink"], fontsize=13.5, fontweight="bold", va="bottom")
        ax.text(kx + 0.21, yy - 0.012, sub, color=T["muted"], fontsize=11.5, va="top")
    ax.text(-2.0, YLIM[0] + 0.04, f"Apr 6 2033 baseline · main view: altitude ×{ALT_GAIN:g} near Earth",
            color=T["muted"], fontsize=10, ha="left", va="bottom", alpha=0.8)

    name = "slide_conops.png" if theme_name == "dark" else "slide_conops_light.png"
    fig.savefig(OUT / name, dpi=200, facecolor=T["bg"])
    plt.close(fig)
    return name


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    g = load()
    print("wrote", draw(g, "dark"), draw(g, "light"))
