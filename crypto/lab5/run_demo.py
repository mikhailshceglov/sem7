from pathlib import Path
import hashlib,os
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes
from cryptography.exceptions import InvalidSignature
os.chdir(Path(__file__).parent)
n=3233
c=pow(28,17,n)
print('RSA  /  100 вариантов сообщения\n')
print('n =',n,'   e = 17    C =',c)
print('\n m       m¹⁷ mod n       Сравнение')
for i in range(25,31):
 val=pow(i,17,n)
 print(f'{i:2}       {val:>6}          '+('совпадение' if val==c else 'различаются'))
print('\nВсе совпадения:',[i for i in range(100) if pow(i,17,n)==c])
print('---')
S=['c462a5b9e8d703f1','68239a5c1e47bd0f','b3582fade174c960','c821d4f670a53e9b','7f5a816d093eb42c','5df692cab78143e0','8e25691cf4b0da37','17ed05834fa69cb2']
def magma(m,key,rev=False):
 a,b=divmod(int.from_bytes(m,'big'),2**32)
 k=[int.from_bytes(key[i:i+4],'big') for i in range(0,32,4)]
 ks=k*3+k[::-1]
 for v in ks[::-1] if rev else ks:
  x=(b+v)%2**32
  t=sum(int(s[(x>>(4*i))&15],16)<<(4*i) for i,s in enumerate(S))
  a,b=b,a^(((t<<11)|(t>>21))&0xffffffff)
 return (b*2**32+a).to_bytes(8,'big')
assert magma(bytes.fromhex('fedcba9876543210'),bytes.fromhex('ffeeddccbbaa99887766554433221100f0f1f2f3f4f5f6f7f8f9fafbfcfdfeff')).hex()=='4ee901e5c2d8ca3d'
key=hashlib.sha256(b'Shcheglov28').digest()
m=b'LAB5-028'
ct=magma(m,key)
sk=rsa.generate_private_key(65537,2048)
pk=sk.public_key()
oaep=padding.OAEP(padding.MGF1(hashes.SHA256()),hashes.SHA256(),None)
wrap=pk.encrypt(key,oaep)
assert magma(ct,sk.decrypt(wrap,oaep),True)==m
print('RSA-OAEP  /  Магма\n')
print('Пароль           Shcheglov28')
print('SHA-256          '+key.hex()[:32]+'\n                 '+key.hex()[32:])
print('\nОткрытый блок   ',m.decode())
print('Шифротекст      ',ct.hex(' ').upper())
print('RSA-OAEP        ',len(wrap),'байт')
print('После раскрытия ',magma(ct,sk.decrypt(wrap,oaep),True).decode())
print('---')
print('RSA-2048  /  SHA-256\n')
print('Одна подпись, длина',len(sig) if False else sk.key_size//8,'байт')
doc=b'LAB5-028: delivery confirmed.'
Path('message.txt').write_bytes(doc)
sig=sk.sign(doc,padding.PKCS1v15(),hashes.SHA256())
for msg in [doc,doc.replace(b'028',b'029')]:
 try:pk.verify(sig,msg,padding.PKCS1v15(),hashes.SHA256());print('\n'+msg.decode()+'\nПодпись верна')
 except InvalidSignature:print('\n'+msg.decode()+'\nПодпись неверна')
