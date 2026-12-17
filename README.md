# WasteBins.ca preservation and recovery

Captured on **December 16, 2026** in Toronto, with UTC timestamps in the manifests. This repository preserves **1,346 working page paths** and the tools to build an independent, editable site. There are 679 English and 667 French paths, representing 1,330 distinct bodies of page copy. The difference is 16 alternative comparison paths.

**Keep the old service until its private data and critical workflows have been recovered or replaced.** The public front end is reproducible. The repository does not contain the original project, database, mail routing, real quote delivery, tracking service or account histories. See [deletion readiness](docs/DELETION.md).

[Restore and edit](docs/RESTORE.md) · [Search the capture](docs/lookup.html) · [Visual gallery](recovery/reference/index.html) · [Verification](docs/VERIFICATION.md) · [SEO and migration](docs/SEO-AEO.md) · [Form contracts](recovery/FORMS.md)

## Start locally

Clone or download the repository and open a terminal in this folder. Use Python 3.9 or newer. No other packages, server accounts, front-end framework or online assets are needed to build or run it.

```sh
python3 tools/verify.py
python3 recovery/rebuild.py my-site
python3 my-site/project.py build
python3 recovery/check.py my-site/dist
python3 my-site/project.py serve
```

Visit [English](http://127.0.0.1:8787/), [French](http://127.0.0.1:8787/fr), [the Toronto page](http://127.0.0.1:8787/toronto/dumpster-rental) or [the quote preview](http://127.0.0.1:8787/quote). Stop with Ctrl+C. Open the local copies of the search catalogue and gallery in a browser for interactive controls. GitHub displays HTML source. Do not serve the raw site or archive. The original code can contact outside services.

Edit the generated project. Its own README explains the page body, metadata, settings, templates, assets, calculators and shared controls. The [reconstruction kit](recovery/) generates everything needed to take that folder offline. Local forms never deliver orders or messages. External links, email and telephone links remain user-activated.

## Find the evidence

| Collection | Contents |
| --- | --- |
| [Original HTML and site files](site/) | All 1,346 pages, 98 original WebP images, five icons and graphics, 20 fonts, original stylesheet and scripts, two sitemaps and two text discovery files |
| [Response manifest](archive/responses.jsonl) and [URL map](docs/url-map.csv) | Primary and www hosts, discovery sources, headers, query variants, observed redirects, retrieval times, missing paths and body digests |
| [Application data and image variants](archive/representations.jsonl) | 1,346 public component responses and 704 negotiated browser images, alongside the [default responsive responses](archive/variants/) |
| [Reusable content](archive/content/README.md) | 53 JSON files, six article Markdown files and structured CSV inventories. Start with [pages](docs/pages.csv), [products](docs/products.csv), [cities](docs/cities.csv), [FAQ](docs/questions.csv), [reviews](docs/reviews.csv) or [services](docs/services.csv) |
| [Language relationships](docs/language-pairs.csv) | 659 bilingual groups, 16 [secondary paths](docs/aliases.csv) and 12 English-only pages |
| [Media catalogue](docs/images.csv) and [font catalogue](docs/fonts.csv) | Image source associations, negotiated formats, encoded dimensions, widths, byte sizes, typefaces and checksums |
| [Visual reference](recovery/reference/README.md) | 260 screenshots, 194 [rendered DOM records](archive/rendered/), viewports, layout measurements, menus, quotes, calculators and interaction states |
| [Redirect and migration worksheet](docs/migration.csv) | Search-critical records, [broken links](docs/link-issues.csv), [external links](docs/external-links.csv) and language conflicts |
| [Evidence and repeatable tests](docs/VERIFICATION.md) | Three live reads for successful primary URLs, two reads for the rest, independent static and browser checks, plus [SHA-256 checksums](SHA256SUMS) |

The [page sitemap](site/sitemap.xml) has only 265 entries. A walk starting at both homes reaches 256 paths. Public client data, links, metadata and additional route checks yielded 1,090 paths that the walk missed. Keep these URLs during migration. An absent URL in this archive does not prove that a historical page never existed.

![English live desktop reference](recovery/reference/images/home-en-desktop.jpg)
