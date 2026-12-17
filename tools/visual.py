#!/usr/bin/env python3
"""Read-only Chrome reference capture. Run against the live site ONLY while authorized.
Install playwright and Chrome first. To keep previous work safe, use a fresh checkout
and remove the previous reference images there before recapturing. --index works offline.
"""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
import json
import argparse
import time

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / 'recovery/reference'
DOM = ROOT / 'archive/rendered'
WORK = ROOT / '.work'
ORIGIN = 'https://wastebins.ca'
DEVICES = {'desktop': (1600,1000), 'mobile': (390,844)}
# Explicit template samples. The right two fields are examples in each language.
# A dash means that the other locale has no equivalent page in this group.
PLAN = """
home / /fr
quote /quote /fr/soumission
quote-preset /quote?lane=rent&size=14&city=toronto /fr/soumission?lane=rent&size=14
contact /contact /fr/nous-joindre
rental /dumpster-rental /fr/location-conteneur-a-dechets
rental-size /20-yard-dumpster-rental /fr/location-conteneur-20-verges
small-rental /10-yard-dumpster-rental /fr/location-conteneur-10-verges
purchase /buy-dumpster /fr/acheter-conteneur
roll-off /buy-dumpster/30-yard-roll-off /fr/acheter-conteneur/roll-off-30-verges
commercial /commercial-bin-sales /fr/vente-conteneur-commercial
front-load /commercial-bin-sales/4-yard-front-load /fr/vente-conteneur-commercial/chargement-frontal-4-verges
receptacles /commercial-waste-receptacles /fr/receptacles-dechets-commerciaux
outdoor /commercial-waste-receptacles/outdoor-garbage-bins /fr/receptacles-dechets-commerciaux/poubelles-exterieures-commerciales
indoor /commercial-waste-receptacles/indoor-recycling-bins /fr/receptacles-dechets-commerciaux/bacs-recyclage-interieurs
recycling /commercial-waste-receptacles/multi-stream-recycling-stations /fr/receptacles-dechets-commerciaux/stations-recyclage-multi-flux
carts /commercial-waste-receptacles/wheeled-carts /fr/receptacles-dechets-commerciaux/chariots-roulants
compactors /compactors /fr/compacteurs
construction /construction-debris-bin-rental /fr/location-conteneur-debris-construction
commercial-rental /commercial-bin-rental /fr/location-conteneur-commercial
junk-removal /dumpster-rental-vs-junk-removal /fr/location-conteneur-vs-collecte-rebuts
rent-or-buy /rent-vs-buy-dumpster /fr/location-vs-achat-conteneur
guides /guides /fr/guides-conteneurs
size-guide /guides/dumpster-sizes /fr/guides-conteneurs/tailles-conteneur
cost-guide /guides/dumpster-rental-cost /fr/guides-conteneurs/prix-location-conteneur
materials-guide /guides/what-goes-in-a-dumpster /fr/guides-conteneurs/quoi-mettre
permit-guide /guides/dumpster-permit-rules /fr/guides-conteneurs/permis-conteneur
weight-guide /guides/dumpster-weight-limits /fr/guides-conteneurs/limites-poids
loading-guide /guides/loading-a-dumpster /fr/guides-conteneurs/chargement-conteneur
locations /locations /fr/villes
city /toronto/dumpster-rental /fr/toronto/location-conteneur-a-dechets
montreal /montreal/dumpster-rental /fr/montreal/location-conteneur-a-dechets
secondary-city /vaughan/dumpster-rental /fr/vaughan/location-conteneur-a-dechets
bylaw /toronto/dumpster-bylaws-permit /fr/toronto/reglements-conteneur-permis
montreal-bylaw /montreal/dumpster-bylaws-permit /fr/montreal/reglements-conteneur-permis
provinces /provinces /fr/provinces
province /ontario/dumpster-rental -
province-size /ontario/10-yard-dumpster-rental /fr/ontario/location-conteneur-10-verges
industries /industries /fr/secteurs
industry /industries/contractor-dumpster-rental /fr/secteurs/benne-entrepreneur-general
local-industry /industries/contractor-dumpster-rental/toronto /fr/secteurs/benne-entrepreneur-general/toronto
blog /blog /fr/blogue
article /blog/how-to-choose-dumpster-size-canada /fr/blogue/comment-choisir-taille-conteneur
comparison-index /compare /fr/comparaison
comparison /compare/wastebins-vs-waste-management /fr/comparaison/wastebins-vs-waste-management
about /about /fr/a-propos
privacy /privacy /fr/confidentialite
terms /terms /fr/conditions
tracking-lookup /track -
tracking-demo /track/sample -
error /404 /fr/404
"""

MEASURE = """() => {
 const vals = el => {
  const {x,y,width,height} = el.getBoundingClientRect(), s=getComputedStyle(el);
  return {x,y,width,height,...Object.fromEntries(
   ['fontFamily','fontSize','fontWeight','lineHeight','letterSpacing','color',
    'backgroundColor','backgroundImage','borderRadius','padding','margin','gap',
    'display','position','maxWidth','gridTemplateColumns','textTransform']
    .map(k => [k, k==='backgroundImage' && s[k].includes('data:') ? '(embedded)' : s[k]]))};
 };
 const components = ['body','nav.top','.logomark','.logomark svg','.nav-links','.hamburger',
  '.locale-switch','.phone','.hero','.hero-bg','.hero-bg img','.hero-content','.hero .grid',
  '.eyebrow','h1','h2','h3','p','.hero-sub','.btn','.qcard','.qtoggle','.qopt','.qcta',
  '.strip','.band','.band .container','.sizerow','.citycard','.review','details','summary',
  '.faq','.q','form','input:not([type=hidden])','select','textarea','article','table',
  'footer','.ftgrid','.sticky-cta-bar'];
 return {scrollWidth:document.documentElement.scrollWidth,scrollHeight:document.documentElement.scrollHeight,
         components:Object.fromEntries(components.filter(k=>document.querySelector(k))
           .map(k=>[k,vals(document.querySelector(k))]))}
}"""
LINKS = """() => ({
 links:[...document.querySelectorAll('a[href],area[href]')].map(x=>x.href).filter(u=>typeof u==='string'),
 renderedAssets:[...document.querySelectorAll('[src],link[href],video[poster]')].flatMap(x=>[x.src,x.currentSrc,x.href,x.poster]).filter(u=>typeof u==='string' && u.startsWith('http'))
})"""
def save(file, data):
    file.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')

def capture(args):
    from playwright.sync_api import sync_playwright
    for d in [WORK/'visual',REF/'images', DOM]:
        d.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome',args=['--disable-background-networking','--no-first-run'])
        for line in PLAN.strip().splitlines():
            example,en,fr = line.split()
            if args.only and example not in args.only: continue
            for lang,path in [('en',en),('fr',fr)]:
                if path=='-' or (args.lang and args.lang!=lang): continue
                for device,(w,h) in DEVICES.items():
                    if args.device and args.device!=device: continue
                    name=f'{example}-{lang}-{device}'
                    log = WORK/'visual'/(name+'.json')
                    if log.exists() and not args.repeat: continue
                    if (REF/'images'/(name+'.jpg')).exists() and not args.repeat:
                        raise SystemExit(f'{name} already captured. Preserve it before using --repeat.')
                    print(name, path, flush=True)
                    ctx=browser.new_context(viewport={'width':w,'height':h},locale=lang+'-CA',
                          timezone_id='America/Toronto',service_workers='block',
                          is_mobile=device=='mobile',has_touch=device=='mobile',reduced_motion='reduce')
                    activity={k:set() for k in ('requests','blocked','links','renderedAssets')}
                    errors=[]
                    def guard(route):
                        req=route.request
                        u=urlsplit(req.url)
                        if '_rsc=' in u.query or 'next-router-prefetch' in req.headers or req.headers.get('purpose')=='prefetch':
                            return route.abort('blockedbyclient')
                        if (req.method!='GET' or u.hostname!='wastebins.ca' or u.scheme!='https' or
                            u.path.startswith(('/admin','/api')) or req.resource_type not in
                              ('document','script','stylesheet','font','image','media','manifest','other')):
                            activity['blocked'].add(req.url)
                            return route.abort('blockedbyclient')
                        activity['requests'].add(req.url)
                        return route.continue_()
                    ctx.route('**/*',guard)
                    page=ctx.new_page()
                    page.set_default_timeout(5000)
                    page.on('pageerror',lambda e: errors.append(str(e)))
                    page.on('response',lambda r:errors.append([r.status,r.url]) if r.status>=400 else None)
                    records=[]
                    def photo(state='',label='Full page',full=False,motion='reduce'):
                        slug = (example+('-'+state if state else '')+'-'+lang+'-'+device)
                        if state:
                            page.wait_for_timeout(320)
                        for key,values in page.evaluate(LINKS).items():activity[key].update(values)
                        file='images/'+slug+'.jpg'
                        raw = page.screenshot(type='jpeg',quality=91,full_page=full,timeout=30000)
                        # Read JPG SOF0 information from the Chrome export.
                        pos=max(raw.find(b'\xff\xc0'),raw.find(b'\xff\xc2'))
                        h2,w2=[int.from_bytes(raw[pos+i:pos+i+2],'big') for i in [5,7]]
                        extent=w2
                        if full and w2>w:
                            # Chrome can include the off-screen mobile drawer beyond the right edge.
                            # Recapture at native viewport width and full document height.
                            raw=page.screenshot(type='jpeg',quality=91,full_page=True,clip=dict(x=0,y=0,width=w,height=h2),timeout=30000)
                            pos=max(raw.find(b'\xff\xc0'),raw.find(b'\xff\xc2'))
                            h2,w2=[int.from_bytes(raw[pos+i:pos+i+2],'big') for i in [5,7]]
                        (REF/file).write_bytes(raw)
                        records.append(dict(example=example,language=lang,device=device,viewport=[w,h],
                           url=ORIGIN+path,finalUrl=page.url,status=response.status,title=page.title(),
                           captured=datetime.now(timezone.utc).isoformat(),chrome=browser.version,
                           state=state,description=label,fullPage=full,motion=motion,
                           image=file,width=w2,height=h2,chromeExtent=extent,scrollY=page.evaluate('scrollY')))
                    def center(selector,idx=0):
                        target=page.locator(selector).nth(idx)
                        target.evaluate("x=>x.scrollIntoView({block:'center',behavior:'instant'})")
                        page.wait_for_timeout(150)
                        return target
                    try:
                        response=page.goto(ORIGIN+path,wait_until='load',timeout=35000)
                        if response.status>=400 and example!='error':
                            print('STATUS',response.status,flush=True)
                            if response.status in (403,429): raise SystemExit('Pause on restriction')
                            continue
                        page.wait_for_timeout(280)
                        page.evaluate("async()=>{await document.fonts.ready;}")
                        markup = page.content()
                        problems = page.evaluate("""async()=> {
                          const images = [...document.images];
                          await Promise.all(images.map(async img=>{img.loading='eager';try{await img.decode()}catch{}}));
                          await document.fonts.ready;
                          return images.filter(i=>!i.complete||!i.naturalWidth).map(i=>i.currentSrc||i.src)
                        }""")
                        if problems:errors.append({'undecoded':problems})
                        (DOM/(name+'.html.txt')).write_text(markup,encoding='utf-8')
                        layout=page.evaluate(MEASURE)
                        photo(full=True,label={'tracking-demo':'Public tracking demo', 'error':'Error page'}.get(example,'Full page'))
                        if example=='home':
                            menus=['Rental','Sales','Receptacles','Industries','Cities','Guides']
                            if device=='desktop':
                                for i,title in enumerate(menus):
                                    item=page.locator('.has-submenu').nth(i)
                                    item.locator(':scope > a').first.hover()
                                    item.locator('.submenu').wait_for(state='visible')
                                    photo('nav-'+title.lower(),title+' dropdown')
                                page.mouse.move(1,h-1)
                            else:
                                page.locator('.hamburger').click()
                                page.locator('[role="dialog"]:not([inert])').wait_for()
                                photo('nav','Mobile navigation')
                                for i,title in enumerate(menus):
                                    btn=page.locator(f'[aria-controls="mm-sec-{i}"]')
                                    btn.click()
                                    page.locator(f'#mm-sec-{i}').wait_for(state='visible')
                                    photo('nav-'+title.lower(),title+' in mobile navigation')
                                    btn.click()
                                page.locator('button[data-close]').click()
                                page.wait_for_timeout(400)
                            center('.qcard')
                            page.locator('.qopt').nth(2).click()
                            photo('size','20-yard quote selection')
                            page.locator('.qtoggle button').nth(1).click()
                            center('.qcard')
                            photo('buy','Purchase options')
                            item=center('details summary')
                            item.click()
                            photo('faq','Expanded question')
                            page.evaluate('window.scrollTo(0,document.body.scrollHeight)')
                            photo('footer','Footer and sticky controls')
                        if example=='quote':
                            option='.qtoggle button:last-child' if lang=='en' else 'input[name=lane][value=buy]'
                            center(option).click()
                            photo('purchase','Purchase form',full=True)
                        if example=='purchase' and lang=='en':
                            for i,value in enumerate(['24','809']):
                                center('input[type=range]',i).fill(value)
                            center('section:has(input[type=range]) button[type=button]',3).click()
                            center('section:has(input[type=range])')
                            photo('calculator','24 hauls at $809, 30 yards',full=device=='mobile')
                        if example=='rent-or-buy' and lang=='en':
                            for i,value in enumerate(['2','419','3','8900']):
                                center('input[type=number]',i).fill(value)
                            center('section:has(input[type=number])')
                            photo('calculator','Two rentals a year for three years',full=device=='mobile')
                        if example=='city' and page.locator('button.q').count()>1:
                            center('button.q',1).click()
                            photo('faq','Local answer expanded')
                        elif example=='city' and page.locator('details summary').count()>1:
                            center('details summary',1).click()
                            photo('faq','Local answer expanded')
                        if example=='contact':
                            center('textarea').focus()
                            photo('focus','Focused message field')
                        if example=='about':
                            requested=ORIGIN+('/faq' if lang=='en' else '/fr/faq')
                            response=page.goto(requested,wait_until='load',timeout=35000)
                            page.wait_for_timeout(480)
                            page.evaluate("async()=>{await document.fonts.ready}")
                            page.locator('#faq').wait_for(state='visible')
                            source=response.request.redirected_from
                            if not source or source.response().status!=308 or not page.url.endswith('#faq'):
                                raise ValueError('Unexpected FAQ redirect')
                            photo('faq-redirect','FAQ redirect landing')
                            records[-1].update(url=requested,initialStatus=source.response().status)
                        if example=='home':
                            page.emulate_media(reduced_motion='no-preference')
                            response=page.goto(ORIGIN+path,wait_until='load',timeout=35000)
                            page.mouse.move(w-30,120)
                            page.wait_for_timeout(1550)
                            photo('motion','Standard motion at the top',motion='no-preference')
                        print(len(records),'captures',errors,flush=True)
                    except Exception as e:
                        print('CAPTURE FAILED',name,str(e)[:500],flush=True)
                        errors.append(str(e)[:500])
                    finally:
                        ctx.close()
                        if records:
                            save(log,dict(captures=records,layout=layout,issues=errors,activity={k:sorted(v) for k,v in activity.items()}))
                            gather()
                        time.sleep(.22)
        browser.close()

def gather():
    items={}
    if not (WORK/'visual').is_dir(): return items
    for file in sorted((WORK/'visual').glob('*.json')):
        items[file.stem]=json.loads(file.read_text())
    keys=['requests','blocked','links','renderedAssets']
    activity={k:sorted({v for record in items.values() for v in record['activity'][k]}) for k in keys}
    save(WORK/'visual-urls.json',activity)
    return items

def index():
    items=gather()
    if items:
        order=[ln.split()[0] for ln in PLAN.strip().splitlines()]
        images=sorted((r for it in items.values() for r in it['captures']),
            key=lambda r:(order.index(r['example']),r['state'],r['language'],r['device']))
        save(REF/'index.json',images)
        save(REF/'layout.json',{k:r['layout'] for k,r in items.items()})
        save(REF/'observations.json',{k:dict(activity=r['activity'],issues=r['issues']) for k,r in items.items()})
    else:
        images=json.loads((REF/'index.json').read_text(encoding='utf-8'))
    template=(Path(__file__).parent/'visual-template.html').read_text(encoding='utf-8')
    (REF/'index.html').write_text(template.replace('/*CATALOG*/',json.dumps(images, ensure_ascii=False).replace('<','\\u003c')),encoding='utf-8')

def check():
    """Check file relationships without Chrome or internet access."""
    import hashlib
    def require(ok,label):
        if not ok: raise ValueError(label)
    rows,layout,observations=[json.loads((REF/(name+'.json')).read_text(encoding='utf-8'))
                              for name in ('index','layout','observations')]
    expected={f'{case}-{lang}-{device}':ORIGIN+url
              for case,en,fr in map(str.split, PLAN.strip().splitlines())
              for lang,url in [('en',en),('fr',fr)] if url!='-' for device in DEVICES}
    files={str(p.relative_to(REF)) for p in (REF/'images').glob('*.jpg')}
    hashes=set()
    require(len(rows)==len(files)==len(set(r['image'] for r in rows)), 'JPEG count')
    require(set(expected)==layout.keys()==observations.keys(), 'Layout or network inventory')
    require({p.name for p in DOM.glob('*.html.txt')}=={s+'.html.txt' for s in expected}, 'DOM inventory')
    bases=set()
    for row in rows:
        image=row['image']
        require(image in files, image)
        raw=(REF/image).read_bytes()
        pos=max(raw.find(b'\xff\xc0'),raw.find(b'\xff\xc2'))
        require(pos>0 and raw.startswith(b'\xff\xd8') and raw.endswith(b'\xff\xd9'),image)
        h,w=[int.from_bytes(raw[pos+i:pos+i+2],'big') for i in (5,7)]
        require((w,h)==(row['width'],row['height']) and w==row['viewport'][0],image)
        require(tuple(row['viewport'])==DEVICES[row['device']],image)
        hashes.add(hashlib.sha256(raw).hexdigest())
        if not row['state']:
            key=Path(image).stem
            require(row['url']==expected[key] and row['fullPage'],key)
            require(h>=layout[key]['scrollHeight']-2,key)
            require('<body' in (DOM/(key+'.html.txt')).read_text(encoding='utf-8'),key)
            bases.add(key)
    require(bases==expected.keys(),'A base capture is missing')
    template=(Path(__file__).parent/'visual-template.html').read_text(encoding='utf-8')
    require((REF/'index.html').read_text(encoding='utf-8')==template.replace('/*CATALOG*/',
            json.dumps(rows, ensure_ascii=False).replace('<','\\u003c')),'Gallery HTML index out of date')
    print(f'{len(rows)} JPEG captures, {len(hashes)} unique digests, {len(bases)} base renders, '
          f'{len(rows)-len(bases)} state captures. File relationships OK.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live',action='store_true',help='Explicitly enable original site reads.')
    p.add_argument('--index',action='store_true',help='Regenerate offline HTML from local records.')
    p.add_argument('--check',action='store_true',help='Check the published gallery offline.')
    p.add_argument('--repeat',action='store_true',help='Overwrite named working captures.')
    p.add_argument('--only',nargs='+')
    p.add_argument('--device',choices=DEVICES)
    p.add_argument('--lang',choices=['en','fr'])
    args=p.parse_args()
    if args.live: capture(args)
    if args.index: index()
    if args.check: check()
    if not (args.live or args.index or args.check): p.print_help()
