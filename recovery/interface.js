/* Offline controls for the Wastebins.ca public capture.
   No framework, server, storage, telemetry or network API is used here. */
(() => {
  'use strict';
  const one = (selector, root = document) => root.querySelector(selector);
  const all = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const byId = id => document.getElementById(id);
  const fr = /^\/fr(?:\/|$)/.test(location.pathname);
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const params = new URLSearchParams(location.search);
  const purchase = {10: 5900, 14: 6850, 20: 8900, 30: 11400, 40: 14200};
  const dollars = value => '$' + value.toLocaleString('en-CA');

  function navigation() {
    const toggle = one('button.hamburger');
    if (!toggle) return;
    const panel = one('[role=dialog]');
    const trigger = (node, show) => node.setAttribute('aria-expanded', String(show));
    if (!panel) {
      // The sample tracking page has a plain nav and no menu dialog.
      const links = one('.nav-links');
      if (!links) return;
      const show = open => {
        trigger(toggle, open);
        links.classList.toggle('sample-menu-open', open);
      };
      toggle.addEventListener('click', () => show(toggle.getAttribute('aria-expanded') !== 'true'));
      document.addEventListener('keydown', e => { if (e.key === 'Escape') show(false); });
      return;
    }
    const backdrop = panel.previousElementSibling;
    const close = one('[data-close]', panel);
    const previousOverflow = document.body.style.overflow;
    panel.id = 'mobile-menu';
    const show = open => {
      trigger(toggle, open);
      document.body.style.overflow = open ? 'hidden' : previousOverflow;
      panel.inert = !open;
      panel.style.transform = open ? 'translateX(0)' : 'translateX(100%)';
      panel.style.boxShadow = open ? '-12px 0 32px rgba(0,0,0,.25)' : 'none';
      backdrop.setAttribute('aria-hidden', String(!open));
      backdrop.style.opacity = open ? '1' : '0';
      backdrop.style.pointerEvents = open ? 'auto' : 'none';
      (open ? close : toggle).focus({preventScroll: true});
    };
    toggle.addEventListener('click', () => show(true));
    close.addEventListener('click', () => show(false));
    backdrop.addEventListener('click', () => show(false));
    document.addEventListener('keydown', e => {
      if (e.key === 'Escape' && !panel.inert) show(false);
    });
    panel.addEventListener('click', e => {
      if (e.target.closest('a')) show(false);
    });
    const sections = all('button[aria-controls]', panel);
    for (const item of sections) {
      item.addEventListener('click', () => {
        for (const button of sections) {
          const content = byId(button.getAttribute('aria-controls'));
          const expanded = item === button && content.hidden;
          trigger(button, expanded);
          content.hidden = !expanded;
          content.style.padding = expanded ? '4px 0 16px' : '0';
          one('svg', button).style.transform = expanded ? 'rotate(180deg)' : 'rotate(0)';
        }
      });
    }
  }

  function accordions() {
    const buttons = all('button[aria-controls^="city-faq-a-"]');
    for (const current of buttons) {
      current.addEventListener('click', () => {
        for (const button of buttons) {
          const answer = byId(button.getAttribute('aria-controls'));
          const expanded = current === button && answer.hidden;
          button.setAttribute('aria-expanded', String(expanded));
          answer.hidden = !expanded;
          one('[aria-hidden]', button).textContent = expanded ? '–' : '+';
        }
      });
    }
  }

  function quoteCard(card) {
    const options = all('button.qopt', card);
    if (!options.length) return; // French city cards use plain links.
    const toggles = all('.qtoggle button', card);
    const call = one('a.qcta', card);
    const form = one('form', card);
    const sizes = ['10', '14', '20', '30', '40', 'unsure'];
    const rentalPrices = options.map(button => one('.from', button).textContent);
    const valid = sizes.includes(params.get('size'));
    let size = form ? (valid ? params.get('size') : '') : '14';
    let lane = form && params.get('lane') === 'buy' ? 'buy' : 'rent';
    function draw() {
      const buying = lane === 'buy';
      toggles.forEach((button, i) => {
        button.classList.toggle('on', i === Number(buying));
        button.setAttribute('aria-pressed', String(i === Number(buying)));
      });
      options.forEach((button, i) => {
        const active = sizes[i] === size;
        button.classList.toggle('sel', active);
        button.setAttribute(form ? 'aria-checked' : 'aria-pressed', String(active));
        if (!form) {
          const price = purchase[sizes[i]];
          const formatted = fr ? 'dès ' + price.toLocaleString('en-CA').replace(',', ' ') + ' $'
                              : 'from ' + dollars(price);
          one('.from', button).textContent = buying ? formatted : rentalPrices[i];
        }
      });
      if (form) {
        const progress = one('.qprog', card);
        if (buying && progress.childElementCount === 4) progress.lastElementChild.remove();
        if (!buying && progress.childElementCount === 3) progress.append(document.createElement('div'));
        one('.qstep-eyebrow', card).textContent = buying ? 'Step 1 of 3 · Delivery address' : 'Step 1 of 4 · Job address';
        one('.qtitle', card).textContent = buying ? 'Where should we ship the bin?' : 'Where is the bin going?';
        form.elements.namedItem('lane').value = lane;
        form.elements.namedItem('size').value = size;
      } else {
        call.setAttribute('href', call.getAttribute('href').replace(/lane=\w+/, 'lane=' + lane)
                                                        .replace(/size=\d+/, 'size=' + size));
      }
    }
    toggles.forEach((button, i) => button.addEventListener('click', () => {
      lane = i === 0 ? 'rent' : 'buy';
      draw();
    }));
    options.forEach((button, i) => button.addEventListener('click', () => {
      size = sizes[i];
      if (form) clearError(byId('q-size'));
      draw();
    }));
    if (form) draw();
  }

  function phoneNumber(value) {
    const clean = value.replace(/[^\d+]/g, '');
    const digits = clean.replace(/\D/g, '');
    if (clean.startsWith('+')) return digits.length >= 8 && digits.length <= 15 ? '+' + digits : '';
    if (digits.length === 10) return '+1' + digits;
    return /^1\d{10}$/.test(digits) ? '+' + digits : '';
  }
  function clearError(field) {
    byId(field.id + '-error')?.remove();
    field.removeAttribute('aria-invalid');
    field.removeAttribute('aria-describedby');
  }
  function validate(form) {
    const contact = !!one('[name=message]', form);
    const native = !form.noValidate;
    const value = name => form.elements.namedItem(name).value.trim();
    let first;
    function invalid(id, text) {
      const field = byId(id);
      if (!first) first = field;
      const error = document.createElement('div');
      error.id = id + '-error';
      field.setAttribute('aria-invalid', 'true');
      field.setAttribute('aria-describedby', error.id);
      error.setAttribute('role', 'alert');
      error.className = 'preview-error';
      error.textContent = text;
      const after = id === 'q-province' || id === 'q-postal' ? field.parentElement.parentElement : field;
      after.after(error);
    }
    for (const field of all('[aria-invalid]', form)) clearError(field);
    const prefix = contact ? 'c-' : 'q-';
    const number = phoneNumber(value('phone'));
    if (native) {
      // French quote relies on browser validity checking plus a custom phone check.
      if (value('phone') && !number) invalid('phone', 'Veuillez entrer un numéro de téléphone valide.');
      else if (number) byId('phone').value = number;
    } else {
      if (!value('name')) invalid(prefix + 'name', fr ? 'Merci d’indiquer votre nom.' : 'Please enter your name.');
      if (!contact) {
        const province = value('province');
        const postal = value('postal_code').toUpperCase();
        const valid = /^[ABCEGHJ-NPRSTVXY]\d[ABCEGHJ-NPRSTV-Z][ -]?\d[ABCEGHJ-NPRSTV-Z]\d$/.test(postal);
        const map = {A:'NL',B:'NS',C:'PE',E:'NB',G:'QC',H:'QC',J:'QC',K:'ON',L:'ON',M:'ON',
                     N:'ON',P:'ON',R:'MB',S:'SK',T:'AB',V:'BC',X:'NT',Y:'YT'};
        if (value('address').length < 5) invalid('q-address', 'Please enter a full street address.');
        if (!value('city')) invalid('q-city', 'Please enter the city.');
        if (!province) invalid('q-province', 'Please pick the province.');
        if (!valid) invalid('q-postal', 'Please enter a valid postal code, e.g. M5V 1A1.');
        else if (province && map[postal[0]] !== province)
          invalid('q-postal', 'That postal code is not in the province you picked — please check both.');
        if (!value('size')) invalid('q-size', "Please pick a bin size — choose “Not sure” and we'll advise.");
      }
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value('email')))
        invalid(prefix + 'email', fr ? 'Merci d’indiquer un courriel valide.' : 'Please enter a valid email address.');
      if (value('phone') && !number)
        invalid(prefix + 'phone', fr ? 'Merci d’indiquer un numéro valide.' : 'Please enter a valid phone number.');
      const message = contact ? 'message' : 'details';
      if (value(message).length < 10)
        invalid(prefix + message, fr ? 'Merci de décrire votre besoin en au moins 10 caractères.'
                                    : 'Please add a few details (at least 10 characters).');
    }
    if (first) {
      first.scrollIntoView({behavior: reduced ? 'auto' : 'smooth', block: 'center'});
      if (native) first.focus();
      return;
    }
    const status = document.createElement('div');
    status.setAttribute('role', 'status');
    status.tabIndex = -1;
    status.className = 'preview-status';
    status.textContent = fr ? 'Aperçu hors ligne. Champs validés. Aucun envoi ni enregistrement.'
                            : 'Offline preview. Fields validated. Nothing was sent or saved.';
    form.append(status);
    status.focus();
  }
  // Block every submission first, even if later enhancements fail.
  document.addEventListener('submit', event => {
    event.preventDefault();
    const form = event.target;
    const tracking = one('input[name=id]', form);
    if (tracking) {
      tracking.value = '';
      location.assign('/track/sample');
      return;
    }
    one('.preview-status', form)?.remove();
    validate(form);
  }, true);
  for (const form of document.forms) {
    const tracking = one('input[name=id]', form);
    if (tracking) {
      tracking.autocomplete = 'off';
      const notice = document.createElement('p');
      notice.className = 'preview-demo';
      notice.id = 'tracking-preview';
      notice.textContent = 'Offline demo only. Leave the ID blank to open the sample. No tracking lookup is performed.';
      tracking.setAttribute('aria-describedby', notice.id);
      form.after(notice);
      continue;
    }
    form.addEventListener('input', event => {
      one('.preview-status', form)?.remove();
      clearError(event.target);
      if (event.target.id === 'q-province') clearError(byId('q-postal'));
    });
    form.addEventListener('click', event => {
      if (event.target.closest('.qopt')) one('.preview-status', form)?.remove();
    });
  }

  function comparison() {
    const field = byId('rentals-per-year');
    if (!field) return;
    const fields = field.parentElement.parentElement;
    const results = fields.nextElementSibling;
    const [total, price, months] = all('strong', results);
    const update = () => {
      const [bins, rental, years, purchase] = all('input', fields).map(input => Number(input.value) || 0);
      const annual = bins * rental;
      const delta = annual * years - purchase;
      results.children[1].textContent = delta > 0 ? 'BUY' : 'RENT';
      results.children[2].textContent = delta > 0
        ? 'Buying saves ' + dollars(delta) + ' CAD over ' + years + ' years.'
        : 'Renting is cheaper by ' + dollars(Math.abs(delta)) + ' CAD.';
      total.textContent = dollars(annual * years);
      price.textContent = dollars(purchase);
      months.textContent = (annual > 0 ? Math.ceil(purchase / (annual / 12)) : 999) + ' months';
    };
    fields.addEventListener('input', update);
  }

  function breakeven() {
    const calculator = byId('breakeven-calculator');
    if (!calculator) return;
    const [bins, rental] = all('input[type=range]', calculator);
    const [quantity, rate, size] = all('label', calculator);
    const choices = all('button', size);
    const summary = size.nextElementSibling;
    const metrics = all(':scope > div > div:last-child', summary);
    const result = summary.nextElementSibling;
    const quote = one('a.qcta', calculator);
    let yards = 20;
    function update() {
      const annual = bins.valueAsNumber * rental.valueAsNumber;
      const cost = purchase[yards];
      const months = Math.ceil(cost / (annual / 12));
      const buy = months < 24;
      const savings = annual * 5 - cost;
      one('strong', quantity).textContent = bins.value;
      one('strong', rate).textContent = '$' + rental.value;
      for (const button of choices) {
        const selected = parseInt(button.textContent, 10) === yards;
        button.setAttribute('aria-pressed', String(selected));
        button.style.background = selected ? 'var(--primary)' : 'transparent';
        button.style.color = selected ? '#fff' : 'var(--ink)';
        button.style.borderColor = selected ? 'var(--primary)' : 'var(--line)';
      }
      size.lastElementChild.textContent = yards + '-yard' + (yards === 20 ? ' · most ordered' : '') + ' · purchase ' + dollars(cost);
      metrics[0].textContent = dollars(annual);
      metrics[1].textContent = months + ' mo';
      metrics[2].textContent = dollars(annual * 5);
      metrics[3].textContent = dollars(Math.abs(savings)) + (savings < 0 ? ' more' : '');
      metrics[3].style.color = savings > 0 ? 'var(--accent)' : '#fff';
      result.style.background = buy ? 'rgba(244,106,31,.08)' : 'rgba(15,39,64,.05)';
      result.style.borderLeftColor = buy ? 'var(--accent)' : 'var(--mute)';
      const [count, time] = all('strong', result);
      count.textContent = bins.value + ' hauls/year';
      time.textContent = months + ' months';
      result.replaceChildren('At ', count, buy ? ' you break even in ' : ' break-even is ', time,
        buy ? '. Buying makes sense.' : '. Renting is probably the right call until volume picks up.');
      quote.setAttribute('href', '/quote?lane=' + (buy ? 'buy' : 'rent') + '&size=' + yards);
      quote.replaceChildren(buy ? 'Quote the ' + yards + '-yard for purchase' : 'Quote a ' + yards + '-yard rental', one('svg', quote));
    }
    for (const button of choices) {
      button.addEventListener('click', () => {
        yards = parseInt(button.textContent, 10);
        update();
      });
    }
    calculator.addEventListener('input', update);
  }

  navigation();
  accordions();
  all('.qcard').forEach(quoteCard);
  comparison();
  breakeven();

  // The archived module supplies these default cards on English city pages.
  const SIZES = [
    { yd: 10, name: '10-Yard Roll-Off Dumpster', dims: '12′ × 8′ × 3.5′', weight: '1 ton incl.', loads: '~3 pickup loads',
      use: 'Bathroom reno · small basement', from: 349, href: '/10-yard-dumpster-rental',
      desc: 'Our most compact roll-off. The 10-yard bin tucks into a single parking space and handles bathroom renovations, small basement clean-outs, and roughly three pickup-truck loads of debris — with one tonne of disposal already built into the flat rate.' },
    { yd: 14, name: '14-Yard Roll-Off Dumpster', dims: '14′ × 8′ × 4.5′', weight: '1.5 ton incl.', loads: '~4 pickup loads',
      use: 'Kitchen tear-out · garage', from: 419, href: '/14-yard-dumpster-rental',
      desc: 'The mid-compact workhorse. A 14-yard roll-off swallows a full kitchen tear-out or a packed garage clear-out — about four pickup loads — while staying narrow enough for a standard residential driveway.' },
    { yd: 20, name: '20-Yard Roll-Off Dumpster', dims: '20′ × 8′ × 4.5′', weight: '2 ton incl.', loads: '~6 pickup loads',
      use: 'Whole-home cleanout', from: 519, featured: true, href: '/20-yard-dumpster-rental',
      desc: 'Our most-rented size. The 20-yard roll-off is the whole-home cleanout bin — flooring, furniture, and renovation debris from an entire house, around six pickup loads, with two tonnes of disposal included.' },
    { yd: 30, name: '30-Yard Roll-Off Dumpster', dims: '22′ × 8′ × 6′', weight: '3 ton incl.', loads: '~9 pickup loads',
      use: 'Roof tear-off · large reno', from: 649, href: '/30-yard-dumpster-rental',
      desc: 'Built for big builds. A 30-yard roll-off takes roof tear-offs, large additions, and major renovation projects in stride, handling roughly nine pickup loads of mixed construction debris.' },
    { yd: 40, name: '40-Yard Roll-Off Dumpster', dims: '22′ × 8′ × 8′', weight: '4 ton incl.', loads: '~12 pickup loads',
      use: 'Commercial · demolition', from: 799, href: '/40-yard-dumpster-rental',
      desc: 'Our largest container. The 40-yard roll-off is the commercial and demolition bin — maximum volume for new construction, full site clear-outs, and bulky lightweight waste, about twelve pickup loads in a single haul.' },
  ];
  const sizesGrid = document.getElementById('sizes-grid');
  // Enhance-only: if the grid is already server-rendered (has cards), leave it.
  // Products must never depend on this script running — they ship in the HTML.
  if (sizesGrid && sizesGrid.children.length === 0) {
    sizesGrid.innerHTML = SIZES.map((s, i) => `
      <a class="sizerow${s.featured ? ' featured' : ''}${i % 2 ? ' reverse' : ''} rv rv-d${i % 3}" href="${s.href || `/${s.yd}-yard-dumpster-rental`}" data-interactive>
        <div class="sizerow-media" style="display:flex;align-items:center;justify-content:center;padding:6px 10px;box-sizing:border-box;background:#fff;">
          ${s.featured ? '<div class="pop">Most rented</div>' : ''}
          <img src="${s.img || `/images/products/roll-off-${s.yd}.webp?v=3`}" alt="${s.yd}-yard roll-off dumpster — Wastebins.ca rental fleet" loading="lazy" style="width:100%;height:100%;object-fit:contain;display:block;">
        </div>
        <div class="sizerow-body">
          <div class="sizerow-head">
            <div class="yd"><span class="n">${s.yd}</span><span class="u">yd</span></div>
            <h3>${s.name}</h3>
          </div>
          <p class="sizerow-desc">${s.desc}</p>
          <div class="sizerow-meta">
            <span>${s.dims}</span><span>${s.weight}</span><span>${s.loads}</span><span class="use">${s.use}</span>
          </div>
          <div class="sizerow-foot">
            <span class="price"><span class="lbl">from</span><span class="v">$${s.from}</span></span>
            <span class="cta">View ${s.yd}-yard rental<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M5 12h14M12 5l7 7-7 7"/></svg></span>
          </div>
        </div>
      </a>
    `).join('');
  }

  // Reviewed city cards and stars from wastebins-live.js.
  // Page may override via window.__CITIES = [{name, slug}, …]
  // Default = the 16 markets shown on the homepage cities grid.
  // Each entry MUST map to a real route at /<slug>/dumpster-rental — verified live.
  const CITIES = [
    { name: 'Toronto',      slug: 'toronto' },
    { name: 'Vancouver',    slug: 'vancouver' },
    { name: 'Calgary',      slug: 'calgary' },
    { name: 'Edmonton',     slug: 'edmonton' },
    { name: 'Ottawa',       slug: 'ottawa' },
    { name: 'Montréal',     slug: 'montreal' },
    { name: 'Winnipeg',     slug: 'winnipeg' },
    { name: 'Hamilton',     slug: 'hamilton' },
    { name: 'Mississauga',  slug: 'mississauga' },
    { name: 'Halifax',      slug: 'halifax' },
    { name: 'Québec',       slug: 'quebec-city' },
    { name: 'London',       slug: 'london-on' },
    { name: 'Surrey',       slug: 'surrey' },
    { name: 'Kitchener',    slug: 'kitchener' },
    { name: 'Burnaby',      slug: 'burnaby' },
    { name: 'Saskatoon',    slug: 'saskatoon' },
  ];
  const citiesGrid = document.getElementById('cities-grid');
  if (citiesGrid) {
    citiesGrid.innerHTML = CITIES.map((c, i) => `
      <a class="citycard rv rv-d${i % 5}" href="/${c.slug}/dumpster-rental" data-interactive>
        <div>
          <div class="c">${c.name}</div>
          <div class="sd">Same-day</div>
        </div>
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
      </a>
    `).join('');
  }

  // Fill in review stars
  document.querySelectorAll('.review .stars').forEach(el => {
    el.innerHTML = Array.from({ length: 5 }).map(() => `
      <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>
    `).join('');
  });

  // StickyQuoteCTA measures actual on-screen sections, including transformed ones.
  const content = byId('scroll-content');
  const sticky = one('.sticky-cta-bar');
  const targets = Array.from(new Set(
    all('a[href*="/quote"], a[href*="/soumission"], .qcard', content || byId('main') || document.body)
      .filter(el => !el.closest('header, nav.top, .sticky-cta-bar'))
      .map(el => el.closest('section') || el)
  ));
  let shown;
  function measureSticky() {
    if (!sticky) return;
    const visible = !targets.some(el => {
      const rect = el.getBoundingClientRect();
      return rect.height > 0 && rect.bottom > 0 && rect.top < innerHeight;
    });
    if (visible !== shown) {
      shown = visible;
      sticky.classList.toggle('is-visible', visible);
      sticky.setAttribute('aria-hidden', String(!visible));
      for (const link of all('a', sticky)) link.tabIndex = visible ? 0 : -1;
    }
  }
  if (reduced) {
    addEventListener('scroll', measureSticky, {passive: true});
    addEventListener('resize', measureSticky);
    measureSticky();
    return;
  }

  // Adapted from wastebins-live.js. Each route gets a fresh document, so no
  // history patch or client-router reset is needed. Preserve the original easing.
  const nav = one('nav.top');
  const dot = one('.cur-dot');
  const ring = one('.cur-ring');
  let current = scrollY;
  let x = innerWidth / 2, y = innerHeight / 2;
  let dx = x, dy = y, rx = x, ry = y;
  addEventListener('mousemove', event => {
    x = event.clientX;
    y = event.clientY;
    document.body.classList.remove('cur-hidden');
  });
  addEventListener('mouseleave', () => document.body.classList.add('cur-hidden'));
  for (const [selector, className] of [
    ['a, button, [data-interactive]', 'cur-hover'],
    ['nav.top, .submenu, .pcard, .hero-dark, .footer-dark', 'cur-on-dark'],
    ['input[type=text], textarea', 'cur-text']
  ]) {
    for (const element of all(selector)) {
      element.addEventListener('mouseenter', () => document.body.classList.add(className));
      element.addEventListener('mouseleave', () => document.body.classList.remove(className));
    }
  }
  const floating = all('[data-parallax], [data-parallax-float]').map(el => ({
    el,
    speed: el.hasAttribute('data-parallax') ? parseFloat(el.dataset.parallax) || 0.3
                                           : parseFloat(el.dataset.parallaxFloat) || 0.05
  }));
  const reveals = all('.rv:not(.in)').map(el => ({el}));
  function topOf(el) {
    let top = 0;
    while (el && el !== content) {
      top += el.offsetTop;
      el = el.offsetParent;
    }
    return top;
  }
  function measure() {
    if (content) document.body.style.height = content.scrollHeight + 'px';
    for (const item of [...floating, ...reveals]) {
      item.top = topOf(item.el);
      item.height = item.el.offsetHeight;
    }
  }
  measure();
  new ResizeObserver(measure).observe(content || document.body);
  addEventListener('load', measure);
  addEventListener('resize', measure);

  // Fixed #scroll-content prevents native scrolling to interior hash targets.
  if (content) {
    function jump() {
      let id;
      try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }
      const target = byId(id);
      if (target && content.contains(target)) scrollTo(0, Math.max(0, topOf(target) - 90));
    }
    addEventListener('hashchange', jump);
    addEventListener('load', jump);
    document.addEventListener('click', event => {
      const link = event.target.closest('a[href^="#"]');
      if (link && link.hash === location.hash) jump();
    });
    document.addEventListener('focusin', event => {
      if (!content.contains(event.target) || !event.target.matches(':focus-visible')) return;
      const rect = event.target.getBoundingClientRect();
      if (rect.top < 80 || rect.bottom > innerHeight - 80) scrollTo(0, topOf(event.target) - 110);
    });
  }

  function tick() {
    current += (scrollY - current) * 0.085;
    if (Math.abs(scrollY - current) < 0.05) current = scrollY;
    if (content) content.style.transform = 'translate3d(0,' + (-current) + 'px,0)';
    const center = current + innerHeight / 2;
    for (const item of floating) {
      const offset = (item.top + item.height / 2 - center) * item.speed;
      item.el.style.transform = 'translate3d(0,' + (-offset) + 'px,0)';
    }
    dx += (x - dx) * 0.18;
    dy += (y - dy) * 0.18;
    rx += (x - rx) * 0.10;
    ry += (y - ry) * 0.10;
    if (dot) dot.style.transform = 'translate3d(' + dx + 'px,' + dy + 'px,0) translate(-50%,-50%)';
    if (ring) ring.style.transform = 'translate3d(' + rx + 'px,' + ry + 'px,0) translate(-50%,-50%)';
    if (nav) nav.classList.toggle('scrolled', current > 60);
    for (let i = reveals.length - 1; i >= 0; i--) {
      if (reveals[i].top < current + innerHeight * 0.92) {
        reveals[i].el.classList.add('in');
        reveals.splice(i, 1);
      }
    }
    measureSticky();
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
})();
