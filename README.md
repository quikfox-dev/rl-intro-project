# Return to Real · funnel demo

A small, working version of a book-launch funnel, built for the RL & Associates
paid intro project:

**WordPress landing page → Shopify checkout → one-click upsell → CRM sign-up →
GA4 tracking from click to purchase → a one-page dashboard.**

| Piece | Where it lives |
|---|---|
| Landing page (above the fold, Elementor) | https://returntoreal.page.gd/ |
| Shopify dev store | https://rl-intro-project.myshopify.com (storefront password: `returntoreal`) |
| Dashboard | GitHub Pages for this repo (see the handover note) |
| GA4 property | `G-J3431BEJ0N` |
| Google Tag Manager | `GTM-NVQ9P6XB` |
| CRM | Kit, formerly ConvertKit (free plan), form "RL - Chapter 1 sign-up" (ID 10313409) |

The handover note is in [`docs/handover.md`](docs/handover.md).

## How the pieces connect

```
WordPress page (Elementor + GTM4WP)
 ├─ "Buy the Paperback"  ──► GTM: buy_click ──► Shopify cart permalink
 │                           + visitor's GA4 IDs passed as cart attributes
 │        Shopify checkout (test gateway)
 │         ├─ custom pixel: begin_checkout, add_payment_info, purchase
 │         └─ Kaching: one-click workbook offer, audiobook if declined
 └─ "Read Chapter 1 Free" ─► GTM: signup_click ─► pop-up form ─► Kit form
                             Kit confirms the subscriber ─► GTM: sign_up
GA4 + Shopify + Kit APIs ─► scripts/fetch_metrics.py ─► dashboard/ (daily)
```

## What each file is

| File | What it is |
|---|---|
| `wordpress/elementor-landing-hero.json` | Elementor template for the landing page, above the fold only as the brief asks: header, headline, description, Buy and Sign Up buttons, cover and the sign-up pop-up (import under Templates). Built by `scripts/build_elementor_template.py`. |
| `wordpress/signup-modal.html` | The sign-up pop-up: a native `<dialog>` in an Elementor HTML widget. Elementor Free has no popup builder. |
| `wordpress/gtm-buy-link-decorator.html` | GTM tag: adds the visitor's GA4 client and session IDs to the Buy link, so the purchase joins the same GA4 visit. |
| `wordpress/gtm-signup-listener.html` | GTM tag: waits for Kit to confirm the new subscriber, then pushes `signup_submitted`. |
| `wordpress/gtm-signup-download.html` | GTM tag: shows a Chapter 1 download button once the sign-up is confirmed. |
| `gtm/GTM-NVQ9P6XB-import.json` | Importable GTM container (all tags, triggers and variables). Built by `scripts/build_gtm_container.py`. |
| `shopify/custom-pixel-ga4.js` | Shopify Customer Events custom pixel: `begin_checkout`, `add_payment_info`, `purchase` into the same GA4 property. |
| `dashboard/index.html` | One-page dashboard: the four headline numbers, both funnels, GA4 checked against Shopify and Kit, the upsell, a tracking health check and sign-ups by source. Reads `dashboard/data.js`. |
| `dashboard/data.js` | The numbers, written by `scripts/fetch_metrics.py`. |
| `scripts/fetch_metrics.py` | Pulls GA4, Shopify and Kit numbers, checks they agree, and writes an optional plain-English summary with the Claude API. |
| `scripts/send_upsells_to_ga4.py` | Sends each accepted one-click upsell to GA4 (Measurement Protocol) under the same visitor, so GA4 revenue matches Shopify. Runs in the daily job. |
| `scripts/setup_gcp_wif.sh` | One-time Google Cloud setup so GitHub Actions reads GA4 with no key file (Workload Identity Federation). |
| `.github/workflows/refresh-dashboard.yml` | Runs the fetch every morning and redeploys the dashboard to GitHub Pages. |
| `scripts/setup_wordpress.php` | Rebuilds the landing page on any WordPress with one command: `wp eval-file scripts/setup_wordpress.php`. Imports the cover and PDF, builds the page from the Elementor template, makes it the homepage and connects GTM. |
| `scripts/make_site_images.py` | Draws the landing page pictures: the green book cover and the paperback-and-workbook shot. |
| `scripts/make_assets.py` | Generates the placeholder covers and PDFs in `assets/`. |

## Mostly ready-made tools

Most of the work is configuration in existing tools: Elementor, GTM4WP,
Google Tag Manager, GA4, Shopify, Kaching Upsell, Shopify Digital Products
and Kit. Custom code is limited to four small pieces, each because no
ready-made option did the job:

- **The sign-up pop-up**, because Elementor's Popup builder and Form widget are Pro-only.
- **Two GTM tags**, to link the Buy click to the purchase and to count only confirmed sign-ups.
- **The Shopify pixel**, to keep both halves of the funnel in one GA4 property with matching event names.
- **The dashboard and its fetch script**, to show GA4 next to Shopify and the CRM, so a gap is visible.

## Run locally

```bash
pip install -r requirements.txt
python scripts/fetch_metrics.py      # needs the env vars listed at the top of the script
python -m http.server 8000 -d dashboard
```

All artwork and PDFs are placeholders made for this demo. No content was copied
from ryanlevesque.net.
