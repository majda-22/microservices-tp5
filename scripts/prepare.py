from pathlib import Path
import secrets,os,json
root=Path(__file__).resolve().parents[1]
if not (root/'.env').exists():
 values={k:'Bdcc2026!'+secrets.token_urlsafe(18) for k in ['KEYCLOAK_ADMIN_PASSWORD','ADMIN_USER_PASSWORD','READER_PASSWORD']}
 values['SERVICE_CLIENT_SECRET']=secrets.token_hex(32)
 (root/'.env').write_text(''.join(k+'='+v+'\n' for k,v in values.items()));os.chmod(root/'.env',0o600)
env=dict(line.split('=',1) for line in (root/'.env').read_text().splitlines())
def audience(client):return {'name':'Audience '+client,'protocol':'openid-connect','protocolMapper':'oidc-audience-mapper','config':{'included.client.audience':client,'id.token.claim':'false','access.token.claim':'true'}}
mappers=[audience('inventory-service'),audience('order-service')]
clients=[{'clientId':'angular-app','name':'Angular — Majda Ait Lamouden','publicClient':True,'standardFlowEnabled':True,'directAccessGrantsEnabled':True,'redirectUris':['http://localhost:4200/*','http://localhost:8587/swagger-ui/oauth2-redirect.html','http://localhost:8588/swagger-ui/oauth2-redirect.html'],'webOrigins':['http://localhost:4200','http://localhost:8587','http://localhost:8588'],'attributes':{'pkce.code.challenge.method':'S256','post.logout.redirect.uris':'http://localhost:4200/*'},'protocolMappers':mappers,'defaultClientScopes':['web-origins','roles','profile','email']},
 {'clientId':'ecom-service','name':'Service technique — Majda','publicClient':False,'secret':env['SERVICE_CLIENT_SECRET'],'clientAuthenticatorType':'client-secret','serviceAccountsEnabled':True,'standardFlowEnabled':False,'directAccessGrantsEnabled':False,'protocolMappers':mappers},
 {'clientId':'other-app','publicClient':True,'standardFlowEnabled':False,'directAccessGrantsEnabled':True}]
for client in ['inventory-service','order-service']:clients.append({'clientId':client,'bearerOnly':True,'standardFlowEnabled':False,'directAccessGrantsEnabled':False})
realm={'realm':'bdcc-realm','displayName':'II-BDCC 3 — Majda Ait Lamouden','enabled':True,'sslRequired':'external','accessTokenLifespan':300,'ssoSessionIdleTimeout':1800,'ssoSessionMaxLifespan':36000,'revokeRefreshToken':True,'refreshTokenMaxReuse':0,'passwordPolicy':'length(12) and upperCase(1) and lowerCase(1) and digits(1) and specialChars(1)','roles':{'realm':[{'name':'USER'},{'name':'ADMIN'}]},'clients':clients,'users':[]}
for username,first,last,key,roles in [('majda','Majda','Ait Lamouden','ADMIN_USER_PASSWORD',['USER','ADMIN']),('reader','Compte','Lecteur','READER_PASSWORD',['USER'])]:realm['users'].append({'username':username,'firstName':first,'lastName':last,'email':username+'@example.com','emailVerified':True,'enabled':True,'realmRoles':roles,'credentials':[{'type':'password','value':env[key],'temporary':False}]})
(root/'.runtime/realm').mkdir(parents=True,exist_ok=True)
(root/'.runtime/realm/bdcc-realm.json').write_text(json.dumps(realm,ensure_ascii=False,indent=2));os.chmod(root/'.runtime/realm/bdcc-realm.json',0o644)
print('Realm préparé ; les identifiants privés restent dans .env et .runtime.')
