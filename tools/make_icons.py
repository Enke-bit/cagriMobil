"""Uygulama ikonlarını üretir (PWA + tarayıcı + iOS).

Tek kaynak: bu betik. Çıktılar `mobile/static/mobile/icons/` altına yazılır.
Görsel dışa bağımlılık yoktur; Pillow kullanır.

Kullanım:
    python tools/make_icons.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "mobile" / "static" / "mobile" / "icons"
NAVY = (15, 23, 42)
BLUE = (59, 130, 246)
GREEN = (16, 185, 129)


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for name in ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _gradient(size: int) -> Image.Image:
    """Köşegen navy → mavi gradyan."""
    base = Image.new("RGB", (size, size), NAVY)
    draw = ImageDraw.Draw(base)
    for i in range(size):
        ratio = i / max(1, size - 1)
        r = int(NAVY[0] + (BLUE[0] - NAVY[0]) * ratio * 0.55)
        g = int(NAVY[1] + (BLUE[1] - NAVY[1]) * ratio * 0.55)
        b = int(NAVY[2] + (BLUE[2] - NAVY[2]) * ratio * 0.55)
        draw.line([(0, i), (size, i)], fill=(r, g, b))
    return base


def _wave(draw: ImageDraw.ImageDraw, size: int, color: tuple, scale: float = 1.0) -> None:
    """Marka işareti: çağrı/yükselen nabız çizgisi (monogramın üstünde)."""
    import math

    points = []
    steps = 80
    for i in range(steps + 1):
        t = i / steps
        x = size * 0.18 + t * size * 0.64
        y = size * 0.33 - math.sin(t * math.pi * 2.0) * size * 0.055 * scale
        y -= math.exp(-((t - 0.5) ** 2) / 0.01) * size * 0.10 * scale
        points.append((x, y))
    draw.line(points, fill=color, width=max(2, int(size * 0.042)), joint="curve")


def _icon(size: int, *, padding: float, rounded: bool) -> Image.Image:
    canvas = _gradient(size)
    if rounded:
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            [0, 0, size - 1, size - 1], radius=int(size * 0.22), fill=255)
        canvas.putalpha(mask)

    draw = ImageDraw.Draw(canvas)
    inner = size * (1 - 2 * padding)

    # Nabız çizgisi üstte, monogram altta: üst üste binmez.
    _wave(draw, size, (147, 197, 253))

    font = _font(int(inner * 0.36))
    text = "MP"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    draw.text(((size - tw) / 2 - bbox[0], size * 0.52 - bbox[1]), text,
              font=font, fill=(241, 245, 249))
    draw.ellipse([size * 0.62, size * 0.155, size * 0.68, size * 0.235],
                 fill=GREEN)
    return canvas


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    targets = [
        ("icon-192.png", 192, 0.10, True),
        ("icon-512.png", 512, 0.10, True),
        ("maskable-512.png", 512, 0.18, False),  # maskelenebilir: güvenli alan
        ("apple-touch-icon-180.png", 180, 0.10, False),
        ("favicon-32.png", 32, 0.06, True),
    ]
    for name, size, padding, rounded in targets:
        image = _icon(size, padding=padding, rounded=rounded)
        path = OUT / name
        image.save(path, format="PNG", optimize=True)
        print(f"{name:<28} {size}x{size}  {path.stat().st_size:,} bayt")


if __name__ == "__main__":
    main()
