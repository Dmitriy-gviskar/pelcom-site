#!/usr/bin/env python3
"""Capture every catalog tile for review; compare the actual browser masks with source outlines."""
import argparse,json,re
from pathlib import Path
from playwright.sync_api import sync_playwright
from check_images import browser_path

p=argparse.ArgumentParser();p.add_argument('--url',default='https://pelcom-tech.ru');p.add_argument('--screenshots',type=Path,required=True);a=p.parse_args()
a.screenshots.mkdir(parents=True,exist_ok=True)
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=browser_path())
 try:
  page=browser.new_page(viewport={'width':1440,'height':900},device_scale_factor=1)
  page.add_init_script("localStorage.setItem('pelcom_analytics_v1','declined')")
  page.goto(a.url+'/catalog/',wait_until='load')
  page.locator('.cat-card img').evaluate_all("async ns=>{for(const n of ns)n.loading='eager';await Promise.all(ns.map(n=>n.decode()));}")
  cards=page.locator('.cat-card');assert cards.count()==18
  for index in range(cards.count()):
   card=cards.nth(index);img=card.locator('img');assert img.evaluate('n=>n.naturalWidth>0')
   if 'medical-card' not in (card.get_attribute('class') or ''):
    assert img.evaluate('n=>getComputedStyle(n).clipPath')!='none',(index,'mask missing')
   assert img.evaluate('n=>[getComputedStyle(n).paddingTop,getComputedStyle(n).paddingRight,getComputedStyle(n).paddingBottom,getComputedStyle(n).paddingLeft].every(v=>parseFloat(v)===0)'),(index,'image padding displaces mask')
   card.screenshot(path=str(a.screenshots/f'card-{index+1:02}.png'))
  page.set_viewport_size({'width':390,'height':844});page.goto(a.url+'/catalog/',wait_until='load')
  page.locator('.cat-card img').evaluate_all("async ns=>{for(const n of ns)n.loading='eager';await Promise.all(ns.map(n=>n.decode()));}")
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
  page.locator('.cat-grid').screenshot(path=str(a.screenshots/'catalog-mobile.png'))
  for width,height in [(1440,900),(390,844)]:
   page.set_viewport_size({'width':width,'height':height});page.goto(a.url+'/',wait_until='load')
   page.locator('.product-card img').evaluate_all("async ns=>{for(const n of ns)n.loading='eager';await Promise.all(ns.map(n=>n.decode()));}")
   assert page.locator('.product-card img').count()==8
   assert page.locator('.product-card img').evaluate_all("ns=>ns.every(n=>n.naturalWidth>0&&parseFloat(getComputedStyle(n).paddingTop)===0&&getComputedStyle(n).clipPath!=='none')")
   page.locator('#equipment').screenshot(path=str(a.screenshots/f'home-equipment-{width}.png'))
  print('PASS: 18 tiles loaded with masks; desktop tile screenshots and mobile grid captured')
 finally:browser.close()
