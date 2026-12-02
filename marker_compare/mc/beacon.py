"""The compact 50 x 50 mm PCB beacon (dbvf_beacon_detect, layout v0.2.1 / PCB v0.3), for the
image-level renderer (REPORT section 13).

Copied, read-only, from dbvf_beacon_detect (docs/beacon_layout_v0.2.json, docs/BEACON_PCB_v0.3.md,
experiments/descent_study.py, experiments/power_budget.py):
  - five 660 nm LEDs sharing one blink code; four flat (A-D, one per quadrant), E raised 15 mm on
    a post. Beacon frame: x, y on the board, z up toward the sky, origin at the board centre;
  - LED: ams OSRAM OSLON SSL 120 hyper red GH CSSPM1.24, typ ~480 mW at 350 mA, 120 deg; taken as
    Lambertian, on-axis intensity I0 = (480 / pi) / 350 mW/sr per mA (power_budget.py), scaled
    linearly with current (ASSUMED; real LEDs are slightly more efficient at low current);
  - the error model and staged estimator of descent_study.py (nominal scenario).

New here (ASSUMPTIONS): black solder mask rho 0.08; the LED emitter seen as a Gaussian of
sigma 0.6 mm (a ~2.5 mm dome); defocus as in descent_study (focus at 3 m) but with this study's
f/2.8 lens.
"""
import numpy as np
from scipy.special import erf

from . import scene

# Nominal LED positions (A-E), template v0.2.1. Canonical copy: dbvf-beacon
# device/hardware/beacon_layout_v0.2.json (mm there, metres here). Keep the two in step.
P_NOM = np.array([[19.0, 19.3, 0.0], [-19.9, 12.0, 0.0], [-22.6, -17.9, 0.0], [21.3, -15.3, 0.0],
                  [-2.6, 20.5, 15.0]]) / 1000.0
NAMES = "ABCDE"
MW_SR_PER_MA = (480 / np.pi) / 350          # on-axis mW/sr per mA, OSLON SSL 120 GH CSSPM1.24 (typ)
LED_SIGMA_M = 0.0006                        # emitter footprint, Gaussian sigma (ASSUMED)
BOARD_RHO = 0.08                            # black solder mask (ASSUMED)
BOARD_M = 0.05
F_NUMBER, FOCUS_M, PIX_M, FX = 2.8, 3.0, 3e-6, 914.0

# descent_study.py, nominal scenario (1-sigma unless stated)
NOMINAL = dict(fx_rel=0.003, pp_px=1.0, att_deg=0.5, rf_rel=0.01, rf_abs=0.02, xy_mm=0.05, post_h_mm=0.3,
               post_tilt_deg=2.0, slope_deg=5.0, tilt_deg=10.0)


def rot(roll, pitch, yaw):
    """Same convention as descent_study.py: Rz(yaw) Rx(roll) Ry(pitch)."""
    def Rx(a):
        return np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    def Ry(a):
        return np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    def Rz(a):
        return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    return Rz(yaw) @ Rx(roll) @ Ry(pitch)


def small_rot(rng, sigma_deg):
    return scene.rot_xyz(*rng.normal(0, np.radians(sigma_deg), 3))


def built_board(rng, S=NOMINAL):
    """True LED positions of one manufactured board: placement error, post height and post tilt."""
    P = P_NOM.copy()
    P[:, :2] += rng.normal(scale=S["xy_mm"] / 1000, size=(5, 2))
    base = P[4].copy()
    base[2] = 0.0
    h = P_NOM[4, 2] + rng.normal(scale=S["post_h_mm"] / 1000)
    tilt = np.radians(abs(rng.normal(scale=S["post_tilt_deg"])))
    az = rng.uniform(0, 2 * np.pi)
    P[4] = base + h * np.array([np.sin(tilt) * np.cos(az), np.sin(tilt) * np.sin(az), np.cos(tilt)])
    return P


_pay = None


def board_payload():
    global _pay
    if _pay is None:
        _pay = scene.Payload(np.full((100, 100), BOARD_RHO, np.float32), lid_m=BOARD_M)
    return _pay


def defocus_sigma_px(dist_m):
    """Optical blur: sigma = hypot(0.8, blur-circle diameter / 2.5), lens focused at FOCUS_M."""
    fl = FX * PIX_M
    diam = (fl / F_NUMBER) * fl * abs(1 / dist_m - 1 / FOCUS_M) / PIX_M
    return float(np.hypot(0.8, diam / 2.5))


def peak_fraction(sigma):
    """Share of a Gaussian spot's flux in its brightest pixel (spot centred on the pixel)."""
    return float(erf(1 / (2 * np.sqrt(2) * sigma)) ** 2)


def add_spot(img, u, v, flux, sigma):
    """Pixel-integrated Gaussian spot (sub-pixel exact), total `flux` DN10."""
    r = int(np.ceil(4 * sigma + 2))
    x0, y0 = int(np.floor(u)) - r, int(np.floor(v)) - r
    xs, ys = np.arange(x0, x0 + 2 * r + 2), np.arange(y0, y0 + 2 * r + 2)
    s2 = np.sqrt(2) * sigma
    fx = 0.5 * (erf((xs + 0.5 - u) / s2) - erf((xs - 0.5 - u) / s2))
    fy = 0.5 * (erf((ys + 0.5 - v) / s2) - erf((ys - 0.5 - v) / s2))
    H, W = img.shape
    xa, xb, ya, yb = max(x0, 0), min(x0 + len(xs), W), max(y0, 0), min(y0 + len(ys), H)
    if xa >= xb or ya >= yb:
        return
    img[ya:yb, xa:xb] += flux * np.outer(fy[ya - y0:yb - y0], fx[xa - x0:xb - x0])


def pose_geometry(rng, h, S=NOMINAL, off=None, tilt=True, slope=True, yaw=None):
    """descent_study.py geometry. Returns dict with world->camera R_cw, camera centre C_w (world, beacon
    at the origin), slope rotation (beacon -> world), beacon->camera R_cb, t_cb."""
    sl = rot(np.radians(rng.normal(scale=S["slope_deg"] / 1.4)), np.radians(rng.normal(scale=S["slope_deg"] / 1.4)), 0) \
        if slope else np.eye(3)
    roll, pitch = np.radians(rng.uniform(-S["tilt_deg"], S["tilt_deg"], 2)) if tilt else (0.0, 0.0)
    yaw = rng.uniform(0, 2 * np.pi) if yaw is None else yaw
    if off is None:
        half_w, half_h = h * (1280 / 2 - 60) / FX, h * (800 / 2 - 60) / FX
        off = np.array([rng.uniform(-1, 1) * max(half_w - 0.05, 0) * 0.7, rng.uniform(-1, 1) * max(half_h - 0.05, 0) * 0.7])
    C_w = np.array([off[0], off[1], h])
    R_cw = rot(np.pi + roll, pitch, yaw).T
    R_cb = R_cw @ sl
    C_b = sl.T @ C_w
    R_nadir = rot(np.pi, 0, yaw).T
    return dict(R_cw=R_cw, C_w=C_w, slope=sl, R_cb=R_cb, t_cb=-R_cb @ C_b, R_rel=R_cw @ R_nadir.T, yaw=yaw)
