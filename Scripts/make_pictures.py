"""Paint the pictures that hang in the house and the face of the grandfather clock. Run with the system Python:

    python3 Scripts/make_pictures.py

Writes to SourceAssets/Textures/pictures:
  portrait_ibu.png      a studio portrait of the lady of the house, for the upright frame
  portrait_keluarga.png the family of four, for the wide frame
  clock_face.png        enamel dial with Roman numerals
The portraits are old studio photographs that damp and time have got at: sepia, foxed, scratched. The sitters
have no features left, and someone has scored out their eyes. Each portrait is drawn inside the part of the
image that the frame model's canvas shows (its UV rectangle), on a square texture.
"""
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "SourceAssets", "Textures", "pictures")
FONT = os.path.join(ROOT, "SourceAssets", "Fonts", "texgyrepagella-bold.otf")
SIZE = 1024
# where the canvas of each frame model reads its picture: (u0, v0, u1, v1) with v measured from the top
CANVAS = {"portrait_ibu": (0.145, 0.051, 0.854, 0.955), "portrait_keluarga": (0.032, 0.125, 0.969, 0.820)}


def sitter(draw, cx, base, scale, kind):
    """One seated or standing figure as soft dark shapes: 'ibu' (hair in a bun, kebaya), 'bapak' (blangkon,
    high-collared jacket) or 'anak' (child). cx = centre, base = the bottom edge it grows from."""
    s = scale
    head_y = base - 330 * s
    cloth, skin, dark = 62, 150, 28
    # shoulders and body
    draw.polygon([(cx - 150 * s, base), (cx - 120 * s, base - 200 * s), (cx - 45 * s, base - 245 * s), (cx + 45 * s, base - 245 * s),
                  (cx + 120 * s, base - 200 * s), (cx + 150 * s, base)], fill=cloth)
    draw.rectangle([cx - 22 * s, base - 285 * s, cx + 22 * s, base - 235 * s], fill=skin - 20)                 # neck
    if kind == "bapak":
        draw.polygon([(cx - 30 * s, base - 250 * s), (cx + 30 * s, base - 250 * s), (cx + 24 * s, base - 222 * s), (cx - 24 * s, base - 222 * s)], fill=cloth - 18)
        for k in range(5):                                                                                       # buttons
            draw.ellipse([cx - 4 * s, base - (205 - k * 38) * s, cx + 4 * s, base - (197 - k * 38) * s], fill=120)
    else:
        draw.polygon([(cx - 40 * s, base - 245 * s), (cx, base - 150 * s), (cx + 40 * s, base - 245 * s)], fill=skin - 30)      # the open collar
        draw.line([(cx, base - 150 * s), (cx, base)], fill=cloth - 20, width=max(2, int(5 * s)))
    draw.ellipse([cx - 52 * s, head_y - 66 * s, cx + 52 * s, head_y + 70 * s], fill=skin)                        # the face, blank
    if kind == "bapak":
        draw.pieslice([cx - 60 * s, head_y - 84 * s, cx + 60 * s, head_y + 30 * s], 180, 360, fill=dark + 20)   # blangkon
        draw.ellipse([cx - 14 * s, head_y - 30 * s, cx + 22 * s, head_y - 2 * s], fill=dark + 20)
    else:
        draw.pieslice([cx - 58 * s, head_y - 78 * s, cx + 58 * s, head_y + 44 * s], 180, 360, fill=dark)        # hair drawn back
        if kind == "ibu":
            draw.ellipse([cx + 20 * s, head_y - 30 * s, cx + 78 * s, head_y + 30 * s], fill=dark)               # the bun
    return cx, head_y


def scratch(image, rng, box, count, bright):
    draw = ImageDraw.Draw(image)
    for _ in range(count):
        x, y = rng.uniform(box[0], box[2]), rng.uniform(box[1], box[3])
        ang, length = rng.uniform(0, math.tau), rng.uniform(20, 160)
        draw.line([(x, y), (x + math.cos(ang) * length, y + math.sin(ang) * length)], fill=bright, width=1)


def photograph(name, sitters, seed):
    rng = random.Random(seed)
    u0, v0, u1, v1 = CANVAS[name]
    box = [int(u0 * SIZE), int(v0 * SIZE), int(u1 * SIZE), int(v1 * SIZE)]
    w, h = box[2] - box[0], box[3] - box[1]
    big = 2
    grey = Image.new("L", (w * big, h * big), 0)
    draw = ImageDraw.Draw(grey)
    for y in range(h * big):                                    # painted studio backdrop, lighter in the middle
        draw.line([(0, y), (w * big, y)], fill=int(70 + 50 * math.sin(math.pi * y / (h * big))))
    heads = []
    for fx, fscale, kind in sitters:
        heads.append((sitter(draw, fx * w * big, h * big * 1.02, fscale * h * big / 620.0, kind), fscale * h * big / 620.0))
    grey = grey.filter(ImageFilter.GaussianBlur(5.0 * big))     # the soft focus of an old lens
    draw = ImageDraw.Draw(grey)
    for (cx, hy), s in heads:                                   # someone has scored out every pair of eyes
        for side in (-1, 1):
            ex, ey = cx + side * 20 * s, hy - 4 * s
            for _ in range(11):
                a = rng.uniform(-0.5, 0.5)
                r = rng.uniform(14, 26) * s
                draw.line([(ex - math.cos(a) * r, ey - math.sin(a) * r), (ex + math.cos(a) * r, ey + math.sin(a) * r)], fill=rng.choice((8, 12, 230)), width=max(1, int(2 * s)))
    grey = grey.resize((w, h), Image.LANCZOS)
    # an oval of light and darkened corners, as the print has faded from the edges in
    shade = Image.new("L", (w, h), 0)
    ImageDraw.Draw(shade).ellipse([-w * 0.12, -h * 0.08, w * 1.12, h * 1.08], fill=255)
    shade = shade.filter(ImageFilter.GaussianBlur(w * 0.11))
    grey = ImageChops.multiply(grey, shade.point(lambda v: 70 + v * 185 // 255))
    # foxing, water marks, scratches, grain
    marks = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(marks)
    for _ in range(90):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(2, 13)
        md.ellipse([x - r, y - r, x + r, y + r], fill=rng.randint(40, 120))
    for _ in range(5):
        x, y, r = rng.uniform(0, w), rng.choice((rng.uniform(0, h * 0.2), rng.uniform(h * 0.8, h))), rng.uniform(60, 170)
        md.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], outline=110, width=5)
    grey = ImageChops.subtract(grey, marks.filter(ImageFilter.GaussianBlur(2.5)).point(lambda v: v // 3))
    scratch(grey, rng, (0, 0, w, h), 70, 200)
    scratch(grey, rng, (0, 0, w, h), 40, 20)
    noise = Image.effect_noise((w, h), 26).point(lambda v: v - 128 + 128)
    grey = ImageChops.add(grey, noise, scale=1.0, offset=-128)
    sepia = Image.merge("RGB", (grey.point(lambda v: min(255, int(v * 1.02 + 14))), grey.point(lambda v: int(v * 0.86 + 8)), grey.point(lambda v: int(v * 0.62 + 3))))
    sheet = Image.new("RGB", (SIZE, SIZE), (26, 20, 13))
    sheet.paste(sepia, (box[0], box[1]))
    sheet.save(os.path.join(OUT, name + ".png"))
    print("wrote", name)


def clock_face():
    rng = random.Random(1928)
    big = 2
    n = SIZE * big
    face = Image.new("RGB", (n, n), (16, 12, 8))
    draw = ImageDraw.Draw(face)
    c, r = n / 2, n * 0.48
    draw.ellipse([c - r, c - r, c + r, c + r], fill=(214, 200, 166), outline=(120, 94, 50), width=10 * big)
    draw.ellipse([c - r * 0.93, c - r * 0.93, c + r * 0.93, c + r * 0.93], outline=(46, 34, 22), width=3 * big)
    draw.ellipse([c - r * 0.80, c - r * 0.80, c + r * 0.80, c + r * 0.80], outline=(46, 34, 22), width=2 * big)
    for m in range(60):                                         # the minute track
        a = math.tau * m / 60
        r0 = r * (0.80 if m % 5 else 0.78)
        draw.line([(c + math.sin(a) * r0, c - math.cos(a) * r0), (c + math.sin(a) * r * 0.86, c - math.cos(a) * r * 0.86)], fill=(40, 30, 20), width=(3 if m % 5 else 7) * big)
    font = ImageFont.truetype(FONT, int(r * 0.2))
    for hour, text in enumerate(("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")):     # IIII, as on old dials
        a = math.tau * hour / 12
        tile = Image.new("RGBA", (int(r * 0.6), int(r * 0.3)), (0, 0, 0, 0))
        ImageDraw.Draw(tile).text((tile.width / 2, tile.height / 2), text, font=font, fill=(34, 24, 16, 255), anchor="mm")
        tile = tile.rotate(-math.degrees(a), expand=True, resample=Image.BICUBIC)       # numerals stand with their feet to the centre
        x, y = c + math.sin(a) * r * 0.64, c - math.cos(a) * r * 0.64
        face.paste(tile, (int(x - tile.width / 2), int(y - tile.height / 2)), tile)
    draw = ImageDraw.Draw(face)
    small = ImageFont.truetype(FONT, int(r * 0.06))
    draw.text((c, c + r * 0.3), "SEMARANG", font=small, fill=(60, 46, 30), anchor="mm")
    # sixty years of damp: stains, hairline cracks in the enamel
    stain = Image.new("L", (n, n), 0)
    sd = ImageDraw.Draw(stain)
    for _ in range(60):
        x, y, rr = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(10, 90) * big
        sd.ellipse([x - rr, y - rr, x + rr, y + rr], fill=rng.randint(20, 80))
    stain = stain.filter(ImageFilter.GaussianBlur(14 * big))
    face = Image.composite(Image.new("RGB", (n, n), (92, 66, 30)), face, stain.point(lambda v: min(255, int(v * 0.9))))
    draw = ImageDraw.Draw(face)
    for _ in range(9):
        x, y = c + rng.uniform(-r, r) * 0.7, c + rng.uniform(-r, r) * 0.7
        for _ in range(rng.randint(6, 14)):
            nx, ny = x + rng.uniform(-40, 40) * big, y + rng.uniform(-40, 40) * big
            draw.line([(x, y), (nx, ny)], fill=(70, 54, 34), width=big)
            x, y = nx, ny
    face.resize((SIZE, SIZE), Image.LANCZOS).save(os.path.join(OUT, "clock_face.png"))
    print("wrote clock_face")


def main():
    os.makedirs(OUT, exist_ok=True)
    photograph("portrait_ibu", ((0.5, 1.0, "ibu"),), 1921)
    photograph("portrait_keluarga", ((0.2, 0.92, "bapak"), (0.44, 0.62, "anak"), (0.62, 0.52, "anak"), (0.82, 0.9, "ibu")), 1926)
    clock_face()


if __name__ == "__main__":
    main()
