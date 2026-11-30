#!/usr/bin/env python3
"""Detect copied retail sections and verify industry copy, metadata and quote actions."""
import argparse,re,json
from pathlib import Path
from urllib.request import urlopen
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from check_images import browser_path
EXPECTED={'mfg':['Учёт рабочего времени','Контроль доступа','Производственные дашборды','Информирование сотрудников'],'bank':['Электронная очередь','Самообслуживание','Информация об услугах','Навигация в отделении'],'transport':['Навигация по терминалам','Информация о рейсах','Справочная информация','Самостоятельная регистрация'],'museum':['Интерактивные экспонаты','Аудиогиды','Виртуальные экспозиции','Навигация по музею']}
p=argparse.ArgumentParser();p.add_argument('--url');p.add_argument('--output',type=Path);a=p.parse_args();snapshots={}
for slug in ['retail','gos','med','edu','business']+list(EXPECTED):
 raw=urlopen(a.url+'/solutions/'+slug+'/').read() if a.url else Path('pelcom-solution-'+slug+'.html').read_bytes();d=BeautifulSoup(raw,'html.parser')
 sections=d.select('section.solution-section');assert len(sections)==2,slug
 texts=[n.get_text(' ',strip=True) for n in sections];snapshots[slug]=texts
 if slug in EXPECTED:
  assert [h.get_text(' ',strip=True) for h in sections[0].select('h3')]==EXPECTED[slug],(slug,'wrong task headings')
  assert len(sections[1].select('tr'))==5
  for text in texts:
   assert text not in snapshots['retail'],(slug,'retail copy')
   assert not any(x in text.lower() for x in ['поиск магазинов','программа лояльности','рекламы и акций','все товары на сенсорном'])
  hero=d.select_one('.solution-hero__description').get_text(' ',strip=True)
  assert d.select_one('meta[name=description]')['content']==hero,(slug,'SEO copy')
  for prop in ['og:description']:
   tag=d.select_one('meta[property="'+prop+'"]');assert tag and tag['content']==hero
  assert d.select_one('link[rel=canonical]')['href']=='https://pelcom-tech.ru/solutions/'+slug+'/'
for index in [0,1]:assert len({texts[index] for texts in snapshots.values()})==len(snapshots),'duplicate industry sections'
print('PASS: all 9 solution pages have distinct task/equipment sections; 4 industry descriptions and metadata verified',flush=True)
if a.url and a.output:
 a.output.mkdir(parents=True,exist_ok=True)
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=browser_path())
  try:
   context=browser.new_context(service_workers='block');context.add_init_script("localStorage.setItem('pelcom_analytics_v1','declined')")
   context.route('**/*',lambda r:r.abort() if r.request.method not in ('GET','HEAD','OPTIONS') else r.continue_());page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   for width,height in [(1440,1000),(390,844)]:
    page.set_viewport_size({'width':width,'height':height})
    for slug in EXPECTED:
     page.goto(a.url+'/solutions/',wait_until='networkidle');link=page.locator('a.sol-card[href="/solutions/'+slug+'/"]');assert link.count()==1;link.click();page.wait_for_load_state('networkidle');assert page.url==a.url+'/solutions/'+slug+'/'
     assert page.locator('.feat-card h3').all_text_contents()==EXPECTED[slug]
     assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
     assert page.locator('.st td:first-child').evaluate_all("cells=>cells.every(cell=>{const node=cell.firstChild;if(!node||node.nodeType!==3)return true;return [...node.textContent.matchAll(/\\S+/g)].every(m=>{const r=document.createRange();r.setStart(node,m.index);r.setEnd(node,m.index+m[0].length);return r.getClientRects().length<=1})})"),'equipment label broken inside word'
     page.locator('section.solution-section').first.screenshot(path=str(a.output/f'{slug}-tasks-{width}.png'))
     page.locator('section.solution-section').last.screenshot(path=str(a.output/f'{slug}-equipment-{width}.png'))
     page.locator('.solution-hero__actions a').first.click();assert page.locator('dialog[data-quote-dialog]').is_visible();page.keyboard.press('Escape')
   assert not errors,errors
  finally:browser.close()
 print('PASS: 4 overview links, desktop/mobile industry blocks, quote dialogs; no submissions')
