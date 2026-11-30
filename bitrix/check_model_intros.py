#!/usr/bin/env python3
"""Check model introductions against the actual public catalogue, including overview counts."""
import argparse,re
from urllib.request import urlopen
from bs4 import BeautifulSoup
from pathlib import Path
from playwright.sync_api import sync_playwright
from check_images import browser_path
CATEGORIES=['kiosk','panels','tables','payment','terminals','outdoor','lectern','kids','holo','accessible','led','pylon','queue','nav']
CHANGED=['nav','tables','outdoor','lectern','terminals','holo','accessible','pylon','kids']
WORDS={'одна':1,'одно':1,'две':2,'два':2,'три':3,'четыре':4,'пять':5}
p=argparse.ArgumentParser();p.add_argument('--url',default='https://pelcom-tech.ru');p.add_argument('--output',type=Path);a=p.parse_args()
overview=BeautifulSoup(urlopen(a.url+'/catalog/').read(),'html.parser')
for slug in CATEGORIES:
 d=BeautifulSoup(urlopen(a.url+'/catalog/'+slug+'/').read(),'html.parser');cards=d.select('.model-card');assert cards,slug
 section=cards[0].find_parent('section');intro=section.select_one('.s-sub');assert intro,slug;text=intro.get_text(' ',strip=True)
 m=re.match(r'(?i)\s*(одна|одно|две|два|три|четыре|пять|\d+)\b',text)
 if m:
  word=m[1].lower();count=WORDS.get(word,int(word) if word.isdigit() else -1)
  assert count==len(cards),(slug,'intro count mismatch',count,len(cards))
 if slug in CHANGED:assert not m,(slug,'fixed numeric introduction remains')
 tile=overview.select_one('a.cat-card[href="/catalog/'+slug+'/"]');assert tile,slug
 label=tile.select_one('.cat-arrow');assert label,slug
 assert int(re.search(r'\d+',label.get_text())[0])==len(cards),(slug,'overview count mismatch')
print('PASS: all 14 introductions/overview counts checked against public cards; 9 intros free of fixed counts',flush=True)
if a.output:
 a.output.mkdir(parents=True,exist_ok=True)
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=browser_path())
  try:
   context=browser.new_context(service_workers='block');context.add_init_script("localStorage.setItem('pelcom_analytics_v1','declined')");context.route('**/*',lambda r:r.abort() if r.request.method not in ('GET','HEAD','OPTIONS') else r.continue_());page=context.new_page()
   for width,height in [(1440,1000),(390,844)]:
    page.set_viewport_size({'width':width,'height':height})
    for slug in CHANGED:
     page.goto(a.url+'/catalog/'+slug+'/',wait_until='networkidle');cards=page.locator('.model-card');assert cards.count()>0
     section=cards.first.locator('xpath=ancestor::section[1]');intro=section.locator('.s-sub');intro.scroll_into_view_if_needed()
     page.wait_for_function('(n)=>{for(let e=n;e&&e.tagName!=="BODY";e=e.parentElement)if(parseFloat(getComputedStyle(e).opacity)<.99)return false;return true}',arg=intro.element_handle())
     assert intro.is_visible()
     intro.screenshot(path=str(a.output/f'{slug}-intro-{width}.png'))
     assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
     section.screenshot(path=str(a.output/f'{slug}-{width}.png'))
  finally:browser.close()
 print('PASS: 9 model sections visible at 1440/390 px; no horizontal overflow')
