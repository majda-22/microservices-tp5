import urllib.request, urllib.error, json, time
from pathlib import Path
checks=[]
def request(url,method='GET',data=None,headers=None):
 if isinstance(data,(dict,list)):data=json.dumps(data).encode();headers={'Content-Type':'application/json',**(headers or {})}
 req=urllib.request.Request(url,data=data,headers=headers or {},method=method)
 try:
  with urllib.request.urlopen(req,timeout=30) as r:status=r.status;raw=r.read().decode()
 except urllib.error.HTTPError as e:status=e.code;raw=e.read().decode()
 try:body=json.loads(raw)
 except json.JSONDecodeError:body=raw
 return status,body

def check(label,condition,detail=None):
 assert condition,f'{label}: {detail}'
 checks.append({'test':label,'result':'PASS',**({'detail':detail} if detail is not None else {})})
 print('PASS',label,flush=True)
def wait_json(url,predicate=lambda s,b:s==200,timeout=120):
 start=time.monotonic();last=None
 while time.monotonic()-start<timeout:
  try:
   s,b=request(url);last=(s,b)
   if predicate(s,b):return s,b
  except (OSError,ValueError) as e:last=str(e)
  time.sleep(2)
 raise AssertionError(f'{url}: {last}')
def save(path):
 Path(path).parent.mkdir(parents=True,exist_ok=True);Path(path).write_text(json.dumps({'verified_at_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'checks':checks},ensure_ascii=False,indent=2)+'\n')
