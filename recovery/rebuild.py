#!/usr/bin/env python3
"""Extract an independent, editable project from the public response archive. No network or third-party packages."""
import argparse, csv, hashlib, html, json, re, shutil, sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from ui import enhance

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
BASE='https://wastebins.ca'
SCRIPT=re.compile(r'<script\b([^>]*)>(.*?)</script>',re.S)
IMAGE=re.compile(r'/_next/image\?url=[a-zA-Z0-9._%~-]+(?:&amp;|&)w=\d+(?:&amp;|&)q=\d+')
NAV=re.compile(r'<header role="banner">.*?(?:Français|English)</a></div></div></div>|<header role="banner">.*?</header>',re.S)
COMPONENTS={'navigation':NAV,'footer':re.compile(r'<footer.*?</footer>',re.S),'sticky':re.compile(r'<div class="sticky-cta-bar".*?</div>',re.S)}
CSP="""<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'none'; form-action 'none'; base-uri 'none'; frame-src 'none'; worker-src 'none'">"""
LAYOUT='''<!DOCTYPE html>
<html lang="{{language}}" class="{{classes}}">
<head>
<meta charset="utf-8">
'''+CSP+'''
{{head}}
<link rel="stylesheet" href="/interface.css">
<script defer src="/interface.js"></script>
</head>
<body>{{body}}</body>
</html>
'''
LINKS={'/2-yard-dumpster-rental':'/commercial-bin-sales/2-yard-front-load',
       '/fr/location-conteneur-2-verges':'/fr/vente-conteneur-commercial/chargement-frontal-2-verges'}
FOOT={'Dumpster rental':'/dumpster-rental','Commercial bins':'/commercial-bin-sales','Buy a dumpster':'/buy-dumpster','Construction debris':'/construction-debris-bin-rental',
      'About':'/about','Contact':'/contact','What goes in a bin':'/guides/what-goes-in-a-dumpster','What goes in':'/guides/what-goes-in-a-dumpster','Sizing':'/guides/dumpster-sizes','Sizing guide':'/guides/dumpster-sizes','Permits by city':'/guides/dumpster-permit-rules','FAQ':'/about#faq','View all 60 →':'/locations',
      'Toronto':'/toronto/dumpster-rental','Vancouver':'/vancouver/dumpster-rental','Montréal':'/montreal/dumpster-rental','Calgary':'/calgary/dumpster-rental'}
def put(p,t):
    p.parent.mkdir(parents=True,exist_ok=True)
    b=t.encode('utf8')
    if p.exists() and p.read_bytes()!=b:raise ValueError('Conflicting output '+str(p))
    p.write_bytes(b)
def copy(p,t):
    t.parent.mkdir(parents=True,exist_ok=True)
    if t.exists() and t.read_bytes()!=p.read_bytes():raise ValueError('Conflicting asset '+str(t))
    shutil.copyfile(p,t)

def assets(draft=False):
    result={};images={}
    for f in sorted((ROOT/'site').rglob('*')):
        if f.is_file() and f.suffix not in ('.js','.html') and f.name!='.DS_Store':
            result['/'+f.relative_to(ROOT/'site').as_posix().replace('_next/static/','static/')]=f
    browser={r['url']:r for r in map(json.loads,(ROOT/'archive/representations.jsonl').read_text().splitlines()) if r['mode']=='browser'}
    for r in map(json.loads,(ROOT/'archive/responses.jsonl').read_text().splitlines()):
        url=r['url']
        if not url.startswith(BASE+'/_next/image?') or r['status']!=200:continue
        src=browser.get(url,r if draft else None)
        if not src:raise ValueError('Missing browser image '+url)
        q=parse_qs(urlsplit(url).query)
        out='/resized/'+q['w'][0]+q['url'][0]
        if src['mime']=='image/jpeg':out=out.rsplit('.',1)[0]+'.jpg'
        assert out.startswith('/resized/') and '..' not in out and out not in result,out
        result[out]=ROOT/src['path'];images[url[len(BASE):]]=out
    return result,images

def pairs():
    result={}
    p=ROOT/'docs/language-pairs.csv'
    if p.exists():
        for row in csv.DictReader(p.open(encoding='utf-8-sig')):
            a,b=row['en_path'],row['fr_path']
            if a and b:
                result[a]=b;result[b]=a
                for alias in row.get('secondary_en','').split():result[alias]=b
                for alias in row.get('secondary_fr','').split():result[alias]=a
    return result
def clean(original,route,images,switches,draft=False):
    s=SCRIPT.sub(lambda m:m[0] if 'application/ld+json' in m[1] else '',original)
    s=re.sub(r'<link [^>]*as="script"[^>]*>|<meta name="next-size-adjust"[^>]*>|<!--.*?-->','',s,flags=re.S)
    s=s.replace('/_next/static/','/static/').replace(' action="/api/quote"','').replace(' action="/track/sample"', ' data-original-action="/track/sample"')
    def local(m):
        u=html.unescape(m[0])
        if u in images:return images[u]
        if draft:return parse_qs(urlsplit(u).query)['url'][0]
        raise KeyError(u)
    s=IMAGE.sub(local,s)
    lang='fr' if route=='/fr' or route.startswith('/fr/') else 'en'
    s=re.sub(r'<html lang="[^"]+"','<html lang="'+lang+'-CA"',s)
    s=enhance(original,s)
    if route=='/fredericton/dumpster-rental':s=s.replace('property="og:locale" content="fr_CA"','property="og:locale" content="en_CA"')
    s=s.replace('<main>','<main id="main">')
    def language(m):
        nav=m[0]
        target=switches.get(route)
        if not target:
            alt=re.search(r'<link rel="alternate" hrefLang="'+('en' if lang=='fr' else 'fr')+'-CA" href="https://wastebins.ca([^"]*)"',s)
            if alt and (ROOT/'site'/(alt[1] or '/').lstrip('/')/'index.html').exists():target=alt[1] or '/'
        if not target:return nav
        return re.sub(r'(hrefLang="[^"]+" href="|align-self:flex-start" href=")[^"]+"',lambda n:n[1]+target+'"',nav)
    s=NAV.sub(language,s)
    s=re.sub(r'(<a [^>]*?href=")(/fr/[^/"]+/location-conteneur-a-dechets|/[^"]+)"',
         lambda m:m[1]+(LINKS.get(m[2]) or ('/fr/provinces' if re.fullmatch(r'/fr/[\w-]+/location-conteneur-a-dechets',m[2]) and not (ROOT/'site'/m[2][1:] / 'index.html').exists() else m[2]))+'"',s)
    s=re.sub(r'<a>([^<]*)</a>',lambda m:'<a href="'+FOOT[m[1]]+'">'+m[1]+'</a>' if m[1] in FOOT else m[0],s)
    return s
def parts(name,block,vals):
    if name=='navigation':
        def marker(k,s):
            if not (k.startswith(('current','active')) and not s or k.startswith('ink') and s=='rgba(255,255,255,.85)' or k.startswith('border') and s=='transparent'):vals[k]=s
            return '{{'+k+'}}'
        def locale(m):
            return m[1]+marker('switch',m[2])+'"'
        block=re.sub(r'(hrefLang="[^"]+" href="|align-self:flex-start" href=")([^"]+)"',locale,block)
        def slot(m):
            i=slot.i;slot.i+=1
            return '<div class="has-submenu'+marker('active'+str(i),m[1] or '')+'">'
        slot.i=0
        block=re.sub(r'<div class="has-submenu( is-active)?">',slot,block)
        def current(m):
            i=current.i;current.i+=1
            return '<a'+marker('current'+str(i),m[1] or '')+' style="'+m[2]+marker('ink'+str(i),m[3])+m[4]+marker('border'+str(i),m[5])+'"'
        current.i=0
        block=re.sub(r'<a( aria-current="page")? style="(display:flex;justify-content:space-between;align-items:center;padding:12px 32px;min-height:44px;color:)([^;]+)(;text-decoration:none;font-size:14.5px;border-left:3px solid )([^"]+)"',current,block)
        # Store only exceptional values in page.json. Common mobile link colours are template defaults.
    if name=='footer':
        def city(m):
            vals['dispatch']=m[1]
            return '© 2026 Wastebins.ca · {{dispatch}} depot ·'
        block=re.sub(r'© 2026 Wastebins.ca · ([^<]+ via [^<]+) depot ·',city,block)
    return block

def extract(output,draft):
    if output.exists():raise SystemExit('Choose a new project directory to protect your edits.')
    files,images=assets(draft)
    switch=pairs()
    observations={r['url']:r for r in map(json.loads,(ROOT/'archive/responses.jsonl').read_text().splitlines())}
    redirects={}
    for url,d in sorted(observations.items()):
        if url.startswith(BASE+'/') and d['status'] in (301,302,307,308) and d['redirect'].startswith(BASE+'/'):
            redirects[url[len(BASE):]]=[d['status'],d['redirect'][len(BASE):]]
    put(output/'public/redirects.json',json.dumps(redirects,ensure_ascii=False,indent=2)+'\n')
    for route in ('/404','/fr/404'):
        record=observations[BASE+route]
        assert record['status']==404
        page=clean((ROOT/record['path']).read_text(encoding='utf8'),route,images,switch,draft)
        page=page.replace('<head>','<head>'+CSP).replace('</head>','<link rel="stylesheet" href="/interface.css"><script defer src="/interface.js"></script></head>')
        put(output/'public'/(route[1:]+'.html'),page)
    out=output/'public'
    for path,f in files.items():copy(f,out/path.lstrip('/'))
    for ui in ('interface.js','interface.css'):copy(HERE/ui,out/ui)
    copy(HERE/'project.py',output/'project.py')
    if (HERE/'PROJECT.md.in').is_file():copy(HERE/'PROJECT.md.in',output/'README.md')
    put(output/'templates/layout.html',LAYOUT)
    templates={};count=Counter()
    for f in sorted((ROOT/'site').rglob('index.html')):
        folder=f.parent.relative_to(ROOT/'site')
        route='/'+folder.as_posix().strip('.')
        text=clean(f.read_text(encoding='utf8'),route,images,switch,draft)
        lang,classes=re.search(r'<html lang="([^"]+)" class="([^"]+)">',text).groups()
        head=re.search(r'<head>(.*?)</head>',text,re.S)[1].replace('<meta charSet="utf-8"/>','')
        body=re.search(r'<body>(.*?)</body>',text,re.S)[1]
        data={'language':lang,'classes':classes,'values':{}}
        for key,rx in COMPONENTS.items():
            found=rx.findall(body)
            assert len(found)<=1,(route,key)
            data[key]=''
            if not found:continue
            template=parts(key,found[0],data['values'])
            if template not in templates:
                prefix=lang[:2]+'-'+key
                number=sum(k.startswith(prefix) for k in templates.values())+1
                templates[template]=prefix+('-'+str(number) if number>1 else '')
                put(output/'templates'/(templates[template]+'.html'),template)
            data[key]=templates[template]
            body=body.replace(found[0],'{{'+key+'}}',1)
        p=output/'pages'/folder
        put(p/'head.html',head.replace('><','>\n<'))
        put(p/'body.html',re.sub(r'(?=<(?:section|article|aside|h[1-6]|p|details|table|script)\b)',r'\n',body))
        put(p/'page.json',json.dumps(data,ensure_ascii=False,indent=2)+'\n')
        count[lang]+=1
    print('Independent project:',dict(count),',',len(templates)+1,'templates,',len(files),'public assets')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--draft',action='store_true',help='Only during acquisition, allow source bitmap fallback')
    a=p.parse_args();extract(a.directory,a.draft)
