"""Tables and figures for the 50 mm PCB beacon (REPORT section 13).

Reads results/beacon_power.csv, beacon_descent.csv, beacon_glints.csv.
Writes results/tables_beacon.md and figs/fig14_beacon_descent.png, fig15_beacon_power.png.

usage: python -m experiments.analyze_beacon
"""
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from experiments.analyze import FIG, INK2, MARKERS, RES, SERIES, fmt, md_table

T = []
GR = ["grass", "concrete", "asphalt"]
# descent_study.py, corrected nominal (docs/BEACON_PCB_v0.3.md section 1): lateral relative to
# gravity, median [p95] cm; yaw from PnP, median [p95] deg
DS = {9.144: (11, 23, None, None), 5.0: (6.6, 14, None, None), 3.0: (3.0, 6.8, 0.28, 0.71), 2.0: (2.2, 4.4, 0.18, 0.60),
      1.5: (1.6, 3.3, 0.14, 0.43), 1.0: (1.1, 2.2, 0.11, 0.43), 0.5: (0.53, 1.1, 0.09, 0.44),
      0.3: (0.34, 0.64, 0.09, 0.36), 0.15: (0.14, 0.32, 0.08, 0.34)}
LIT_MAH, DUTY, MCU_MA = 0.8 * 350, 0.5, 15.0     # usable capacity, code duty, XIAO ESP32-C6 mid (power_budget.py)


def q(x, p):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(np.percentile(x, p)) if len(x) >= 3 else np.nan


def lit_hours(ma_per_led):
    return LIT_MAH / (5 * ma_per_led * DUTY + MCU_MA)


def power():
    p = os.path.join(RES, "beacon_power.csv")
    if not os.path.exists(p):
        return None
    d = pd.read_csv(p)
    rows, mins = [], {}
    for filt in ("none", "bp660_30"):
        for qe in (0.3, 0.55, 0.7):
            x = d[(d.filt == filt) & (d.qe == qe)]
            for mA in sorted(x.mA.unique()):
                y = x[x.mA == mA]
                worst = min(y[y.ground == g].far_rate.mean() for g in GR)
                if worst >= 0.95 and (filt, qe) not in mins:
                    mins[(filt, qe)] = mA
                rows.append(dict(F="no filter" if filt == "none" else "660/30 bandpass", qe=qe, mA=f"{mA:g}",
                                 tot=f"{5 * mA:g}", det=fmt(y.far_rate.mean(), 2), worst=fmt(worst, 2),
                                 **{f"g_{g}": fmt(y[y.ground == g].far_rate.mean(), 2) for g in GR},
                                 vis=fmt(y.far_vis_cm.median(), 2), hrs=fmt(lit_hours(mA), 1)))
    T.append("### Power: detection at the edge of the field (9.1 m altitude, beacon 60 px from the image edge, 32 deg "
             "off axis), full sun, 30 glints, 6 sequences per ground\n\n"
             + md_table(pd.DataFrame(rows), ["F", "qe", "mA", "tot", "det", "worst", "g_grass", "g_concrete", "g_asphalt",
                                             "vis", "hrs"],
                        ["Camera", "QE at 660 nm (assumed)", "mA per LED", "Peak total mA", "Detected (pooled)",
                         "Worst ground", "grass", "concrete", "asphalt", "Centroid error cm (vision only)",
                         "Lit hours on 350 mAh"])
             + "\n\nLit hours: 80% of 350 mAh, LEDs on 50% of the time, plus 15 mA for the XIAO ESP32-C6 "
               "(mid-range of power_budget.py's 3-30 mA).\n")
    rows = []
    for filt in ("none", "bp660_30"):
        for qe in (0.3, 0.55, 0.7):
            x = d[(d.filt == filt) & (d.qe == qe)]
            ms = sorted(x.mA.unique())
            worst = {m: min(x[(x.mA == m) & (x.ground == g)].far_rate.mean() for g in GR) for m in ms}
            ceil = max(worst.values())
            knee = next(m for m in ms if worst[m] >= 0.9 * ceil)
            rows.append(dict(F="no filter" if filt == "none" else "660/30 bandpass", qe=qe, ceil=fmt(ceil, 2),
                             knee=f"{knee:g}", tot=f"{5 * knee:g}", hrs=fmt(lit_hours(knee), 1),
                             m95="-" if (filt, qe) not in mins else f"{mins[(filt, qe)]:g}"))
    T.append("### Minimum current at the edge of the field (9.1 m altitude, worst ground)\n\n"
             + md_table(pd.DataFrame(rows), ["F", "qe", "ceil", "knee", "tot", "hrs", "m95"],
                        ["Camera", "QE at 660 nm (assumed)", "Edge ceiling (best worst-ground rate at any current)",
                         "Knee: mA per LED reaching 90% of the ceiling", "Peak total mA", "Lit hours at the knee",
                         "Smallest mA with >= 95% worst-ground"])
             + "\n\nAt the very edge, camera sway carries the beacon in and out of the frame; each re-entry costs three "
               "transitions before the gate re-opens, so even unlimited light stays near 0.9. Toward the centre the same "
               "tracker reaches 0.97-0.99 (Section 13.2).\n")
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8), sharey=True)
    for j, filt in enumerate(("none", "bp660_30")):
        for i, qe in enumerate((0.3, 0.55, 0.7)):
            x = d[(d.filt == filt) & (d.qe == qe)]
            ms = sorted(x.mA.unique())
            ax[j].plot(ms, [min(x[(x.mA == m) & (x.ground == g)].far_rate.mean() for g in GR) for m in ms],
                       marker=MARKERS[i], color=SERIES[i], label=f"QE(660) = {qe}")
        ax[j].axhline(0.95, color=INK2, lw=1, ls="--")
        ax[j].set_xscale("log"); ax[j].set_xlabel("LED current per LED (mA)")
        ax[j].set_title("no filter" if filt == "none" else "660/30 nm bandpass", loc="left", fontsize=9)
    ax[0].set_ylabel("detected, worst ground"); ax[0].set_ylim(-0.03, 1.03); ax[0].legend(fontsize=7.5)
    fig.suptitle("50 mm beacon at the edge of the field, 9.1 m, full sun", x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig15_beacon_power.png"), dpi=130); plt.close(fig)
    return mins


def descent():
    p = os.path.join(RES, "beacon_descent.csv")
    if not os.path.exists(p):
        return
    d = pd.read_csv(p)
    cfgs = [(f, m) for f, m in d[["filt", "mA"]].drop_duplicates().itertuples(index=False)]
    rows = []
    curves = {}
    for filt, mA in cfgs:
        lab = f"{'no filter' if filt == 'none' else '660/30 bandpass'}, {mA:g} mA/LED"
        for h in sorted(d.h.unique(), reverse=True):
            x = d[(d.filt == filt) & (d.mA == mA) & (d.h == h)]
            near_ok = x.n_near.sum() / max(x.n_near_try.sum(), 1) if x.n_near_try.sum() else np.nan
            use_near = h <= 3.0 and x.g_lat_cm.notna().mean() >= 0.5
            lat = x.g_lat_cm if use_near else x.far_lat_cm
            ds = DS.get(round(h, 3)) or DS.get(h)
            rows.append(dict(C=lab, h=f"{h:g}", det=fmt(x.far_rate.mean(), 2),
                             stage="g-PnP" if use_near else "far",
                             lat=f"{fmt(q(lat, 50), 2)} [{fmt(q(lat, 95), 2)}]",
                             ds="-" if ds is None else f"{ds[0]:g} [{ds[1]:g}]",
                             vis=fmt(q(x.far_vis_cm, 50), 2),
                             latb=f"{fmt(q(x.lat_b_cm, 50), 2)} [{fmt(q(x.lat_b_cm, 95), 2)}]" if x.lat_b_cm.notna().any() else "-",
                             yaw=f"{fmt(q(x.yaw_deg, 50), 2)} [{fmt(q(x.yaw_deg, 95), 2)}]" if x.yaw_deg.notna().any() else "-",
                             dsy="-" if ds is None or ds[2] is None else f"{ds[2]:g} [{ds[3]:g}]",
                             mis=fmt(x.misid_rate.mean(), 3) if x.misid_rate.notna().any() else "-",
                             pk=fmt(x.peak_dn.median(), 0), sat=fmt(x.sat.astype(float).mean(), 2),
                             e=fmt(x.exposure.median(), 3), sg=fmt(x.sigma_px.median(), 2)))
            curves.setdefault(lab, []).append((h, x.far_rate.mean(), q(lat, 50), q(lat, 95), q(x.yaw_deg, 95)))
    T.append("### Descent 9.1 m -> 0.15 m (nominal error model of descent_study.py; 12 sequences per ground and height)\n\n"
             + md_table(pd.DataFrame(rows), ["C", "h", "det", "stage", "lat", "ds", "vis", "latb", "yaw", "dsy", "mis",
                                             "pk", "sat", "e", "sg"],
                        ["Configuration", "Height m", "Detected", "Stage", "Lateral, world, cm median [p95]",
                         "descent_study nominal", "Vision-only far centroid cm", "Lateral, beacon frame (unaided PnP)",
                         "Yaw deg median [p95]", "descent_study yaw", "MisID", "Peak DN", "Saturated", "Exposure scale",
                         "Blur sigma px"])
             + "\n\nWorld lateral: gravity-aided PnP at <= 3 m when the 5 dots resolve in most sequences, otherwise the far "
               "stage (cluster centroid x rangefinder). One estimate per sequence (median over its frames).\n")
    fig, axs = plt.subplots(1, 3, figsize=(14, 3.8))
    for i, (lab, cv) in enumerate(curves.items()):
        cv = sorted(cv)
        hs = [c[0] for c in cv]
        axs[0].plot(hs, [c[1] for c in cv], marker=MARKERS[i], color=SERIES[i], label=lab)
        axs[1].plot(hs, [c[2] for c in cv], marker=MARKERS[i], color=SERIES[i])
        axs[1].plot(hs, [c[3] for c in cv], marker=MARKERS[i], color=SERIES[i], ls=":", alpha=0.7)
        axs[2].plot(hs, [c[4] for c in cv], marker=MARKERS[i], color=SERIES[i])
    hs = sorted(DS)
    axs[1].plot(hs, [DS[h][0] for h in hs], color=INK2, ls="--", label="descent_study median")
    axs[2].plot([h for h in hs if DS[h][3]], [DS[h][3] for h in hs if DS[h][3]], color=INK2, ls="--")
    axs[0].set_ylabel("detected after lock"); axs[0].set_ylim(-0.03, 1.03)
    axs[1].set_ylabel("lateral, world (cm): median, p95 dotted"); axs[1].set_yscale("log")
    axs[2].set_ylabel("yaw p95 (deg)")
    for ax in axs:
        ax.set_xscale("log"); ax.set_xlabel("height (m)")
        ax.set_xticks([0.15, 0.3, 0.5, 1, 2, 3, 5, 9.144], ["0.15", "0.3", "0.5", "1", "2", "3", "5", "9.1"]); ax.minorticks_off()
    axs[0].legend(fontsize=7.5, loc="lower left"); axs[1].legend(fontsize=7.5, loc="upper left")
    fig.suptitle("50 mm beacon, full descent, rendered (dashed: descent_study.py nominal)", x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig14_beacon_descent.png"), dpi=130); plt.close(fig)


def glints():
    p = os.path.join(RES, "beacon_glints.csv")
    if not os.path.exists(p):
        return
    d = pd.read_csv(p)
    d["sparkle"] = d["sparkle"].fillna(False).astype(bool) if "sparkle" in d else False
    d["near_glints"] = d["near_glints"].fillna(0) if "near_glints" in d else 0
    rows = []
    for (filt, mA), g in d.groupby(["filt", "mA"]):
        for h in (9.144, 3.0):
            for name, sel in (("30 mixed", (g.glints == 30) & (g.near_glints == 0)), ("100 mixed", (g.glints == 100) & ~g.sparkle),
                              ("300 mixed", g.glints == 300), ("100 sparkle", g.sparkle),
                              ("30 mixed + 10 flickering beside the board", g.near_glints > 0)):
                x = g[sel & (g.h == h)]
                rows.append(dict(C=f"{'no filter' if filt == 'none' else '660/30'}, {mA:g} mA", h=f"{h:g}", G=name,
                                 det=fmt(x.far_rate.mean(), 2), wr=int(x.far_wrong.sum()),
                                 vis=f"{fmt(q(x.far_vis_cm, 50), 2)} [{fmt(q(x.far_vis_cm, 95), 2)}]",
                                 near=fmt(x.n_near.sum() / max(x.n_near_try.sum(), 1), 2) if h <= 3 else "-",
                                 mis=fmt(x.misid_rate.mean(), 3) if h <= 3 and "misid_rate" in x and x.misid_rate.notna().any() else "-"))
    T.append("### Glints and code gating (K = 3) with the closely spaced LEDs\n\n"
             + md_table(pd.DataFrame(rows), ["C", "h", "G", "det", "wr", "vis", "near", "mis"],
                        ["Configuration", "Height m", "Glints", "Detected", "Wrong clusters", "Vision-only centroid cm median [p95]",
                         "Near: 5-dot pose solved", "MisID"]) + "\n")


def main():
    power()
    descent()
    glints()
    with open(os.path.join(RES, "tables_beacon.md"), "w", encoding="utf-8") as f:
        f.write("\n\n".join(T))
    print("wrote results/tables_beacon.md and figs/fig14-15")


if __name__ == "__main__":
    main()
