"""Tables and figures for the unfiltered-camera extension (REPORT section 11).

Reads results/unfiltered.csv, unfiltered_poses.csv and hybrid.csv.
Writes results/tables_unfiltered.md and figs/fig7..fig10.

usage: python -m experiments.analyze_unfiltered [--k 3]
"""
import argparse
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from experiments.analyze import FIG, INK2, MARKERS, RES, SERIES, fmt, md_table, p95

DETS = ["old", "K1", "K2", "K3", "K4"]
DET_NAME = {"old": "old pair detector", "K1": "K=1 (all blobs, no timing)", "K2": "K=2", "K3": "K=3", "K4": "K=4"}
LEDS = ["630", "660", "850", "660+bp660"]
LED_NAME = {"630": "630 nm, no filter", "660": "660 nm, no filter", "850": "850 nm, no filter",
            "660+bp660": "660 nm + 660 bandpass"}
GR = ["grass", "concrete", "asphalt"]
POWERS = (0.005, 0.01, 0.02, 0.05, 0.1, 0.2)


def rates(x):
    """Rates over a group of sequence rows.
    det  = share of LED transitions with a correct pose AFTER the first one (steady state; a
           sequence with no pose at all counts 0). This is the 'detection rate' of the report.
    warm = share of all transitions, including those spent building the K-event chain."""
    n_frames = 120 * len(x)
    return pd.Series(dict(
        seqs=len(x),
        det=x.steady_rate.fillna(0).mean() if len(x) else np.nan,
        warm=x.n_ok.sum() / max(x.n_trans.sum(), 1),
        first_med=x.first_ok_ms.median(), first_p90=x.first_ok_ms.quantile(0.9),
        never=float(x.first_ok_ms.isna().mean()),
        wrong_pf=x.n_wrong.sum() / n_frames,
        id=x.id_ok.mean(), id_wrong=int(x.id_wrong.sum())))


def err_stats(p):
    return pd.Series(dict(lat95=p95(p.lat), yaw95=p95(p.yaw), n_pose=len(p)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", default="K3", help="detector used for the wavelength and power tables")
    a = ap.parse_args()
    K = a.k
    d = pd.read_csv(os.path.join(RES, "unfiltered.csv"))
    P = pd.read_csv(os.path.join(RES, "unfiltered_poses.csv"))
    T = []

    # ---------------------------------------------------------------- 1. gating
    d["sparkle"] = d["sparkle"].fillna(False).astype(bool) if "sparkle" in d else False
    P["sparkle"] = P["sparkle"].fillna(False).astype(bool) if "sparkle" in P else False
    CONDS = [(30, False, "30 glints (mixed)"), (100, False, "100 glints (mixed)"),
             (300, False, "300 glints (mixed)"), (100, True, "100 sparkle glints (all flicker)")]
    base = (d.I == 0.2) & (d.h == 9.144) & (d.led == "630")
    rows, curves = [], {}
    for n_gl, sp, cname in CONDS:
        g = d[base & (d.glints == n_gl) & (d.sparkle == sp)]
        e = d[(d.led == "empty") & (d.filt == "none") & (d.glints == n_gl) & (d.sparkle == sp)]
        for det in DETS:
            r = rates(g[g.det == det])
            ee = e[e.det == det]
            fpf = ee.n_wrong.sum() / max(120 * len(ee), 1)
            curves.setdefault(cname, []).append((r.det, r.first_med, fpf, r.id))
            rows.append(dict(C=cname, Detector=DET_NAME[det], det=fmt(r.det, 2),
                             **{f"g_{gr}": fmt(rates(g[(g.det == det) & (g.ground == gr)]).det, 2) for gr in GR},
                             warm=fmt(r.warm, 2), first=f"{fmt(r.first_med, 0)} / {fmt(r.first_p90, 0)}",
                             never=fmt(r.never, 2), wrong=fmt(r.wrong_pf, 4), id=fmt(r.id, 2), idw=r.id_wrong,
                             fpf=fmt(fpf, 4), nemp=120 * len(ee)))
    T.append("### Code gating at 9.1 m: 630 nm, no filter, 200 mW/sr\n\n"
             "Detected = share of LED transitions with a correct pose after the first one (steady state). "
             "Incl. warm-up = share of all transitions in the 1.2 s.\n\n"
             + md_table(pd.DataFrame(rows), ["C", "Detector", "det", "g_grass", "g_concrete", "g_asphalt", "warm",
                                             "first", "never", "wrong", "id", "idw", "fpf", "nemp"],
                        ["Glints", "Detector", "Detected", "grass", "concrete", "asphalt", "Incl. warm-up",
                         "First valid pose ms (median / p90)", "No pose in 1.2 s", "Wrong poses per frame (payload)",
                         "ID in 1.2 s", "Wrong IDs", "False constellations per empty frame", "Empty frames"])
             + "\n\nZero false constellations in N empty frames means a 95% upper bound of 3/N per frame.\n")

    fig, axs = plt.subplots(1, 3, figsize=(13, 3.6))
    x = np.arange(len(DETS))
    for i, (cname, vals) in enumerate(curves.items()):
        axs[0].plot(x, [v[0] for v in vals], marker=MARKERS[i], color=SERIES[i], label=cname)
        axs[1].plot(x, [v[1] for v in vals], marker=MARKERS[i], color=SERIES[i])
        axs[2].plot(x, [v[2] for v in vals], marker=MARKERS[i], color=SERIES[i])
    axs[0].set_ylim(-0.03, 1.03); axs[0].set_ylabel("detected after lock (share of transitions)")
    axs[1].set_ylabel("first valid pose, median (ms)")
    axs[2].set_ylabel("false constellations per empty frame")
    for ax in axs:
        ax.set_xticks(x, ["old", "K=1", "K=2", "K=3", "K=4"])
    axs[0].legend(loc="lower right", fontsize=7.5)
    fig.suptitle("Code gating at 9.1 m, 630 nm unfiltered, 200 mW/sr; grass + concrete + asphalt", x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig7_gating.png"), dpi=130); plt.close(fig)
    d = d[(d.glints == 30) & ~d.sparkle]
    P = P[(P.glints == 30) & ~P.sparkle]

    # ---------------------------------------------------------------- 2. wavelength
    w = d[(d.I == 0.2) & d.led.isin(LEDS) & (d.det == K)]
    pw = P[(P.I == 0.2) & P.led.isin(LEDS) & (P.det == K)]
    rows = []
    for led in LEDS:
        for h in (6.0, 9.144, 12.0):
            x_ = w[(w.led == led) & (w.h == h)]
            r = rates(x_); es = err_stats(pw[(pw.led == led) & (pw.h == h)])
            rows.append(dict(LED=LED_NAME[led], h=f"{h:g}", det=fmt(r.det, 2),
                             **{f"g_{gr}": fmt(rates(x_[x_.ground == gr]).det, 2) for gr in GR},
                             id=fmt(r.id, 2), first=fmt(r.first_med, 0), lat=fmt(es.lat95, 2), yaw=fmt(es.yaw95, 2)))
    T.append(f"### LED wavelength, 200 mW/sr, gated with {K.replace('K', 'K=')}, 30 glints\n\n"
             + md_table(pd.DataFrame(rows), ["LED", "h", "det", "g_grass", "g_concrete", "g_asphalt", "id", "first", "lat", "yaw"],
                        ["LED", "Altitude m", "Detected", "grass", "concrete", "asphalt", "ID in 1.2 s",
                         "First pose ms (median)", "Lateral p95 cm (bearing)", "Yaw p95 deg"]) + "\n")
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.6))
    for i, led in enumerate(LEDS):
        q = [rates(w[(w.led == led) & (w.h == h)]) for h in (6.0, 9.144, 12.0)]
        axs[0].plot([6, 9.144, 12], [r.det for r in q], marker=MARKERS[i], color=SERIES[i], label=LED_NAME[led])
        axs[1].plot([6, 9.144, 12], [r.id for r in q], marker=MARKERS[i], color=SERIES[i])
    axs[0].set_ylabel("detected (share of LED transitions)"); axs[1].set_ylabel("ID decoded within 1.2 s")
    for ax in axs:
        ax.set_xlabel("altitude (m)"); ax.set_ylim(-0.03, 1.03)
    axs[0].legend(loc="lower left", fontsize=7.5)
    fig.suptitle(f"LED wavelength at 200 mW/sr, gated ({K.replace('K', 'K=')}), grounds pooled", x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig8_wavelength.png"), dpi=130); plt.close(fig)

    # ---------------------------------------------------------------- 3. power
    pp = d[(d.h == 9.144) & d.led.isin(["630", "660"]) & (d.det == K)]
    pP = P[(P.h == 9.144) & P.led.isin(["630", "660"]) & (P.det == K)]
    rows, mins = [], {}
    for led in ("630", "660"):
        for I in POWERS:
            x_ = pp[(pp.led == led) & (pp.I == I)]
            r = rates(x_); es = err_stats(pP[(pP.led == led) & (pP.I == I)])
            worst_det = min(rates(x_[x_.ground == gr]).det for gr in GR)
            worst_id = min(rates(x_[x_.ground == gr]).id for gr in GR)
            ok = r.det >= 0.95 and r.id >= 0.80
            if ok and led not in mins:
                mins[led] = I
            rows.append(dict(LED=LED_NAME[led], I=f"{I * 1000:g}", det=fmt(r.det, 2), wdet=fmt(worst_det, 2),
                             id=fmt(r.id, 2), wid=fmt(worst_id, 2), lat=fmt(es.lat95, 2), yaw=fmt(es.yaw95, 2),
                             ok="yes" if ok else "no"))
    T.append(f"### LED power at 9.1 m, unfiltered, gated with {K.replace('K', 'K=')}, 30 glints\n\n"
             + md_table(pd.DataFrame(rows), ["LED", "I", "det", "wdet", "id", "wid", "lat", "yaw", "ok"],
                        ["LED", "mW/sr", "Detected after lock (pooled)", "Detected (worst ground)", "ID in 1.2 s (pooled)",
                         "ID (worst ground)", "Lateral p95 cm", "Yaw p95 deg", "Meets >= 0.95 and >= 0.80"])
             + "\n\nSmallest power meeting both (pooled over grounds): "
             + ", ".join(f"{LED_NAME[k]}: {v * 1000:g} mW/sr" for k, v in mins.items()) + "\n")
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.6))
    for i, led in enumerate(("630", "660")):
        q = [rates(pp[(pp.led == led) & (pp.I == I)]) for I in POWERS]
        axs[0].plot([1000 * I for I in POWERS], [r.det for r in q], marker=MARKERS[i], color=SERIES[i],
                    label=LED_NAME[led])
        axs[1].plot([1000 * I for I in POWERS], [r.id for r in q], marker=MARKERS[i], color=SERIES[i])
    axs[0].axhline(0.95, color=INK2, lw=1, ls="--"); axs[1].axhline(0.80, color=INK2, lw=1, ls="--")
    axs[0].set_ylabel("detected (share of LED transitions)"); axs[1].set_ylabel("ID decoded within 1.2 s")
    for ax in axs:
        ax.set_xscale("log"); ax.set_xticks([5, 10, 20, 50, 100, 200], ["5", "10", "20", "50", "100", "200"])
        ax.minorticks_off()
        ax.set_xlabel("LED radiant intensity (mW/sr)"); ax.set_ylim(-0.03, 1.03)
    axs[0].legend(loc="lower right", fontsize=7.5)
    fig.suptitle(f"LED power at 9.1 m (30 ft), unfiltered, gated ({K.replace('K', 'K=')}), grounds pooled", x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig9_power.png"), dpi=130); plt.close(fig)

    # ---------------------------------------------------------------- 3b. later 660 bandpass, same beacons
    fp = os.path.join(RES, "unfiltered_filter.csv")
    if os.path.exists(fp):
        f = pd.read_csv(fp)
        f = f[f.det == K]
        full = pd.read_csv(os.path.join(RES, "unfiltered.csv"))
        full = full[(full.det == K) & (full.h == 9.144)]
        full["sparkle"] = full["sparkle"].fillna(False).astype(bool) if "sparkle" in full else False
        rows = []
        for I, n_gl in ((0.001, 30), (0.002, 30), (0.005, 30), (0.01, 30), (0.2, 300)):
            x_ = f[(f.I == I) & (f.glints == n_gl)]
            u = full[(full.led == ("660" if n_gl == 30 else "630")) & (full.filt == "none") & (full.I == I)
                     & (full.glints == n_gl) & ~full.sparkle]
            r, ru = rates(x_), rates(u)
            rows.append(dict(I=f"{I * 1000:g}", G=n_gl, det=fmt(r.det, 2),
                             wdet=fmt(min(rates(x_[x_.ground == gr]).det for gr in GR), 2), id=fmt(r.id, 2),
                             udet=fmt(ru.det, 2) if len(u) else "not run", uid=fmt(ru.id, 2) if len(u) else "-"))
        T.append(f"### Same beacons + a 660 nm bandpass later (9.1 m, gated {K.replace('K', 'K=')})\n\n"
                 + md_table(pd.DataFrame(rows), ["I", "G", "det", "wdet", "id", "udet", "uid"],
                            ["mW/sr", "Glints", "Detected, filter (pooled)", "Detected, filter (worst ground)",
                             "ID, filter", "Detected, no filter", "ID, no filter"])
                 + "\n\n'No filter' at 300 glints is the 630 nm row of the gating table (same 200 mW/sr).\n")

    # ---------------------------------------------------------------- 4. hybrid
    hp = os.path.join(RES, "hybrid.csv")
    if os.path.exists(hp):
        hy = pd.read_csv(hp)
        hy["setup"] = hy.lid + ":" + hy.method
        names = {"led:led": "LEDs alone (black lid)", "tag:tag": "tag alone (grey lid)",
                 "hybrid:led": "hybrid lid, LEDs only", "hybrid:tag": "hybrid lid, tag only",
                 "hybrid:joint": "hybrid lid, joint fit", "hybrid:any": "hybrid lid, best available",
                 "hybrid20:led": "20 cm tag + LEDs on black: LEDs only",
                 "hybrid20:tag": "20 cm tag + LEDs on black: tag only",
                 "hybrid20:joint": "20 cm tag + LEDs on black: joint fit",
                 "hybrid20:any": "20 cm tag + LEDs on black: best available"}
        rows = []
        for ae in ("ground", "tag"):
            for fac in ("baseline", "tag_glint", "blur4"):
                for s in names:
                    for h in (1.0, 2.0, 3.0):
                        x_ = hy[(hy.ae == ae) & (hy.factor == fac) & (hy.setup == s) & (hy.h == h)]
                        if not len(x_):
                            continue
                        dd = x_[x_.detected]
                        rows.append(dict(AE="ground at 30% FS" if ae == "ground" else "tag-metered (paper at 70% FS)", F=fac,
                                         S=names[s], h=f"{h:g}", det=fmt(x_.detected.mean(), 2),
                                         **{f"g_{gr}": fmt(x_[x_.ground == gr].detected.mean(), 2) for gr in GR},
                                         lat=fmt(p95(dd.lat_cm), 3), ysim=fmt(p95(dd.yaw_sim), 2),
                                         ypnp=fmt(p95(dd.yaw_pnp), 2)))
        T.append("### Final approach (1-3 m): LEDs, tag36h11 30 cm, both; 30 glints\n\n"
                 + md_table(pd.DataFrame(rows), ["AE", "F", "S", "h", "det", "g_grass", "g_concrete", "g_asphalt",
                                                 "lat", "ysim", "ypnp"],
                            ["Exposure", "Factor", "Setup", "Altitude m", "Detected", "grass", "concrete", "asphalt",
                             "Lateral p95 cm (bearing)", "Yaw p95 deg (similarity)", "Yaw p95 deg (PnP)"]) + "\n")
        hb = hy[hy.lid.isin(["hybrid", "hybrid20"])].drop_duplicates("seed")
        rows = []
        for lk in ("hybrid", "hybrid20"):
            for ae in ("ground", "tag"):
                for fac in ("baseline", "tag_glint", "blur4"):
                    x_ = hb[(hb.ae == ae) & (hb.factor == fac) & (hb.lid == lk)]
                    rows.append(dict(L="LEDs in quiet zone" if lk == "hybrid" else "20 cm tag + LEDs on black",
                                     AE="ground at 30% FS" if ae == "ground" else "tag-metered", F=fac,
                                     on=fmt(x_.tag_on.astype(float).mean(), 2),
                                     off=fmt(x_.tag_off.astype(float).mean(), 2)))
        T.append("### Hybrid lids: tag found with the LEDs lit (ON frame) vs dark (OFF frame), 1-3 m pooled\n\n"
                 + md_table(pd.DataFrame(rows), ["L", "AE", "F", "on", "off"],
                            ["Lid", "Exposure", "Factor", "Tag found, LEDs on", "Tag found, LEDs off"]) + "\n")
        fig, axs = plt.subplots(1, 3, figsize=(13, 3.6))
        show = ["led:led", "tag:tag", "hybrid:any", "hybrid20:any"]
        for col, (ae, fac, title) in enumerate((("ground", "baseline", "ground at 30% FS"),
                                                ("tag", "baseline", "tag-metered exposure"),
                                                ("tag", "tag_glint", "tag-metered + sun glint on tag"))):
            for i, s in enumerate(show):
                q = [hy[(hy.ae == ae) & (hy.factor == fac) & (hy.setup == s) & (hy.h == h)] for h in (1.0, 2.0, 3.0)]
                axs[col].plot([1, 2, 3], [x_.detected.mean() if len(x_) else np.nan for x_ in q], marker=MARKERS[i],
                              color=SERIES[i], label=names[s])
            axs[col].set_title(title, loc="left"); axs[col].set_ylim(-0.03, 1.03); axs[col].set_xlabel("altitude (m)")
            axs[col].set_xticks([1, 2, 3])
        axs[0].set_ylabel("detected"); axs[0].legend(loc="lower left", fontsize=7.5)
        fig.suptitle("Final approach: availability of LEDs, tag and the hybrid lid (grounds pooled)", x=0.01, ha="left")
        fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig10_hybrid.png"), dpi=130); plt.close(fig)

    with open(os.path.join(RES, "tables_unfiltered.md"), "w", encoding="utf-8") as f:
        f.write("\n\n".join(T))
    print("wrote figs/fig7-10 and results/tables_unfiltered.md")


if __name__ == "__main__":
    main()
