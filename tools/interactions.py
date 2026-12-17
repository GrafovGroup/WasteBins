#!/usr/bin/env python3
"""Exercise the reconstructed client with synthetic data. Never targets production."""
import argparse
import json
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright


def run(browser, base, width, height):
    checks, problems = [], []
    context = browser.new_context(viewport={'width': width, 'height': height},
                                  reduced_motion='reduce', service_workers='block')
    requests = 0

    def guard(route):
        nonlocal requests
        req = route.request
        if (req.method != 'GET' or not req.url.startswith(base + '/')
                or 'SYNTHETIC-LOCAL-PREVIEW' in req.url):
            problems.append([req.method, req.url])
            return route.abort()
        requests += 1
        return route.continue_()

    context.route('**/*', guard)
    page = context.new_page()
    page.set_default_timeout(7000)
    page.on('pageerror', lambda error: problems.append(str(error)))
    page.on('response', lambda res: problems.append([res.status, res.url]) if res.status >= 400 else None)
    page.on('console', lambda msg: problems.append(msg.text) if msg.type == 'error' else None)
    find = page.locator

    def visit(path):
        response = page.goto(base + path)
        assert response.ok, (response.status, path)
        page.evaluate('document.fonts.ready')
        assert page.url.startswith(base + '/')
        assert find('script[src*="interface.js"]').count(), 'Expected the reconstructed frontend'

    def click(selector):
        item = find(selector)
        item.evaluate("node => node.scrollIntoView({block:'center',behavior:'instant'})")
        item.click()

    def field(key, value):
        find('form [name=' + key + ']').fill(value)

    def submit():
        assert page.url.startswith(base + '/')
        assert not find('form[action*="api"]').count()
        click('form button[type=submit]')

    def fill_contact():
        field('name', 'Preview Tester')
        field('email', 'preview@example.invalid')

    def fill_quote(fr):
        fill_contact()
        field('address', '123 Example Street')
        field('city', 'Montréal' if fr else 'Toronto')
        find('select[name=province]').select_option('QC' if fr else 'ON')
        field('postal_code', 'H2X 1Y4')
        field('details', 'Synthetic recovery check only.')

    def offline_status(fr):
        assert find('form [role=alert]').count() == 0
        expected = 'Aucun envoi' if fr else 'Nothing was sent'
        assert expected in find('.preview-status').inner_text()

    for fr in [False, True]:
        lang = 'FR' if fr else 'EN'
        visit('/fr' if fr else '/')
        if not fr:
            assert find('#cities-grid .citycard').count() == 16
            assert find('#cities-grid a').first.get_attribute('href') == '/toronto/dumpster-rental'
            checks.append('16 home city cards')
        if width > 1350:
            groups = find('.has-submenu')
            assert groups.count() == 6
            for n in range(6):
                group = groups.nth(n)
                group.locator(':scope > a').first.hover()
                assert group.locator('.submenu').is_visible()
                assert group.locator('.submenu a').count()
            page.mouse.move(2, height-5)
            checks.append(lang + ' 6 hover menus')
        else:
            find('.hamburger').click()
            find('[role=dialog]:not([inert])').wait_for()
            assert find('[data-close]').evaluate('el => el === document.activeElement')
            for n in range(6):
                click('[aria-controls="mm-sec-%s"]' % n)
                assert find('#mm-sec-%s' % n).is_visible()
                assert find('[id^=mm-sec-]:not([hidden])').count() == 1
            page.keyboard.press('Escape')
            assert find('[role=dialog][inert]').count()
            find('.hamburger').click()
            find('[data-close]').click()
            assert find('.hamburger').get_attribute('aria-expanded') == 'false'
            checks.append(lang + ' mobile drawer, 6 sections, Escape and close')
        click('.qtoggle button:last-child')
        click('.qopts button:last-child')
        assert ('8 900 $' if fr else '$8,900') in find('.qopt.sel .from').inner_text()
        assert find('.qcard a.qcta').get_attribute('href').endswith('?lane=buy&size=20')
        click('.qtoggle button:first-child')
        assert '519' in find('.qopt.sel .from').inner_text()
        checks.append(lang + ' buy/rent price and quote link')
        details = find('details').first
        details.locator('summary').evaluate("node => node.scrollIntoView({block:'center'})")
        details.locator('summary').click()
        assert details.evaluate('d => d.open')
        checks.append(lang + ' native FAQ')
        if width < 760:
            page.evaluate('scrollTo(0,0)')
            if fr:
                # The French drawer includes a language switch at the end.
                find('.hamburger').click()
                link = find('[role=dialog] a[href="/"]').last
            else:
                find('.hamburger').click()
                link = find('[role=dialog] a[href="/fr"]').last
        else:
            link = find('.locale-switch')
        link.click()
        page.wait_for_url(base + ('/' if fr else '/fr*'))
        checks.append(lang + ' language navigation')

        visit('/fr/nous-joindre' if fr else '/contact')
        submit()
        assert find('form [role=alert]').count() == 3
        fill_contact()
        field('phone', '111')
        field('message', 'Synthetic test contact message.')
        submit()
        assert find('#c-phone-error').count()
        field('phone', '+1 416 555 0110')
        submit()
        offline_status(fr)
        checks.append(lang + ' contact required fields, invalid phone and offline result')

    visit('/toronto/dumpster-rental')
    click('.qtoggle button:last-child')
    click('.qopts button:first-child')
    assert find('.qcard a.qcta').get_attribute('href') == '/quote?lane=buy&size=10&city=toronto'
    click('.qtoggle button:first-child')
    assert '$369' in find('.qopt.sel .from').inner_text()
    for n in range(5):
        selector = '[aria-controls=city-faq-a-%s]' % n
        if n == 0:
            click(selector)
            assert not find('#city-faq-a-0').is_visible()
        click(selector)
        assert find('#city-faq-a-%s' % n).is_visible()
        assert find('[id^=city-faq-a-]:not([hidden])').count() == 1
    assert '$549' in find('#city-faq-a-4').inner_text()
    assert find('#sizes-grid .sizerow').count() == 5
    assert '$419' in find('#sizes-grid .sizerow').nth(1).inner_text()
    checks.append('Toronto local prices, city parameter and all 5 FAQ states')

    visit('/quote?lane=buy&size=30&city=toronto')
    assert find('input[name=lane]').input_value() == 'buy'
    assert find('input[name=size]').input_value() == '30'
    assert find('input[name=city]').input_value() == ''
    assert find('.qprog > div').count() == 3
    click('.qtoggle button:first-child')
    assert find('.qprog > div').count() == 4
    visit('/quote')
    submit()
    assert find('form [role=alert]').count() == 8
    fill_quote(False)
    click('.qsizes button:last-child')
    assert find('input[name=size]').input_value() == 'unsure'
    field('phone', '911')
    submit()
    assert find('#q-postal-error').count() and find('#q-phone-error').count()
    field('postal_code', 'm5v-1a1')
    field('phone', '4165550100')
    submit()
    offline_status(False)
    checks.append('EN quote presets, progress, sizes, province/postal and phone checks, offline result')

    visit('/fr/soumission?lane=buy&size=20')
    assert find('[name=lane]:checked').input_value() == 'rent'
    assert find('[name=size]:checked').count() == 0
    assert not find('form').evaluate('f => f.checkValidity()')
    fill_quote(True)
    find('[name=lane][value=buy]').check()
    find('[name=size][value="20"]').check()
    field('phone', '123')
    submit()
    assert find('#phone-error').count()
    field('phone', '(514) 555-0100')
    submit()
    offline_status(True)
    assert find('#phone').input_value() == '+15145550100'
    checks.append('FR native requirements, lane, size, phone normalization and offline result')

    visit('/buy-dumpster')
    widget = find('#breakeven-calculator')
    assert '$30,040' in widget.inner_text()
    click('#breakeven-calculator button:last-child')
    assert '$14,200' in widget.inner_text()
    widget.locator('input').first.fill('1')
    widget.locator('input').last.fill('299')
    assert '$12,705 more' in widget.inner_text() and '570 mo' in widget.inner_text()
    assert widget.locator('a.qcta').get_attribute('href') == '/quote?lane=rent&size=40'
    widget.locator('input').first.fill('52')
    assert widget.locator('a.qcta').get_attribute('href') == '/quote?lane=buy&size=40'
    assert '11 mo' in widget.inner_text()
    checks.append('Break-even sliders, size, negative savings and CTA reversal')

    visit('/rent-vs-buy-dumpster')
    result = find('section:has(#rentals-per-year)')
    assert 'Buying saves $30,040' in result.inner_text()
    for name, value in [('rentals-per-year','1'), ('cost-per-rental','500'),
                        ('purchase-price','6000'), ('years','2')]:
        find('#' + name).fill(value)
    assert 'Renting is cheaper by $5,000' in result.inner_text() and '144 months' in result.inner_text()
    find('#rentals-per-year').fill('6')
    assert 'Renting is cheaper by $0' in result.inner_text()
    find('#years').fill('3')
    assert 'Buying saves $3,000' in result.inner_text()
    checks.append('Four-field buy/rent comparison, tie and both outcomes')

    visit('/track')
    assert 'Offline demo' in find('.preview-demo').inner_text()
    field('id', 'SYNTHETIC-LOCAL-PREVIEW')
    submit()
    page.wait_for_url(base + '/track/sample')
    assert not urlsplit(page.url).query
    checks.append('Tracking form opens the sample without transmitting the typed ID')
    assert find('.track-map svg').count()
    if width < 760:
        find('.hamburger').click()
        assert find('.nav-links').is_visible()
        page.keyboard.press('Escape')
        assert not find('.nav-links').is_visible()
        find('.sticky-cta-bar.is-visible').wait_for()
        assert find('.scb-quote').get_attribute('tabindex') == '0'
        checks.append('Mobile tracking demo navigation and sticky quote CTA')

    page.emulate_media(reduced_motion='no-preference')
    visit('/buy-dumpster#breakeven-calculator')
    page.wait_for_function("""() => {
      const r=document.querySelector('#breakeven-calculator').getBoundingClientRect();
      return r.top > 40 && r.top < 125 && !!document.querySelector('nav.top.scrolled');
    }""")
    # Lazy product photos can expand this page after the first scroll.
    page.evaluate("""async () => {
      await Promise.all(Array.from(document.images, img => {img.loading = 'eager'; return img.decode()}));
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      window.scrollTo(0, document.body.scrollHeight);
    }""")
    page.wait_for_function("() => document.querySelector('footer').getBoundingClientRect().bottom < innerHeight + 2")
    assert find('.rv:not(.in)').count() == 0
    checks.append('Animated hash navigation, reveal effects, scrolled header and reachable footer')
    context.close()
    if problems:
        raise RuntimeError(problems)
    return dict(width=width, height=height, local_requests=requests, checks=checks, errors=problems)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', help='Root of the offline preview, e.g. http://127.0.0.1:8787')
    parser.add_argument('--channel', default='chrome', help='Use chromium for a Playwright-installed browser')
    args = parser.parse_args()
    base = args.base.rstrip('/')
    url = urlsplit(base)
    if (url.scheme != 'http' or url.hostname not in ('localhost', '127.0.0.1', '::1')
            or url.username or url.password or url.path or url.query or url.fragment):
        parser.error('For safety, the preview URL must be an HTTP loopback origin.')
    if not __debug__:
        parser.error('Run with assertions enabled.')
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=args.channel, headless=True)
        outcomes = [run(browser, base, w, h) for w, h in [(1600, 1000), (390, 844)]]
        print(json.dumps(dict(browser=browser.version, outcomes=outcomes), ensure_ascii=False, indent=2))
        browser.close()


if __name__ == '__main__':
    main()
