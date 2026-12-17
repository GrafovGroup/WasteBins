# Controls, quote delivery and tracking

**The reconstruction is an offline preview.** Its contact and quote forms validate locally and display a preview message in the page language after valid input. No message, lead, order or tracking event goes to a server. The preview removes the French form action, cancels submit events, does not load the original application scripts and restricts form actions and connections through Content Security Policy. The loopback server rejects POST. Use synthetic test data only. Activating a phone, email or outbound reference link can still open another app or site.

The observations below come from the saved public HTML and the browser scripts it referenced. No live form was submitted and no submission or analytics endpoint was probed. The saved application code establishes the intended browser requests. It cannot establish which services ran, accepted payloads or delivered email.

## Client controls

| Control | Observed behavior and recovered implementation |
| --- | --- |
| Header | Six desktop dropdowns use hover or keyboard focus. At narrower widths, the drawer locks page scroll and focuses Close. Opening one group closes the previous group. Escape, Close, the backdrop and navigation dismiss the drawer. The captured stylesheet chooses the breakpoint at 1,350 px for English and 1,600 px for French. |
| Navigation | Full documents replace Next.js client transitions. The original URLs and quote parameters remain usable. Language links use recovered page pairs where possible. See the [language map](../docs/language-pairs.csv) for unmatched pages. |
| Quote and phone bar | On small screens, a fixed bar appears when the visitor cannot see a section containing a quote card or quote link. Quote routes omit it. |
| Scrolling and effects | The local script restores easing, reveal classes, parallax, the custom cursor, review stars and the English homepage's 16 generated city links. It respects reduced motion and scrolls to anchors inside the fixed content wrapper. |
| Questions | Standard HTML details sections are native. On 60 English city pages a separate five-item accordion starts with the first answer open. [ui.py](ui.py) restores the other four answers per city from the public CityFAQ templates and each city's embedded data. An open item can be closed. |
| Tracking form | [The lookup page](../site/track/index.html) contains one optional text field named `id`, with no input pattern or length limit. The original form declares a GET to `/track/sample` with the ID as a query parameter. No lookup was submitted to production. The preview shows a demo notice, discards any typed ID and opens only the local sample without a query. |
| Tracking example | [The sample](../site/track/sample/index.html) is an illustrative route with hard-coded delivery copy, ETA, a pulsing SVG map, activity feed and phone links. The link labelled Text uses a phone URI. No vehicle location feed, map provider, changing timer, SMS transport or private tracking access was observed. The reconstruction makes its otherwise inactive hamburger expose its four existing links. |
| Search and filters | No sitewide text search, account controls, cart, payment processing or separate catalogue filter appeared in the captured public controls. The [search inventory](../docs/lookup.html) is a recovery aid. |

The [local CSS](interface.css) adjusts layouts that clipped mobile text and controls. Changes include horizontally scrollable wide tables, wrapped long calls to action, a stacked comparison grid, two-column city facts, responsive city imagery and narrow-screen adjustments to footer, financing, guide cards, tracking and quote controls. Original styles and screenshots remain available for comparison.

### Prices, calculators and quote entry

* English and French homepages and 60 English city pages have a short interactive quote card. Rent defaults to 14 yards. Select 10, 14 or 20 yards and switch to Buy to see $5,900, $6,850 or $8,900. Switching back restores that page's original rent amounts. Continue targets `/quote` or `/fr/soumission` with `lane`, `size` and, for English cities, the lowercase encoded city name. French city cards contain static links.
* The same 60 English city pages also construct five full-size rental rows from the shared enhancement script. All use $349, $419, $519, $649 and $799 even when local cards and structured prices disagree. The reconstruction retains both price sources. Check them before publishing.
* [Buy a dumpster](../site/buy-dumpster/index.html) has two sliders and five purchase choices. The defaults are 12 hauls and $649 per haul, at 20 yards. Bounds are 1–52 hauls, $299–$1,200 in $10 steps from $299, so the last aligned value is $1,199. Purchase prices for 10, 14, 20, 30 and 40 yards are $5,900, $6,850, $8,900, $11,400 and $14,200. Annual cost is hauls times rental price. Break-even is the purchase price divided by monthly rental cost, rounded up. Five-year savings subtract the purchase price from five times the annual cost. Buying is recommended only below 24 months. The quote link carries that decision and the chosen size. The original nearby heading says 10 months, while the calculator starts at 14 months. Both are retained.
* [Rent versus buy](../site/rent-vs-buy-dumpster/index.html) takes four number inputs. HTML bounds are 1–365 rentals per year, $100–$5,000 per rental, 1–20 years and $1,000–$50,000 purchase cost. Defaults are 12, $649, 5 and $8,900. The result says BUY only when total rent exceeds purchase. A tie returns RENT. The break-even calculation uses the same monthly formula and displays 999 months for zero monthly cost. The client coerces blank fields to zero and does not enforce the bounds during arithmetic.
* Both calculators run entirely in the browser. They do not compute taxes, disposal surcharges, actual inventory, financing approval or contractual pricing. The financing examples are static.

## Four lead forms

Use [the English quote](../site/quote/index.html), [French quote](../site/fr/soumission/index.html), [English contact](../site/contact/index.html) and [French contact](../site/fr/nous-joindre/index.html) captures as source files. Inspect their code as text. Opening original HTML directly is unnecessary for previewing and may load third-party scripts.

| Page | Browser contract for POST to `/api/quote` | Fields in the request |
| --- | --- | --- |
| `/quote` | JSON using fetch, content type `application/json` | `attribution`, `name`, `email`, `phone`, `lane`, `material`, `size`, `address`, `city`, `province`, `postal_code`, `details`, `locale` = en, `page` = pathname |
| `/fr/soumission` | Native HTML POST, default `application/x-www-form-urlencoded` | `lane`, `redirect_to` = /fr/soumission, `locale` = fr, `page` = /fr/soumission, `name`, `address`, `city`, `province`, `postal_code`, `size`, `email`, `phone`, `details` |
| `/contact` and `/fr/nous-joindre` | JSON using fetch, content type `application/json` | `kind` = contact, `attribution`, `name`, `email`, `phone`, `message`, `locale` = en or fr, `page` = pathname |

**English quote.** The Rent or Buy toggle updates the title and three- or four-segment progress indicator. Despite the step label, the captured client sends one request with all details. The hidden `lane` accepts `rent` or `buy` and maps to `material` of Rental or Purchase. The hidden `size` is required by script and accepts strings `10`, `14`, `20`, `30`, `40` or `unsure`. A valid lane and size in the URL preselect those choices. The client ignores `city`, `use` and `product` query values, including values generated by internal links. It trims text fields and validates the following before sending.

* Name and city must be nonempty. Street address needs at least five characters and details at least ten.
* The province selector offers ON, BC, AB, QC, MB, SK, NS, NB, NL and PE. The postal input has a seven-character limit. The script uppercases it and accepts an optional space or hyphen. It formats accepted values with one space after character three. The original pattern is `^[ABCEGHJ-NPRSTVXY]\d[ABCEGHJ-NPRSTV-Z][ -]?\d[ABCEGHJ-NPRSTV-Z]\d$` case-insensitively. The first letter must correspond to the selected province. X and Y have territory mappings in the original validator but no matching choices in the UI.
* Email uses `^[^\s@]+@[^\s@]+\.[^\s@]+$`. Phone is optional and normalized as described below.

**French quote.** The form uses native required controls, an email field, a five-character minimum address, a ten-character minimum description, a seven-character maximum postal code and the same province and size choices. The lane is prechecked as Rent and there is no initial size. The public HTML and browser code leave the default radio choices in place even when the URL contains `lane` or `size`. The preview preserves this behavior. No comparable province/postal cross-check was visible in its client. A listener normalizes the optional phone before native submission. The server's redirect behavior is unknown.

**Both contact forms.** Client-side validation trims text, requires name, validates email with the English quote pattern, accepts an optional phone and requires a message of at least ten characters. The English quote and both contact forms use custom validation with disabled native form validation. They show inline errors and scroll to the first invalid field.

**Phone.** The client removes formatting. With a leading plus it accepts 8–15 digits, keeping the plus. A ten-digit number gains +1. Eleven digits starting with 1 gain a leading plus. Other nonempty values are rejected. A blank optional phone is sent as an empty string.

**Original response handling.** The JSON clients disable the button while sending. They check the HTTP success flag without parsing a response body. A 2xx response produces a success panel. Other statuses or fetch failure display an error and invite a retry or call. No actual success response or outbound email was verified. The offline preview deliberately avoids displaying an acceptance or delivery claim.

## Integration inventory

* The quote and contact code reads first-touch attribution from `lh_attr` in local storage or constructs it from the active landing path, query and external referrer. The JSON object includes `referrer`, `landing_page` and `utm`. Campaign keys include utm_source, utm_medium, utm_campaign, utm_term, utm_content, gclid, msclkid, fbclid and ref. The stored record may be replaced if a later page supplies previously missing campaign or referrer information.
* The bundled conversion tracker for site `wastebins` has a public hub URL override and a default destination of `https://uhnwi.ai/api/conv`. It batches JSON event records as plain text through fetch or sendBeacon. It defines page, entity, navigation, scroll, CTA, media, contact, form view, start, field error, submit attempt and acceptance events. It checks automation, opt-out, consent and browser privacy signals. Storage includes session and campaign identifiers and a shared `xp_vid` visitor identifier. Event definitions alone do not establish collected data or enabled features.
* `https://app.wtf.ca/hm.js?p=wastebins` is a heatmap and session replay loader. Its code supports project configuration, sampled click, pointer and scroll events, masked DOM snapshots and a lazy `hm-record.js` rrweb recorder. Observed POST or beacon paths under `/api/hm` are `/sessions/start`, `/events/batch`, `/rr/batch` and `/sessions/end`. Server-provided settings can override defaults. No live replay, active dashboard setting or masking outcome was verified.
* `https://app.wtf.ca/xp.js` with `data-site="wastebins"` implements visit and experiment tracking. Its code supports assignment, text, layout and style variants, conversions, winner application and session caching. Browser requests can target `/api/visit`, `/api/xp/assign` and `/api/xp/event`. Assignment data and historical experiments were unavailable. The baseline archive cannot represent every personalized state.
* The local private recovery package keeps the three external script responses separately. The reconstruction omits all three and the bundled telemetry. Browser scripts alone cannot restore stored sessions, results or experiment definitions. Retain those separately if needed. The public source includes a Google site verification meta tag. That tag does not grant account access.
* Tel and mailto links remain available. The public email address and phone number do not establish delivery inboxes, forwarding, provider credentials or dispatch routing. Municipal, recycling and privacy resources are external reference links and require connectivity if visited.

## Before restoring service

1. Recover original code, environment and backups if available. Export historical quotes and messages, accounts, routing rules, CRM and dispatch records, analytics history, experiments and provider configurations separately. Retain the domain, DNS, email hosting and mail records.
2. Confirm the intended recipients, language routing, sender domain, reply-to behavior and notification channels with the owner. Provide an authenticated outbound mail or CRM service, retry and failure handling, delivery logging and a tested fallback. Keep all provider secrets outside public files.
3. Implement a controlled replacement that validates every field server-side, accepts both encodings, restricts the return path, limits abuse and duplicates, and handles failures in both languages. Review consent, access, storage duration and deletion requirements before handling personal data or enabling analytics.
4. In a separate staging deployment, replace the preview submit handler and adjust the preview-only CSP for the chosen local endpoint. Test synthetic English and French contact and quote journeys, including the native French redirect. Confirm inbox or CRM delivery, replies and bounce handling end to end. Preserve the offline backup unchanged.
5. Re-enable only reviewed integrations. Verify any tracking consent, input masking and experiment behavior independently. Validate redirect rules, search configuration, phone routing and monitoring before switching traffic. Remove the preview server's noindex response header only for an approved public deployment.

## Evidence

The client sources for the reconstructed behavior include the [English quote](../site/_next/static/chunks/093b5fb9833b4321.js), [French phone field](../site/_next/static/chunks/2cbe6d65d37aad3d.js), [English contact](../site/_next/static/chunks/da3485e8eb747f63.js), [French contact](../site/_next/static/chunks/e2c3588ea2449e5d.js), [city FAQ and price selector](../site/_next/static/chunks/47db9d666095dee3.js), [purchase calculator](../site/_next/static/chunks/dccdce3486cd6294.js), [comparison calculator](../site/_next/static/chunks/3ca82d4535e37472.js), [menu](../site/_next/static/chunks/0d42f03a64ba9530.js), [sticky controls and conversion instrumentation](../site/_next/static/chunks/786ef08be5ff6291.js) and [motion script](../archive/queries/8cc6cc327fa556c72a405b3b.js).

Use [the loopback-only interaction test](../tools/interactions.py) for the reconstructed site, and [the independent disk comparison](../tools/compare_ui.py) for matching its interactive content against the captured app. The latter serves only archived local files to isolated Chrome contexts and performs no form submissions.

The [disk comparison log](../docs/ui-comparison.json) covers 66 routes and query examples. Both browser runs produced matching states for 372 quote choices, 16 city links, 300 accordion answers, 300 city rental rows, 15 break-even results, four rent-or-buy comparisons and two query presets. Third-party scripts and application fetches in the captured app were blocked. The rebuilt export requested none.

Run the following from the archive root in a Python environment with Playwright and Chrome. Use the actual build directory and preview port. Keep the unmodified captures out of the served folder.

```sh
python3 tools/compare_ui.py editable/dist
python3 tools/interactions.py http://127.0.0.1:8787
```
