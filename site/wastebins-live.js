/* wastebins-live.js — interaction layer for Wastebins — Live.html
   Smooth scroll · custom cursor · parallax · reveals.                  */

(() => {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ─── fill dynamic grids ─────────────────────────────────────── */
  // Page may pre-set window.__SIZES + window.__CITIES to override defaults
  // (e.g. the Toronto city page uses local pricing + neighborhood pills).
  const SIZES = window.__SIZES || [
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

  // Page may override via window.__CITIES = [{name, slug}, …]
  // Default = the 16 markets shown on the homepage cities grid.
  // Each entry MUST map to a real route at /<slug>/dumpster-rental — verified live.
  const CITIES = window.__CITIES || [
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

  if (reduce) return;  /* honor user preference: no effects */

  /* ─── smooth scroll ────────────────────────────────────────────────────
     `content` is `let` not `const` so SPA route-change handler can
     rebind it to the new page's #scroll-content node. */
  let content = document.getElementById('scroll-content');
  let target = 0, current = 0;
  const lerpAmt = 0.085;

  // Bail out of smooth-scroll setup on pages without #scroll-content wrapper
  // (industries, blog, legal, FR villes, etc.). Parallax + reveal effects
  // below still bind to whatever elements exist on the current page.
  if (content) {
    const setBodyHeight = () => { document.body.style.height = content.scrollHeight + 'px'; };
    setBodyHeight();
    new ResizeObserver(setBodyHeight).observe(content);
    window.addEventListener('load', setBodyHeight);
  }

  // Pre-collect parallax + reveal elements once. Re-collect on resize for safety.
  let parallaxBig = [];      /* big shifts: hero bg, pcard bg */
  let parallaxFloat = [];    /* small floats: cards, headline numbers */
  let revealItems = [];      /* .rv elements pending fire */
  const collectParallax = () => {
    parallaxBig = [...document.querySelectorAll('[data-parallax]')].map(el => ({
      el, speed: parseFloat(el.dataset.parallax) || 0.3,
      top: 0, h: 0,
    }));
    parallaxFloat = [...document.querySelectorAll('[data-parallax-float]')].map(el => ({
      el, speed: parseFloat(el.dataset.parallaxFloat) || 0.05,
      top: 0, h: 0,
    }));
    // IntersectionObserver doesn't fire for elements inside a position:fixed +
    // transformed ancestor (which scroll-content is). So we drive reveals from
    // the same RAF tick that drives scroll — reuse the offsetTop measurement.
    revealItems = [...document.querySelectorAll('.rv:not(.in)')].map(el => ({ el, top: 0, h: 0 }));
    measure();
  };
  const measure = () => {
    // We need offsetTop relative to scroll-content, but offsetTop already
    // walks up to the first positioned ancestor. scroll-content is fixed
    // (positioned), so offsetTop relative to it is what we want.
    const setRect = (item) => {
      let el = item.el, top = 0;
      while (el && el !== content) { top += el.offsetTop; el = el.offsetParent; }
      item.top = top;
      item.h = item.el.offsetHeight;
    };
    parallaxBig.forEach(setRect);
    parallaxFloat.forEach(setRect);
    revealItems.forEach(setRect);
  };
  collectParallax();
  window.addEventListener('resize', () => { if (content) { document.body.style.height = content.scrollHeight + 'px'; } measure(); });

  /* ─── SPA route-change self-heal ──────────────────────────────────
     Next App Router swaps page children without re-running this script.
     The closure variable `content` then points at a detached DOM node,
     `body.style.height` keeps the OLD page's height, and the new page
     renders offscreen (looks empty). Detect navigation via patched
     pushState/replaceState + popstate and re-bind to whatever is in
     the DOM now. Also re-collect parallax/reveal targets and re-wire
     hover on new interactive elements. ───────────────────────────── */
  const onRouteChange = () => {
    // Reset cursor state classes — SPA nav can leave them stuck.
    // If mouseleave fired on window during page swap, cur-hidden sticks
    // and cursor stays opacity:0 even after pointer is back over content.
    document.body.classList.remove('cur-hidden','cur-hover','cur-text','cur-on-dark');
    // Rebind to the new page's #scroll-content (different DOM node)
    content = document.getElementById('scroll-content');
    if (content) {
      document.body.style.height = content.scrollHeight + 'px';
      content.style.transform = 'translate3d(0, 0, 0)';
    } else {
      document.body.style.height = '';
    }
    // Scroll to top of new page
    window.scrollTo(0, 0);
    // Re-collect parallax + reveal targets from the new DOM
    collectParallax();
    // Re-wire hover-grow on new interactive elements (idempotent —
    // re-adding the same listener to the same node is a no-op in DOM)
    document.querySelectorAll('a, button, [data-interactive]').forEach(wireHover);
    // Re-wire dark-surface tracking
    document.querySelectorAll('nav.top, .submenu, .pcard, .hero-dark, .footer-dark').forEach(el => {
      el.addEventListener('mouseenter', () => document.body.classList.add('cur-on-dark'));
      el.addEventListener('mouseleave', () => document.body.classList.remove('cur-on-dark'));
    });
  };
  // Patch history methods to dispatch a custom event Next can't suppress
  ['pushState','replaceState'].forEach(m => {
    const orig = history[m];
    history[m] = function() {
      const r = orig.apply(this, arguments);
      window.dispatchEvent(new Event('wb:routechange'));
      return r;
    };
  });
  window.addEventListener('wb:routechange', () => setTimeout(onRouteChange, 60));
  window.addEventListener('popstate', () => setTimeout(onRouteChange, 60));

  // RAF loop
  const tick = () => {
    target = window.scrollY;
    current += (target - current) * lerpAmt;
    if (Math.abs(target - current) < 0.05) current = target;

    if (content) content.style.transform = `translate3d(0, ${-current}px, 0)`;

    // Apply parallax — distance from element center to viewport center.
    const vpCenter = current + window.innerHeight / 2;
    parallaxBig.forEach(p => {
      const elCenter = p.top + p.h / 2;
      const offset = (elCenter - vpCenter) * p.speed;
      p.el.style.transform = `translate3d(0, ${-offset}px, 0)`;
    });
    parallaxFloat.forEach(p => {
      const elCenter = p.top + p.h / 2;
      const offset = (elCenter - vpCenter) * p.speed;
      p.el.style.transform = `translate3d(0, ${-offset}px, 0)`;
    });

    // Cursor lerp
    cur.cx += (cur.tx - cur.cx) * 0.18;
    cur.cy += (cur.ty - cur.cy) * 0.18;
    cur.ring.cx += (cur.tx - cur.ring.cx) * 0.10;
    cur.ring.cy += (cur.ty - cur.ring.cy) * 0.10;
    if (dot) dot.style.transform  = `translate3d(${cur.cx}px, ${cur.cy}px, 0) translate(-50%, -50%)`;
    if (ring) ring.style.transform = `translate3d(${cur.ring.cx}px, ${cur.ring.cy}px, 0) translate(-50%, -50%)`;

    // Nav scroll state
    if (nav) {
      if (current > 60) nav.classList.add('scrolled');
      else nav.classList.remove('scrolled');
    }

    // Drive reveals from scroll position — IntersectionObserver doesn't
    // work inside a position:fixed + transformed ancestor.
    const revealThreshold = current + window.innerHeight * 0.92;
    for (let i = revealItems.length - 1; i >= 0; i--) {
      const r = revealItems[i];
      if (r.top < revealThreshold) {
        r.el.classList.add('in');
        revealItems.splice(i, 1);
      }
    }

    requestAnimationFrame(tick);
  };

  /* ─── custom cursor ───────────────────────────────────────────── */
  const dot = document.querySelector('.cur-dot');
  const ring = document.querySelector('.cur-ring');
  const nav = document.querySelector('nav.top');
  const cur = {
    tx: window.innerWidth / 2, ty: window.innerHeight / 2,
    cx: window.innerWidth / 2, cy: window.innerHeight / 2,
    ring: { cx: window.innerWidth / 2, cy: window.innerHeight / 2 },
  };
  window.addEventListener('mousemove', (e) => { cur.tx = e.clientX; cur.ty = e.clientY; });
  window.addEventListener('mouseleave', () => document.body.classList.add('cur-hidden'));
  window.addEventListener('mouseenter', () => document.body.classList.remove('cur-hidden'));

  // Hover-grow on interactive elements
  const enter = () => document.body.classList.add('cur-hover');
  const leave = () => document.body.classList.remove('cur-hover');
  const wireHover = (el) => {
    el.addEventListener('mouseenter', enter);
    el.addEventListener('mouseleave', leave);
  };
  // Generic + explicit data-interactive
  document.querySelectorAll('a, button, [data-interactive]').forEach(wireHover);
  // Mark cursor as 'over dark surface' whenever pointer is over the navy nav OR an open submenu.
  // This flips the ring colour from dark-on-light to light-on-dark so it stays visible.
  const darkSurfaces = document.querySelectorAll('nav.top, .submenu, .pcard, .hero-dark, .footer-dark');
  darkSurfaces.forEach(el => {
    el.addEventListener('mouseenter', () => document.body.classList.add('cur-on-dark'));
    el.addEventListener('mouseleave', () => document.body.classList.remove('cur-on-dark'));
  });
  // Text cursor over actual text inputs (none here today, but cover the case)
  document.querySelectorAll('input[type=text], textarea').forEach(el => {
    el.addEventListener('mouseenter', () => document.body.classList.add('cur-text'));
    el.addEventListener('mouseleave', () => document.body.classList.remove('cur-text'));
  });

  /* ─── reveals via RAF (IntersectionObserver fails inside
     position:fixed + transformed ancestors) ──────────────────────── */
  // (Reveals are driven from tick(); revealItems are collected by
  // collectParallax() above. Nothing to wire here besides observing
  // dynamically-inserted grids so they get measured.)
  // After the sizes/cities grids were injected, re-collect:
  collectParallax();

  requestAnimationFrame(tick);
})();
