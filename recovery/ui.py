"""Recover the English CityFAQ accordion data without evaluating JavaScript."""
import html
import json
import re


def city_faq(html_original: str) -> list[str]:
    """Read CityFAQ props from a Next Flight record and reproduce the five answers.

    The source templates are in the archived 47db9d666095dee3.js chunk (module
    85880). Only the first answer is part of the response's visible HTML.
    """
    if 'aria-controls="city-faq-a-0"' not in html_original:
        return []
    parts = []
    for record in re.findall(r'<script>self\.__next_f\.push\((\[1,.*?\])\)</script>', html_original, re.S):
        parts.append(json.loads(record)[1])
    data = ''.join(parts)
    marker = '"city":{"slug":'
    start = data.index(marker) + len('"city":')
    city = json.JSONDecoder().raw_decode(data, start)[0]
    name = city['nameEn']
    answers = [
        f"No. The City of {name} runs municipal waste services — curbside pickup of household garbage, recyclables, and compost on a fixed schedule. The City does NOT deliver a roll-off dumpster to your driveway for renovation, demolition, or commercial loads. For that you need a private rental: that's us. We run bins out of our {city['depot']['name']} depot 7 days a week, same-day across {name} if you book before 11 AM.",
        f"Yes — any bin placed on public property (street, boulevard, lane) in {name} requires a temporary occupancy permit from the municipality. On your driveway or private property, no permit needed. We can advise on the local permit process and recommend the right size for parking-lane placement (typically 14-yard for residential street widths). See our /guides/dumpster-permit-rules for the per-city permit cost breakdown.",
        "Loads must stay below the top rail — flat with the rim, not heaped. Bins overfilled past the rail are a road-safety violation and we can't haul them legally. If yours is overfilled at pickup, the driver will redistribute the load or leave material on-site for you to remove. Common workaround: order one size larger up-front. A 20-yard with extra room beats a 14-yard you overfilled and had to call back for.",
        f"Standard rental is 7 calendar days from delivery, included in the base price. Extensions are $25–$45/day depending on size and {name} demand. If a job stretches, just text the dispatch line — we extend on the spot, no penalty. Most {name} contractors run a 5-day average; demolition jobs and roof tear-offs sometimes need a swap-out (we haul the full one and drop a fresh one) which is billed as a standard delivery.",
        f"10-yard from ${city['price10']}, 14-yard from ${city['price14']}, 20-yard from ${city['price20']}. 30 and 40-yard available on request for commercial demolition jobs. Pricing is what you actually pay if your load is within the included tonnage (1–4 tons depending on size). Overweight is $95/ton billed once at pickup. No deposit, no booking fee, no fuel surcharge. CAD pricing across all of {city['province']}."
    ]
    first = re.search(r'<div id="city-faq-a-0"[^>]*>(.*?)</div>', html_original, re.S)
    if not first or html.unescape(first[1]) != answers[0]:
        raise ValueError(f'CityFAQ hydration mismatch in {name}')
    return answers


def enhance(html_original: str, html_clean: str) -> str:
    """Give each accordion button a real target and a fully editable answer."""
    for position, answer in enumerate(city_faq(html_original)[1:], 1):
        target = f'city-faq-a-{position}'
        pattern = rf'(<button [^>]*aria-controls="{target}"[^>]*>.*?</button>)'
        fragment = f'<div id="{target}" class="a" role="region" hidden>{html.escape(answer)}</div>'
        html_clean, count = re.subn(pattern, lambda m: m[1] + fragment, html_clean, flags=re.S)
        if count != 1:
            raise ValueError(f'CityFAQ missing or duplicate {target}')
    return html_clean
