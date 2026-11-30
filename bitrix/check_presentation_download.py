#!/usr/bin/env python3
"""Click the real hero download on desktop and mobile; verify the received PDF bytes."""
import argparse,hashlib,json,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
from check_images import browser_path
DIGEST='c23deca972c82c32880448049e78956fd94ce8f138b39136fc1889e21cf600b5'
p=argparse.ArgumentParser();p.add_argument('--url',default='https://pelcom-tech.ru');p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
results=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=browser_path())
 try:
  for name,options in [('desktop',{'viewport':{'width':1366,'height':900}}),('mobile',{'viewport':{'width':390,'height':844},'is_mobile':True,'has_touch':True,'device_scale_factor':2})]:
   context=browser.new_context(accept_downloads=True,service_workers='block',**options)
   try:
    context.add_init_script("localStorage.setItem('pelcom_analytics_v1','declined')")
    context.route('**/*',lambda r:r.abort() if r.request.method not in ('GET','HEAD','OPTIONS') else r.continue_())
    page=context.new_page();dialogs=[]
    page.on('dialog',lambda d:(dialogs.append(d.message),d.dismiss()))
    page.goto(a.url+'/',wait_until='networkidle')
    link=page.get_by_role('link',name='Скачать презентацию',exact=False)
    assert link.count()==1,'Missing real presentation download link (placeholder must fail)'
    assert link.get_attribute('download')=='PELCOM-Company-Presentation.pdf'
    assert link.get_attribute('href')=='/specs/pelcom-company-presentation.pdf'
    assert link.is_visible()
    page.screenshot(path=str(a.output/(name+'.png')))
    with page.expect_download(timeout=20000) as event:link.click()
    download=event.value;assert download.failure() is None
    assert download.suggested_filename=='PELCOM-Company-Presentation.pdf'
    with tempfile.TemporaryDirectory(prefix='pelcom-download-') as scratch:
     dest=Path(scratch)/download.suggested_filename;download.save_as(dest);data=dest.read_bytes()
     assert data.startswith(b'%PDF-') and hashlib.sha256(data).hexdigest()==DIGEST
    assert not dialogs,'Temporary alert still present'
    assert page.url.rstrip('/')==a.url.rstrip('/'),'Download navigated away from home'
    response=context.request.get(a.url+'/specs/pelcom-company-presentation.pdf');assert response.status==200
    assert 'application/pdf' in response.headers.get('content-type','')
    results.append({'mode':name,'bytes':len(data),'sha256':DIGEST,'filename':download.suggested_filename})
   finally:context.close()
 finally:browser.close()
(a.output/'report.json').write_text(json.dumps(results,indent=2))
print('PASS: real PDF downloaded on desktop and mobile emulation; exact source SHA-256; no alerts/navigation')
