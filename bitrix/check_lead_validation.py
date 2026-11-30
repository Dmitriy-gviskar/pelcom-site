#!/usr/bin/env python3
"""Exercise pure PHP validation without including the mail-sending endpoint."""
from pathlib import Path
import subprocess,json
helper=Path(__file__).resolve().parent/'overlay/local/tools/pelcom_lead_validation.php'
base={'name':'Тест','phone':'+7 999 123 45 67'}
cases=[]
def case(name,updates,valid):cases.append({'label':name,'data':dict(base,**updates),'valid':valid})
case('generic',{},True)
case('generic popup on partners',{'page':'/partners/','form':'lpOk'},True)
case('partner',{'form':'partnerOk','company':'Компания'},True)
case('legacy partner',{'company':'Компания'},True)
case('letters',{'phone':'+7 abc 999 123 45 67'},False)
case('blank company',{'form':'partnerOk','company':'   '},False)
case('missing partner company',{'form':'partnerOk'},False)
case('legacy blank company',{'company':' '},False)
case('unicode blank company',{'form':'partnerOk','company':'\u00a0\u2003 '},False)
case('unicode blank name',{'name':'\u00a0\u2003 '},False)
case('empty name',{'name':'  '},False)
case('short phone',{'phone':'123'},False)
case('long phone',{'phone':'1234567890123456'},False)
case('local phone',{'phone':'1234567'},True)
case('parentheses',{'phone':'(495) 123-45-67'},True)
case('international',{'phone':'+44 20 1234 5678'},True)
case('nbsp',{'phone':'+7\u00a0999\u00a01234567'},True)
code='''require $argv[1];$cases=json_decode(stream_get_contents(STDIN),true);foreach($cases as $c){$error=pelcomLeadValidationError($c['data']);if(($error===null)!==$c['valid']){fwrite(STDERR,$c['label'].': '.($error??'accepted')."\\n");exit(1);}}echo "PASS: ".count($cases)." pure server validation cases; endpoint and mail never invoked\\n";'''
r=subprocess.run(['php','-n','-r',code,str(helper)],input=json.dumps(cases).encode(),check=True,capture_output=True);print(r.stdout.decode(),end='')
