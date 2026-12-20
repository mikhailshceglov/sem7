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
start(A)
for name,v,y in [('M',28,40),('e',17,225),('N',3233,410),('Candidate',28,595)]:plugin(B,56065908,name,25,y,200,125,Number=v)
plugin(A,44973099,'RSA',345,90)
plugin(B,34831132,'Power mod N',345,540,Operat=4)
plugin(B,34831132,'Difference',760,320,Operat=1)
for name,x,y in [('Ciphertext',670,55),('Trial',670,535),('Match if zero',1050,303)]:plugin(B,58177028,name,x,y,245,150)
for row in ['M.NumberOutput RSA.InputMC','e.NumberOutput RSA.InputED','N.NumberOutput RSA.InputN','Candidate.NumberOutput Power mod N.Input1','e.NumberOutput Power mod N.Input2','N.NumberOutput Power mod N.Mod','RSA.OutputMC Ciphertext.Input','RSA.OutputMC Difference.Input1','Power mod N.Output Trial.Input','Power mod N.Output Difference.Input2','Difference.Output Match if zero.Input']:wire(*row.split(' ',1) if not row.startswith('Power') else ['Power mod N.Output',row[len("Power mod N.Output "):]])
save('01_RSA_28')
start(R)
plugin(H,58416761,'Password',20,40,235,130,Text='Shcheglov28')
plugin(H,34589955,'SHA-256',320,65)
plugin(R,47037497,'RSA keys',570,30,280,160)
plugin(R,20684297,'RSA encrypt',540,275)
plugin(R,64815380,'RSA decrypt',890,275)
plugin(M,33230474,'Message',20,555,215,135,Text='LAB5-028')
plugin(M,65824906,'Text to bytes',270,565)
plugin(M,30217137,'Magma encrypt',540,565,BlockMode=0,Padding=0)
plugin(M,3518783,'Magma decrypt',890,565,BlockMode=0,Padding=0)
plugin(M,16586029,'Decode',1140,565)
plugin(M,31669053,'Recovered',1380,540,235,150)
plugin(M,55553242,'HEX',560,770)
plugin(M,26061896,'Ciphertext',910,748,320,145)
plugin(H,37255777,'Session key',1000,30,480,165)
for row in ['Password.TextOutput|SHA-256.InputData','SHA-256.OutputDataStream|Session key.Input','SHA-256.OutputData|RSA encrypt.InputText','SHA-256.OutputData|Magma encrypt.InputKey','RSA keys.N|RSA encrypt.InputN','RSA keys.N|RSA decrypt.InputN','RSA keys.E|RSA encrypt.InputED','RSA keys.D|RSA decrypt.InputED','RSA encrypt.OutputText|RSA decrypt.InputText','RSA decrypt.OutputText|Magma decrypt.InputKey','Message.TextOutput|Text to bytes.InputText','Text to bytes.OutputStream|Magma encrypt.InputStream','Magma encrypt.OutputStream|Magma decrypt.InputStream','Magma encrypt.OutputStream|HEX.InputStream','HEX.OutputString|Ciphertext.Input','Magma decrypt.OutputStream|Decode.InputStream','Decode.OutputString|Recovered.Input']:wire(*row.split('|'))
save('02_RSA_Magma_28')

