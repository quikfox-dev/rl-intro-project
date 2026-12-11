"""Build the Elementor template for the landing page hero.

Output: wordpress/elementor-landing-hero.json
Import it in WordPress under Templates > Saved Templates > Import, then insert
it into a page that uses the "Elementor Canvas" template.

Only the part above the fold is built, as the brief asks. Styling is kept
plain on purpose: one serif for the title, one sans-serif for text, two
buttons, the book cover.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "wordpress" / "elementor-landing-hero.json"
MODAL = (ROOT / "wordpress" / "signup-modal.html").read_text(encoding="utf-8")

# The live WordPress site and the media ID of the cover image there.
SITE = "https://returntoreal.page.gd"
COVER = {"url": f"{SITE}/wp-content/uploads/2026/12/hero-cover.png", "id": 7}
BUY_URL = (
    "https://rl-intro-project.myshopify.com/cart/58541535035735:1"
    "?attributes[landing_source]=wp_landing_hero"
    "&utm_source=wordpress&utm_medium=landing_page&utm_campaign=return_to_real"
)

INK = "#1C1C1E"
MUTED = "#55524D"
ACCENT = "#967044"
PAPER = "#FAF8F4"
SERIF = "Playfair Display"
SANS = "Inter"

_ids = iter(f"{n:07x}" for n in range(0xA11CE00, 0xA11CF00))


def px(size, unit="px"):
    return {"unit": unit, "size": size, "sizes": []}


def box(t, r, b, l, unit="px"):
    return {"unit": unit, "top": str(t), "right": str(r), "bottom": str(b), "left": str(l), "isLinked": False}


def type_(family, size, weight="400", lh=None, ls=None, transform=None, m_size=None):
    s = {
        "typography_typography": "custom",
        "typography_font_family": family,
        "typography_font_size": px(size),
        "typography_font_weight": weight,
    }
    if lh:
        s["typography_line_height"] = px(lh, "em")
    if ls is not None:
        s["typography_letter_spacing"] = px(ls)
    if transform:
        s["typography_text_transform"] = transform
    if m_size:
        s["typography_font_size_mobile"] = px(m_size)
    return s


def widget(kind, settings):
    return {"id": next(_ids), "elType": "widget", "widgetType": kind, "settings": settings, "elements": []}


def container(settings, children, inner=True):
    base = {"content_width": "full"}
    base.update(settings)
    return {"id": next(_ids), "elType": "container", "isInner": inner, "settings": base, "elements": children}


wordmark = widget("heading", {
    "title": "Ryan Levesque",
    "header_size": "div",
    "title_color": INK,
    **type_(SANS, 13, "600", ls=3.2, transform="uppercase"),
})

eyebrow = widget("heading", {
    "title": "The new book",
    "header_size": "p",
    "title_color": ACCENT,
    **type_(SANS, 13, "600", ls=2.6, transform="uppercase"),
    "_margin": box(0, 0, 18, 0),
})

title = widget("heading", {
    "title": "Return to Real",
    "header_size": "h1",
    "title_color": INK,
    **type_(SERIF, 84, "500", lh=1.0, ls=-1, m_size=52),
    "_margin": box(0, 0, 22, 0),
})

description = widget("text-editor", {
    "editor": (
        "<p>The new book from #1 national bestselling author Ryan Levesque. "
        "Get the paperback delivered free in the US, or start with the first chapter, on us.</p>"
    ),
    "text_color": MUTED,
    **type_(SANS, 19, "400", lh=1.6, m_size=17),
    "_margin": box(0, 0, 14, 0),
    "_element_width": "initial",
    "_element_custom_width": px(520),
    "_element_custom_width_mobile": px(100, "%"),
})

buttons_common = {
    **type_(SANS, 16, "600", ls=0.2),
    "text_padding": box(18, 30, 18, 30),
    "border_radius": box(8, 8, 8, 8),
    "align_mobile": "justify",
}

buy = widget("button", {
    "text": "Buy the Paperback  ·  $24.99",
    "link": {"url": BUY_URL, "is_external": "", "nofollow": "", "custom_attributes": ""},
    "button_css_id": "rl-buy-btn",
    "background_color": INK,
    "button_text_color": PAPER,
    "button_background_hover_color": "#000000",
    "hover_color": "#FFFFFF",
    **buttons_common,
})

signup = widget("button", {
    "text": "Read Chapter 1 Free",
    "link": {"url": "#signup", "is_external": "", "nofollow": "", "custom_attributes": ""},
    "button_css_id": "rl-signup-btn",
    "background_color": "rgba(0,0,0,0)",
    "button_text_color": INK,
    "button_background_hover_color": INK,
    "hover_color": PAPER,
    "border_border": "solid",
    "border_width": box(1.5, 1.5, 1.5, 1.5),
    "border_color": INK,
    **buttons_common,
})

button_row = container({
    "flex_direction": "row",
    "flex_direction_mobile": "column",
    "flex_gap": {"unit": "px", "size": 14, "column": "14", "row": "14"},
    "flex_align_items": "center",
    "flex_align_items_mobile": "stretch",
    "padding": box(14, 0, 0, 0),
}, [buy, signup])

reassurance = widget("text-editor", {
    "editor": "<p>Free US shipping &nbsp;·&nbsp; Secure checkout by Shopify</p>",
    "text_color": "#8A857D",
    **type_(SANS, 13, "400", lh=1.5),
    "_margin": box(18, 0, 0, 0),
})

text_col = container({
    "width": px(56, "%"),
    "width_mobile": px(100, "%"),
    "flex_direction": "column",
    "flex_justify_content": "center",
}, [eyebrow, title, description, button_row, reassurance])

cover = widget("image", {
    "image": COVER,
    "image_size": "full",
    "width": px(78, "%"),
    "width_mobile": px(62, "%"),
    "image_box_shadow_box_shadow_type": "yes",
    "image_box_shadow_box_shadow": {"horizontal": 0, "vertical": 30, "blur": 60, "spread": -12, "color": "rgba(28,28,30,0.28)"},
    "align": "center",
})

image_col = container({
    "width": px(44, "%"),
    "width_mobile": px(100, "%"),
    "flex_direction": "column",
    "flex_justify_content": "center",
    "flex_align_items": "center",
}, [cover])

hero_row = container({
    "content_width": "boxed",
    "boxed_width": px(1180),
    "flex_direction": "row",
    "flex_direction_mobile": "column",
    "flex_gap": {"unit": "px", "size": 64, "column": "64", "row": "40"},
    "flex_align_items": "center",
    "flex_grow": 1,
}, [text_col, image_col])

top_bar = container({
    "content_width": "boxed",
    "boxed_width": px(1180),
    "flex_direction": "row",
    "padding": box(28, 0, 0, 0),
}, [wordmark])

modal = widget("html", {"html": MODAL})

section = container({
    "content_width": "full",
    "flex_direction": "column",
    "min_height": px(100, "vh"),
    "min_height_mobile": px(0, "vh"),
    "padding": box(0, 40, 56, 40),
    "padding_mobile": box(0, 20, 40, 20),
    "flex_gap": {"unit": "px", "size": 48, "column": "48", "row": "48"},
    "background_background": "classic",
    "background_color": PAPER,
    "css_classes": "rl-hero",
}, [top_bar, hero_row, modal], inner=False)

template = {
    "content": [section],
    "page_settings": {"template": "elementor_canvas", "background_background": "classic", "background_color": PAPER},
    "version": "0.4",
    "title": "RL Landing Hero (above the fold)",
    "type": "page",
}

OUT.write_text(json.dumps(template, indent=2), encoding="utf-8")
print("Wrote", OUT)
