"""Turn results/*.csv into figures (figs/*.png) and markdown tables (results/tables.md).

usage: python -m experiments.analyze
"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES, FIG = os.path.join(ROOT, "results"), os.path.join(ROOT, "figs")
os.makedirs(FIG, exist_ok=True)

# validated categorical palette (light), fixed order; ordinal blue ramp for sizes / N
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
BLUES = ["#86b6ef", "#5598e7", "#2a78d6", "#256abf", "#184f95", "#0d366b"]
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "*"]
plt.rcParams.update({"figure.facecolor": SURF, "axes.facecolor": SURF, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False,
                     "axes.spines.right": False, "font.size": 9, "legend.frameon": False, "lines.linewidth": 2,
                     "lines.markersize": 5})

KEY = ["A ir940_bp940_200mW diff", "A red630_nofilt_200mW diff", "B tag36h11 30cm pupil", "B tag16h5 30cm pupil"]
SHORT = {"A ir940_bp940_200mW diff": "LED 940 nm + filter, 200 mW/sr",
         "A ir940_bp940_200mW single": "LED 940 nm + filter, single frame",
         "A ir940_bp940_5mW diff": "LED 940 nm + filter, 5 mW/sr",
         "A red630_nofilt_200mW diff": "LED red, no filter, 200 mW/sr",
         "A red630_nofilt_5mW diff": "LED red, no filter, 5 mW/sr",
         "A red660_bp660_200mW diff": "LED 660 nm + filter, 200 mW/sr",
         "B tag36h11 30cm pupil": "tag36h11 30 cm (pupil)",
         "B tag25h9 30cm pupil": "tag25h9 30 cm (pupil)",
         "B tag16h5 30cm pupil": "tag16h5 30 cm (pupil)",
         "B tag36h11 30cm aruco": "tag36h11 30 cm (OpenCV aruco)",
         "B tag16h5 30cm aruco": "tag16h5 30 cm (OpenCV aruco)"}
FT = 3.2808


def p95(x):
    x = np.abs(np.asarray(x, float)); x = x[np.isfinite(x)]
    return np.percentile(x, 95) if len(x) >= 5 else np.nan


def med(x):
    x = np.abs(np.asarray(x, float)); x = x[np.isfinite(x)]
    return np.median(x) if len(x) >= 5 else np.nan


def fmt(v, nd=1):
    return "-" if not np.isfinite(v) else f"{v:.{nd}f}"


def md_table(df, cols, headers):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(out)


def summarise(d):
    d = d.copy()
    for c in ("lat", "lat_ray", "dz"):
        d[c] = d[c] * 100  # cm
    g = d.groupby(["opt", "h"])
    return g.apply(lambda x: pd.Series(dict(
        n=len(x), det=x.detected.mean(), wrong=int(x.wrong_ids.sum()),
        wrong_raw=int(x.get("wrong_ids_raw", x.wrong_ids).sum()),
        latray_med=med(x.lat_ray), latray95=p95(x.lat_ray), lat95=p95(x.lat), dz_mean=np.nanmean(x.dz),
        dz95=p95(x.dz - np.nanmean(x.dz)) if x.detected.sum() >= 5 else np.nan,
        yaw_med=med(x.yaw_sim), yaw95=p95(x.yaw_sim), yawpnp95=p95(x.yaw)))).reset_index()


def line_panel(ax, s, opts, ycol, ylabel, ref=None, log=False):
    for i, o in enumerate(opts):
        q = s[s.opt == o]
        ax.plot(q.h, q[ycol], marker=MARKERS[i], color=SERIES[i], label=SHORT.get(o, o))
    if ref is not None:
        for r in np.atleast_1d(ref):
            ax.axhline(r, color=INK2, lw=1, ls="--")
    ax.set_xlabel("altitude (m)")
    ax.set_ylabel(ylabel)
    if log:
        ax.set_yscale("log")
    sec = ax.secondary_xaxis("top", functions=(lambda m: m * FT, lambda f: f / FT))
    sec.set_xlabel("ft", color=INK2)


def main():
    T = []
    d = pd.read_csv(os.path.join(RES, "main.csv"))
    s = summarise(d)
    a_opts = [o for o in SHORT if o.startswith("A") and o in set(s.opt)]
    b_opts = [o for o in SHORT if o.startswith("B") and o in set(s.opt)]

    # fig 1: detection vs altitude
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    line_panel(axs[0], s, a_opts, "det", "detection rate (all 4 grounds)")
    line_panel(axs[1], s, b_opts, "det", "")
    axs[0].set_title("Option A: LED constellation", loc="left")
    axs[1].set_title("Option B: AprilTag (after false-positive filter)", loc="left")
    for ax in axs:
        ax.legend(loc="lower left", fontsize=7.5)
        ax.set_ylim(-0.03, 1.03)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig1_detection_vs_altitude.png"), dpi=130); plt.close(fig)

    # fig 2: lateral + yaw errors for the key options
    fig, axs = plt.subplots(1, 3, figsize=(13, 3.8))
    line_panel(axs[0], s, KEY, "latray95", "p95 lateral error (cm)\nbearing x known height", ref=[2, 5], log=True)
    line_panel(axs[1], s, KEY, "lat95", "p95 lateral error (cm)\nfull PnP translation", ref=[2, 5], log=True)
    line_panel(axs[2], s, KEY, "yaw95", "p95 |yaw error| (deg)\n2-D similarity fit", ref=2)
    axs[2].set_ylim(0, 2.3)
    axs[0].legend(loc="lower right", fontsize=7.5)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig2_errors_vs_altitude.png"), dpi=130); plt.close(fig)

    # fig 3: height error (bias and spread)
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.6))
    line_panel(axs[0], s, KEY, "dz_mean", "mean height error (cm)\n+ = estimated too far")
    line_panel(axs[1], s, KEY, "dz95", "p95 height scatter about the mean (cm)", log=True)
    axs[0].legend(loc="upper left", fontsize=7.5)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig3_height_error.png"), dpi=130); plt.close(fig)

    s["Option"] = s.opt.map(lambda o: SHORT.get(o, o))
    s["alt"] = s.h.map(lambda h: f"{h:g} m ({h * FT:.0f} ft)")
    for c, nd in (("det", 2), ("latray_med", 2), ("latray95", 2), ("lat95", 1), ("dz_mean", 1), ("dz95", 1),
                  ("yaw_med", 2), ("yaw95", 2), ("yawpnp95", 2)):
        s[c + "_s"] = s[c].map(lambda v: fmt(v, nd))
    T.append("### Main sweep: every option x altitude (4 grounds pooled, JPEG Q80, "
             f"{int(s.n.iloc[0])} random poses per cell)\n")
    T.append(md_table(s, ["Option", "alt", "det_s", "wrong", "wrong_raw", "latray_med_s", "latray95_s", "lat95_s",
                          "dz_mean_s", "dz95_s", "yaw_med_s", "yaw95_s", "yawpnp95_s"],
                      ["Option", "Altitude", "Detected", "Wrong ID (filtered)", "Wrong ID (raw)",
                       "Lateral median cm (bearing)", "Lateral p95 cm (bearing)", "Lateral p95 cm (PnP)",
                       "Height bias cm", "Height p95 cm", "Yaw median deg", "Yaw p95 deg",
                       "Yaw p95 deg (from PnP R)"]))
    gb = d.groupby(["opt", "ground"]).detected.mean().unstack().reset_index()
    gb["Option"] = gb.opt.map(lambda o: SHORT.get(o, o))
    for g in ("grass", "concrete", "asphalt", "real"):
        gb[g] = gb[g].map(lambda v: f"{v:.2f}")
    T.append("\n\n### Detection rate by ground (all altitudes 3-12 m pooled)\n")
    T.append(md_table(gb, ["Option", "grass", "concrete", "asphalt", "real"],
                      ["Option", "grass", "concrete", "asphalt", "real clip (grass)"]))
    d9 = d[d.h >= 9]
    gb9 = d9.groupby(["opt", "ground"]).detected.mean().unstack().reset_index()
    gb9["Option"] = gb9.opt.map(lambda o: SHORT.get(o, o))
    for g in ("grass", "concrete", "asphalt", "real"):
        gb9[g] = gb9[g].map(lambda v: f"{v:.2f}")
    T.append("\n\n### Detection rate by ground, altitudes 9.1-12 m only\n")
    T.append(md_table(gb9, ["Option", "grass", "concrete", "asphalt", "real"],
                      ["Option", "grass", "concrete", "asphalt", "real clip (grass)"]))

    # stress
    p = os.path.join(RES, "stress.csv")
    if os.path.exists(p):
        st = pd.read_csv(p)
        st["lat_ray"] *= 100
        fac = [("jpeg", "MJPEG quality", [95, 80, 60, 40, 20]), ("blur", "extra motion blur (px)", [0, 1, 2, 3, 4, 6]),
               ("psf", "optical blur sigma (px)", [0.5, 0.8, 1.2, 1.6, 2.0])]
        base = st[st.factor == "baseline"]
        opts = [o for o in ["A ir940_bp940_200mW diff", "A red630_nofilt_200mW diff", "B tag36h11 30cm pupil",
                            "B tag25h9 30cm pupil", "B tag16h5 30cm pupil"] if o in set(st.opt)]
        fig, axs = plt.subplots(2, 3, figsize=(13, 6.6))
        rows = []
        for j, (f, lab, levels) in enumerate(fac):
            for i, o in enumerate(opts):
                xs, det, lat = [], [], []
                for lv in levels:
                    if (f == "jpeg" and lv == 80) or (f == "blur" and lv == 0) or (f == "psf" and lv == 0.8):
                        q = base[base.opt == o]
                    else:
                        q = st[(st.opt == o) & (st.factor == f) & (st.level == lv)]
                    if len(q) == 0:
                        continue
                    xs.append(lv); det.append(q.detected.mean()); lat.append(p95(q.lat_ray))
                    rows.append(dict(Option=SHORT[o], Factor=lab, Level=lv, Detected=f"{q.detected.mean():.2f}",
                                     Lat=fmt(p95(q.lat_ray), 2), Yaw=fmt(p95(q.yaw_sim), 2)))
                axs[0, j].plot(xs, det, marker=MARKERS[i], color=SERIES[i], label=SHORT[o])
                axs[1, j].plot(xs, lat, marker=MARKERS[i], color=SERIES[i])
            axs[0, j].set_xlabel(lab); axs[1, j].set_xlabel(lab)
            axs[0, j].set_ylim(-0.03, 1.03); axs[1, j].set_yscale("log")
            if f == "jpeg":
                axs[0, j].invert_xaxis(); axs[1, j].invert_xaxis()
        axs[0, 0].set_ylabel("detection rate"); axs[1, 0].set_ylabel("p95 lateral error, bearing (cm)")
        axs[0, 0].legend(fontsize=7.5, loc="lower left")
        fig.suptitle("Stress at 9.1 m (30 ft), grass + concrete + asphalt pooled; one factor varied at a time",
                     x=0.01, ha="left")
        fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig4_stress_9m.png"), dpi=130); plt.close(fig)
        for f, lab in (("glints30", "30 background glints"), ("tag_glint", "sun glint on the tag"),
                       ("ae_low", "exposure protects the tag (ground at 10% FS)")):
            for o in opts:
                q = st[(st.opt == o) & (st.factor == f)]
                if len(q):
                    rows.append(dict(Option=SHORT[o], Factor=lab, Level="on", Detected=f"{q.detected.mean():.2f}",
                                     Lat=fmt(p95(q.lat_ray), 2), Yaw=fmt(p95(q.yaw_sim), 2)))
        for o in opts:  # per-ground baseline, to show asphalt
            for g in ("grass", "concrete", "asphalt"):
                q = base[(base.opt == o) & (base.ground == g)]
                if len(q):
                    rows.append(dict(Option=SHORT[o], Factor="baseline by ground", Level=g,
                                     Detected=f"{q.detected.mean():.2f}", Lat=fmt(p95(q.lat_ray), 2),
                                     Yaw=fmt(p95(q.yaw_sim), 2)))
                    q2 = st[(st.opt == o) & (st.ground == g) & (st.factor == "ae_low")]
                    if len(q2):
                        rows.append(dict(Option=SHORT[o], Factor="exposure protects the tag, by ground", Level=g,
                                         Detected=f"{q2.detected.mean():.2f}", Lat=fmt(p95(q2.lat_ray), 2),
                                         Yaw=fmt(p95(q2.yaw_sim), 2)))
        T.append("\n\n### Stress at 9.1 m (one factor at a time)\n")
        T.append(md_table(pd.DataFrame(rows), ["Option", "Factor", "Level", "Detected", "Lat", "Yaw"],
                          ["Option", "Factor", "Level", "Detected", "Lateral p95 cm (bearing)", "Yaw p95 deg"]))

    # tag size
    p = os.path.join(RES, "size.csv")
    if os.path.exists(p):
        sz = pd.read_csv(p)
        fams = ["tag36h11", "tag25h9", "tag16h5"]
        fig, axs = plt.subplots(1, 3, figsize=(13, 3.6), sharey=True)
        rows = []
        for j, fam in enumerate(fams):
            q = sz[sz.fam == fam]
            for i, outer in enumerate(sorted(q.outer.unique())):
                r = q[q.outer == outer].groupby("h").detected.mean()
                axs[j].plot(r.index, r.values, marker="o", color=BLUES[i], label=f"{outer * 100:.0f} cm")
                n = {"tag36h11": 6, "tag25h9": 5, "tag16h5": 4}[fam]
                for h, v in r.items():
                    rows.append(dict(fam=fam, size=f"{outer * 100:.0f}", h=h, det=v,
                                     ppc=outer / (n + 4) * 914 / h))
            axs[j].set_title(fam, loc="left"); axs[j].set_xlabel("altitude (m)")
        axs[0].set_ylabel("detection rate (concrete)"); axs[2].legend(title="tag size incl. quiet zone", fontsize=7.5)
        fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig5_tag_size.png"), dpi=130); plt.close(fig)
        R = pd.DataFrame(rows)
        piv = R.pivot_table(index=["fam", "size"], columns="h", values="det").reset_index()
        hs = [c for c in piv.columns if isinstance(c, float)]
        for h in hs:
            piv[h] = piv[h].map(lambda v: f"{v:.2f}")
        T.append("\n\n### Tag size x altitude, detection rate (concrete, pupil, filtered)\n")
        T.append(md_table(piv, ["fam", "size"] + hs, ["family", "size cm"] + [f"{h:g} m" for h in hs]))
        ok = R[R.det >= 0.9]
        lim = R.assign(ok=R.det >= 0.9).sort_values("ppc")
        T.append("\n\nSmallest pixels-per-cell with >= 90% detection, per family: " + ", ".join(
            f"{fam} {lim[(lim.fam == fam) & lim.ok].ppc.min():.1f} px" for fam in fams))

    # averaging
    p = os.path.join(RES, "avg.csv")
    if os.path.exists(p):
        av = pd.read_csv(p)
        av["lat_ray"] *= 100
        fig, axs = plt.subplots(1, 2, figsize=(10, 3.6))
        rows = []
        for i, o in enumerate([k for k in KEY if k in set(av.opt)]):
            q = av[av.h == 9.144].groupby("N")
            r = av[(av.opt == o) & (av.h == 9.144)].groupby("N")
            lat = r.lat_ray.apply(p95); yaw = r.yaw_sim.apply(p95)
            axs[0].plot(lat.index, lat.values, marker=MARKERS[i], color=SERIES[i], label=SHORT[o])
            axs[1].plot(yaw.index, yaw.values, marker=MARKERS[i], color=SERIES[i])
            for h in sorted(av.h.unique()):
                for N, x in av[(av.opt == o) & (av.h == h)].groupby("N"):
                    rows.append(dict(Option=SHORT[o], h=f"{h:g}", N=N, Lat=fmt(p95(x.lat_ray), 2),
                                     Yaw=fmt(p95(x.yaw_sim), 2), dz=fmt(np.nanmean(x.dz) * 100, 1)))
        for ax, lab, ref in ((axs[0], "p95 lateral error, bearing (cm)", 2), (axs[1], "p95 |yaw error| (deg)", 2)):
            ax.set_xscale("log"); ax.set_xlabel("frames averaged, N (static payload)")
            ax.set_xticks([1, 5, 10, 25], ["1", "5", "10", "25"]); ax.minorticks_off()
            ax.set_ylabel(lab); ax.axhline(ref, color=INK2, lw=1, ls="--"); ax.set_ylim(0, 2.3)
        axs[0].legend(fontsize=7.5, loc="center right")
        fig.suptitle("Averaging N frames at 9.1 m (30 ft), grass", x=0.01, ha="left")
        fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig6_averaging.png"), dpi=130); plt.close(fig)
        T.append("\n\n### Averaging N frames (static payload, grass)\n")
        T.append(md_table(pd.DataFrame(rows), ["Option", "h", "N", "Lat", "Yaw", "dz"],
                          ["Option", "Altitude m", "N", "Lateral p95 cm (bearing)", "Yaw p95 deg",
                           "Height bias cm"]))

    # false positives
    p = os.path.join(RES, "false.csv")
    if os.path.exists(p):
        fp = pd.read_csv(p)
        fp["what"] = fp.apply(lambda r: f"{r.fam} ({r.backend})" if r.kind == "tag" else f"LED {r.led}", axis=1)
        if "n_false_raw" not in fp:
            fp["n_false_raw"] = fp.n_false
        g = fp.groupby(["what", "ground"]).agg(frames=("n_false", "size"), raw=("n_false_raw", "sum"),
                                               filt=("n_false", "sum")).reset_index()
        g["raw_pf"] = (g.raw / g.frames).map(lambda v: f"{v:.3f}")
        g["filt_pf"] = (g.filt / g.frames).map(lambda v: f"{v:.3f}")
        T.append("\n\n### False detections with no payload in view (30 glints per frame)\n")
        T.append(md_table(g, ["what", "ground", "frames", "raw_pf", "filt_pf"],
                          ["Detector", "Ground", "Frames", "False per frame (raw)",
                           "False per frame (filtered / LED geometry)"]))

    # blink decoding
    p = os.path.join(RES, "blink.csv")
    if os.path.exists(p):
        bl = pd.read_csv(p)
        bl["led"] = bl.led.fillna("")
        rows = []
        for (led, h), x in bl[bl.led != ""].groupby(["led", "h"]):
            rows.append(dict(LED=led, h=f"{h:g}", seqs=len(x), ok=f"{(x.correct > 0).mean():.2f}",
                             wrong=int(x.wrong.sum()), ms=f"{x.decode_ms_per_frame.median():.0f}"))
        nb = bl[bl.led == ""]
        T.append("\n\n### Blink-code ID decoding (1.2 s sequences at 100 FPS, 10 glints, camera sway)\n")
        T.append(md_table(pd.DataFrame(rows), ["LED", "h", "seqs", "ok", "wrong", "ms"],
                          ["LED", "Altitude m", "Sequences", "ID decoded", "Wrong IDs",
                           "Decode ms/frame (PC, under load)"]))
        T.append(f"\n\nNo-payload sequences: {len(nb)}, decoded IDs: {int(nb.n_ids.sum())} (any decoded ID would "
                 "be a false ID).")

    # timing
    p = os.path.join(RES, "timing.csv")
    if os.path.exists(p):
        tm = pd.read_csv(p)
        tm["ms"] = tm.ms.map(lambda v: f"{v:.2f}")
        tm["found"] = tm.found.fillna("").astype(str).str.replace(".0", "", regex=False)
        T.append("\n\n### Compute time per frame, this PC, one thread\n")
        T.append(md_table(tm, ["res", "h", "step", "ms", "found"], ["Resolution", "Altitude m", "Step", "ms", "found"]))

    with open(os.path.join(RES, "tables.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(T) + "\n")
    print("wrote figs/ and results/tables.md")


if __name__ == "__main__":
    main()
