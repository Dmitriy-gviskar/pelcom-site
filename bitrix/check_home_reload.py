#!/usr/bin/env python3
"""Check the first painted home screen when reloading from lower sections."""
import argparse,json
from pathlib import Path
from playwright.sync_api import sync_playwright
from check_images import browser_path
INSTRUMENT='''(() => {
window.__reloadFrames=[];window.__reloadShifts=[];
try{new PerformanceObserver(list=>{for(const e of list.getEntries())if(!e.hadRecentInput)window.__reloadShifts.push({value:e.value,nodes:e.sources.map(s=>s.node?.className||s.node?.nodeName)});}).observe({type:'layout-shift',buffered:true});}catch{}
function frame(){const h=document.querySelector('.png-hero');if(h&&document.readyState!=='loading')window.__reloadFrames.push({y:scrollY,top:h.getBoundingClientRect().top,height:h.getBoundingClientRect().height});if(window.__reloadFrames.length<90)requestAnimationFrame(frame);}requestAnimationFrame(frame);
})();'''

def check(base,output,old=False):
 output.mkdir(parents=True,exist_ok=True)
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=browser_path())
  try:
   for width,height in [(1366,650),(390,844)]:
    context=browser.new_context(viewport={'width':width,'height':height},reduced_motion='reduce')
    context.add_init_script(INSTRUMENT)
    context.add_init_script("localStorage.setItem('pelcom_analytics_v1','declined')")
    page=context.new_page();page.goto(base+'/',wait_until='load')
    for selector in ['#software','#industries','footer']:
     page.locator(selector).scroll_into_view_if_needed();assert page.evaluate('scrollY')>300
     page.reload(wait_until='load');page.wait_for_timeout(1600)
     data=page.evaluate('({y:scrollY,frames:window.__reloadFrames,shifts:window.__reloadShifts,nav:performance.getEntriesByType("navigation")[0].type})')
     name=selector.strip('#').replace('footer','footer')+'-'+str(width)
     (output/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2))
     page.screenshot(path=str(output/(name+'.png')))
     if old:
      assert data['y']>300,'Old behavior was not reproduced'
      print('REPRODUCED: reload restores lower section at scrollY',data['y'],flush=True);return
     assert data['nav']=='reload'
     assert data['frames'] and all(abs(f['y'])<=2 for f in data['frames']),(name,'scroll restoration visible',data)
     assert abs(data['y'])<=2,(name,data)
     assert sum(s['value'] for s in data['shifts'])<=.01,(name,'visible layout shifts',data['shifts'])
     assert max(f['height'] for f in data['frames'])-min(f['height'] for f in data['frames'])<=2,(name,'hero changes height')
     print('PASS:',name,'reload begins at first screen; no scroll jump',flush=True)
    # Ordinary anchor navigation must still reach its destination.
    page.goto(base+'/#equipment',wait_until='load');page.wait_for_timeout(200)
    assert page.evaluate('scrollY')>300
    page.reload(wait_until='load');page.wait_for_timeout(1600)
    assert abs(page.evaluate('scrollY'))<=2
    assert page.evaluate('location.hash')==''
    context.close()
  finally:browser.close()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--url',default='https://pelcom-tech.ru');p.add_argument('--output',type=Path,default=Path('work/home-reload-check'));p.add_argument('--old',action='store_true');a=p.parse_args();check(a.url.rstrip('/'),a.output,a.old)
