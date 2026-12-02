"""Daylight radiometry for a nadir camera: LED contrast and exposure time per configuration.

Spectra are copied from dbvf-beacon detector/experiments/link_budget.py (coarse, textbook-shape
curves; ratios good to about +/-2x, absolute values order-of-magnitude).

Contrast C = (LED signal in its brightest pixel) / (sunlit ground signal in one pixel)
           = pi * eta * I * QE(led) * T(led) / (footprint^2 * B),
  B = integral of rho(l) * E_sun(l) * QE(l) * T(l) dl,  footprint = h / fx (metres per pixel).
Because footprint ~ h, C falls as 1/h^2 (the LED is a point source, the ground is extended).

The renderer uses the *total* LED flux, C / eta, in units of "ground pixels".
"""
import numpy as np

lam = np.arange(400, 1001, 5.0)
_d = lam[1] - lam[0]


def _interp(pts):
    return np.interp(lam, [p[0] for p in pts], [p[1] for p in pts])


E_SUN = _interp([(400, 1.10), (450, 1.45), (500, 1.50), (550, 1.50), (600, 1.48), (650, 1.42), (700, 1.30),
                 (750, 1.18), (800, 1.08), (850, 0.98), (890, 0.85), (900, 0.70), (920, 0.45), (940, 0.35),
                 (960, 0.50), (980, 0.65), (1000, 0.68)])  # W/m^2/nm, clear sky noon
GROUND = {
    "grass": _interp([(400, 0.04), (500, 0.05), (550, 0.11), (600, 0.07), (660, 0.04), (690, 0.05), (720, 0.25),
                      (750, 0.45), (800, 0.48), (900, 0.48), (1000, 0.46)]),
    "concrete": _interp([(400, 0.20), (600, 0.28), (800, 0.32), (1000, 0.34)]),
    "asphalt": _interp([(400, 0.06), (700, 0.08), (1000, 0.10)]),
}
GROUND["real"] = GROUND["grass"]  # the clip plates are mostly grass
QE = _interp([(400, 0.35), (500, 0.55), (600, 0.58), (700, 0.52), (800, 0.42), (850, 0.36), (900, 0.27),
              (940, 0.18), (1000, 0.08)])  # mono OV9281, no IR-cut; visible part ASSUMED

# Printed tag materials (broadband, flat with wavelength). Laser-toner black is carbon and
# stays black in NIR; many inkjet dye inks are NIR-transparent (would look white to a no-IR-cut
# mono camera). ASSUMED values.
RHO_WHITE_PAPER = 0.85
RHO_BLACK_TONER = 0.05
RHO_PAYLOAD_BODY = 0.25  # grey plastic lid around the marker area


def bandpass(center, fwhm=50.0, peak=0.9):
    return np.where(np.abs(lam - center) <= fwhm / 2, peak, 0.0)


FILTERS = {"none": np.ones_like(lam), "bp660": bandpass(660), "bp940": bandpass(940),
           "bp660_30": bandpass(660, 30)}   # 660/30 nm disc of the beacon PCB design (Section 13)
QE_BASE = QE.copy()


def set_visible_qe(qe660):
    """Scale the (unpublished, ASSUMED) visible part of the OV9281 QE so that QE(660 nm) = qe660.
    Below 700 nm the curve is scaled; above 750 nm it is unchanged; linear blend in between.
    Changes this module's QE for every function here (per process)."""
    global QE
    s = qe660 / float(np.interp(660, lam, QE_BASE))
    w = np.clip((750 - lam) / 50, 0, 1)                    # 1 below 700 nm, 0 above 750 nm
    QE = QE_BASE * (1 + (s - 1) * w)


def ground_signal(ground, filt="none"):
    """B: relative sensor signal from a sunlit Lambertian ground (arbitrary units)."""
    T = FILTERS[filt]
    return (GROUND[ground] * E_SUN * QE * T).sum() * _d


def effective_reflectance(ground, filt="none"):
    """Ground reflectance as the camera sees it (sun x QE x filter weighted)."""
    T = FILTERS[filt]
    w = E_SUN * QE * T
    return (GROUND[ground] * w).sum() / w.sum()


def led_contrast(I_w_sr, led_nm, filt, ground, height_m, fx_px, eta=0.4):
    """Brightest-pixel contrast C (see module docstring)."""
    T = FILTERS[filt]
    footprint = height_m / fx_px
    qe_led = np.interp(led_nm, lam, QE) * np.interp(led_nm, lam, T)
    return np.pi * eta * I_w_sr * qe_led / (footprint ** 2 * ground_signal(ground, filt))


def exposure_s(ground, filt, f_number=2.8, pixel_m=3e-6, target_e=2000.0, lens_T=0.9):
    """Exposure that puts the sunlit ground at target_e electrons per pixel.

    Sensor irradiance from a Lambertian scene: E_px = rho E_sun T / (4 N^2) (on axis).
    Photons per joule at wavelength l: l / (h c).
    """
    h, c = 6.626e-34, 3e8
    T = FILTERS[filt]
    e_rate = (GROUND[ground] * E_SUN * QE * T * lens_T * (lam * 1e-9) / (h * c)).sum() * _d  # e-/s/m^2
    e_rate *= pixel_m ** 2 / (4 * f_number ** 2)
    return target_e / e_rate


if __name__ == "__main__":
    for g in ("grass", "concrete", "asphalt"):
        for f in FILTERS:
            print(f"{g:9s} {f:6s} rho_eff={effective_reflectance(g, f):.3f} "
                  f"exposure={exposure_s(g, f)*1e3:.3f} ms  "
                  f"C(red630,200mW/sr,9.1m)={led_contrast(0.2, 630, f, g, 9.144, 914):.1f}  "
                  f"C(940,200mW/sr,9.1m)={led_contrast(0.2, 940, f, g, 9.144, 914):.1f}")
