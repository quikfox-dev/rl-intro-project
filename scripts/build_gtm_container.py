"""Build the Google Tag Manager container for the landing page.

Output: gtm/GTM-NVQ9P6XB-import.json
Import it in GTM under Admin > Import container (choose "Merge", then
"Overwrite conflicting tags, triggers and variables"), then Submit.

What the container does on the WordPress landing page:
  * Google tag for GA4 (G-J3431BEJ0N) on every page
  * buy_click     when the Buy button is clicked
  * signup_click  when the Sign Up button is clicked
  * sign_up       when the CRM confirms the form was actually submitted
  * Passes the visitor's GA4 IDs to Shopify on the Buy link (see
    wordpress/gtm-buy-link-decorator.html)
  * Shows a Chapter 1 download button once the sign-up is confirmed (see
    wordpress/gtm-signup-download.html)
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "gtm" / "GTM-NVQ9P6XB-import.json"
DECORATOR = (ROOT / "wordpress" / "gtm-buy-link-decorator.html").read_text(encoding="utf-8")
SIGNUP_LISTENER = (ROOT / "wordpress" / "gtm-signup-listener.html").read_text(encoding="utf-8")
SIGNUP_DOWNLOAD = (ROOT / "wordpress" / "gtm-signup-download.html").read_text(encoding="utf-8")

MEASUREMENT_ID = "G-J3431BEJ0N"
ALL_PAGES = "2147479553"
INITIALIZATION = "2147479573"


def t(key, value):
    return {"type": "TEMPLATE", "key": key, "value": value}


def b(key, value):
    return {"type": "BOOLEAN", "key": key, "value": "true" if value else "false"}


def params_table(rows):
    return {
        "type": "LIST",
        "key": "eventSettingsTable",
        "list": [
            {"type": "MAP", "map": [t("parameter", k), t("parameterValue", v)]}
            for k, v in rows
        ],
    }


def equals(var, value):
    return {"type": "EQUALS", "parameter": [t("arg0", var), t("arg1", value)]}


def starts_with(var, value):
    return {"type": "STARTS_WITH", "parameter": [t("arg0", var), t("arg1", value)]}


triggers = [
    {
        "triggerId": "10",
        "name": "Click - any Buy button (ID starts with rl-buy-btn)",
        "type": "LINK_CLICK",
        "filter": [starts_with("{{Click ID}}", "rl-buy-btn")],
        "waitForTags": {"type": "BOOLEAN", "value": "true"},
        "checkValidation": {"type": "BOOLEAN", "value": "false"},
        "waitForTagsTimeout": {"type": "TEMPLATE", "value": "1500"},
    },
    {
        "triggerId": "11",
        "name": "Click - any Sign Up button (ID starts with rl-signup-btn)",
        "type": "LINK_CLICK",
        "filter": [starts_with("{{Click ID}}", "rl-signup-btn")],
        "waitForTags": {"type": "BOOLEAN", "value": "false"},
        "checkValidation": {"type": "BOOLEAN", "value": "false"},
    },
    {
        "triggerId": "12",
        "name": "Event - signup_submitted (CRM confirmed)",
        "type": "CUSTOM_EVENT",
        "customEventFilter": [equals("{{_event}}", "signup_submitted")],
    },
    {
        "triggerId": "13",
        "name": "DOM Ready - All pages",
        "type": "DOM_READY",
    },
]

variables = [
    {
        "variableId": "20",
        "name": "DLV - form_provider",
        "type": "v",
        "parameter": [t("name", "form_provider"), {"type": "INTEGER", "key": "dataLayerVersion", "value": "2"}],
    },
    {
        "variableId": "21",
        "name": "DLV - form_id",
        "type": "v",
        "parameter": [t("name", "form_id"), {"type": "INTEGER", "key": "dataLayerVersion", "value": "2"}],
    },
]

built_in = [{"type": k, "name": n} for k, n in [
    ("PAGE_URL", "Page URL"), ("PAGE_PATH", "Page Path"), ("EVENT", "Event"),
    ("CLICK_ELEMENT", "Click Element"), ("CLICK_ID", "Click ID"),
    ("CLICK_URL", "Click URL"), ("CLICK_TEXT", "Click Text"),
]]


def ga4_event(tag_id, name, event, trigger, rows):
    return {
        "tagId": tag_id,
        "name": name,
        "type": "gaawe",
        "parameter": [
            b("sendEcommerceData", False),
            t("eventName", event),
            t("measurementIdOverride", MEASUREMENT_ID),
            params_table(rows),
        ],
        "firingTriggerId": [trigger],
        "tagFiringOption": "ONCE_PER_EVENT",
    }


tags = [
    {
        "tagId": "1",
        "name": "Google tag - GA4 (G-J3431BEJ0N)",
        "type": "googtag",
        "parameter": [t("tagId", MEASUREMENT_ID)],
        "firingTriggerId": [INITIALIZATION],
        "tagFiringOption": "ONCE_PER_EVENT",
    },
    ga4_event("2", "GA4 event - buy_click", "buy_click", "10", [
        ("link_url", "{{Click URL}}"), ("link_text", "{{Click Text}}"), ("button_id", "{{Click ID}}"), ("funnel_step", "1_buy_click"),
    ]),
    ga4_event("3", "GA4 event - signup_click", "signup_click", "11", [
        ("link_text", "{{Click Text}}"), ("button_id", "{{Click ID}}"), ("funnel_step", "1_signup_click"),
    ]),
    ga4_event("4", "GA4 event - sign_up (form submitted)", "sign_up", "12", [
        ("method", "{{DLV - form_provider}}"), ("form_id", "{{DLV - form_id}}"), ("funnel_step", "2_sign_up"),
    ]),
    {
        "tagId": "5",
        "name": "Custom HTML - Buy link passes GA4 IDs to Shopify",
        "type": "html",
        "parameter": [t("html", DECORATOR), b("supportDocumentWrite", False)],
        "firingTriggerId": ["13"],
        "tagFiringOption": "ONCE_PER_LOAD",
    },
    {
        "tagId": "6",
        "name": "Custom HTML - Listen for CRM form submission",
        "type": "html",
        "parameter": [t("html", SIGNUP_LISTENER), b("supportDocumentWrite", False)],
        "firingTriggerId": [ALL_PAGES],
        "tagFiringOption": "ONCE_PER_LOAD",
    },
    {
        "tagId": "7",
        "name": "Custom HTML - Sign-up success shows Chapter 1 download",
        "type": "html",
        "parameter": [t("html", SIGNUP_DOWNLOAD), b("supportDocumentWrite", False)],
        "firingTriggerId": ["12"],
        "tagFiringOption": "ONCE_PER_LOAD",
    },
]

container = {
    "exportFormatVersion": 2,
    "exportTime": "2026-12-10 12:00:00",
    "containerVersion": {
        "name": "RL intro project - landing page funnel",
        "container": {"publicId": "GTM-NVQ9P6XB", "usageContext": ["WEB"]},
        "tag": tags,
        "trigger": triggers,
        "variable": variables,
        "builtInVariable": built_in,
    },
}

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(container, indent=2), encoding="utf-8")
print("Wrote", OUT)
