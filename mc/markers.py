"""Marker designs: printed AprilTags and the asymmetric LED constellation with its blink code."""
import itertools

import cv2
import numpy as np

from . import radiometry

# ---------------------------------------------------------------- AprilTag
# family -> (OpenCV dictionary, data bits per side, pupil-apriltags family name)
TAG_FAMILIES = {
    "tag36h11": (cv2.aruco.DICT_APRILTAG_36h11, 6, "tag36h11"),
    "tag25h9": (cv2.aruco.DICT_APRILTAG_25h9, 5, "tag25h9"),
    "tag16h5": (cv2.aruco.DICT_APRILTAG_16h5, 4, "tag16h5"),
}


def tag_geometry(family, outer_m):
    """A tag of `outer_m` including its one-cell white quiet zone.
    Returns (black-square edge in metres, cell size in metres)."""
    n = TAG_FAMILIES[family][1]
    cell = outer_m / (n + 4)  # n data + 2 black border + 2 white quiet-zone cells
    return cell * (n + 2), cell


def tag_texture(family, tag_id, outer_m, lid_m=0.40, px_per_m=4000):
    """Reflectance texture of the lid with the tag printed in its centre (laser toner on paper)."""
    d = cv2.aruco.getPredefinedDictionary(TAG_FAMILIES[family][0])
    n = TAG_FAMILIES[family][1]
    edge, cell = tag_geometry(family, outer_m)
    cell_px = int(round(cell * px_per_m))
    bits = cv2.aruco.generateImageMarker(d, tag_id, (n + 2) * 20, borderBits=1)  # 20 px per cell
    bits = cv2.resize(bits, ((n + 2) * cell_px,) * 2, interpolation=cv2.INTER_NEAREST)
    tag = np.where(bits > 127, radiometry.RHO_WHITE_PAPER, radiometry.RHO_BLACK_TONER).astype(np.float32)
    tag = cv2.copyMakeBorder(tag, cell_px, cell_px, cell_px, cell_px, cv2.BORDER_CONSTANT,
                             value=radiometry.RHO_WHITE_PAPER)
    lid_px = int(round(lid_m * px_per_m))
    tex = np.full((lid_px, lid_px), radiometry.RHO_PAYLOAD_BODY, np.float32)
    o = (lid_px - tag.shape[0]) // 2
    tex[o:o + tag.shape[0], o:o + tag.shape[0]] = tag
    # the true centre of the pasted tag can be off by < 1 texture pixel (0.2 mm); ignored
    return tex


def tag_object_corners(family, outer_m):
    """Black-square corners in lid coordinates, order: (-,-), (+,-), (+,+), (-,+) i.e. image
    top-left, top-right, bottom-right, bottom-left when the tag is upright (yaw 0)."""
    e = tag_geometry(family, outer_m)[0] / 2
    return np.array([[-e, -e, 0], [e, -e, 0], [e, e, 0], [-e, e, 0]], float)


# ---------------------------------------------------------------- LED constellation
# Five LEDs inside a 30 x 30 cm area (metres, lid centre = origin). Three sit on corners for the
# longest baselines; two are pulled off the 4th corner so no rotation or relabelling of the
# pattern looks like itself (see constellation_margin).
LED_LAYOUT = np.array([[-0.14, -0.14], [0.14, -0.14], [0.14, 0.14], [-0.14, 0.05], [-0.03, 0.14]])


def similarity_fit_rms(src, dst):
    """Least-squares 2-D similarity (rotation, uniform scale, shift, no mirror) mapping src->dst.
    Returns RMS residual divided by the fitted size of dst (scale-free). Umeyama's closed form:
    with centred points a = src - mean, b = dst - mean, treat 2-D points as complex numbers;
    the best z = scale * e^{i theta} is  z = sum(conj(a) b) / sum(|a|^2)."""
    a = src - src.mean(-2, keepdims=True)
    b = dst - dst.mean(-2, keepdims=True)
    ac = a[..., 0] + 1j * a[..., 1]
    bc = b[..., 0] + 1j * b[..., 1]
    z = (np.conj(ac) * bc).sum(-1) / (np.abs(ac) ** 2).sum(-1)
    res = bc - z[..., None] * ac
    size = np.sqrt((np.abs(bc) ** 2).mean(-1)) + 1e-12
    return np.sqrt((np.abs(res) ** 2).mean(-1)) / size


def constellation_margin(layout=LED_LAYOUT, k=None):
    """Smallest scale-free residual of any WRONG labelling. Large = unambiguous labels and yaw.
    k: number of visible LEDs (default all)."""
    n = len(layout)
    k = k or n
    worst = np.inf
    for sub in itertools.combinations(range(n), k):
        for perm in itertools.permutations(range(n), k):
            if perm == sub:
                continue
            worst = min(worst, similarity_fit_rms(layout[list(perm)], layout[list(sub)]))
    return worst


# ---------------------------------------------------------------- blink code
# All LEDs blink together. Time is cut into half-bit slots of SLOT_FRAMES camera frames.
# One code word = sync [1,1,1,0,0,0] (three equal slots never occur in Manchester data)
#                 + 8 ID bits + 1 even-parity bit, Manchester coded: 1 -> [1,0], 0 -> [0,1].
# 6 + 9*2 = 24 slots = 48 frames = 0.48 s at 100 FPS. Every bit has an ON and an OFF slot,
# so ON/OFF pairs for differencing are always at most 2 slots apart.
SLOT_FRAMES = 2
SYNC = [1, 1, 1, 0, 0, 0]
ID_BITS = 8


def encode_id(tag_id):
    bits = [(tag_id >> (ID_BITS - 1 - i)) & 1 for i in range(ID_BITS)]
    bits.append(sum(bits) & 1)
    slots = list(SYNC)
    for b in bits:
        slots += [1, 0] if b else [0, 1]
    return slots


def led_state(slots, t_s, slot_s, phase_s=0.0):
    return slots[int(np.floor((t_s + phase_s) / slot_s)) % len(slots)]


def decode_slots(slots):
    """Slot sequence (0/1, may start anywhere, may contain -1 = unknown) -> list of IDs found."""
    s = list(slots)
    ids = []
    L = len(SYNC) + 2 * (ID_BITS + 1)
    for i in range(len(s) - L + 1):
        if s[i:i + 6] != SYNC:
            continue
        body = s[i + 6:i + L]
        bits = []
        for j in range(0, len(body), 2):
            pair = body[j:j + 2]
            if pair == [1, 0]:
                bits.append(1)
            elif pair == [0, 1]:
                bits.append(0)
            else:
                bits = None
                break
        if bits is None or sum(bits[:ID_BITS]) & 1 != bits[ID_BITS]:
            continue
        ids.append(int("".join(map(str, bits[:ID_BITS])), 2))
    return ids


if __name__ == "__main__":
    print("constellation margin, all 5 visible:", round(float(constellation_margin()), 3))
    print("constellation margin, any 4 visible:", round(float(constellation_margin(k=4)), 3))
    print("square (symmetric) margin:", round(float(constellation_margin(
        np.array([[-.14, -.14], [.14, -.14], [.14, .14], [-.14, .14]]))), 3))
    s = encode_id(37)
    print(len(s), s, decode_slots(s + s))
