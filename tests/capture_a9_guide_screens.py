#!/usr/bin/env python3
"""Capture actual AstroLab UI on the current checkout (UX or Classic).
Only a synthetic per-frame CSV/native chooser fixture is used; external
requests are blocked. Assets are JPEGs derived from real rendered screenshots,
never from a prototype or generated/retouched UI. No upload or file export.
"""
import argparse, datetime, hashlib, io, json, os, pathlib, shutil, subprocess, tempfile
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
PWA=pathlib.Path('Source_and_Build/pwa_mobile_and_electron')
HEADER='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR'
def csv_fixture(index):
    jd=2461300.1+index/1440
    end=jd+10/86400
    dt=datetime.datetime.fromtimestamp((jd-2440587.5)*86400,datetime.timezone.utc)
    dt_end=dt+datetime.timedelta(seconds=10)
    fmt=lambda x:x.strftime('%Y.%m.%d %H:%M:%S')
    def row(n,role,ra,dec,ref,m):return ','.join(map(str,[n,role,ra,dec,4,ref,m,.03,100,100,'10s',fmt(dt),f'{jd:.9f}','',fmt(dt_end),f'{end:.9f}','','true',100]))
    return '\n'.join([HEADER]+[row('','reference star',150+i,56,m,m-.02) for i,m in enumerate([10,11,12,13])]+[row('W UMa','Non-reference star',145.939,55.953,'/',8.2+.025*index)])
def open_control(p,id):
    x=p.locator('#'+id)
    assert x.count()==1,id
    for _ in range(8):
        if x.is_visible():break
        opts=x.locator("xpath=ancestor::details[not(@open)]").all()[::-1]
        for d in opts:
            s=d.locator(':scope > summary')
            if s.is_visible():s.click();break
        else:break
    return x
def click(p,id):open_control(p,id).click()
def visible(p,id):return p.locator('#'+id).count()==1 and p.locator('#'+id).is_visible()
def route(p,r):
    click(p,'uxNav-'+r)
    p.wait_for_function('(r)=>window.AstroLabUXShell.currentRoute===r',arg=r)
def stage(p,n):
    if p.evaluate('window.AstroLabUXSession.currentStep')!=n:click(p,'uxStep-'+str(n))
    p.wait_for_function('(n)=>window.AstroLabUXSession.currentStep===n && window.AstroLabUXShell.currentRoute==="session"',arg=n)
def startup(p,ux,lang):
    if visible(p,'splashLangSelect'):
        p.locator('#splashLangSelect').select_option(lang)
    if visible(p,'btnCloseSplash'):click(p,'btnCloseSplash')
    if p.locator('#splashModal').count():p.locator('#splashModal').wait_for(state='hidden',timeout=15000)
    if ux:
        p.wait_for_function('!!window.AstroLabUXShell&&!!window.AstroLabUXSession')
        if visible(p,'uxgTourSkip'):click(p,'uxgTourSkip')
    if p.locator('html').get_attribute('lang')!=lang:
        if ux:route(p,'settings')
        else:click(p,'btnSettingsGear')
        p.locator('#langSelect').select_option(lang)
        if not ux:click(p,'btnSettingsGear')
    p.wait_for_function('(l)=>document.documentElement.lang===l',arg=lang)
def close_warnings(p):
    for _ in range(5):
        top=p.evaluate("""()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal'],['criticalMismatchModal','btnAckCriticalMismatchModal']].filter(([id])=>document.getElementById(id)?.classList.contains('open')).at(-1)""")
        if not top:break
        if not visible(p,top[1]):break
        click(p,top[1]);p.locator('#'+top[0]).wait_for(state='hidden')
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=pathlib.Path,default=ROOT)
    parser.add_argument('--assets',type=pathlib.Path,default=None)
    parser.add_argument('--languages',nargs='+',default=['ru','en'])
    a=parser.parse_args();root=a.root.resolve(); src=root/PWA
    ux='astrolab_ux_shell.js' in (src/'index.html').read_text(encoding='utf-8')
    edition='ux' if ux else 'classic'
    dest=a.assets.resolve() if a.assets else src/'assets'
    dest.mkdir(parents=True,exist_ok=True)
    evidence=[];errors=[]
    try:rev=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
    except Exception:rev='not a git checkout'
    with tempfile.TemporaryDirectory(prefix='astrolab-guide-capture-') as tmp,sync_playwright() as pw:
        app=pathlib.Path(tmp)/'pwa';shutil.copytree(src,app)
        opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage','--mute-audio']}
        if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts)
        for lang in a.languages:
            c=b.new_context(viewport={'width':1366,'height':900},locale=lang,reduced_motion='reduce',device_scale_factor=1)
            c.route('https://**/*',lambda r:r.abort());c.route('http://**/*',lambda r:r.abort())
            c.add_init_script("""()=>{try{for(const k of ['lang','seestar_lang','seestar_user_lang'])localStorage.setItem(k,"""+json.dumps(lang)+""");localStorage.setItem('seestar_donate_launch_count','1')}catch(e){}}""")
            p=c.new_page();p.set_default_timeout(12000);p.on('pageerror',lambda e: errors.append([lang,str(e)]))
            p.goto((app/'index.html').as_uri()+'?lang='+lang,wait_until='domcontentloaded')
            startup(p,ux,lang)
            def snap(name,anchor=None):
                if anchor:
                    loc=open_control(p,anchor)
                    assert loc.is_visible(),(lang,name,anchor)
                    loc.scroll_into_view_if_needed()
                p.wait_for_timeout(300)
                raw=p.screenshot(animations='disabled',full_page=False)
                out=dest/f'guide_a9_{edition}_{name}_{lang}.jpg'
                with Image.open(io.BytesIO(raw)) as im:
                    im.convert('RGB').save(out,'JPEG',quality=90,optimize=True)
                evidence.append({'asset':out.name,'actual_entrypoint':'Source_and_Build/pwa_mobile_and_electron/index.html','edition':edition,'locale':lang,'viewport':[1366,900],'state':name,'fixture':('offline built-in SZ Lyn example searched by verified alias HD 67390; checked VSX AUID 000-BBP-158; external services blocked' if name=='radar' else 'synthetic demo CSV; external services blocked'),'source_commit_before_capture':rev,'sha256':hashlib.sha256(out.read_bytes()).hexdigest()})
                print('GUIDE_CAPTURE',out.name,flush=True)
            if ux:
                route(p,'radar')
            # Expose an actual target and a clear, compact list using original controls.
            p.locator('#v6ChkVisCity').uncheck()
            if p.locator('#v6ChkVisNow').is_checked():p.locator('#v6ChkVisNow').uncheck()
            # The built-in SZ Lyn card agrees with published AAVSO VSX AUID
            # 000-BBP-158 (https://vsx.aavso.org/index.php?oid=17922&view=detail.top).
            # Do not teach an unchecked offline W UMa identifier.
            p.locator('#v6RadarSearch').fill('HD 67390')
            p.wait_for_function("document.querySelectorAll('#v6RadarListContainer .v6-target-card').length===1 && document.getElementById('v6RadarListContainer').innerText.includes('SZ Lyn')",timeout=12000)
            # If the card does not visibly display AUID, no identifier appears
            # in the screenshot; if it does, verify this known-good value.
            radar_text=p.locator('#v6RadarListContainer').inner_text()
            import re
            auids=re.findall(r'000-[A-Z0-9]{3}-[A-Z0-9]{3}',radar_text)
            assert not auids or set(auids)=={'000-BBP-158'}, radar_text
            snap('radar','v6RadarSearch')
            if not ux and visible(p,'btnCollapseRadarDock'):
                click(p,'btnCollapseRadarDock')
            if ux:route(p,'session');stage(p,0)
            click(p,'btnModeExportAavso')
            open_control(p,'starid').fill('W UMa')
            if visible(p,'obscode'):p.locator('#obscode').fill('TEST')
            fixture=[{'name':f'demo_{i}.csv','text':csv_fixture(i)} for i in range(12)]
            p.evaluate("""files=>{window.__guideFixture={files,calls:0};window.pywebview={api:{...window.pywebview?.api,
                backend_choose_csv_folder:async()=>{window.__guideFixture.calls++;return {ok:true,files}},
                save_store_item:async()=>true
              }};const $=id=>document.getElementById(id);$('ra').value='145.939';$('dec').value='55.953';
              Object.assign(window.STATE,{catalogStarName:'W UMa',catalogRa:145.939,catalogDec:55.953,simbadCatalogLoaded:true,isConversionBlockedByMismatch:false});
            }""",fixture)
            if ux:stage(p,1)
            snap('source','btnSelectPerFrameFolder')
            click(p,'btnSelectPerFrameFolder')
            p.wait_for_function("window.__guideFixture.calls===1 && window.getAstroLabScientificDatasetState().source==='seestar_per_frame'",timeout=20000)
            close_warnings(p)
            if ux:stage(p,2)
            snap('quality','previewCard')
            if ux:stage(p,4)
            snap('export','btnConvert')
            if ux:stage(p,3)
            click(p,'btnLabCtaPillUserChart')
            p.locator('#btnCloseFullPageLc').wait_for(state='visible')
            snap('lab')
            click(p,'btnCloseFullPageLc')
            c.close()
        b.close()
    assert not errors,errors
    (dest/f'guide_a9_{edition}_provenance.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('GUIDE_CAPTURES_PASS',edition,len(evidence))
if __name__=='__main__':main()
