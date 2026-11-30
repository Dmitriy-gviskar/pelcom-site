#!/usr/bin/env python3
"""Audit Russian telephone display formatting across the published sitemap."""
import re
DASHES='-‐‑‒–—'
PHONE=re.compile(r'(?<!\d)(?:\+[ \t]*7|8)[ \t\u00a0]*(?:\(\d{3}\)|\d{3})[ \t\u00a0\-‐‑‒–—]*\d{3}[ \t\u00a0\-‐‑‒–—]*\d{2}[ \t\u00a0\-‐‑‒–—]*\d{2}(?!\d)')
def format_phones(text):
 return PHONE.sub(lambda m:re.sub('['+re.escape(DASHES)+']',' ',m.group()),text)
def audit(html):
 from bs4 import BeautifulSoup
 d=BeautifulSoup(html,'html.parser')
 for el in d.select('script,style'):el.decompose()
 phones=PHONE.findall(d.get_text(' ',strip=True))
 assert phones,'No display telephone found'
 assert not any(any(c in phone for c in DASHES) for phone in phones),phones
 for link in d.select('a[href^="tel:"]'):
  href=link['href'];assert re.fullmatch(r'tel:\+?\d+',href),href
 return phones
if __name__=='__main__':
 for original,expected in [
  ('+7 495 548-31-03','+7 495 548 31 03'),
  ('+7 (495) 548-31-03','+7 (495) 548 31 03'),
  ('+ 7 (495) 548-31-03','+ 7 (495) 548 31 03'),
  ('8 (800) 123-45-67','8 (800) 123 45 67'),
  ('2026-11-30; tel:+74955483103','2026-11-30; tel:+74955483103')]:
  assert format_phones(original)==expected
 import argparse
 from urllib.request import urlopen
 from xml.etree import ElementTree as ET
 p=argparse.ArgumentParser();p.add_argument('--url',default='https://pelcom-tech.ru');a=p.parse_args()
 total=0;allphones=set()
 for loc in ET.fromstring(urlopen(a.url+'/sitemap.xml').read()).findall('.//{*}loc'):
  phones=audit(urlopen(loc.text,timeout=20).read());total+=1;allphones.update(phones)
 print('PASS:',total,'routes, display numbers have no dashes, tel links valid;',sorted(allphones))
