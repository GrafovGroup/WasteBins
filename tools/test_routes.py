"""Check recorded redirects, canonical HTTP paths and error statuses against local preview."""
from pathlib import Path
from http.client import HTTPConnection
from urllib.parse import urlsplit
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import json,sys,hashlib
ROOT=Path(__file__).resolve().parents[1]
base=urlsplit(sys.argv[1])
assert base.hostname=='127.0.0.1' and base.scheme=='http' and base.port
def test(d):
    u=urlsplit(d['url']);p=u.path
    c=HTTPConnection(base.hostname,base.port,timeout=12)
    if u.query:p+='?'+u.query
    c.request('GET',p);r=c.getresponse();b=r.read()
    if d['status']==200 and d['mime']!='text/html':assert hashlib.sha256(b).hexdigest()==d['sha256'],p
    assert r.status==d['status'],(p,r.status,d['status'])
    if r.status in (307,308):
        dest=d['location'] if 'location' in d else d['redirect'].replace('https://wastebins.ca','')
        assert r.getheader('Location')==dest,(p,dest,r.getheader('Location'))
    if r.status==404:assert b'Page not found' in b,p
    c.close();return r.status
if __name__=='__main__':
    rows=[r for f in ['responses','probes'] for r in map(json.loads,(ROOT/'archive'/(f+'.jsonl')).read_text().splitlines()) if r['url'].startswith('https://wastebins.ca/') and (r['status']!=200 or (r['mime']!='application/javascript' and '/_next/' not in r['url']))]
    with ThreadPoolExecutor(6) as pool:print(json.dumps(dict(Counter(pool.map(test,rows))),indent=2))
