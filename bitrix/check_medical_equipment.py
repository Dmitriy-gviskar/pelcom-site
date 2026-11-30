#!/usr/bin/env python3
"""Verify the three requested medical entries, originals, responsive layout and quote actions."""
import argparse,json,hashlib
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
from PIL import Image
from playwright.sync_api import sync_playwright
from check_images import browser_path
ITEMS=[('medical-post','Медицинский пост','IMG_1092-no-bg-preview-carve.photos.png'),('pre-trip-terminal','Предрейсовый терминал','02_stoyka_skaner.png'),('digital-medical-cabinet','Цифровой медицинский кабинет','04_terminal_shkaf.png')]
p=argparse.ArgumentParser();p.add_argument('--url',default='https://pelcom-tech.ru');p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
manifest=json.loads(Path('docs/reference/medical-equipment/manifest.json').read_text())
for item in manifest['files']:
 data=urlopen(a.url+'/img/medical-equipment/'+item['file']).read();assert hashlib.sha256(data).hexdigest()==item['sha256']
 im=Image.open(BytesIO(data));assert im.mode=='RGBA' and im.getpixel((0,0))[3]==0
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=browser_path())
 try:
  context=browser.new_context(service_workers='block');context.add_init_script("localStorage.setItem('pelcom_analytics_v1','declined')")
  context.route('**/*',lambda route:route.abort() if route.request.method not in ('GET','HEAD','OPTIONS') else route.continue_())
  page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  for width,height in [(1366,900),(390,844),(320,700)]:
   page.set_viewport_size({'width':width,'height':height});page.goto(a.url+'/catalog/',wait_until='networkidle')
   assert page.locator('.cat-card').count()==18
   for slug,name,file in ITEMS:
    card=page.locator('.medical-card',has=page.locator('h3',has_text=name));assert card.count()==1
    assert '/catalog/'+slug+'/' in card.get_attribute('href')
    assert not card.locator('.cat-price').count()
    assert card.locator('img').evaluate('n=>getComputedStyle(n).backgroundColor==="rgba(0, 0, 0, 0)"')
    card.screenshot(path=str(a.output/f'{slug}-card-{width}.png'))
    page.goto(a.url+'/catalog/'+slug+'/',wait_until='networkidle');assert page.locator('h1').inner_text()==name
    assert page.locator('link[rel=canonical]').get_attribute('href')=='https://pelcom-tech.ru/catalog/'+slug+'/'
    assert page.locator('.medical-photo').count()==(2 if slug=='medical-post' else 1)
    assert page.locator('.medical-photo').evaluate_all('ns=>ns.every(n=>n.complete&&n.naturalWidth>0&&parseFloat(getComputedStyle(n).paddingTop)===0&&getComputedStyle(n).filter==="none")')
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+2'),(slug,width,'overflow')
    assert page.locator('.png-header .png-header-actions').evaluate('(n)=>{const r=n.getBoundingClientRect();return !r.width||(r.left>=0&&r.right<=innerWidth)}'),(slug,width,'header clipping')
    page.screenshot(path=str(a.output/f'{slug}-{width}.png'),full_page=True)
    page.locator('.hero-actions [data-dialog=project]').click();dialog=page.locator('dialog[data-quote-dialog]');assert dialog.is_visible();assert dialog.locator('[name=phone]').is_editable();page.keyboard.press('Escape');assert not dialog.is_visible()
    page.goto(a.url+'/catalog/',wait_until='networkidle')
  assert not errors,errors
 finally:browser.close()
print('PASS: 3 entries, 4 original transparent PNGs, 3 widths, quote dialogs; no submissions')
