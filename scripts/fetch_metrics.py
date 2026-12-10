"""Pull the funnel numbers from GA4, Shopify and the CRM into one data file.

Output: dashboard/data.js  (window.DASHBOARD_DATA = {...})
The dashboard page reads that file, so it also opens straight from disk.

Each source is optional. A missing credential skips that source and the
dashboard shows "not connected" for it, instead of failing the whole run.

Environment variables
  GA4_PROPERTY_ID            e.g. 568658019
  GA4_CREDENTIALS_JSON       local runs only: service-account JSON (Viewer on GA4)
                             In GitHub Actions, GA4 access is keyless (Workload
                             Identity Federation), so this stays unset there.
  SHOPIFY_STORE              e.g. rl-intro-project.myshopify.com
  SHOPIFY_CLIENT_ID          Dev Dashboard app "RL funnel dashboard (read-only)"
  SHOPIFY_CLIENT_SECRET      ... exchanged for a 24-hour token on every run
  SHOPIFY_ADMIN_TOKEN        alternative: a ready-made Admin API token
  KIT_API_KEY                Kit (ConvertKit) v4 API key
  KIT_FORM_ID                the sign-up form, e.g. 10313409
  ANTHROPIC_API_KEY          optional: writes the plain-English summary
  START_DATE / END_DATE      optional, YYYY-MM-DD (default: last 30 days)

Run locally:   python scripts/fetch_metrics.py
In GitHub:     .github/workflows/refresh-dashboard.yml runs it daily.
"""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dashboard" / "data.js"

FUNNEL_EVENTS = ["page_view", "buy_click", "begin_checkout", "purchase", "signup_click", "sign_up"]
PAPERBACK = "gid://shopify/ProductVariant/58541535035735"
UPSELLS = {
    "gid://shopify/ProductVariant/58541571113303": "Workbook (one-click upsell)",
    "gid://shopify/ProductVariant/58541596180823": "Audiobook (downsell)",
}


def date_range() -> tuple[str, str]:
    end = os.getenv("END_DATE") or dt.date.today().isoformat()
    start = os.getenv("START_DATE") or (dt.date.fromisoformat(end) - dt.timedelta(days=30)).isoformat()
    return start, end


# ---------------------------------------------------------------- GA4

def fetch_ga4(start: str, end: str) -> dict:
    prop = os.getenv("GA4_PROPERTY_ID")
    creds_json = os.getenv("GA4_CREDENTIALS_JSON")
    has_adc = bool(os.getenv("GOOGLE_APPLICATION_CREDENTIALS"))
    if not prop or not (creds_json or has_adc):
        return {"connected": False}

    from google.analytics.data_v1beta import BetaAnalyticsDataClient
    from google.analytics.data_v1beta.types import (
        DateRange, Dimension, Filter, FilterExpression, Metric, RunReportRequest,
    )

    if creds_json:
        # Local runs: a service-account key file's contents.
        from google.oauth2 import service_account
        creds = service_account.Credentials.from_service_account_info(json.loads(creds_json))
        client = BetaAnalyticsDataClient(credentials=creds)
    else:
        # GitHub Actions: keyless Workload Identity Federation, set up by
        # google-github-actions/auth (see scripts/setup_gcp_wif.sh).
        client = BetaAnalyticsDataClient()

    events = client.run_report(RunReportRequest(
        property=f"properties/{prop}",
        date_ranges=[DateRange(start_date=start, end_date=end)],
        dimensions=[Dimension(name="eventName")],
        metrics=[Metric(name="eventCount"), Metric(name="totalUsers")],
        dimension_filter=FilterExpression(filter=Filter(
            field_name="eventName",
            in_list_filter=Filter.InListFilter(values=FUNNEL_EVENTS),
        )),
    ))
    counts = {name: {"events": 0, "users": 0} for name in FUNNEL_EVENTS}
    for row in events.rows:
        counts[row.dimension_values[0].value] = {
            "events": int(row.metric_values[0].value),
            "users": int(row.metric_values[1].value),
        }

    revenue = client.run_report(RunReportRequest(
        property=f"properties/{prop}",
        date_ranges=[DateRange(start_date=start, end_date=end)],
        metrics=[Metric(name="purchaseRevenue"), Metric(name="transactions")],
    ))
    rev = revenue.rows[0].metric_values if revenue.rows else None
    return {
        "connected": True,
        "events": counts,
        "purchase_revenue": float(rev[0].value) if rev else 0.0,
        "transactions": int(rev[1].value) if rev else 0,
    }


# ---------------------------------------------------------------- Shopify

ORDERS_QUERY = """
query Orders($q: String!) {
  orders(first: 100, query: $q, sortKey: CREATED_AT, reverse: true) {
    nodes {
      name
      createdAt
      test
      currentTotalPriceSet { shopMoney { amount currencyCode } }
      customAttributes { key value }
      lineItems(first: 20) {
        nodes { title quantity variant { id } originalTotalSet { shopMoney { amount } } }
      }
    }
  }
}
"""


def shopify_token(store: str) -> str | None:
    """A Dev Dashboard app exchanges its client credentials for a 24-hour token."""
    if os.getenv("SHOPIFY_ADMIN_TOKEN"):
        return os.getenv("SHOPIFY_ADMIN_TOKEN")
    cid, secret = os.getenv("SHOPIFY_CLIENT_ID"), os.getenv("SHOPIFY_CLIENT_SECRET")
    if not (cid and secret):
        return None
    r = requests.post(
        f"https://{store}/admin/oauth/access_token",
        data={"grant_type": "client_credentials", "client_id": cid, "client_secret": secret},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()["access_token"]


def fetch_shopify(start: str, end: str) -> dict:
    store = os.getenv("SHOPIFY_STORE")
    token = shopify_token(store) if store else None
    if not (store and token):
        return {"connected": False}

    r = requests.post(
        f"https://{store}/admin/api/2026-10/graphql.json",
        headers={"X-Shopify-Access-Token": token, "Content-Type": "application/json"},
        json={"query": ORDERS_QUERY, "variables": {"q": f"created_at:>={start} created_at:<={end}T23:59:59"}},
        timeout=30,
    )
    r.raise_for_status()
    orders = r.json()["data"]["orders"]["nodes"]

    out, revenue, upsell_orders, upsell_revenue = [], 0.0, 0, 0.0
    for o in orders:
        total = float(o["currentTotalPriceSet"]["shopMoney"]["amount"])
        revenue += total
        lines = o["lineItems"]["nodes"]
        extras = [li for li in lines if li["variant"] and li["variant"]["id"] in UPSELLS]
        if extras and any(li["variant"] and li["variant"]["id"] == PAPERBACK for li in lines):
            upsell_orders += 1
            upsell_revenue += sum(float(li["originalTotalSet"]["shopMoney"]["amount"]) for li in extras)
        attrs = {a["key"]: a["value"] for a in o["customAttributes"]}
        out.append({
            "name": o["name"],
            "created_at": o["createdAt"],
            "test": o["test"],
            "total": total,
            "items": [f'{li["quantity"]} x {li["title"]}' for li in lines],
            "source": attrs.get("landing_source", "direct"),
            "ga_stitched": "ga_client_id" in attrs,
        })

    return {
        "connected": True,
        "orders": len(orders),
        "revenue": round(revenue, 2),
        "upsell_orders": upsell_orders,
        "upsell_revenue": round(upsell_revenue, 2),
        "recent": out[:10],
    }


# ---------------------------------------------------------------- CRM (Kit)

def fetch_crm(start: str, end: str) -> dict:
    key = os.getenv("KIT_API_KEY")
    form_id = os.getenv("KIT_FORM_ID")
    if not (key and form_id):
        return {"connected": False, "provider": "Kit"}

    def subscribers(**params) -> dict:
        r = requests.get(
            f"https://api.kit.com/v4/forms/{form_id}/subscribers",
            headers={"X-Kit-Api-Key": key, "Accept": "application/json"},
            params={"status": "all", "include_total_count": "true", **params},
            timeout=30,
        )
        r.raise_for_status()
        return r.json()

    everyone = subscribers(per_page=10)
    # Kit's "added_before" is exclusive, so ask for the day after END_DATE.
    day_after = (dt.date.fromisoformat(end) + dt.timedelta(days=1)).isoformat()
    in_period = subscribers(per_page=1000, added_after=start, added_before=day_after)

    by_source: dict[str, int] = {}
    for s in in_period["subscribers"]:
        source = ((s.get("referrer_utm_parameters") or {}).get("source")) or "direct"
        by_source[source] = by_source.get(source, 0) + 1

    def total(body: dict) -> int:
        return body.get("pagination", {}).get("total_count", len(body["subscribers"]))

    return {
        "connected": True,
        "provider": "Kit",
        "contacts": total(everyone),
        "signups_in_period": total(in_period),
        "by_utm_source": by_source,
        # First names only: the dashboard is shared, so no emails leave the CRM.
        "recent": [
            {"first_name": s.get("first_name") or "", "created_at": s.get("added_at") or s.get("created_at")}
            for s in everyone["subscribers"]
        ],
    }


# ---------------------------------------------------------------- Summary

def summarize(data: dict) -> dict:
    """Ask Claude for three plain sentences. Falls back to a template."""
    if not os.getenv("ANTHROPIC_API_KEY"):
        return {"text": template_summary(data), "source": "template"}

    import anthropic

    client = anthropic.Anthropic()
    prompt = (
        "You write the one-paragraph summary at the top of a weekly funnel dashboard for a book "
        "launch. The reader is an operations lead who does not use Google Analytics. Write at most "
        "three short sentences in plain words: what happened, the one number that matters most, and "
        "anything that looks broken (for example GA4 and Shopify disagreeing). Use only the numbers "
        "in the data. No headings, no bullet points.\n\nData:\n" + json.dumps(data, indent=2)
    )
    response = client.beta.messages.create(
        model="claude-opus-5",
        max_tokens=2000,
        output_config={"effort": "low"},
        betas=["server-side-fallback-2026-07-01"],
        extra_body={"fallbacks": "default"},
        messages=[{"role": "user", "content": prompt}],
    )
    if response.stop_reason == "refusal":
        return {"text": template_summary(data), "source": "template"}
    text = "".join(b.text for b in response.content if b.type == "text").strip()
    return {"text": text, "source": response.model}


def template_summary(data: dict) -> str:
    ga = data["ga4"].get("events", {})
    def n(e): return ga.get(e, {}).get("events", 0)
    shop = data["shopify"]
    parts = [
        f'{n("buy_click")} Buy clicks led to {shop.get("orders", n("purchase"))} orders.',
        f'{n("signup_click")} Sign Up clicks led to {n("sign_up")} completed sign-ups.',
    ]
    if shop.get("connected") and data["ga4"].get("connected") and shop["orders"] != n("purchase"):
        parts.append(f'GA4 recorded {n("purchase")} purchases but Shopify has {shop["orders"]} orders, so check the pixel.')
    return " ".join(parts)


def main() -> None:
    start, end = date_range()
    data = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "period": {"start": start, "end": end},
        "ga4": fetch_ga4(start, end),
        "shopify": fetch_shopify(start, end),
        "crm": fetch_crm(start, end),
    }
    data["summary"] = summarize(data)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("window.DASHBOARD_DATA = " + json.dumps(data, indent=2) + ";\n", encoding="utf-8")
    print("Wrote", OUT)


if __name__ == "__main__":
    main()
