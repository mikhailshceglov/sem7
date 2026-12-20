"""Build the offline study guide. No network or third-party dependencies."""
from pathlib import Path
import json,html,re,urllib.parse
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'study'
# Explicit semantic merges; distinct inverse questions and attack stages remain separate.
MERGES={'291':'88','294':'269','296':'202','297':'211','298':'129','303':'204','306':'74','310':'252','311':'242','347':'232','T20':'22','T16':'3','309':'6','T8':'21'}
rows=[];by={}
for line in (OUT/'questions.tsv').read_text().splitlines():
 ids,refs,q,a=line.split('\t'); r=dict(keys=ids.split(','),refs=refs,q=q,a=a,sources=[]);rows.append(r)
 for key in r['keys']:assert key not in by;by[key]=r
for src,dst in MERGES.items():
 r,t=by[src],by[dst];t['keys']+=r['keys'];rows.remove(r)
 for k in r['keys']:by[k]=t
by['6']['a'] += ' В варианте «распознавание индивидуального пользователя» без слова о проверке подлинности формулировка неоднозначна: простое определение имени может означать идентификацию.'
# Correct locators use PDF page indices, not slide labels printed on slides.
fix={
 '3':'9:35,36,37,40;11:12','8':'12:7,19;10:6,13','10':'3:23;9:36,37,38',
 '16':'3:23;10:7,16,18','20':'9:29,30,31,32','22':'4:3,7,11',
 '42':'4:3,7;5:3;10:7','47':'10:8,9,10','66':'7:3,5,17','70':'7:6,8,18',
 '71':'7:20,21','89':'7:20,21','97':'9:36,37,40;13:4,5',
 '114':'9:26,27,31,32','173':'9:26,27,31,32','253':'9:26,27,31,32','255':'9:25,27',
 'T9':'11:2,20','T19':'5:10','191':'10:6;12:7','164':'0:23;1:8;3:13',
 '158':'10:18','159':'10:18','160':'10:18','45':'8:26,27,29,45'}
for k,v in fix.items():by[k]['refs']=v
for key,bits in [('158','768'),('159','1024'),('160','2048')]:
 by[key]['a']=f'{bits} бит — историческое значение, действительно приведённое на странице 18 лекции 10. Там перечислены 768 бит для частных лиц, 1024 для коммерческой информации и 2048 для особо секретной; далее слайд прямо говорит, что эти значения следует удвоить. Для старого вопроса запоминайте исходное число, а не воспринимайте его как актуальную практическую рекомендацию.'
# Full inventory extracted from PDF; continuations repaired against the next page.
occ=json.loads((OUT/'source_occurrences.json').read_text())
continuations={37:'16',47:'C = M^e (mod N)',58:'Надёжность',69:'Контроль аутентификации',79:'Конфиденциальность',101:'Конфиденциальность, доступность, целостность',113:'Не открывать ссылку без проверки',136:'средством является аппаратура, относятся подключения специально разработанных аппаратных средств, обеспечивающих доступ к информации',147:'Сеть Фейстеля',159:'1024 бита',202:'Граница доверенной вычислительной базы',213:'Защитой информации',224:'Аутентификация',246:'доступом и регистрации действий субъектов. Группа C — дискреционная защита',257:'критериев» входят: оценка профиля защиты',271:'Секретный ключ удостоверяющего центра [ошибочный ответ исходника]',282:'Национальные интересы',305:'Маскировка',316:'Проект защиты',339:'Случайные угрозы',351:'Идентификация',362:'256 бит'}
for o in occ:
 if o['id'] in continuations:o['text']+=' '+continuations[o['id']]
# All repeated numbered occurrences explicitly reconciled.
repeat={317:111,318:12,319:113,320:114,321:155,322:118,323:111,324:116,325:204,326:6,327:6,328:207,329:208,330:209,331:79,332:211,333:129,334:213,335:214,336:67,337:216,338:217,339:137,340:140,341:220,342:221,343:222,349:232,351:223,352:6,353:225,354:21,355:49,356:50,357:59,358:72,359:86,360:87,361:147,362:199}
variant2={1:1,2:2,3:3,4:4,5:5,6:6,7:7,8:8,9:9,10:10,12:12,13:13,14:14,15:15,16:16,17:17,18:18,19:19,20:20,21:21,22:22,23:23,24:24,25:25}
last={1:'T7',2:28,3:'T6',5:24,6:25,7:82,8:'T1',9:2,11:4,12:'T2',19:15,20:16,21:17,22:18,23:19,24:'T3',25:'T4',26:10,27:11,28:12,29:21,30:13}
for o in occ:
 i=o['id'];key=str(i)
 if i in repeat:key=str(repeat[i])
 elif 363<=i<=410:key=str(variant2[int(o['n'])])
 elif i>=411:
  if i==428:continue # extractor split 34.11 in the standard number, not a question
  key=str(last[int(o['n'])])
 if i==427:o['text']+=' 34.11-2012? 256 и 512 бит'
 if i==438:o['text']=o['text'].split('Какая из ниже')[0].strip()
 assert key in by,(i,key)
 by[key]['sources'].append(dict(fragment_id=i,file='Итоговый тест.docx.pdf',page=o['page'],label=f"PDF, стр. {o['page']}, № {o['n']}",raw=o['text']))
# Screenshot-only entries in PDF and the unnumbered tail.
for key,page,n in [('T7',37,1),('T6',38,3),('T5',38,4),('T1',38,8),('T2',38,12),('T3',39,24),('T4',39,25)]:
 by[key]['sources'].append(dict(file='Итоговый тест.docx.pdf',page=page,label=f'PDF, стр. {page}, изображение, № {n}'))
by['11']['sources'].append(dict(file='Итоговый тест.docx.pdf',page=37,label='PDF, стр. 37, второй вопрос внутри извлечённого фрагмента № 21'))
tail43=['T9','T10','T11','T12','T13','T14','T15','T16','T17','T18','T19','T20']
tail44=['80','T21','T22','33','T23','T24','49','48','T25','T26']
for page,keys in [(43,tail43),(44,tail44)]:
 for key in keys:by[key]['sources'].append(dict(file='Итоговый тест.docx.pdf',page=page,label=f'PDF, стр. {page}, ненумерованный вопрос'))
# Six photos: complete variant 1, all thirty questions, read visually.
photo=['photo_2026-12-12_01-06-13.jpg','photo_2026-12-12_01-07-23.jpg','photo_2026-12-12_01-07-27.jpg','photo_2026-12-12_01-07-30.jpg','photo_2026-12-12_01-07-33.jpg','photo_2026-12-12_01-07-36.jpg']
v1=['T7','28','T6','T5','24','25','82','T1','2','3','4','T2','22','23','5','6','7','14','15','16','17','18','19','T3','T4','10','11','12','21','13']
for n,k in enumerate(v1,1):by[k]['sources'].append(dict(file=photo[(n-1)//5],label=f'Фото {1+(n-1)//5}, № {n}'))
# Video observed at 4 fps over its entire 12.93 seconds; stable views for all six pages.
v2=['T2','22','23','5','6','7','19','T3','T4','10','11','12','13','T7','28','T6','T5','24','25','3','4','T8','14','15','16','17','18','82','T1','2']
windows=['0:00–0:01','0:02–0:03','0:04–0:05','0:09–0:10','0:06–0:09','0:12–0:12.93']
for n,k in enumerate(v2,1):by[k]['sources'].append(dict(file='final_test_video.MOV',time=[0,2,4,9,6,12][(n-1)//5],label=f'Видео {windows[(n-1)//5]}, вариант 2, № {n}'))
# Source-only duplicates merged above; every final entry must have provenance.
for i,r in enumerate(rows,1):r['id']=i;assert r['sources'],r['q']
lectures={str(n):next((ROOT/'lec').glob(f'{n} *.pdf')).name for n in range(14)}
for r in rows:
 r['lecture_sources']=[]
 if r['refs']!='-':
  for ref in r['refs'].split(';'):
   num,ps=ref.split(':')
   for p in ps.split(','):r['lecture_sources'].append(dict(file=lectures[num],page=int(p),lecture=int(num)))
 r['supported']=bool(r['lecture_sources'])
 r['issue']=any(x in r['a'].lower() for x in ['неполн','ошиб','неоднознач','неточ','противор','нельзя','не определ','без вариантов','отсутствуют','пропущен','историчес','не доказан','универсаль'])
assert {s['fragment_id'] for r in rows for s in r['sources'] if 'fragment_id' in s} == set(range(1,439)) - {428}
# Keep every distinct answer-choice set; do not infer missing distractors.
for r in rows:r['choices']=[]
for choice in json.loads((OUT/'choices.json').read_text()):
 r=by[choice['key']]
 match=next((c for c in r['choices'] if c['items']==choice['items']),None)
 if match:match['sources'].append(choice['source'])
 else:r['choices'].append(dict(items=choice['items'],sources=[choice['source']]))
# All source files checked, with question-to-guide crosswalk.
inventory=[]
for f in sorted((ROOT/'lec'/'final_test').iterdir()):
 inventory.append(dict(file=f.name,question_ids=[r['id'] for r in rows if any(s['file']==f.name for s in r['sources'])]))
(OUT/'questions.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
(OUT/'coverage.json').write_text(json.dumps(dict(files=inventory,numbered_pdf_fragments=len(occ),extraction_artifacts=[428],note='Фрагмент 428 — продолжение номера ГОСТ 34.11, включён в вопрос 427; скриншоты стр. 37–39 и ненумерованный хвост учтены дополнительно.'),ensure_ascii=False,indent=2))

def esc(t):return html.escape(str(t))
def link(file,page=None,lecture=False,time=None):
 u=('../lec/' if lecture else '../lec/final_test/')+urllib.parse.quote(file)
 if page:u+=f'#page={page}'
 if time is not None:u+=f'#t={time}'
 return u
cards=[]
for r in rows:
 sources=' · '.join(f'<a href="{link(s["file"],s.get("page"),time=s.get("time"))}" target="_blank" rel="noopener">{esc(s["label"])}</a>' for s in r['sources'])
 lectures=' · '.join(f'<a href="{link(s["file"],s["page"],True)}" target="_blank" rel="noopener">Лекция {s["lecture"]}, стр. {s["page"]}</a>' for s in r['lecture_sources'])
 status='С опорой на лекции' if r['supported'] else 'Вне лекций / неполное условие'
 raw=[s for s in r['sources'] if s.get('raw')]
 variants=''
 if raw:
  unique=list(dict.fromkeys(s['raw'] for s in raw))
  variants='<details class="variants"><summary>Формулировки и ответы в исходном сборнике</summary><p class="muted">Это исходные фрагменты, в них могут быть ошибки. Ответ для подготовки приведён выше.</p>'+''.join('<blockquote>'+esc(x)+'</blockquote>' for x in unique)+'</details>'
 choice_html=''
 for j,choice in enumerate(r['choices'],1):
  label='Варианты из исходника' if len(r['choices'])==1 else f'Варианты · набор {j}'
  layout=' short' if all(len(x)<65 for x in choice['items']) else ''
  choice_html+=f'<span class="choice-group" title="{esc("; ".join(choice["sources"]))}"><span class="choice-label">{label}</span><span class="choice-list{layout}">'+''.join(f'<span class="choice">{i}) {esc(item)}</span>' for i,item in enumerate(choice['items'],1))+'</span></span>'
 search=' '.join([r['q'],r['a']]+[s.get('raw','') for s in r['sources']]+[item for c in r['choices'] for item in c['items']])
 cards.append(f'''<details class="card" id="q{r['id']}" data-supported="{int(r['supported'])}" data-issue="{int(r['issue'])}" data-search="{esc(search.lower().replace('ё','е'))}"><summary><span class="num">{r['id']:03}</span><span class="prompt"><span>{esc(r['q'])}</span>{choice_html}</span></summary><div class="answer"><span class="badge {'green' if r['supported'] else 'amber'}">{status}</span><p>{esc(r['a'])}</p><p class="refs"><b>Обоснование:</b> {lectures if lectures else 'В предоставленных презентациях прямое обоснование не найдено. Ответ восстановлен из сборника и пояснён; спорные места оговорены.'}</p><p class="refs"><b>Где встретился вопрос:</b> {sources}</p><a class="permalink" href="#q{r['id']}">Ссылка на № {r['id']}</a>{variants}</div></details>''')
supported=sum(r['supported'] for r in rows)
report='<details class="about"><summary>Как проверены источники и объединены повторы</summary><p>Просмотрены все 44 страницы PDF, включая изображения на страницах 37–39; шесть фотографий (30 вопросов варианта 1); всё видео длительностью 12,93 с, извлечённое с шагом 0,25 с (52 кадра), со стабильными кадрами каждой из шести страниц (30 вопросов варианта 2). Отмеченные рукой ответы не считались доказательством.</p><p>Повторы объединены по смыслу. Сохраняются отдельные вопросы «почему отзывают / когда НЕ отзывают». Повтор вопроса об общей цели атаки из видео объединён с основным вопросом. Записи D, 2D, 3D и A в повреждённом тексте нормализованы как DES, 2DES, 3DES и AES по контексту. У каждого вопроса есть указатели на все сопоставленные источники. Нумерация новая и непрерывная.</p><p>Проверены 14 лекционных презентаций 0–13. Учебно-методическое пособие Племянникова также просмотрено как дополнительный материал; основой ссылок служат именно презентации. «Страница» означает номер страницы PDF, начиная с 1, а не напечатанный на слайде номер.</p><p>Многие задания в большом сборнике относятся к антивирусам, политике доступа и национальной безопасности. Их нет в курсе презентаций: ответы честно помечены как вне лекций. Для повреждённых вопросов приведены пределы возможного ответа. Внешние сайты не использовались.</p><ul>'
for item in inventory:
 report+=f'<li><a href="{link(item["file"])}">{esc(item["file"])}</a>: '+', '.join(f'<a href="#q{i}">{i}</a>' for i in item['question_ids'])+'</li>'
report+='</ul></details>'
page='''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Криптография — вопросы к итоговому тесту</title><style>
:root{color-scheme:light;--ink:#172b3a;--muted:#586975;--line:#dce4e8;--accent:#116658}*{box-sizing:border-box}body{margin:0;background:#f3f6f7;color:var(--ink);font:17px/1.6 system-ui,-apple-system,Segoe UI,sans-serif}main{max-width:1080px;margin:auto;padding:40px 24px 80px}h1{font-size:clamp(28px,4vw,44px);line-height:1.15;letter-spacing:-.03em;margin:10px 0 18px}.eyebrow{font-size:13px;font-weight:700;letter-spacing:.15em;color:var(--accent)}.intro{max-width:850px;color:var(--muted)}.stats{display:flex;gap:12px;flex-wrap:wrap;margin:24px 0}.stats span{background:#e5efeb;border-radius:8px;padding:8px 14px;font-size:14px}.toolbar{position:sticky;top:0;z-index:2;background:#f3f6f7f5;backdrop-filter:blur(8px);padding:16px 0 12px;border-bottom:1px solid var(--line);margin:24px 0 18px}.controls{display:flex;gap:8px;flex-wrap:wrap}input,select,button{font:inherit;font-size:15px;border:1px solid #bacbd1;border-radius:7px;padding:10px 12px;background:white;color:var(--ink)}input{flex:1;min-width:220px}button{cursor:pointer}button:hover{background:#e5efeb}button:focus-visible,summary:focus-visible,a:focus-visible{outline:3px solid #3c9c89;outline-offset:3px}#count{font-size:13px;color:var(--muted);margin:8px 0 0}.card{background:white;border:1px solid var(--line);border-radius:10px;margin:9px 0;scroll-margin-top:155px}.card>summary{list-style:none;display:flex;gap:18px;align-items:baseline;padding:18px 22px;cursor:pointer;font-weight:600;line-height:1.5}.card>summary::-webkit-details-marker{display:none}.card>summary:after{content:'+';font-size:22px;font-weight:400;margin-left:auto;color:var(--accent);flex-shrink:0}.card[open]>summary:after{content:'−'}.card[open]{border-color:#9bbeb5}.num{color:var(--accent);font:14px ui-monospace,monospace;min-width:30px}.prompt{min-width:0;flex:1}.choice-group{display:block;color:#7b858b;font-size:13px;font-weight:400;line-height:1.45;margin-top:10px}.choice-label{display:block;font-size:11px;color:#92999e;margin-bottom:4px}.choice-list{display:grid;gap:3px}.choice-list.short{grid-template-columns:repeat(2,minmax(0,1fr));column-gap:20px}.choice{display:block;overflow-wrap:anywhere}.answer{border-top:1px solid var(--line);padding:20px 24px 24px 70px}.answer>p:first-of-type{font-size:18px}.badge{display:inline-block;font-size:12px;font-weight:600;border-radius:5px;padding:3px 8px}.green{background:#e2f1e9;color:#226343}.amber{background:#fff0d3;color:#7a5418}.refs{font-size:13px;color:var(--muted);overflow-wrap:anywhere}a{color:var(--accent);text-decoration-thickness:1px;text-underline-offset:3px}.permalink{font-size:12px}.muted{color:var(--muted)}.about,.variants{font-size:14px}.about{background:#eaf0f2;border-radius:8px;padding:16px 20px;margin-top:24px}.about summary,.variants summary{cursor:pointer;font-weight:600}.about ul{padding-left:20px}.variants{margin-top:18px;border-top:1px dashed var(--line);padding-top:12px}blockquote{margin:12px 0;padding:10px 15px;border-left:3px solid #bdcdd0;background:#f5f7f8;white-space:pre-line}.card[hidden]{display:none}#empty{padding:30px;text-align:center}.hint{font-size:13px;color:var(--muted)}footer{font-size:13px;color:var(--muted);margin-top:32px}@media(max-width:600px){main{padding:24px 12px 60px}.card>summary{padding:15px 14px;gap:10px}.answer{padding:16px}.choice-list.short{grid-template-columns:1fr}.choice-group{font-size:12px}.controls button{flex:1}.toolbar{position:relative}.card{scroll-margin-top:12px}}@media print{.toolbar,.about,.variants,.permalink{display:none}body{background:white}.card{break-inside:avoid}main{max-width:none;padding:0}}
</style><main><div class="eyebrow">КРИПТОГРАФИЯ · ПОДГОТОВКА К ТЕСТУ</div><h1>Вопросы видны.<br>Ответы — по нажатию.</h1><p class="intro">Все уникальные по смыслу вопросы из <code>lec/final_test</code>, включая фотографии, видео и изображения внутри PDF. Нажмите на вопрос, чтобы открыть ответ. Изначально все ответы свёрнуты.</p>'''
page+=f'<div class="stats"><span><b>{len(rows)}</b> вопросов</span><span><b>8 из 8</b> исходных файлов</span><span><b>{supported}</b> с опорой на лекции</span><span><b>{len(rows)-supported}</b> вне лекций / с неполным условием</span></div>'
page+='<p class="hint">Варианты из исходников показаны мелким серым текстом у 34 вопросов; в остальных исходниках полных списков нет. Правильный вариант в списках не выделен. Различающиеся наборы сохранены отдельно. Готовые ответы старых лет содержат ошибки. Исправления и неоднозначности объяснены внутри ответов. Исторические размеры ключей и классификации не являются рекомендациями для практического применения.</p>'+report
page+='''<div class="toolbar"><div class="controls"><input id="search" type="search" placeholder="Поиск по вопросам и ответам…" aria-label="Поиск"><select id="filter" aria-label="Фильтр"><option value="all">Все вопросы</option><option value="lecture">С опорой на лекции</option><option value="outside">Вне лекций</option><option value="issue">Оговорки и ошибки</option></select><button id="expand">Развернуть найденные</button><button id="collapse">Свернуть все</button></div><p id="count" role="status" aria-live="polite"></p></div><section aria-label="Вопросы">'''+''.join(cards)+'''</section><p id="empty" hidden>Ничего не найдено. Попробуйте другое слово.</p><footer>Работает без интернета и библиотек. Для перехода к исходникам сохраните папку study рядом с папкой lec. Ответы открываются и без JavaScript; поиск и массовое сворачивание требуют JavaScript.</footer></main><script>
const cards=[...document.querySelectorAll('.card')],search=document.querySelector('#search'),filter=document.querySelector('#filter');
function apply(){const terms=search.value.toLowerCase().replaceAll('ё','е').trim().split(/\\s+/).filter(Boolean);let n=0;for(const c of cards){const mode=filter.value;const pass=(mode==='all'||mode==='lecture'&&c.dataset.supported==='1'||mode==='outside'&&c.dataset.supported==='0'||mode==='issue'&&c.dataset.issue==='1')&&terms.every(t=>c.dataset.search.includes(t)||c.id==='q'+t||c.querySelector('.num').textContent===t);c.hidden=!pass;n+=pass?1:0;}document.querySelector('#count').textContent='Показано '+n+' из '+cards.length+' · нумерация сохраняется при фильтрации';document.querySelector('#empty').hidden=n!==0;}
search.addEventListener('input',apply);filter.addEventListener('change',apply);document.querySelector('#expand').onclick=()=>cards.filter(c=>!c.hidden).forEach(c=>c.open=true);document.querySelector('#collapse').onclick=()=>{cards.forEach(c=>c.open=false);document.querySelectorAll('.variants').forEach(c=>c.open=false);};
function gotoHash(){const c=document.getElementById(location.hash.slice(1));if(c&&c.classList.contains('card')){search.value='';filter.value='all';apply();c.open=true;c.scrollIntoView({block:'start'});}}window.addEventListener('hashchange',gotoHash);apply();gotoHash();
</script></html>'''
(OUT/'crypto_final_test.html').write_text(page)
print(json.dumps(dict(questions=len(rows),with_lectures=supported,outside=len(rows)-supported,files=len(inventory),html_bytes=len(page.encode())),ensure_ascii=False))
