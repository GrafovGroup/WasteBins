# Capture ledger

All public requests used ordinary GETs. The archive contains delivered response bodies after HTTP transfer and content decoding. Their SHA-256 values apply to the saved bytes. TLS sessions, cookies, remote server files and network packet captures are outside the archive. Dates in the ledgers use UTC. December 17 just after 02:00 UTC was still December 16 in Toronto.

**Avoid opening raw pages as an executable website.** Read them as text. Only the separate [reconstructed project](../recovery/) is intended to run locally. No recrawl is necessary for restoration.

| Record | Meaning |
| --- | --- |
| [responses.jsonl](responses.jsonl) | 5,653 primary and www URLs with original path, safe response headers, MIME, request time, length, digest, status, resolved target and final URL. The saved Content-Encoding describes the transfer. Paths are relative to repository root. |
| [sources-apex.csv.gz](sources-apex.csv.gz) and [sources-www.csv.gz](sources-www.csv.gz) | Every distinct recorded combination of URL, referring source and discovery method. The two tables are grouped by target hostname. They use lossless gzip compression. For example, run `gzip -dc archive/sources-apex.csv.gz > apex.csv` at repository root to extract a working CSV. Details such as fragments and repeated anchor text remain in the page records. |
| [outbound.csv](outbound.csv) | Other references including schema vocabularies, the literal SearchAction template, third-party services, mail and telephone links. The public search example was read as /quote?q=toronto. The live UI did not expose sitewide search. |
| [site](../site/) | Successful apex responses without query strings, including original HTML under route/index.html. Collection did not rewrite these files. |
| [queries](queries/) and [variants](variants/) | Query-dependent HTML, versioned scripts and pictures, plus default responsive image bytes. Digest-based names separate ambiguous URLs. Use the manifest rather than inferring widths from filenames. |
| [observations](observations/) | www responses, both HTTP redirects, HTTPS redirects, probes and errors. The 200 directory holds www bodies with digest-derived filenames. See [host comparison](../docs/host-comparison.csv). |
| [representations.jsonl](representations.jsonl) | Explicit request headers, URLs and paths for 704 [browser WebP images](browser/) and 1,346 [public React component responses](flight/). The initial application stream is also present in every original HTML document. |
| [probes.jsonl](probes.jsonl) | 1,344 trailing-slash checks plus 600 client-generated city-by-size candidates. /fr/ is already in the main ledger. No tracking IDs were used. |
| [recheck.csv](recheck.csv), [third-read.csv](third-read.csv), [probe-check.csv](probe-check.csv) and [representations-recheck.jsonl](representations-recheck.jsonl) | Repeat reads. Changed component payloads have separate immutable bodies under [changes](changes/). No URL in these records relies on a fresh live fetch for validation. |
| [rendered](rendered/) | 194 live browser DOM snapshots. Use the [gallery index](../recovery/reference/index.json) and [browser observations](../recovery/reference/observations.json) for the corresponding viewports and routes. |
| [content](content/README.md) | Editable English and French extracts, segment indexes, original embedded datasets and business records. |

The read set came from the [robots directives](../site/robots.txt), [sitemap](../site/sitemap.xml), [image sitemap](../site/sitemap-images.xml), [llms.txt](../site/llms.txt), links, metadata, scripts, CSS, data tables, Chrome requests, navigation states, public search results and bounded alias checks. Directives excluded /api and /admin. There were no sign-ins, quote posts, real tracking queries or production changes. No further linked public website subdomains were identified beyond www. External sites were not recursively copied.

Supplementary inputs are [rendered and interactive choices](additional-urls.txt), [unlinked candidates](candidates.txt), [common paths](common-aliases.txt), [legacy names](legacy-paths.txt) and [comparison spellings](comparison-paths.txt). A 404 on a guessed candidate is not evidence of a broken public link. A few CSS and JavaScript substrings, such as the encoded filter reference %23n inside the inline grain SVG, generated negative probes. Use [link issues](../docs/link-issues.csv) for confirmed page references.

Capture tools are retained for inspection and future authorized runs. Work in a new directory for future snapshots. Rebuilding or verifying this one never needs production access. The third-party analytics libraries remain in the private recovery package only and are not used by the reconstruction.
