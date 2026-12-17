#!/usr/bin/env python3
"""Check the published tree and read evidence offline using the Python standard library."""
import hashlib,sys,csv,json,re
from pathlib import Path
from collections import Counter
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[1]
def check(cond,*msg):
    if not cond:raise ValueError(msg)
def digest(p):
    result=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):result.update(chunk)
    return result.hexdigest()
def verify_manifest():
    files={}
    for line in (ROOT/'SHA256SUMS').read_text(encoding='utf-8').splitlines():
        digest_hex,rel=line.split('  ',1)
        check(rel not in files and not Path(rel).is_absolute() and '..' not in Path(rel).parts,rel)
        path=ROOT/rel
        check(not path.is_symlink() and path.resolve().is_relative_to(ROOT) and digest(path)==digest_hex,'checksum',rel)
        files[rel]=digest_hex
    print('Verified',len(files),'published files against SHA256SUMS')
    return files
def mapping(name):
    with (ROOT/'archive'/name).open(encoding='utf-8') as f:
        records=list(csv.DictReader(f)) if name.endswith('.csv') else list(map(json.loads,f))
    byurl={r['url']:r for r in records}
    check(len(records)==len(byurl),'duplicate observations',name)
    return byurl
def validate():
    manifest=verify_manifest() if '--capture-only' not in sys.argv else {}
    def body(d):
        p=ROOT/d['path']
        check(p.stat().st_size==d['size'] and (manifest[d['path']] if manifest else digest(p))==d['sha256'],'body mismatch',d['path'])
    raw=mapping('responses.jsonl')
    rerun=mapping('recheck.csv')
    third=mapping('third-read.csv')
    probes=mapping('probes.jsonl')
    retests=mapping('probe-check.csv')
    check(raw.keys()==rerun.keys(),'incomplete second pass')
    check(probes.keys()==retests.keys(),'route checks')
    check({u for u,d in raw.items() if u.startswith('https://wastebins.ca/') and d['status']==200}==set(third),'primary coverage')
    for source,second in ((raw,rerun),(probes,retests)):
        for u,d in source.items():
            body(d)
            r=second[u]
            expected=d.get('headers',{}).get('location',d.get('location',''))
            check(d['status']==int(r['status']) and r['sha256']==d['sha256'] and r['location']==expected and r['match']=='1','second pass',u)
            if u in probes and d['kind']=='slash':
                check(d['status']==308 and expected==urlsplit(u).path.rstrip('/'),'slash',u)
    print('Matched',len(raw),'URL reads and',len(probes),'separate route probes by status, redirect and digest')
    for u,c in third.items():
        primary=raw[u]
        host=raw[u.replace('://','://www.')]
        check(host['status']==int(c['status'])==primary['status']==200 and c['sha256']==host['sha256']==primary['sha256'],'host or third pass',u)
    print('Matched',len(third),'successful primary reads to curl and to www')
    first=mapping('representations.jsonl');second=mapping('representations-recheck.jsonl')
    check(first.keys()==second.keys(),'representations')
    mask=re.compile(rb'(\["\$","(?:\$L[a-f0-9]+|div)",")([\w-]{21})([vm]")')
    def stable(d):
        b=(ROOT/d['path']).read_bytes()
        matches=mask.findall(b)
        check(len(matches)==2 and matches[0][1]==matches[1][1] and [m[2] for m in matches]==[b'v"',b'm"'],'unexpected component keys',d['url'])
        return mask.sub(rb'\1\3',b)
    counts=Counter()
    for u,f in first.items():
        s=second[u]
        body(f);body(s)
        check(f['status']==s['status']==200 and s['mime']==f['mime'] and f['request']==s['request'],'header mismatch',u)
        if f['sha256']!=s['sha256']:
            check(f['mode']=='flight' and stable(f)==stable(s),'unexplained component changes',u)
            counts['only framework keys changed']+=1
        else:counts['byte identical']+=1
    print('Compared',len(first),'additional representations',dict(counts))
    for kind,subset in [('flight',[u for u in third if raw[u]['mime']=='text/html' and '?' not in u]),('browser',[u for u in third if '/_next/image?' in u])]:
        check(set(subset)=={u for u,v in first.items() if v['mode']==kind},'mode coverage',kind)
    with (ROOT/'docs/pages.csv').open(encoding='utf-8') as f:pages=list(csv.DictReader(f))
    check(set(d['path'] for d in pages)=={urlsplit(u).path for u in third if raw[u]['mime']=='text/html' and '?' not in u},'inventory')
    print('Verified coverage of',len(pages),'page records')
if __name__=='__main__':validate()
