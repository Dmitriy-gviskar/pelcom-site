#!/usr/bin/env python3
"""Audit the live partner form with every mutating browser request intercepted."""
import argparse,json
from pathlib import Path
from playwright.sync_api import sync_playwright
from check_images import browser_path

p=argparse.ArgumentParser();p.add_argument('--url',default='https://pelcom-tech.ru');p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
report={'page':a.url+'/partners/','real_submissions':0,'viewports':[]}
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=browser_path())
 try:
  for w,h in [(1440,1000),(390,844),(320,568)]:
   context=browser.new_context(viewport={'width':w,'height':h},service_workers='block',reduced_motion='reduce')
   context.add_init_script("localStorage.setItem('pelcom_analytics_v1','declined')")
   state={'mode':'success','requests':[],'held':[],'blocked_other':[]}
   def intercept(route):
    req=route.request
    if req.method in ['GET','HEAD','OPTIONS']:route.continue_();return
    if '/local/tools/pelcom_lead.php' not in req.url:
     state['blocked_other'].append(req.url);route.abort();return
    state['requests'].append({'url':req.url,'method':req.method,'payload':req.post_data_json})
    mode=state['mode']
    if mode=='pending':state['held'].append(route);return
    if mode=='network':route.abort();return
    status=200 if mode=='success' else (429 if mode=='rate' else 500)
    msg={'success':'TEST ONLY','rate':'Подождите 30 секунд перед повторной отправкой','error':'Тестовая ошибка сервера'}[mode]
    route.fulfill(status=status,content_type='application/json',body=json.dumps({'ok':status==200,'message':msg}))
   context.route('**/*',intercept)
   page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   def load():
    page.goto(report['page'],wait_until='load')
    f=page.locator('form[data-ok="partnerOk"]');f.scroll_into_view_if_needed();return f
   def fill(f):
    f.locator('[name="name"]').fill('Тест формы без отправки')
    f.locator('[name="phone"]').fill('+7 999 123 45 67')
    f.locator('[name="company"]').fill('Тестовая компания')
    f.locator('[name="email"]').fill('test@example.invalid')
    f.locator('[name="region"]').fill('Тестовый регион')
    f.locator('[name="industry"]').select_option(label='Медицина и здравоохранение')
    f.locator('[name="message"]').fill('Проверка интерфейса. На сервер не отправляется.')
    f.locator('[name="consent"]').check()
   f=load();checks=[]
   metadata=f.evaluate('''f=>({fields:[...f.elements].filter(e=>e.name).map(e=>({name:e.name,required:e.required,type:e.type,classes:e.className,masked:!!e.closest('.ym-hide-content,.ym-disable-keys,[data-ym-mask]')})),links:[...f.querySelectorAll('a')].map(a=>({href:a.href,target:a.target})),formMasked:!!f.closest('.ym-hide-content')})''')
   for label,field,value in [('empty',None,None),('short_phone','phone','123'),('letters_phone','phone','abcdefg'),('empty_name','name',''),('spaces_name','name','   '),('empty_company','company',''),('invalid_email','email','bad-email'),('no_consent','consent',None)]:
    f=load()
    if label!='empty':fill(f)
    if field=='consent':f.locator('[name="consent"]').uncheck()
    elif field:f.locator('[name="'+field+'"]').fill(value)
    count=len(state['requests']);f.locator('[type="submit"]').click();page.wait_for_timeout(150)
    passed=len(state['requests'])==count and f.is_visible() and not page.locator('#partnerOk').is_visible()
    checks.append({'case':label,'passed':passed,'error':f.locator('.form-err').inner_text() if f.locator('.form-err').count() else ''})
   f=load();fill(f);f.locator('[name="phone"]').fill('+79991234567');formatted=f.locator('[name="phone"]').input_value()
   # Deliberately malformed strings reveal the actual validation boundary.
   for label,field,value in [('letters_with_digits','phone','+7 abc 999 123 45 67'),('seven_digits','phone','1234567'),('spaces_company','company','   ')]:
    f=load();fill(f);f.locator('[name="'+field+'"]').fill(value)
    state['mode']='error';count=len(state['requests']);f.locator('[type="submit"]').click();page.wait_for_timeout(150)
    checks.append({'case':label,'request_accepted_by_client':len(state['requests'])>count,'submitted_value':value})
   for mode in ['error','network','rate']:
    f=load();fill(f);state['mode']=mode;count=len(state['requests']);f.locator('[type="submit"]').click()
    page.wait_for_timeout(200)
    checks.append({'case':mode,'passed':len(state['requests'])==count+1 and f.is_visible() and f.locator('.form-err').is_visible() and f.locator('[type="submit"]').is_enabled() and not page.locator('#partnerOk').is_visible(),'message':f.locator('.form-err').inner_text()})
    if mode=='error':page.screenshot(path=str(a.output/f'error-{w}.png'))
   f=load();fill(f);state['mode']='pending';count=len(state['requests']);f.locator('[type="submit"]').click();page.wait_for_timeout(100)
   disabled=f.locator('[type="submit"]').is_disabled()
   f.evaluate('f=>f.requestSubmit()');page.wait_for_timeout(100)
   single=len(state['requests'])==count+1
   for route in state['held']:route.fulfill(status=200,content_type='application/json',body='{"ok":true,"message":"TEST ONLY"}')
   state['held'].clear();page.wait_for_timeout(150)
   checks.append({'case':'double_submit_and_success','passed':disabled and single and not f.is_visible() and page.locator('#partnerOk').is_visible(),'payload':state['requests'][-1]['payload']})
   page.screenshot(path=str(a.output/f'success-{w}.png'))
   f=load();fill(f);f.locator('[name="email"]').fill('');state['mode']='success';count=len(state['requests']);f.locator('[type="submit"]').click();page.wait_for_timeout(150)
   checks.append({'case':'optional_email','passed':len(state['requests'])==count+1 and page.locator('#partnerOk').is_visible()})
   f=load()
   page.wait_for_function("getComputedStyle(document.querySelector('form[data-ok=partnerOk]').closest('.fi')).opacity==='1'")
   f.screenshot(path=str(a.output/f'form-{w}.png'))
   overlap=None
   if w<=390:
    page.evaluate("const r=document.querySelector('form[data-ok=partnerOk] [type=submit]').getBoundingClientRect();window.scrollBy({top:r.bottom-(innerHeight-16),behavior:'instant'});")
    page.wait_for_timeout(250)
    overlap=page.evaluate("""()=>{const a=document.querySelector('form[data-ok=partnerOk] [type=submit]').getBoundingClientRect(),widget=document.querySelector('.fab.pelcom-contact'),b=widget.getBoundingClientRect();if(getComputedStyle(widget).visibility==='hidden'||widget.inert)return 0;return Math.max(0,Math.min(a.right,b.right)-Math.max(a.left,b.left))*Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top));}""")
    page.screenshot(path=str(a.output/f'overlap-{w}.png'))
   viewport={'width':w,'checks':checks,'phone_after_input':formatted,'metadata':metadata,'js_errors':errors,'horizontal_overflow':page.evaluate('document.documentElement.scrollWidth>innerWidth+1'),'intercepted_requests':len(state['requests']),'blocked_other':state['blocked_other'],'submit_widget_overlap_area':overlap}
   report['viewports'].append(viewport)
   print('AUDITED',w,'required cases passed:',all(c.get('passed',True) for c in checks),'captured requests:',len(state['requests']),flush=True)
   context.close()
 finally:browser.close()
report['findings']={
 'phone_letters_accepted':any(any(c.get('case')=='letters_with_digits' and c.get('request_accepted_by_client') for c in v['checks']) for v in report['viewports']),
 'whitespace_company_accepted':any(any(c.get('case')=='spaces_company' and c.get('request_accepted_by_client') for c in v['checks']) for v in report['viewports']),
 'explicit_webvisor_mask_missing':any(not v['metadata']['formMasked'] and any(not f['masked'] for f in v['metadata']['fields'] if f['name'] in ['name','phone','email','message']) for v in report['viewports']),
 'mobile_contact_widget_overlaps_submit':any((v['submit_widget_overlap_area'] or 0)>0 for v in report['viewports']),
}
report['scope_note']='All mutating requests intercepted; server validation and mail delivery not exercised.'
(a.output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('Saved report; zero real submissions. All mutating requests intercepted.',flush=True)
