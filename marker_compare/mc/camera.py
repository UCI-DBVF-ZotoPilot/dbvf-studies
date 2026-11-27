"""Camera model (Arducam B0332 / OV9281) and the sensor half of the image pipeline.

Pinhole model, camera frame x right, y down, z forward (down toward the ground):
    u = fx * X / Z + cx,   v = fy * Y / Z + cy
In matrix form  s [u v 1]^T = K [R | t] [X Y Z 1]^T  with  K = [[fx,0,cx],[0,fy,cy],[0,0,1]].

Pipeline after the scene is rendered (linear signal in DN at 10 bit):
    optical PSF (Gaussian) -> motion blur (line kernel) -> photo-electrons (Poisson)
    -> read noise (Gaussian) -> 10-bit ADC with clipping -> 8-bit -> MJPEG (JPEG per frame).
"""
from dataclasses import dataclass, field

import cv2
import numpy as np


@dataclass
class Camera:
    width: int = 1280
    height: int = 800
    hfov_deg: float = 70.0           # datasheet-ish M12 lens; fx derived from it (~914 px)
    f_number: float = 2.8            # ASSUMED (typical M12)
    pixel_um: float = 3.0            # OV9281 datasheet
    read_noise_e: float = 2.5        # ASSUMED from OV9281-class sensors
    e_per_dn10: float = 6.5          # ASSUMED conversion gain at unity analog gain
    psf_sigma_px: float = 0.8        # ASSUMED: diffraction (~1 px Airy radius at f/2.8) + M12 aberrations
    ground_level_fs: float = 0.30    # auto-exposure puts mean sunlit ground at 30% of full scale (ASSUMED)
    jpeg_quality: int = 80           # ASSUMED: UVC MJPEG quality is not documented for the B0332
    full_well_dn10: int = 1023

    @property
    def fx(self):
        return (self.width / 2) / np.tan(np.radians(self.hfov_deg / 2))

    @property
    def K(self):
        f = self.fx
        return np.array([[f, 0, (self.width - 1) / 2], [0, f, (self.height - 1) / 2], [0, 0, 1.0]])

    @property
    def ground_dn10(self):
        return self.ground_level_fs * self.full_well_dn10


def motion_kernel(length_px, angle_rad, oversample=8):
    """Normalised line kernel (straight-line blur during the exposure)."""
    if length_px < 0.25:
        return None
    n = int(np.ceil(length_px)) * 2 + 3
    k = np.zeros((n * oversample, n * oversample), np.float32)
    c = n * oversample / 2
    dx, dy = np.cos(angle_rad), np.sin(angle_rad)
    L = length_px * oversample / 2
    p0 = (int(round(c - L * dx)), int(round(c - L * dy)))
    p1 = (int(round(c + L * dx)), int(round(c + L * dy)))
    cv2.line(k, p0, p1, 1.0, thickness=1)
    k = cv2.resize(k, (n, n), interpolation=cv2.INTER_AREA)
    return k / k.sum()


def sensor(signal_dn10, cam: Camera, rng, blur_px=0.0, blur_angle=0.0, jpeg_quality=None):
    """Linear scene signal (float DN10, before optics) -> decoded 8-bit MJPEG frame."""
    img = cv2.GaussianBlur(signal_dn10.astype(np.float32), (0, 0), cam.psf_sigma_px)
    k = motion_kernel(blur_px, blur_angle)
    if k is not None:
        img = cv2.filter2D(img, -1, k, borderType=cv2.BORDER_REFLECT)
    electrons = rng.poisson(np.clip(img, 0, None) * cam.e_per_dn10).astype(np.float32)
    electrons += rng.normal(0, cam.read_noise_e, img.shape).astype(np.float32)
    dn10 = np.clip(np.round(electrons / cam.e_per_dn10), 0, cam.full_well_dn10)
    dn8 = (dn10 / 4).astype(np.uint8)  # sensor 8-bit output mode: top 8 bits
    q = cam.jpeg_quality if jpeg_quality is None else jpeg_quality
    if q is None or q >= 100:
        return dn8
    ok, buf = cv2.imencode(".jpg", dn8, [cv2.IMWRITE_JPEG_QUALITY, int(q)])
    return cv2.imdecode(buf, cv2.IMREAD_GRAYSCALE)
