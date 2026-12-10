/**
 * Shopify Customer Events > Custom pixel: "GA4 funnel (RL intro project)"
 *
 * Sends the Shopify half of the funnel to the same GA4 property as the
 * WordPress landing page:
 *   checkout_started   -> begin_checkout
 *   payment_info_submitted -> add_payment_info
 *   checkout_completed -> purchase
 *
 * Stitching the journey: the landing page adds the visitor's GA4 client ID
 * and session ID to the Buy link as cart attributes (see
 * wordpress/gtm-buy-link-decorator.html). This pixel reads them back from the
 * checkout and reuses them, so GA4 sees the Buy click and the purchase as the
 * same visitor and the same session instead of two strangers.
 *
 * Why a custom pixel instead of the Google & YouTube app: it keeps the whole
 * funnel in one GA4 property with the same event names, it needs no Merchant
 * Center setup, and every line is readable in this repo.
 */

const MEASUREMENT_ID = 'G-J3431BEJ0N';
const DEBUG = false; // true sends events to GA4 DebugView while testing

// Load gtag.js inside the pixel sandbox.
const tag = document.createElement('script');
tag.src = `https://www.googletagmanager.com/gtag/js?id=${MEASUREMENT_ID}`;
tag.async = true;
document.head.appendChild(tag);

window.dataLayer = window.dataLayer || [];
function gtag() { window.dataLayer.push(arguments); }
gtag('js', new Date());

const baseConfig = {
  send_page_view: false,
  cookie_flags: 'SameSite=None;Secure',
  ...(DEBUG ? { debug_mode: true } : {}),
};
gtag('config', MEASUREMENT_ID, baseConfig);

// Read a cart attribute that the landing page passed through the Buy link.
function attr(checkout, key) {
  const list = (checkout && checkout.attributes) || [];
  const hit = list.find((a) => a.key === key);
  return hit ? hit.value : undefined;
}

// Reuse the landing page visitor's IDs when we have them.
function stitch(checkout) {
  const clientId = attr(checkout, 'ga_client_id');
  const sessionId = attr(checkout, 'ga_session_id');
  if (!clientId) return;
  gtag('config', MEASUREMENT_ID, {
    ...baseConfig,
    client_id: clientId,
    ...(sessionId ? { session_id: sessionId } : {}),
  });
}

function items(checkout) {
  return (checkout.lineItems || []).map((li, i) => ({
    item_id: li.variant && li.variant.product ? li.variant.product.id : undefined,
    item_variant: li.variant ? li.variant.id : undefined,
    item_name: li.title,
    price: li.variant && li.variant.price ? Number(li.variant.price.amount) : undefined,
    quantity: li.quantity,
    index: i,
  }));
}

function money(m) {
  return m && m.amount !== undefined ? Number(m.amount) : undefined;
}

function source(checkout) {
  return attr(checkout, 'landing_source') || 'shopify_direct';
}

analytics.subscribe('checkout_started', (event) => {
  const c = event.data.checkout;
  stitch(c);
  gtag('event', 'begin_checkout', {
    currency: c.currencyCode,
    value: money(c.subtotalPrice),
    items: items(c),
    funnel_source: source(c),
  });
});

analytics.subscribe('payment_info_submitted', (event) => {
  const c = event.data.checkout;
  stitch(c);
  gtag('event', 'add_payment_info', {
    currency: c.currencyCode,
    value: money(c.subtotalPrice),
    items: items(c),
    funnel_source: source(c),
  });
});

analytics.subscribe('checkout_completed', (event) => {
  const c = event.data.checkout;
  stitch(c);
  gtag('event', 'purchase', {
    // The order ID, so a page refresh can't count the same order twice.
    transaction_id: c.order && c.order.id ? String(c.order.id) : c.token,
    currency: c.currencyCode,
    value: money(c.totalPrice),
    tax: money(c.totalTax),
    shipping: money(c.shippingLine && c.shippingLine.price),
    items: items(c),
    funnel_source: source(c),
  });
});
