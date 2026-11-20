"""Retroreflective tape lit by an illuminator on the drone (REPORT section 12.1).

Retroreflection coefficient R_A (ASTM D4956/E810): luminous intensity returned per unit
illuminance per unit area, cd / (lx m^2). Dividing candela by lux leaves 1/sr, so R_A is also the
radiometric ratio (W/sr) / (W/m^2) / m^2: a patch of area A lit with irradiance E returns
intensity I = R_A * E * A toward an observer at observation angle alpha, so its radiance is
L = I / A = R_A * E.

R_A depends on:
  - observation angle alpha: between the light and the camera as seen from the patch. A ring
    light d metres from the lens, at height h, gives alpha = atan(d / h): 0.13 deg at 9 m with
    d = 2 cm, but 1.1 deg at 1 m. Retroreflection falls steeply with alpha, prismatic sheeting
    fastest;
  - entrance angle beta: between the light and the patch normal (payload tilt + off-axis view).

TABLE VALUES ARE ASSUMPTIONS: typical new white sheeting, consistent with the ASTM D4956
minimums (white, entrance -4 deg) and extended past 1 deg by a steep fall-off. Cube corners and
glass beads are close to achromatic, so the same R_A is used at 850 nm (ASSUMED).

Compared with the sunlit ground, the patch's signal is
    r = pi * R_A * E_ill * QE(lambda_ill) / B_ground,   B_ground = integral rho E_sun QE dlambda
(radiance ratio; a Lambertian ground has L = rho E / pi). The renderer adds r x the ground level
on top of the patch, in frames where the illuminator is on.
"""
import itertools

import numpy as np

from . import radiometry
from .markers import similarity_fit_rms

OBS_DEG = np.array([0.1, 0.2, 0.5, 1.0, 2.0, 5.0])
RA_TABLE = {   # cd / (lx m^2), white, entrance -4 deg   (ASSUMED typical values)
    "XI (diamond grade, prismatic)": np.array([830, 580, 220, 45, 8, 1.0]),
    "III/IV (high-intensity prismatic)": np.array([500, 360, 150, 25, 5, 1.0]),
    "I (engineering, glass bead)": np.array([80, 70, 30, 10, 3, 0.5]),
}
GRADES = list(RA_TABLE)
ENT_DEG = np.array([0, 4, 15, 30, 40])
ENT_FACTOR = {   # R_A(beta) / R_A(-4 deg)   (ASSUMED, from the D4956 30-deg columns)
    GRADES[0]: np.array([1.0, 1.0, 0.92, 0.70, 0.50]),
    GRADES[1]: np.array([1.0, 1.0, 0.90, 0.60, 0.40]),
    GRADES[2]: np.array([1.0, 1.0, 0.85, 0.45, 0.30]),
}
RHO_TAPE_DIFFUSE = 0.35   # white sheeting seen outside the retro cone (D4956: Y >= 0.27), ASSUMED

# illuminator wavelengths: effective sensor QE (white LED: blue pump + phosphor, ASSUMED 0.55)
ILLUM_QE = {"850 nm": float(np.interp(850, radiometry.lam, radiometry.QE)),
            "630 nm red": float(np.interp(630, radiometry.lam, radiometry.QE)),
            "white": 0.55}
WALLPLUG = {"850 nm": 0.40, "630 nm red": 0.35, "white": 0.40}   # optical W / electrical W, ASSUMED


def r_a(grade, alpha_deg, beta_deg=0.0):
    """R_A by log-linear interpolation in observation angle; beyond 5 deg it falls as alpha^-2."""
    a = np.clip(alpha_deg, OBS_DEG[0], None)
    v = np.exp(np.interp(np.log(a), np.log(OBS_DEG), np.log(RA_TABLE[grade])))
    v = np.where(a > OBS_DEG[-1], RA_TABLE[grade][-1] * (OBS_DEG[-1] / a) ** 2, v)
    return v * np.interp(abs(beta_deg), ENT_DEG, ENT_FACTOR[grade])


def illum_intensity(p_opt_w, half_angle_deg):
    """Top-hat beam: radiant intensity (W/sr) = power / solid angle, Omega = 2 pi (1 - cos theta)."""
    return p_opt_w / (2 * np.pi * (1 - np.cos(np.radians(half_angle_deg))))


def patch_ratio(grade, p_opt_w, half_angle_deg, illum, h, offset_m=0.02, beta_deg=0.0, ground="grass",
                dirt=1.0):
    """Patch signal / sunlit-ground signal while the illuminator is on (see module docstring)."""
    alpha = np.degrees(np.arctan2(offset_m, h))
    E = illum_intensity(p_opt_w, half_angle_deg) / h ** 2
    return np.pi * r_a(grade, alpha, beta_deg) * dirt * E * ILLUM_QE[illum] / radiometry.ground_signal(ground)


def sun_ratio(grade, alpha_sun_deg, ground="grass", sun_elev_deg=80.0):
    """Patch / ground signal from the SUN alone, when the sun is alpha_sun from the patch-to-camera
    direction (sun behind the drone). E_SUN is taken as the irradiance normal to the sun: the patch
    (facing the sun within a few degrees) gets all of it, the level ground gets E sin(elevation).
    For a nadir camera this only happens with the sun high: alpha_sun >= 90 deg - elevation - the
    payload's off-axis angle."""
    sun_band = (radiometry.E_SUN * radiometry.QE).sum() * (radiometry.lam[1] - radiometry.lam[0])
    return np.pi * r_a(grade, alpha_sun_deg) * sun_band / (radiometry.ground_signal(ground)
                                                          * np.sin(np.radians(sun_elev_deg)))


def drone_shadow_alpha(drone_m, h):
    """The exact anti-sun point lies in the drone's own shadow: the payload is sunlit only for
    sun-camera angles larger than about half the drone's angular size seen from the payload."""
    return np.degrees(np.arctan2(drone_m / 2, h))


def eye_safety(p_opt_w, half_angle_deg, duty=1.0):
    """Distance (m) at which the time-averaged corneal irradiance falls to the IEC 62471 IR-A
    cornea/lens limit for long exposure (100 W/m^2, 780-3000 nm, t > 1000 s). A first estimate,
    not a classification: the retinal thermal and (for white) blue-light limits are radiance
    limits that depend on the emitter's apparent size and need the datasheet."""
    I = illum_intensity(p_opt_w, half_angle_deg) * duty
    return float(np.sqrt(I / 100.0))


def electrical_w(p_opt_w, illum, duty):
    return p_opt_w / WALLPLUG[illum] * duty


# ---------------------------------------------------------------- identity from layout geometry
def layout_distance(A, B, perms):
    """Smallest scale-free similarity residual over all labellings of A against B."""
    return float(similarity_fit_rms(A[perms], B[None]).min())


def self_margin(A, perms):
    ident = np.arange(len(A))
    r = similarity_fit_rms(A[perms], A[None])
    keep = ~np.all(perms == ident, axis=1)
    return float(r[keep].min())


def codebook(rng, tau, n=5, half=0.15, patch=0.04, min_gap=0.035, n_cand=8000):
    """Greedy packing: random 5-point layouts inside the 30 x 30 cm area (patch centres at least
    patch/2 from the edge, at least patch + min_gap apart so two patches stay resolvable at 12 m).
    A layout is accepted if (a) it is unambiguous on its own: every wrong labelling leaves a
    residual >= 2 tau (needed for yaw and labels), and (b) it is >= 2 tau from every accepted
    layout. With observed residuals below tau, nearest-layout decoding is then always right.
    Returns the accepted layouts (a lower bound on the codebook size)."""
    perms = np.array(list(itertools.permutations(range(n))))
    lim = half - patch / 2
    book = []
    for _ in range(n_cand):
        P = rng.uniform(-lim, lim, (n, 2))
        d = np.hypot(*(P[:, None] - P[None]).transpose(2, 0, 1))
        if d[np.triu_indices(n, 1)].min() < patch + min_gap:
            continue
        if self_margin(P, perms) < 2 * tau:
            continue
        if book:
            Bk = np.array(book)                                   # (N, n, 2)
            r = similarity_fit_rms(P[perms][None], Bk[:, None])   # (N, P)
            if r.min() < 2 * tau:
                continue
        book.append(P)
    return book
