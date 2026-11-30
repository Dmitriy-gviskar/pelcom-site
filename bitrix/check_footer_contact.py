#!/usr/bin/env python3
"""Detect contact-widget overlap with the legal row at the end of a page."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
from check_images import browser_path

VIEWPORTS=((1366,650),(1093,490),(853,400),(768,600),(390,844),(320,568))

def check_page(page, base, path, width, height, screenshots=None):
    page.set_viewport_size({'width':width,'height':height})
    page.goto(base.rstrip('/')+path,wait_until='load')
    assert page.locator('.fab').count()>0,(path,'contact widget missing')
    page.wait_for_selector('.fab.pelcom-contact',state='attached',timeout=15000)
    widget=page.locator('.fab.pelcom-contact').first
    toggle=widget.locator('.pelcom-contact__toggle')
    assert toggle.count()==1,(path,'contact widget missing')
    for offset in [120,60,0]:
        page.evaluate('(offset)=>window.scrollTo(0,document.documentElement.scrollHeight-innerHeight-offset)',offset)
        page.wait_for_timeout(100)
        result=page.evaluate('''() => {
          const w=document.querySelector('.fab.pelcom-contact').getBoundingClientRect();
          const links=[...document.querySelectorAll('footer a[href*="privacy"]')];
          return links.filter(a=>{const r=a.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight&&r.width>0&&r.height>0;}).map(a=>{
            const r=a.getBoundingClientRect();return {href:a.href,overlap:r.left<w.right&&r.right>w.left&&r.top<w.bottom&&r.bottom>w.top};
          });
        }''')
        assert (result or offset!=0) and not any(r['overlap'] for r in result),(path,width,height,offset,result)
        covered=page.evaluate("""() => {
          const widget=document.querySelector('.fab.pelcom-contact'),w=widget.getBoundingClientRect();
          const footer=document.querySelector('footer'),walker=document.createTreeWalker(footer,NodeFilter.SHOW_TEXT);
          const hits=[];let n;
          while(n=walker.nextNode()){
            if(!n.textContent.trim()||widget.contains(n)||n.parentElement.closest('script,style'))continue;
            const range=document.createRange();range.selectNodeContents(n);
            for(const r of range.getClientRects())if(r.width&&r.height&&r.bottom>0&&r.top<innerHeight&&r.left<w.right&&r.right>w.left&&r.top<w.bottom&&r.bottom>w.top)hits.push(n.textContent.trim());
          }return hits;
        }""")
        assert not covered,(path,width,height,offset,'footer text covered',covered)

    policy=page.locator('footer a[href*="privacy"]').first
    policy.click(trial=True)
    start_url=page.url
    toggle.click()
    dialog=page.locator('[data-quote-dialog]')
    assert dialog.evaluate('e=>e.open'),(path,width,'Связаться did not open application form')
    assert page.url==start_url,(path,'unexpected navigation')
    assert widget.locator('a[href^="tel:"]').count()==0,(path,'contact button still offers external call')
    for name in ['name','phone','message','consent']:
        assert dialog.locator('[name="'+name+'"]').is_visible(),(path,name)
    assert dialog.locator('[name="name"]').get_attribute('required') is not None
    assert dialog.locator('[name="phone"]').get_attribute('required') is not None
    assert dialog.locator('[name="consent"]').get_attribute('required') is not None
    dialog.locator('[name="name"]').fill('Проверка формы')
    dialog.locator('[name="phone"]').fill('+7 999 123 45 67')
    page.keyboard.press('Escape')
    assert not dialog.evaluate('e=>e.open')
    toggle.click()
    assert dialog.evaluate('e=>e.open')
    if screenshots and width in (1366,390):
        screenshots.mkdir(parents=True,exist_ok=True)
        page.screenshot(path=str(screenshots/(path.strip('/').replace('/','-')+'-form-'+str(width)+'.png')))
    dialog.locator('.dialog-close').click()
    assert not dialog.evaluate('e=>e.open')
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+2'),(path,width)
    if screenshots and width in (1366,390):
        screenshots.mkdir(parents=True,exist_ok=True)
        page.screenshot(path=str(screenshots/(path.strip('/').replace('/','-')+'-'+str(width)+'.png')))
    page.evaluate('window.scrollTo(0,0)')
    page.wait_for_timeout(100)
    assert widget.evaluate("e=>getComputedStyle(e).position")=='fixed',(path,width,'contact did not return to fixed position')
    assert toggle.is_visible()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--url',default='https://pelcom-tech.ru')
    parser.add_argument('--path',action='append')
    parser.add_argument('--screenshots',type=Path)
    args=parser.parse_args()
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=browser_path())
        try:
            page=browser.new_page(reduced_motion='reduce')
            page.add_init_script("localStorage.setItem('pelcom_analytics_v1','declined')")
            for path in args.path or ['/catalog/','/contacts/','/about/','/catalog/kiosk/standart/']:
                for width,height in VIEWPORTS:check_page(page,args.url,path,width,height,args.screenshots)
                print('PASS:',path,'six viewport sizes, three scroll positions, policy clickable, application form opens, fields editable, Escape/reopen/close',flush=True)
        finally:browser.close()
