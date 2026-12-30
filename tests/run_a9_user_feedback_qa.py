#!/usr/bin/env python3
"""Independent real-entrypoint regression checks for Dec 29 feedback.
Only native/network data acquisition mocked; user actions are trusted browser
locator events. No direct outbound request, scientific export or payment.
Exit 1 on candidate failures; --baseline records failures without gating.
"""
import argparse,json,os,re,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
parser=argparse.ArgumentParser()
parser.add_argument('--index',default=str(Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'))
parser.add_argument('--out',default='a9-qa-results')
parser.add_argument('--baseline',action='store_true')
parser.add_argument('--group',choices=['all','ui','data'],default='all')
args=parser.parse_args()
INDEX=Path(args.index).resolve()
OUT=Path(args.out).resolve();OUT.mkdir(parents=True,exist_ok=True)
results=[]
def report(key,status,evidence):
    result={'case':key,'status':status,'evidence':str(evidence)}
    results.append(result);print(json.dumps(result,ensure_ascii=False),flush=True)
def check(key,fn,p=None):
    try:
        evidence=fn();report(key,'PASS',evidence or 'assertions met')
    except Exception as e:
        report(key,'FAIL',str(e))
        if p:
            try:p.screenshot(path=str(OUT/(key.replace('/','_')+'.png')),timeout=3000)
            except Exception:pass
def assert_true(value,msg):
    if not value: raise AssertionError(msg)
def route(p,name):
    p.locator('#uxNav-'+name).click(); p.wait_for_function('(r)=>window.AstroLabUXShell.currentRoute===r',arg=name)
def step(p,n):
    p.locator('#uxStep-'+str(n)).click();p.wait_for_function('(n)=>window.AstroLabUXSession.currentStep===n',arg=n)
def initial(b,w=1366,h=768):
    c=b.new_context(viewport={'width':w,'height':h}, locale='ru-RU',reduced_motion='reduce')
    c.route('http://**/*',lambda r:r.abort());c.route('https://**/*',lambda r:r.abort())
    # No external navigation; a direct link click opens a page but aborts request.
    c.add_init_script("try {localStorage.setItem('seestar_user_lang','ru');localStorage.setItem('seestar_lang','ru')} catch(e) {}")
    p=c.new_page();p.set_default_timeout(5000)
    p.goto(INDEX.as_uri()+'?lang=ru',wait_until='domcontentloaded')
    if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
    if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
    p.wait_for_function("document.documentElement.lang.toLowerCase().startsWith('ru')")
    p.wait_for_timeout(200)
    return c,p,bool(p.evaluate('!!window.AstroLabUXShell'))
def pro(p,ux):
    if ux:
        assert p.locator('#uxNav-fits').is_visible()
        route(p,'session')
    p.locator('#btnModeProFits').click()
    assert p.locator('#btnModeProFits').get_attribute('aria-selected')=='true'
def ack(p):
    for _ in range(4):
        el=p.evaluate("""()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal']].filter(([id])=>{let e=document.getElementById(id);return e?.classList.contains('open')&&e.getClientRects().length}).sort((a,b)=>(parseInt(getComputedStyle(document.getElementById(b[0])).zIndex)||0)-(parseInt(getComputedStyle(document.getElementById(a[0])).zIndex)||0))[0]||null""")
        if not el: break
        p.locator('#'+el[1]).click();p.locator('#'+el[0]).wait_for(state='hidden')
def fixture(p,ux):
    pro(p,ux)
    if ux:step(p,1)
    p.evaluate(r"""()=>{const preview=document.createElement('canvas');preview.width=400;preview.height=600;const g=preview.getContext('2d');g.fillStyle='#111';g.fillRect(0,0,400,600);g.fillStyle='#fff';g.fillRect(130,160,6,6);
      const frames=Array.from({length:5},(_,i)=>({filename:'test'+i+'.fit',jd_mid:2461360.493+i*.01,mag:7.8+i*.1,merr:.02,filter:'TG',preview_jpeg:preview.toDataURL(),registration_reference:'test0.fit',frame_shape:[600,400],r_ap_px:4,peak_adu:3000,rejected:false,overlay_stars:[],detected_stars:[{nx:.33,ny:.27}],registration:{matrix:[1,0,0,1,0,0]},saturated_refs_rejected:[1,2,3,4,5][i]}));
      const hdr='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Source,JD Mid,Band,MTYPE,TRANS,Export Eligible';
      const rows=frames.map(f=>['W UMa','Non-reference star','145.939','55.953','3','/',f.mag,.02,100,100,'20s','2026.11.15 23:50:00',f.jd_mid-.000115741,'','2026.11.15 23:50:20',f.jd_mid+.000115741,'','true','20','FITS_RELATIVE',f.jd_mid,'TG','STD','NO','NO'].join(','));
      const res={ok:true,meta:{object:'W UMa',full_shape:[600,400],pixel_scale_arcsec:2},frames_read:5,frames_processed:5,frames_accepted:5,frames_measured:5,exportable_count:0,aavso_eligible:false,rejection_summary:{},frames,csv_text:hdr+'\n'+rows.join('\n')+'\n',bin_minutes:0,avg_sat_refs_rejected:3};
      window.__a9QA={payloads:[],res};window.pywebview={api:{backend_choose_fits_folder:async()=>({ok:true,folder:'QA-folder/frames'}),backend_analyze_fits_folder:async x=>{window.__a9QA.payloads.push(x);return res},backend_fetch_aavso_light_curve:async()=>({ok:true,hasAavsoData:false,otherObserversPoints:[],userAavsoPoints:[]}),save_store_item:async()=>true}};
      document.querySelector('#starid').value='W UMa';document.querySelector('#obscode').value='TEST';document.querySelector('#chart').value='QA';Object.assign(window.STATE,{catalogStarName:'W UMa',catalogRa:145.939,catalogDec:55.953,simbadCatalogLoaded:true,isConversionBlockedByMismatch:false})
    }""")
    p.locator('#btnProSelectFitsFolder').click()
    p.wait_for_function('window.__a9QA.payloads.length===1&&window.AstroLabProFits._getState().previewFrames.length===5')
    ack(p)
    if ux:step(p,2)
    p.locator('#proFitsCanvas').wait_for(state='visible')
def player_start(p):
    playing=p.evaluate('window.AstroLabProFits._getState().playing')
    if playing:p.locator('#btnProAnimPlayPause').click()
    p.locator('#proFitsAnimFps').select_option('8')
    p.locator('#btnProAnimPlayPause').click()
    p.wait_for_function('window.AstroLabProFits._getState().playing')
def player_stopped(p):
    before=p.evaluate('window.AstroLabProFits._getState().frameIdx')
    p.wait_for_timeout(500)
    after=p.evaluate('()=>{const s=window.AstroLabProFits._getState();return {playing:s.playing,frameIdx:s.frameIdx,timerId:s.timerId}}')
    assert_true(not after['playing'] and after['timerId'] is None and before==after['frameIdx'],f'player continues: before={before} after={after}')
    return after
def popup_check(p,route_name):
    if route_name=='settings':
        route(p,'settings')
        shortcut=p.locator('#uxObserverSettingsShortcut')
        if shortcut.is_visible():
            shortcut.focus();p.keyboard.press('Enter')
            p.wait_for_function("window.AstroLabUXSecondary.activeSettingsCategory==='profile'")
            observer=p.locator('#uxsSettingObserver')
            assert observer.is_visible()
            rect=observer.evaluate("e=>{const r=e.getBoundingClientRect();return {x:r.x,w:r.width,right:r.right,viewport:innerWidth,scrollWidth:e.scrollWidth,clientWidth:e.clientWidth}}")
            assert_true(rect['w']>0 and rect['x']>=-1 and rect['right']<=rect['viewport']+1 and rect['scrollWidth']<=rect['clientWidth']+2,rect)
            assert p.evaluate("document.activeElement?.id==='headerObscodeQuick'")
            assert not p.locator('#uxContextSummary').is_visible()
            return rect
    p.locator('#uxContextSummary').click()
    p.wait_for_timeout(200)
    rect=p.evaluate("""()=>{const e=document.getElementById('uxQuickObserverPanel'),r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right,bottom:r.bottom,viewport:[innerWidth,innerHeight],settingsVisible:!!e.querySelector('#settingsGearWrap:not([hidden])')&&!!e.querySelector('#btnSettingsGear')?.getClientRects().length,visibleText:e.innerText,scrollWidth:e.scrollWidth,clientWidth:e.clientWidth}}""")
    assert_true(rect['w']>0 and rect['h']>30 and rect['x']>=-1 and rect['right']<=rect['viewport'][0]+1,rect)
    assert_true(not rect['settingsVisible'],f'settings gear remains in observer popover: {rect}')
    assert_true(rect['scrollWidth']<=rect['clientWidth']+2,rect)
    assert_true('OBSCODE' in rect['visibleText'] or 'наблюдател' in rect['visibleText'].lower() or p.locator('#uxQuickObserverPanel #headerObscodeQuick').is_visible(),rect)
    p.locator('#uxContextSummary').click()
    return rect
def step_text_checks(p):
    pro(p,True)
    # Mode order is visual DOM order, preserve scientific state.
    order=p.evaluate("""()=>[...document.querySelectorAll('#astrolabModeSwitch button')].map(e=>e.id)""")
    check('03-mode-order',lambda:assert_true(order.index('btnModeProFits')<next(i for i,v in enumerate(order) if 'Lab' in v),order),p)
    step(p,1);t=p.locator('#uxSessionStageDescription').inner_text()
    check('04-remove-map-phrase',lambda:assert_true('Каталожная карта не заменяет снятый кадр' not in t,t),p)
    check('06-step2-exact',lambda:assert_true(t.strip()=='Укажите папку с файлами звезды, расположенную в Вашем телескопе. MyWorks/<Звезда>_sub',t),p)
    check('05-no-safety-step2',lambda:assert_true(not p.locator('#uxSessionSafety').is_visible(),'Safety disclosure still visible'),p)
    step(p,3);t=p.locator('#uxSessionStageDescription').inner_text()
    check('07-no-filter-audit',lambda:assert_true('Фильтр просмотра не изменяет научный допуск' not in t,t),p)
    check('08-no-safety-step4',lambda:assert_true(not p.locator('#uxSessionSafety').is_visible(),'Safety disclosure still visible'),p)
    step(p,4);t=p.locator('#uxSessionStageDescription').inner_text()
    check('10-AstroLab',lambda:assert_true(t.strip()=='AstroLab',t),p)
def support(p):
    # This is actual sidebar click, not existing original settings button.
    pages=len(p.context.pages)
    p.locator('#uxgLink-support').click()
    p.wait_for_timeout(300)
    assert_true(p.locator('#donateModal').is_visible(),'click bypassed support pre-dialog')
    assert_true(len(p.context.pages)==pages,'external page opened before approval')
    p.locator('#btnCloseDonateModal').click();p.locator('#donateModal').wait_for(state='hidden');assert 'open' not in (p.locator('#donateModal').get_attribute('class') or '').split()
    return 'original support dialog opens before external link; close works'
def tutorial(p):
    route(p,'learn')
    text=[]; imgs=[];n=0
    for trigger,mid,close,total in [('uxGuideStart','beginnerGuidePresentationModal','btnCloseBeginnerGuideModal',21),('uxGuideGraphs','graphGuideModal','btnAckGraphGuide',8)]:
        p.locator('#'+trigger).click()
        modal=p.locator('#'+mid)
        tabs=modal.locator('.beginner-slide-tab');assert tabs.count()==total
        for i in range(total):
            tabs.nth(i).click(); assert 'active' in (tabs.nth(i).get_attribute('class') or '')
            body=modal.inner_text();text.append(body); n+=1
            for img in modal.locator('img:visible').all():
                try:p.wait_for_function('(src)=>[...document.images].some(e=>e.getAttribute("src")===src&&e.complete)',arg=img.get_attribute('src'),timeout=2500)
                except Exception:pass
                imgs.append(img.evaluate('e=>({src:e.getAttribute("src"),loaded:e.complete&&e.naturalWidth>0})'))
        p.locator('#'+close).click()
    legacy=[x for x in text if 'телескоп слева сверху' in x.lower() or 'точная выдержка именно на этот момент' in x.lower() or 'выбери свой телескоп слева сверху' in x.lower()]
    assert_true(not legacy,'obsolete navigation or guaranteed exposure wording found')
    # Non-program educational images are intentionally retained. Asset availability checked in full checkout.
    broken=[i for i in imgs if i['src'] and not i['loaded']]
    assert_true(not broken,f'{len(broken)} images failed to load; sample {broken[:4]}')
    return {'slides':n,'visible_images':len(imgs)}
def graph_filter(p,ux):
    if ux:step(p,3)
    p.locator('#btnLabCtaPillUserChart').click();p.locator('#fullPageLightCurveModal').wait_for(state='visible')
    select=p.locator('#fpBandFilterSelect')
    # Current fixture includes TG only; add one historical B point; use original history import path.
    p.evaluate("""async()=>{const n=window.pywebview;delete window.pywebview;try{return await window.registerSentFileContentToDb('#TYPE=EXTENDED\\n#OBSCODE=TEST\\n#DELIM=,\\n#DATE=JD\\n#OBSTYPE=CCD\\nW UMa,2461359.1,9.2,0.03,B,NO,STD,ENSEMBLE,na,na,na,na,na,na,na\\n','qa-band-B.csv')}finally{window.pywebview=n}}""")
    counts={}
    for band in ['ALL','TG','B','V']:
        select.select_option(band);p.wait_for_timeout(350)
        pts=p.evaluate('window._lastFullPageScreenPts||[]')
        counts[band]={'current':sum(x.get('layer')=='current' for x in pts),'history':sum(x.get('layer')=='history' for x in pts),'total':len(pts)}
    p.locator('#btnCloseFullPageLc').click()
    assert_true(counts['ALL']['current']==5 and counts['TG']['current']==5 and counts['B']['current']==0 and counts['V']['current']==0,counts)
    # Historical B must stay B and not contaminate TG or V, if imported successfully.
    assert_true(counts['ALL']['history']==1 and counts['B']['history']==1 and counts['TG']['history']==0 and counts['V']['history']==0,counts)
    return counts

def data_cases(b):
    c,p,ux=initial(b)
    try:
        fixture(p,ux)
        def sat():
            p.locator('#proFitsFrameSlider').fill('0')
            before=p.locator('#proKpiAdu').inner_text()
            p.locator('#proFitsFrameSlider').fill('4')
            after=p.locator('#proKpiAdu').inner_text()
            for n,text in [(1,before),(5,after)]:
                assert_true('~' not in text and '≈' not in text,'ambiguous approximate saturation count: '+text)
                assert_true(re.search(r':\s*'+str(n)+r'\b',text) and re.search(r'1\s*[—–-]\s*5',text),text)
            assert before!=after,(before,after)
            return [before,after]
        check('18-saturation-exact-count',sat,p)
        if ux:
            player_start(p);step(p,3)
            check('16-step4-stops-player',lambda:player_stopped(p),p)
        else:report('16-step4-stops-player','NA','Classic has no wizard step 4')
        if ux:step(p,2)
        player_start(p)
        if ux:
            # Wizard step itself stops; use standalone FITS direct-to-Lab case separately.
            route(p,'fits')
            if p.locator('#uxFitsActivate').is_visible():p.locator('#uxFitsActivate').click()
            p.locator('#proFitsCanvas').wait_for(state='visible')
            if not p.evaluate('window.AstroLabProFits._getState().playing'):player_start(p)
        p.locator('#btnProSendToLabAndAavso').click();p.locator('#fullPageLightCurveModal').wait_for(state='visible')
        check('17-graph-stops-player',lambda:player_stopped(p),p)
        p.locator('#btnCloseFullPageLc').click()
        if ux:route(p,'session')
        ack(p)
        check('09-user-only-band-filter',lambda:graph_filter(p,ux),p)
    except Exception as e:
        report('data-setup','FAIL',traceback.format_exc())
        try:p.screenshot(path=str(OUT/'data-setup.png'))
        except Exception:pass
    finally:c.close()

def main():
    with sync_playwright() as pw:
        opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
        if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts)
        if args.group in ['all','ui']:
            for w,h in [(1024,768),(1366,768),(1920,1080)]:
                c,p,ux=initial(b,w,h)
                if ux:
                    check(f'01-observer-home-{w}',lambda:popup_check(p,'home'),p)
                    # Ensure closed before switching routes if prior assertion stopped.
                    if p.locator('#uxContextDetails').get_attribute('open') is not None and p.locator('#uxContextSummary').is_visible():p.locator('#uxContextSummary').click()
                    check(f'12-observer-settings-{w}',lambda:popup_check(p,'settings'),p)
                    if w==1366:
                        if p.locator('#uxContextDetails').get_attribute('open') is not None and p.locator('#uxContextSummary').is_visible():p.locator('#uxContextSummary').click()
                        check('11-author-pre-dialog',lambda:support(p),p)
                        # If original bypassed link, close extra tab to avoid distractions.
                        for other in p.context.pages:
                            if other!=p:other.close()
                        check('02-course-all-slides',lambda:tutorial(p),p)
                        step_text_checks(p)
                else:
                    report('01/02/04-08/10/12','NA','UX-specific; Classic retained layout, guide separately audited')
                    if w==1366:
                        modes=p.evaluate("""()=>[...document.querySelectorAll('#astrolabModeSwitch button')].map(e=>e.id)""")
                        check('03-mode-order',lambda:assert_true(modes.index('btnModeProFits')<next(i for i,v in enumerate(modes) if 'Lab' in v),modes),p)
                c.close()
        if args.group in ['all','data']:data_cases(b)
        b.close()
    (OUT/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    bad=[x for x in results if x['status']=='FAIL'];print(f'{len(results)-len(bad)}/{len(results)} not failing, {len(bad)} failures')
    if bad and not args.baseline:raise SystemExit(1)
if __name__=='__main__':main()
