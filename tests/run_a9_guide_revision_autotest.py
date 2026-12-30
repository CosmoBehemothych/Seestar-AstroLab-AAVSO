#!/usr/bin/env python3
"""Actual shipped guide controls: all 29 lessons × eight locale settings.
Checks approved original cover and teaching diagrams, locale labels and loadability,
safe technical language and explicit Tamazight fallback. No catalogue or upload.
"""
import json, os, re, pathlib, tempfile
from playwright.sync_api import sync_playwright
from capture_a9_guide_screens import startup,click,visible,route
ROOT=pathlib.Path(__file__).resolve().parents[1]
PWA=ROOT/'Source_and_Build/pwa_mobile_and_electron'
LANGS=('ru','en','es','de','fr','zh','cs','ber')
def main():
    edition='ux' if 'astrolab_ux_shell.js' in (PWA/'index.html').read_text(encoding='utf-8') else 'classic'
    ux=edition=='ux'; counts={}; errors=[]; evidence=[]; screenshots={}
    raw=(PWA/'astrolab_guide_revision.js').read_text(encoding='utf-8')
    data,_=json.JSONDecoder().raw_decode(raw.split('const data = ',1)[1])
    academy_caps,_=json.JSONDecoder().raw_decode(raw.split('const academyCaptions = ',1)[1])
    with sync_playwright() as pw:
        opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage','--mute-audio']}
        if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts)
        for lang in LANGS:
            c=b.new_context(viewport={'width':1366,'height':900},locale=lang,reduced_motion='reduce')
            c.route('https://**/*',lambda r:r.abort());c.route('http://**/*',lambda r:r.abort())
            p=c.new_page();p.set_default_timeout(12000);p.on('pageerror',lambda e: errors.append([lang,str(e)]))
            p.goto((PWA/'index.html').as_uri()+'?lang='+lang,wait_until='domcontentloaded')
            startup(p,ux,lang)
            assert p.evaluate("window.AstroLabGuideRevision?.edition")==edition
            if ux:route(p,'learn')
            rows=[]
            for kind,trigger,modal,stage,counter,prev,next_,close,total in (
                ('beginner','uxGuideStart' if ux else 'btnOpenBeginnerGuideTop','beginnerGuidePresentationModal','beginnerSlideStageContent','beginnerSlideCounterBadge','btnBeginnerPrevSlide','btnBeginnerNextSlide','btnCloseBeginnerGuideModal',21),
                ('graph','uxGuideGraphs' if ux else 'btnOpenGraphGuideTop','graphGuideModal','graphGuideStageContent','graphGuideCounterBadge','btnGraphGuidePrev','btnGraphGuideNext','btnAckGraphGuide',8)):
                click(p,trigger)
                dialog=p.locator('#'+modal)
                assert dialog.is_visible(),(lang,kind)
                tabs=dialog.locator('.beginner-slide-tab')
                assert tabs.count()==total
                for i in range(total):
                    tabs.nth(i).click()
                    assert 'active' in (tabs.nth(i).get_attribute('class') or '')
                    assert p.locator('#'+counter).inner_text().strip()==f'{i+1} / {total}'
                    slide=p.locator('#'+stage)
                    content=slide.inner_text().strip()
                    assert len(content)>=(50 if lang=='zh' else 100),(lang,kind,i,len(content))
                    # CJK characters convey more meaning per code point; also require the actual lesson structure.
                    assert slide.locator('.beginner-slide-BannerCallout').inner_text().strip(),(lang,kind,i,'empty callout')
                    assert slide.locator('.beginner-step-card').count()>=3,(lang,kind,i,'missing lesson steps')
                    assert slide.locator('h3').inner_text().strip()
                    # Exact owner-approved slide body, visual and link semantics.
                    # UX is the current release candidate; Classic's historical route text differs.
                    body_lang='en' if lang=='ber' else lang
                    row=data[kind][body_lang][i]
                    assert slide.locator('a').count()==0,(lang,kind,i,'bibliographic source link displayed')
                    assert slide.locator('.beginner-step-card').count()==len(row)-3,(lang,kind,i,'extra or missing lesson step')
                    if ux or kind=='graph':
                        norm=lambda v:' '.join(v.split()).casefold()
                        assert all(norm(phrase) in norm(content) for phrase in row[1:]),(lang,kind,i,'approved body mismatch')
                    expected_src=f'assets/academy_review/{body_lang}/'+(f'guide_b{i+1:02d}.jpg' if kind=='beginner' else f'graph_slide_{i+1}.png')
                    imgs=slide.locator('img')
                    assert imgs.count()==1,(lang,kind,i)
                    img=imgs.first
                    img.wait_for(state='visible')
                    p.wait_for_function("(s)=>[...document.querySelectorAll(s+' img')].every(x=>x.complete&&x.naturalWidth>0)",arg='#'+stage,timeout=10000)
                    src=img.get_attribute('src')
                    assert src==expected_src,(lang,kind,i,src)
                    assert img.get_attribute('alt')
                    screenshots[src]=screenshots.get(src,0)+1
                    if kind=='beginner':
                        expect_cap=academy_caps[body_lang][f'b{i+1:02}']
                        assert expect_cap in content,(lang,kind,i,'localized explanation missing')
                    else:
                        assert slide.locator('.graph-guide-visual-caption').count()==0,(lang,kind,i,'redundant caption')
                    if lang=='ber':
                        assert 'english (taglizit)' in content.casefold(),(lang,kind,i)
                    if lang in ('ru','en') and kind=='beginner' and i==12:
                        assert ('Радар' in content and 'оцен' in content) if lang=='ru' else ('Radar' in content and 'estimate' in content)
                    if lang in ('ru','en') and kind=='graph' and i==1:
                        assert 'FILT=TG' in content and 'TRANS=NO' in content and 'TRANS=YES' in content
                    if lang in ('ru','en') and kind=='graph' and i==6:
                        assert '65 535' in content or '65,535' in content
                    rows.append({'kind':kind,'lesson':i+1,'title':slide.locator('h3').inner_text(),'images':imgs.count()})
                click(p,prev);assert 'active' in (tabs.nth(total-2).get_attribute('class') or '')
                click(p,next_);assert 'active' in (tabs.nth(total-1).get_attribute('class') or '')
                click(p,close);assert not dialog.is_visible()
            counts[lang]=len(rows)
            evidence.append({'locale':lang,'body_language':lang if lang!='ber' else 'explicit current English fallback','lessons':rows})
            c.close()
        b.close()
    assert counts=={l:29 for l in LANGS},counts
    assert len(screenshots)==203 and all(v==(2 if '/en/' in k else 1) for k,v in screenshots.items()),screenshots
    assert not errors,errors
    result={'edition':edition,'lesson_counts':counts,'tested_screenshot_assets':screenshots,'errors':errors,'locales':evidence}
    custom_out=os.getenv('ASTROLAB_GUIDE_QA_OUT')
    if custom_out:
        out=pathlib.Path(custom_out)
    else:
        fd, name=tempfile.mkstemp(prefix='astrolab-a9-guide-qa-',suffix='.json')
        os.close(fd)
        out=pathlib.Path(name)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('A9_GUIDE_REVISION_PASS',json.dumps({'edition':edition,'lesson_counts':counts,'screenshots':len(screenshots)},ensure_ascii=False))
if __name__=='__main__':main()
