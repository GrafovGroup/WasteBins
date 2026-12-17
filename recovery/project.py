#!/usr/bin/env python3
"""Independent WasteBins.ca builder and loopback-only preview. Python 3.9+ standard library."""
import argparse, json, os, re, sys, shutil, mimetypes
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, unquote

HOME=Path(__file__).resolve().parent
def apply(template,fields):
    def lookup(m):
        k=m[1]
        if k in fields:return fields[k]
        if k.startswith(('current','active')):return ''
        if k.startswith('ink'):return 'rgba(255,255,255,.85)'
        if k.startswith('border'):return 'transparent'
        raise KeyError(k)
    return re.sub(r'\{\{([a-zA-Z_0-9]+)\}\}',lookup,template)
def build(output):
    if output.exists():raise SystemExit(f'Use a new export folder to avoid losing edits: {output}')
    if output.resolve().is_relative_to((HOME/'public').resolve()):raise SystemExit('Do not export inside public/')
    templates={f.stem:f.read_text(encoding='utf8') for f in (HOME/'templates').glob('*.html')}
    shutil.copytree(HOME/'public',output)
    count=0
    for folder in sorted((HOME/'pages').rglob('page.json')):
        p=folder.parent
        data=json.loads(folder.read_text(encoding='utf8'))
        for name in ('navigation','footer','sticky'):
            data[name]=apply(templates[data[name]],data['values']) if data[name] else ''
        for name in ('head','body'):
            data[name]=(p/(name+'.html')).read_text(encoding='utf8')
        body=apply(data['body'],data)
        result=apply(templates['layout'],dict(data,body=body))
        if '{{' in result and re.search(r'\{\{[a-zA-Z_0-9]+\}\}',result):raise ValueError(p)
        out=output/p.relative_to(HOME/'pages')/'index.html'
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_bytes(result.encode('utf8'))
        count+=1
    print(f'Built {count} pages in {output}',flush=True)

class Server(ThreadingHTTPServer):
    request_queue_size=128
    daemon_threads=True

def serve(root,port):
    if not (root/'index.html').is_file():raise SystemExit('Build the site first.')
    redirects=json.loads((root/'redirects.json').read_text(encoding='utf8'))
    class Handler(SimpleHTTPRequestHandler):
        disable_nagle_algorithm=True
        protocol_version='HTTP/1.1'
        extensions_map={**SimpleHTTPRequestHandler.extensions_map,'.woff2':'font/woff2','.webp':'image/webp','.svg':'image/svg+xml','.js':'text/javascript'}
        def __init__(self,*a):super().__init__(*a,directory=str(root))
        def log_message(self,*a):pass
        def list_directory(self,path):self.send_error(404)
        def end_headers(self):
            self.send_header('X-Robots-Tag','noindex, nofollow')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Cache-Control','no-cache')
            super().end_headers()
        def send_head(self):
            u=urlsplit(self.path)
            if u.netloc or u.scheme or '..' in unquote(u.path).split('/') or '\\' in unquote(u.path):
                self.send_error(400);return
            p=Path(self.translate_path(u.path))
            if not p.resolve().is_relative_to(root.resolve()):
                self.send_error(403);return
            if u.path in redirects:
                code,dest=redirects[u.path]
                if u.query and '?' not in dest:
                    dest=dest.split('#')[0]+'?'+u.query+('#'+dest.split('#')[1] if '#' in dest else '')
                self.send_response(code);self.send_header('Location',dest)
                self.send_header('Content-Length','0');self.end_headers();return
            if u.path=='/index.html' or not p.exists() or (p.is_dir() and not (p/'index.html').exists()):
                missing=root/('fr/404.html' if u.path.startswith('/fr/') else '404.html')
                self.send_response(404)
                self.send_header('Content-Type','text/html; charset=utf-8')
                self.send_header('Content-Length',str(missing.stat().st_size))
                self.end_headers()
                return missing.open('rb')
            if p.is_dir() and (p/'index.html').is_file():
                if u.path!='/' and u.path.endswith('/'):
                    self.send_response(308)
                    self.send_header('Location',u.path.rstrip('/')+('?' + u.query if u.query else ''))
                    self.send_header('Content-Length','0');self.end_headers();return
                self.path=u.path.rstrip('/')+'/index.html'
            return super().send_head()
        def do_POST(self):self.send_error(405,'Offline preview. No data is accepted.')
    print(f'Preview at http://127.0.0.1:{port}/ (Ctrl+C to stop)',flush=True)
    try:Server(('127.0.0.1',port),Handler).serve_forever()
    except KeyboardInterrupt:pass
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('build','serve','preview'))
    parser.add_argument('folder',nargs='?',type=Path,default=HOME/'dist')
    parser.add_argument('--port',type=int,default=8787)
    args=parser.parse_args()
    if args.action=='build':build(args.folder)
    elif args.action=='serve':serve(args.folder,args.port)
    else:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/'export'
            build(folder);serve(folder,args.port)
