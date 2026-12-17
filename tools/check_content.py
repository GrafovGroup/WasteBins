#!/usr/bin/env python3
"""Independent content check with the standard library. Does not import the extractor."""
from collections import Counter
import csv
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT
CONTENT = OUTPUT / "archive/content"


def clean(s):
    return re.sub(r"\s+", "", s)


def visible(s):
    # Strip only the Markdown prefixes added by the exporter.
    return clean(re.sub(r"^(?:#{1,6}|-|Q\.|•) ", "", s, flags=re.M))


def require(cond, *msg):
    if not cond:
        raise ValueError(msg)


class Reader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.group = "copy"
        self.body = False
        self.ignored = None
        self.heading = False
        self.divs = 0
        self.text = {}
        self.links = []
        self.images = []
        self.headings = []
        self.meta = []
        self.alternates = {}
        self.canonical = ""
        self.blocks = []
        self.title = ""
        self.ld = False
        self.h1 = ""
        self.controls = []
        self.count = Counter()

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if self.ignored:
            return
        if tag == "body":
            self.body = True
        if tag == "html":
            self.lang = d.get("lang", "")
        if tag == "title":
            self.heading = "title"
        if tag == "meta":
            self.meta.append(d)
        if tag == "link" and d.get("rel") == "canonical":
            self.canonical = d["href"]
        if tag == "link" and "hreflang" in d:
            self.alternates[d["hreflang"]] = d["href"]
        if tag == "script" and d.get("type") == "application/ld+json":
            self.ld = True
        if tag in ["style", "script", "template"]:
            self.ignored = tag
        if not self.body:
            return
        if tag == "a" and "href" in d:
            self.links.append(d["href"])
        if tag == "img":
            self.images.append((d.get("src"), d.get("alt"), d.get("srcset")))
        if tag in ["input", "select", "textarea", "form", "button", "label"]:
            self.controls.append((tag, d.get("name"), d.get("placeholder")))
        if tag in ("tr", "table", "summary", "dt"):
            self.count[tag] += 1
        if tag == "a" and d.get("class") == "skip-to-content":
            self.group = "skip"
        if tag == "header" and d.get("role") == "banner":
            self.group = "header"
        if tag == "footer":
            self.group = "footer"
        if tag == "div" and d.get("role") == "dialog":
            self.group = "mobile"
        if tag == "div" and d.get("class") == "sticky-cta-bar":
            self.group = "sticky"
        if tag == "div" and self.group in ["sticky", "mobile"]:
            self.divs += 1
        if tag in ["h1", "h2", "h3", "h4", "h5", "h6"]:
            self.heading = tag
            self.headings.append([int(tag[1]), ""])

    def handle_endtag(self, tag):
        if self.ignored:
            if self.ignored == tag:
                self.ignored = None
                self.ld = False
            return
        if self.heading == tag:
            self.heading = False
        if tag == "body":
            self.body = False
        if not self.body:
            return
        if tag == "div" and self.group in ["sticky", "mobile"]:
            self.divs -= 1
            if not self.divs:
                self.group = "copy"
        if (self.group, tag) in [("header", "header"), ("skip", "a"), ("footer", "footer")]:
            self.group = "copy"

    def handle_data(self, value):
        if self.ld:
            self.blocks.append(json.loads(value))
        if self.ignored:
            return
        if self.heading == "title":
            self.title += value
        elif self.heading:
            self.headings[-1][1] += value
        if self.body:
            self.text[self.group] = self.text.get(self.group, "") + value


def verify(path, b, shared, totals):
    orig = Reader()
    orig.feed((ROOT / b["source"]).read_text())
    orig.close()
    seo = b["seo"]
    require(b["path"] == path and b["url"] == "https://wastebins.ca" + path, path, "path")
    require(seo["title"] == orig.title and orig.lang == seo["htmlLang"], path, "title or language")
    require(seo["meta"] == orig.meta, path, "metadata")
    require(
        seo["canonical"] == orig.canonical and seo["alternates"] == orig.alternates,
        path,
        "canonical or hreflang",
    )
    require(
        orig.blocks
        == [shared["structuredData"][n["shared"]] if "shared" in n else n for n in seo["structuredData"]],
        path,
        "JSON-LD",
    )
    require(
        [(k, clean(v)) for k, v in orig.headings]
        == [(h["level"], clean(h["text"])) for h in seo["headings"]],
        path,
        "headings",
    )
    parts = {k: shared["components"][v] for k, v in b["components"].items()}
    parts["copy"] = b
    for k, txt in orig.text.items():
        actual = visible(parts[k]["text" if k != "copy" else "copy"])
        expect = clean(txt)
        if actual != expect:
            start = next(
                (i for i, (a, c) in enumerate(zip(actual, expect)) if a != c), min(len(actual), len(expect))
            )
            raise ValueError(
                (path, k, "text differs", start, actual[start : start + 110], expect[start : start + 110])
            )
    require(
        Counter(orig.links)
        == Counter(a["href"].replace("{switch}", b["switch"]) for v in parts.values() for a in v["links"]),
        path,
        "links",
    )
    require(
        Counter(orig.images)
        == Counter(
            (v.get("src"), v.get("alt"), v.get("srcset")) for item in parts.values() for v in item["media"]
        ),
        path,
        "media",
    )
    require(
        Counter(orig.controls)
        == Counter(
            (v["tag"], v["attributes"].get("name"), v["attributes"].get("placeholder"))
            for item in parts.values()
            for v in item["controls"]
        ),
        path,
        "controls",
    )
    require(
        orig.count["table"] == len(b["tables"])
        and orig.count["tr"] == sum(len(t["rows"]) for t in b["tables"]),
        path,
        "tables",
    )
    require(orig.count["summary"] == sum(d["source"] == "details" for d in b["faq"]), path, "FAQ")
    require(orig.count["dt"] == len(b["specifications"]), path, "specifications")
    totals.update(orig.count)
    totals.update(
        pages=1,
        anchors=len(orig.links),
        img=len(orig.images),
        metadata=len(orig.meta),
        headings=len(orig.headings),
        ld_scripts=len(orig.blocks),
        controls=len(orig.controls),
        text_sections=len(orig.text),
    )


def main():
    index = json.loads((CONTENT / "page-index.json").read_text())
    shared = json.loads((CONTENT / "shared.json").read_text())
    totals = Counter()
    chunks = {}
    mappings = list(csv.DictReader((OUTPUT / "docs/language-pairs.csv").open()))
    require(
        Counter(index.keys())
        == Counter(
            p
            for r in mappings
            for k in ("en_path", "fr_path", "secondary_en", "secondary_fr")
            for p in r[k].split()
        ),
        "language map",
    )
    require(
        Counter(index.keys())
        == Counter(row["path"] for row in csv.DictReader((OUTPUT / "docs/pages.csv").open())),
        "page inventory",
    )
    require(
        set(index)
        == {
            "/" + p.parent.relative_to(ROOT / "site").as_posix().removesuffix(".")
            for p in (ROOT / "site").rglob("index.html")
        },
        "saved routes",
    )
    for p, slot in index.items():
        name = slot["file"]
        if name not in chunks:
            chunks[name] = json.loads((CONTENT / name).read_text())
        verify(p, chunks[name][slot["index"]], shared, totals)
    require(len(index) == sum(len(b) for b in chunks.values()), "unexpected records")
    print(json.dumps(dict(totals), indent=2))


if __name__ == "__main__":
    main()
