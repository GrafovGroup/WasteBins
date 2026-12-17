#!/usr/bin/env python3
"""Independent static checks for the pristine rebuilt export. Python standard library."""
import hashlib,html,sys,csv,json,re
from urllib.parse import unquote,urlsplit,parse_qs,urljoin
from pathlib import Path
from collections import Counter
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parents[1]
ORIGIN='https://wastebins.ca'
SCRIPT=re.compile('<script([^>]*)>(.*?)</script>',re.S)
def load(name):return list(map(json.loads,(ROOT/'archive'/name).read_text().splitlines()))
def require(cond,*msg):
    if not cond:raise ValueError(msg)
def normalized(s):
    s=SCRIPT.sub('',s)
    s=re.sub('<!--.*?-->','',s,flags=re.S)
    s=re.sub(r'<div id="city-faq-a-[1-4]" class="a" role="region" hidden>.*?</div>','',s,flags=re.S)
    return re.sub(r'\s+','',html.unescape(re.sub('<[^>]+>','',s)))
def jsonld(s):
    return [json.loads(b) for a,b in SCRIPT.findall(s) if 'application/ld+json' in a]
def metadata(s):
    return [v for v in re.findall(r'<title>.*?</title>|<meta [^>]*>|<link rel="(?:canonical|alternate|icon|apple-touch-icon)"[^>]*>',s,re.S) if not v.startswith(('<meta char','<meta name="next-size','<meta http-equiv='))]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def attrs(tag,s):return re.findall('<'+tag+r'\b([^>]*)>',s)
def links(s):return [html.unescape(v) for v in re.findall(r'<a\b[^>]*?\shref="([^"]*)"',s)]
def check(export):
    report=Counter()
    original={d['url']:d for d in load('responses.jsonl')}
    paths={u[len(ORIGIN):] for u,d in original.items() if u.startswith(ORIGIN+'/') and d['status']==200 and d['mime']=='text/html' and '?' not in u}
    pages={'/'+p.parent.relative_to(export).as_posix().strip('.'):p for p in export.rglob('index.html')}
    require(paths==set(pages),'path set',paths^set(pages))
    assets={}
    for u,d in original.items():
        if not d['path'].startswith('site/') or d['mime'] in ('text/html','application/javascript'):continue
        a=urlsplit(u).path.replace('/_next/static/','/static/')
        assets[a]=d['sha256']
    resized={}
    for d in load('representations.jsonl'):
        if d['mode']!='browser':continue
        q=parse_qs(urlsplit(d['url']).query)
        dest='/resized/'+q['w'][0]+q['url'][0]
        assets[dest]=d['sha256'];resized[d['url'][len(ORIGIN):]]=dest
    for a,digest in assets.items():
        p=export/a[1:]
        require(p.is_file() and sha(p)==digest,'asset',a)
    report['matching_asset_and_discovery_bodies']=len(assets)
    for a in ('interface.js','interface.css'):
        require(sha(ROOT/'recovery'/a)==sha(export/a),'client',a)
    for p in export.rglob('*.css'):
        for uri in re.findall(r'url\([\'"]?([^\'")]+)',p.read_text()):
            if uri.startswith(('data:', '%23', '#')):continue
            path=urljoin('/'+p.relative_to(export).as_posix(),uri)
            require(path in assets,'CSS reference',uri)
            report['css_references']+=1
    pairs={}
    for row in csv.DictReader((ROOT/'docs/language-pairs.csv').open(encoding='utf-8-sig')):
        a,b=row['en_path'],row['fr_path']
        if a and b:
            pairs[a]=b;pairs[b]=a
            for alias in row.get('secondary_en','').split():pairs[alias]=b
            for alias in row.get('secondary_fr','').split():pairs[alias]=a
    ids={};anchors=[]
    for route,p in sorted(pages.items()):
        s=(ROOT/original[ORIGIN+route]['path']).read_text(encoding='utf8')
        t=p.read_text(encoding='utf8')
        if route=='/fredericton/dumpster-rental':
            s=s.replace('property="og:locale" content="fr_CA"','property="og:locale" content="en_CA"')
        require(metadata(s)==metadata(t),'metadata',route)
        require(jsonld(s)==jsonld(t),'JSON-LD',route)
        report['metadata_tags']+=len(metadata(t));report['json_ld']+=len(jsonld(t))
        require(normalized(s)==normalized(t),'all visible SSR text',route)
        require(not re.search(r'<(?:img|script|source|video|iframe)[^>]*\ssrc="(?:https?:|//)',t),'remote resource',route)
        require('app.wtf.ca' not in t and '/_next/' not in t and '/api/quote' not in t,'runtime',route)
        require('form-action \'none\'' in t and 'connect-src \'none\'' in t,'CSP',route)
        require([a for a,b in SCRIPT.findall(t) if 'application/ld+json' not in a]==[' defer src="/interface.js"'],'scripts',route)
        require(len(attrs('form',s))==len(attrs('form',t)),'form count',route)
        require(' action="' not in ''.join(attrs('form',t)),'submission',route)
        report['forms']+=len(attrs('form',t))
        for tag in ('input','select','option','textarea','button','summary','svg','h1','h2','h3','table','iframe','video'):
            require(attrs(tag,s)==attrs(tag,t),tag,route)
        origimgs=attrs('img',s)
        def replace(m):
            dest=resized[html.unescape(m[0])]
            report['responsive_references']+=1
            return dest
        images=[re.sub(r'/_next/image\?url=[%\w.~_-]+(?:&amp;|&)w=\d+(?:&amp;|&)q=\d+',replace,img) for img in origimgs]
        require(images==attrs('img',t),'image attributes',route)
        report['images']+=len(images)
        for u in re.findall(r'(?:\ssrc="|\sposter="|url\([\'"]?)([^\s\'")]+)',SCRIPT.sub('',t)):
            if u.startswith('data:'):continue
            if u.startswith('#'):
                require('id="'+u[1:]+'"' in t,'missing embedded SVG target',route,u)
                continue
            require(urlsplit(u).path in assets,'link to asset',u,route)
        if route in pairs:
            require(re.search(r'<a class="locale-switch"[^>]* href="([^"]+)"',t)[1]==pairs[route],'locale switch',route)
            report['language_switches']+=1
        old=Counter(links(SCRIPT.sub('',s)));new=Counter(links(t))
        report['replaced_hrefs']+=sum((old-new).values())
        report['new_hrefs']+=sum(new.values())-sum(old.values())
        for key in old-new:
            require(key in ('/','/fr','/compare','/fr/comparaison','/fr/location-conteneur-2-verges','/2-yard-dumpster-rental') or re.match('/fr/[^/]+/location-conteneur-a-dechets$',key),'unexpected link change',route,key)
        ids[route]=set(re.findall(' id="([^"]+)"',t))
        for key,n in new.items():
            url=urlsplit(urljoin(ORIGIN+route,key))
            if url.scheme not in ('http','https') or url.netloc!='wastebins.ca':continue
            require(not key.startswith(('https://','http://','//')),'absolute internal link',route,key)
            require(url.path in paths,'missing path',route,key)
            if url.query:
                request=ORIGIN+url.path+'?'+url.query.replace("'",'%27')
                require(original[request]['status']==200,'query state',request)
            if url.fragment:anchors.append((route,url.path,url.fragment))
            report['local_links']+=n
        report['paths']+=1
    for route,dest,frag in anchors:require(unquote(frag) in ids[dest],'anchor',route,dest,frag)
    report['fragment_checks']=len(anchors)
    redirects=json.loads((export/'redirects.json').read_text())
    for route,(code,target) in redirects.items():
        d=original[ORIGIN+route]
        require(d['status']==code and d['redirect']==ORIGIN+target,'original redirect',route)
        seen=set()
        while target in redirects:
            require(target not in seen,'loop',route)
            seen.add(target);target=redirects[target][1]
        u=urlsplit(target)
        require(u.path in paths or u.path in assets,'redirect to missing path',route)
        if u.fragment:require(u.fragment in ids[u.path],'redirect fragment',route)
    report['explicit_redirects']=len(redirects)
    for err in ('404','fr/404'):
        t=(export/(err+'.html')).read_text()
        require('Page not found' in t and 'app.wtf.ca' not in t,'error document',err)
    require(len(list(export.rglob('*.js')))==1,'only independent controls should run')
    print(json.dumps(report,indent=2))
if __name__=='__main__':check(Path(sys.argv[1]))
