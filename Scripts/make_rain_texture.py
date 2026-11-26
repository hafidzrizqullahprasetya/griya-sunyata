"""Draw the rain streak texture (tiles in both directions). Run with the system Python:

    python3 Scripts/make_rain_texture.py

Writes SourceAssets/Textures/fx/rain_streaks.png: white streaks on black, each brighter at its lower end,
the way a falling drop smears across one frame of exposure.
"""
import os
import random

from PIL import Image, ImageFilter

SIZE = (512, 1024)
TARGET = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "SourceAssets", "Textures", "fx", "rain_streaks.png")


def main():
    rng = random.Random(1988)
    image = Image.new("L", SIZE, 0)
    pixels = image.load()
    for _ in range(520):
        x, top = rng.randrange(SIZE[0]), rng.randrange(SIZE[1])
        length = rng.randint(50, 190)
        peak = rng.uniform(0.25, 1.0) ** 1.6 * 255
        wide = rng.random() < 0.6
        for step in range(length):
            value = int(peak * (step / length) ** 1.5)          # faint tail above, bright head below
            y = (top + step) % SIZE[1]
            pixels[x, y] = max(pixels[x, y], value)
            if wide:
                pixels[(x + 1) % SIZE[0], y] = max(pixels[(x + 1) % SIZE[0], y], value // 2)
    image = image.filter(ImageFilter.GaussianBlur(0.5))
    os.makedirs(os.path.dirname(TARGET), exist_ok=True)
    image.save(TARGET)
    print("wrote", TARGET)


if __name__ == "__main__":
    main()
