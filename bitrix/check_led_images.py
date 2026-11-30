#!/usr/bin/env python3
"""Verify the customer LED PNG across catalog callers and model detail."""
import argparse
from pathlib import Path
from hashlib import sha256
from urllib.request import urlopen
from urllib.parse import urljoin,urlsplit
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from check_images import browser_path

OLD=('img/renders/led.jpg','1vfz3206gbo94syow4y1hwwk361cpd08.jpg')
DIGEST='671a5f3b137f8950a0add82b539ab2effdeb3ea44be3fd22f06b59b9322de7f9'
PATHS=['/catalog/','/catalog/led/','/catalog/led/led-indoor/']
SELECTORS=['a[href="/catalog/led/"] img','a[href="/catalog/led/led-indoor/"] img','.hero-svg img']
def check(base,output=None,scan=False):
 cache={}
 def is_new(src):
  u=urljoin(base,src)
  if u not in cache:cache[u]=sha256(urlopen(u,timeout=20).read()).hexdigest()
  return cache[u]==DIGEST
 for path,sel in zip(PATHS,SELECTORS):
  s=BeautifulSoup(urlopen(base+path,timeout=20).read(),'html.parser');img=s.select_one(sel)
  assert img and is_new(img['src']),(path,'customer PNG missing')
  assert not any(t in str(s.select('img')) for t in OLD),(path,'old LED image remains')
 if scan:
  sitemap=ET.fromstring(urlopen(base+'/sitemap.xml',timeout=20).read());urls=[e.text for e in sitemap.iter() if e.tag.endswith('loc')]
  for url in urls:
   assert urlsplit(url).netloc==urlsplit(base).netloc
   s=BeautifulSoup(urlopen(url,timeout=20).read(),'html.parser')
   assert not any(t in str(s.select('img')) for t in OLD),(url,'old LED remains')
  print('PASS: no old LED img in',len(urls),'sitemap routes',flush=True)
 if output:output.mkdir(parents=True,exist_ok=True)
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=browser_path())
  try:
   page=browser.new_page();page.add_init_script("localStorage.setItem('pelcom_analytics_v1','declined')")
   page.route('**/*',lambda r:r.continue_() if r.request.method=='GET' and urlsplit(r.request.url).netloc==urlsplit(base).netloc else r.abort())
   for width,height in [(1440,1000),(390,844)]:
    page.set_viewport_size({'width':width,'height':height})
    for i,(path,sel) in enumerate(zip(PATHS,SELECTORS)):
     requests=[]
     def track(r):requests.append(r.url)
     page.on('request',track)
     page.goto(base+path,wait_until='networkidle');img=page.locator(sel);img.scroll_into_view_if_needed();page.wait_for_timeout(800)
     assert img.evaluate("n=>n.complete&&n.naturalWidth===1609&&n.naturalHeight===977&&getComputedStyle(n).clipPath==='none'")
     assert not any(t in u for t in OLD for u in requests),(path,'old image requested')
     assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+2'),path
     if output:img.locator('xpath=..').screenshot(path=str(output/f'led-{i}-{width}.png'))
     page.remove_listener('request',track)
    # Direct caller: model card opens the detail page with the same customer image.
    page.goto(base+'/catalog/led/',wait_until='networkidle');page.locator('a[href="/catalog/led/led-indoor/"]').first.click();page.wait_for_url('**/catalog/led/led-indoor/')
    page.locator('.hero-svg img').scroll_into_view_if_needed();page.locator('.hero-svg img').evaluate('n=>n.decode()');assert page.locator('.hero-svg img').evaluate('n=>n.complete&&n.naturalWidth===1609')
    print('PASS: all LED callers/detail, new PNG without old mask/requests,',width,'px',flush=True)
  finally:browser.close()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--url',default='https://pelcom-tech.ru');p.add_argument('--output',type=Path);p.add_argument('--scan-sitemap',action='store_true');a=p.parse_args();check(a.url.rstrip('/'),a.output,a.scan_sitemap)
