#!/usr/bin/env python3
"""Require every partner audit scenario to pass and every recorded defect to be absent."""
import argparse,json,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--url',default='https://pelcom-tech.ru');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
subprocess.run([sys.executable,str(Path(__file__).with_name('audit_partner_form.py')),'--url',a.url,'--output',str(a.output)],check=True)
r=json.loads((a.output/'report.json').read_text())
assert r['real_submissions']==0
for v in r['viewports']:
 assert not v['horizontal_overflow'] and not v['js_errors'],v
 for c in v['checks']:
  if 'passed' in c:assert c['passed'],(v['width'],c)
  if c['case'] in ['letters_with_digits','spaces_company']:assert not c['request_accepted_by_client'],(v['width'],c)
assert not any(r['findings'].values()),r['findings']
print('PASS: partner validation, privacy markers, mobile submit access, error recovery and mocked success; zero real submissions',flush=True)
