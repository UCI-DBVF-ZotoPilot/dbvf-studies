"""Tables and figures for the passive-payload extension (REPORT section 12).

Reads results/retro.csv, retro_poses.csv, retro_codebook.csv, cadtag.csv, cadmodel.csv.
Writes results/tables_passive.md and figs/fig11..fig14.

usage: python -m experiments.analyze_passive
"""
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from experiments.analyze import BLUES, FIG, INK2, MARKERS, RES, SERIES, fmt, md_table, p95
from mc import retro

T = []
GR = ["grass", "concrete", "asphalt"]


def table(title, df, cols, heads, note=""):
    T.append(f"### {title}\n\n" + md_table(df, cols, heads) + (f"\n\n{note}" if note else "") + "\n")


def radiometry_tables():
    rows = []
    for grade in retro.GRADES:
        for P, beam in ((3, 20), (10, 30), (20, 30)):
            r = [float(retro.patch_ratio(grade, P, beam, "850 nm", h)) for h in (1, 3, 6, 9.144, 12)]
            rows.append(dict(G=grade, P=f"{P} W, +/-{beam} deg", **{f"h{i}": fmt(v, 2) for i, v in enumerate(r)}))
    table("Retro patch signal / sunlit grass while lit (850 nm, ring 2 cm from the lens; ASSUMED R_A)",
          pd.DataFrame(rows), ["G", "P", "h0", "h1", "h2", "h3", "h4"],
          ["Tape grade", "Illuminator (optical)", "1 m", "3 m", "6 m", "9.1 m", "12 m"],
          "Observation angle atan(0.02 / h): 1.15 deg at 1 m, 0.13 deg at 9.1 m. Concrete: x0.61, asphalt: x2.3 "
          "(the ground's own brightness). Red 630 nm: x1.56 (QE); white: x1.53.")
    rows = []
    for off in (0.01, 0.02, 0.03):
        rows.append(dict(o=f"{off * 100:g} cm", **{f"h{i}": fmt(float(np.degrees(np.arctan2(off, h))), 2) + " deg / "
                                                     + fmt(float(retro.r_a(retro.GRADES[0], np.degrees(np.arctan2(off, h)))), 0)
                                                     for i, h in enumerate((1, 3, 6, 9.144, 12))}))
    table("Observation angle and diamond-grade R_A (cd/lx/m^2) against light-to-lens offset",
          pd.DataFrame(rows), ["o", "h0", "h1", "h2", "h3", "h4"], ["Offset", "1 m", "3 m", "6 m", "9.1 m", "12 m"])
    rows = []
    for a in (2, 5, 10, 15, 20, 30):
        rows.append(dict(a=a, **{f"g{i}": fmt(float(retro.sun_ratio(g, a)), 1) for i, g in enumerate(retro.GRADES)}))
    table("Sun behind the drone: tape lit by the sun alone, signal / grass (sun 80 deg high)",
          pd.DataFrame(rows), ["a", "g0", "g1", "g2"], ["Sun-to-camera angle at the patch (deg)"] + retro.GRADES,
          f"A 0.5 m drone shadows the exact anti-sun point out to {retro.drone_shadow_alpha(0.5, 9.144):.1f} deg at "
          f"9.1 m and {retro.drone_shadow_alpha(0.5, 3):.1f} deg at 3 m. With the camera looking straight down, "
          "the angle is at least 90 deg minus the sun's elevation minus the payload's off-axis angle (up to ~18 deg).")
    rows = []
    for P in (1, 3, 10, 20):
        for il in ("850 nm", "white"):
            rows.append(dict(P=P, il=il, c=fmt(retro.electrical_w(P, il, 1.0), 1), b=fmt(retro.electrical_w(P, il, 0.5), 1),
                             s=fmt(retro.electrical_w(P, il, 0.01), 2),
                             e1=fmt(retro.eye_safety(P, 30, 1.0), 2), e2=fmt(retro.eye_safety(P, 30, 0.5), 2),
                             i9=fmt(float(retro.illum_intensity(P, 30)) / 9.144 ** 2, 3)))
    table("Illuminator: electrical power and a first eye-safety estimate (+/-30 deg beam)",
          pd.DataFrame(rows), ["P", "il", "c", "b", "s", "e1", "e2", "i9"],
          ["Optical W", "Colour", "Electrical W, continuous", "... code blink (50%)", "... strobe-synced (1%)",
           "IR-A cornea limit distance m (continuous)", "... (50% duty)", "Irradiance at 9.1 m, W/m^2"],
          "Wall-plug efficiency ASSUMED 40% (850 nm, white). Strobe-synced = light only during the exposure "
          "(0.1-0.2 ms of each 10 ms frame, every other frame); it needs the sensor's strobe or FSIN signal. "
          "Eye safety: IEC 62471 IR-A cornea/lens limit (100 W/m^2 for t > 1000 s), applied to 850 nm only. "
          "The retinal and (for white) blue-light limits depend on the emitter's radiance and need its datasheet.")


def rates(x):
    return pd.Series(dict(n=len(x), det=x.steady_rate.fillna(0).mean() if len(x) else np.nan,
                          wrong_pf=x.n_wrong.sum() / max(120 * len(x), 1),
                          first=x.first_ok_ms.median() if "first_ok_ms" in x else np.nan))


def retro_tables():
    d = pd.read_csv(os.path.join(RES, "retro.csv"))
    P = pd.read_csv(os.path.join(RES, "retro_poses.csv"))
    d["stress"] = d.get("stress", "none")
    d["stress"] = d["stress"].fillna("none")
    P["stress"] = P.get("stress", "none")
    P["stress"] = P["stress"].fillna("none")
    gated = d[d["mode"] == "gated"]
    rows = []
    def add_row(label, x, xp):
        r = rates(x)
        rows.append(dict(C=label, det=fmt(r.det, 2), **{f"g_{g}": fmt(rates(x[x.ground == g]).det, 2) for g in GR},
                         first=fmt(r.first, 0), wrong=fmt(r.wrong_pf, 4), lat=fmt(p95(xp.lat), 2), yaw=fmt(p95(xp.yaw), 2)))
    for h in (1.0, 3.0, 6.0, 9.144, 12.0):
        x = gated[(gated.part == "altitude") & (gated.h == h)]
        add_row(f"10 W, +/-30 deg, diamond grade, 4 cm: {h:g} m", x, P[(P.part == "altitude") & (P.h == h)])
    for Pw in (3.0, 20.0):
        for h in (9.144, 12.0):
            x = gated[(gated.part == "power") & (gated.P == Pw) & (gated.h == h)]
            add_row(f"{Pw:g} W: {h:g} m", x, P[(P.part == "power") & (P.P == Pw) & (P.h == h)])
    for g in retro.GRADES[1:]:
        for h in (9.144, 12.0):
            x = gated[(gated.part == "grade") & (gated.grade == g) & (gated.h == h)]
            add_row(f"Type {g.split()[0]}: {h:g} m", x, P[(P.part == "grade") & (P.grade == g) & (P.h == h)])
    for h in (9.144, 12.0):
        add_row(f"2 cm patches: {h:g} m", gated[(gated.part == "size") & (gated.h == h)],
                P[(P.part == "size") & (P.h == h)])
    for il in ("630 nm red", "white"):
        add_row(f"illuminator {il}: 9.1 m", gated[(gated.part == "illum") & (gated.illum == il)],
                P[(P.part == "illum") & (P.illum == il)])
    add_row("3 W in a +/-20 deg beam: 9.1 m", gated[gated.part == "beam"], P[P.part == "beam"])
    add_row("exposure metered on the ground (30% FS): 9.1 m", gated[gated.part == "exposure"], P[P.part == "exposure"])
    table("Retro tape, known-phase gated ON-OFF (K = 3): detection after lock (6 sequences per ground)",
          pd.DataFrame(rows), ["C", "det", "g_grass", "g_concrete", "g_asphalt", "first", "wrong", "lat", "yaw"],
          ["Configuration", "Detected", "grass", "concrete", "asphalt", "First pose ms", "Wrong poses / frame",
           "Lateral p95 cm", "Yaw p95 deg"])
    rows = []
    st = gated[gated.part == "stress"]
    for name, sel in (("sun 5 deg from the camera direction", (st.stress == "sun") & (st.alpha_sun == 5)),
                      ("sun 15 deg from the camera direction", (st.stress == "sun") & (st.alpha_sun == 15)),
                      ("water under the drone (20 glints switching with the light)", st.stress == "water"),
                      ("10 stray retroreflectors switching with the light", st.stress == "retro"),
                      ("dirt / wear: R_A halved", st.stress == "dirt")):
        x = st[sel & st.payload]
        e = st[sel & ~st.payload]
        r = rates(x)
        rows.append(dict(S=name, det=fmt(r.det, 2), **{f"g_{g}": fmt(rates(x[x.ground == g]).det, 2) for g in GR},
                         wrong=fmt(r.wrong_pf, 4),
                         fp=fmt(e.n_wrong.sum() / max(120 * len(e), 1), 4) if len(e) else "-", ne=120 * len(e)))
    e = gated[gated.part == "empty"]
    rows.append(dict(S="no stressor (30 glints)", det="-", g_grass="-", g_concrete="-", g_asphalt="-", wrong="-",
                     fp=fmt(e.n_wrong.sum() / max(120 * len(e), 1), 4), ne=120 * len(e)))
    table("Retro tape stressors at 9.1 m (10 W, +/-30 deg, diamond grade, 4 cm)",
          pd.DataFrame(rows), ["S", "det", "g_grass", "g_concrete", "g_asphalt", "wrong", "fp", "ne"],
          ["Stressor", "Detected", "grass", "concrete", "asphalt", "Wrong poses / frame (payload)",
           "False constellations / empty frame", "Empty frames"])
    c = d[d["mode"] == "continuous"]
    rows = []
    for Pw in (0.0, 10.0):
        for h in (3.0, 9.144):
            x = c[(c.P == Pw) & (c.h == h) & c.payload & (c.stress == "none")]
            rows.append(dict(C=f"{'no illuminator (white dots only)' if Pw == 0 else '10 W continuous'}, {h:g} m",
                             det=fmt(x.steady_rate.mean(), 2),
                             **{f"g_{g}": fmt(x[x.ground == g].steady_rate.mean(), 2) for g in GR},
                             wrong=fmt(x.n_wrong.sum() / max(120 * len(x), 1), 4)))
        e = c[(c.P == Pw) & ~c.payload]
        rows.append(dict(C=f"{'no illuminator' if Pw == 0 else '10 W continuous'}, empty scene, 9.1 m", det="-",
                         g_grass="-", g_concrete="-", g_asphalt="-", wrong=fmt(e.n_wrong.sum() / max(120 * len(e), 1), 4)))
    x = c[c.stress == "sun"]
    rows.append(dict(C="10 W continuous, sun 15 deg, 9.1 m", det=fmt(x.steady_rate.mean(), 2),
                     **{f"g_{g}": fmt(x[x.ground == g].steady_rate.mean(), 2) for g in GR},
                     wrong=fmt(x.n_wrong.sum() / max(120 * len(x), 1), 4)))
    table("Retro tape, continuous light, single-frame bright-spot detector (share of frames)",
          pd.DataFrame(rows), ["C", "det", "g_grass", "g_concrete", "g_asphalt", "wrong"],
          ["Configuration", "Detected", "grass", "concrete", "asphalt", "Wrong poses / frame"])
    # figure 11: radiometry + detection vs altitude
    fig, axs = plt.subplots(1, 3, figsize=(14, 3.8))
    hs = np.linspace(1, 12, 60)
    for i, g in enumerate(retro.GRADES):
        axs[0].plot(hs, [float(retro.patch_ratio(g, 10, 30, "850 nm", h)) for h in hs], color=SERIES[i], label=g)
    axs[0].axhspan(0.6, 1.2, color="#e4e3df", zorder=0)
    axs[0].text(1.2, 0.75, "detection threshold region (grass)", fontsize=7.5, color=INK2)
    axs[0].set_yscale("log"); axs[0].set_xlabel("altitude (m)"); axs[0].set_ylabel("lit patch / sunlit grass")
    axs[0].set_title("10 W, +/-30 deg, 850 nm, ring 2 cm from lens", loc="left", fontsize=9)
    axs[0].legend(fontsize=7.5, loc="upper right")
    for i, g in enumerate(GR):
        y = [rates(gated[(gated.part == "altitude") & (gated.h == h) & (gated.ground == g)]).det
             for h in (1.0, 3.0, 6.0, 9.144, 12.0)]
        axs[1].plot([1, 3, 6, 9.144, 12], y, marker=MARKERS[i], color=SERIES[i], label=g)
    axs[1].set_ylim(-0.03, 1.03); axs[1].set_xlabel("altitude (m)"); axs[1].set_ylabel("detected after lock")
    axs[1].set_title("gated ON-OFF, diamond grade 4 cm, 10 W", loc="left", fontsize=9); axs[1].legend(fontsize=7.5)
    labels = ["base", "sun 5°", "sun 15°", "water", "stray retro", "dirt", "Type III/IV", "Type I", "3 W"]
    vals = [rates(gated[(gated.part == "altitude") & (gated.h == 9.144)]).det,
            rates(st[(st.stress == "sun") & (st.alpha_sun == 5) & st.payload]).det,
            rates(st[(st.stress == "sun") & (st.alpha_sun == 15) & st.payload]).det,
            rates(st[(st.stress == "water") & st.payload]).det, rates(st[(st.stress == "retro") & st.payload]).det,
            rates(st[(st.stress == "dirt") & st.payload]).det,
            rates(gated[(gated.part == "grade") & (gated.grade == retro.GRADES[1]) & (gated.h == 9.144)]).det,
            rates(gated[(gated.part == "grade") & (gated.grade == retro.GRADES[2]) & (gated.h == 9.144)]).det,
            rates(gated[(gated.part == "power") & (gated.P == 3.0) & (gated.h == 9.144)]).det]
    axs[2].bar(range(len(vals)), vals, color=SERIES[0])
    for i, v in enumerate(vals):
        axs[2].annotate(fmt(v, 2), (i, v), ha="center", va="bottom", fontsize=7.5, color=INK2, xytext=(0, 2),
                        textcoords="offset points")
    axs[2].set_xticks(range(len(vals)), labels, rotation=35, ha="right", fontsize=8)
    axs[2].set_ylim(0, 1.1); axs[2].set_ylabel("detected after lock"); axs[2].grid(axis="x", visible=False)
    axs[2].set_title("9.1 m: stressors and variants", loc="left", fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig11_retro.png"), dpi=130); plt.close(fig)


def codebook_table():
    p = os.path.join(RES, "retro_codebook.csv")
    if not os.path.exists(p):
        return
    cb = pd.read_csv(p)
    a = cb[cb.layouts > 1].copy()
    a["err"] = a.decode_errors.astype(str) + " / " + a.trials.astype(str)
    table("Identity from patch geometry alone: distinguishable 5-patch layouts in 30 x 30 cm",
          a, ["rule", "patch_cm", "layouts", "err"],
          ["Residual budget", "Patch cm", "Layouts found (greedy lower bound)", "Decode errors at 12 m"],
          "A layout is kept if every wrong labelling of itself and every other kept layout leaves a scale-free "
          "similarity residual of at least 2 tau. Patch centres at least patch + 3.5 cm apart (resolvable at 12 m). "
          "Decode test: tilt up to 10 deg, 0.15 px noise, 12 m; nearest layout wins.")
    b = cb[cb.layouts == 1]
    table("Stray retroreflectors that switch with the light: false constellations (geometry + range check only)",
          b, ["rule", "decode_errors", "trials"], ["Scene", "False constellations", "Frames"])


def cadtag_tables():
    p = os.path.join(RES, "cadtag.csv")
    if not os.path.exists(p):
        return
    c = pd.read_csv(p)
    H = (1.0, 2.0, 3.0, 6.0, 9.144, 12.0)
    rows = []
    for D in (0.20, 0.30, 0.40):
        for con in ("printed", "twotone"):
            x = c[(c.part == "top") & (c.D == D) & (c.contrast == con)]
            dd = x[x.detected]
            rows.append(dict(S=f"end face, D {D * 100:g} cm (tag {0.95 * D / np.sqrt(2) * 100:.1f} cm), {con}",
                             **{f"h{i}": fmt(x[x.h == h].detected.mean(), 2) for i, h in enumerate(H)},
                             lat=fmt(p95(dd[dd.h <= 3].lat_cm), 2) + " / " + fmt(p95(dd[dd.h >= 9].lat_cm), 2),
                             yaw=fmt(p95(dd[dd.h <= 3].yaw_payload_err), 2) + " / " + fmt(p95(dd[dd.h >= 9].yaw_payload_err), 2),
                             w=int(x.wrong_ids.sum())))
    for tag in (0.12, 0.20):
        for wr in (1, 4):
            x = c[(c.part == "side_lying") & (c.tag == tag) & (c.wraps == wr)]
            dd = x[x.detected]
            rows.append(dict(S=f"lying, wrapped {tag * 100:g} cm tag x{wr}",
                             **{f"h{i}": fmt(x[x.h == h].detected.mean(), 2) for i, h in enumerate(H)},
                             lat=fmt(p95(dd[dd.h <= 3].lat_cm), 2) + " / " + fmt(p95(dd[dd.h >= 9].lat_cm), 2),
                             yaw=fmt(p95(dd[dd.h <= 3].yaw_err), 2) + " / " + fmt(p95(dd[dd.h >= 9].yaw_err), 2),
                             w=int(x.wrong_ids.sum())))
    for wr in (1, 4):
        x = c[(c.part == "side_upright") & (c.wraps == wr)]
        rows.append(dict(S=f"upright, wrapped 20 cm tag x{wr} on the wall",
                         **{f"h{i}": fmt(x[x.h == h].detected.mean(), 2) if (x.h == h).any() else "-" for i, h in enumerate(H)},
                         lat="-", yaw="-", w=int(x.wrong_ids.sum())))
    table("CAD-embedded tag36h11: detection by placement and altitude (3 grounds pooled, tag-metered exposure)",
          pd.DataFrame(rows), ["S", "h0", "h1", "h2", "h3", "h4", "h5", "lat", "yaw", "w"],
          ["Placement", "1 m", "2 m", "3 m", "6 m", "9.1 m", "12 m", "Lateral p95 cm (<= 3 m / >= 9 m)",
           "Yaw p95 deg (<= 3 m / >= 9 m)", "Wrong IDs"],
          "End face: yaw = tag heading against the payload's own yaw. Lying: yaw against the true projected tag.")
    x = c[c.part == "side_lying"]
    x = x.assign(roll_bin=pd.cut(x.roll_deg.abs(), [0, 15, 30, 45, 60, 90, 180]))
    rows = []
    for (wr, tag), g in x[x.h <= 6].groupby(["wraps", "tag"]):
        rows.append(dict(S=f"x{wr}, {tag * 100:g} cm", **{str(k): fmt(v, 2) for k, v in g.groupby("roll_bin", observed=False).detected.mean().items()}))
    cols = ["S"] + [str(k) for k in x.roll_bin.cat.categories]
    table("Lying cylinder: detection against roll (|roll| of the tag centre from straight up), h <= 6 m",
          pd.DataFrame(rows), cols, ["Wrapped tags"] + [f"|roll| {k}" for k in x.roll_bin.cat.categories])
    r = c[c.part == "relief"]
    rows = []
    for depth in (0.002, 0.005, 0.010):
        rows.append(dict(d=f"{depth * 1000:g} mm", **{f"e{int(e)}": fmt(r[(r.depth == depth) & (r.sun_elev == e)].detected.mean(), 2)
                                                      for e in (10, 20, 30, 45, 60, 75)}))
    table("Same-colour relief (recessed dark cells, 2.0 cm cells): detection against sun elevation, 3 and 6 m",
          pd.DataFrame(rows), ["d", "e10", "e20", "e30", "e45", "e60", "e75"],
          ["Relief depth", "10 deg", "20 deg", "30 deg", "45 deg", "60 deg", "75 deg"],
          "Contrast only where a wall shadows a recess: a strip depth / tan(elevation) wide.")
    ring = c[(c.part == "top") & c.ring.notna() & c.detected]
    rows = []
    for con in ("printed", "twotone"):
        for h in H:
            x = ring[(ring.contrast == con) & (ring.h == h)]
            rows.append(dict(c=con, h=f"{h:g}", n=len(x), ok=fmt(x.ring_ok.astype(float).mean(), 2),
                             w=int(x.ring_wrong.astype(float).sum())))
    table("ID scheme 2: same tag + 8-bit ring code (D 30 cm), given the tag was found",
          pd.DataFrame(rows), ["c", "h", "n", "ok", "w"], ["Contrast", "Altitude m", "Tag found", "Ring ID read", "Wrong ring IDs"])
    # figure 12
    fig, axs = plt.subplots(1, 3, figsize=(14, 3.8))
    for i, D in enumerate((0.20, 0.30, 0.40)):
        x = c[(c.part == "top") & (c.D == D) & (c.contrast == "printed")]
        axs[0].plot(H, [x[x.h == h].detected.mean() for h in H], marker=MARKERS[i], color=BLUES[2 * i + 1],
                    label=f"end face, D {D * 100:g} cm")
    x = c[(c.part == "top") & (c.D == 0.30) & (c.contrast == "twotone")]
    axs[0].plot(H, [x[x.h == h].detected.mean() for h in H], marker="D", color=SERIES[1], ls="--", label="D 30 cm, two-tone")
    axs[0].set_title("tag on the end face (upright)", loc="left", fontsize=9)
    for i, (tag, wr) in enumerate(((0.20, 1), (0.20, 4), (0.12, 4))):
        x = c[(c.part == "side_lying") & (c.tag == tag) & (c.wraps == wr)]
        axs[1].plot(H, [x[x.h == h].detected.mean() for h in H], marker=MARKERS[i], color=SERIES[i],
                    label=f"lying, {tag * 100:g} cm tag x{wr}")
    x = c[(c.part == "side_upright") & (c.wraps == 4)]
    hh = (1.0, 3.0, 6.0, 9.144)
    axs[1].plot(hh, [x[x.h == h].detected.mean() for h in hh], marker="v", color=SERIES[3], label="upright wall, x4")
    axs[1].set_title("tag wrapped round the side", loc="left", fontsize=9)
    for ax in axs[:2]:
        ax.set_xlabel("altitude (m)"); ax.set_ylim(-0.03, 1.03); ax.legend(fontsize=7.5, loc="lower left")
    axs[0].set_ylabel("detected")
    for i, depth in enumerate((0.002, 0.005, 0.010)):
        es = (10, 20, 30, 45, 60, 75)
        axs[2].plot(es, [r[(r.depth == depth) & (r.sun_elev == e)].detected.mean() for e in es], marker=MARKERS[i],
                    color=BLUES[2 * i + 1], label=f"relief {depth * 1000:g} mm deep")
    axs[2].set_xlabel("sun elevation (deg)"); axs[2].set_ylim(-0.03, 1.03); axs[2].legend(fontsize=7.5)
    axs[2].set_title("same-colour relief, 3-6 m", loc="left", fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig12_cadtag.png"), dpi=130); plt.close(fig)


def cadmodel_tables():
    p = os.path.join(RES, "cadmodel.csv")
    if not os.path.exists(p):
        return
    m = pd.read_csv(p)
    H = (1.0, 3.0, 6.0, 9.144, 12.0)
    names = {("upright", "none"): "upright, no features", ("upright", "latch"): "upright, 1 latch",
             ("upright", "two_latches"): "upright, 2 latches 180 deg apart", ("upright", "handle"): "upright, handle on top",
             ("upright", "notch"): "upright, notch on top rim", ("lying", "none"): "lying, no features",
             ("lying", "end_handle"): "lying, handle on one end"}
    rows = []
    for (shape, feat, s), g in m.groupby(["shape", "feat", "s"], sort=False):
        rows.append(dict(S=f"{names[(shape, feat)]}, {s * 100:g} cm",
                         **{f"h{i}": fmt(g[g.h == h].gross.mean(), 2) + " / " + fmt(p95(g[(g.h == h) & ~g.gross].yaw_err), 1)
                            for i, h in enumerate(H)},
                         fp=fmt(g[g.h == 9.144].feat_px.mean(), 1)))
    table("Markerless model fit: share of gross yaw errors (> 20 deg) / p95 of the rest (deg)",
          pd.DataFrame(rows), ["S", "h0", "h1", "h2", "h3", "h4", "fp"],
          ["Payload and feature", "1 m", "3 m", "6 m", "9.1 m", "12 m", "Feature size at 9.1 m (px)"],
          "12 trials per cell. 'No features' and '2 latches' are symmetric: gross errors there are the symmetry "
          "(any yaw for an upright plain cylinder; 180 deg for the others).")
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.4))
    sel = [("upright", "none", 0.04), ("upright", "latch", 0.02), ("upright", "latch", 0.04), ("upright", "latch", 0.06),
           ("upright", "two_latches", 0.04), ("lying", "none", 0.04), ("lying", "end_handle", 0.04)]
    for i, (shape, feat, s) in enumerate(sel):
        g = m[(m["shape"] == shape) & (m.feat == feat) & (m.s == s)]
        lab = f"{names[(shape, feat)]}" + (f", {s * 100:g} cm" if feat != "none" else "")
        axs[0].plot(H, [g[g.h == h].gross.mean() for h in H], marker=MARKERS[i % 8], color=SERIES[i % 8], label=lab)
        axs[1].plot(H, [p95(g[(g.h == h) & ~g.gross].yaw_err) for h in H], marker=MARKERS[i % 8], color=SERIES[i % 8])
    axs[0].set_ylabel("share of gross yaw errors (> 20 deg)"); axs[0].set_ylim(-0.03, 1.03)
    axs[1].set_ylabel("p95 yaw error of the rest (deg)"); axs[1].set_yscale("log")
    axs[1].axhline(2, color=INK2, lw=1, ls="--")
    for ax in axs:
        ax.set_xlabel("altitude (m)")
    hdl, lab = axs[0].get_legend_handles_labels()
    fig.legend(hdl, lab, loc="lower center", ncol=4, fontsize=7.5)
    fig.suptitle("Markerless: yaw from fitting the cylinder model (silhouette, edges, shading)", x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.12, 1, 1)); fig.savefig(os.path.join(FIG, "fig13_cadmodel.png"), dpi=130); plt.close(fig)


def main():
    radiometry_tables()
    if os.path.exists(os.path.join(RES, "retro.csv")):
        retro_tables()
    codebook_table()
    cadtag_tables()
    cadmodel_tables()
    with open(os.path.join(RES, "tables_passive.md"), "w", encoding="utf-8") as f:
        f.write("\n\n".join(T))
    print("wrote figs/fig11-13 and results/tables_passive.md")


if __name__ == "__main__":
    main()
