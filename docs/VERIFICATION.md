# Preservation verification

The acceptance target was a fresh reconstruction without the original host. Tests distinguish public HTML and file recovery, offline behavior and unverified production services. See [the decision](DELETION.md) and [restore guide](RESTORE.md).

## Live comparisons

[Read ledger](../archive/README.md) · [URL inventory](url-map.csv) · [Host parity](host-comparison.csv) · [File inventory](files.csv)

| Set | Result |
| --- | --- |
| 5,653 standard HTTP observations | All second reads reproduced status, redirect location and SHA-256. The first reads used Requests. The second client used HTTPX with HTTP/2 enabled. |
| 1,944 additional observations | Reversed the HTTP clients. All 1,344 slash redirects and 600 generated city-size 404s matched on repeat. /fr/ is accounted for in the standard ledger. |
| 2,604 successful primary URLs | curl independently matched each digest and status. All 2,604 www equivalents also returned 200 with identical bytes. Hostnames are counted separately in HTTP ledgers, once in site totals. |
| 704 responsive URL negotiations | Default requests returned 698 JPEGs and six WebP bodies. Requests advertising browser image formats returned 704 WebPs. All browser representations matched the second read byte for byte. The browser WebP is used offline, preserving transparency. |
| 1,346 app navigation payloads | Both copies saved. Each React component response changed only in two element keys. Within each response those keys share the same 21-character random prefix and differ in their v and m suffixes. After comparing key shape, count, relationship and suffixes, the verifier removes only those prefixes. All other bytes matched. |
| Three external script bodies | Saved as inert text privately and re-read with matching digests. Omitted from GitHub and never executed by the independent site. |

There are 9,647 first observations in the public inventory, including negotiated representations. There are 5,208 standard 200 responses, 403 standard 404s, 40 HTTPS redirect responses and two HTTP to HTTPS redirects. The probe set and alternate representations are counted separately. A 404 on a candidate route is not a lost page. The [search audit](SEO-AEO.md) singles out 12 genuine link targets that returned 404.

The [asset audit](asset-audit.json) decoded 1,516 image responses including query copies and both negotiated formats, opened the 20 WOFF2 fonts and loaded the table data, checked both hostnames and verified all 260 reference JPEGs. The 98 original WebP files and five other graphics are separate from the browser sizes.

## Rebuild evidence

* The [static comparison](static-check.json) verifies the 1,346 route paths against original captures. It checks server-rendered text after normalizing whitespace and separating the additional hidden accordions, 37,641 title/metadata/link tags, 4,116 parsed JSON-LD blocks, all form controls, the original image attributes, 11,697 responsive references, 69 CSS references, 1,351 fragment checks and 832 matching non-JavaScript assets and discovery files. The local browser code is checked against its editable source.
* The content exporter was rerun in check mode. All 81 generated outputs reproduced. A separate standard-library HTML parser verified 8,073 text sections, 196,478 anchors with URLs, 1,313 image elements, 28,324 meta tags, 8,971 headings, 4,116 structured data blocks, 11,480 form, label and control tags, 226 specifications and 1,016 table rows.
* [HTTP route checks](routes-verified.json) exercise 4,196 local GETs. They include 1,846 successes, 986 expected error responses, 1,363 permanent 308 redirects and one 307. The preview intentionally returns the original 404 for /index.html while serving / from the generated index file. The original /fr/produits chain remains two hops.
* [Browser checks](browser.json) cover all 1,346 pages plus 388 query variations at both 1600 × 1000 and 390 × 844. Chrome used fresh profiles with a loopback-only proxy setup, blocked DNS for remote hosts, request interception, disabled workers and uncached loads. Each page forced lazy images to decode and awaited fonts. The test checked JavaScript, console errors, HTTP failures, off-machine calls, dimensions, content overflow, switch destinations, internal navigation and fragments. All 3,468 cases passed. During rapid navigation 35 tab-icon loads were canceled by Chrome. The report retains the cancellations and the successful repeat visits. No missing asset or off-machine runtime request remained.
* [Interaction tests](interactions.json) cover 18 desktop and 19 mobile groups using synthetic input. They include normal-motion scrolling and footer access, reduced motion, language switching, navigation, menus, forms, tracking demo, disclosures, price toggles and both calculators. A [separate client comparison](ui-comparison.json) replayed captured first-party scripts against isolated disk responses. It matched 1,009 states across 66 routes or query cases, including 300 city answers, 300 generated size cards and 372 quote settings. No production requests were required.
* The [visual comparison](visual-comparison.csv) measures all 190 successful base images against live references, across 3,218 common components. It found no missing selectors, decode, script or console errors. All 95 desktop heights and 84 of 95 mobile heights matched. Median pixel differences above a 10/255 channel threshold were 0.010095%. In 178 pairs fewer than 1% of pixels crossed that threshold. Ten narrow-screen repairs and the tracking preview notice in both widths explain the 12 larger differences. Diagnostic reruns with the relevant change disabled recovered the original height. [Four 404 and four FAQ cases](visual-routes.json) also passed. The FAQ target now sits below the fixed header. See [design notes](../recovery/reference/README.md).
* The static export contains 2,183 files. The full [export checksums](export-sha256.txt) cover path and byte identity. The final handoff report outside the published tree identifies the exact Git commit and private ZIP digest tested after packaging.

## Intentional changes

There is no Next.js server, router, image optimizer or third-party analytics client in the preview. It uses conventional HTML documents at the same paths, local CSS and WebP sizes and an independent interface script. The raw site and application streams are unchanged. Canonicals, Open Graph URLs, schema identifiers, sitemaps and verification metadata still identify production. These are preserved metadata, not fetch dependencies. The visible English Fredericton page’s HTML and Open Graph locale are corrected locally.

The builder changes 236 href occurrences including broken two-yard and province links, language switches, short comparison aliases and article pairs. It gives destinations to 792 formerly inert footer anchors. The other 123 labels lack confirmed targets. The restaurant specifications link to the two-yard commercial sales detail, and missing province translations link to the French province index. These are preview fallbacks and require owner review before any redirect decision. Inferred translation links are documented in the [pair map](language-pairs.csv). The preview also restores missing skip targets, guards mobile layouts, and supplies local-only control behavior. See [forms and differences](../recovery/FORMS.md).

## Reproduce checks

From an unmodified checkout run the following. The last command expects a second terminal with the preview running as described in [RESTORE.md](RESTORE.md).

```sh
python3 tools/verify.py
python3 tools/visual.py --check
python3 tools/check_content.py
python3 recovery/rebuild.py scratch-site
python3 scratch-site/project.py build
python3 recovery/check.py scratch-site/dist
python3 tools/test_routes.py http://127.0.0.1:8787
```

The build and checks above use the standard library. For optional deep comparisons, use the [audit dependencies](../tools/requirements-audit.txt) in an isolated environment with Google Chrome installed. From the repository root with the pristine preview running, write temporary reports outside the preserved tree.

```sh
python3 tools/content.py --check
python3 tools/browser.py http://127.0.0.1:8787 scratch-site/dist scratch-browser.json --workers 8
python3 tools/interactions.py http://127.0.0.1:8787
python3 tools/visual_compare.py --base http://127.0.0.1:8787 --out scratch-visual
```

No live verification script is needed for restoration. Capture and refresh tools are for separate future snapshots and require network access. Never run them on top of the master copy.
