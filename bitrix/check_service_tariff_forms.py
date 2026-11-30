#!/usr/bin/env python3
"""Service tariff form regression. Every mutating request is mocked or blocked."""
import argparse,json
from pathlib import Path
from playwright.sync_api import sync_playwright
from check_images import browser_path
PLANS=[('basic','Базовый'),('standard','Стандарт'),('premium','Премиум')]
p=argparse.ArgumentParser();p.add_argument('--url',default='https://pelcom-tech.ru');p.add_argument('--output',type=Path,required=True);a=p.parse_args();assert "'category'=>'Категория'" in Path('bitrix/overlay/local/tools/pelcom_lead.php').read_text();a.output.mkdir(parents=True,exist_ok=True);results=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=browser_path())
 try:
  for width,height in [(1440,1000),(390,844),(320,568)]:
   context=browser.new_context(viewport={'width':width,'height':height},service_workers='block');context.add_init_script("localStorage.setItem('pelcom_analytics_v1','declined')")
   captured=[];mode={'value':'success'}
   def intercept(r):
    if r.request.method in ('GET','HEAD','OPTIONS'):r.continue_();return
    if '/local/tools/pelcom_lead.php' not in r.request.url:r.abort();return
    captured.append(r.request.post_data_json)
    if mode['value']=='network':r.abort();return
    if mode['value']=='pending':mode['route']=r;return
    status=500 if mode['value']=='error' else 429 if mode['value']=='rate' else 200
    r.fulfill(status=status,content_type='application/json',body=json.dumps({'ok':status==200,'message':'Тестовая ошибка сервера' if status==500 else 'Подождите перед повторной отправкой'}))
   context.route('**/*',intercept);page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.goto(a.url+'/service/',wait_until='networkidle');assert page.locator('.btn-pkg[data-service-plan]').count()==3,'Tariff buttons still navigate away'
   dialog=page.locator('dialog[data-quote-dialog]');form=dialog.locator('form');submit=form.locator('[type=submit]')
   def open_plan(key,name):
    page.locator(f'[data-service-plan="{key}"]').click();assert page.url==a.url+'/service/'
    assert dialog.is_visible();assert dialog.locator('h2').inner_text()=='Заявка на сервисное обслуживание'
    assert dialog.locator('[data-service-plan-summary]').inner_text()=='Выбранный тариф: '+name
    assert form.locator('[name=category]').input_value()=='Сервисное обслуживание — тариф «'+name+'»'
    assert 'подберём оборудование' not in dialog.inner_text().lower()
    assert 'обслуживанию' in form.locator('label[for=quote-field-3]').inner_text()
   def fill():
    form.locator('[name=name]').fill('Тест без отправки');form.locator('[name=phone]').fill('+7 999 123 45 67');form.locator('[name=message]').fill('Тестовая задача по обслуживанию');form.locator('[name=consent]').check()
   for key,name in PLANS:
    before=len(captured);open_plan(key,name);submit.click();page.wait_for_timeout(80);assert len(captured)==before,'Empty form submitted'
    fill();form.locator('[name=consent]').uncheck();submit.click();page.wait_for_timeout(80);assert len(captured)==before,'Consent ignored';form.locator('[name=consent]').check()
    assert form.locator('a[href="/consent/"]').count()==1 and form.locator('a[href="/privacy/"]').count()==1
    assert form.evaluate('n=>n.classList.contains("ym-hide-content")')
    assert dialog.evaluate('n=>n.getBoundingClientRect().width<=innerWidth')
    assert form.locator('.form-err').is_hidden(),'Corrected fields retain a stale error'
    dialog.evaluate('n=>n.scrollTop=0')
    dialog.screenshot(path=str(a.output/f'{key}-{width}.png'))
    submit.click();page.wait_for_function('()=>!document.querySelector("#lpOk").hidden');assert len(captured)==before+1
    payload=captured[-1];assert payload['page']=='/service/' and payload['category']=='Сервисное обслуживание — тариф «'+name+'»' and payload['message']=='Тестовая задача по обслуживанию'
    assert 'сервисного обслуживания' in page.locator('#lpOk').inner_text()
    page.keyboard.press('Escape');assert not dialog.is_visible()
    results.append({'width':width,'plan':key,'payload_category':payload['category'],'request_mocked':True})
   # Switching plans preserves the user's edited comment and updates the independently sent category.
   open_plan('basic','Базовый');form.locator('[name=message]').fill('Мой комментарий');page.keyboard.press('Escape');open_plan('standard','Стандарт');assert form.locator('[name=message]').input_value()=='Мой комментарий';page.keyboard.press('Escape')
   # Error modes retain the data, restore submit and allow reopening.
   for response in ['error','rate','network']:
    mode['value']=response;open_plan('premium','Премиум');fill();before=len(captured);submit.click();page.wait_for_function('()=>!!document.querySelector("#lpForm .form-err:not([hidden])")');assert len(captured)==before+1 and submit.is_enabled();assert form.locator('[name=category]').input_value().endswith('«Премиум»');page.keyboard.press('Escape')
   mode['value']='pending';open_plan('basic','Базовый');fill();before=len(captured);submit.click();page.wait_for_function('()=>document.querySelector("#lpForm").dataset.pending==="1"');assert submit.is_disabled();form.evaluate('f=>f.requestSubmit()');assert len(captured)==before+1
   page.keyboard.press('Escape');page.locator('[data-service-plan=premium]').click();assert dialog.locator('[data-service-plan-summary]').inner_text().endswith('Базовый'),'Pending request changed tariff'
   mode['route'].fulfill(status=200,content_type='application/json',body='{"ok":true}');page.wait_for_function('()=>!document.querySelector("#lpOk").hidden');page.keyboard.press('Escape')
   # General inquiry must not inherit the service tariff after success.
   mode['value']='success';page.locator('.pelcom-contact-trigger').click() if page.locator('.pelcom-contact-trigger').count() else page.locator('[data-dialog=project]:visible').last.click()
   assert dialog.is_visible();assert dialog.locator('h2').inner_text()=='Связаться с Pelcom';assert dialog.locator('[data-service-plan-summary]').is_hidden();assert form.locator('[name=category]').input_value()==''
   fill();submit.click();page.wait_for_function('()=>!document.querySelector("#lpOk").hidden');assert captured[-1]['category']==''
   assert page.url==a.url+'/service/' and not errors,errors
   context.close()
 finally:browser.close()
(a.output/'report.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
print('PASS: all 3 tariffs at 1440/390/320; local modal/context, mocked payloads, validation, errors, switching, pending guard and generic reset; no real submissions')
