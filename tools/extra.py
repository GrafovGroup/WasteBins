"""Build the supplementary read list from the rendered requests, linked city card state and public route data."""
import re,html,json,sys
from pathlib import Path
from urllib.parse import urlsplit
urls={'/wastebins-live.js','/fr/404','/fr/robots.txt','/fr/sitemap.xml','/fr/llms.txt','/sitemap-index.xml','/sitemap.txt','/image-sitemap.xml','/en','/fr-ca','/en-ca','/sitemap.xml.gz','/sitemap_index.xml','/blog/feed.xml','/feed','/favicon-32x32.png','/humans.txt','/apple-touch-icon-precomposed.png','/fr/soumission?lane=buy&size=20&city=montreal'}
for v in ['/sitemap.xml','/sitemap-images.xml','/llms.txt','/robots.txt','/fr','/about','/fr/conditions','/fr/soumission','/contact','/terms','/privacy','/quote']:
    urls.add('https://www.wastebins.ca'+v)
data=json.loads(Path(sys.argv[1]).read_text())
for key in ['requests','links','renderedAssets']:
    urls.update(u.split('#')[0] for u in data[key] if u.startswith('https://wastebins.ca/'))
for path in ['/quote','/fr/soumission']:
    for lane in ['buy','rent']:
        for size in [10,14,20,30,40]:
            urls.add(f'{path}?lane={lane}&size={size}')
for page in sorted(Path('site').glob('*/dumpster-rental/index.html')):
    for q in re.findall(r'href="(/quote\?lane=rent&amp;size=14&amp;city=[^"]+)"',page.read_text()):
        for size in (10,14,20):
            for lane in ('rent','buy'):
                urls.add(html.unescape(q).replace('size=14',f'size={size}').replace('lane=rent','lane='+lane).replace("'",'%27'))
for s in sorted(Path('site/_next/static/chunks').glob('*.js')):
    text=s.read_text()
    if '{"/":"/fr"' in text:
        obj=json.JSONDecoder().raw_decode(text[text.index('{"/":"/fr"'):])[0]
        urls.update(obj.keys());urls.update(obj.values())
    urls.update('/_next/'+v for v in re.findall(r'(?<![\w])static/chunks/[a-zA-Z0-9_-]{8,}\.(?:js|css)',text))
Path('archive/additional-urls.txt').write_text(''.join(s+'\n' for s in sorted(urls)))
