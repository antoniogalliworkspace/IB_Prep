"""Generate PWA icons for IB Prep.

Produces a gradient-background mark with bold 'IB' lettering.
Outputs: icons/icon-180.png, icons/icon-192.png, icons/icon-512.png, icons/icon-512-maskable.png
"""
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import os

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "icons")
os.makedirs(OUT_DIR, exist_ok=True)


def _radial(size, center, radius, color_inner, color_outer):
    img = Image.new("RGBA", (size, size), color_outer + (0,))
    px = img.load()
    cx, cy = center
    r2 = radius * radius
    for y in range(size):
        for x in range(size):
            dx = x - cx
            dy = y - cy
            d2 = dx * dx + dy * dy
            t = min(1.0, (d2 ** 0.5) / radius)
            inv = 1 - t
            r = int(color_inner[0] * inv + color_outer[0] * t)
            g = int(color_inner[1] * inv + color_outer[1] * t)
            b = int(color_inner[2] * inv + color_outer[2] * t)
            a = int(255 * (1 - t) ** 1.2)
            px[x, y] = (r, g, b, a)
    return img


def _linear_bg(size, top, bottom):
    img = Image.new("RGB", (size, size), top)
    px = img.load()
    for y in range(size):
        t = y / (size - 1)
        r = int(top[0] * (1 - t) + bottom[0] * t)
        g = int(top[1] * (1 - t) + bottom[1] * t)
        b = int(top[2] * (1 - t) + bottom[2] * t)
        for x in range(size):
            px[x, y] = (r, g, b)
    return img


def _get_font(size):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVu-Sans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def make_icon(size, out_path, maskable=False):
    bg = _linear_bg(size, (10, 14, 40), (40, 18, 90)).convert("RGBA")

    # blue orb top-left
    orb1 = _radial(size, (size * 0.18, size * 0.18), size * 0.55, (94, 140, 255), (10, 14, 40))
    bg = Image.alpha_composite(bg, orb1)

    # purple orb bottom-right
    orb2 = _radial(size, (size * 0.85, size * 0.78), size * 0.5, (177, 108, 255), (10, 14, 40))
    bg = Image.alpha_composite(bg, orb2)

    # teal accent
    orb3 = _radial(size, (size * 0.55, size * 0.85), size * 0.35, (74, 214, 196), (10, 14, 40))
    bg = Image.alpha_composite(bg, orb3)

    # Round corners (iOS-style squircle approximation) — unless maskable (square padding)
    if not maskable:
        radius = int(size * 0.22)
        mask = Image.new("L", (size, size), 0)
        m = ImageDraw.Draw(mask)
        m.rounded_rectangle((0, 0, size, size), radius=radius, fill=255)
        bg.putalpha(mask)

    # Glass plate behind text
    glass = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glass)
    pad = int(size * (0.20 if not maskable else 0.28))
    gd.rounded_rectangle(
        (pad, pad, size - pad, size - pad),
        radius=int(size * 0.12),
        fill=(255, 255, 255, 28),
        outline=(255, 255, 255, 60),
        width=max(1, size // 256),
    )
    glass_blurred = glass.filter(ImageFilter.GaussianBlur(radius=size // 60))
    bg = Image.alpha_composite(bg, glass_blurred)
    bg = Image.alpha_composite(bg, glass)

    # Lettering "IB"
    draw = ImageDraw.Draw(bg)
    font_size = int(size * (0.42 if not maskable else 0.34))
    font = _get_font(font_size)
    text = "IB"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = (size - tw) // 2 - bbox[0]
    y = (size - th) // 2 - bbox[1] - int(size * 0.02)
    # subtle shadow
    draw.text((x + size // 120, y + size // 120), text, font=font, fill=(0, 0, 0, 120))
    draw.text((x, y), text, font=font, fill=(255, 255, 255, 255))

    bg.save(out_path, "PNG")
    print(f"wrote {out_path}")


if __name__ == "__main__":
    make_icon(180, os.path.join(OUT_DIR, "icon-180.png"))
    make_icon(192, os.path.join(OUT_DIR, "icon-192.png"))
    make_icon(512, os.path.join(OUT_DIR, "icon-512.png"))
    make_icon(512, os.path.join(OUT_DIR, "icon-512-maskable.png"), maskable=True)
