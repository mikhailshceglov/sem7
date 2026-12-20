"""Check source integrity and independently audit source-to-book coverage."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import re
import sys
import fitz

ROOT=Path(__file__).resolve().parents[1]
records=json.loads((ROOT/'sources/manifest.json').read_text())
coverage=json.loads((ROOT/'coverage.json').read_text())
report={'checks':{},'issues':[]}

def check(name, condition, details=None):
    report['checks'][name]={'passed':bool(condition),'details':details}
    if not condition:report['issues'].append(name)

changed=[]
for rec in records:
    file=ROOT/rec['path']
    if hashlib.sha256(file.read_bytes()).hexdigest()!=rec['sha256']:
        changed.append(rec['id'])
check('all_85_original_files_byte_identical',len(records)==85 and not changed,changed)

total_pages=0; text_diffs=[]; image_diffs=[]; missing_lines=[]; bad_clips=[]
for rec in records:
    if rec['kind']!='pdf':continue
    source=fitz.open(ROOT/rec['path'])
    derivative=fitz.open(ROOT/'assets/pdf'/f"{rec['id']}.pdf")
    ledger=coverage['pdf'][rec['id']]['coverage']
    total_pages+=len(source)
    if len(source)!=len(ledger) or len(source)!=len(derivative):
        report['issues'].append('page count: '+rec['id'])
    for i,(a,b,entry) in enumerate(zip(source,derivative,ledger)):
        # Check every character, font, size and position, including mathematics.
        def spans(page):
            return [(s['text'],s['font'],s['size'],s['bbox'])
                    for block in page.get_text('dict')['blocks'] if block['type']==0
                    for line in block['lines'] for s in line['spans']]
        if spans(a)!=spans(b):text_diffs.append([rec['id'],i+1])
        def images(page):
            return [(x['bbox'],x['width'],x['height'],x['digest'].hex())
                    for x in page.get_image_info(hashes=True)]
        if images(a)!=images(b):image_diffs.append([rec['id'],i+1])
        # Re-extract the original PDF independently: every text line must be
        # accounted for, including explicit title/furniture classifications.
        actual=set()
        for bi,block in enumerate(a.get_text('dict')['blocks']):
            if block['type']==0:
                actual.update(f'{bi}:{li}' for li,_ in enumerate(block['lines']))
        accounted={x['id'] for x in entry['lines']}|set(entry['title_line_ids'])|{x['id'] for x in entry['ignored']}
        if actual!=accounted:missing_lines.append([rec['id'],i+1,sorted(actual-accounted)])
        target=entry['represented_by_page']
        if not 1<=target<=len(source) or ledger[target-1]['mode']!='reflowed':
            report['issues'].append(f'invalid page mapping: {rec["id"]}/{i+1}')
        for strip in entry['strips']:
            clip=fitz.Rect(strip['rect'])
            if clip.is_empty or clip.x0<-.01 or clip.y0<-.01 or clip.x1>a.rect.width+.01 or clip.y1>a.rect.height+.01:
                bad_clips.append([rec['id'],i+1,list(clip)])
            for line in entry['lines']:
                if line['id'] in strip['lines']:
                    box=fitz.Rect(line['bbox'])&a.rect
                    if not (clip+(-.01,-.01,.01,.01)).contains(box):
                        bad_clips.append([rec['id'],i+1,'cut line',line['id']])
check('all_929_source_pages_accounted_for',total_pages==929,total_pages)
check('all_original_math_and_text_geometry_unchanged',not text_diffs,text_diffs)
check('all_original_PDF_images_and_resolutions_unchanged',not image_diffs,image_diffs)
check('every_original_PDF_text_line_accounted_for',not missing_lines,missing_lines[:20])
check('all_vector_fragments_have_valid_complete_clips',not bad_clips,bad_clips[:20])

png_ids={r['id'] for r in records if r['kind']=='images'}
check('all_63_PNGs_used',png_ids==set(coverage['images']),sorted(png_ids-set(coverage['images'])))
note_ids={r['id'] for r in records if r['kind']=='notes'}
check('all_10_notes_used',note_ids==set(coverage['notes']))

scene_issues=[];element_count=0;freehand_count=0
for rec in records:
    if 'drawing' not in rec:continue
    scene=json.loads((ROOT/rec['drawing']).read_text())
    active=[e for e in scene['elements'] if not e.get('isDeleted')]
    element_count+=len(active);freehand_count+=sum(e['type']=='freedraw' for e in active)
    ledger=coverage['drawings'][rec['id']]
    ids={e['id'] for e in active}
    tile_ids={x for tile in ledger['tiles'] for x in tile['elements']}
    svg=(ROOT/ledger['full_vector_svg']).read_text()
    paths=len(re.findall(r'<path\b',svg))
    if ids!=tile_ids or paths!=sum(e['type']=='freedraw' for e in active):
        scene_issues.append(rec['id'])
check('all_8173_handwritten_scene_elements_exported',element_count==8173 and not scene_issues,
      {'elements':element_count,'freehand_strokes':freehand_count,'issues':scene_issues})

pdf=ROOT/'build/main.pdf'
if pdf.exists():
    doc=fitz.open(pdf)
    text='\n'.join(page.get_text() for page in doc)
    missing_images=[r['id'] for r in records if r['kind']=='images' and
                    not any(r['id'] in x.get('links',[]) for x in records if 'drawing' in x) and
                    'Изображение '+r['id'].upper() not in text]
    check('all_standalone_PNG_captions_present_in_final_PDF',not missing_images,missing_images)
    check('all_13_chapters_in_final_bookmarks',sum(level==1 and re.match(r'\d+ ',title) is not None
        for level,title,page in doc.get_toc())==13,doc.get_toc()[:5])
    check('final_PDF_no_replacement_characters','\ufffd' not in text)
    check('final_PDF_no_unresolved_source_refs','??' not in text)
    report['final_pdf']={'pages':len(doc),'bytes':pdf.stat().st_size,'bookmarks':len(doc.get_toc())}
    log=(ROOT/'build/main.log').read_text(errors='replace')
    missing=re.findall(r'Missing character:[^\n]+',log)
    overfull=re.findall(r'Overfull \\[hv]box[^\n]+',log)
    check('final_compilation_no_missing_glyphs',not missing,missing[:20])
    report['typesetting_warnings']=overfull

(ROOT/'qa/verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,ensure_ascii=False,indent=2))
if report['issues']:sys.exit(1)
