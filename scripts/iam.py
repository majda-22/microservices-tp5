from pathlib import Path
import urllib.request,urllib.error,urllib.parse,json,time
ROOT=Path(__file__).resolve().parents[1]
ENV=dict(line.split('=',1) for line in (ROOT/'.env').read_text().splitlines())
BASE='http://localhost:9080';REALM=BASE+'/realms/bdcc-realm'
def call(url,method='GET',data=None,token=None,form=False):
 headers={}
 if token:headers['Authorization']='Bearer '+token
 if data is not None:
  data=urllib.parse.urlencode(data).encode() if form else json.dumps(data).encode();headers['Content-Type']='application/x-www-form-urlencoded' if form else 'application/json'
 try:
  with urllib.request.urlopen(urllib.request.Request(url,data=data,headers=headers,method=method),timeout=30) as r:s=r.status;raw=r.read().decode()
 except urllib.error.HTTPError as e:s=e.code;raw=e.read().decode()
 try:body=json.loads(raw)
 except ValueError:body=raw
 return s,body
def token(data):return call(REALM+'/protocol/openid-connect/token','POST',data,form=True)
def admin_token():
 s,b=call(BASE+'/realms/master/protocol/openid-connect/token','POST',{'client_id':'admin-cli','grant_type':'password','username':'admin','password':ENV['KEYCLOAK_ADMIN_PASSWORD']},form=True)
 assert s==200,'Administration authentication failed';return b['access_token']
def admin(path='',method='GET',data=None):return call(BASE+'/admin/realms/bdcc-realm'+path,method,data,admin_token())
if __name__=='__main__':
 for attempt in range(120):
  try:
   s,b=call(REALM+'/.well-known/openid-configuration')
   if s==200:break
  except OSError:pass
  time.sleep(2)
 else:raise SystemExit('Keycloak realm unavailable')
 s,clients=admin('/clients?clientId=ecom-service');assert s==200 and clients
 s,user=admin('/clients/'+clients[0]['id']+'/service-account-user');assert s==200
 roles=[]
 for role in ['USER','ADMIN']:
  s,value=admin('/roles/'+role);assert s==200;roles.append(value)
 s,_=admin('/users/'+user['id']+'/role-mappings/realm','POST',roles);assert s in [200,204]
 print('Realm prêt : utilisateurs, rôles et compte de service configurés.')
