"""Generate the landing page artwork: a green book cover and a product bundle shot.

All artwork is original placeholder design, drawn here in code. Nothing is
copied from the client's site.

Run:  python scripts/make_site_images.py
Output:
  assets/images/cover-green.png   book cover with a spine and soft lighting (transparent)
  assets/images/bundle.png        paperback in front of the workbook (transparent)
"""
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "assets" / "images"
IMG.mkdir(parents=True, exist_ok=True)

FONTS = Path("C:/Windows/Fonts")
SERIF = str(FONTS / "georgia.ttf")
SANS = str(FONTS / "segoeui.ttf")
SANS_B = str(FONTS / "segoeuib.ttf")

FOREST = (46, 74, 61)
FOREST_DARK = (31, 51, 41)
CREAM = (244, 239, 230)
GOLD = (201, 164, 106)
INK = (28, 28, 30)


def tracked(draw, cx, y, text, font, fill, tracking):
    widths = [draw.textlength(c, font=font) for c in text]
    x = cx - (sum(widths) + tracking * (len(text) - 1)) / 2
    for c, w in zip(text, widths):
        draw.text((x, y), c, font=font, fill=fill)
        x += w + tracking


def flat_cover(w, h, bg, fg, rule, label=None, note_fill=(150, 150, 150)):
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    # A faint paper grain so the colour doesn't look flat.
    rnd = random.Random(7)
    px = img.load()
    for _ in range(w * h // 9):
        x, y = rnd.randrange(w), rnd.randrange(h)
        r, g, b = px[x, y]
        k = rnd.choice((-5, -3, 3, 5))
        px[x, y] = (max(0, min(255, r + k)), max(0, min(255, g + k)), max(0, min(255, b + k)))
    cx = w / 2
    tracked(d, cx, h * 0.11, "RYAN LEVESQUE", ImageFont.truetype(SANS, int(w * 0.036)), fg, w * 0.013)
    title = ImageFont.truetype(SERIF, int(w * 0.15))
    for i, line in enumerate(["Return", "to Real"]):
        tw = d.textlength(line, font=title)
        d.text((cx - tw / 2, h * 0.33 + i * w * 0.175), line, font=title, fill=fg)
    d.line([(cx - w * 0.09, h * 0.70), (cx + w * 0.09, h * 0.70)], fill=rule, width=max(3, w // 260))
    if label:
        tracked(d, cx, h * 0.735, label, ImageFont.truetype(SANS_B, int(w * 0.034)), rule, w * 0.015)
    # A simple horizon motif near the bottom, echoing the page's landscape lines.
    hy = h * 0.83
    d.arc([cx - w * 0.30, hy - w * 0.05, cx + w * 0.30, hy + w * 0.20], 200, 340, fill=rule, width=max(2, w // 400))
    note = ImageFont.truetype(SANS, int(w * 0.022))
    nw = d.textlength("Demo cover", font=note)
    d.text((cx - nw / 2, h * 0.935), "Demo cover", font=note, fill=note_fill)
    return img


def as_book(cover, spine_dark):
    """Add a spine shadow and soft light so the flat cover reads as a book."""
    w, h = cover.size
    book = cover.convert("RGBA")
    shade = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(shade)
    spine = int(w * 0.045)
    for x in range(spine):
        a = int(110 * (1 - x / spine) ** 1.4)
        d.line([(x, 0), (x, h)], fill=(*spine_dark, a))
    d.line([(spine, 0), (spine, h)], fill=(255, 255, 255, 40), width=2)
    for x in range(int(w * 0.35)):
        a = int(26 * (1 - x / (w * 0.35)))
        d.line([(w - 1 - x, 0), (w - 1 - x, h)], fill=(0, 0, 0, a))
    book = Image.alpha_composite(book, shade)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=max(4, w // 120), fill=255)
    book.putalpha(mask)
    return book


def with_shadow(book, pad, offset=(28, 40), blur=46, alpha=120):
    w, h = book.size
    canvas = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rectangle(
        [pad + offset[0], pad + offset[1], pad + w + offset[0] - 10, pad + h + offset[1]], fill=(20, 30, 25, alpha))
    shadow = shadow.filter(ImageFilter.GaussianBlur(blur))
    canvas = Image.alpha_composite(canvas, shadow)
    canvas.alpha_composite(book, (pad, pad))
    return canvas


def main():
    paperback = as_book(flat_cover(1200, 1800, FOREST, CREAM, GOLD, note_fill=(150, 170, 158)), FOREST_DARK)
    with_shadow(paperback, pad=120).save(IMG / "cover-green.png", optimize=True)

    workbook = as_book(flat_cover(1100, 1420, CREAM, INK, (150, 112, 68), label="WORKBOOK"), (120, 100, 70))

    # Bundle: workbook behind, tilted; paperback in front.
    W, H = 1800, 1500
    stage = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    wb = with_shadow(workbook.resize((660, 852), Image.LANCZOS), pad=90, blur=36, alpha=90).rotate(
        7, resample=Image.BICUBIC, expand=True)
    stage.alpha_composite(wb, (W - wb.width - 120, 150))
    pb = with_shadow(paperback.resize((640, 960), Image.LANCZOS), pad=110, blur=40, alpha=130).rotate(
        -3, resample=Image.BICUBIC, expand=True)
    stage.alpha_composite(pb, (190, 120))
    stage = stage.crop(stage.getbbox())
    stage.save(IMG / "bundle.png", optimize=True)

    # Shopify product images: one square shot per product on a warm backdrop.
    audiobook = as_book(flat_cover(1500, 1500, FOREST_DARK, CREAM, GOLD, label="AUDIOBOOK", note_fill=(140, 160, 148)),
                        (15, 25, 20))
    for name, book, height in [("shop-paperback.png", paperback, 1380),
                               ("shop-workbook.png", workbook, 1300),
                               ("shop-audiobook.png", audiobook, 1150)]:
        size = 2000
        # A soft lighter centre, blurred on an opaque base so the edge stays clean.
        backdrop = Image.new("RGB", (size, size), (241, 236, 227))
        ImageDraw.Draw(backdrop).ellipse([260, 220, 1740, 1780], fill=(250, 247, 241))
        shot = backdrop.filter(ImageFilter.GaussianBlur(180)).convert("RGBA")
        scale = height / book.height
        b = with_shadow(book.resize((int(book.width * scale), height), Image.LANCZOS), pad=140, blur=55, alpha=110)
        shot.alpha_composite(b, ((size - b.width) // 2, (size - b.height) // 2))
        shot.convert("RGB").save(IMG / name, optimize=True, quality=92)

    print("Wrote cover-green.png, bundle.png and the shop-*.png product shots")


if __name__ == "__main__":
    main()
