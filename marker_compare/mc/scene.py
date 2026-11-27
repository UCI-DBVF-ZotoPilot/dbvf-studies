"""Scene half of the renderer: daylight backgrounds, payload pose, payload + LEDs on top.

Everything is rendered as a linear signal in 10-bit DN before optics (camera.sensor does the
rest). Ground pixels average cam.ground_dn10; any other surface of reflectance rho is
rho / rho_ground_eff * ground_dn10, so a white tag on dark asphalt clips, as it would.

The payload top is a plane. Its pose in the camera frame is (R, t): a payload point P (metres,
z = 0 on the lid) lands at R P + t. For a plane this is a homography:
    [u v 1]^T ~ K [r1 r2 t] [X Y 1]^T
which is how the lid texture is warped into the image. To get sub-pixel-correct edges, the
payload's bounding box is rendered S times finer and area-averaged back down (each sensor pixel
integrates the light that falls on it).
"""
import glob
import os

import cv2
import numpy as np

from . import radiometry
from .camera import Camera

WORK = os.path.join(os.environ.get("TEMP", "/tmp"), "marker-work")


# ---------------------------------------------------------------- backgrounds (mean 1.0)
def _noise(shape, sigma, rng):
    n = rng.standard_normal(shape).astype(np.float32)
    if sigma > 0:
        n = cv2.GaussianBlur(n, (0, 0), sigma)
    return n / (n.std() + 1e-9)


def make_background(kind, shape, rng):
    h, w = shape
    if kind == "grass":  # blade-scale texture + clumps + patchy shade
        b = 1 + 0.28 * _noise(shape, 0.7, rng) + 0.12 * _noise(shape, 4, rng) + 0.10 * _noise(shape, 40, rng)
    elif kind == "concrete":  # low contrast, stains, cracks, expansion joints
        b = 1 + 0.05 * _noise(shape, 0.6, rng) + 0.04 * _noise(shape, 20, rng) + 0.06 * _noise(shape, 120, rng)
        for _ in range(2):  # joints
            if rng.random() < 0.5:
                x = int(rng.integers(0, w)); cv2.line(b, (x, 0), (x + int(rng.integers(-40, 40)), h), 0.6, 2)
            else:
                y = int(rng.integers(0, h)); cv2.line(b, (0, y), (w, y + int(rng.integers(-40, 40))), 0.6, 2)
        for _ in range(4):  # cracks: random walks
            p = rng.integers(0, [w, h]).astype(float); a = rng.uniform(0, 2 * np.pi)
            for _ in range(80):
                a += rng.normal(0, 0.3); q = p + 4 * np.array([np.cos(a), np.sin(a)])
                cv2.line(b, tuple(int(v) for v in p), tuple(int(v) for v in q), 0.7, 1); p = q
    elif kind == "asphalt":  # aggregate speckle, one painted stripe
        b = 1 + 0.15 * _noise(shape, 0.5, rng) + 0.05 * _noise(shape, 8, rng) + 0.05 * _noise(shape, 100, rng)
        bright = rng.random(shape) < 0.004
        b[bright] += rng.uniform(1, 3, bright.sum())
        if rng.random() < 0.5:  # white paint, ~10 cm wide, reflectance ~0.6 vs 0.075
            x = int(rng.integers(0, w)); cv2.line(b, (x, 0), (x + int(rng.integers(-200, 200)), h), 7.0, 10)
    elif kind == "real":  # grass part of the decoded daytime clip, mirrored to fill the frame
        plates = sorted(glob.glob(os.path.join(WORK, "bg", "real_*.png")))
        if not plates:
            raise FileNotFoundError("run experiments/extract_backgrounds.py first")
        im = cv2.imread(plates[rng.integers(len(plates))], cv2.IMREAD_GRAYSCALE).astype(np.float32)
        g = im[:, 640:1280]
        g = np.concatenate([g, g[:, ::-1]], axis=1)
        g = cv2.copyMakeBorder(g, 0, max(0, h - g.shape[0]), 0, 0, cv2.BORDER_REFLECT)[:h, :w]
        if rng.random() < 0.5:
            g = g[::-1]
        b = g / g.mean()
    else:
        raise ValueError(kind)
    return np.clip(b, 0.05, None).astype(np.float32)


def add_glints(img, cam, rng, n=0, peak=20.0):
    """Specular glints (water, glass, metal): tiny spots up to `peak` x ground, often saturating."""
    for _ in range(n):
        x, y = rng.uniform(0, cam.width), rng.uniform(0, cam.height)
        r = rng.uniform(0.4, 1.5)
        a = rng.uniform(2, peak) * cam.ground_dn10
        x0, y0 = int(x) - 5, int(y) - 5
        yy, xx = np.mgrid[y0:y0 + 11, x0:x0 + 11]
        spot = a * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * r * r))
        ok = (xx >= 0) & (yy >= 0) & (xx < cam.width) & (yy < cam.height)
        img[yy[ok], xx[ok]] += spot[ok]


# ---------------------------------------------------------------- payload geometry
def rot_xyz(rx, ry, rz):
    cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rx @ Ry @ Rz


def random_pose(cam: Camera, height_m, rng, max_tilt_deg=10.0, lateral_frac=0.4):
    """Payload pose: tilt up to max_tilt in a random direction, any yaw, centred within
    `lateral_frac` of the half-field of view."""
    tilt = np.radians(rng.uniform(0, max_tilt_deg)); az = rng.uniform(0, 2 * np.pi)
    R = rot_xyz(tilt * np.cos(az), tilt * np.sin(az), rng.uniform(-np.pi, np.pi))
    ux = rng.uniform(-1, 1) * lateral_frac * cam.width / 2
    uy = rng.uniform(-1, 1) * lateral_frac * cam.height / 2
    t = np.array([ux / cam.fx * height_m, uy / cam.fx * height_m, height_m])
    return R, t


class Payload:
    """A flat square lid of side `lid_m`, with a reflectance texture and optional LEDs.

    texture: 2-D float array of reflectance covering the whole lid (row 0 = -Y edge).
    leds: (N, 2) LED positions on the lid, metres, lid centre = origin.
    """

    def __init__(self, texture, lid_m=0.40, leds=None, emit=None):
        self.texture = texture.astype(np.float32)
        self.lid_m = lid_m
        self.leds = None if leds is None else np.asarray(leds, float)
        # optional emissive layer, same grid as the texture (0..1 coverage): retroreflective patches
        # whose brightness is set per frame by the illuminator (render_signal's emit_dn10)
        self.emit = None if emit is None else emit.astype(np.float32)

    def tex_to_lid(self):
        """Texture pixel (u, v) -> lid metres (X, Y, 1). Pixel centres at integers."""
        s = self.texture.shape[1] / self.lid_m
        return np.array([[1 / s, 0, 0.5 / s - self.lid_m / 2], [0, 1 / s, 0.5 / s - self.lid_m / 2], [0, 0, 1]])


def plane_homography(K, R, t):
    return K @ np.column_stack([R[:, 0], R[:, 1], t])


def render_signal(cam: Camera, bg, ground, filt, payload: Payload, R, t, led_flux_dn10=0.0,
                  led_sigma_px=0.15, emit_dn10=0.0):
    """bg: mean-1 background (H, W). Returns linear DN10 scene with the payload composited.

    led_flux_dn10: total LED flux per LED (sum over pixels, DN10). 0 = LEDs off.
    emit_dn10: brightness added where payload.emit = 1 (DN10 per pixel), e.g. retroreflected light.
    """
    rho_g = radiometry.effective_reflectance(ground, filt)
    img = bg * cam.ground_dn10
    H = plane_homography(cam.K, R, t)
    L = payload.lid_m / 2
    corners = np.array([[-L, -L, 1], [L, -L, 1], [L, L, 1], [-L, L, 1]]) @ H.T
    corners = corners[:, :2] / corners[:, 2:]
    x0, y0 = np.floor(corners.min(0)).astype(int) - 3
    x1, y1 = np.ceil(corners.max(0)).astype(int) + 4
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, cam.width), min(y1, cam.height)
    if x1 <= x0 or y1 <= y0:
        return img
    w, h = x1 - x0, y1 - y0
    S = int(np.clip(1600 // max(w, h), 2, 8))
    # image pixel x -> super-sampled index j:  j = (x - x0 + 0.5) S - 0.5
    A = np.array([[S, 0, (0.5 - x0) * S - 0.5], [0, S, (0.5 - y0) * S - 0.5], [0, 0, 1]])
    Hs = A @ H @ payload.tex_to_lid()
    size = (w * S, h * S)
    tex = cv2.warpPerspective(payload.texture, Hs, size, flags=cv2.INTER_NEAREST, borderValue=0)
    mask = cv2.warpPerspective(np.ones_like(payload.texture), Hs, size, flags=cv2.INTER_NEAREST, borderValue=0)
    patch = tex / rho_g * cam.ground_dn10
    if emit_dn10 > 0 and payload.emit is not None:
        patch += emit_dn10 * cv2.warpPerspective(payload.emit, Hs, size, flags=cv2.INTER_NEAREST, borderValue=0)
    if led_flux_dn10 > 0 and payload.leds is not None:
        pts = np.column_stack([payload.leds, np.ones(len(payload.leds))]) @ (A @ H).T
        pts = pts[:, :2] / pts[:, 2:]
        yy, xx = np.mgrid[0:size[1], 0:size[0]]
        sig = led_sigma_px * S
        for px, py in pts:
            r = int(6 * sig) + 2
            xs, ys = slice(max(int(px) - r, 0), int(px) + r), slice(max(int(py) - r, 0), int(py) + r)
            g = np.exp(-((xx[ys, xs] - px) ** 2 + (yy[ys, xs] - py) ** 2) / (2 * sig * sig))
            if g.sum() <= 0:   # LED outside the image (lid partly out of frame)
                continue
            patch[ys, xs] += led_flux_dn10 * S * S * g / g.sum()  # sums to the flux after downsampling
    patch = cv2.resize(patch * mask, (w, h), interpolation=cv2.INTER_AREA)
    m = cv2.resize(mask, (w, h), interpolation=cv2.INTER_AREA)
    img = img.copy()
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - m) + patch
    return img


def camera_rotation_warp(img, cam: Camera, Rc):
    """Re-render a (distant, ~planar) background after a small camera rotation Rc."""
    Hr = cam.K @ Rc @ np.linalg.inv(cam.K)
    return cv2.warpPerspective(img, Hr, (cam.width, cam.height), flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_REFLECT)


class GlintField:
    """Specular glints over a 1.2 s sequence, three kinds (ASSUMED default mix, one third each):

    - static:  fixed on the ground, constant. They move only with camera sway, so the
               registered ON-OFF difference cancels them.
    - flicker: fixed on the ground, switching on/off at random. Each glint has its own switch
               probability q per frame (water ripples, leaves, wind-blown foil). The run
               lengths are geometric, so by chance a few look like the blink code's timing.
    - drift:   constant brightness, moving across the ground at 0.5-3 px/frame (a car, a
               sparkle travelling over water). In a difference image every move leaves a
               +blob and a -blob.

    Positions are kept in reference-frame pixels. Each frame they are mapped through the
    camera's sway rotation, Hr = K Rc K^-1, like the rest of the scene.
    Brightness is in units of the sunlit ground (2-20x, often saturating). A glint is
    reflected sunlight, so a bandpass filter does not dim it relative to the sun: relative to
    the ground it scales by rho_ground(no filter) / rho_ground(filter) (`gain`).
    """

    def __init__(self, cam: Camera, rng, n=30, gain=1.0, peak=20.0, mix=(1, 1, 1)):
        k = rng.choice(3, n, p=np.array(mix, float) / sum(mix))   # 0 static, 1 flicker, 2 drift
        self.sync = np.zeros(n, bool)                  # lit only while the drone's illuminator is on
        self.kind = k
        self.xy = rng.uniform([0, 0], [cam.width, cam.height], (n, 2))
        self.r = rng.uniform(0.4, 1.5, n)
        self.amp = rng.uniform(2, peak, n) * gain * cam.ground_dn10
        self.q = rng.uniform(0.2, 0.8, n)              # flicker switch probability per frame
        self.on = rng.random(n) < 0.5
        ang = rng.uniform(0, 2 * np.pi, n)
        self.v = rng.uniform(0.5, 3.0, n)[:, None] * np.column_stack([np.cos(ang), np.sin(ang)])
        self.rng = rng

    def add_sync(self, cam: Camera, rng, n, centre=None, radius=None, ripple=0.0, peak=20.0, gain=1.0):
        """Add n glints lit by the drone's own illuminator (they switch WITH its code):
        a mirror-like water surface or stray retroreflectors. ripple = chance per frame that a
        facet is misaligned (water waves); 0 = always aligned (flat water, road-sign patch).
        centre/radius: confine them to a disc (water under the drone), else anywhere."""
        if centre is None:
            xy = rng.uniform([0, 0], [cam.width, cam.height], (n, 2))
        else:
            a, r = rng.uniform(0, 2 * np.pi, n), radius * np.sqrt(rng.random(n))
            xy = np.asarray(centre, float) + np.column_stack([r * np.cos(a), r * np.sin(a)])
        self.kind = np.concatenate([self.kind, np.full(n, 3)])
        self.xy = np.vstack([self.xy, xy])
        self.r = np.concatenate([self.r, rng.uniform(0.4, 1.5, n)])
        self.amp = np.concatenate([self.amp, rng.uniform(2, peak, n) * gain * cam.ground_dn10])
        self.q = np.concatenate([self.q, np.full(n, ripple)])
        self.on = np.concatenate([self.on, np.ones(n, bool)])
        self.v = np.vstack([self.v, np.zeros((n, 2))])
        self.sync = np.concatenate([self.sync, np.ones(n, bool)])

    def step(self):
        """Advance one frame: flickers may switch, drifters move."""
        sw = (self.kind == 1) & (self.rng.random(len(self.kind)) < self.q)
        self.on = np.where(sw, ~self.on, self.on)
        # synchronised glints: aligned unless a ripple tilts the facet away this frame
        self.on = np.where(self.kind == 3, self.rng.random(len(self.kind)) >= self.q, self.on)
        self.xy = self.xy + np.where((self.kind == 2)[:, None], self.v, 0.0)

    def render(self, img, cam: Camera, Rc, illum_on=True):
        Hr = cam.K @ Rc @ np.linalg.inv(cam.K)
        p = np.column_stack([self.xy, np.ones(len(self.xy))]) @ Hr.T
        p = p[:, :2] / p[:, 2:]
        lit = ((self.kind == 0) | (self.kind == 2) | ((self.kind == 1) & self.on)
               | ((self.kind == 3) & self.on & bool(illum_on)))
        for (x, y), r, a in zip(p[lit], self.r[lit], self.amp[lit]):
            x0, y0 = int(x) - 5, int(y) - 5
            yy, xx = np.mgrid[y0:y0 + 11, x0:x0 + 11]
            ok = (xx >= 0) & (yy >= 0) & (xx < cam.width) & (yy < cam.height)
            img[yy[ok], xx[ok]] += a * np.exp(-((xx[ok] - x) ** 2 + (yy[ok] - y) ** 2) / (2 * r * r))
