from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "images"
FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


def make_icon(size: int, name: str) -> None:
    scale = 4
    canvas = Image.new("RGB", (size * scale, size * scale), "#315774")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(FONT, int(size * scale * 0.43))
    text = "KY"
    box = draw.textbbox((0, 0), text, font=font)
    x = (size * scale - (box[2] - box[0])) / 2
    y = (size * scale - (box[3] - box[1])) / 2 - box[1]
    draw.text((x, y), text, font=font, fill="white")
    canvas.resize((size, size), Image.Resampling.LANCZOS).save(OUT / name, optimize=True)


make_icon(16, "favicon-16x16.png")
make_icon(32, "favicon-32x32.png")
make_icon(180, "apple-touch-icon.png")
