#!/usr/bin/env python3
"""Decode the captured media, verify the host copies and produce readable URL, image and font tables."""
from pathlib import Path
import json,hashlib,csv,re,collections
from urllib.parse import urlsplit,parse_qs,unquote
from xml.etree import ElementTree
from PIL import Image
from fontTools.ttLib import TTFont
ROOT=Path(__file__).resolve().parents[1]
BASE='https://wastebins.ca'
def rows(name):
    return list(map(json.loads,(ROOT/'archive'/name).read_text().splitlines()))
def table(name,values):
    with (ROOT/'docs'/name).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(values[0]));w.writeheader();w.writerows(values)
def image_size(p):
    if p.suffix=='.svg':
        svg=ElementTree.fromstring(p.read_bytes())
        b=svg.get('viewBox','  0 0').split()
        return 'SVG',svg.get('width',b[-2]),svg.get('height',b[-1])
    with Image.open(p) as img:
        img.load();return img.format,img.width,img.height
def run():
    docs=ROOT/'docs';media=[];fonts=[];urlmap=[];hosts=[]
    entries={d['url']:d for d in rows('responses.jsonl')}
    secondary={d['url']:d for d in rows('representations.jsonl')}
    for u,d in sorted(entries.items()):
        src=urlsplit(u)
        kind='observation'
        if d['status']==200:
            if d['mime']=='text/html':kind='choice' if src.query else 'page'
            elif src.path=='/_next/image':kind='responsive'
            elif d['mime'].startswith('image/'):kind='versioned' if src.query else 'original'
            elif d['mime'].startswith('font/'):kind='font'
            elif d['mime']=='text/css':kind='CSS'
            elif 'javascript' in d['mime']:kind='script'
            elif 'xml' in d['mime'] or 'plain' in d['mime']:kind='discovery'
            else:raise AssertionError((u,d['mime']))
        elif d['redirect']:kind='redirect'
        urlmap.append(dict(url=u,kind=kind,status=d['status'],target=d['redirect'],final=d['final_url'],language=d.get('language',''),mime=d['mime'],bytes=d['size'],sha256=d['sha256'],file=d['path'],observed=d['retrieved'],via=' '.join(d['sources']),references=d['source_count']))
        if not u.startswith(BASE+'/') or d['status']!=200:continue
        twin=entries.get(u.replace('://','://www.'))
        hosts.append(dict(url=u,apex_sha256=d['sha256'],www_status=twin['status'] if twin else '',www_sha256=twin['sha256'] if twin else '',identical=int(twin is not None and twin['sha256']==d['sha256'])))
        if kind in ('original','responsive','versioned'):
            opt=parse_qs(src.query)
            orig=opt.get('url',[src.path])[0]
            assert entries[BASE+orig]['status']==200,orig
            for desc,r in [('default',d)]+([('browser',secondary[u])] if kind=='responsive' else []):
                p=ROOT/r['path'];fmt,w,h=image_size(p)
                assert r['mime'] in ('image/'+fmt.lower(),'image/x-icon','image/svg+xml'),(p,fmt,r['mime'])
                media.append(dict(url=u,kind=kind,request=desc,original=orig,requested_width=opt.get('w',[''])[0],quality=opt.get('q',[''])[0],format=fmt,width=w,height=h,bytes=r['size'],sha256=r['sha256'],file=r['path']))
        if kind=='font':
            with TTFont(ROOT/d['path'],checkChecksums=2) as font:
                for tag in font.keys():
                    if tag!='GlyphOrder':font.getTableData(tag)
                name=font['name']
                fonts.append(dict(url=u,family=name.getDebugName(1),style=name.getDebugName(2),full_name=name.getDebugName(4),glyphs=font['maxp'].numGlyphs,weight=font['OS/2'].usWeightClass,license=name.getDebugName(14),bytes=d['size'],sha256=d['sha256'],file=d['path']))
    for d in rows('probes.jsonl'):
        urlmap.append(dict(url=d['url'],kind=d['kind'],status=d['status'],target=d['location'],final=d['location'] or d['url'],mime=d['mime'],bytes=d['size'],sha256=d['sha256'],file=d['path'],observed=d['retrieved'],via='bounded route test'))
    table('images.csv',media);table('fonts.csv',fonts);table('url-map.csv',urlmap);table('host-comparison.csv',hosts)
    counts=collections.Counter(r['kind'] for r in urlmap if r['url'].startswith(BASE+'/'))
    reports={'primary':counts,'images':dict(collections.Counter((d['kind']+' '+d['request']) for d in media)),'decoded_images':len(media),'image_hashes':len(set(d['sha256'] for d in media)),'files_with_font_tables':len(fonts),'host_checks':len(hosts),'identical_host_bodies':sum(d['identical'] for d in hosts),'hosts_and_status':dict(collections.Counter((urlsplit(r['url']).netloc+' '+str(r['status'])) for r in entries.values()))}
    images=json.loads((ROOT/'recovery/reference/index.json').read_text())
    for d in images:
        fmt,w,h=image_size(ROOT/'recovery/reference'/d['image'])
        assert (fmt,w,h)==('JPEG',d['width'],d['height'])
    reports.update(screenshots=len(images),full_height=sum(bool(v['fullPage']) for v in images),rendered_dom=len(list((ROOT/'archive/rendered').glob('*.html.txt'))))
    print(json.dumps(reports,indent=2))
    (docs/'asset-audit.json').write_text(json.dumps(reports,indent=2)+'\n')
if __name__=='__main__':run()
