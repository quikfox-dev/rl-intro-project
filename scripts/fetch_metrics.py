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
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dashboard" / "data.js"

# Shopify, Kit and GA4 now and then answer with a short-lived 5xx or 429.
# Retry those a few times before treating the source as down.
HTTP = requests.Session()
HTTP.mount("https://", HTTPAdapter(max_retries=Retry(
    total=4, backoff_factor=3, status_forcelist=[429, 500, 502, 503, 504, 520, 522, 524],
    allowed_methods=None, raise_on_status=False)))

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

    # Upsells reach GA4 as their own purchase event (transaction ID ending in
    # "-upsell", see send_upsells_to_ga4.py). Their revenue counts, but they are
    # not extra orders, so take them out of the order and purchase-event counts.
    upsells = client.run_report(RunReportRequest(
        property=f"properties/{prop}",
        date_ranges=[DateRange(start_date=start, end_date=end)],
        dimensions=[Dimension(name="transactionId")],
        metrics=[Metric(name="eventCount")],
        dimension_filter=FilterExpression(filter=Filter(
            field_name="transactionId",
            string_filter=Filter.StringFilter(match_type=Filter.StringFilter.MatchType.ENDS_WITH, value="-upsell"),
        )),
    ))
    upsell_orders = len(upsells.rows)
    upsell_events = sum(int(r.metric_values[0].value) for r in upsells.rows)
    counts["purchase"]["events"] = max(0, counts["purchase"]["events"] - upsell_events)

    # Tracking health: the last day each event arrived, over the 14 days to END_DATE.
    by_day = client.run_report(RunReportRequest(
        property=f"properties/{prop}",
        date_ranges=[DateRange(
            start_date=(dt.date.fromisoformat(end) - dt.timedelta(days=13)).isoformat(),
            end_date=end,
        )],
        dimensions=[Dimension(name="eventName"), Dimension(name="date")],
        metrics=[Metric(name="eventCount")],
        dimension_filter=FilterExpression(filter=Filter(
            field_name="eventName",
            in_list_filter=Filter.InListFilter(values=FUNNEL_EVENTS),
        )),
    ))
    last_seen: dict[str, str] = {}
    for row in by_day.rows:
        name, day = row.dimension_values[0].value, row.dimension_values[1].value
        iso = f"{day[:4]}-{day[4:6]}-{day[6:]}"
        if int(row.metric_values[0].value) and iso > last_seen.get(name, ""):
            last_seen[name] = iso

    return {
        "connected": True,
        "events": counts,
        "purchase_revenue": float(rev[0].value) if rev else 0.0,
        "transactions": max(0, (int(rev[1].value) if rev else 0) - upsell_orders),
        "upsell_transactions": upsell_orders,
        "health": tracking_health(last_seen, end),
    }


# Each event and the step that leads to it.
UPSTREAM = {
    "buy_click": "page_view",
    "begin_checkout": "buy_click",
    "purchase": "begin_checkout",
    "signup_click": "page_view",
    "sign_up": "signup_click",
}


def tracking_health(last_seen: dict[str, str], end: str, grace_days: int = 3) -> list[dict]:
    """Flag an event that stopped arriving while the step before it still happens.

    "ok"      seen within the last few days
    "check"   the step before happened recently but this event did not:
              usually a broken tag, a renamed button or a changed form
    "quiet"   the step before did not happen either, so silence proves nothing
    """
    cutoff = (dt.date.fromisoformat(end) - dt.timedelta(days=grace_days)).isoformat()
    recent = lambda name: last_seen.get(name, "") > cutoff  # noqa: E731
    # GA4 processes the current day in pieces, so a step seen only today may
    # still be waiting for the next one. Judge the step before on settled days.
    settled = lambda name: cutoff < last_seen.get(name, "") < end  # noqa: E731
    out = []
    for name in FUNNEL_EVENTS:
        before = UPSTREAM.get(name)
        if recent(name):
            status = "ok"
        elif before and settled(before):
            status = "check"
        else:
            status = "quiet"
        out.append({"event": name, "last_seen": last_seen.get(name), "status": status})
    return out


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
    r = HTTP.post(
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

    r = HTTP.post(
        f"https://{store}/admin/api/2026-10/graphql.json",
        headers={"X-Shopify-Access-Token": token, "Content-Type": "application/json"},
        json={"query": ORDERS_QUERY, "variables": {"q": f"created_at:>={start} created_at:<={end}T23:59:59"}},
        timeout=30,
    )
    r.raise_for_status()
    body = r.json()
    if body.get("errors") or not body.get("data"):
        # e.g. a missing read_orders scope or protected customer data access
        raise RuntimeError("; ".join(e.get("message", "") for e in body.get("errors", [])) or "no data")
    orders = body["data"]["orders"]["nodes"]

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
        r = HTTP.get(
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


def plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def template_summary(data: dict) -> str:
    ga_on, shop, crm = data["ga4"].get("connected"), data["shopify"], data["crm"]
    ga = data["ga4"].get("events", {})
    def n(e): return ga.get(e, {}).get("events", 0)
    parts = []
    if ga_on:
        orders = shop["orders"] if shop.get("connected") else n("purchase")
        parts.append(f'{plural(n("buy_click"), "Buy click")} led to {plural(orders, "order")}.')
        signups = crm["signups_in_period"] if crm.get("connected") else n("sign_up")
        parts.append(f'{plural(n("signup_click"), "Sign Up click")} led to {plural(signups, "completed sign-up")}.')
        if shop.get("connected") and shop["orders"] != n("purchase"):
            parts.append(f'GA4 shows {plural(n("purchase"), "purchase")} and Shopify {plural(shop["orders"], "order")}; '
                         'GA4 can take up to a day to catch up.')
    else:
        if shop.get("connected"):
            parts.append(f'Shopify has {plural(shop["orders"], "order")} worth ${shop["revenue"]:.2f}.')
        if crm.get("connected"):
            parts.append(f'{plural(crm["signups_in_period"], "person")} signed up for Chapter 1.'.replace("persons", "people"))
        parts.append("GA4 is not connected yet, so clicks are not shown.")
    return " ".join(parts)


def safely(fetch, *args, **fallback) -> dict:
    """One broken source must not blank the whole dashboard."""
    try:
        return fetch(*args)
    except Exception as exc:  # noqa: BLE001 - reported on the dashboard instead
        print(f"{fetch.__name__} failed: {exc}")
        return {"connected": False, "error": type(exc).__name__, **fallback}


def main() -> None:
    start, end = date_range()
    data = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "period": {"start": start, "end": end},
        "ga4": safely(fetch_ga4, start, end),
        "shopify": safely(fetch_shopify, start, end),
        "crm": safely(fetch_crm, start, end, provider="Kit"),
    }
    if not any(data[k].get("connected") for k in ("ga4", "shopify", "crm")):
        # Nothing to show yet (no credentials). Keep the current page as it is.
        print("No source connected. Left", OUT, "unchanged.")
        return
    data["summary"] = safely(summarize, data)
    if "text" not in data["summary"]:
        data["summary"] = {"text": template_summary(data), "source": "template"}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("window.DASHBOARD_DATA = " + json.dumps(data, indent=2) + ";\n", encoding="utf-8")
    print("Wrote", OUT)


if __name__ == "__main__":
    main()
