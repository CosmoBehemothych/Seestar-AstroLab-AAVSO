#!/usr/bin/env python3
"""Idempotently integrate the approved educational presentation revision.
Works on both Classic and UX exact source trees; does not touch science logic.
Run after applying any other engine patches. Recompute the release manifest
only after generating the current-edition screenshot assets.
"""
from pathlib import Path
import argparse
ROOT=Path(__file__).resolve().parents[1]
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--root',type=Path,default=ROOT)
    a=ap.parse_args()
    p=a.root/'Source_and_Build/pwa_mobile_and_electron'
    m=p/'astrolab_guide_revision.js'
    if not m.exists(): raise SystemExit('guide revision module missing')
    f=p/'index.html'; s=f.read_text(encoding='utf-8')
    anchor='<script src="astrolab_engine_bridge.js?v=1.6.0-alpha"></script>'
    # Other integrated builds may bump the cache-buster query string.
    import re
    if 'astrolab_guide_revision.js' not in s:
        match=re.search(r'<script src="astrolab_engine_bridge\.js[^"]*"></script>',s)
        assert match,'engine script not found'
        s=s[:match.start()]+'<script src="astrolab_guide_revision.js?v=1.6.0-alpha.9"></script>\n  '+s[match.start():]
        f.write_text(s,encoding='utf-8')
    f=p/'astrolab_engine_bridge.js'; s=f.read_text(encoding='utf-8')
    for mode, marker, pack in [
        ('beginner','  let _activeBeginnerSlideIdx = 0;','BEGINNER_PRESENTATION_7LANG'),
        ('graph','  let _activeGraphSlideIdx = 0;','GRAPH_GUIDE_8LANG')
    ]:
        hook=f'  window.AstroLabGuideRevision?.{mode}({pack});'
        if hook not in s:
            assert s.count(marker)==1, marker
            s=s.replace(marker,hook+'\n\n'+marker)
    # Slides without a right-side visual should use available width rather than
    # a blank grid column. The original slide UI is otherwise unchanged.
    old='      if (slide.table) {\n        stageEl.innerHTML ='
    new='      if (slide.table || !rightHtml) {\n        stageEl.innerHTML ='
    if new not in s:
        assert s.count(old)==1, 'beginner renderer layout anchor changed'
        s=s.replace(old,new)
    f.write_text(s,encoding='utf-8')
    print('GUIDE_REVISION_INTEGRATED')
if __name__=='__main__':main()
