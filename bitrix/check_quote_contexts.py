#!/usr/bin/env python3
"""Test contextual inquiries with all mutating requests intercepted. No mail is sent."""
import argparse,json,re
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright
from check_images import browser_path
p=argparse.ArgumentParser();p.add_argument('--url',default='https://pelcom-tech.ru');p.add_argument('--output',type=Path,required=True);p.add_argument('--smoke',action='store_true');a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
paths=sorted({urlsplit(n.text).path for n in ET.fromstring(urlopen(a.url+'/sitemap.xml').read()).iter() if n.tag.endswith('loc')});specific=[p for p in paths if (p.startswith('/catalog/') and p!='/catalog/') or p.startswith('/solutions/') or p.startswith('/software/')];records=[]
if a.smoke:specific=[p for p in specific if p in ['/catalog/tables/table-s/','/catalog/accessible/','/solutions/museum/','/software/','/software/nav/']]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=browser_path())
 try:
  for width,height in [(1440,1000),(390,844)]:
   context=browser.new_context(viewport={'width':width,'height':height},service_workers='block');context.add_init_script("localStorage.setItem('pelcom_analytics_v1','declined')");captured=[];mode={'value':'ok'}
   def intercept(r):
    if r.request.method in ('GET','HEAD','OPTIONS'):r.continue_();return
    if '/local/tools/pelcom_lead.php' not in r.request.url:r.abort();return
    captured.append(r.request.post_data_json)
    if mode['value']=='pending':mode['route']=r;return
    if mode['value']=='network':r.abort();return
    code=500 if mode['value']=='error' else 429 if mode['value']=='rate' else 200
    r.fulfill(status=code,content_type='application/json',body=json.dumps({'ok':code==200,'message':'Тестовая ошибка'}))
   context.route('**/*',intercept);page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   def check_open(path,title,category):
    d=page.locator('dialog[data-quote-dialog]');assert d.is_visible();assert page.url==a.url+path,(path,'navigation')
    assert d.locator('h2').inner_text()==title,(path,d.locator('h2').inner_text(),title)
    assert d.locator('[name=category]').count()==1,'Duplicate category fields'
    assert d.locator('[name=category]').input_value()==category
    assert d.locator('a[href="/consent/"]').count()==1 and d.locator('a[href="/privacy/"]').count()==1
    assert d.evaluate('n=>n.getBoundingClientRect().width<=innerWidth'),(path,'dialog overflow')
    return d
   def send(d,path,category):
    f=d.locator('form');f.locator('[name=name]').fill('Тест контекста без отправки');f.locator('[name=phone]').fill('+7 999 123 45 67');f.locator('[name=message]').fill('Комментарий изменён посетителем');f.locator('[name=consent]').check();before=len(captured);f.locator('[type=submit]').click();page.wait_for_function('()=>!document.querySelector("#lpOk").hidden');assert len(captured)==before+1
    data=captured[-1];assert data['category']==category and data['page']==path and data['message']=='Комментарий изменён посетителем',data
   def general(path):
    page.evaluate('window.scrollTo(0,0)')
    button=page.locator('header [data-dialog=project]:visible')
    if button.count():button.first.click()
    else:
     page.locator('header button[aria-label="Меню"]').click();page.locator('header a[href="/#contact"]:visible').click()
    d=check_open(path,'Связаться с Pelcom','');assert page.locator('header nav.open').count()==0;assert d.locator('[type=submit]').inner_text()=='Отправить заявку';page.keyboard.press('Escape')
   for index,path in enumerate(specific):
    page.goto(a.url+path,wait_until='networkidle');h1=page.locator('h1').inner_text().strip();trigger=page.locator('.hero-actions a[href="/#contact"], .solution-hero__actions a[href="/#contact"], .cta-actions a[href="/#contact"]');assert trigger.count(),(path,'No inquiry trigger')
    if path.startswith('/catalog/'):
     name=re.split(r'\s+[—–]\s+',re.sub(r'\s+',' ',h1))[0];title=('Запросить КП на ' if len(path.strip('/').split('/'))>=3 else 'Запросить КП: ')+name;category='КП на оборудование — '+name
    elif path.startswith('/solutions/'):
     name='отраслевого проекта' if path=='/solutions/' else h1;title='Обсудить решение: '+name;category='Отраслевое решение — '+name
    else:
     name='программного обеспечения' if path=='/software/' else h1;title='Запросить демонстрацию '+name;category='Демонстрация ПО — '+name
    trigger.first.click();d=check_open(path,title,category);
    if path in ['/catalog/tables/table-s/','/catalog/accessible/','/solutions/museum/','/software/nav/']:
     d.evaluate('n=>n.scrollTop=0');d.screenshot(path=str(a.output/(path.strip('/').replace('/','-')+'-'+str(width)+'.png')))
    send(d,path,category);page.keyboard.press('Escape');general(path);records.append({'width':width,'page':path,'title':title,'category':category,'mocked':True})
    if index%10==0:print('Context cases',index+1,'/',len(specific),'at',width,flush=True)
   # The three cards that open a program inquiry directly must carry their own name.
   page.goto(a.url+'/software/',wait_until='networkidle')
   for name in ['Pelcom Расписание','Pelcom Примерочные','Pelcom Самообслуживание']:
    page.locator('a.branded-card[href="/#contact"]',has=page.locator('.branded-name',has_text=name)).click();d=check_open('/software/','Запросить демонстрацию '+name,'Демонстрация ПО — '+name)
    d.locator('[name=message]').fill('Мой собственный комментарий');page.keyboard.press('Escape')
   general('/software/')
   # Engineering and contract preparation have dedicated visible entry points.
   for path,selector,title,category in [('/', '[data-quote-kind=engineering]','Обсудить разработку оборудования','Инжиниринг — разработка оборудования'),('/service/','[data-quote-kind=service-contract]','Подготовить договор на обслуживание','Подготовка договора на сервисное обслуживание')]:
    page.goto(a.url+path,wait_until='networkidle');
    if path=='/':
     assert page.locator(selector).evaluate('n=>n.getBoundingClientRect().height>=44&&parseFloat(getComputedStyle(n).fontSize)>=16'),'Engineering CTA too small'
     page.locator('#engineering').screenshot(path=str(a.output/f'engineering-entry-{width}.png'))
    page.locator(selector).click();d=check_open(path,title,category);d.screenshot(path=str(a.output/f'{"engineering" if path=="/" else "contract"}-{width}.png'));send(d,path,category);page.keyboard.press('Escape');general(path)
   # General inquiries on other pages and formerly inline onclick buttons remain local.
   for path in ['/contacts/','/partners/','/about/']:
    page.goto(a.url+path,wait_until='networkidle');general(path)
   page.goto(a.url+'/about/',wait_until='networkidle');page.locator('.btn-band',has_text='Запросить КП').click();check_open('/about/','Связаться с Pelcom','');page.keyboard.press('Escape')
   # Context survives errors and remains frozen while a request is pending.
   page.goto(a.url+'/software/',wait_until='networkidle');trigger=page.locator('a.branded-card[href="/#contact"]',has=page.locator('.branded-name',has_text='Pelcom Расписание'));trigger.click();d=check_open('/software/','Запросить демонстрацию Pelcom Расписание','Демонстрация ПО — Pelcom Расписание');f=d.locator('form')
   for value in ['error','rate','network']:
    mode['value']=value;f.locator('[name=name]').fill('Тест');f.locator('[name=phone]').fill('+7 999 123 45 67');f.locator('[name=consent]').check();f.locator('[type=submit]').click();page.wait_for_function('()=>!!document.querySelector("#lpForm .form-err:not([hidden])")');assert f.locator('[type=submit]').is_enabled();assert f.locator('[name=category]').input_value()=='Демонстрация ПО — Pelcom Расписание'
   mode['value']='pending';f.locator('[type=submit]').click();page.wait_for_function('()=>document.querySelector("#lpForm").dataset.pending==="1"');page.keyboard.press('Escape');page.locator('a.branded-card[href="/#contact"]',has=page.locator('.branded-name',has_text='Pelcom Примерочные')).click();check_open('/software/','Запросить демонстрацию Pelcom Расписание','Демонстрация ПО — Pelcom Расписание');mode['route'].fulfill(status=200,content_type='application/json',body='{"ok":true}');page.wait_for_function('()=>!document.querySelector("#lpOk").hidden');page.keyboard.press('Escape')
   assert not errors,errors;context.close()
 finally:browser.close()
(a.output/'report.json').write_text(json.dumps(records,ensure_ascii=False,indent=2));print('PASS:', 'representative contextual requests' if a.smoke else 'contextual requests across all public equipment/solution/software routes', '; generic reset, branded software, engineering, contract, errors/pending; all POSTs mocked')
