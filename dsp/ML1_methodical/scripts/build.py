"""Reflow course text without OCRing its mathematics or redrawing its figures.

Each mathematical/graphical region is a clipped vector fragment of its source
PDF. Other text is typeset by LuaLaTeX. The machine-readable coverage ledger
maps every source PDF page, text line, illustration and handwritten element.
"""
from pathlib import Path
from collections import Counter
import hashlib
import json
import math
import re
import subprocess
import fitz
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RECORDS = json.loads((ROOT / 'sources/manifest.json').read_text())
BY_NAME = {r['name']: r for r in RECORDS}
BY_ID = {r['id']: r for r in RECORDS}
LEDGER = {'pdf': {}, 'drawings': {}, 'images': {}, 'notes': {}}

CHAPTERS = [
 (1, 'Обзор задач машинного обучения', ['01_lection_2026_ml.pdf', 'lec1_МЛ1.md']),
 (2, 'Линейная регрессия и основы оптимизации', ['02_linreg_2026_full.pdf', 'lec2_МЛ1.md']),
 (3, 'Логистическая регрессия и классификация', ['03_logreg_2026_full.pdf']),
 (4, 'Регуляризация в линейных моделях', ['04_regs.pdf', 'lec4_МЛ1.md']),
 (5, 'Статистические свойства линейных моделей', ['lec_5.pdf', 'lec5_МЛ1.md']),
 (6, 'Статистические свойства моделей', ['Стат гипотезы и ОБОБЩ линрег.md']),
 (7, 'Статистика 2. Решающие деревья и GLM', ['decision_trees_complete.pdf', 'glm_complete 1.pdf']),
 (8, 'Статистические гипотезы', ['стат гипотезы.md']),
 (9, 'Градиентный бустинг и XGBoost', ['main.pdf', 'XGBoost 1.pdf']),
 (10, 'Работа с признаками, ансамбли и обучение без учителя', ['unsupervised.pdf', 'SHAP_value_TreeSHAP.md']),
 (11, 'Продвинутые темы классического ML. Временные ряды', ['10_ml_advanced.pdf', 'Временные Ряды.md']),
 (12, 'Нейронные сети', ['main_1.pdf']),
 (13, 'BatchNorm, Dropout и оптимизация', ['Томск-lec-1-2+BATCH_NORM.md']),
]

PDF_TITLES = {
 '01_lection_2026_ml.pdf': 'Обзор задач машинного обучения',
 '02_linreg_2026_full.pdf': 'Линейная регрессия и основы оптимизации',
 '03_logreg_2026_full.pdf': 'Логистическая регрессия и классификация',
 '04_regs.pdf': 'Регуляризация в линейных моделях',
 'lec_5.pdf': 'Статистические свойства линейных моделей',
 'decision_trees_complete.pdf': 'Решающие деревья',
 'glm_complete 1.pdf': 'Обобщённая модель линейной регрессии',
 'main.pdf': 'Градиентный бустинг', 'XGBoost 1.pdf': 'Вывод XGBoost',
 'unsupervised.pdf': 'Работа с признаками и обучение без учителя',
 '10_ml_advanced.pdf': 'Продвинутые темы классического ML',
 'main_1.pdf': 'Нейронные сети',
}

IMAGE_HEADINGS = {
 'Снимок экрана 2026-11-07 в 21.26.13.png': 'Проверка гипотез: записи с доски',
 'Снимок экрана 2026-11-07 в 22.11.10.png': 'Значим ли признак?',
 'Снимок экрана 2026-11-07 в 22.18.34.png': 'Пример: AB-тест',
 'Снимок экрана 2026-11-07 в 22.33.16.png': 'Обобщённая модель линейной регрессии',
 'Снимок экрана 2026-11-07 в 22.49.17.png': 'Асимптотические доверительные интервалы в GLM',
 'Снимок экрана — 2026-12-09 в 17.01.11.png': 'Постановка задачи',
 'Снимок экрана — 2026-12-09 в 17.04.03.png': 'Базовые модели',
 'Снимок экрана — 2026-12-09 в 17.08.54.png': 'Признаки',
 'Снимок экрана — 2026-12-09 в 17.23.37.png': 'Построение прогноза',
 'Снимок экрана — 2026-12-09 в 17.25.37.png': 'Прямая стратегия',
 'Снимок экрана — 2026-12-09 в 17.30.59.png': 'Гибридная стратегия',
 'Снимок экрана — 2026-12-09 в 17.34.00.png': 'Несколько рядов',
 'Снимок экрана — 2026-12-09 в 17.41.29.png': 'Оценка качества прогнозирования',
 'Снимок экрана — 2026-12-09 в 22.58.22.png': 'Кросс-валидация: расширяющееся окно',
 'Снимок экрана — 2026-12-09 в 23.06.42.png': 'Декомпозиция временных рядов',
 'Снимок экрана — 2026-12-09 в 23.08.23.png': 'STL-декомпозиция: идея LOESS',
}


def tex(text):
    replace = {'\\': r'\textbackslash{}', '&': r'\&', '%': r'\%', '$': r'\$',
               '#': r'\#', '_': r'\_', '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}',
               '^': r'\textasciicircum{}', '\u00ad': '', '\u037e': ';',
               '\u00a0': '~', '\u200b': '', '🔴': r'\textcolor{red}{\textbullet}',
               '→': r'\ensuremath{\to}', '≤': r'\ensuremath{\le}', '≥': r'\ensuremath{\ge}',
               '×': r'\ensuremath{\times}', 'β': r'\ensuremath{\beta}', 'α': r'\ensuremath{\alpha}',
               'θ': r'\ensuremath{\theta}', 'λ': r'\ensuremath{\lambda}',
               '∈': r'\ensuremath{\in}', '∑': r'\ensuremath{\sum}',
               '…': r'\ldots{}', '−': '-', '✓': r'\checkmark{}', '□': r'$\square$',
               '•': r'\textbullet{}', '▶': r'\ensuremath{\blacktriangleright}',
               '▸': r'\ensuremath{\blacktriangleright}', '◦': r'\ensuremath{\circ}',
               '–': '--', '—': '---', '\u2028': ' ', '\u2029': ' '}
    return ''.join(replace.get(c, c if ord(c) >= 32 or c in '\n\t' else '') for c in text)


def inline_markdown(s):
    # Protect native LaTeX math before escaping prose.
    tokens = []
    def protect(m):
        tokens.append(m.group())
        return f'ZZTOKEN{len(tokens)-1}ZZ'
    s = re.sub(r'\$[^$\n]+\$', protect, s)
    s = tex(s)
    s = re.sub(r'`([^`]+)`', lambda m: r'\texttt{' + m[1] + '}', s)
    s = re.sub(r'\*\*([^*]+)\*\*', lambda m: r'\textbf{' + m[1] + '}', s)
    s = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', lambda m: r'\emph{' + m[1] + '}', s)
    s = re.sub(r'==([^=]+)==', lambda m: r'\textbf{' + m[1] + '}', s)
    for i, value in enumerate(tokens):
        s = s.replace(f'ZZTOKEN{i}ZZ', value)
    return s


def union(rectangles):
    result = fitz.Rect(rectangles[0])
    for rect in rectangles[1:]:
        result |= fitz.Rect(rect)
    return result


def merge_intervals(intervals, gap=1.5):
    out = []
    for a, b in sorted(intervals):
        if out and a <= out[-1][1] + gap:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def overlap(a, b, slack=0):
    return a[0] < b[1] + slack and a[1] > b[0] - slack


def safe_span(span):
    s = span['text']
    if not s.strip() or s.strip() in ['•', '▶', '▸', '◦']:
        return True
    if any(ord(c) < 32 or 0xE000 <= ord(c) <= 0xF8FF for c in s):
        return False
    font = span['font']
    if re.search(r'Mono|Courier|Consolas|CMTT|cmtt', font, re.I):
        return False
    if re.search(r'^(?:CM|Cm|MS|LMRoman|Symbol)', font):
        return False
    if ('Italic' in font or 'Oblique' in font or font.startswith('SFSI')) and not re.search('[А-Яа-яЁё]{2}', s):
        return False
    return True


def line_tex(line):
    pieces = []
    for span in line['spans']:
        s = tex(span['text'])
        if not s:
            continue
        if re.search('Bold|SFSX|SFBX', span['font']):
            s = r'\textbf{' + s + '}'
        if 'Italic' in span['font'] or span['font'].startswith('SFSI'):
            s = r'\emph{' + s + '}'
        color = span.get('color', 0)
        if color not in (0, 0xFFFFFF) and span['text'].strip():
            rgb = ((color >> 16) & 255, (color >> 8) & 255, color & 255)
            if max(rgb) - min(rgb) > 35:
                s = r'\textcolor[RGB]{' + ','.join(map(str, rgb)) + '}{' + s + '}'
        pieces.append(s)
    return ''.join(pieces)


def analyze(page):
    w, h = page.rect.width, page.rect.height
    lines, ignored = [], []
    for bi, block in enumerate(page.get_text('dict')['blocks']):
        if block['type'] != 0:
            continue
        for li, line in enumerate(block['lines']):
            line = dict(line, block=bi, id=f'{bi}:{li}')
            line['text'] = ''.join(s['text'] for s in line['spans'])
            rect = fitz.Rect(line['bbox'])
            if not line['text'].strip() or rect.x0 > w or rect.x1 < 0 or rect.y0 > h or rect.y1 < 0:
                ignored.append(dict(id=line['id'], reason='outside page or empty'))
            elif rect.y0 > h - 25 and max(s['size'] for s in line['spans']) <= 6.5:
                ignored.append(dict(id=line['id'], reason='slide footer/navigation', text=line['text']))
            else:
                lines.append(line)
    # A real top-of-slide title, never assume the first body line is a heading.
    title_lines = [l for l in lines if l['bbox'][1] < 33 and max(s['size'] for s in l['spans']) >= 12]
    title = ' '.join(l['text'] for l in sorted(title_lines, key=lambda l: l['bbox'][1])).strip()
    title_ids = {l['id'] for l in title_lines}
    title_bottom = max((l['bbox'][3] for l in title_lines), default=0)
    body = [l for l in lines if l['id'] not in title_ids]
    graphic = []
    for index, drawing in enumerate(page.get_drawings()):
        r = fitz.Rect(drawing['rect'])
        if r.x0 >= w or r.x1 <= 0 or r.y0 >= h or r.y1 <= 0:
            continue
        if r.width * r.height > .94 * w * h:
            continue
        if r.y1 <= max(28, title_bottom + 1) and r.width > .85 * w:
            continue
        if r.y0 >= h - 9:
            continue
        if r.y0 > h - 25 and r.x0 > .60 * w and r.width < 20 and r.height < 12:
            continue
        # Beamer footer and header shadows are page furniture.
        if r.y0 > h - 14 or r.y1 < 1:
            continue
        graphic.append(dict(id='d'+str(index), rect=list(r), kind='vector', data=drawing))
    for i, image in enumerate(page.get_image_info(hashes=True)):
        r=fitz.Rect(image['bbox'])
        if r.x0 >= w or r.x1 <= 0 or r.y0 >= h or r.y1 <= 0:
            continue
        graphic.append(dict(id='i'+str(i), rect=list(image['bbox']), kind='image', digest=image['digest'].hex()))
    intervals = []
    # Parallel prose columns must retain their spatial reading order. Reflowing
    # their lines by y-coordinate would interleave two independent arguments.
    prose=[l for l in body if all(safe_span(s) for s in l['spans'])
           and l['bbox'][2]-l['bbox'][0]>30
           and max(s['size'] for s in l['spans'])>=8
           and len(re.findall(r'[А-Яа-яЁёA-Za-z]',l['text']))>=4]
    parallel_columns=False
    for j,left in enumerate(prose):
        for right in prose[j+1:]:
            a,b=fitz.Rect(left['bbox']),fitz.Rect(right['bbox'])
            vertical=min(a.y1,b.y1)-max(a.y0,b.y0)
            if vertical>.5*min(a.height,b.height) and (a.x1+12<b.x0 or b.x1+12<a.x0):
                parallel_columns=True
                break
        if parallel_columns:break
    if parallel_columns:
        boxes=[l['bbox'] for l in body]+[g['rect'] for g in graphic]
        intervals.append([min(r[1] for r in boxes)-1,max(r[3] for r in boxes)+1])
    code_blocks={l['block'] for l in body if any(re.search(r'Mono|Courier|Consolas|CMTT|cmtt',s['font'],re.I) for s in l['spans'])}
    for block in code_blocks:
        block_lines=[l for l in body if l['block']==block]
        intervals.append([min(l['bbox'][1] for l in block_lines)-1,
                          max(l['bbox'][3] for l in block_lines)+1])
    for l in body:
        if not all(safe_span(s) for s in l['spans']):
            intervals.append([l['bbox'][1] - 1.0, l['bbox'][3] + 1.0])
    intervals.extend([g['rect'][1] - 1.0, g['rect'][3] + 1.0] for g in graphic)
    intervals = merge_intervals(intervals)
    # Expand regions to whole text lines, including accents and matrix pieces.
    while True:
        expanded = [list(x) for x in intervals]
        for l in body:
            r = l['bbox']
            for band in expanded:
                if overlap([r[1], r[3]], band):
                    band[0] = min(band[0], r[1] - .6)
                    band[1] = max(band[1], r[3] + .6)
        expanded = merge_intervals(expanded)
        if expanded == intervals:
            break
        intervals = expanded
    strips = []
    assignments = {}
    for lo, hi in intervals:
        items = [l['bbox'] for l in body if overlap([l['bbox'][1], l['bbox'][3]], [lo, hi])]
        items.extend(g['rect'] for g in graphic if overlap([g['rect'][1] - .1, g['rect'][3] + .1], [lo, hi]))
        if not items:
            continue
        box = union(items)
        box = fitz.Rect(max(0, box.x0 - 2), max(0, min(lo, box.y0) - 1),
                        min(w, box.x1 + 2), min(h, max(hi, box.y1) + 1))
        ids = [l['id'] for l in body if overlap([l['bbox'][1], l['bbox'][3]], [lo, hi])]
        gids = [g['id'] for g in graphic if overlap([g['rect'][1] - .1, g['rect'][3] + .1], [lo, hi])]
        strips.append(dict(rect=list(box), lines=ids, graphics=gids))
        assignments.update({ident: 'strip' for ident in ids})
    for l in body:
        assignments.setdefault(l['id'], 'latex')
    signature = Counter()
    for l in body:
        for s in l['spans']:
            if s['text'].strip():
                key = ('text', s['font'], s['text'], tuple(round(v, 1) for v in s['bbox']))
                signature[key] += 1
    for g in graphic:
        if g['kind'] == 'image':
            signature[('image', tuple(round(v, 1) for v in g['rect']), g['digest'])] += 1
        else:
            d = g['data']
            signature[('vector', str(d['items']), str(d.get('fill')), str(d.get('color')), str(d.get('width')))] += 1
    return dict(title=title, title_lines=title_lines, body=body, graphics=graphic,
                strips=strips, assignments=assignments, ignored=ignored, signature=signature,
                parallel_columns=parallel_columns)


def normalize_pdf(rec):
    doc = fitz.open(ROOT / rec['path'])
    changed = 0
    # Remove only full-page background rectangle fills. Retain every text,
    # stroke, image, clip and non-background fill exactly as supplied.
    rect_re = re.compile(rb'(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s+re\s+f\b\*?')
    for page in doc:
        w, h = page.rect.width, page.rect.height
        for xref in page.get_contents():
            raw = doc.xref_stream(xref)
            def replace(m):
                nonlocal changed
                a, b, rw, rh = map(float, m.groups())
                if abs(rw-w) < .1 and abs(rh-h) < .1:
                    changed += 1
                    return re.sub(rb'f\*?$', b'n', m.group())
                return m.group()
            new = rect_re.sub(replace, raw)
            if new != raw:
                doc.update_stream(xref, new)
    path = Path('assets/pdf') / (rec['id'] + '.pdf')
    doc.save(ROOT / path, garbage=3, deflate=True)
    return doc, str(path), changed


def strip_tex(pdf_path, page_number, rect, page_rect, width_scale=1.104):
    r = fitz.Rect(rect)
    trim = [r.x0, page_rect.height-r.y1, page_rect.width-r.x1, r.y0]
    width = min(463, r.width * width_scale)
    height = width * r.height / max(r.width, .1)
    return (r'\Needspace{' + f'{min(690, height+12):.2f}' + r'bp}' + '\n'
            + r'\SourceStrip{' + pdf_path + '}{' + str(page_number) + '}{'
            + ' '.join(f'{x:.4f}bp' for x in trim) + '}{' + f'{width:.2f}' + '}\n')


def emit_pdf(rec):
    doc, normalized, backgrounds = normalize_pdf(rec)
    pages = [analyze(page) for page in doc]
    mapped = list(range(len(pages)))
    retained = []
    for i, page in enumerate(pages):
        j = i+1
        while j < len(pages) and pages[j]['title'] == page['title'] and page['title']:
            if page['signature'] <= pages[j]['signature']:
                mapped[i] = j
            j += 1
        if mapped[i] == i:
            retained.append(i)
    for i in range(len(mapped)-1, -1, -1):
        mapped[i] = mapped[mapped[i]]
    toc = sorted(doc.get_toc(), key=lambda x: x[2])
    topic_at = {}
    for level, title, pnum, *rest in toc:
        if level == 1:
            k = mapped[pnum-1]
            topic_at.setdefault(k, []).append(title)
    out = [r'\section{' + tex(PDF_TITLES[rec['name']]) + '}',
           r'\label{src:' + rec['id'] + '}',
           r'\SourceFile{' + tex(rec['name']) + '}{' + rec['id'].upper() + '}']
    page_ledger = []
    last_title = None
    for i in retained:
        page, plan = doc[i], pages[i]
        first=[]
        first.extend((s['rect'][1],'strip',s) for s in plan['strips'])
        first.extend((l['bbox'][1],'text',l) for l in plan['body'] if plan['assignments'][l['id']]=='latex')
        if first:
            _,kind,obj=min(first,key=lambda x:x[0])
            reserve=65
            if kind=='strip':
                r=fitz.Rect(obj['rect'])
                image=any(g['kind']=='image' and g['id'] in obj['graphics'] for g in plan['graphics'])
                reserve+=min(463,r.width*(1.6 if image else 1.104))*r.height/max(.1,r.width)
            out.append(r'\Needspace{'+f'{min(680,reserve):.2f}'+r'bp}')
        for topic in topic_at.get(i, []):
            if topic != plan['title']:
                out.append(r'\subsection{' + tex(topic) + '}')
        heading = plan['title']
        if heading and heading != last_title:
            if all(all(safe_span(s) for s in l['spans']) for l in plan['title_lines']):
                out.append(r'\subsubsection*{' + tex(heading) + '}')
            else:
                rect = union([l['bbox'] for l in plan['title_lines']])
                out.append(strip_tex(normalized, i+1, rect+(-1,-1,1,1), page.rect))
            last_title = heading
        elif not heading and i == 0:
            out.append(r'\subsubsection*{Сведения об источнике}')
        originals = [k+1 for k, value in enumerate(mapped) if value == i]
        pnums = str(originals[0]) if len(originals)==1 else ', '.join(map(str, originals))
        out.append(r'\SourceRef{' + rec['id'].upper() + '}{' + pnums + '}')
        chunks = []
        for strip in plan['strips']:
            chunks.append((strip['rect'][1], 'strip', strip))
        for line in plan['body']:
            if plan['assignments'][line['id']] == 'latex':
                chunks.append((line['bbox'][1], 'text', line))
        chunks.sort(key=lambda x:(round(x[0], 1), x[2].get('bbox', x[2].get('rect'))[0]))
        native_group = []
        def flush():
            if not native_group:
                return
            prev = None
            parts = []
            for l in native_group:
                text = line_tex(l)
                bullet = bool(re.match(r'^\s*(?:•|▶|▸|◦)', l['text']))
                if prev and (l['block'] != prev['block'] or bullet):
                    parts.append('\n\n')
                elif prev:
                    parts.append(' ')
                parts.append(text)
                prev = l
            out.append(''.join(parts) + '\n\par\smallskip')
            native_group.clear()
        for y, kind, obj in chunks:
            if kind == 'text':
                native_group.append(obj)
            else:
                flush()
                has_image=any(g['kind']=='image' and g['id'] in obj['graphics'] for g in plan['graphics'])
                out.append(strip_tex(normalized, i+1, obj['rect'], page.rect,1.6 if has_image else 1.104))
        flush()
        out.append('\n')
    for i, p in enumerate(pages):
        page_ledger.append(dict(page=i+1, represented_by_page=mapped[i]+1,
            mode='reflowed' if mapped[i]==i else 'incremental subset of later page',
            parallel_columns_preserved=p['parallel_columns'],
            title=p['title'], lines=[dict(id=l['id'], text=l['text'],
                mode=p['assignments'][l['id']], bbox=l['bbox']) for l in p['body']],
            title_line_ids=[l['id'] for l in p['title_lines']], strips=p['strips'], ignored=p['ignored'],
            graphics=[{k:v for k,v in g.items() if k!='data'} for g in p['graphics']]))
    LEDGER['pdf'][rec['id']] = dict(name=rec['name'], pages=len(doc), retained=len(retained),
        merged=len(doc)-len(retained), background_rectangles_removed=backgrounds, coverage=page_ledger)
    print(rec['name'],len(doc),'pages ->',len(retained),'content frames',flush=True)
    return '\n'.join(out)


def scene_geometry(rec):
    scene = json.loads((ROOT / rec['drawing']).read_text())
    result = []
    bounds = json.loads((ROOT / 'assets/drawings' / (rec['id']+'-bounds.json')).read_text())
    for e in scene['elements']:
        if e.get('isDeleted'):
            continue
        if e.get('points'):
            pts = [(e['x']+p[0]-bounds['x0'],e['y']+p[1]-bounds['y0']) for p in e['points']]
            x0,y0 = map(min, zip(*pts));x1,y1 = map(max, zip(*pts))
        else:
            x0,y0=e['x']-bounds['x0'],e['y']-bounds['y0']; x1,y1=x0+e['width'],y0+e['height']
        result.append(dict(id=e['id'], type=e['type'], bbox=[x0-5,y0-5,x1+5,y1+5]))
    return bounds, result


def choose_cuts(lo, hi, goal, elements, axis):
    cuts = [lo]
    while hi-cuts[-1] > goal*1.14:
        target = cuts[-1]+goal
        candidates = range(int(target-goal*.17), min(int(target+goal*.12),int(hi-120)), 3)
        def cost(cut):
            active = [e for e in elements if e['bbox'][axis]<cut<e['bbox'][axis+2]]
            return (sum((e['bbox'][3-axis]-e['bbox'][1-axis]) if axis==0
                        else (e['bbox'][2]-e['bbox'][0]) for e in active)
                    + abs(cut-target)*.08)
        best = min(candidates, key=cost)
        cuts.append(best)
    cuts.append(hi)
    return cuts


def emit_drawing(rec):
    svg = ROOT / 'assets/drawings' / (rec['id']+'.svg')
    original = fitz.open(svg)
    data = original.convert_to_pdf()
    pdf = fitz.open('pdf',data)
    path = 'assets/drawings/'+rec['id']+'.pdf'
    pdf.save(ROOT/path, garbage=3, deflate=True)
    page = pdf[0]
    bounds, elements = scene_geometry(rec)
    # SVG CSS pixels are converted by MuPDF at 0.75 PDF points per pixel.
    sx=page.rect.width/(bounds['x1']-bounds['x0'])
    sy=page.rect.height/(bounds['y1']-bounds['y0'])
    full_w=bounds['x1']-bounds['x0']; full_h=bounds['y1']-bounds['y0']
    out = [r'\clearpage',r'\section{Рукописный конспект}',r'\label{src:'+rec['id']+'}',
           r'\SourceFile{'+tex(rec['name'])+'}{'+rec['id'].upper()+'}',
           r'\subsection*{Общий вид}',
           r'\noindent Исходное расположение записей. Далее приведены увеличенные фрагменты; соседние фрагменты перекрываются по краям.\par',
           r'\SourceOverview{'+path+'}']
    tiles = []
    ycuts=choose_cuts(0,full_h,1700,elements,1)
    for row,(ya,yb) in enumerate(zip(ycuts,ycuts[1:]),1):
        lo=max(0,ya-40); hi=min(full_h,yb+40)
        active=[e for e in elements if overlap([e['bbox'][1],e['bbox'][3]],[lo,hi])]
        if not active:continue
        xa=max(0,min(e['bbox'][0] for e in active)-12)
        xb=min(full_w,max(e['bbox'][2] for e in active)+12)
        xcuts=choose_cuts(xa,xb,1500,active,0)
        for col,(xlo,xhi) in enumerate(zip(xcuts,xcuts[1:]),1):
            xlo=max(0,xlo-45);xhi=min(full_w,xhi+45)
            rect=fitz.Rect(xlo*sx,lo*sy,xhi*sx,hi*sy)
            identifiers=[e['id'] for e in active if overlap([e['bbox'][0],e['bbox'][2]],[xlo,xhi])]
            if not identifiers:continue
            tiles.append(dict(row=row,col=col,rect=list(rect),elements=identifiers))
            trim=[rect.x0,page.rect.height-rect.y1,page.rect.width-rect.x1,rect.y0]
            out.extend([r'\clearpage',r'\subsection*{Фрагмент '+str(row)+'.'+str(col)+'}',
                r'\SourceRef{'+rec['id'].upper()+'}{'+f'{row}.{col}'+'}',
                r'\SourceTile{'+path+'}{'+' '.join(f'{n:.4f}bp' for n in trim)+'}'])
    all_ids={e['id'] for e in elements}
    covered={ident for tile in tiles for ident in tile['elements']}
    assert all_ids <= covered,(rec['name'],all_ids-covered)
    LEDGER['drawings'][rec['id']]=dict(name=rec['name'],elements=len(elements),
        freehand=sum(e['type']=='freedraw' for e in elements),tiles=tiles,
        full_vector_svg='assets/drawings/'+rec['id']+'.svg',full_vector_pdf=path,
        all_elements_in_overview=True)
    out.append(r'\clearpage')
    print(rec['name'],len(elements),'elements;',len(tiles),'detail tiles',flush=True)
    return '\n'.join(out)


def image_tex(name):
    rec=BY_NAME[name]
    LEDGER['images'].setdefault(rec['id'],dict(name=name,uses=0))['uses']+=1
    with Image.open(ROOT/rec['path']) as im:
        image_height=min(510,463*im.height/im.width)
    heading = (r'\Needspace{'+f'{image_height+65:.2f}'+r'bp}'+'\n'
               +r'\subsection{' + tex(IMAGE_HEADINGS[name]) + '}\n') if name in IMAGE_HEADINGS else ''
    return heading + r'\SourceImage{'+rec['path']+'}{'+rec['id'].upper()+'}'


def markdown_body(text, heading_level=1):
    text=re.sub(r'!\[\[([^\]]+)\]\]',r'\n\nZZIMAGE\1ZZEND\n\n',text)
    lines=text.splitlines(); out=[];i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line:
            out.append('');i+=1;continue
        if line.startswith('ZZIMAGE') and line.endswith('ZZEND'):
            out.append(image_tex(line[7:-5]));i+=1;continue
        if line=='$$':
            j=i+1
            while j<len(lines) and lines[j].strip()!='$$':j+=1
            formula='\n'.join(lines[i+1:j])
            out.append('\\begin{adjustbox}{max width=\\linewidth}\n$\\displaystyle\n'+formula+'\n$\n\\end{adjustbox}\\par\\smallskip')
            i=j+1;continue
        if line.startswith('|'):
            rows=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                row=lines[i].strip().strip('|').split('|')
                if not all(re.fullmatch(r'\s*[-:]+\s*',x) for x in row):rows.append(row)
                i+=1
            out.extend([r'\begin{center}\begin{tabularx}{\linewidth}{'+('X'*len(rows[0]))+'}',r'\toprule'])
            for j,row in enumerate(rows):
                out.append(' & '.join(inline_markdown(x.strip()) for x in row)+r' \\')
                if j==0:out.append(r'\midrule')
            out.extend([r'\bottomrule\end{tabularx}\end{center}']);continue
        match=re.match(r'^(#{1,6})\s+(.*)',line)
        if match:
            depth=min(3,heading_level+len(match[1])-1)
            cmd=['section','subsection','subsubsection'][depth-1]
            out.append('\\'+cmd+'*{'+inline_markdown(match[2])+'}');i+=1;continue
        if line=='---':
            out.append(r'\medskip\hrule\medskip');i+=1;continue
        if re.match(r'^[-*]\s',line):
            out.append(r'\noindent\textbullet\enspace '+inline_markdown(line[2:])+r'\par\smallskip')
        else:
            out.append(inline_markdown(line)+r'\par\smallskip')
        i+=1
    return '\n'.join(out)


def emit_note(rec):
    LEDGER['notes'][rec['id']]=dict(name=rec['name'], mode='full scene' if 'drawing' in rec else 'full markdown',
                                    image_links=[x for x in rec.get('links',[]) if BY_ID[x]['kind']=='images'])
    if 'drawing' in rec:
        return emit_drawing(rec)
    title=rec['name'][:-3]
    return '\n'.join([r'\section{'+tex(title)+'}',r'\label{src:'+rec['id']+'}',
        r'\SourceFile{'+tex(rec['name'])+'}{'+rec['id'].upper()+'}',markdown_body((ROOT/rec['path']).read_text(),2)])


def main():
    index=(ROOT/BY_NAME['Main_МЛ1.md']['path']).read_text()
    progress=index.split('# ==Прогресс==',1)[1]
    main_segments=re.split(r'==lec(\d+)==',progress)
    intros={int(main_segments[j]):main_segments[j+1] for j in range(1,len(main_segments),2)}
    for number,title,files in CHAPTERS:
        out=[r'\chapter{'+tex(title)+'}',r'\label{lec:'+str(number)+'}']
        # Keep the brief topic/date comments from Main, map its embeds to the
        # complete following sections rather than repeating all attachments.
        intro=intros[number]
        intro=re.sub(r'!?\[\[[^\]]+\]\]','',intro)
        intro=intro.replace('...преза...','Презентация на главной странице не прикреплена.')
        intro='\n'.join(line for line in intro.splitlines() if line.strip() and line.strip() not in ['-', '- построение дов интервалов'])
        if intro.strip():out.append(r'{\small\color{muted}'+markdown_body(intro,3)+'}')
        for name in files:
            rec=BY_NAME[name]
            out.append(emit_pdf(rec) if rec['kind']=='pdf' else emit_note(rec))
        (ROOT/'chapters'/f'{number:02d}.tex').write_text('\n'.join(out))
    admin=index.split('# ==Прогресс==',1)[0]
    admin=admin.replace('[[стат гипотезы]]',r'См. главу $8$.')
    # Convert Obsidian task markers without changing the scores or status.
    admin=admin.replace('- [x]',r'$\boxtimes$').replace('- [ ]',r'$\square$')
    admin=admin.replace('https://lk.dataschool.yandex.ru/courses/2026-autumn/18.1846-machine-learning-1/',
        'Личный кабинет: ML-1, ШАД, осень 2026.')
    appendix=[r'\appendix',
        r'\titleformat{\chapter}[display]{\sffamily\bfseries\color{accent}}{\large Приложение \thechapter}{8pt}{\LARGE}',
        r'\renewcommand{\chaptermark}[1]{\markboth{Приложение \thechapter}{}}',
        r'\chapter{Главная страница курса}',r'\label{src:'+BY_NAME['Main_МЛ1.md']['id']+'}',
        r'\SourceFile{Main\_МЛ1.md}{'+BY_NAME['Main_МЛ1.md']['id'].upper()+'}',
        r'{\footnotesize\url{https://lk.dataschool.yandex.ru/courses/2026-autumn/18.1846-machine-learning-1/}\par}',markdown_body(admin)]
    LEDGER['notes'][BY_NAME['Main_МЛ1.md']['id']]=dict(name='Main_МЛ1.md',mode='admin appendix and chapter introductions')
    appendix.extend([r'\chapter{Указатель источников}',r'\label{source-index}',
        r'Нумерация лекций следует главной странице курса. Внутренняя нумерация и даты исходных презентаций сохранены в источниках; они могут отличаться от номеров глав.\par\medskip'])
    for number,title,files in CHAPTERS:
        appendix.append(r'\section*{Лекция '+str(number)+'. '+tex(title)+'}')
        for name in files:
            rec=BY_NAME[name]
            what=''
            if rec['kind']=='pdf':
                item=LEDGER['pdf'][rec['id']];what=f"{item['pages']} стр.; {item['retained']} полных состояний содержания."
            elif 'drawing' in rec:
                item=LEDGER['drawings'][rec['id']];what=f"{item['elements']} элементов; общий вид и {len(item['tiles'])} увеличенных фрагментов."
            else:what='Полный текст и все вложенные изображения.'
            appendix.append(r'\noindent\hyperref[src:'+rec['id']+']{'+rec['id'].upper()+' --- '+tex(name)+'}. '+tex(what)+r'\par\smallskip')
    appendix.extend([r'\section*{Изображения}',r'Все 63 исходных PNG сохранены без изменения разрешения и содержимого. Их коды приводятся под соответствующими изображениями. Изображения, вложенные в Excalidraw, включены также внутрь векторных конспектов.'])
    (ROOT/'chapters/appendix.tex').write_text('\n'.join(appendix))
    # Images inside the drawing scenes count as uses in addition to note embeds.
    for rec in RECORDS:
        if 'drawing' in rec:
            for path in rec['embedded'].values():
                image=next(r for r in RECORDS if (ROOT/r['path']).resolve()==(ROOT/path).resolve())
                LEDGER['images'].setdefault(image['id'],dict(name=image['name'],uses=0))['uses']+=1
    LEDGER['summary']=dict(pdf_files=len(LEDGER['pdf']),pdf_pages=sum(x['pages'] for x in LEDGER['pdf'].values()),
        retained_frames=sum(x['retained'] for x in LEDGER['pdf'].values()),
        images=len(LEDGER['images']),notes=len(LEDGER['notes']),drawings=len(LEDGER['drawings']),
        handwritten_elements=sum(x['elements'] for x in LEDGER['drawings'].values()))
    (ROOT/'coverage.json').write_text(json.dumps(LEDGER,ensure_ascii=False,indent=2))
    print(json.dumps(LEDGER['summary'],ensure_ascii=False),flush=True)


if __name__=='__main__':
    main()
