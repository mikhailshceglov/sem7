"""Copy the complete local source graph and export pressure-preserving handwriting.

Run once against the Obsidian vault. Compilation of the delivered project needs
neither Obsidian nor this script: all inputs are kept inside sources/ and assets/.
"""
from pathlib import Path
import base64
import hashlib
import json
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
VAULT = Path('/home/misha/obsidian/Obsidian Vault')
INV = json.loads(Path('/tmp/ml1_inventory.json').read_text())
for directory in ['sources/pdf', 'sources/notes', 'sources/images', 'sources/drawings',
                  'assets/drawings', 'assets/pdf', 'chapters', 'build', 'qa']:
    (ROOT / directory).mkdir(parents=True, exist_ok=True)

records = []
paths = sorted(set(INV['notes']) | {p for rr in INV['refs'].values()
                                      for r in rr for p in r['paths']})
counts = {}
for path in paths:
    p = Path(path)
    kind = {'.pdf': 'pdf', '.md': 'notes', '.png': 'images'}[p.suffix.lower()]
    counts[kind] = counts.get(kind, 0) + 1
    ident = {'pdf': 'p', 'notes': 'n', 'images': 'i'}[kind] + f'{counts[kind]:02d}'
    target = Path('sources') / kind / (ident + p.suffix.lower())
    shutil.copyfile(p, ROOT / target)
    rec = dict(id=ident, kind=kind, name=p.name, original=str(p.relative_to(VAULT)),
               path=str(target), sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    if p.suffix == '.md' and '```compressed-json' in p.read_text():
        drawing = Path('/tmp/ml1_drawings') / (p.stem + '.json')
        dest = Path('sources/drawings') / (ident + '.json')
        shutil.copyfile(drawing, ROOT / dest)
        rec['drawing'] = str(dest)
    records.append(rec)

by_name = {r['name']: r for r in records}
for rec in records:
    if rec['kind'] != 'notes':
        continue
    text = (ROOT / rec['path']).read_text()
    rec['links'] = []
    for link in re.findall(r'!?\[\[([^\]]+)\]\]', text):
        name = link.split('|')[0].split('#')[0]
        match = by_name.get(name) or by_name.get(name + '.md')
        if name and not match:
            raise ValueError(f'Unresolved attachment: {name}')
        if match:
            rec['links'].append(match['id'])

# The existing Obsidian plugin contains the renderer used to display these notes.
# Extract ONLY its pure freehand geometry function, never execute the plugin.
runtime = Path('/tmp/ml1_excalidraw_runtime.js').read_text()
a = runtime.index('function N(', runtime.index('55277:'))
b = runtime.index('var U=e(', a)
freehand = runtime[a:b]
sa = runtime.index('function sA(', b)
sb = runtime.index('},55841:', sa)
svgpath = runtime[sa:sb]
module = ('// Pure freehand geometry extracted from the installed Excalidraw renderer.\n'
          '// Excalidraw / Perfect Freehand, MIT licensed. Coordinates and pressure are unchanged.\n'
          + freehand + '\nconst g={easeOutSine:A=>Math.sin(A*Math.PI/2)};\n'
          + svgpath + '\nmodule.exports=sA;\n')
(ROOT / 'scripts/freehand.cjs').write_text(module)

# Resolve images referenced from the Excalidraw Markdown's Embedded Files section.
for rec in records:
    if 'drawing' not in rec:
        continue
    txt = (ROOT / rec['path']).read_text()
    embedded = {}
    for fid, name in re.findall(r'([0-9a-f]{40}):\s*\[\[([^\]]+)\]\]', txt):
        target = by_name[name]
        embedded[fid] = target['path']
    rec['embedded'] = embedded

(ROOT / 'sources/manifest.json').write_text(json.dumps(records, ensure_ascii=False, indent=2))
print(f'Copied {len(records)} source files: {counts}')
