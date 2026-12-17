# Wastebins.ca visual reference

[Open the gallery](index.html) directly from disk. Search by path, title or interaction in either language. Select **Pages** for the continuous page views, or **Interactions** for menus, form selections, calculators and expanded answers. Use **EN / FR** or **Desktop / Mobile** to compare corresponding examples. **Actual size** shows one image pixel per CSS pixel. Arrow keys move between entries. Each selection has its own fragment in the address bar.

Captured from the public website on December 16, 2026, from 9:05 to 9:17 p.m. Toronto time. The [image inventory](index.json) records UTC times on December 17, the original URLs and response statuses, browser versions, viewport and output dimensions, motion preferences, scroll offsets and state labels.

## Coverage

| Live examples | Desktop | Mobile | Total |
| --- | ---: | ---: | ---: |
| English page loads | 50 | 50 | 100 |
| French page loads | 47 | 47 | 94 |
| Interaction or motion examples | 32 | 34 | 66 |
| All images | 129 | 131 | **260** |

There are **99 distinct URLs**. The 194 base views cover 93 successful paths, two successful quote query strings and two intentional 404 examples, each at both widths. All 194 reach the bottom of the document. Six more full-length captures show purchase mode on each quote form and the two English calculators with adjusted values on mobile. The remaining 60 show a single viewport. These include two additional URLs, the [English /faq](images/about-faq-redirect-en-desktop.jpg) and [French /fr/faq](images/about-faq-redirect-fr-mobile.jpg) redirects. Chrome followed the original 308 responses to the FAQ section on each About page. This is a sample of page types. For the full route inventory use [the page list](../../docs/pages.csv).

* **Navigation and home.** Compare the [desktop home](images/home-en-desktop.jpg) and [French mobile home](images/home-fr-mobile.jpg). All six desktop dropdowns and mobile accordions appear in both languages. The [open French drawer](images/home-nav-fr-mobile.jpg), [cities on a phone](images/home-nav-cities-en-mobile.jpg), [rental submenu](images/home-nav-rental-en-desktop.jpg), [selected bin](images/home-size-fr-mobile.jpg), [purchase mode](images/home-buy-en-desktop.jpg), [expanded answer](images/home-faq-en-mobile.jpg) and [footer](images/home-footer-fr-mobile.jpg) show different controls.
* **Services and products.** Samples include national rental and purchase pages, 10- and 20-yard rental detail, roll-off and front-load sales, compactors, commercial rental, construction, four receptacle types and the comparison guides.
* **Local pages.** Toronto, Montréal and Vaughan demonstrate city layouts. The gallery includes expanded Toronto answers, two bylaw layouts, the city and province directories, Ontario’s rental overview and bin size pages, and an industry in both its [national](images/industry-en-desktop.jpg) and [city](images/local-industry-fr-mobile.jpg) forms. The Ontario overview is in English. The French province directory links to that English path.
* **Editorial and support.** All six guide topics, the guide index, a blog article and index, competitor comparison and index, About, privacy, terms, contact, quote, the [tracking ID form](images/tracking-lookup-en-mobile.jpg), a public [sample tracking page](images/tracking-demo-en-desktop.jpg) and errors are included. The tracking example is the site's built-in demonstration. No customer order was queried.
* **Quotes and calculations.** Compare [English purchase selection](images/quote-purchase-en-desktop.jpg), [French purchase selection](images/quote-purchase-fr-mobile.jpg), [contact field focus](images/contact-focus-en-mobile.jpg), [24 hauls at $809 using a 30-yard bin](images/purchase-calculator-en-desktop.jpg) and [two rentals per year over three years](images/rent-or-buy-calculator-en-desktop.jpg). The first calculator shows a $19,416 annual rental cost, an eight-month break-even and $85,680 saved by buying over five years. The second shows the converse case. These are observations of the original UI with synthetic inputs. No form was submitted.

### How to compare a rebuild

1. Start with the same window dimensions. Chrome 159 used **1,600 × 1,000** for desktop and **390 × 844** for mobile, with touch emulation on mobile, DPR 1, the Toronto time zone and Canadian English or French. The wide viewport shows the full navigation in both languages. The 390-pixel viewport examines the narrow drawer and stacked layouts.
2. Use the browser's reduced-motion preference for full-height comparisons. The original CSS puts the fixed scroll wrapper back in normal flow and exposes the elements normally revealed by scrolling. [English](images/home-motion-en-desktop.jpg) and [French](images/home-motion-fr-mobile.jpg) first-screen shots also show ordinary motion settings after the initial animation. The full-page files freeze one moment. Use the separate footer states for sticky controls after scrolling.
3. Allow fonts to settle and lazy images to decode. Compare the hero crop, heading wraps, quote and service cards, tables, FAQs and footer against the corresponding image. Chrome exported JPEG at quality 91. Use original assets for production.
4. Inspect [layout measurements](layout.json) for positions, dimensions, colours, typography, spacing, grid tracks and other computed styles. Keys match the filename stem of each base view. Positions are in CSS pixels. Repeated component selectors describe the first matching element. Hidden controls can have zero dimensions.
5. Compare source HTML to the corresponding [rendered DOM](../../archive/rendered/) file. These are browser serializations after hydration and before forcing image decode or interacting. The suffix `.html.txt` keeps active code inert when opened as text. State changes such as opened menus are separate images. [Browser observations](observations.json) record allowed requests, denied resources, rendered references and page exceptions by example. The rendered assets field also includes metadata links such as canonical and alternate URLs.

### Original behaviour and capture limits

* The capture allowed only same-site display requests using GET. It blocked third-party analytics, API requests, form delivery, service workers and speculative Next.js requests. Router prefetch traffic is excluded from the logs. Chrome attempted two analytics URLs on app.wtf.ca. Neither executed. The only HTTP failures were the four expected error renders. No uncaught page exceptions or image decode failures were recorded.
* The mobile calculator on [Rent versus buy](images/rent-or-buy-en-mobile.jpg) cuts off the result area to the right on the original site. Chrome's full-page bounds can extend beyond the real phone screen to include a normally hidden drawer. Where this happened the capture used a native browser clip to the **390-pixel viewport width** across the entire document height. The optional `chromeExtent` field preserves the initial width. It exceeds 390 on 13 mobile base pages and one calculator state, including city, guide, bylaw and receptacle pages. Check these pages at narrow widths after editing.
* There are **256 distinct JPEG digests**. At both widths the [French link with a 14-yard query](images/quote-preset-fr-desktop.jpg) produced the same pixels as the [default quote](images/quote-fr-desktop.jpg). The English link includes Toronto and 14-yard parameters and shows a different state. Both error routes display “Page not found” in English and produce identical images per device. Each observed URL retains its own file.

## Design and layout

The [stylesheet](../../site/_next/static/chunks/4230a120ccd57045.css) and [20 local WOFF2 files](../../site/_next/static/media/) are the design source. The stylesheet declares Inter at weights 400–800, Roboto Slab at 500–800 and Barlow Condensed at 700 and 800. Inter is used for the body and control labels. Roboto Slab is the heading face. Barlow Condensed has its own font variable and preload entries. The English homepage measurements below are rounded to the nearest pixel where appropriate.

| Component | Desktop at 1,600 px | Mobile at 390 px |
| --- | --- | --- |
| Fixed navy navigation | 74 px high, 140 px side padding | 73 px high, 40 px side padding, 44 px menu button |
| Wordmark | Inter 800, 22 px, 4 px orange underline | 17 px, 3 px underline |
| Hero | 1,000 px high, 120 px top and 80 px bottom padding | 1,265 px high, 104 px top and 56 px bottom padding |
| Main hero grid | 1,200 px inner width, 597 px copy, 60 px gap, 543 px card | 342 px wide, 24 px side padding, one column |
| Headline | Roboto Slab 700 at 72 px, line height 73.44 px | 36 px, line height 36.72 px |
| Introductory text | Inter 400 at 18 px, line height 27.9 px, 520 px wide | Same type, 342 px wide |
| Quote card | 543 × 417 px, 22 px padding | 342 × 432 px, 22 px padding |
| Quote action | 497 × 54 px, 6 px corners | 296 × 54 px, 6 px corners |
| Major section | 100 px top and bottom padding, h2 at 44 px | Same padding, h2 at 28 px |
| First rental row | 1,200 × 300 px with image beside text | 342 × 602 px with image above text |
| FAQ summary | Roboto Slab 700 at 19 px, 740 px wide | Same type, 342 px wide |
| English homepage footer | Five columns, 36 px gap, 420 px high | Two columns, 990 px high |

The French homepage shares the 60 px hero grid gap. Its heading is one line shorter at both widths and the mobile quote card grows to about 452 px. The French footer has 72 px top padding and 32 px bottom padding. The [English quote form](images/quote-en-mobile.jpg) and [French quote form](images/quote-fr-mobile.jpg) have different structures. Both use 574 px wide forms at desktop width. The mobile forms measure 296 and 276 px respectively.

The homepage uses the [construction bin photograph](../../site/images/hero/construction-bin-1800.webp) at cover scale, with a background position of 50% 55% and a 10% upward extension. A 95-degree gradient uses `#08121eed` at 0%, `#0f2740c7` at 48% and `#0f27406b` at 100%. Hero headings scale with `clamp(36px,5.4vw,72px)` and −0.02 em tracking. The eyebrow uses Inter 700 at 11 px with 1.32 px tracking. Corners use a 6 px default radius. The quote card shadow is `0 22px 48px #08121e73`.

| CSS colour tokens | Values |
| --- | --- |
| `--ink`, `--primary`, `--primary-dk`, `--primary-dkr` | `#0b1b2c`, `#0f2740`, `#081625`, `#04101c` |
| `--accent`, `--accent-hi` | `#f46a1f`, `#a03808` |
| `--paper`, `--paper-alt`, `--line`, `--mute` | `#f5f2ec`, `#eae5db`, `#d6cfc2`, `#5a6470` |
| `--ok`, `--warn` | `#1f8a5b`, `#c2410c` |

### Responsive rules

| Width | Behaviour in the stylesheet |
| --- | --- |
| Below 1,600 px | French header switches to the drawer |
| Below 1,350 px | English header switches to the drawer |
| At most 900 px | Hero, reviews and steps stack. Standard container side padding drops to 24 px. Cities and several sale grids use two columns. |
| At most 820 px | Split hero becomes one column with a 32 px gap |
| At most 760 px | Product rows stack. Header phone and quote actions hide. Floating action bar can appear at the bottom. The strip uses two columns. |
| At most 640 px | Wordmark shrinks and footer bottom row stacks |
| At most 560 px | Quote size grid uses two columns |

The industry/city hero introduces two tracks from 760 px. Utility breakpoints at 40, 48, 64, 80 and 96 rem also exist. The custom cursor is suppressed on coarse pointers, hoverless devices and reduced-motion displays.

## Offline checks

Run `python3 tools/visual.py --check` from the archive root to validate gallery membership, JPEG dimensions, DOM records, layout coverage and the embedded index without external packages. The archive’s SHA-256 manifest verifies individual file bytes. The original review also decoded all 260 JPEGs and exercised the gallery search, language and device controls, zoom, navigation and mobile drawer from disk with no network requests.

The gallery needs no live site. `python3 tools/visual.py --index` can regenerate the local HTML from the published inventory and [template](../../tools/visual-template.html). The separate `--live` command in [the capture script](../../tools/visual.py) requires an accessible authorized site, Chrome and Playwright. The capture used Playwright 1.60.0. Keep the original evidence intact if making a later comparison.

### Repeating the image comparison offline

Start the reconstructed site's preview. From the archive root, with the preview on port 8787, run this command in an environment with Chrome, Playwright and Pillow. The preservation run used Pillow 11.3.0.

```sh
python3 tools/visual_compare.py --base http://127.0.0.1:8787 --out .work/visual-comparison
```

The [comparison script](../../tools/visual_compare.py) opens the 190 successful base views in fresh Chrome contexts. It permits GET requests to that loopback origin only. The two error URLs and the interaction states, including FAQ redirects, are outside this pixel test. Use `--save .work/visual-shots` for local comparison JPEGs. The original run is recorded in the [CSV](../../docs/visual-comparison.csv) and [JSON report](../../docs/visual-comparison.json).

Read the measurements together. **Height delta** is reconstructed height minus original height. **Mean channel error** averages absolute differences from 0 to 255 in the common top-left image area. **Percent over 10** counts pixels where any channel changes by more than 10, plus unmatched areas, as a percentage of the union. The script does no alignment. A one-line wrap can shift the whole footer and increase this number considerably. The JSON lists component box differences exceeding one CSS pixel as signed offsets and compares selected computed styles independently.

If height changes or at least 1% of pixels exceed the 10-point threshold, the script repeats the local measurement with the reconstruction's supplemental stylesheet disabled in the disposable tab. The `withoutInterface` fields isolate how much difference remains after removing those layout adjustments. On the tracking page, the script also measures the effect of the visible offline demonstration notice separately. These controls leave the primary comparison and exported files unchanged.

**Measured results.** All 190 successful views loaded without request, decoding or browser errors. All 3,218 sampled components had a counterpart. The document dimensions matched on all 95 desktop views and 84 of 95 phone views. The median share of pixels over the 10-point threshold was 0.0101%. Of 190 comparisons, 178 had less than 1% of pixels over the threshold. No successful page screenshot matched byte for byte.

The remaining 12 views comprise ten mobile layouts and both tracking form views. The mobile changes involve the purchase calculator, English and French receptacle indexes, rent versus buy tool, three English city pages, two French bylaw pages and a French competitor comparison. Narrow-screen adjustments let content wrap or stack. The tracking form explicitly says the preview cannot perform live lookups. In the separate controls without those adjustments and the tracking notice, all 12 matched the original height and each had fewer than 0.038% of pixels over the 10-point threshold.

Run the [supplementary route check](../../tools/visual_routes.py) against the same local preview for the [error and redirect report](../../docs/visual-routes.json).

```sh
python3 tools/visual_routes.py --base http://127.0.0.1:8787 --out .work/visual-routes.json
```

Both widths returned 404 and the original English error heading for each language path. Both FAQ links returned 308, landed on the right language and left the FAQ heading visible. In reduced motion, the preview adds 90 px of anchor clearance below the fixed header. This shifts the FAQ landing position by 90 px compared with the original.
