# WasteBins.ca editable content

Use the [search catalogue](../../docs/lookup.html) to find a phrase, city, item, URL or asset. It works from disk, ignores case and accents, and can show saved text without starting the site. Its preview links use the local server on port 8787. The [site restoration guide](../../docs/RESTORE.md) explains how to edit and run the actual reconstruction. These extracted JSON, CSV and Markdown files are reusable content exports. Editing one does not automatically update the generated website.

## Locate a record

The archive covers **1,346 page paths** in 53 JSON files. There are 679 English and 667 French page records. Six article transcriptions are also available in [English Markdown](en/articles/) and [French Markdown](fr/articles/). Keep an unchanged master and copy the relevant files for editing.

The [page index](page-index.json) maps each public path to a file, zero-based position, language, type and counterpart if established. The [language worksheet](../../docs/language-pairs.csv) distinguishes direct evidence from three inferred article pairs. The `secondary_en` and `secondary_fr` columns assign 16 comparison aliases to their primary pairs. [Alias comparisons](../../docs/aliases.csv) show where metadata differs. Twelve English pages have no established French counterpart. A language switch to a directory or homepage does not establish a translation.

From the repository root, this Python example reads a city page and its translation, then prints the city selector prices and questions.

```python
import json
from pathlib import Path

base = Path('archive/content')
index = json.loads((base / 'page-index.json').read_bytes())

def read_page(path):
    slot = index[path]
    return json.loads((base / slot['file']).read_bytes())[slot['index']]

path = '/toronto/dumpster-rental'
for url in [path, index[path]['counterpart']]:
    page = read_page(url)
    print(page['url'], page['seo']['title'], page['rentalSelector'])
    for faq in page['faq']:
        print(faq['question'], faq['answer'])
```

### Record fields

- `copy` contains the page body in reading order, with heading, list and question markers. It includes tables, labels and the tracking example’s SVG text. Whitespace is normalized. Exact punctuation around adjacent inline elements and visual spacing can be checked in the raw HTML at `source`.
- `seo` holds all meta attributes, title, language, canonical and alternate URLs, headings and ordered JSON-LD blocks. When a block is a `shared` reference, resolve it through the `structuredData` dictionary in [shared.json](shared.json). Global services and organization information appear on every path.
- `components` maps the page’s shared blocks to entries in the `components` dictionary in [shared.json](shared.json). These cover the skip link, header, mobile menu, footer and sticky controls. Replace `{switch}` in those links with the page’s captured `switch` value to recover the original destination.
- `links`, `media`, `tables`, `controls`, `specifications`, `reviews` and `faq` give the corresponding structured lists. Check the shared components for navigation and footer entries. A review is an occurrence on a page. Repeated quotes and translations remain separate.
- `dynamic` supplies the links added to the English homepage and the empty English city size grids. `cards` groups each catalog item’s text, price, image, link and specifications. The city’s three-size `rentalSelector` and the five-card grid can disagree. The [pricing audit](../../docs/SEO-AEO.md) explains why those values stay separate.
- The English city `faq` list includes the four initially collapsed answers recovered from the JavaScript template and embedded city properties, plus the answer already in the response. The separate `seo` JSON-LD preserves search-engine wording. Neither is silently substituted for the other.

## Business records and related material

| Source | Contents |
| --- | --- |
| [Business identity](business.json) | Public organization details, three service lines and five depot codes. Confirm the telephone, hours, business address and public email before reuse. Delivery destinations for form submissions cannot be established from these values. |
| [Client data](client.json) | Original client chunk paths, 596 explicit language mappings, 60 bilingual city records with Markdown descriptions, 10 provinces, 4 price tiers, 5 default rental cards, 16 featured markets, quote options, postal-region map and purchase calculator values. |
| [Cities](cities.json) · [spreadsheet](../../docs/cities.csv) | Sixty city property objects resolved from public Next.js data, including depot, distance, tier, prices, common work, neighbourhoods, weather and local copy. All overlapping fields were matched to the public browser bundle. |
| [English products](en/products.json) · [French products](fr/products.json) | Seventeen detailed product pages per language, including 226 specification rows. Broader category pages, compactors and service information are in [English services](en/services.json) and [French services](fr/services.json). |
| [Product schema](../../docs/products.csv) · [product cards](../../docs/product-cards.csv) · [price mentions](../../docs/price-mentions.csv) | 64 schema entries with 27 SKU strings, 20 static cards and 300 generated card placements. The price file indexes 4,489 body lines containing a dollar sign. The line number is one-based in `copy`. Consult the card, schema and client exports for other prices. |
| [Province and size](../../docs/province-prices.csv) · [industry and city](../../docs/industries.csv) | 100 bilingual province-size page records and 960 local sector records, with dimensions, delivery, price, terms or size recommendations as applicable. Use the indexed JSON for the complete page copy. |
| [Article list](../../docs/articles.csv) · [topics](../../docs/topics.csv) | The six article authorship and date records, plus section headings and descriptions across 118 editorial, service, industry, company and directory pages. |
| [Questions](../../docs/questions.csv) · [reviews](../../docs/reviews.csv) | 5,332 structured answers compared with 5,314 disclosure controls, and 196 review placements. The comparison rows include both sources when the label matches. |
| [Services](../../docs/services.csv) · [page images](../../docs/page-images.csv) · [image sitemap](../../docs/image-sitemap.csv) | National and local structured service occurrences, page-level image usage and original image sitemap descriptions. |
| [Forms and controls](../../recovery/FORMS.md) · [query comparisons](../../docs/query-content.csv) | Public contract, synthetic interactions, calculator and tracking behaviour. The 388 query captures have the same extracted copy, controls and search metadata as their base pages. Preserve the original query for client defaults. |
| [Tracking lookup](en/tracking-lookup.json) · [sample](en/tracking-sample.json) | Two separate noindex pages. The sample is a public illustration. No order ID was submitted and no private tracking or customer records were requested. |

## Verification and re-extraction

The [original HTML](../../site/), [public response ledger](../responses.jsonl), [browser representations](../representations.jsonl), [route probes](../probes.jsonl) and [rendered DOM samples](../rendered/) are the sources. The extractor reads local data literals without executing downloaded code.

Run the independent text and metadata comparison with Python 3.9 or later. This command uses the standard library.

```sh
python3 tools/check_content.py
```

The second parser checks all 1,346 paths, shared component text, canonical and alternate links, all 28,324 meta tags, 8,971 headings, 4,116 JSON-LD blocks, 196,478 original anchor destinations, 1,313 image nodes, 11,480 form, label and control elements, 226 specification terms and 154 tables containing 1,016 rows. It strips whitespace and the transcription’s heading, list and question markers for text comparisons. It also checks the page index and language map against the directory tree.

The optional [extractor](../../tools/content.py) additionally requires lxml, tested with 6.2.1. It compares 120 city selectors with embedded prices and eight desktop and mobile rendered pages with client-generated city links or rental cards. Use a separate output directory to preserve edited files.

```sh
python3 -m venv ../wastebins-extract-env
../wastebins-extract-env/bin/python -m pip install lxml==6.2.1
../wastebins-extract-env/bin/python tools/content.py --check
../wastebins-extract-env/bin/python tools/content.py --out ../wastebins-content-copy
python3 tools/check_content.py ../wastebins-content-copy
```

The `--check` option regenerates and compares every generated file in memory. Omitting both options rewrites the generated inventories in the repository. Neither the standard-library check nor the standalone website needs lxml. See [audit results](../../docs/content-audit.json) for the measured totals.
