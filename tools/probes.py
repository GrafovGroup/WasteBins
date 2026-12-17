"""Bounded public route checks for the client city/size builders and slash variants."""
from recheck import fetch,HEADERS
from pathlib import Path
from capture import write
import httpx,hashlib,json,datetime,time,sys,re
from concurrent.futures import ThreadPoolExecutor

def check(client,item):
    kind,u=item
    r=fetch(u,client,delay=.235)
    sha=hashlib.sha256(r.content).hexdigest()
    path='archive/probes/'+sha+'.body'
    write(Path(path),r.content)
    return dict(url=u,kind=kind,sha256=sha,path=path,status=r.status_code,location=r.headers.get('location',''),mime=r.headers.get('content-type',''),size=len(r.content),retrieved=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))

def main():
    queue=[]
    urls=re.findall('<loc>https://wastebins.ca(.*?)</loc>',Path('site/sitemap.xml').read_text())
    cities=[p.split('/')[2] for p in urls if re.fullmatch('/fr/[^/]+/location-conteneur-a-dechets',p)]
    assert len(cities)==60
    for city in cities:
        for size in (10,14,20,30,40):
            for path in [f'/{city}/{size}-yard-dumpster-rental',f'/fr/{city}/location-conteneur-{size}-verges']:
                queue.append(('city-size-builder','https://wastebins.ca'+path))
    def add_slash():
        for p in sorted(Path('site').rglob('index.html')):
            route=p.parent.relative_to('site').as_posix()
            if route not in ('.','fr'):
                queue.append(('slash','https://wastebins.ca/'+route+'/'))
    add_slash()
    out=Path('archive/probes.jsonl')
    seen={d['url'] for d in map(json.loads,out.open())} if out.exists() else set()
    with httpx.Client(http2=True,timeout=40) as client, ThreadPoolExecutor(2) as pool, out.open('a') as f:
        for i in range(2):
            for d in pool.map(lambda q:check(client,q),[q for q in queue if q[1] not in seen]):
                seen.add(d['url'])
                f.write(json.dumps(d,sort_keys=True)+'\n');f.flush()
                if (d['kind']=='slash' and d['status']!=308) or (d['kind']!='slash' and d['status']!=404):print(d['status'],d['url'])
                if len(seen)%100==0:print(len(seen))
            queue.clear();add_slash()
if __name__=='__main__':main()
