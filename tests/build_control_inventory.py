#!/usr/bin/env python3
"""Static click inventory, NOT proof of functional coverage or execution.
Use optional candidate tree and CI logs to supplement, never infer PASS by reference.
"""
import argparse,csv,hashlib,json,pathlib,re
p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
ui=a.source/'Source_and_Build/pwa_mobile_and_electron'; tests=a.source/'tests'; keys={}
for f in ui.glob('*.js'):
    if f.name not in ('astrolab_view_template.js','astrolab_engine_bridge.js','astrolab_ux_shell.js','astrolab_ux_guidance.js'):continue
    txt=f.read_text(encoding='utf-8').replace('\\n','\n').replace('\\"','"').replace("\\'","'")
    for elem,id in re.findall(r'<(button|input|select|summary|a|div|nav)\b[^>]*\bid=[\"\']([^\"\']+)[\"\']',txt):
        if elem not in ('button','input','select','summary','a') and not re.match(r'btn|chk|uxg|uxNav',id,re.I):continue
        if any(c in id for c in ('{','}','\\',' ')):continue
        keys.setdefault(id,[elem.upper(),f.name])
# Data-only original inventory: same 261 ID/type pairs, no internal report text.
base=(tests/'baseline_control_ids.json').read_bytes()
assert hashlib.sha256(base).hexdigest()=='a6ddf202fb02b8f77c3f38ebedadf6603ea167aff13f2c84777ca2c72af98e33', 'Baseline control inventory checksum mismatch'
rows=json.loads(base)
assert len(rows)==261 and len({row[0] for row in rows})==261, 'Baseline inventory incomplete'
for id,typ in rows:keys.setdefault(id,[typ,'baseline DOM inventory'])
for f in ui.glob('astrolab_ux*.js'):
    txt=f.read_text()
    for kind,id in re.findall(r'element\(\s*["\'](button|input|select|summary|a)["\']\s*,\s*["\']([^"\']+)["\']',txt):keys.setdefault(id,[kind.upper(),f.name])
    for id in re.findall(r'(?:button|makeGuide)\(\s*["\'](ux[^"\']+)["\']',txt):keys.setdefault(id,['BUTTON',f.name])
    for id in re.findall(r'tile\([^,]+,\s*["\'](ux[^"\']+)["\']',txt):keys.setdefault(id,['BUTTON',f.name])
    for route in ('home','radar','session','lab','fits','observations','learn','settings'):
        if 'uxNav-'+route in txt or 'uxNav-' in txt:keys.setdefault('uxNav-'+route,['BUTTON',f.name])
        if 'uxgSearch-' in txt:keys.setdefault('uxgSearch-'+route,['BUTTON',f.name])
    for id in re.findall(r'[\"\'](uxg(?:Tour|Search|Link|Update|Basic|Pro|Check|Release)[A-Za-z0-9_-]*|ux(?:Nav|Route)-[A-Za-z0-9_]+)[\"\']',txt):keys.setdefault(id,['DYNAMIC',f.name])
# Explicitly inventory the four new floating graph resize controls.
engine=(ui/'astrolab_engine_bridge.js').read_text(encoding='utf-8')
for id in re.findall(r'\bsizeButton\(\s*["\'](fitsFrameWidget(?:Shrink|Grow|ResetSize))["\']',engine):
    keys.setdefault(id,['BUTTON','astrolab_engine_bridge.js'])
if re.search(r'\.id\s*=\s*["\']fitsFrameWidgetResizeGrip["\']',engine):
    keys.setdefault('fitsFrameWidgetResizeGrip',['BUTTON','astrolab_engine_bridge.js'])
# Three mode-aware scale selectors; reference remains non-evidence of PASS.
for id in ('lcMagnitudeScaleOwn','lcMagnitudeScaleCombined','fpMagnitudeScaleSelect'):
    if id in engine:keys.setdefault(id,['SELECT','astrolab_engine_bridge.js'])
script_files=[*tests.glob('run_*'),*pathlib.Path(__file__).parent.glob('run_ux_*_autotest.py')]
script_contents={x.name:x.read_text(errors='replace') for x in script_files if x.is_file()}
with a.output.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['control_id','kind','source','literal_references_NOT_EVIDENCE','UX_V2_RESULT','reason'])
    for id,(typ,source) in sorted(keys.items()):
        hits=[file for file,txt in script_contents.items() if re.search(r'(?<![A-Za-z0-9_-])'+re.escape(id)+r'(?![A-Za-z0-9_-])',txt)]
        w.writerow([id,typ,source,';'.join(hits),'NOT TESTED','literal reference only; execution and assertion evidence required' if hits else 'no literal reference; may be shared dynamic handler, needs independent evidence'])
print('CONTROL_INVENTORY',len(keys))
