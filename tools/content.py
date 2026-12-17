#!/usr/bin/env python3
"""Rebuild or byte-check the editable bilingual inventory. Reads only captured files."""
import argparse
import csv
from collections import Counter, defaultdict, deque
import hashlib
from functools import lru_cache
import json
from pathlib import Path
import re
import sys
from urllib.parse import parse_qs, urlsplit, urljoin, unquote
import xml.etree.ElementTree as ET

from lxml import html

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from recovery.ui import city_faq

ORIGIN = "https://wastebins.ca"
BOOK = "archive/content/"
BLOG = {
    "/blog/how-to-choose-dumpster-size-canada": "/fr/blogue/comment-choisir-taille-conteneur",
    "/blog/rent-vs-buy-dumpster-contractor-math": "/fr/blogue/louer-ou-acheter-conteneur-entrepreneur",
    "/blog/construction-debris-disposal-canada-rules": "/fr/blogue/disposition-debris-construction-quebec",
}
BLOCK = set(
    "address article aside blockquote br button caption dd details div dl dt fieldset figcaption figure footer form h1 h2 h3 h4 h5 h6 header hr label li main nav ol option p pre section summary table tbody td text th thead tr ul".split()
)
MARK = dict(
    h1="# ",
    h2="## ",
    h3="### ",
    h4="#### ",
    h5="##### ",
    h6="###### ",
    li="- ",
    summary="Q. ",
    dt="• ",
    dd="  ",
)
HEAD = "//h1|//h2|//h3|//h4|//h5|//h6"
ROUTES = re.compile(
    r"/(?:fr/)?([^/]+)/(dumpster-rental|location-conteneur-a-dechets|\d+-yard-dumpster-rental|location-conteneur-\d+-verges)$"
)
SIMPLE = re.compile(r"(?:[a-z]+://)?(?:www\.)?wastebins\.ca(?=$|/)")


def concise(s):
    return " ".join(s.split())


def label(n):
    return concise(n.text_content())


def lines(node):
    """Flatten the authored text in order. Keep inline punctuation, section boundaries and headings."""
    seq = []

    def visit(n):
        if isinstance(n.tag, str):
            if n.tag in BLOCK:
                seq.extend(["\n", MARK.get(n.tag, "")])
            if n.tag == "a" and n.getprevious() is not None and n.getprevious().tag == "a":
                seq.append(" ")
            if n.text:
                seq.append(n.text)
            for child in n:
                visit(child)
                if child.tail:
                    seq.append(child.tail)
            if n.tag in BLOCK:
                seq.append("\n")

    visit(node)
    return "\n".join(v for v in map(concise, "".join(seq).splitlines()) if v)


def route(u):
    if not u:
        return ""
    return SIMPLE.sub("", u, 1) or "/"


def jstr(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


def digest(x):
    return hashlib.sha256(x.encode()).hexdigest()


def grab(seq):
    return seq[0] if seq else ""


def language(path):
    return "fr" if path == "/fr" or path.startswith("/fr/") else "en"


def js_list(s):
    """Convert data literals only. Quoted values stay intact. Unsupported expressions must fail."""
    token = re.compile(
        r""""(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|![01]|(?:[A-Za-z_$][\w$]*|\d+)(?=\s*:)|,\s*(?=[}\]])"""
    )

    def fix(m):
        v = m[0]
        if v[0] == '"':
            return v
        if v[0] == "'":
            return json.dumps(v[1:-1].replace("\\'", "'"))
        if v in ("!0", "!1"):
            return "true" if v == "!0" else "false"
        if v[0] == ",":
            return ""
        return json.dumps(v)

    return json.loads(token.sub(fix, s))


@lru_cache(maxsize=None)
def intrinsic(url):
    """Read the sizes of the PNG and WebP images used by the social cards."""
    if not url.startswith(ORIGIN + "/"):
        return ""
    p = ROOT / "site" / route(url).lstrip("/")
    if not p.is_file():
        return ""
    with p.open("rb") as f:
        b = f.read(40)
    if b[1:4] == b"PNG":
        w, h = (int.from_bytes(b[i : i + 4], "big") for i in (16, 20))
    elif b[8:16] == b"WEBPVP8X":
        w, h = (1 + int.from_bytes(b[i : i + 3], "little") for i in (24, 27))
    elif b[8:16] == b"WEBPVP8 ":
        w, h = (int.from_bytes(b[i : i + 2], "little") & 16383 for i in (26, 28))
    else:
        return ""
    return f"{w}x{h}"


def client_data(manifest):
    js = next(
        f
        for f in sorted((ROOT / "site/_next/static/chunks").glob("*.js"))
        if ".filter(e=>e.isQuebec)" in f.read_text()
    )
    bundle = js.read_text()
    routes = json.JSONDecoder().raw_decode(bundle[bundle.index('{"/":"/fr"') :])[0]
    cities = js_list(bundle[bundle.index('[{slug:"toronto"') : bundle.index(".filter(e=>e.isQuebec)")])
    provinces = js_list(re.search(r'"provinces",0,(\[.*?\])\]', bundle)[1])
    tiers = js_list(re.search(r"\{XL:\{10:.*?\}\}", bundle)[0])
    main = next(m["path"] for u, m in manifest.items() if u.startswith(ORIGIN + "/wastebins-live.js?"))
    live = (ROOT / main).read_text()
    defaults = {
        k: js_list(re.search(r"window\.__" + k + r" \|\| (\[.*?\]);", live, re.S)[1])
        for k in ["SIZES", "CITIES"]
    }
    for d in cities:
        d["population"] = int(d["population"])

    def chunk(path, marker):
        dom = html.fromstring((ROOT / "site" / path / "index.html").read_text())
        for src in dom.xpath('//script[starts-with(@src,"/_next/static/")]/@src'):
            file = "site" + src
            code = (ROOT / file).read_text()
            if marker in code:
                return file, code
        raise ValueError(path)

    form_file, form_js = chunk("quote", '[{value:"10",yd:"10"')
    card_file, card_js = chunk("", 'buy:{10:"$5,900"')
    calc_file, calc_js = chunk("buy-dumpster", "annualRental:")
    options = js_list(re.search(r'\[\{value:"10",yd:"10".*?\}\]', form_js)[0])
    postal = js_list(re.search(r'\{A:"NL".*?Y:"YT"\}', form_js)[0])
    sales = [js_list(s) for s in re.findall(r'buy:(\{10:".*?\})', card_js)]
    calculator = js_list(re.search(r"\{10:\{yards:10,price:.*?\}\}", calc_js)[0])
    return {
        "quote": {"source": form_file, "sizeOptions": options, "postalRegions": postal},
        "quoteCard": {"source": card_file, "buyPrices": dict(zip(["en", "fr"], sales))},
        "breakEven": {"source": calc_file, "sizePrices": calculator},
        "chunk": str(js.relative_to(ROOT)),
        "routePairs": routes,
        "priceTiers": tiers,
        "provinces": provinces,
        "cityRecords": cities,
        "enhancementScript": main,
        "defaults": defaults,
    }


def city_props(raw):
    chunks = [
        json.loads(v)[1] for v in re.findall(r"self\.__next_f\.push\((\[1,.*?\])\)</script>", raw, re.S)
    ]
    stream = "".join(chunks)
    obj = json.JSONDecoder().raw_decode(stream[stream.index('"city":{"slug":') + 7 :])[0]
    for k, v in obj.items():
        if isinstance(v, str) and v.startswith("$$"):
            obj[k] = v[1:]
        elif isinstance(v, str) and re.fullmatch(r"\$[0-9a-f]+", v):
            text = stream.split(v[1:] + ":T", 1)[1]
            count, body = text.split(",", 1)
            obj[k] = body.encode()[: int(count, 16)].decode()
    return obj


def classify(p, provinces):
    s = p.removeprefix("/fr/") if language(p) == "fr" else p.lstrip("/")
    if p in ["/", "/fr"]:
        return "home"
    if p == "/track":
        return "tracking-lookup"
    if p.startswith("/track/"):
        return "tracking-sample"
    if s in ["privacy", "terms", "confidentialite", "conditions"]:
        return "legal"
    if s in ["quote", "contact", "soumission", "nous-joindre"]:
        return "enquiries"
    if s in ["about", "a-propos"]:
        return "company"
    if s in [
        "blog",
        "blogue",
        "locations",
        "villes",
        "industries",
        "secteurs",
        "provinces",
        "guides",
        "guides-conteneurs",
        "compare",
        "comparaison",
    ]:
        return "directories"
    if s.startswith(("blog/", "blogue/")):
        return "articles"
    if s.startswith(("guides/", "guides-conteneurs/")):
        return "guides"
    if s.startswith(("compare/", "comparaison/")):
        return "comparisons"
    if s.endswith(("/dumpster-bylaws-permit", "/reglements-conteneur-permis")):
        return "permits"
    if s.startswith(("industries/", "secteurs/")):
        return "industry-city" if s.count("/") > 1 else "industries"
    m = ROUTES.fullmatch("/" + s)
    if m:
        return ("province" if m[1] in provinces else "city") + ("-size" if re.search(r"\d", m[2]) else "")
    if re.match(r"\d+-yard-dumpster-rental|location-conteneur-\d+-verges", s) or "/" in s:
        return "products"
    return "services"


def anchors(n):
    return [
        {
            **{"href": a.get("href"), "text": label(a)},
            **{k: a.get(k) for k in ["aria-label", "hreflang", "rel", "target"] if a.get(k)},
        }
        for a in n.xpath("descendant-or-self::a[@href]")
    ]


def controls(n):
    data = []
    for el in n.xpath(".//form|.//button|.//input|.//select|.//textarea|.//label"):
        record = {"tag": el.tag, "attributes": {k: v for k, v in el.items() if k != "style"}}
        if el.tag == "select":
            record["options"] = [dict(text=label(a), **a.attrib) for a in el.xpath(".//option")]
        elif el.tag != "form":
            record["label"] = label(el)
        data.append(record)
    return data


def media(n):
    for img in n.xpath(".//img|.//video|.//audio|.//picture/source|.//video/source"):
        attrs = {
            k: v
            for k, v in img.items()
            if k in ["src", "alt", "poster", "width", "height", "sizes", "srcset", "aria-hidden", "loading"]
        }
        src = attrs.get("src", "")
        attrs["original"] = parse_qs(urlsplit(src).query).get("url", [src])[0]
        yield attrs


def product_cards(doc, path, dynamic):
    for el in doc.xpath('//*[contains(concat(" ",@class," ")," sizerow ")]'):
        price = el.xpath('string(.//*[@class="price"]/*[@class="v"])')
        yield dict(
            path=path,
            source="HTML",
            destination=el.get("href"),
            yards=el.xpath('string(.//*[@class="n"])'),
            title=el.xpath("string(.//h3)"),
            from_CAD=int(re.sub(r"\D", "", price)),
            image=next(media(el))["original"],
            specifications=" | ".join(label(s) for s in el.xpath('.//*[@class="sizerow-meta"]/span')),
            description=el.xpath('string(.//*[@class="sizerow-desc"])'),
        )
    for card in dynamic.get("sizes", []):
        yield dict(
            path=path,
            source="script",
            destination=card["href"],
            yards=str(card["yd"]),
            title=card["name"],
            from_CAD=card["from"],
            image=f'/images/products/roll-off-{card["yd"]}.webp?v=3',
            specifications=" | ".join(card[key] for key in ("dims", "weight", "loads", "use")),
            description=card["desc"],
        )


def extract_faq(doc, raw):
    for item in doc.xpath("//details[summary]"):
        q = label(item.find("summary")).rstrip("+").strip()
        a = concise(
            " ".join(label(child) for child in item if isinstance(child.tag, str) and child.tag != "summary")
        )
        yield dict(question=q, answer=a, source="details")
    buttons = doc.xpath('//button[@class="q"]')
    if buttons:
        answers = city_faq(raw)
        assert len(buttons) == len(answers) == 5
        assert concise(answers[0]) == label(doc.get_element_by_id("city-faq-a-0"))
        for b, a in zip(buttons, answers):
            yield dict(question=label(b.xpath("./span")[1]), answer=concise(a), source="city accordion")


def reviews(n):
    for node in n.xpath(
        '//*[contains(concat(" ",normalize-space(@class)," ")," review ")]|//*[text()="★★★★★"]/..'
    ):
        copy = grab(node.xpath("./p"))
        if isinstance(copy, str):
            continue
        info = " ".join(label(c) for c in copy.itersiblings() if isinstance(c.tag, str))
        yield {
            "quote": label(copy),
            "attribution": info,
            "stars": grab(node.xpath('.//*[@class="stars"]/@aria-label')) or "★★★★★",
        }


def original_link(p, href):
    u = urlsplit(urljoin(ORIGIN + p, href))
    if u.hostname not in ["wastebins.ca", "www.wastebins.ca"]:
        return "", ""
    return (u.path or "/") + (("?" + u.query.replace(chr(39), "%27")) if u.query else ""), unquote(u.fragment)


def section_key(piece, store):
    key = digest(jstr(piece))[:16]
    assert store.setdefault(key, piece) == piece
    return key


def page(p, file, client, shared):
    raw = (ROOT / file).read_text()
    doc = html.fromstring(raw)
    seo = {
        "title": grab(doc.xpath("//title/text()")),
        "htmlLang": doc.get("lang", ""),
        "meta": [dict(n.items()) for n in doc.xpath("//meta")],
        "canonical": grab(doc.xpath('//link[@rel="canonical"]/@href')),
        "alternates": {n.get("hreflang"): n.get("href") for n in doc.xpath("//link[@hreflang]")},
        "headings": [dict(level=int(n.tag[1]), text=label(n)) for n in doc.xpath(HEAD)],
    }
    schemas = [json.loads(x) for x in doc.xpath('//script[@type="application/ld+json"]/text()')]
    seo["structuredData"] = []
    for d in schemas:
        if d.get("@graph") and any(a.get("@type") == "Organization" for a in d["@graph"]):
            seo["structuredData"].append({"shared": section_key(d, shared["structuredData"])})
        else:
            seo["structuredData"].append(d)
    ids = doc.xpath("//*[@id]/@id|//a[@name]/@name")
    for item in doc.xpath("//script|//style|//svg[not(.//text)]|//template"):
        item.drop_tree()
    switch = grab(doc.xpath('//a[@class="locale-switch"]/@href'))
    all_links = anchors(doc)
    parts = {}
    inert = [label(n) for n in doc.xpath("//a[not(@href)]")]
    for group, query in [
        ("header", '//header[@role="banner"]'),
        ("mobile", '//*[@role="dialog"]'),
        ("footer", "//footer"),
        ("sticky", '//*[@class="sticky-cta-bar"]'),
        ("skip", '//a[@class="skip-to-content"]'),
    ]:
        for n in doc.xpath(query):
            vals = {"text": lines(n), "links": anchors(n), "controls": controls(n), "media": list(media(n))}
            # Locale URLs vary per page while the menu text stays constant.
            for a in vals["links"]:
                if a["href"] == switch and (a.get("hreflang") or a["text"] in ["English", "Français"]):
                    a["href"] = "{switch}"
            assert group not in parts, (p, group)
            parts[group] = section_key(vals, shared["components"])
            n.drop_tree()
    details = list(extract_faq(doc, raw))
    blocks = [
        {
            "rows": [[label(c) for c in r.xpath("./th|./td")] for r in t.xpath(".//tr")],
            "caption": grab(t.xpath("./caption/text()")),
        }
        for t in doc.xpath("//table")
    ]
    specs = [
        {"key": label(t), "value": label(t.xpath("following-sibling::dd[1]")[0])}
        for t in doc.xpath("//dt[following-sibling::dd]")
    ]
    dynamic = {}
    if doc.xpath('//*[@id="cities-grid"]'):
        dynamic["cities"] = [
            dict(text=item["name"] + " Same-day", href="/" + item["slug"] + "/dumpster-rental")
            for item in client["defaults"]["CITIES"]
        ]
    if doc.xpath('//*[@id="sizes-grid" and not(*)]'):
        dynamic["sizes"] = client["defaults"]["SIZES"]
    business = {
        "path": p,
        "url": ORIGIN + p,
        "language": language(p),
        "type": classify(p, {d["slug"] for d in client["provinces"]}),
        "source": file,
        "seo": seo,
        "inertAnchors": inert,
        "components": parts,
        "switch": switch,
        "copy": lines(doc.body),
        "links": anchors(doc),
        "media": list(media(doc)),
        "controls": controls(doc),
        "tables": blocks,
        "specifications": specs,
        "faq": details,
        "reviews": list(reviews(doc)),
        "dynamic": dynamic,
    }
    business["cards"] = list(product_cards(doc, p, dynamic))
    if business["type"] == "city" and language(p) == "en":
        business["city"] = city_props(raw)
    if business["type"] in ["city", "home"]:
        business["rentalSelector"] = {
            label(n.xpath('./*[@class="yd"]')[0]): label(n.xpath('./*[@class="from"]')[0])
            for n in doc.xpath('//*[@class="qopts"]/*')
        }
    if business["type"] == "industry-city":
        snapshot = next(
            x
            for x in business["copy"].splitlines()
            if x.startswith(("Format recommandé:", "Recommended size:"))
        )
        business["industrySnapshot"] = dict(row.split(": ", 1) for row in snapshot.split(" · "))
        assert len(business["industrySnapshot"]) == 5
    if business["type"] == "tracking-sample":
        business["note"] = "Static public demonstration. No order lookup or private data was requested."
    return business, ids, all_links, [v for obj in schemas for v in obj.get("@graph", [obj])]


def read_sitemaps():
    sm = {}
    for row in ET.parse(ROOT / "site/sitemap.xml").getroot():
        url = route(row.find("{*}loc").text)
        assert url not in sm
        sm[url] = {
            "lastmod": row.findtext("{*}lastmod"),
            "alternates": {el.get("hreflang"): route(el.get("href")) for el in row.findall("{*}link")},
        }
    photos = []
    for row in ET.parse(ROOT / "site/sitemap-images.xml").getroot():
        for img in row.findall("{*}image"):
            photos.append(
                dict(
                    path=route(row.find("{*}loc").text),
                    image=route(img.findtext("{*}loc")),
                    title=img.findtext("{*}title"),
                    caption=img.findtext("{*}caption"),
                )
            )
    return sm, photos


def primary_pairs(pages, sm, client):
    explicit = client["routePairs"]
    suggestions = {}
    for p in pages:
        if language(p) != "en":
            continue
        possibilities = defaultdict(list)
        for k, c in [
            ("chunk", explicit.get(p)),
            ("sitemap", sm.get(p, {}).get("alternates", {}).get("fr-CA")),
            ("head", pages[p]["fr_CA"]),
            ("switch", pages[p]["switch"]),
            ("article topic (inferred)", BLOG.get(p)),
        ]:
            if c and c in pages and language(c) == "fr" and (c != "/fr" or p == "/"):
                possibilities[c].append(k)
        if possibilities:
            best = max(possibilities, key=lambda x: len(possibilities[x]))
            if best in suggestions:
                raise ValueError((p, best, suggestions[best]))
            suggestions[best] = (p, ", ".join(possibilities[best]))
    mapped = {e: f for f, (e, _) in suggestions.items()}
    for e in sorted(p for p in pages if language(p) == "en"):
        f = mapped.get(e, "")
        yield dict(en_path=e, fr_path=f, basis=suggestions[f][1] if f else "no counterpart established")
    for f in sorted(p for p in pages if language(p) == "fr" and p not in suggestions):
        yield dict(en_path="", fr_path=f, basis="no counterpart established")


def pairs(pages, sm, client):
    primary = {p: r for p, r in pages.items() if p == r["canonical"]}
    aliases = defaultdict(list)
    for p, r in pages.items():
        if p not in primary:
            assert r["canonical"] in primary and language(p) == language(r["canonical"]), p
            aliases[r["canonical"]].append(p)
    for row in primary_pairs(primary, sm, client):
        for lang in ("en", "fr"):
            row["secondary_" + lang] = " ".join(aliases[row[lang + "_path"]])
        yield row


def metrics(book, sm, links, schemas):
    p = book["path"]
    seo = book["seo"]
    meta = {row.get("property", row.get("name", "")): row.get("content", "") for row in seo["meta"]}
    names = [node.get("@type", "") for node in schemas]
    hs = [row["text"] for row in seo["headings"] if row["level"] == 1]
    article = next((v for v in schemas if v["@type"] == "BlogPosting"), {})
    crumb = next((v for v in schemas if v["@type"] == "BreadcrumbList"), {})
    tel = sorted({a["href"] for a in links if a["href"].startswith(("tel:", "mailto:"))})
    return dict(
        path=p,
        language=book["language"],
        type=book["type"],
        title=seo["title"],
        description=meta.get("description", ""),
        h1=" | ".join(hs),
        h1_count=len(hs),
        sitemap=p in sm,
        lastmod=sm.get(p, {}).get("lastmod", ""),
        canonical=route(seo["canonical"]),
        robots=meta.get("robots", ""),
        googlebot=meta.get("googlebot", ""),
        noindex="noindex" in meta.get("robots", ""),
        html_lang=seo["htmlLang"],
        en_CA=route(seo["alternates"].get("en-CA")),
        fr_CA=route(seo["alternates"].get("fr-CA")),
        x_default=route(seo["alternates"].get("x-default")),
        switch=book["switch"],
        og_locale=meta.get("og:locale", ""),
        og_url=route(meta.get("og:url")),
        og_image=meta.get("og:image", ""),
        og_size=meta.get("og:image:width", "") + "x" + meta.get("og:image:height", ""),
        og_intrinsic=intrinsic(meta.get("og:image", "")),
        twitter_image=meta.get("twitter:image", ""),
        social_complete=all(
            meta.get(k)
            for k in "og:title og:description og:url og:image og:image:alt twitter:title twitter:description twitter:image twitter:card".split()
        ),
        verification="google-site-verification" in meta,
        schemas=" | ".join(names),
        jsonld_scripts=len(seo["structuredData"]),
        breadcrumbs=" > ".join(x.get("name", "") for x in crumb.get("itemListElement", [])),
        article_author=article.get("author", {}).get("name", ""),
        published=article.get("datePublished", ""),
        modified=article.get("dateModified", ""),
        faq_markup=sum(len(x.get("mainEntity", [])) for x in schemas if x.get("@type") == "FAQPage"),
        faq_controls=len(book["faq"]),
        reviews=len(book["reviews"]),
        tables=len(book["tables"]),
        media=len(book["media"]),
        contacts=" | ".join(tel),
        links=len(links),
        copy_hash=digest(book["copy"]),
        source=book["source"],
    )


def faq_rows(book, schemas):
    ui = book["faq"]
    ld = [x for elem in schemas if elem.get("@type") == "FAQPage" for x in elem.get("mainEntity", [])]
    extra = list(ui)
    for node in ld:
        q = concise(node["name"])
        a = concise(node["acceptedAnswer"]["text"])
        screen = next((d for d in extra if d["question"] == q), {})
        if screen:
            extra.remove(screen)
        result = (
            "same" if screen.get("answer") == a else "answer differs" if screen else "no matching control"
        )
        yield dict(
            path=book["path"],
            question=q,
            schema_answer=a,
            control_answer=screen.get("answer", ""),
            source=screen.get("source", ""),
            comparison=result,
        )
    for d in extra:
        yield dict(
            path=book["path"],
            question=d["question"],
            schema_answer="",
            control_answer=d["answer"],
            source=d["source"],
            comparison="control only",
        )


def replacement(link):
    if (
        re.fullmatch(r"/fr/[a-z-]+/location-conteneur-a-dechets", link)
        and (ROOT / "site" / link.split("/")[2] / "dumpster-rental/index.html").is_file()
    ):
        return "/fr/provinces"
    if link == "/2-yard-dumpster-rental":
        return "/commercial-bin-sales/2-yard-front-load"
    if link == "/fr/location-conteneur-2-verges":
        return "/fr/vente-conteneur-commercial/chargement-frontal-2-verges"
    return ""


def graph(pages, byurl, ids, edges, issues):
    paths = set(pages)
    count = Counter()
    destinations = set()
    inbound = defaultdict(set)
    neighbours = defaultdict(set)
    for p, links in edges.items():
        for href, n in links.items():
            to, hashid = original_link(p, href)
            if not to:
                continue
            count["internal_occurrences"] += n
            destinations.add(to)
            u = byurl.get(ORIGIN + to, {})
            code = u.get("status", "unchecked")
            effective = route(u.get("final_url", u.get("redirect") or ORIGIN + to))
            target = effective.partition("?")[0]
            if code != 200:
                count["broken_or_redirect_occurrences"] += n
            if code != 200:
                issues.append(
                    dict(
                        path=p,
                        issue="anchor HTTP " + str(code),
                        value=href,
                        candidate=effective if u.get("redirect") else replacement(to),
                    )
                )
            if target not in paths:
                continue
            if hashid and hashid not in ids[target]:
                issues.append(dict(path=p, issue="unresolved fragment", value=href, candidate=""))
            if p != target:
                inbound[target].add(p)
                neighbours[p].add(target)
    depth = {"/": 0, "/fr": 0}
    q = deque(depth)
    while q:
        p = q.popleft()
        for t in neighbours[p]:
            if t not in depth:
                depth[t] = depth[p] + 1
                q.append(t)
    for path, row in pages.items():
        row.update(
            distance=depth.get(path, ""),
            inbound_pages=len(inbound[path]),
            outbound_pages=len(neighbours[path]),
        )
    count.update(
        internal_destinations=len(destinations),
        unreachable=len(paths - depth.keys()),
        unlinked=sum(not inbound[p] for p in paths),
        reachable=len(depth),
        max_distance=max(depth.values()),
    )
    return dict(count), Counter(byurl.get(ORIGIN + v, {}).get("status", "unchecked") for v in destinations)


def language_report(pages, rows, sm, issues):
    targets = {
        p: f if p == e else e
        for row in rows
        for e, f in [(row["en_path"], row["fr_path"])]
        for p in (e, f)
        if p
    }
    for row in rows:
        for lang, other in (("en", "fr"), ("fr", "en")):
            for p in row["secondary_" + lang].split():
                assert p not in targets
                targets[p] = row[other + "_path"]
    assert set(targets) == set(pages)
    for p, item in pages.items():
        other = targets[p]
        fr = p if language(p) == "fr" else other
        en = p if language(p) == "en" else other
        selfok = bool(other) and item["en_CA"] == en and item["fr_CA"] == fr
        alt = pages.get(other, {})
        item["paired"] = other
        item["reciprocal"] = selfok and alt.get("en_CA") == en and alt.get("fr_CA") == fr
        item["switch_matches"] = bool(other) and item["switch"] == other
        if item["html_lang"] != language(p) + "-CA" or item["og_locale"] != language(p) + "_CA":
            issues.append(
                dict(
                    path=p,
                    issue="language metadata",
                    value=item["html_lang"] + " | " + item["og_locale"],
                    candidate=language(p) + "-CA | " + language(p) + "_CA",
                )
            )
        if item["canonical"] != p:
            issues.append(
                dict(path=p, issue="canonical alias", value=item["canonical"], candidate=item["canonical"])
            )
        if item["switch"] != other:
            issues.append(dict(path=p, issue="language switch", value=item["switch"], candidate=other))
        if other and not selfok and p == item["canonical"]:
            issues.append(
                dict(
                    path=p,
                    issue="hreflang pair absent or different",
                    value=" | ".join((item["en_CA"], item["fr_CA"])),
                    candidate=" | ".join((en, fr)),
                )
            )
        if (
            p in sm
            and sm[p]["alternates"]
            and sm[p]["alternates"] != {"en-CA": en, "fr-CA": fr, "x-default": en}
        ):
            issues.append(
                dict(
                    path=p,
                    issue="sitemap alternates",
                    value=jstr(sm[p]["alternates"]),
                    candidate=" | ".join((en, fr)),
                )
            )


def product_row(book, obj):
    offer = obj.get("offers", {})
    return dict(
        path=book["path"],
        sku=obj.get("sku", ""),
        name=obj["name"],
        price=offer.get("price", ""),
        currency=offer.get("priceCurrency", ""),
        valid_until=offer.get("priceValidUntil", ""),
        condition=offer.get("itemCondition", ""),
        availability=offer.get("availability", ""),
        url=offer.get("url", ""),
        description=obj.get("description", ""),
        schema_image=obj.get("image", ""),
        displayed_images=" | ".join(img["original"] for img in book["media"]),
        specifications=" | ".join(d["key"] + " = " + d["value"] for d in book["specifications"]),
    )


def service_row(book, obj):
    offer = obj.get("offers") or obj.get("makesOffer", {}).get("priceSpecification", {})
    return dict(
        path=book["path"],
        name=obj["name"],
        url=obj.get("url", obj.get("@id", "")),
        currency=offer.get("priceCurrency", ""),
        low_price=offer.get("lowPrice", offer.get("minPrice", "")),
        high_price=offer.get("highPrice", ""),
        offer_count=offer.get("offerCount", ""),
        description=obj.get("description", ""),
    )


class Writer:
    def __init__(self, dest, check):
        self.dest = dest
        self.check = check
        self.written = []

    def put(self, name, text):
        file = self.dest / name
        binary = text.encode("utf-8")
        if self.check:
            if file.read_bytes() != binary:
                raise ValueError("Inventory mismatch in " + name)
        else:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(binary)
        self.written.append(name)

    def json(self, name, data):
        self.put(name + ".json", json.dumps(data, ensure_ascii=False, indent=2) + "\n")

    def csv(self, name, rows):
        from io import StringIO

        if not rows:
            raise ValueError("No rows " + name)
        text = StringIO(newline="")
        writer = csv.DictWriter(text, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        self.put("docs/" + name + ".csv", text.getvalue())


def overview(rows):
    cols = Counter(x["type"] for x in rows)
    return {
        "types": dict(cols),
        "languages": dict(Counter(x["language"] for x in rows)),
        "noindex": sum(x["noindex"] for x in rows),
        "canonical_matches": sum(x["canonical"] == x["path"] for x in rows),
        "title_description_one_h1": sum(
            bool(x["title"] and x["description"] and x["h1"] and x["h1_count"] == 1) for x in rows
        ),
        "hreflang_reciprocal": sum(x["reciprocal"] for x in rows),
        "language_switch_matches": sum(x["switch_matches"] for x in rows),
        "x_default_en": sum(bool(x["x_default"] and x["x_default"] == x["en_CA"]) for x in rows),
        "og_dimensions_match": sum(
            bool(x["og_intrinsic"] and x["og_intrinsic"] == x["og_size"]) for x in rows
        ),
        "og_canonical_match": sum(x["canonical"] == x["og_url"] for x in rows),
        "locale_matches": sum(
            x["html_lang"] == x["language"] + "-CA" and x["og_locale"] == x["language"] + "_CA" for x in rows
        ),
        "social_complete": sum(x["social_complete"] for x in rows),
        "verification_meta": sum(x["verification"] for x in rows),
        "distinct_copy": len({x["copy_hash"] for x in rows}),
        "unique_titles": len({x["title"] for x in rows}),
        "unique_descriptions": len({x["description"] for x in rows}),
        "distances": dict(Counter(str(x["distance"]) or "unreachable" for x in rows)),
        "ld_scripts": sum(x["jsonld_scripts"] for x in rows),
        "faq_markup": sum(x["faq_markup"] for x in rows),
        "faq_controls": sum(x["faq_controls"] for x in rows),
        "reviews": sum(x["reviews"] for x in rows),
        "tables": sum(x["tables"] for x in rows),
        "media": sum(x["media"] for x in rows),
    }


def compare_rendered(lookup, chapters):
    """Check script-created links, prices, copy and media against the captured browser DOM."""
    checks = Counter()
    for kind in ("home", "city", "montreal", "secondary-city"):
        for size in ("desktop", "mobile"):
            f = ROOT / "archive/rendered" / f"{kind}-en-{size}.html.txt"
            dom = html.fromstring(f.read_text())
            key = route(dom.xpath('//link[@rel="canonical"]/@href')[0])
            slot = lookup[key]
            stored = chapters[slot["file"][:-5]][slot["index"]]
            if kind == "home":
                dynamic = dom.xpath('//*[@id="cities-grid"]/a')
                cities = [
                    dict(
                        text=label(a.xpath('.//*[@class="c"]')[0])
                        + " "
                        + label(a.xpath('.//*[@class="sd"]')[0]),
                        href=a.get("href"),
                    )
                    for a in dynamic
                ]
                assert cities == stored["dynamic"]["cities"], key
                checks["home_city_tiles"] += len(cities)
            else:
                observed = list(product_cards(dom, key, {}))
                for row in observed:
                    row["source"] = "script"
                assert observed == stored["cards"], key
                checks["city_size_cards"] += len(observed)
            checks["rendered_pages"] += 1
    return dict(checks)


def build(out):
    manifest = {
        m["url"]: m for m in map(json.loads, (ROOT / "archive/responses.jsonl").read_text().splitlines())
    }
    probes = {r["url"]: r for r in map(json.loads, (ROOT / "archive/probes.jsonl").read_text().splitlines())}
    representations = list(map(json.loads, (ROOT / "archive/representations.jsonl").read_text().splitlines()))
    client = client_data(manifest)
    sm, photos = read_sitemaps()
    chapters = defaultdict(list)
    shared = {"components": {}, "structuredData": {}}
    ids = {}
    edges = {}
    pages = {}
    lookup = {}
    cities = {}
    inert = []
    prices = []
    cards = []
    products = []
    services = []
    questions = []
    testimonials = []
    issues = []
    industries = []
    articles = []
    region_prices = []
    totals = Counter()
    schema_count = Counter()
    landing = []
    image_nodes = []
    site_pages = {
        route(u): r["path"]
        for u, r in manifest.items()
        if u.startswith(ORIGIN + "/")
        and r["status"] == 200
        and r["path"].startswith("site/")
        and r["mime"] == "text/html"
    }
    assert set(sm).issubset(site_pages), set(sm) - set(site_pages)
    client_cities = {c["slug"]: c for c in client["cityRecords"]}
    for p, file in sorted(site_pages.items()):
        assert file == "site/" + p.strip("/") + ("/" if p != "/" else "") + "index.html", (p, file)
        assert hashlib.sha256((ROOT / file).read_bytes()).hexdigest() == manifest[ORIGIN + p]["sha256"], p
        book, ids[p], links, schemas = page(p, file, client, shared)
        edges[p] = Counter(a["href"] for a in links)
        for rows in book["dynamic"].values():
            for a in rows:
                edges[p][a["href"]] += 1
        info = metrics(book, sm, links, schemas)
        pages[p] = info
        lang, kind = book["language"], book["type"]
        inert.extend(dict(path=p, label=a) for a in book["inertAnchors"])
        cards.extend(book["cards"])
        for i, line in enumerate(book["copy"].splitlines()):
            if "$" in line:
                prices.append(dict(path=p, language=lang, line=i + 1, text=line.removeprefix("- ")))
        if kind == "city" and lang == "en":
            c = book["city"]
            cities[c["slug"]] = c
            assert all(c.get(k) == v for k, v in client_cities[c["slug"]].items()), p
        if kind == "industry-city":
            snap = book["industrySnapshot"]
            size, price, depot, cutoff, account = snap.values()
            industries.append(
                dict(
                    path=p,
                    language=lang,
                    city=p.split("/")[-1],
                    industry=p.split("/")[-2],
                    recommended_size=size,
                    base_price=price,
                    depot_distance=depot,
                    same_day_cutoff=cutoff,
                    net_15=account,
                )
            )
        if kind == "province-size":
            assert len(book["tables"]) == 1 and len(book["tables"][0]["rows"]) == 6
            capacity, dims, weight, use, price, delivery = [r[1] for r in book["tables"][0]["rows"]]
            region_prices.append(
                dict(
                    path=p,
                    language=lang,
                    province=p.split("/")[-2],
                    size=re.search(r"\d+", p.split("/")[-1])[0],
                    capacity=capacity,
                    dimensions=dims,
                    weight=weight,
                    use=use,
                    seven_day_price=price,
                    delivery=delivery,
                )
            )
        if kind in [
            "services",
            "industries",
            "directories",
            "guides",
            "articles",
            "company",
            "enquiries",
            "legal",
            "comparisons",
            "permits",
        ]:
            landing.append(
                dict(
                    path=p,
                    language=lang,
                    type=kind,
                    h1=info["h1"],
                    description=info["description"],
                    section_topics=" | ".join(h["text"] for h in book["seo"]["headings"] if h["level"] == 2),
                )
            )
        for d in schemas:
            name = d["@type"]
            schema_count[name] += 1
            if name == "Product":
                products.append(product_row(book, d))
            if name == "Service":
                services.append(service_row(book, d))
        for original in book["media"]:
            image_nodes.append(
                dict(
                    path=p,
                    image=original["original"],
                    alt=original.get("alt", ""),
                    has_alt="alt" in original,
                    width=original.get("width", ""),
                    height=original.get("height", ""),
                )
            )
        for v in book["reviews"]:
            testimonials.append(dict(path=p, **v))
        questions.extend(faq_rows(book, schemas))
        for value, n in Counter(ids[p]).items():
            if n > 1:
                issues.append(dict(path=p, issue="repeated id", value=value, candidate=""))
        chapter = lang + "/" + kind
        if kind == "industry-city":
            chapter += "-" + p.split("/")[-2]
        if kind == "city-size":
            chapter += "-" + re.search(r"\d+", p.split("/")[-1])[0]
        if kind == "articles":
            article_file = lang + "/articles/" + p.split("/")[-1] + ".md"
            out.put(BOOK + article_file, book["url"] + "\n\n" + book["copy"].replace("\n", "\n\n") + "\n")
            articles.append(
                dict(
                    path=p,
                    file=article_file,
                    title=info["title"],
                    author=info["article_author"],
                    published=info["published"],
                    modified=info["modified"],
                )
            )
        lookup[p] = dict(file=chapter + ".json", index=len(chapters[chapter]), type=kind, language=lang)
        chapters[chapter].append(book)
        totals["specifications"] += len(book["specifications"])
        totals["html_anchors"] += len(links)
        totals["dynamic_anchors"] += sum(len(x) for x in book["dynamic"].values())
    assert set(cities) == set(client_cities)
    city_csv = []
    for slug, c in sorted(cities.items()):
        en = "/" + slug + "/dumpster-rental"
        fr = "/fr/" + slug + "/location-conteneur-a-dechets"
        row = {
            k: c[k]
            for k in [
                "slug",
                "nameEn",
                "nameFr",
                "province",
                "provinceSlug",
                "population",
                "avgWinterTemp",
                "annualSnowfall",
                "isQuebec",
                "civicConfusion",
                "image",
                "tier",
                "depotKm",
                "price10",
                "price14",
                "price20",
                "cutoff",
                "insured",
                "liability",
            ]
        }
        row.update(
            depot=c["depot"]["name"],
            code=c["depot"]["code"],
            neighborhoods=" | ".join(c["neighborhoods"]),
            common_jobs=" | ".join(c["commonJobs"]),
            en_path=en,
            fr_path=fr,
        )
        for path in [en, fr]:
            slot = lookup[path]
            widget = chapters[slot["file"][:-5]][slot["index"]]["rentalSelector"]
            row[language(path) + "_selector"] = jstr(widget)
            assert list(map(lambda x: int(re.sub(r"\D", "", x)), widget.values())) == [
                c["price10"],
                c["price14"],
                c["price20"],
            ], path
        city_csv.append(row)
    rows = list(pairs(pages, sm, client))
    language_report(pages, rows, sm, issues)
    graph_stats, statuses = graph(pages, manifest, ids, edges, issues)
    for p, r in pages.items():
        lookup[p]["counterpart"] = r["paired"]

    def record(p):
        loc = lookup[p]
        return chapters[loc["file"][:-5]][loc["index"]]

    aliases = []
    for p, r in pages.items():
        canonical = r["canonical"]
        if p == canonical:
            continue
        src, other = record(p), record(canonical)
        aliases.append(
            dict(
                path=p,
                canonical=canonical,
                opposite=r["paired"],
                same_main_text=src["copy"] == other["copy"],
                same_title=src["seo"]["title"] == other["seo"]["title"],
                same_metadata=src["seo"]["meta"] == other["seo"]["meta"],
                same_jsonld=src["seo"]["structuredData"] == other["seo"]["structuredData"],
                same_body_links=src["links"] == other["links"],
                same_media=src["media"] == other["media"],
                same_faq=src["faq"] == other["faq"],
                original_switch=src["switch"],
            )
        )
    if aliases:
        out.csv("aliases", aliases)
    for group, data in sorted(chapters.items()):
        out.json(BOOK + group, data)
    global_schema = next(
        d for d in shared["structuredData"].values() if any(v["@type"] == "WebSite" for v in d["@graph"])
    )
    business = {
        "source": ORIGIN + "/",
        "basis": "Homepage JSON-LD",
        "identity": next(x for x in global_schema["@graph"] if x["@type"] == "Organization"),
        "services": [x for x in global_schema["@graph"] if x["@type"] == "Service"],
        "depots": {v["depot"]["code"]: v["depot"]["name"] for v in cities.values()},
    }
    for name, records in [
        ("business", business),
        ("page-index", lookup),
        ("shared", shared),
        ("client", client),
        ("cities", cities),
        ("sitemap", sm),
    ]:
        out.json(BOOK + name, records)
    for name, items in [
        ("pages", list(pages.values())),
        ("questions", questions),
        ("reviews", testimonials),
        ("products", products),
        ("services", services),
        ("cities", city_csv),
        ("industries", industries),
        ("articles", articles),
        ("province-prices", region_prices),
        ("product-cards", cards),
        ("topics", landing),
        ("inert-anchors", inert),
        ("price-mentions", prices),
        ("image-sitemap", photos),
        ("page-images", image_nodes),
        ("language-pairs", rows),
        ("link-issues", issues),
    ]:
        out.csv(name, items)
    query_rows = []
    migration = []
    for url, r in sorted(manifest.items()):
        if not url.startswith(ORIGIN + "/"):
            continue
        old = route(url)
        u = urlsplit(url)
        if (
            u.path.startswith("/_next/")
            or re.search(r"\.[a-zA-Z0-9]{1,7}$", u.path)
            and r["mime"] != "text/html"
        ):
            continue
        nxt = route(r.get("redirect", ""))
        reason = ""
        if old in pages:
            info = pages[old]
            action = "retain"
            nxt = old
            if info["canonical"] != old:
                reason = "retain alias or consolidate to " + info["canonical"] + " after review"
            if info["noindex"]:
                reason = "preserve noindex"
        elif r["status"] == 200 and u.query and r["mime"] == "text/html":
            action = "retain query"
            nxt = old
            other, id_list, ln, sch = page(u.path, r["path"], client, shared)
            primary = lookup[u.path]
            parent = chapters[primary["file"][:-5]][primary["index"]]
            same_copy = other["copy"] == parent["copy"]
            same_head = other["seo"] == parent["seo"]
            same_controls = other["controls"] == parent["controls"]
            query_rows.append(
                dict(
                    url=url,
                    page=u.path,
                    query=u.query,
                    source=r["path"],
                    copy_matches=same_copy,
                    head_matches=same_head,
                    controls_match=same_controls,
                    canonical=route(other["seo"]["canonical"]),
                )
            )
            if not (same_copy and same_head and same_controls):
                out.json(BOOK + "queries/" + Path(r["path"]).stem, other)
        elif r.get("redirect"):
            action = "keep " + str(r["status"])
        elif r["status"] == 404:
            action = "review 404"
            if old.startswith("/provinces/") and "/" + old.split("/")[2] + "/dumpster-rental" in pages:
                nxt = "/" + old.split("/")[2] + "/dumpster-rental"
                reason = "suggested 301 after review"
            elif replacement(old):
                reason = "preview fallback only, review visitor intent before redirecting"
                nxt = replacement(old)
        else:
            continue
        migration.append(dict(old=old, status=r["status"], action=action, target=nxt, notes=reason))
    for url, r in sorted(probes.items()):
        if not url.startswith(ORIGIN + "/") or url in manifest:
            continue
        migration.append(
            dict(
                old=route(url),
                status=r["status"],
                action="keep " + str(r["status"]),
                target=route(r.get("location")),
                notes=r["kind"],
            )
        )
    if query_rows:
        out.csv("query-content", query_rows)
    out.csv("migration", migration)
    all_stats = overview(list(pages.values()))
    stats = dict(
        rendered_checks=compare_rendered(lookup, chapters),
        canonical_aliases=len(aliases),
        product_cards=len(cards),
        inert_anchors=len(inert),
        price_lines=len(prices),
        pages=len(pages),
        sitemap_urls=len(sm),
        image_sitemap_entries=len(photos),
        sitemap_pages=overview([pages[p] for p in sm]),
        all_pages=all_stats,
        pairs=sum(bool(x["en_path"] and x["fr_path"]) for x in rows),
        distinct_skus=len({x["sku"] for x in products}),
        schema=dict(schema_count),
        faq_match=dict(Counter(x["comparison"] for x in questions)),
        issues=dict(Counter(x["issue"] for x in issues)),
        unique_reviews=len({x["quote"] for x in testimonials}),
        selectors=len(cities) * 2,
        query_pages=len(query_rows),
        query_copy_variations=sum(not x["copy_matches"] for x in query_rows),
        query_control_variations=sum(not x["controls_match"] for x in query_rows),
        query_head_variations=sum(not x["head_matches"] for x in query_rows),
        counts=dict(totals),
        links=graph_stats,
        destinations_by_status=dict(statuses),
    )
    out.json("docs/content-audit", stats)
    entries = []
    for p, row in pages.items():
        slot = lookup[p]
        book = chapters[slot["file"][:-5]][slot["index"]]
        main = book["copy"]
        supplements = [
            " ".join(y for y in [x["question"], x["answer"]]) for x in book["faq"] if x["answer"] not in main
        ]
        for node in book["seo"]["structuredData"]:
            if node.get("@type") == "FAQPage":
                supplements.extend(
                    d["name"] + " " + d["acceptedAnswer"]["text"]
                    for d in node["mainEntity"]
                    if concise(d["acceptedAnswer"]["text"]) not in main
                )
        for items in book["dynamic"].values():
            supplements.extend(" ".join(str(v) for v in a.values()) for a in items)
        entries.append(
            [
                p,
                row["title"],
                row["language"],
                row["type"],
                row["sitemap"],
                row["noindex"],
                row["distance"],
                row["paired"],
                slot["file"],
                slot["index"],
                row["description"],
                main,
                "\n".join(supplements),
            ]
        )
    template = (ROOT / "tools/lookup-template.html").read_text()
    resources = [
        (m.get("mode") or m.get("kind") or "response", m)
        for m in list(manifest.values()) + list(probes.values()) + representations
    ]
    search = [
        entries,
        [
            [m["url"], m["status"], m["mime"].split(";")[0], m["path"], m["size"], kind]
            for kind, m in sorted(resources, key=lambda row: (row[1]["url"], row[0]))
        ],
    ]
    out.put("docs/lookup.html", template.replace("/*INVENTORY*/", jstr(search).replace("<", r"\u003c")))
    print(json.dumps(stats, indent=2))
    print("Verified" if out.check else "Wrote", len(out.written), "exports")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="read-only comparison of every generated byte")
    parser.add_argument("--out", type=Path, default=ROOT, help="output root for a fresh export")
    args = parser.parse_args()
    build(Writer(args.out, args.check))
