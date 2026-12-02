"""Vérification avec de vrais tokens Keycloak ; aucun token brut n'est enregistré."""
from httpcheck import *
import sys,base64
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import iam
ROOT=Path(__file__).resolve().parent
def decode(token):
 return [json.loads(base64.urlsafe_b64decode(p+'='*(-len(p)%4))) for p in token.split('.')[:2]]
def password(user,key,client='angular-app'):
 s,b=iam.token({'grant_type':'password','client_id':client,'username':user,'password':iam.ENV[key],'scope':'openid profile email'})
 assert s==200,f'Password flow failed for {user}: HTTP {s}';return b
def bearer(t):return {'Authorization':'Bearer '+t}
for port in [8587,8588]:wait_json(f'http://localhost:{port}/actuator/health',timeout=180)
s,discovery=iam.call(iam.REALM+'/.well-known/openid-configuration');check('OIDC discovery matches configured realm',s==200 and discovery['issuer']==iam.REALM)
reader=password('reader','READER_PASSWORD');administrator=password('majda','ADMIN_USER_PASSWORD');rh,rc=decode(reader['access_token']);fh,fc=decode(reader['refresh_token'])
check('Password grant returns access and refresh tokens','access_token' in reader and 'refresh_token' in reader)
check('Signed access token contains USER role and both audiences',rh['alg']=='RS256' and 'USER' in rc['realm_access']['roles'] and 'ADMIN' not in rc['realm_access']['roles'] and all(a in rc['aud'] for a in ['inventory-service','order-service']))
check('Access and refresh lifetimes match initial realm configuration',rc['exp']-rc['iat']==300 and fc['exp']-fc['iat']==1800,{'access_seconds':rc['exp']-rc['iat'],'refresh_seconds':fc['exp']-fc['iat']})
analysis={'access_header':rh,'access_claims':{k:rc[k] for k in ['iss','preferred_username','aud','realm_access','iat','exp','typ','scope'] if k in rc},'refresh_header':fh,'refresh_claims':{k:fc[k] for k in ['iss','typ','iat','exp','scope'] if k in fc}}
(ROOT/'jwt-analysis.json').write_text(json.dumps(analysis,ensure_ascii=False,indent=2)+'\n')
s,rotated=iam.token({'grant_type':'refresh_token','client_id':'angular-app','refresh_token':reader['refresh_token']});check('Refresh grant rotates refresh token',s==200 and rotated['refresh_token']!=reader['refresh_token'])
s,_=iam.token({'grant_type':'refresh_token','client_id':'angular-app','refresh_token':reader['refresh_token']});check('Previously used refresh token rejected',s==400)
reader['access_token']=rotated['access_token']
s,machine=iam.token({'grant_type':'client_credentials','client_id':'ecom-service','client_secret':iam.ENV['SERVICE_CLIENT_SECRET']});check('Confidential client authenticates using client secret',s==200)
_,claims=decode(machine['access_token']);check('Service account has assigned realm roles',{'USER','ADMIN'}<=set(claims['realm_access']['roles']))
s,_=iam.token({'grant_type':'client_credentials','client_id':'ecom-service','client_secret':'invalid-secret'});check('Wrong client secret rejected',s in [400,401])
s,realm=iam.admin();original={k:realm[k] for k in ['accessTokenLifespan','ssoSessionIdleTimeout']}
try:
 s,_=iam.admin('', 'PUT',{'accessTokenLifespan':120,'ssoSessionIdleTimeout':900});check('Realm token settings updated through administration API',s==204)
 shorter=password('reader','READER_PASSWORD');_,a=decode(shorter['access_token']);_,f=decode(shorter['refresh_token'])
 check('New tokens reflect changed access and refresh durations',a['exp']-a['iat']==120 and f['exp']-f['iat']==900,{'access_seconds':a['exp']-a['iat'],'refresh_seconds':f['exp']-f['iat']})
finally:
 s,_=iam.admin('','PUT',original);assert s==204
check('Initial token settings restored',iam.admin()[1]['accessTokenLifespan']==300)
for port,path in [(8587,'products'),(8588,'orders')]:
 s,_=request(f'http://localhost:{port}/api/{path}');check(f'Anonymous {path} request rejected',s==401)
read_headers=bearer(reader['access_token']);admin_headers=bearer(administrator['access_token'])
s,products=request('http://localhost:8587/api/products',headers=read_headers);check('USER reads protected inventory',s==200 and len(products)==3)
s,orders=request('http://localhost:8588/api/orders',headers=read_headers);check('USER reads protected orders',s==200 and len(orders)==2)
s,order=request('http://localhost:8588/api/orders/1',headers=read_headers);check('Feign relays JWT to protected inventory and enriches order',s==200 and order['items'][0]['product']['name']=='Ordinateur portable' and order['total']==13800)
s,identity=request('http://localhost:8588/api/me',headers=read_headers);check('Resource server maps token principal and realm role',s==200 and identity['username']=='reader' and 'ROLE_USER' in identity['authorities'] and 'ROLE_ADMIN' not in identity['authorities'])
new={'name':'Produit de vérification','price':25,'quantity':5}
s,_=request('http://localhost:8587/api/products','POST',new,read_headers);check('USER product write forbidden',s==403)
s,created=request('http://localhost:8587/api/products','POST',new,admin_headers);check('ADMIN creates product',s==201);id=created['id']
s,_=request(f'http://localhost:8587/api/products/{id}','PUT',{'name':'Produit modifié','price':30,'quantity':6},admin_headers);check('ADMIN updates product',s==200)
s,_=request(f'http://localhost:8587/api/products/{id}','DELETE',headers=read_headers);check('USER deletion forbidden',s==403)
s,_=request(f'http://localhost:8587/api/products/{id}','DELETE',headers=admin_headers);check('ADMIN deletes product',s==204)
s,_=request('http://localhost:8587/api/products','POST',{'name':'Prix invalide','price':-1,'quantity':1},admin_headers);check('ADMIN input remains subject to validation',s==400)
s,_=request('http://localhost:8588/api/orders/1',headers=bearer(machine['access_token']));check('Client credentials token accesses interservice workflow',s==200)
parts=reader['access_token'].split('.');altered=dict(rc);altered['realm_access']={'roles':['USER','ADMIN']};parts[1]=base64.urlsafe_b64encode(json.dumps(altered,separators=(',',':')).encode()).decode().rstrip('=')
s,_=request('http://localhost:8587/api/products',headers=bearer('.'.join(parts)));check('Forged role claim rejected by JWT signature validation',s==401)
other=password('reader','READER_PASSWORD','other-app');s,_=request('http://localhost:8587/api/products',headers=bearer(other['access_token']));check('Valid signature with wrong audience rejected',s==401)
for port in [8587,8588]:
 req=urllib.request.Request(f'http://localhost:{port}/api/me',method='OPTIONS',headers={'Origin':'http://localhost:4200','Access-Control-Request-Method':'GET','Access-Control-Request-Headers':'authorization'})
 with urllib.request.urlopen(req,timeout=15) as response:check(f'CORS preflight permits Angular origin on {port}',response.status==200 and response.headers.get('Access-Control-Allow-Origin')=='http://localhost:4200')
 s,doc=request(f'http://localhost:{port}/v3/api-docs');check(f'Public OpenAPI describes OAuth2 PKCE client on {port}',s==200 and doc['components']['securitySchemes']['keycloak']['type']=='oauth2')
(ROOT/'order-response.json').write_text(json.dumps(order,ensure_ascii=False,indent=2)+'\n');save(ROOT/'results.json')
