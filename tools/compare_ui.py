#!/usr/bin/env python3
"""Compare interactive content in the archived Next.js browser app and static build.

Run in the archive with the local build directory as the only argument. Requests
are fulfilled from disk in isolated browser contexts. No server is required.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://preview.invalid'
LIVE = 'https://wastebins.ca'
CARD = r"""async () => {
    const q = selector => document.querySelector('.qcard ' + selector);
    const prices = () => [...document.querySelectorAll('.qcard .qopt .from')].map(el => el.textContent.trim());
    const next = () => new Promise(resolve => requestAnimationFrame(resolve));
    const combo = [];
    for (const lane of [1, 2]) {
        q('.qtoggle button:nth-child('+lane+')').click();
        await next();
        for (const size of [1, 2, 3]) {
            q('.qopts button:nth-child('+size+')').click();
            await next();
            combo.push({prices:prices(), href:q('a.qcta').getAttribute('href')});
        }
    }
    return combo;
}"""
FAQ = """async () => {
    const entries = [];
    for (const button of document.querySelectorAll('.faq button.q')) {
        if (button.getAttribute('aria-expanded') === 'false') button.click();
        await new Promise(resolve => requestAnimationFrame(resolve));
        const answer = document.getElementById(button.getAttribute('aria-controls'));
        if (!answer || answer.hidden) throw Error('No expanded answer');
        entries.push([button.children[1].textContent, answer.textContent]);
    }
    return entries;
}"""


def read_ui(browser, rows, pages, export=None):
    original = export is None
    context = browser.new_context(service_workers='block', reduced_motion='reduce', locale='en-CA',
                                  viewport={'width': 1600, 'height': 1000})
    blocked, failures = Counter(), []

    def load(route):
        req = route.request
        u = urlsplit(req.url)
        if (u.netloc != 'preview.invalid' or req.method != 'GET'
                or req.resource_type not in {'document','script','stylesheet','font','image','other'}
                or u.path.startswith(('/admin', '/api'))):
            blocked[req.resource_type] += 1
            return route.abort()
        if original:
            url = LIVE + u.path + ('?' + u.query if u.query and req.resource_type != 'document' else '')
            row = rows.get(url)
            if not row:
                failures.append('No archived file for ' + url)
                return route.abort()
            path = (ROOT / row['path']).resolve()
            if not path.is_relative_to(ROOT):
                raise ValueError('Invalid response path')
            return route.fulfill(path=path, content_type=row['mime'])
        path = (export / u.path.lstrip('/')).resolve()
        if path.is_dir():
            path = path / 'index.html'
        if not path.is_relative_to(export) or not path.is_file():
            failures.append('Missing file ' + u.path)
            return route.abort()
        return route.fulfill(path=path)

    context.route('**/*', load)
    page = context.new_page()
    page.set_default_timeout(8000)
    page.on('pageerror', lambda error: failures.append(str(error)))
    results = {}
    for path in pages:
        page.goto(ORIGIN + path)
        if original:
            # Next loads the enhancement script after hydration.
            page.wait_for_function("() => !!document.querySelector('script[src^=\"/wastebins-live.js\"]')")
        page.evaluate('document.fonts.ready')
        state = {}
        if page.locator('.qcard a.qcta').count():
            state['cards'] = page.evaluate(CARD)
        if page.locator('.faq button.q').count():
            state['faq'] = page.evaluate(FAQ)
            page.wait_for_function("() => document.querySelectorAll('#sizes-grid .sizerow').length === 5")
            state['sizes'] = page.locator('#sizes-grid .sizerow').evaluate_all(
                r"""items => items.map(el => [el.textContent.replace(/\s+/g,' ').trim(),
                       el.getAttribute('href'), el.querySelector('img').getAttribute('src')])""")
        if path == '/':
            page.wait_for_function("() => document.querySelectorAll('#cities-grid a').length === 16")
            state['cities'] = page.locator('#cities-grid a').evaluate_all(
                "items => items.map(el => [el.querySelector('.c').textContent, el.getAttribute('href')])")
        if path == '/buy-dumpster':
            selector = page.locator('#breakeven-calculator')
            states = state['break_even'] = []
            for count, amount in [('1','299'), ('12','649'), ('52','1199')]:
                selector.locator('input').first.fill(count)
                selector.locator('input').last.fill(amount)
                for index in range(5):
                    selector.locator('button').nth(index).evaluate('el => el.click()')
                    page.evaluate('new Promise(resolve => requestAnimationFrame(resolve))')
                    states.append([' '.join(selector.inner_text().split()),
                                   selector.locator('a.qcta').get_attribute('href')])
        if path == '/rent-vs-buy-dumpster':
            selector = page.locator('section:has(#rentals-per-year)')
            states = state['comparison'] = []
            for values in [(12,649,5,8900), (1,500,2,6000), (6,500,2,6000), (6,500,3,6000)]:
                for n, value in enumerate(values):
                    selector.locator('input').nth(n).fill(str(value))
                states.append(' '.join(selector.inner_text().split()))
        if 'lane=' in path:
            if path.startswith('/quote'):
                page.wait_for_function("() => document.querySelector('input[name=lane]').value === 'buy'")
            state['preset'] = page.locator('form').evaluate(
                "f => ['lane','size','city'].map(name => f.elements.namedItem(name).value)")
        if not state:
            raise RuntimeError('No tested controls on ' + path)
        results[path] = state
    context.close()
    if failures:
        raise RuntimeError(failures[:10])
    return results, blocked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('export', type=Path, help='Built site directory')
    parser.add_argument('--channel', default='chrome')
    args = parser.parse_args()
    rows = {r['url']: r for r in map(json.loads, (ROOT/'archive/responses.jsonl').read_text().splitlines())
            if r['status'] == 200}
    cities = sorted('/' + p.parent.relative_to(ROOT / 'site').as_posix()
                    for p in (ROOT/'site').glob('*/dumpster-rental/index.html')
                    if 'aria-controls="city-faq-a-0"' in p.read_text())
    if len(cities) != 60:
        raise ValueError('Expected 60 active city accordions')
    pages = ['/', '/fr', '/buy-dumpster', '/rent-vs-buy-dumpster',
             '/quote?lane=buy&size=20&city=toronto', '/fr/soumission?lane=buy&size=20'] + cities
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            channel=args.channel, headless=True,
            args=['--disable-background-networking', '--disable-background-timer-throttling',
                  '--host-resolver-rules=MAP * ~NOTFOUND', '--proxy-server=http://127.0.0.1:1'])
        original, denied = read_ui(browser, rows, pages)
        restored, unexpected = read_ui(browser, rows, pages, args.export.resolve())
        version = browser.version
        report(original, restored, denied, unexpected, version)
        browser.close()


def report(original, restored, denied, unexpected, version):
    if unexpected:
        raise RuntimeError(dict(unexpected))
    totals = Counter()
    digests = {}
    for path, states in original.items():
        for name, values in states.items():
            if restored[path].get(name) != values:
                raise ValueError((path, name, values, restored[path].get(name)))
            totals[name] += len(values) if name != 'preset' else 1
        digests[path] = hashlib.sha256(json.dumps(states, sort_keys=True).encode('utf8')).hexdigest()
    print(json.dumps(dict(chrome=version, pages=len(original), matched=totals,
        original_blocked_by_resource_type=denied, export_blocked_by_resource_type=unexpected,
        source='Original captured app and rebuilt export, both served from disk in isolated Chrome contexts',
        digest='SHA-256 of sorted JSON for each matched state set', sha256=digests), indent=2), flush=True)


if __name__ == '__main__':
    main()
