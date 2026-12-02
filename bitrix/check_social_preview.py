#!/usr/bin/env python3
"""Verify messenger metadata and the exact approved logo, without JavaScript."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urljoin
from xml.etree import ElementTree
from bs4 import BeautifulSoup
from PIL import Image
EXPECTED='/pelcom-share-20261202.png'
def check(base, paths):
 for source in Path(__file__).resolve().parents[1].glob('*.html'):
  head=BeautifulSoup(source.read_text(),'html.parser').head
  assert '/og-image.png' not in str(head),source
 expected=sha256((Path(__file__).resolve().parents[1]/EXPECTED[1:]).read_bytes()).digest()
 for path in paths:
  with urlopen(Request(urljoin(base,path),headers={'User-Agent':'facebookexternalhit/1.1'}),timeout=30) as r:
   assert r.status==200
   doc=BeautifulSoup(r.read(),'html.parser')
  for selector in ['meta[property="og:image"]','meta[name="twitter:image"]']:
   tags=doc.select(selector);assert len(tags)==1,(path,selector,len(tags))
   assert tags[0]['content']=='https://pelcom-tech.ru'+EXPECTED,(path,tags[0])
  assert doc.select_one('meta[property="og:image:width"]')['content']=='1672'
  assert doc.select_one('meta[property="og:image:height"]')['content']=='941'
  assert '/og-image.png' not in str(doc.head),path
 with urlopen(urljoin(base,EXPECTED),timeout=30) as r:
  assert r.headers.get_content_type()=='image/png';data=r.read()
 assert sha256(data).digest()==expected
 assert Image.open(BytesIO(data)).size==(1672,941)
 print(f'PASS: {len(paths)} routes, unique OG/Twitter image, PNG bytes and dimensions')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--url',required=True);p.add_argument('--sitemap',action='store_true');a=p.parse_args()
 paths=['/','/catalog/','/service/']
 if a.sitemap:
  from urllib.parse import urlsplit
  paths=[urlsplit(n.text).path for n in ElementTree.fromstring(urlopen(urljoin(a.url,'/sitemap.xml')).read()).iter() if n.tag.endswith('}loc')]
 check(a.url,paths)
