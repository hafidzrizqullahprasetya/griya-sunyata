"""Turn the night-sky HDRI into what the sky dome needs. Run headless:

    ~/Apps/blender-5.3/blender -b --python Scripts/blender/convert_sky.py

Writes SourceAssets/Sky/night_sky.exr (lat-long, half float, so the dark gradients do not band) and prints
where the moon is in the picture (u, v from the top-left) so the level script can aim the moonlight at it.
"""
import os

import bpy
import numpy as np

ROOT = "/home/hafidzprasetya/UnrealProjects/GriyaSunyata/SourceAssets/Sky"
SRC = os.path.join(ROOT, "kloppenheim_02_puresky_4k.hdr")

img = bpy.data.images.load(SRC)
w, h = img.size
px = np.empty(w * h * 4, dtype=np.float32)
img.pixels.foreach_get(px)
px = px.reshape(h, w, 4)[::-1]                 # Blender stores rows bottom-up
lum = px[..., 0] * 0.2126 + px[..., 1] * 0.7152 + px[..., 2] * 0.0722
peak = lum.max()
ys, xs = np.nonzero(lum > peak * 0.5)
weights = lum[ys, xs]
u, v = float((xs * weights).sum() / weights.sum()) / w, float((ys * weights).sum() / weights.sum()) / h
print(f"SKY size {w}x{h} peak {peak:.3f} median {np.median(lum):.5f} p99 {np.percentile(lum, 99):.5f}")
print(f"SKY moon u {u:.4f} v {v:.4f} elevation {90.0 - v * 180.0:.1f} deg, bright pixels {len(xs)}")

img.file_format = "OPEN_EXR"
scene = bpy.context.scene
scene.render.image_settings.file_format = "OPEN_EXR"
scene.render.image_settings.color_depth = "16"
scene.render.image_settings.exr_codec = "ZIP"
img.save_render(os.path.join(ROOT, "night_sky.exr"), scene=scene)
print("SKY wrote", os.path.join(ROOT, "night_sky.exr"))
