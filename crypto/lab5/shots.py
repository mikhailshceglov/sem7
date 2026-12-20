from pathlib import Path
import subprocess,glob,os,html
os.chdir(Path(__file__).resolve().parent)
s=Path('check.py').read_text()
s=s.replace("print(c,[i for i in range(100) if pow(i,17,n)==c])","""print('RSA  /  100 вариантов сообщения\\n')
print('n =',n,'   e = 17    C =',c)
print('\\n m       m¹⁷ mod n       Сравнение')
for i in range(25,31):
 val=pow(i,17,n)
 print(f'{i:2}       {val:>6}          '+('совпадение' if val==c else 'различаются'))
print('\\nВсе совпадения:',[i for i in range(100) if pow(i,17,n)==c])
print('---')""").replace('print(key.hex(),ct.hex(),len(wrap))',"""print('RSA-OAEP  /  Магма\\n')
print('Пароль           Shcheglov28')
print('SHA-256          '+key.hex()[:32]+'\\n                 '+key.hex()[32:])
print('\\nОткрытый блок   ',m.decode())
print('Шифротекст      ',ct.hex(' ').upper())
print('RSA-OAEP        ',len(wrap),'байт')
print('После раскрытия ',magma(ct,sk.decrypt(wrap,oaep),True).decode())
print('---')
print('RSA-2048  /  SHA-256\\n')
print('Одна подпись, длина',len(sig) if False else sk.key_size//8,'байт')""").replace('print(msg,True)',"print('\\n'+msg.decode()+'\\nПодпись верна')").replace('print(msg,False)',"print('\\n'+msg.decode()+'\\nПодпись неверна')")
Path('run_demo.py').write_text(s)
results=subprocess.check_output(['python3','run_demo.py']).decode().split('---')
for i,t in enumerate(results):
 page=Path('result%d.html'%i)
 page.write_text('<meta charset=utf-8><style>body{background:#f1f5f8;color:#182b3f;padding:22px}pre{font:24px/1.54 monospace;margin:0}</style><pre>'+html.escape(t.strip())+'</pre>')
 subprocess.run([glob.glob('/home/misha/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell')[0],'--disable-gpu','--window-size=810,'+str([565,450,410][i]),'--screenshot='+str(page.with_suffix('.png').resolve()),page.resolve().as_uri()],check=True,timeout=15)

