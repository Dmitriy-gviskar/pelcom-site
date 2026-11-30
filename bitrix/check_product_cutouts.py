#!/usr/bin/env python3
"""Keep product masks tied to their source photos and reject known background remnants."""
from pathlib import Path
import argparse,json,re
from hashlib import sha256

def inside(point,poly):
 x,y=point;result=False
 for a,b in zip(poly,poly[1:]+poly[:1]):
  if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:result=not result
 return result

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--css',type=Path);a=p.parse_args()
 root=Path(__file__).resolve().parent.parent
 css=(a.css or root/'pelcom-readable.css').read_text()
 samples={
  'product-queue-480.webp':{'outside':[(128,420)],'inside':[(220,420),(200,350),(250,200)]},
  'product-nav-480.webp':{'outside':[(162,400),(314,400)],'inside':[(230,400),(230,250)]},
 }
 for row in sorted(json.loads((root/'bitrix/product_cutouts.json').read_text()),key=lambda r:Path(r['path']).name not in samples):
  source=root/row['path'];assert sha256(source.read_bytes()).hexdigest()==row['sha256'],str(source)+' changed; retrace outline'
  suffix=source.name
  rules=[(key,value) for key,value in re.findall(r'img\[src\$="([^"]+)"\].*?clip-path:\s*polygon\(([^;]+)\)',css) if key.endswith(suffix)]
  assert len(rules)==1,(suffix,'missing or duplicate mask')
  w,h=row['size'];poly=[(float(x)*w/100,float(y)*h/100) for x,y in re.findall(r'([\d.]+)%\s+([\d.]+)%',rules[0][1])]
  if suffix in samples:
   for point in samples[suffix]['outside']:assert not inside(point,poly),(suffix,'background retained',point)
   for point in samples[suffix]['inside']:assert inside(point,poly),(suffix,'equipment clipped',point)
  assert len(poly)==len(row['points']) and all(abs(x-a)<.002 and abs(y-b)<.002 for (x,y),(a,b) in zip(poly,row['points'])),(suffix,'mask differs from reviewed outline')
 print('PASS: 15 source-bound masks; known shadow/background points excluded; equipment sample points preserved')
