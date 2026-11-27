"""Ray-cast renderer for a cylindrical payload (REPORT section 12.2-12.3).

The payload frame has the cylinder axis along z, the centre at the origin, z in [-L/2, L/2] and
radius r. Its pose (R, t) puts a payload point P at R P + t in the camera frame (x right, y down,
z down toward the ground).
  - upright: R ~ a yaw about z; the end face at z = -L/2 faces the camera; t_z = h - L/2;
  - lying on its side: the axis is horizontal; t_z = h - r.

For each (supersampled) pixel the ray o + s d (o = camera centre) is moved into the payload frame
and intersected with the curved side, the two end caps and any box features; the nearest hit wins.

Texture coordinates:
  - end cap at z = -L/2 ("top"): (x, y) in metres -> top texture pixel;
  - curved side: (theta = atan2(y, x), z) -> side texture pixel (columns over theta from -pi to
    pi, rows over z from -L/2 to L/2).

Shading, Lambertian with sun and sky, relative to the sunlit level ground:
  value = rho / rho_ground * (max(n . s, 0) + k_sky) / (up . s + k_sky) * ground level
(n = surface normal, s = direction to the sun, both in the camera frame; up = -z). No cast
shadows except the relief shadows baked into a texture (cadtag.relief_texture).
"""
import numpy as np

K_SKY = 0.2   # diffuse skylight relative to direct sun on a level surface (ASSUMED)


def sun_vector(elev_deg, az_deg):
    e, a = np.radians(elev_deg), np.radians(az_deg)
    return np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), -np.sin(e)])


class Cylinder:
    def __init__(self, radius, length, rho=0.35, top=None, side=None, px_per_m=2000, boxes=()):
        """top: (N, N) reflectance over [-r, r]^2; side: (Nz, Ntheta) reflectance; None = rho.
        boxes: list of (centre xyz, half-size xyz, rho) in the payload frame (latch, handle...)."""
        self.r, self.L, self.rho = radius, length, rho
        self.top, self.side, self.ppm = top, side, px_per_m
        self.boxes = [(np.asarray(c, float), np.asarray(hs, float), float(rh)) for c, hs, rh in boxes]

    def corners(self):
        r, h = self.r, self.L / 2
        pts = [[sx * r, sy * r, sz * h] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        for c, hs, _ in self.boxes:
            pts += [list(c + np.array([sx, sy, sz]) * hs) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        return np.array(pts)

    def trace(self, d_cam, R, t, sun, rho_ground):
        """d_cam: (N, 3) ray directions in the camera frame. Returns (hit mask, relative value)."""
        o = -R.T @ t
        d = d_cam @ R                     # = (R^T d_cam^T)^T
        n = len(d)
        best = np.full(n, np.inf)
        normal = np.zeros((n, 3))
        rho = np.full(n, self.rho)
        r, h = self.r, self.L / 2
        # curved side
        a = d[:, 0] ** 2 + d[:, 1] ** 2
        b = 2 * (o[0] * d[:, 0] + o[1] * d[:, 1])
        c = o[0] ** 2 + o[1] ** 2 - r * r
        disc = b * b - 4 * a * c
        ok = (disc > 0) & (a > 1e-12)
        sq = np.sqrt(np.where(ok, disc, 0))
        for s in ((-b - sq) / (2 * a + 1e-30), (-b + sq) / (2 * a + 1e-30)):
            z = o[2] + s * d[:, 2]
            m = ok & (s > 0) & (np.abs(z) <= h) & (s < best)
            best[m] = s[m]
            p = o + s[:, None] * d
            normal[m] = np.column_stack([p[m, 0] / r, p[m, 1] / r, np.zeros(m.sum())])
            if self.side is not None:
                th = np.arctan2(p[m, 1], p[m, 0])
                col = ((th + np.pi) / (2 * np.pi) * self.side.shape[1]).astype(int) % self.side.shape[1]
                row = np.clip(((p[m, 2] + h) / self.L * self.side.shape[0]).astype(int), 0, self.side.shape[0] - 1)
                rho[m] = self.side[row, col]
            else:
                rho[m] = self.rho
        # end caps
        for zc, nz in ((-h, -1.0), (h, 1.0)):
            s = (zc - o[2]) / np.where(np.abs(d[:, 2]) > 1e-12, d[:, 2], 1e-12)
            p = o + s[:, None] * d
            m = (s > 0) & (p[:, 0] ** 2 + p[:, 1] ** 2 <= r * r) & (s < best)
            best[m] = s[m]
            normal[m] = [0, 0, nz]
            if zc < 0 and self.top is not None:
                N = self.top.shape[0]
                u = np.clip(((p[m, 0] + r) * self.ppm).astype(int), 0, N - 1)
                v = np.clip(((p[m, 1] + r) * self.ppm).astype(int), 0, N - 1)
                rho[m] = self.top[v, u]
            else:
                rho[m] = self.rho
        # box features (slab method)
        for cb, hs, rb in self.boxes:
            with np.errstate(divide="ignore", invalid="ignore"):
                t1 = (cb - hs - o) / d
                t2 = (cb + hs - o) / d
            tmin = np.nanmax(np.minimum(t1, t2), axis=1)
            tmax = np.nanmin(np.maximum(t1, t2), axis=1)
            m = (tmax >= tmin) & (tmin > 0) & (tmin < best)
            best[m] = tmin[m]
            p = o + tmin[m, None] * d[m]
            q = (p - cb) / hs                               # which face: the largest |coordinate|
            ax = np.argmax(np.abs(q), axis=1)
            nb = np.zeros((m.sum(), 3))
            nb[np.arange(len(ax)), ax] = np.sign(q[np.arange(len(ax)), ax])
            normal[m] = nb
            rho[m] = rb
        hit = np.isfinite(best)
        n_cam = normal @ R.T
        up = np.array([0, 0, -1.0])
        shade = (np.clip(n_cam @ sun, 0, None) + K_SKY) / (up @ sun + K_SKY)
        return hit, rho / rho_ground * shade

    def render(self, img, cam, R, t, sun, rho_ground, ss=3, max_side=900):
        """Composite the payload into img (linear DN10, modified in place). Returns the ROI box."""
        P = self.corners() @ R.T + t
        P = P[P[:, 2] > 0.05]
        uv = P[:, :2] / P[:, 2:] * cam.fx + np.array([cam.K[0, 2], cam.K[1, 2]])
        x0, y0 = np.floor(uv.min(0)).astype(int) - 2
        x1, y1 = np.ceil(uv.max(0)).astype(int) + 3
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, cam.width), min(y1, cam.height)
        if x1 <= x0 or y1 <= y0:
            return None
        w, hh = x1 - x0, y1 - y0
        ss = int(max(1, min(ss, max_side // max(w, hh))))
        g = (np.arange(ss) + 0.5) / ss - 0.5
        ys, xs = np.mgrid[y0:y1, x0:x1]
        gx, gy = g[None, None, None, :], g[None, None, :, None]
        U = (xs[..., None, None] + gx + 0 * gy).reshape(-1)      # (hh, w, ss, ss) sub-pixel grid
        V = (ys[..., None, None] + gy + 0 * gx).reshape(-1)
        d = np.column_stack([(U - cam.K[0, 2]) / cam.fx, (V - cam.K[1, 2]) / cam.fx, np.ones_like(U)])
        hit, val = self.trace(d, R, t, sun, rho_ground)
        cov = hit.reshape(hh, w, ss * ss).mean(-1)
        vals = np.where(hit, val, 0).reshape(hh, w, ss * ss).mean(-1) * cam.ground_dn10
        img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - cov) + vals
        return (x0, y0, x1, y1)


def upright_pose(yaw, h, L, x_off=0.0, y_off=0.0, tilt_deg=0.0, rng=None):
    """Upright cylinder standing on level ground; yaw about the vertical (camera z)."""
    from .scene import rot_xyz
    tl = np.radians(tilt_deg)
    az = 0.0 if rng is None else rng.uniform(0, 2 * np.pi)
    R = rot_xyz(tl * np.cos(az), tl * np.sin(az), 0) @ rot_xyz(0, 0, yaw)
    return R, np.array([x_off, y_off, h - L / 2])


def lying_pose(yaw, roll, h, r, x_off=0.0, y_off=0.0):
    """Cylinder lying on its side: payload z (the axis) horizontal at heading `yaw`; `roll` turns
    it about its own axis (which part of the curved side faces up)."""
    from .scene import rot_xyz
    # payload z -> camera x, then roll about that axis, then yaw about camera z
    base = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)    # columns: images of payload x, y, z
    Rroll = rot_xyz(0, 0, roll)                                    # about payload z (applied first)
    R = rot_xyz(0, 0, yaw) @ base @ Rroll
    return R, np.array([x_off, y_off, h - r])
