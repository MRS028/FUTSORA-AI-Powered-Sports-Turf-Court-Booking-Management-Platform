"""Draws simple demo pictures (a pitch or court from above) for the demo venues.

These are drawings, not real photos of real places. Needs Pillow (a dev dependency).
"""

import io

from PIL import Image, ImageDraw

WIDTH, HEIGHT = 1200, 675
LINE = (255, 255, 255)

# sport -> (top colour, bottom colour)
COLORS = {
    "football": ((22, 101, 52), (74, 222, 128)),
    "futsal": ((15, 118, 110), (52, 211, 153)),
    "cricket": ((133, 77, 14), (190, 242, 100)),
    "badminton": ((30, 64, 175), (96, 165, 250)),
}


def _gradient(top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    image = Image.new("RGB", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(image)
    for y in range(HEIGHT):
        t = y / HEIGHT
        color = tuple(int(a + (b - a) * t) for a, b in zip(top, bottom, strict=True))
        draw.line([(0, y), (WIDTH, y)], fill=color)
    return image


def _markings(draw: ImageDraw.ImageDraw, sport: str) -> None:
    left, top, right, bottom = 120, 110, WIDTH - 120, HEIGHT - 110
    mid_x, mid_y = (left + right) // 2, (top + bottom) // 2
    draw.rectangle([left, top, right, bottom], outline=LINE, width=5)
    if sport == "cricket":
        draw.ellipse([mid_x - 260, mid_y - 200, mid_x + 260, mid_y + 200], outline=LINE, width=4)
        draw.rectangle([mid_x - 22, mid_y - 120, mid_x + 22, mid_y + 120], outline=LINE, width=4)
        return
    draw.line([(mid_x, top), (mid_x, bottom)], fill=LINE, width=4)
    if sport == "badminton":
        draw.line([(left, mid_y), (right, mid_y)], fill=LINE, width=3)
        draw.rectangle([left + 60, top + 40, right - 60, bottom - 40], outline=LINE, width=3)
        return
    draw.ellipse([mid_x - 90, mid_y - 90, mid_x + 90, mid_y + 90], outline=LINE, width=4)
    draw.rectangle([left, mid_y - 110, left + 130, mid_y + 110], outline=LINE, width=4)
    draw.rectangle([right - 130, mid_y - 110, right, mid_y + 110], outline=LINE, width=4)


def make_image(title: str, subtitle: str, sport: str) -> bytes:
    top, bottom = COLORS[sport]
    image = _gradient(top, bottom)
    draw = ImageDraw.Draw(image)
    _markings(draw, sport)
    draw.rectangle([0, HEIGHT - 120, WIDTH, HEIGHT], fill=(15, 23, 42))
    draw.text((50, HEIGHT - 105), title, fill=(255, 255, 255), font_size=44)
    draw.text((50, HEIGHT - 52), f"{subtitle}  |  DEMO", fill=(148, 163, 184), font_size=28)
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=85)
    return buffer.getvalue()
