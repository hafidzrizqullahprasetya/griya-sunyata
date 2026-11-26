"""Paint the kuntilanak's gown texture: greyed cotton, mud on the hem, dried blood down the front.

    python3 Scripts/make_gown_texture.py

The gown is unwrapped as a cylinder: u runs around the body (the front is at u = 0.75), v runs from the hem (0)
to the neck (1). Output: SourceAssets/Textures/figure/kuntilanak_gown.png (1024 x 1024).
"""
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

SIZE = 1024
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "SourceAssets", "Textures", "figure", "kuntilanak_gown.png")
rng = random.Random(1988)


def px(u, v):
    return u * SIZE, (1.0 - v) * SIZE


def cloth():
    img = Image.new("RGB", (SIZE, SIZE), (196, 190, 172))
    noise = Image.effect_noise((SIZE, SIZE), 22).convert("RGB")
    img = ImageChops.multiply(img, ImageChops.add(noise, Image.new("RGB", (SIZE, SIZE), (150, 150, 150))))
    shade = Image.new("L", (SIZE, SIZE), 255)                     # long soft shadows along the pleats
    d = ImageDraw.Draw(shade)
    for x in range(SIZE):
        fold = 0.5 + 0.5 * math.sin(x / SIZE * math.tau * 9 + 0.7)
        d.line([(x, 0), (x, SIZE)], fill=int(205 + 50 * fold))
    return ImageChops.multiply(img, Image.merge("RGB", (shade,) * 3))


def stain_layer(colour):
    return Image.new("RGB", (SIZE, SIZE), (255, 255, 255)), colour


def blob(draw, u, v, radius, colour, count=40, stretch=1.0):
    cx, cy = px(u, v)
    for _ in range(count):
        a, r = rng.uniform(0, math.tau), radius * SIZE * abs(rng.gauss(0, 0.45))
        x, y = cx + math.cos(a) * r, cy + math.sin(a) * r * stretch
        s = radius * SIZE * rng.uniform(0.18, 0.55)
        draw.ellipse([x - s, y - s * stretch, x + s, y + s * stretch], fill=colour)


def drip(draw, u, v, length, width, colour):
    x, y = px(u, v)
    steps = int(length * SIZE)
    for i in range(steps):
        t = i / max(steps - 1, 1)
        x += rng.uniform(-0.35, 0.35)
        w = width * (1.0 - 0.7 * t)
        draw.ellipse([x - w, y + i - w, x + w, y + i + w], fill=colour)
    draw.ellipse([x - width * 0.9, y + steps - width, x + width * 0.9, y + steps + width * 1.6], fill=colour)   # bead at the end


def main():
    img = cloth()

    mud = Image.new("RGB", (SIZE, SIZE), (255, 255, 255))
    d = ImageDraw.Draw(mud)
    for x in range(0, SIZE, 3):                                   # mud wicking up from the hem, uneven
        h = max(0.02, 0.11 + 0.06 * math.sin(x * 0.021) + 0.04 * math.sin(x * 0.07 + 1.0) + rng.uniform(0, 0.03)) * SIZE
        d.rectangle([x, SIZE - h, x + 3, SIZE], fill=(96, 78, 54))
    for _ in range(70):
        blob(d, rng.random(), rng.uniform(0.02, 0.3), rng.uniform(0.004, 0.012), (120, 102, 76), count=6)
    img = ImageChops.multiply(img, mud.filter(ImageFilter.GaussianBlur(9)))

    old = Image.new("RGB", (SIZE, SIZE), (255, 255, 255))         # dried, brown-red, soaked wide
    d = ImageDraw.Draw(old)
    blob(d, 0.75, 0.80, 0.085, (104, 26, 18), count=70, stretch=1.25)
    blob(d, 0.70, 0.60, 0.05, (112, 32, 22), count=40, stretch=1.4)
    blob(d, 0.79, 0.48, 0.035, (118, 36, 24), count=30)
    blob(d, 0.27, 0.70, 0.03, (120, 40, 28), count=20)             # a smear on the back
    img = ImageChops.multiply(img, old.filter(ImageFilter.GaussianBlur(7)))

    fresh = Image.new("RGB", (SIZE, SIZE), (255, 255, 255))       # darker core, runs and spatter
    d = ImageDraw.Draw(fresh)
    blob(d, 0.75, 0.83, 0.045, (58, 6, 6), count=55, stretch=1.2)
    blob(d, 0.75, 0.955, 0.03, (64, 8, 8), count=30)               # under the chin
    for _ in range(11):
        drip(d, 0.75 + rng.uniform(-0.07, 0.07), rng.uniform(0.70, 0.84), rng.uniform(0.10, 0.36), rng.uniform(2.5, 5.5), (62, 7, 7))
    for _ in range(5):
        drip(d, 0.70 + rng.uniform(-0.03, 0.03), rng.uniform(0.52, 0.6), rng.uniform(0.06, 0.2), rng.uniform(2.0, 4.0), (70, 9, 8))
    for _ in range(160):                                           # spatter thrown outward from the chest
        a, r = rng.uniform(0, math.tau), abs(rng.gauss(0, 0.11))
        u, v = 0.75 + math.cos(a) * r, 0.78 + math.sin(a) * r
        s = rng.uniform(0.8, 3.4)
        x, y = px(u, v)
        d.ellipse([x - s, y - s * rng.uniform(1.0, 2.2), x + s, y + s], fill=(66, 8, 8))
    for u in (0.55, 0.95):                                         # where the bloodied hands brushed the hips
        for k in range(4):
            drip(d, u + k * 0.012, 0.50 - k * 0.006, rng.uniform(0.05, 0.09), 3.2, (78, 12, 10))
    img = ImageChops.multiply(img, fresh.filter(ImageFilter.GaussianBlur(1.6)))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
