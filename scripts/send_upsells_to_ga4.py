"""Send accepted one-click upsells to GA4, so GA4 revenue matches Shopify.

Why: the Shopify pixel's purchase event fires on the first post-purchase page,
before the buyer accepts the upsell. The upsell is added to the order after
that, so the browser never reports it.

What it does: for each order that has an upsell line item, send one GA4
"purchase" event for the upsell items through the Measurement Protocol. The
event uses the order's ga_client_id and ga_session_id (saved by the Buy link),
so GA4 counts it for the same visitor and visit. Each order is sent once; the
sent order names are kept in dashboard/upsells_sent.json.

Environment variables
  GA4_MEASUREMENT_ID     e.g. G-J3431BEJ0N
  GA4_API_SECRET         GA4 > Data streams > Measurement Protocol API secrets
  SHOPIFY_STORE, SHOPIFY_CLIENT_ID, SHOPIFY_CLIENT_SECRET   as in fetch_metrics.py
  START_DATE             optional, YYYY-MM-DD (default: last 30 days)

Run:  python scripts/send_upsells_to_ga4.py
"""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

import requests

from fetch_metrics import ORDERS_QUERY, PAPERBACK, UPSELLS, date_range, shopify_token

ROOT = Path(__file__).resolve().parent.parent
SENT = ROOT / "dashboard" / "upsells_sent.json"
MP_URL = "https://www.google-analytics.com/mp/collect"
MAX_BACKDATE = dt.timedelta(hours=72)  # GA4 rejects older timestamps


def main() -> None:
    measurement_id = os.getenv("GA4_MEASUREMENT_ID")
    api_secret = os.getenv("GA4_API_SECRET")
    store = os.getenv("SHOPIFY_STORE")
    token = shopify_token(store) if store else None
    if not (measurement_id and api_secret and token):
        print("GA4 API secret or Shopify access missing. Nothing sent.")
        return

    start, end = date_range()
    r = requests.post(
        f"https://{store}/admin/api/2026-10/graphql.json",
        headers={"X-Shopify-Access-Token": token, "Content-Type": "application/json"},
        json={"query": ORDERS_QUERY, "variables": {"q": f"created_at:>={start} created_at:<={end}T23:59:59"}},
        timeout=30,
    )
    r.raise_for_status()
    orders = r.json()["data"]["orders"]["nodes"]

    sent = set(json.loads(SENT.read_text())) if SENT.exists() else set()
    now = dt.datetime.now(dt.timezone.utc)

    for o in orders:
        if o["name"] in sent:
            continue
        lines = o["lineItems"]["nodes"]
        extras = [li for li in lines if li["variant"] and li["variant"]["id"] in UPSELLS]
        if not extras or not any(li["variant"] and li["variant"]["id"] == PAPERBACK for li in lines):
            continue
        attrs = {a["key"]: a["value"] for a in o["customAttributes"]}
        client_id = attrs.get("ga_client_id")
        if not client_id:
            continue  # no landing-page visitor to join it to

        value = round(sum(float(li["originalTotalSet"]["shopMoney"]["amount"]) for li in extras), 2)
        params = {
            "transaction_id": f'{o["name"].lstrip("#")}-upsell',
            "value": value,
            "currency": o["currentTotalPriceSet"]["shopMoney"]["currencyCode"],
            "items": [{
                "item_id": li["variant"]["id"].rsplit("/", 1)[-1],
                "item_name": li["title"],
                "price": round(float(li["originalTotalSet"]["shopMoney"]["amount"]) / li["quantity"], 2),
                "quantity": li["quantity"],
            } for li in extras],
            "upsell": "post_purchase",
        }
        if attrs.get("ga_session_id"):
            params["session_id"] = attrs["ga_session_id"]
        body = {"client_id": client_id, "events": [{"name": "purchase", "params": params}]}

        created = dt.datetime.fromisoformat(o["createdAt"].replace("Z", "+00:00"))
        if now - created < MAX_BACKDATE:
            body["timestamp_micros"] = int(created.timestamp() * 1_000_000)

        resp = requests.post(MP_URL, params={"measurement_id": measurement_id, "api_secret": api_secret},
                             json=body, timeout=30)
        resp.raise_for_status()
        sent.add(o["name"])
        print(f'Sent {o["name"]} upsell: {value} {params["currency"]}')

    SENT.write_text(json.dumps(sorted(sent), indent=2) + "\n")


if __name__ == "__main__":
    main()
