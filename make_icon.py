"""Generate raptor.ico and raptor.icns — bold white R on an orange-red gradient."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
TOP, BOTTOM = (255, 138, 42), (211, 36, 22)
FONTS = (
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
)


def load_font(size: int):
    for path in FONTS:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    raise SystemExit("No suitable bold font found; add one to FONTS.")


def render(size: int) -> Image.Image:
    k = size / 256  # the design is laid out on a 256 px grid
    grad = Image.new("RGB", (size, size))
    gd = ImageDraw.Draw(grad)
    for y in range(size):
        t = y / (size - 1)
        gd.line([(0, y), (size, y)],
                fill=tuple(round(a + (b - a) * t) for a, b in zip(TOP, BOTTOM)))

    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [8 * k, 8 * k, size - 8 * k, size - 8 * k], radius=54 * k, fill=255)

    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    img.paste(grad, (0, 0), mask)

    d = ImageDraw.Draw(img)
    font = load_font(round(178 * k))
    bbox = d.textbbox((0, 0), "R", font=font)
    x = (size - (bbox[2] - bbox[0])) / 2 - bbox[0]
    y = (size - (bbox[3] - bbox[1])) / 2 - bbox[1]
    # small shadow for depth, then the glyph
    d.text((x + 3 * k, y + 4 * k), "R", font=font, fill=(0, 0, 0, 70))
    d.text((x, y), "R", font=font, fill="white")
    return img


render(256).save(HERE / "raptor.ico",
                 sizes=[(16, 16), (24, 24), (32, 32), (48, 48),
                        (64, 64), (128, 128), (256, 256)])
render(1024).save(HERE / "raptor.icns")
print("raptor.ico and raptor.icns written")
