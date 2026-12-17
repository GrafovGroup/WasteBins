#!/usr/bin/env python3
"""Exercise the archived 404 and FAQ redirect examples against a local preview."""
from pathlib import Path
import argparse
import json
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from visual import REF, ORIGIN
from visual_compare import compare_images

def run(base):
    rows=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',args=['--disable-background-networking','--no-first-run'])
        version=browser.version
        for item in json.loads((REF/'index.json').read_text(encoding='utf-8')):
            if item['state']!='faq-redirect' and item['status']!=404: continue
            width,height=item['viewport']
            mobile=item['device']=='mobile'
            page=browser.new_page(viewport={'width':width,'height':height},locale=item['language']+'-CA',
                is_mobile=mobile,has_touch=mobile,timezone_id='America/Toronto',reduced_motion='reduce',
                service_workers='block')
            issues=[]
            def intercept(route):
                request=route.request
                if request.url.startswith(base+'/') and request.method=='GET':return route.continue_()
                issues.append('Blocked '+request.method+' '+request.url)
                return route.abort()
            page.route('**/*',intercept)
            page.on('pageerror',lambda e:issues.append(str(e)))
            def response_status(r):
                if r.status>=400 and r.request.resource_type!='document':
                    issues.append([r.status,r.url.removeprefix(base)])
            page.on('response',response_status)
            path=item['url'].removeprefix(ORIGIN)
            response=page.goto(base+path,wait_until='load')
            page.wait_for_timeout(480)
            page.evaluate('async()=>{await document.fonts.ready}')
            result=dict(path=path,viewport=item['viewport'],image=item['image'],status=response.status,
                destination=page.url.removeprefix(base),scrollY=page.evaluate('scrollY'),
                referenceScrollY=item['scrollY'],issues=issues)
            if result['status']!=item['status'] or result['destination']!=item['finalUrl'].removeprefix(ORIGIN):
                issues.append('Navigation did not match the live example')
            if item['state']=='faq-redirect':
                request=response.request.redirected_from
                result['initialStatus']=request.response().status if request else None
                if result['initialStatus']!=item['initialStatus']:issues.append('Wrong redirect status')
                box=page.locator('#faq h2').first.bounding_box()
                nav=page.locator('nav.top').first.bounding_box()
                result['headingY']=box['y']
                if box['y']<nav['y']+nav['height'] or box['y']+box['height']>height:
                    issues.append('FAQ heading outside visible area')
            else:
                result['heading']=page.locator('h1').first.inner_text()
                if result['heading']!='Page not found':issues.append('Different error message')
                raw=page.screenshot(full_page=True,type='jpeg',quality=91)
                result.update(compare_images((REF/item['image']).read_bytes(),raw))
            rows.append(result)
            page.close()
        browser.close()
    return dict(browser=version,rowsWithIssues=sum(bool(r['issues']) for r in rows),results=rows)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',default='http://127.0.0.1:8787')
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    base=args.base.rstrip('/')
    if base!=f'http://127.0.0.1:{urlsplit(base).port}':parser.error('Use http://127.0.0.1:PORT only')
    report=run(base)
    args.out.parent.mkdir(exist_ok=True,parents=True)
    args.out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(len(report['results']),'checks,',report['rowsWithIssues'],'with issues')
    if report['rowsWithIssues'] or len(report['results'])!=8:raise SystemExit(1)
