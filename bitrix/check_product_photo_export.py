#!/usr/bin/env python3
"""Download actual rendered product photos; verify the site backdrop, source pixels and gallery changes."""
import argparse,json,re
from pathlib import Path
from tempfile import TemporaryDirectory
from io import BytesIO
from urllib.parse import urljoin
from PIL import Image,ImageDraw,ImageFilter,ImageChops,ImageStat
from playwright.sync_api import sync_playwright
from check_images import browser_path

ROOT=Path(__file__).resolve().parents[1]

def check_download(page,img,base,scratch,label,examples=None):
 img.scroll_into_view_if_needed()
 page.wait_for_function('(img)=>img.currentSrc.startsWith("blob:")&&img.complete&&img.naturalWidth>0',arg=img.element_handle(),timeout=15000)
 source=img.get_attribute('data-export-photo-source')
 clip=img.get_attribute('data-export-photo-clip')
 assert source and clip is not None,(label,'missing source metadata')
 meta=img.evaluate('n=>({w:n.naturalWidth,h:n.naturalHeight,clip:getComputedStyle(n).clipPath,padding:getComputedStyle(n).paddingTop})')
 assert meta['clip']==clip,meta
 with page.expect_download() as event:
  img.evaluate('n=>{const a=document.createElement("a");a.href=n.currentSrc;a.download="";a.click()}')
 d=event.value;assert d.failure() is None
 assert d.suggested_filename.lower().endswith(".png"),d.suggested_filename
 dest=Path(scratch)/'photo.png';d.save_as(dest)
 data=dest.read_bytes();assert data.startswith(b'\x89PNG\r\n\x1a\n')
 with Image.open(dest) as im: actual=im.convert('RGBA')
 original=Image.open(BytesIO(page.request.get(source).body())).convert('RGB')
 assert actual.size==original.size==(meta['w'],meta['h'])
 w,h=actual.size
 background=img.get_attribute('data-export-photo-background')
 rgb=tuple(int(x) for x in re.findall(r'\d+',background)[:3]);assert len(rgb)==3
 assert actual.getchannel('A').getextrema()==(255,255),(label,'transparent export instead of backdrop')
 polygon=[(float(x)*w/100,float(y)*h/100) for x,y in re.findall(r'([\d.]+)%\s+([\d.]+)%',clip)]
 if polygon:
  mask=Image.new('L',(w,h));ImageDraw.Draw(mask).polygon(polygon,fill=255)
  inside=mask.filter(ImageFilter.MinFilter(5));outside=ImageChops.invert(mask.filter(ImageFilter.MaxFilter(5)))
  bg=Image.new('RGB',(w,h),rgb)
  delta=ImageChops.difference(actual.convert('RGB'),bg)
  assert all(ImageChops.multiply(channel,outside).getbbox() is None for channel in delta.split()),(label,'wrong backdrop outside contour')
  diff=ImageChops.difference(actual.convert('RGB'),original)
  means=ImageStat.Stat(diff,inside).mean
 else:
  raw=Image.open(BytesIO(page.request.get(source).body())).convert('RGBA')
  expected=Image.new('RGBA',(w,h),rgb+(255,));expected.alpha_composite(raw)
  means=ImageStat.Stat(ImageChops.difference(actual.convert('RGB'),expected.convert('RGB'))).mean
 assert max(means)<2,(label,'source pixels changed',means)
 if examples:
  examples.mkdir(parents=True,exist_ok=True)
  (examples/(re.sub(r'[^a-z0-9-]+','-',label.lower()).strip('-')+'.png')).write_bytes(data)
 print('PASS saved PNG:',label,actual.size,'opaque site backdrop',rgb,'source pixel mean error',round(max(means),3),flush=True)

def main():
 p=argparse.ArgumentParser();p.add_argument('--url',required=True);p.add_argument('--scan-sitemap',action='store_true');p.add_argument('--screenshots',type=Path);p.add_argument('--examples',type=Path);a=p.parse_args()
 with TemporaryDirectory(prefix='photo-export-',dir=ROOT/'work') as scratch,sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=browser_path())
  try:
   page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
   page.add_init_script("localStorage.setItem('pelcom_analytics_v1','declined')")
   if a.screenshots:
    a.screenshots.mkdir(parents=True,exist_ok=True)
    for width in [1440,390]:
     page.set_viewport_size({'width':width,'height':1000})
     for path,selector,label in [('/catalog/kiosk/standart/','.hero-svg','standart'),('/catalog/','a.cat-card[href="/catalog/nav/"]','nav'),('/catalog/panels/panel-s/','.hero-svg','panel-s'),('/catalog/payment/pay-s/','.hero-svg','pay-s'),('/catalog/led/led-indoor/','.hero-svg','led'),('/catalog/medical-post/','.hero-inner','medical')]:
      page.route('**/product-photo-export.js*',lambda route:route.abort())
      page.goto(urljoin(a.url,path),wait_until='networkidle')
      page.locator('img').evaluate_all('async ns=>{await document.fonts.ready;for(const n of ns)n.loading="eager";await Promise.all(ns.map(n=>n.decode().catch(()=>{})))}')
      node=page.locator(selector)
      before=node.screenshot()
      page.unroute('**/product-photo-export.js*')
      page.reload(wait_until='networkidle')
      page.locator('img').evaluate_all('async ns=>{await document.fonts.ready;for(const n of ns)n.loading="eager";await Promise.all(ns.map(n=>n.decode().catch(()=>{})))}')
      node=page.locator(selector)
      page.wait_for_function('(selector)=>[...document.querySelectorAll(selector+" img")].every(n=>n.currentSrc.startsWith("blob:")&&n.complete)',arg=selector)
      after=node.screenshot(path=str(a.screenshots/f'{label}-{width}.png'))
      first=Image.open(BytesIO(before)).convert('RGB');second=Image.open(BytesIO(after)).convert('RGB')
      assert first.size==second.size,(label,width,'layout shifted',first.size,second.size)
      delta=ImageChops.difference(first,second)
      assert max(ImageStat.Stat(delta).mean)<1,(label,width,'appearance changed',ImageStat.Stat(delta).mean)
      print('PASS unchanged appearance:',label,width,'mean pixel difference',max(ImageStat.Stat(delta).mean),flush=True)
    page.set_viewport_size({'width':1440,'height':1000})
   errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   for path,selector,label in [('/catalog/kiosk/standart/','.hero-svg img','standart'),('/catalog/panels/panel-s/','.hero-svg img','panel-s'),('/catalog/','a.cat-card[href="/catalog/nav/"] img','navigation'),('/catalog/','a.cat-card[href="/catalog/queue/"] img','queue'),('/catalog/led/led-indoor/','.hero-svg img','led'),('/catalog/medical-post/','.medical-photo','medical'),('/','.product-card img','home')]:
    page.goto(urljoin(a.url,path),wait_until='networkidle')
    img=page.locator(selector).first
    check_download(page,img,a.url,scratch,label,a.examples)
   page.goto(urljoin(a.url,'/catalog/kiosk/'),wait_until='networkidle')
   for color in ['metallic','blue','white']:
    page.locator('.sw[data-c="'+color+'"]').click()
    page.wait_for_function('(color)=>{const n=document.querySelector(".color-img");return n.currentSrc.startsWith("blob:")&&n.dataset.exportPhotoSource?.endsWith("/"+color+".jpg")}',arg=color)
    check_download(page,page.locator('.color-img'),a.url,scratch,'color '+color)
   page.locator('.mt[data-v="spin"]').click()
   img=page.locator('.spin360-img');img.scroll_into_view_if_needed()
   page.wait_for_function('()=>document.querySelector(".spin360-img").currentSrc.startsWith("blob:")')
   page.evaluate('''()=>{window.savedContext=null;document.addEventListener('contextmenu',e=>{window.savedContext={tag:e.target.tagName,src:e.target.currentSrc,blocked:e.defaultPrevented}}, {once:true})}''')
   img.click(button='right');page.keyboard.press('Escape')
   target=page.evaluate('window.savedContext');assert target and target['tag']=='IMG' and target['src'].startswith('blob:') and not target['blocked'],target
   check_download(page,img,a.url,scratch,'360 current frame')
   previous=img.get_attribute('data-export-photo-source');box=img.bounding_box()
   page.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2);page.mouse.down();page.mouse.move(box['x']+box['width']/2+60,box['y']+box['height']/2,steps=6);page.mouse.up()
   page.wait_for_function('(old)=>{const n=document.querySelector(".spin360-img");return n.currentSrc.startsWith("blob:")&&n.dataset.exportPhotoSource!==old}',arg=previous)
   check_download(page,img,a.url,scratch,'360 dragged frame')
   assert not errors,errors
   if a.scan_sitemap:
    from xml.etree import ElementTree
    from urllib.parse import urlsplit
    from check_images import check_images
    xml=page.request.get(urljoin(a.url,'/sitemap.xml')).body()
    paths=[urlsplit(n.text).path for n in ElementTree.fromstring(xml).iter() if n.tag.endswith('}loc')]
    for path in paths:
     page.goto(urljoin(a.url,path),wait_until='load')
     page.locator('img').evaluate_all('async ns=>{for(const n of ns)n.loading="eager";await Promise.all(ns.map(n=>n.decode().catch(()=>{})))}')
     page.wait_for_function(r'''()=>[...document.images].every(n=>{
      const masked=getComputedStyle(n).clipPath.startsWith('polygon(');
      const photo=n.matches('.pelcom-equipment-theme .pelcom-content img,.hero-media img,.product-card img,.medical-photo,.rugged-hero-image')&&!/\.svg(?:[?#]|$)/i.test(n.src);
      return !(masked||photo)||n.currentSrc.startsWith('blob:');
     })''')
     assert page.locator('img').evaluate_all('ns=>ns.every(n=>n.complete&&n.naturalWidth>0)'),path
    assert not errors,errors
    print('PASS sitemap:',len(paths),'routes, all equipment raster photos exported with backdrop, no image or script errors',flush=True)
    import subprocess,sys
    command=[sys.executable,str(ROOT/'bitrix/check_images.py'),'--url',a.url]
    for path in paths:command+=['--path',path]
    subprocess.run(command,check=True)
  finally:browser.close()
if __name__=='__main__':main()
