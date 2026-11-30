#!/usr/bin/env python3
"""Reject duplicate, unversioned or stale favicon connections on public routes."""
import argparse
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urljoin
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup

EXPECTED = {
    'favicon.svg': 'icon', 'favicon.ico': 'icon',
    'favicon-32.png': 'icon', 'apple-touch-icon.png': 'apple-touch-icon',
}
VERSION = '20261130'

def validate(html):
    doc = BeautifulSoup(html, 'html.parser')
    icons = [n for n in doc.select('link[rel]')
             if any('icon' in r for r in n.get('rel', []))]
    expected = {(rel, f'/{name}?v={VERSION}') for name, rel in EXPECTED.items()}
    actual = [( ' '.join(n['rel']), n.get('href')) for n in icons]
    assert len(actual) == len(expected) and set(actual) == expected, actual

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='https://pelcom-tech.ru')
    args = parser.parse_args()
    base = args.url.rstrip('/')
    # Regression fixture: former declarations must fail, including an unquoted rel.
    try:
        validate('<link rel=icon href="/favicon.svg"><link rel="icon" href="/favicon-32.png?v=20261127">')
    except AssertionError:
        pass
    else:
        raise AssertionError('Old defect escaped the check')
    root = ET.fromstring(urlopen(base+'/sitemap.xml', timeout=20).read())
    paths = [n.text for n in root.findall('.//{*}loc')]
    for url in paths:
        validate(urlopen(url, timeout=20).read())
    for name in EXPECTED:
        assert urlopen(urljoin(base+'/', name)+f'?v={VERSION}', timeout=20).read() == (Path(__file__).resolve().parent.parent/name).read_bytes(), name
    print(f'PASS: {len(paths)} routes; four versioned icons; asset bytes match repository; old defect rejected')
