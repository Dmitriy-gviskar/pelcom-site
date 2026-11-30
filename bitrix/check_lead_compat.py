#!/usr/bin/env python3
"""Ensure general inquiry dialogs do not acquire the partner-only company requirement."""
import argparse,json
from playwright.sync_api import sync_playwright
from check_images import browser_path
p=argparse.ArgumentParser();p.add_argument('--url',default='https://pelcom-tech.ru');a=p.parse_args()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=browser_path())
 try:
  for path in ['/','/contacts/','/partners/']:
   c=b.new_context(viewport={'width':1710,'height':900},service_workers='block');c.add_init_script("localStorage.setItem('pelcom_analytics_v1','declined')")
   captured=[]
   def intercept(r):
    if r.request.method in ['GET','HEAD','OPTIONS']:r.continue_();return
    if '/local/tools/pelcom_lead.php' in r.request.url:
     captured.append(r.request.post_data_json);r.fulfill(status=200,content_type='application/json',body='{"ok":true}')
    else:r.abort()
   c.route('**/*',intercept);page=c.new_page();page.goto(a.url+path,wait_until='load')
   trigger=page.locator('header [data-dialog="project"]:visible')
   if trigger.count():trigger.first.click()
   else:page.locator('header a[href="/#contact"]:visible').first.click()
   d=page.locator('[data-quote-dialog]');assert d.evaluate('d=>d.open')
   d.locator('[name=name]').fill('Тест общего обращения');d.locator('[name=phone]').fill('+7 (999) 123-45-67');d.locator('[name=consent]').check();d.locator('[type=submit]').click()
   page.wait_for_timeout(150);assert len(captured)==1,(path,captured)
   assert captured[0]['form']=='lpOk' and 'company' not in captured[0],(path,captured)
   assert page.locator('#lpOk').is_visible(),path
   print('PASS:',path,'general inquiry succeeds without company; request intercepted',flush=True);c.close()
 finally:b.close()
