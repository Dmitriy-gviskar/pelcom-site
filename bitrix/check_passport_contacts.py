#!/usr/bin/env python3
"""Ensure every equipment passport uses the published organisation contacts."""
import argparse,re
from pathlib import Path
from urllib.request import urlopen
import pymupdf
from bs4 import BeautifulSoup
p=argparse.ArgumentParser();p.add_argument('--url');a=p.parse_args()
email='info@pelcom-tech.ru';phone='+7 (495) 548 31 03'
if a.url:
 html=BeautifulSoup(urlopen(a.url+'/contacts/').read(),'html.parser')
 assert html.select_one('a[href="mailto:'+email+'"]')
 assert html.select_one('a[href="tel:+74955483103"]')
files=sorted(p for p in Path('specs').glob('pelcom-*.pdf') if p.name!='pelcom-company-presentation.pdf');assert len(files)==14
for file in files:
 data=urlopen(a.url+'/specs/'+file.name).read() if a.url else file.read_bytes()
 doc=pymupdf.open(stream=data,filetype='pdf');text=' '.join(p.get_text() for p in doc)
 assert len(doc)==1,file
 assert text.count(email)==2,(file,'email')
 assert phone in text,(file,'phone')
 assert 'pelcom.ru' not in text and '123-45-67' not in text,(file,'obsolete contacts')
 assert 'pelcom-tech.ru' in text
 for page in doc:
  for link in page.get_links():assert 'pelcom.ru' not in link.get('uri','') and '1234567' not in link.get('uri','')
 if a.url:assert data==file.read_bytes(),(file,'live/source bytes differ')
print('PASS: all 14 passports use the same email and phone as contacts; no old domain or placeholder number')
