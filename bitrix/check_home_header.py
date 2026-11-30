#!/usr/bin/env python3
"""Check full visibility and operation of the home header at responsive boundaries."""
import argparse,json
from pathlib import Path
from playwright.sync_api import sync_playwright
from check_images import browser_path
WIDTHS=[320,390,680,681,1024,1329,1330,1366,1440,1535,1536,1600,1710,1920]

def inspect(page):
 return page.evaluate('''() => {
 const header=document.querySelector('header.header'),r=header.getBoundingClientRect();
 const visible=n=>!!n.getClientRects().length&&getComputedStyle(n).visibility!=='hidden';
 const nodes=[...header.querySelectorAll('a,button')].filter(visible);
 const items=nodes.map(n=>{const b=n.getBoundingClientRect();return {text:n.textContent.trim()||n.getAttribute('aria-label'),left:b.left,right:b.right,top:b.top,bottom:b.bottom};});
 return {viewport:innerWidth,scrollWidth:document.documentElement.scrollWidth,header:{left:r.left,right:r.right,top:r.top,bottom:r.bottom},items};
 }''')

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--url',default='https://pelcom-tech.ru');p.add_argument('--output',type=Path,default=Path('work/header-check'));p.add_argument('--old',action='store_true');a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=browser_path())
  try:
   page=browser.new_page(reduced_motion='reduce');page.add_init_script("localStorage.setItem('pelcom_analytics_v1','declined')")
   page.goto(a.url+'/',wait_until='load');page.evaluate('document.fonts.ready')
   failures=[]
   for width in WIDTHS:
    page.set_viewport_size({'width':width,'height':900 if width>680 else 844});page.wait_for_timeout(100)
    data=inspect(page);(a.output/f'header-{width}.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
    outside=[n for n in data['items'] if n['left']<0 or n['right']>width+1 or n['bottom']>data['header']['bottom']+1]
    if outside or data['scrollWidth']>width+1:failures.append({'width':width,'outside':outside,'scrollWidth':data['scrollWidth']})
    if a.old:continue
    assert not outside,(width,'header controls clipped',outside)
    assert data['scrollWidth']<=width+1,(width,'horizontal overflow',data)
    ordered=sorted(data['items'],key=lambda n:n['left'])
    for left,right in zip(ordered,ordered[1:]):
     assert left['right']<=right['left']+1,(width,'header controls overlap',left,right)

    menu=page.locator('header .menu');nav=page.locator('#site-nav')
    if menu.is_visible():
     menu.click();assert nav.is_visible();assert menu.get_attribute('aria-expanded')=='true'
     assert nav.locator('a:visible').count()>=7
     page.keyboard.press('Escape');assert not nav.is_visible();assert menu.get_attribute('aria-expanded')=='false'
    # The request entry is accessible either in the header or its open menu.
    cta=page.locator('header .header-actions [data-dialog="project"]')
    if cta.is_visible():cta.click()
    else:
     menu.click();nav.locator('a[href="/#contact"]').click()
    dialog=page.locator('[data-quote-dialog]');assert dialog.evaluate('d=>d.open'),(width,'request form not opened')
    page.keyboard.press('Escape')
    page.locator('body').click(position={'x':1,'y':1})
    page.screenshot(path=str(a.output/f'header-{width}.png'))
    print('PASS:',width,'all header controls visible; navigation and request form work',flush=True)
   if a.old:
    assert any(f['width']==1366 for f in failures),'Old clipping did not reproduce'
    print(json.dumps(failures,ensure_ascii=False),flush=True)
  finally:browser.close()
