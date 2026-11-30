"""Rebuild the versioned AVIF and WebP derivatives under erosyn/web/.

The originals stay in place as <img> fallbacks. Derivative names end in -v01 so
vercel.json can cache them for a year. Bump that token, and the HTML that
points at it, when the pixels change. Run from the repository root:

    python3 tools/build-responsive-images.py
"""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "erosyn" / "web"


def variants(src, widths, stem, kind):
    image = Image.open(src)
    if kind == "logo":
        image = image.convert("RGBA")
        avif_quality, webp_quality = 68, 90
    else:
        if image.mode not in ("RGB", "RGBA"):
            image = image.convert("RGB")
        avif_quality, webp_quality = 48, 76
    for width in widths:
        if width > image.width:
            continue
        height = round(image.height * width / image.width)
        resized = image if width == image.width else image.resize((width, height), Image.Resampling.LANCZOS)
        resized.save(WEB / f"{stem}-{width}-v01.avif", quality=avif_quality, speed=4)
        resized.save(WEB / f"{stem}-{width}-v01.webp", quality=webp_quality, method=6)


def main():
    variants(WEB / "erosyn-wordmark-white-800.png", [160, 320, 480], "erosyn-wordmark-white", "logo")
    variants(WEB / "erosyn-wordmark-black-800.png", [160, 320, 480], "erosyn-wordmark-black", "logo")
    variants(WEB / "erosyn-icon-red-192.png", [64, 96], "erosyn-icon-red", "logo")
    variants(WEB / "releases" / "scorcher.jpg", [96, 160, 240, 400, 500], "scorcher", "photo")
    variants(WEB / "erosyn-press-photo-square-1000.jpg", [480, 800, 1000], "erosyn-press-photo-square", "photo")

    avatar = Image.open(ROOT / "erosyn/03-social/avatars/erosyn-avatar-icon-redglow-1200-v01.png").convert("RGBA")
    plate = Image.new("RGBA", avatar.size, (5, 5, 5, 255))
    plate.alpha_composite(avatar)
    touch = plate.resize((180, 180), Image.Resampling.LANCZOS).convert("RGB")
    touch.save(WEB / "apple-touch-icon-180-v01.png", optimize=True)

    icon = Image.open(WEB / "erosyn-icon-red-192.png").convert("RGBA")
    icon_plate = Image.new("RGBA", icon.size, (5, 5, 5, 255))
    icon_plate.alpha_composite(icon)
    icon_plate.save(ROOT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])


if __name__ == "__main__":
    main()
