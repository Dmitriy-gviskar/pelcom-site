#!/usr/bin/env python3
"""Read-only image usage audit: CMS, code, sitemap pages and browser requests. Never deletes assets."""
import argparse,json,re,hashlib,collections,csv,sys
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlsplit,unquote,urljoin
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright
from check_images import browser_path
EXT=re.compile(r'\.(?:png|jpe?g|webp|avif|gif|svg|ico|bmp)(?:[?#]|$)',re.I)
def asset_path(url):
 u=urlsplit(urljoin('https://pelcom-tech.ru/',url));return unquote(u.path) if u.hostname in ('pelcom-tech.ru','www.pelcom-tech.ru') and EXT.search(u.path) else None
assert asset_path('/img/a.webp?v=1')=='/img/a.webp' and asset_path('https://other.test/a.png') is None
def export_csv(rows,output):
 with (output/'images.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['path','bytes','classification','live_pages','cms_models','code_references','repository_references','sha256'])
  for r in rows:w.writerow([r['path'],r['bytes'],r['category'],'; '.join(r['live_pages']),'; '.join(m['model']+' ['+m['active']+']' for m in r['cms']),'; '.join(x['source'] for x in r['server_references']),'; '.join(r['repository_references']),r['sha256']])

p=argparse.ArgumentParser();p.add_argument('--server',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--report-only',action='store_true');a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
if a.report_only:
 report=json.loads((a.output/'audit.json').read_text());report['summary']['cms_registered_image_rows']=len(json.loads(a.server.read_text())['cms']['registered_images']);export_csv(report['images'],a.output);(a.output/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report['summary'],ensure_ascii=False,indent=2));sys.exit(0)
server=json.loads(a.server.read_text());assets=server['assets'];cms=server['cms'];live=collections.defaultdict(set);declared=collections.defaultdict(set);cmsrefs=collections.defaultdict(list);missingcms=[]
for m in cms['models']:
 for r in m['references']:
  path=asset_path(r['path'])
  if path:
   cmsrefs[path].append({'model':m['name'],'active':m['active'],'category':m['category'],'field':r['field']})
   if path not in assets:missingcms.append({'path':path,'model':m['name'],'active':m['active'],'field':r['field']})
registered={r['path'] for r in cms['registered_images']}
xml=ET.fromstring(urlopen('https://pelcom-tech.ru/sitemap.xml').read());paths=sorted({urlsplit(n.text).path for n in xml.iter() if n.tag.endswith('loc')});paths+=['/404/'];pages=[];httpissues=[];failed=[];external=set()
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=browser_path())
 try:
  context=browser.new_context(service_workers='block');context.add_init_script("localStorage.setItem('pelcom_analytics_v1','declined')")
  context.route('**/*',lambda r:r.abort() if r.request.method not in ('GET','HEAD','OPTIONS') else r.continue_())
  page=context.new_page();current={'path':''}
  def response(r):
   if r.request.resource_type=='image':
    path=asset_path(r.url)
    if path:
     if r.status<400:live[path].add(current['path'])
     else:failed.append({'page':current['path'],'url':path,'status':r.status})
    else:external.add(r.url)
  page.on('response',response)
  for width,height in [(1440,1000),(390,844)]:
   page.set_viewport_size({'width':width,'height':height})
   for index,path in enumerate(paths):
    current['path']=path
    try:
     r=page.goto('https://pelcom-tech.ru'+path,wait_until='domcontentloaded',timeout=30000)
     if r.status!=(404 if path=='/404/' else 200):httpissues.append({'page':path,'status':r.status})
     result=page.evaluate('''async()=>{
      const imgs=[...document.images];for(const n of imgs)n.loading='eager';
      await Promise.race([Promise.all(imgs.map(n=>n.decode().catch(()=>{}))),new Promise(r=>setTimeout(r,8000))]);
      const urls=[];
      for(const n of document.querySelectorAll('[src],[srcset],[poster],link[href],[data-src]')){
       for(const attr of ['src','poster','data-src'])if(n.getAttribute(attr))urls.push(new URL(n.getAttribute(attr),document.baseURI).href);
       if(n.getAttribute('srcset'))for(const part of n.getAttribute('srcset').split(','))urls.push(new URL(part.trim().split(/\\s+/)[0],document.baseURI).href);
       if(n.tagName==='LINK'&&/icon/i.test(n.rel))urls.push(n.href);
      }
      for(const n of document.querySelectorAll('*'))for(const pseudo of [null,'::before','::after']){
       const s=getComputedStyle(n,pseudo);for(const val of [s.backgroundImage,s.maskImage,s.content])for(const match of val.matchAll(/url\\(["']?([^"')]+)["']?\\)/g))urls.push(new URL(match[1],document.baseURI).href);
      }
      const dynamic=[];for(const n of document.querySelectorAll('[data-path]')){
       const base=n.getAttribute('data-path');const frames=Number(n.getAttribute('data-frames'));const ext=n.getAttribute('data-ext')||'jpg';
       if(frames&&frames<1000)for(let i=1;i<=frames;i++)dynamic.push(new URL(base+String(i).padStart(2,'0')+'.'+ext,document.baseURI).href);
       for(const c of n.querySelectorAll('[data-c]'))dynamic.push(new URL(base+c.getAttribute('data-c')+'.jpg',document.baseURI).href);
      }
      return {urls:[...new Set(urls.concat(imgs.map(n=>n.currentSrc)).filter(Boolean))],dynamic,broken:imgs.filter(n=>n.currentSrc&&(!n.complete||!n.naturalWidth)).map(n=>n.currentSrc)};
     }''')
     for url in result['urls']+result['dynamic']:
      im=asset_path(url)
      if im:declared[im].add(path)
     pages.append({'page':path,'width':width,'images_declared':len(result['urls']),'broken':result['broken']})
    except Exception as e:pages.append({'page':path,'width':width,'error':str(e)[:300]})
    if (index+1)%10==0:print('Scanned',index+1,'/',len(paths),'pages at',width,flush=True)
 finally:browser.close()
# Inventory the repository independently; docs/reference and scratch are not website deletion candidates.
localfiles={}
for base in [Path('img')]:
 for file in base.rglob('*'):
  if file.is_file() and EXT.search(file.name):localfiles['/'+file.as_posix()]={'bytes':file.stat().st_size,'sha256':hashlib.sha256(file.read_bytes()).hexdigest()}
for f in Path('.').iterdir():
 if f.is_file() and EXT.search(f.name):localfiles['/'+f.name]={'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
localtexts=list(Path('.').glob('*.html'))+list(Path('.').glob('*.css'))+list(Path('.').glob('*.js'))+[p for p in Path('bitrix').rglob('*') if p.is_file() and p.suffix in ('.php','.py','.js','.css','.json') and '__pycache__' not in str(p)]
localrefs=collections.defaultdict(list)
for f in localtexts:
 text=unquote(f.read_text(errors='replace'))
 for path in set(assets)|set(localfiles):
  if path.lstrip('/') in text or Path(path).name in text:localrefs[path].append(str(f))
rows=[]
for path,item in assets.items():
 observed=sorted(live[path]);page_refs=sorted(declared[path]);db=cmsrefs[path];code=item['references'];source=localrefs[path]
 if observed:category='loaded_on_live_pages'
 elif page_refs:category='declared_on_live_pages'
 elif db:category='cms_reference_not_observed'
 elif any(ref['match'] in ('path','dynamic_prefix') for ref in code):category='server_code_reference_not_observed'
 elif code:category='ambiguous_basename_reference_manual_review'
 elif source:category='repository_reference_only'
 elif path in registered:category='registered_in_cms_no_other_reference'
 elif path.startswith('/upload/'):category='upload_no_reference_manual_review'
 else:category='no_reference_found_candidate'
 rows.append({'path':path,'bytes':item['bytes'],'sha256':item['sha256'],'category':category,'live_pages':observed,'page_declarations':page_refs,'cms':db,'server_references':code,'repository_references':source,'registered_in_cms':path in registered})
counts=collections.Counter(r['category'] for r in rows);bytes_by=collections.Counter()
for r in rows:bytes_by[r['category']]+=r['bytes']
groups=collections.defaultdict(list)
for r in rows:groups[r['sha256']].append(r['path'])
duplicates=[{'paths':ps,'bytes_each':assets[ps[0]]['bytes']} for ps in groups.values() if len(ps)>1]
unknown_live=sorted((set(live)|set(declared))-set(assets));localonly=[{'path':p,**d,'references':localrefs[p]} for p,d in localfiles.items() if p not in assets]
summary={'pages_in_sitemap':len(paths)-1,'extra_404_page':True,'browser_page_visits':len(pages),'viewport_widths':[1440,390],'server_image_files':len(rows),'server_image_bytes':sum(r['bytes'] for r in rows),'server_text_files_scanned':server['text_files_scanned'],'repository_text_files_scanned':len(localtexts),'cms_models':len(cms['models']),'cms_active_models':sum(m['active']=='Y' for m in cms['models']),'cms_registered_image_rows':len(cms['registered_images']),'cms_registered_images':len(registered),'classification_counts':dict(counts),'classification_bytes':dict(bytes_by),'duplicate_groups':len(duplicates),'local_images_not_on_server':len(localonly),'missing_cms_references':missingcms,'http_issues':httpissues,'image_http_failures':failed,'unaccounted_live_image_paths':unknown_live,'page_errors':[p for p in pages if 'error'in p or p.get('broken')],'limits':['Only sitemap routes plus /404/ were visited; no arbitrary query variants or editor sessions.','Static references, inactive CMS models and registered upload files are protection evidence, not proof of current display.','No mouseover/gallery/360 or colour-selector interactions were executed; declared paths and code/CMS references were retained.','Core /bitrix/ images, off-site resources, PDF-embedded pictures, backups and repository docs/reference are outside the deletion-candidate inventory.','No deletion, site changes, database writes or real form submissions were performed.']}
report={'summary':summary,'images':rows,'duplicate_groups':duplicates,'local_only_images':localonly,'browser_visits':pages,'external_image_urls':sorted(external)}
(a.output/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
export_csv(rows,a.output)
print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)
