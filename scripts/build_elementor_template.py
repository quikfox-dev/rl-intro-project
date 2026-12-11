"""Build the Elementor template for the Return to Real landing page.

Output: wordpress/elementor-landing-hero.json
Import it in WordPress under Templates > Saved Templates > Import, then insert
it into a page that uses the "Elementor Canvas" template.

The brief asks for the above-the-fold section only ("plain is fine", a
designer takes it from here), so this is a single section: header, headline,
short description, a Buy button to Shopify, a Sign Up button that opens the
Kit opt-in form, and the cover. Nothing is invented: no reviews or claims.

Every Buy link has an ID that starts with "rl-buy-btn" and every Sign Up
link one that starts with "rl-signup-btn" (the hero buttons and the two header
links), so the GTM triggers count them all and GA4 records which one was
clicked (button_id). Each Buy link also carries its own landing_source, so
Shopify orders show where on the page the buyer clicked.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "wordpress" / "elementor-landing-hero.json"
MODAL = (ROOT / "wordpress" / "signup-modal.html").read_text(encoding="utf-8")

# The live WordPress site and the media ID of the cover image there.
SITE = "https://returntoreal.page.gd"
COVER = {"url": f"{SITE}/wp-content/uploads/2026/12/cover-green.png", "id": 30}


def buy_url(source):
    return (
        "https://rl-intro-project.myshopify.com/cart/58541535035735:1"
        f"?attributes[landing_source]={source}"
        "&utm_source=wordpress&utm_medium=landing_page&utm_campaign=return_to_real"
    )


BUY_URL = buy_url("wp_landing_hero")

INK = "#1C1C1E"
FOREST = "#2E4A3D"
FOREST_DARK = "#1F3329"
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


eyebrow = widget("heading", {
    "title": "The new book",
    "header_size": "p",
    "title_color": ACCENT,
    **type_(SANS, 12, "600", ls=2.8, transform="uppercase"),
    "_margin": box(0, 0, 20, 0),
    "_css_classes": "rl-eyebrow",
})

title = widget("heading", {
    "title": "Return to <em>Real</em>",
    "header_size": "h1",
    "title_color": INK,
    **type_(SERIF, 86, "400", lh=1.0, ls=-1, m_size=54),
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
    **type_(SANS, 15, "600", ls=0.6),
    "text_padding": box(19, 32, 19, 32),
    "border_radius": box(3, 3, 3, 3),
    "align_mobile": "justify",
}

buy = widget("button", {
    "text": "Buy the Paperback  ·  $24.99",
    "link": {"url": BUY_URL, "is_external": "", "nofollow": "", "custom_attributes": ""},
    "button_css_id": "rl-buy-btn",
    "background_color": FOREST,
    "button_text_color": PAPER,
    "button_background_hover_color": FOREST_DARK,
    "hover_color": "#FFFFFF",
    **buttons_common,
})

signup = widget("button", {
    "text": "Read Chapter 1 Free",
    "link": {"url": "#signup", "is_external": "", "nofollow": "", "custom_attributes": ""},
    "button_css_id": "rl-signup-btn",
    "background_color": "rgba(0,0,0,0)",
    "button_text_color": FOREST,
    "button_background_hover_color": FOREST,
    "hover_color": PAPER,
    "border_border": "solid",
    "border_width": box(1.5, 1.5, 1.5, 1.5),
    "border_color": FOREST,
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
    "editor": "<p>Free US shipping &nbsp;·&nbsp; Secure checkout by Shopify &nbsp;·&nbsp; Chapter 1 free, no card needed</p>",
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
    "width": px(88, "%"),
    "width_mobile": px(70, "%"),
    "align": "center",
})

image_col = container({
    "css_classes": "rl-cover-col",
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

# Header: monogram and wordmark on the left, two quiet links on the right.
# Both links are tracked like every other button (IDs start with rl-signup-btn
# and rl-buy-btn).
HEADER = """<style>
  .rl-header { position: relative; display: flex; align-items: center; justify-content: space-between; gap: 20px; width: 100%%;
    padding: 0 0 22px; border-bottom: 1px solid rgba(150,112,68,.30); box-shadow: 0 16px 24px -24px rgba(28,28,30,.45); }
  .rl-header::after { content: ""; position: absolute; left: 50%%; bottom: -4px; width: 7px; height: 7px; transform: translateX(-50%%) rotate(45deg);
    background: %(paper)s; border: 1px solid rgba(150,112,68,.55); }
  .rl-brand { display: inline-flex; align-items: center; gap: 14px; text-decoration: none; color: %(ink)s; }
  .rl-brand__mark { width: 40px; height: 40px; border: 1px solid %(accent)s; border-radius: 50%%; display: grid; place-items: center;
    font: italic 400 16px/1 "Playfair Display", Georgia, serif; color: %(accent)s; letter-spacing: .5px; }
  .rl-brand__name { font: 600 13px/1 Inter, system-ui, sans-serif; letter-spacing: .26em; text-transform: uppercase; }
  .rl-nav { display: flex; align-items: center; gap: 30px; }
  .rl-nav a { font: 500 14px/1 Inter, system-ui, sans-serif; color: %(ink)s; text-decoration: none; letter-spacing: .2px; }
  #rl-signup-btn-nav { background: linear-gradient(currentColor, currentColor) 0 100%% / 0 1px no-repeat; padding-bottom: 4px; transition: background-size .25s; }
  #rl-signup-btn-nav:hover { background-size: 100%% 1px; }
  .rl-nav a.rl-nav__buy { border: 1px solid %(forest)s; color: %(forest)s; padding: 12px 20px; border-radius: 3px; transition: background .2s, color .2s; }
  .rl-nav a.rl-nav__buy:hover { background: %(forest)s; color: %(paper)s; }
  @media (max-width: 767px) {
    .rl-header { padding-bottom: 16px; }
    #rl-signup-btn-nav { display: none; }
    .rl-brand { gap: 10px; }
    .rl-brand__mark { width: 34px; height: 34px; font-size: 14px; }
    .rl-brand__name { font-size: 11px; letter-spacing: .2em; }
    .rl-nav a.rl-nav__buy { padding: 10px 14px; font-size: 13px; }
  }
</style>
<header class="rl-header">
  <a class="rl-brand" href="/" aria-label="Ryan Levesque, home">
    <span class="rl-brand__mark" aria-hidden="true">RL</span><span class="rl-brand__name">Ryan Levesque</span>
  </a>
  <nav class="rl-nav" aria-label="Quick links">
    <a id="rl-signup-btn-nav" href="#signup">Read Chapter 1</a>
    <a id="rl-buy-btn-nav" class="rl-nav__buy" href="%(buy)s">Buy &middot; $24.99</a>
  </nav>
</header>""" % {"ink": INK, "accent": ACCENT, "forest": FOREST, "paper": PAPER, "buy": buy_url("wp_nav")}

top_bar = container({
    "content_width": "boxed",
    "boxed_width": px(1180),
    "flex_direction": "row",
    "padding": box(26, 0, 0, 0),
}, [widget("html", {"html": HEADER, "_element_width": "initial", "_element_custom_width": px(100, "%")})])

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


# Hero styles: italic accent, eyebrow rule, cover rings and shadow, the thin
# lines at the top and edges, and the phone layout.
STYLES_TEMPLATE = """<style>
  .rl-hero h1 em { font-style: italic; color: FOREST; }
  .rl-eyebrow .elementor-heading-title { display: inline-flex; align-items: center; gap: 14px; }
  .rl-eyebrow .elementor-heading-title::before { content: ""; width: 32px; height: 1px; background: ACCENT; }
  .rl-cover-col { position: relative; }
  .rl-cover-col::before, .rl-cover-col::after { content: ""; position: absolute; top: 50%; left: 50%; border-radius: 50%; pointer-events: none; }
  .rl-cover-col::before { width: min(500px, 96%); aspect-ratio: 1; transform: translate(-50%, -50%);
    background: radial-gradient(circle, rgba(220,230,219,.85) 0%, rgba(220,230,219,0) 68%); }
  .rl-cover-col::after { width: min(460px, 90%); aspect-ratio: 1; transform: translate(-50%, -50%);
    border: 1px solid rgba(201,164,106,.6); outline: 1px solid rgba(201,164,106,.28); outline-offset: 14px; }
  .rl-cover-col > * { position: relative; z-index: 1; }
  .rl-hero .elementor-widget-image img { filter: drop-shadow(0 34px 40px rgba(28,28,30,.20)) drop-shadow(0 6px 10px rgba(28,28,30,.10)); }
  .rl-hero { border-top: 4px solid FOREST; box-shadow: inset 0 1px 0 rgba(201,164,106,.9), inset 0 3px 0 rgba(201,164,106,0), inset 0 4px 0 rgba(201,164,106,.35); }
  .rl-hero { background: linear-gradient(90deg, rgba(0,0,0,0) calc(50% - 611px), rgba(150,112,68,.16) calc(50% - 611px), rgba(150,112,68,.16) calc(50% - 610px),
      rgba(0,0,0,0) calc(50% - 610px), rgba(0,0,0,0) calc(50% + 610px), rgba(150,112,68,.16) calc(50% + 610px), rgba(150,112,68,.16) calc(50% + 611px), rgba(0,0,0,0) calc(50% + 611px)),
    url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1440 200' preserveAspectRatio='none'%3E%3Cpath d='M0 120 C240 70 430 160 720 118 S1190 60 1440 104 L1440 200 L0 200Z' fill='%23E6EDE5'/%3E%3Cpath d='M0 160 C300 118 540 190 880 152 S1270 128 1440 150 L1440 200 L0 200Z' fill='%23DCE6DB'/%3E%3C/svg%3E") bottom center / 100% 170px no-repeat,
    radial-gradient(70% 80% at 78% 42%, #E8EFE6 0%, rgba(250,248,244,0) 62%), PAPER !important; }
  @media (max-width: 767px) {
    /* Phones: headline and buttons first, a smaller cover after them. */
    .rl-hero h1 { letter-spacing: -0.5px; }
    .rl-hero .elementor-widget-image img { max-width: 240px; }
    .rl-hero { background-size: auto, 100% 90px, auto, auto !important; }
    .rl-hero .elementor-button { width: 100%; min-width: 0; justify-content: center; padding: 17px 14px; white-space: nowrap; }
    .rl-cover-col::before { width: 320px; }
    .rl-cover-col::after { width: 290px; }
  }
</style>"""

STYLES = STYLES_TEMPLATE
for key, value in {"FOREST": FOREST, "PAPER": PAPER, "ACCENT": ACCENT}.items():
    STYLES = STYLES.replace(key, value)

section["elements"].append(widget("html", {"html": STYLES}))


template = {
    "content": [section],
    "page_settings": {"template": "elementor_canvas", "background_background": "classic", "background_color": PAPER},
    "version": "0.4",
    "title": "RL Landing Page (above the fold)",
    "type": "page",
}

OUT.write_text(json.dumps(template, indent=2), encoding="utf-8")
print("Wrote", OUT)
