import gzip,xml.etree.ElementTree as E,base64,copy,os
from pathlib import Path
os.chdir(Path(__file__).parent)
def fields(x):return {m.findtext('name').replace('&lt;','').split('&gt')[0]:m for m in x.findall('members/member')}
def val(x,k):return fields(x)[k].findtext('value')
def ref(x,k):return fields(x)[k].findtext('reference')
def dec(x,k):return base64.b64decode(val(x,k) or '').decode('utf8',errors='replace')
def kind(x):return x.findtext('type').split('.')[-1]
def load(n):return {x.findtext('id'):x for x in E.fromstring(gzip.open(n+'.cwm').read())}
def objs(r,k):return {i:x for i,x in r.items() if kind(x)==k}
def refs(x,k):return [v.text for v in fields(x)[k].findall('list/entry/reference')]
def describe(n):
 r=load(n)
 print(n)
 for i,x in objs(r,'PluginModel').items():
  pp=next(y for y in objs(r,'PersistantPlugin').values() if ref(y,'PluginModel')==i)
  print(i,dec(x,'Name'),','.join(dec(r[a],'PropertyName') for k in ['InputConnectors','OutputConnectors'] for a in refs(x,k)), ' '.join(dec(r[a],'Name')+'='+dec(r[a],'Value')[:22] for a in refs(pp,'PersistantSettingsList') if dec(r[a],'Name') in ['Action','Text','Source','Input','Output','SHAFunction','SelectedSHA','KeySize','Mode','Encoding','Padding','SBox','Variant','BitSize']))
 for i,x in objs(r,'ConnectionModel').items():print(' '.join(ref(r[ref(x,k)],'PluginModel')+'.'+dec(r[ref(x,k)],'PropertyName') for k in ['From','To']))
if __name__=='__main__':
 for n in ['RSA','GOST_Magma','SHA256']:describe(n)

