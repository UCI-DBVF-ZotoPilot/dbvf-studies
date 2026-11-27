"""Decode a few frames from the daytime ProtoCam clip (read-only) as mono background plates.

Run isolated, because the clip is external data:
    .venv\Scripts\python -I experiments\extract_backgrounds.py CLIP OUTDIR
Writes OUTDIR/real_XX.png (8-bit luma, 1280x720). Imports only third-party
packages (av, numpy, cv2), never local modules.
"""
import os
import sys

import av
import cv2

clip, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
want = set(range(0, 740, 60))  # every 0.6 s
with av.open(clip, "r") as c:
    for i, fr in enumerate(c.decode(video=0)):
        if i in want:
            y = fr.to_ndarray(format="gray")
            cv2.imwrite(os.path.join(outdir, f"real_{i:03d}.png"), y)
            print("wrote", i, y.shape, y.mean().round(1))
