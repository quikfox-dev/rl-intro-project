# Handover: Return to Real funnel

Hello, team!

Here's the handover for the intro project. Everything from the brief is live,
and before sending this over I ran the whole flow end to end myself - from the
landing page, through the sign-up and checkout, all the way to the upsell - so
you should be able to click through it exactly as a visitor would.

## Links

- Landing page: https://returntoreal.page.gd/
- Shopify store: https://rl-intro-project.myshopify.com (password `returntoreal` - Shopify asks for it only once)
- Dashboard: https://quikfox-dev.github.io/rl-intro-project/
- GitHub: https://github.com/quikfox-dev/rl-intro-project

If you'd like to try a purchase yourself - the store runs Shopify's test
gateway, so no real payment is taken. Use card number `1`, any future expiry
date (e.g. 12/30) and any 3-digit security code, then accept or decline the
workbook offer on the next page.

## Screenshots

**Shopify test order.** This is order #1004, paid with the test gateway - the
paperback plus the workbook from the one-click upsell. On the right you can
also see the visitor's GA4 IDs and which button they came from
(`landing_source`), which is what ties the order back to the landing page.

![Shopify test order](screenshots/shopify-test-order-1004.jpg)

**CRM sign-up.** My test sign-ups, all saved as confirmed contacts in Kit.

![Kit contacts](screenshots/kit-contacts.jpg)

**GA4 events.** Everything lands in one property, from the landing page all
the way through checkout: `page_view`, `signup_click`, `sign_up`, `buy_click`,
`begin_checkout`, `add_payment_info` and `purchase`.

![GA4 events](screenshots/ga4-events-1.jpg)

![GA4 events, continued](screenshots/ga4-events-2.jpg)

## The landing page

As the brief asked, I kept it above the fold and fairly plain, so your
designer can take it from here. That said, I couldn't resist a few CRO touches:

- One headline, one line of copy and two buttons. Buy is the solid one, and
  the free chapter is outlined - for people who aren't quite ready to pay yet.
- The price is right on the button, and the small line underneath takes care
  of the usual doubts - free US shipping, secure Shopify checkout and no card
  needed for the chapter.
- Buy skips the cart and goes straight to checkout, which saves a step.
- On a phone the headline and both buttons fit on the very first screen, and
  the cover simply moves underneath.

![Landing page on desktop](screenshots/landing-desktop.jpg)

![Landing page on phones](screenshots/landing-mobile.jpg)

## Tools and why

| Tool | Why |
|---|---|
| Elementor (free) | It's what you asked for. |
| Shopify dev store | Free, and it comes with the test payment gateway. |
| Kaching Upsell | Free on dev stores and it uses Shopify's own post-purchase page. |
| Kit | Made for authors and creators - the free plan already has forms, tags and sequences, and it keeps each subscriber's UTM source. |
| Google Tag Manager | I can change the tracking without touching WordPress. |
| GA4 | Asked for in the brief - one property covers both sites. |
| GitHub Actions and Pages | Refreshes the dashboard every morning, for free and without a server. |

It's mostly ready-made tools, really. I only wrote code where nothing off the
shelf did the job:

- **Sign-up pop-up.** Elementor's popup builder and form widget are Pro only.
- **GTM tags.** One passes the visitor's GA4 IDs over to Shopify, so the
  purchase lands in the same visit instead of looking like a brand-new visitor.
  One counts a sign-up only once Kit actually confirms it, because clicks on
  Submit tend to overcount. And one shows a Chapter 1 download button right
  after the sign-up.
- **Shopify pixel.** Sends the checkout steps and the purchase to the same GA4
  property, with the same naming.
- **Upsell sync.** More on this one below.
- **Dashboard script.** Pulls GA4, Shopify and Kit into one page and points out
  whenever they don't agree.

## AI use and time

Most of my time went into the setup itself - the GA4 property and key events,
the GTM triggers, the Shopify pixel and upsell, and the Kit form. I went
through each of them in the admin screens before it went live, and I ran all
the test sign-ups and test orders myself. I used Claude Code to write the code
(the GTM tags, the pixel, the dashboard and the upsell sync) and to take care
of the repetitive clicking in those screens.

| Part | Time |
|---|---|
| Accounts and setup | 15 min |
| Landing page | 30 min |
| Shopify store, upsell and test order | 30 min |
| CRM and sign-up pop-up | 20 min |
| GA4, GTM and the Shopify pixel | 40 min |
| Dashboard | 30 min |
| Testing and this note | 15 min |
| **Total** | **3 h** |

## One-click upsell without Shopify Plus

On a non-Plus store I'd do it with a post-purchase app - here I went with
Kaching Upsell, although AfterSell, ReConvert and Zipify OCU work the same way.
These apps use Shopify's post-purchase page, which every plan has. It comes up
right after payment, just before the thank-you page, the buyer clicks once and
Shopify charges the same card again, no card details needed. That's exactly how
the workbook offer in this store works.

Two things I always keep in mind with it - the payment method has to support
post-purchase charges (Shopify Payments and PayPal Express do), and only one
post-purchase app can run at a time. Plus only becomes necessary if you want to
change the checkout page itself, for example an order bump before payment.

## Getting the upsell revenue into GA4

This is the part I'm actually most happy with, because it's so easy to miss.
Shopify fires the purchase event as soon as the buyer pays - before they even
see the upsell. So GA4 only ever hears about the $24.99 paperback, and the $17
workbook stays invisible. In fact, every post-purchase upsell under-reports
this way.

To fix it, I added a small job (`scripts/send_upsells_to_ga4.py`) that runs
every morning together with the dashboard refresh. It looks for Shopify orders
with an accepted upsell and sends just the upsell to GA4 through the
Measurement Protocol. It uses the GA4 visitor ID saved on the order, so the
revenue lands on the same person and visit rather than on a new user. Each
order is sent only once - the transaction ID is the order number plus
`-upsell`, e.g. `1004-upsell`.

It runs daily simply because that needs no server. If you'd like it in real
time, the same logic moves over to a Shopify webhook or Shopify Flow.

## How the dashboard is built - frontend plus a scheduled job

A backend that reads Shopify, Kit and GA4 live whenever someone opens the
dashboard would be a perfectly good way to do this. For this project, though,
I deliberately kept it frontend only: the dashboard is a static page, and a
scheduled job collects the numbers from all three platforms and hands them to
it. My reasons:

- **The keys stay private without a server.** Reading Shopify orders, Kit
  subscribers and GA4 reports needs secret keys, and a static page can't hold
  them safely. The job keeps them in GitHub's encrypted secrets, and the page
  only ever sees the finished numbers.
- **Nothing to host or maintain.** No server, no database, no hosting bill. The
  job runs on GitHub Actions and the page is served by GitHub Pages, both free.
- **GA4 isn't live anyway.** Its reports take up to a day to settle, so reading
  them on every page load would mostly fetch the same half-processed numbers.
- **Fast and sturdy.** The page loads instantly and keeps working even if
  Shopify or Kit has a hiccup at that moment.

The job runs every day at 13:00 EET (06:00 ET), and it can be run any time from
the repo's Actions tab. If you'd like fresher numbers, it's one line to make it
hourly. And if you'd rather have it live on load, I'd add a small backend (for
example a serverless function) that holds the keys and caches the results for
a few minutes - the dashboard page itself wouldn't need to change much.

## What didn't work

- AfterSell wants a paid plan even on a dev store, so I went with Kaching
  instead.
- Kit holds email sending on new accounts until they approve them. So rather
  than leave people waiting, the pop-up gives Chapter 1 as a download straight
  away, and the email will follow once Kit approves the account.

## Next steps

What I'd do next if this were going live:

1. Add a consent app that covers checkout before any EU traffic, and switch the
   Shopify pixel back to "consent required".
2. Set up a Kit welcome sequence - Chapter 1 first, then the paperback offer.
3. Tag Kit subscribers by UTM source, so each campaign shows its own sign-ups.
4. Import `sign_up` and `purchase` into the ad platforms.
5. Have the dashboard email me whenever a tracking step goes quiet.

Happy to walk you through any of it on the call!

Cheers,
Victor
