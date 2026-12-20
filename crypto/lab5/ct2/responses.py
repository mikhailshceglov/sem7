from model import *
import itertools
R=load('RSA');A=load('RSA_Encryption');M=load('GOST_Magma');H=load('SHA256');B=load('RSA_with_Big_Numbers')
def setv(x,k,v):
 m=fields(x)[k];m.find('value').text=str(v)
def string(x,k,v):setv(x,k,base64.b64encode(v.encode()).decode())
def seq(x,k):return fields(x)[k].find('list')
def reset(x,k):
 l=seq(x,k)
 if l is None:l=E.SubElement(fields(x)[k],'list')
 l.clear()
def start(src):
 global workspace,root,allobj,ids,ports
 ids=itertools.count(100001);ports={}
 root=copy.deepcopy(next(iter(objs(src,'PersistantModel').values())))
 workspace=copy.deepcopy(next(iter(objs(src,'WorkspaceModel').values())))
 allobj={x.findtext('id'):x for x in [root,workspace]}
 reset(root,'PersistantPluginList')
 for k in ['AllPluginModels','AllConnectorModels','AllConnectionModels','AllImageModels','AllTextModels']:reset(workspace,k)
 setv(workspace,'Zoom','0.83')
def append(x,k,y):
 l=seq(x,k);entry=E.SubElement(l,'entry');E.SubElement(entry,'type').text=y.findtext('type');E.SubElement(entry,'reference').text=y.findtext('id')
def plugin(src,i,name,x,y,w=185,h=100,**settings):
 settings["Font"]=0
 i=str(i);p=src[i];pp=next(v for v in objs(src,'PersistantPlugin').values() if ref(v,'PluginModel')==i)
 group=[i,pp.findtext('id')]+refs(pp,'PersistantSettingsList')+refs(p,'InputConnectors')+refs(p,'OutputConnectors')
 mapping={j:str(next(ids)) for j in group}
 mapping[ref(p,'WorkspaceModel')]=workspace.findtext('id')
 for j in group:
  v=copy.deepcopy(src[j]);allobj[mapping[j]]=v;v.find('id').text=mapping[j]
  if kind(v)=='ConnectorModel':
   reset(v,'InputConnections');reset(v,'OutputConnections');ports[name,dec(v,'PropertyName')]=v
   append(workspace,'AllConnectorModels',v)
  if kind(v)=='PersistantPlugin':append(root,'PersistantPluginList',v)
  if kind(v)=='PersistantSetting' and dec(v,'Name') in settings:string(v,'Value',str(settings[dec(v,'Name')]))
  if kind(v)=='PluginModel':
   append(workspace,'AllPluginModels',v);string(v,'Name',name)
   for key,value in [('Position',f'{x};{y}'),('Width',w),('Height',h),('MinHeight',55),('MinWidth',90)]:setv(v,key,value)
  for a in v.iter('reference'):a.text=mapping[a.text]
def wire(a,b):
 u=ports[tuple(a.split('.'))];v=ports[tuple(b.split('.'))]
 c=copy.deepcopy(next(iter(objs(R,'ConnectionModel').values())));i=str(next(ids));c.find('id').text=i;allobj[i]=c
 for k,t in [('From',u),('To',v),('WorkspaceModel',workspace)]:fields(c)[k].find('reference').text=t.findtext('id')
 for k in ['Name','AssemblyName']:string(c,'ConnectionType'+k,dec(u,'ConnectorType'+k))
 reset(c,'pointList');append(u,'OutputConnections',c);append(v,'InputConnections',c);append(workspace,'AllConnectionModels',c)
def save(name):
 t=E.Element('objects');t.extend(allobj.values())
 assert all(e.text in allobj for e in t.iter('reference'))
 E.indent(t,space='')
 with gzip.open('../'+name+'.cwm','wb') as f:f.write(E.tostring(t,encoding='utf-8',xml_declaration=True))
 print(name,len(objs(allobj,'PluginModel')),len(objs(allobj,'ConnectionModel')))

C=load('Salted-MD5-Hash-Stream-Comparing')
start(R)
setv(workspace,'Zoom','0.76')
plugin(H,58416761,'Password',20,45,225,130,Text='Shcheglov28')
plugin(H,34589955,'SHA-256',315,68)
plugin(R,47037497,'RSA keys',545,30,270,175)
plugin(R,20684297,'RSA encrypt',485,270)
plugin(R,64815380,'RSA decrypt',805,270)
plugin(M,33230474,'Expected',1120,65,215,135,Text='LAB5-028')
for pair in ['Password.TextOutput|SHA-256.InputData','SHA-256.OutputData|RSA encrypt.InputText','RSA keys.N|RSA encrypt.InputN','RSA keys.N|RSA decrypt.InputN','RSA keys.E|RSA encrypt.InputED','RSA keys.D|RSA decrypt.InputED','RSA encrypt.OutputText|RSA decrypt.InputText']:
 wire(*pair.split('|'))
for j,msg in enumerate(['LAB5-028','LAB5-029']):
 y=420+j*245
 n=str(j+1)
 plugin(M,33230474,'Message '+n,20,y,225,130,Text=msg)
 plugin(M,30217137,'Encrypt '+n,375,y+15,BlockMode=0,Padding=0)
 plugin(M,3518783,'Decrypt '+n,700,y+15,BlockMode=0,Padding=0)
 plugin(C,29247228,'Compare '+n,1020,y+15)
 plugin(C,30040951,'Accepted '+n,1310,y,190,145)
 wire('Message '+n+'.TextOutput','Encrypt '+n+'.InputStream')
 wire('SHA-256.OutputData','Encrypt '+n+'.InputKey')
 wire('RSA decrypt.OutputText','Decrypt '+n+'.InputKey')
 wire('Encrypt '+n+'.OutputStream','Decrypt '+n+'.InputStream')
 wire('Decrypt '+n+'.OutputStream','Compare '+n+'.InputOne')
 wire('Expected.TextOutput','Compare '+n+'.InputTwo')
 wire('Compare '+n+'.InputsAreEqual','Accepted '+n+'.Input')
save('03_Server_Responses')
