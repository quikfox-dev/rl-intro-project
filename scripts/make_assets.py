"""Generate the demo product images and placeholder PDFs.

All artwork here is original placeholder design. Nothing is copied from the
client's site: no cover art, logos or book text.

Run:  python scripts/make_assets.py
Output: assets/images/*.png and assets/pdfs/*.pdf
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "assets" / "images"
PDF = ROOT / "assets" / "pdfs"
IMG.mkdir(parents=True, exist_ok=True)
PDF.mkdir(parents=True, exist_ok=True)

FONTS = Path("C:/Windows/Fonts")
SERIF = str(FONTS / "georgia.ttf")
SERIF_I = str(FONTS / "georgiai.ttf")
SANS = str(FONTS / "segoeui.ttf")
SANS_B = str(FONTS / "segoeuib.ttf")

INK = (28, 28, 30)
PAPER = (244, 239, 230)
ACCENT = (150, 112, 68)
CANVAS = (236, 236, 234)


def tracked(draw, xy, text, font, fill, tracking, anchor_center=True):
    """Draw letter-spaced text, centred on xy[0] when anchor_center is set."""
    widths = [draw.textlength(c, font=font) for c in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x = xy[0] - total / 2 if anchor_center else xy[0]
    for c, w in zip(text, widths):
        draw.text((x, xy[1]), c, font=font, fill=fill)
        x += w + tracking


def cover(w, h, label, dark=False):
    bg, fg = (INK, PAPER) if dark else (PAPER, INK)
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    cx = w / 2
    tracked(d, (cx, h * 0.12), "RYAN LEVESQUE", ImageFont.truetype(SANS, int(w * 0.034)), fg, w * 0.012)
    title = ImageFont.truetype(SERIF, int(w * 0.135))
    for i, line in enumerate(["Return", "to Real"]):
        tw = d.textlength(line, font=title)
        d.text((cx - tw / 2, h * 0.36 + i * w * 0.16), line, font=title, fill=fg)
    d.line([(cx - w * 0.08, h * 0.70), (cx + w * 0.08, h * 0.70)], fill=ACCENT, width=max(2, w // 300))
    if label:
        tracked(d, (cx, h * 0.74), label, ImageFont.truetype(SANS_B, int(w * 0.032)), ACCENT, w * 0.014)
    note = ImageFont.truetype(SANS, int(w * 0.022))
    nw = d.textlength("Demo cover", font=note)
    d.text((cx - nw / 2, h * 0.92), "Demo cover", font=note, fill=(140, 140, 140) if not dark else (120, 120, 120))
    return img


def product_shot(cover_img, name, size=2000):
    """Place a cover on a soft canvas with a gentle shadow."""
    base = Image.new("RGB", (size, size), CANVAS)
    cw, ch = cover_img.size
    scale = (size * 0.72) / max(cw, ch)
    c = cover_img.resize((int(cw * scale), int(ch * scale)), Image.LANCZOS)
    x, y = (size - c.width) // 2, (size - c.height) // 2
    shadow = Image.new("L", (size, size), 0)
    ImageDraw.Draw(shadow).rectangle([x + 18, y + 28, x + c.width + 18, y + c.height + 28], fill=90)
    shadow = shadow.filter(ImageFilter.GaussianBlur(40))
    base.paste((180, 180, 176), mask=shadow)
    base.paste(c, (x, y))
    base.save(IMG / name, optimize=True)


def pdf(name, title, subtitle, paragraphs):
    c = canvas.Canvas(str(PDF / name), pagesize=LETTER)
    w, h = LETTER
    c.setFillColor(HexColor("#F4EFE6"))
    c.rect(0, 0, w, h, stroke=0, fill=1)
    c.setFillColor(HexColor("#1C1C1E"))
    c.setFont("Helvetica", 9)
    c.drawCentredString(w / 2, h - 72, "RYAN LEVESQUE  ·  RETURN TO REAL")
    c.setFont("Times-Roman", 34)
    c.drawCentredString(w / 2, h - 150, title)
    c.setFont("Times-Italic", 14)
    c.drawCentredString(w / 2, h - 178, subtitle)
    c.setStrokeColor(HexColor("#967044"))
    c.line(w / 2 - 40, h - 200, w / 2 + 40, h - 200)
    c.setFont("Times-Roman", 12)
    y = h - 250
    for p in paragraphs:
        words, line = p.split(), ""
        for word in words:
            test = f"{line} {word}".strip()
            if c.stringWidth(test, "Times-Roman", 12) > w - 190:
                c.drawString(95, y, line)
                y -= 18
                line = word
            else:
                line = test
        c.drawString(95, y, line)
        y -= 30
    c.setFont("Helvetica", 8)
    c.setFillColor(HexColor("#8C8C8C"))
    c.drawCentredString(w / 2, 48, "Placeholder file for a technical demo. Not the real book content.")
    c.save()


if __name__ == "__main__":
    product_shot(cover(1200, 1800, "PAPERBACK"), "paperback.png")
    product_shot(cover(1200, 1550, "WORKBOOK"), "workbook.png")
    product_shot(cover(1600, 1600, "AUDIOBOOK", dark=True), "audiobook.png")
    cover(1200, 1800, None).save(IMG / "hero-cover.png", optimize=True)

    pdf("chapter-1-free.pdf", "Chapter 1", "Free preview",
        ["Thank you for signing up. This file stands in for the real first chapter, "
         "which the author's team would supply.",
         "In the live funnel, Kit sends this file automatically a few seconds "
         "after the sign-up form is submitted, and tags the contact with its source."])
    pdf("workbook.pdf", "The Workbook", "Companion exercises",
        ["Thank you for your order. This file stands in for the real workbook.",
         "It was offered as a one-click upsell right after checkout, and delivered "
         "automatically by Shopify's Digital Downloads app."])
    pdf("audiobook.pdf", "The Audiobook", "Download instructions",
        ["Thank you for your order. This file stands in for the audiobook download "
         "instructions. It was added as an order bump in the cart."])
    print("Assets written to", IMG, "and", PDF)
