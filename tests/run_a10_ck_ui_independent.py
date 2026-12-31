#!/usr/bin/env python3
'''Independent actual UI T/C/K controls + genuine native FITS engine and registry.
Synthetic images/catalogue only; native folder chooser and network response isolated.
No external upload. All UI actions are real Playwright locators.
'''
import argparse, io, json, os, sys, tempfile,threading
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright
import run_a10_ck_engine_independent as fixture
p=argparse.ArgumentParser();p.add_argument('--root',default=str(Path(__file__).resolve().parents[1]));p.add_argument('--out',default='a10-ck-ui-independent.json');p.add_argument('--baseline',action='store_true');args=p.parse_args();ROOT=Path(args.root).resolve();sys.path.insert(0,str(ROOT/'Source_and_Build'));fixture.configure(ROOT/'Source_and_Build/backend')
from desktop_launcher import AstroLabDiskBridge
from backend.astrolab_backend_core import AavsoNativeAndStorageService as S
from run_a10_ck_engine_independent import check,require,results,good_selection,summary

def main():
    with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'ASTROLAB_STORAGE_DIR':td,'ASTROLAB_LOG_DIR':td}),sync_playwright() as pw:
        folder=Path(td)/'frames';folder.mkdir()
        for i in range(5):fixture.fits(folder/f'f{i}.fit',i)
        # Isolated fixture bypasses __init__ to avoid persistent user-profile writes.
        # Preserve real native synchronization/progress state used by FITS analysis.
        bridge=object.__new__(AstroLabDiskBridge);bridge._credentials={}
        bridge._seestar_lock=threading.Lock();bridge._fits_progress={};bridge._seestar_transfer=None;bridge._seestar_fits_source=None
        calls=[];responses=[];missing_catalog=[False]
        def native_query(payload):
            def response(req,*a,**kw):
                if 'view=api.object' in req.full_url:return io.BytesIO(b'<VSXObject><Name>QA Synthetic</Name><AUID>QA-T</AUID><RA2000>100</RA2000><Declination2000>20</Declination2000><VariabilityType>VAR</VariabilityType></VSXObject>')
                raise OSError('synthetic unavailable route')
            with patch.object(S,'_urlopen_with_ssl_fallback',side_effect=response):return bridge.backend_query_aavso_star(payload)
        def analyze(payload):
            gaia=[dict(ra=x['ra'],dec=x['dec'],mag=x['vmag']) for x in fixture.refs]
            calls.append(payload)
            with patch.object(fixture.F,'fetch_aavso_vsp_stars',return_value=None if missing_catalog[0] else {'chartid':'QA-VSP','stars':fixture.refs}),patch.object(fixture.PA,'catalogue',return_value=[] if missing_catalog[0] else gaia),patch.object(fixture.PA,'astap_header',return_value=None):r=bridge.backend_analyze_fits_folder(payload)
            responses.append(r);return r
        opts=dict(headless=True,args=['--no-sandbox','--disable-dev-shm-usage']);
        if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts);c=b.new_context(viewport={'width':1500,'height':1000},locale='ru-RU');c.route('http://**/*',lambda r:r.abort());c.route('https://**/*',lambda r:r.abort());pg=c.new_page();pg.set_default_timeout(12000);errors=[];pg.on('pageerror',lambda e: errors.append(str(e)));pg.expose_function('qaNativeQuery',native_query);pg.expose_function('qaNativeAnalyze',analyze)
        pg.goto((ROOT/'Source_and_Build/pwa_mobile_and_electron/index.html').as_uri(),wait_until='domcontentloaded');ux=pg.evaluate('!!window.AstroLabUXShell')
        if pg.locator('#btnCloseSplash').is_visible():pg.locator('#btnCloseSplash').click()
        if pg.locator('#uxgTourSkip').is_visible():pg.locator('#uxgTourSkip').click()
        if ux:assert pg.locator('#uxNav-fits').is_visible();pg.locator('#uxNav-session').click()
        def click(id):
            el=pg.locator('#'+id)
            for _ in range(6):
                opened=False
                for d in el.locator('xpath=ancestor::details[not(@open)]').all()[::-1]:
                    summary=d.locator(':scope > summary')
                    if summary.is_visible():summary.click();opened=True;break
                if not opened:break
            el.click()
        def step(n):
            if ux and pg.evaluate('window.AstroLabUXSession.currentStep')!=n:pg.locator('#uxStep-'+str(n)).click();pg.wait_for_function('(n)=>window.AstroLabUXSession.currentStep===n',arg=n)
        def ack():
            for _ in range(6):
                top=pg.evaluate('''()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal'],['criticalMismatchModal','btnCritModalClose']].filter(([id])=>{let e=document.getElementById(id);return e?.classList.contains('open')&&e.getClientRects().length}).sort((a,b)=>(parseInt(getComputedStyle(document.getElementById(b[0])).zIndex)||0)-(parseInt(getComputedStyle(document.getElementById(a[0])).zIndex)||0))[0]||null''')
                if not top:break
                click(top[1]);pg.locator('#'+top[0]).wait_for(state='hidden')
        pg.evaluate('''folder=>{window.qaCkCalls=[];window.pywebview={api:{backend_query_aavso_star:async p=>qaNativeQuery(p),backend_analyze_fits_folder:async p=>{window.qaCkCalls.push(p);return qaNativeAnalyze(p)},backend_choose_fits_folder:async()=>({ok:true,folder}),backend_fetch_aavso_light_curve:async()=>({ok:false,hasAavsoData:false,otherObserversPoints:[],userAavsoPoints:[],networkStatus:'error'}),save_store_item:async()=>true}}}''',str(folder))
        step(0);click('btnModeProFits');pg.locator('#starid').fill('QA Synthetic');pg.locator('#obscode').fill('TEST');click('btnFetchAll');pg.wait_for_function("window.getAstroLabVerifiedTarget?.()?.id==='QA Synthetic'",timeout=30000);pg.wait_for_timeout(500);ack();step(1)
        click('btnProSelectFitsFolder');pg.wait_for_function("window.AstroLabProFits._getState().result?.auto_selection?.status==='selected'",timeout=60000);ack();step(2)
        # Actual callback must come from native genuine engine and matching independent catalog query.
        require(responses and responses[-1].get('ok'),responses[-1] if responses else 'native analyze not invoked');good_selection(responses[-1]);orig=responses[-1]['auto_selection'];K=orig['check_id'];C=orig['comparison_ids'];require(calls[-1].get('targetCatalog',{}).get('id')=='QA Synthetic',calls[-1].get('targetCatalog'))
        mini=pg.locator('#proCatalogStarsMini');mini.wait_for(state='visible');check('ck-ui-actual-catalogue-role-list',lambda:require(mini.locator('button[data-catalog-role="T"]').count()==1 and mini.locator('button[data-catalog-role="K"][data-catalog-id="'+K+'"]').count()==1 and all(mini.locator('button[data-catalog-id="'+x+'"]').count()==1 for x in C),mini.inner_text()))
        krow=mini.locator('button[data-catalog-role="K"]');krow.click();pg.locator('#proFitsLightboxModal').wait_for(state='visible');panel=pg.locator('#proCatalogStarsFull');panel.wait_for(state='visible');panel.locator(':scope>summary').click();check('ck-ui-role-focus-opens-actual-frame',lambda:require(panel.locator('button[data-catalog-role="K"]').get_attribute('aria-pressed')=='true' and pg.evaluate('window.AstroLabProFits._getState().lbZoom')>=2, panel.inner_text()))
        alt=C[0];sel=pg.locator('#proCatalogCheckSelectFull');sel.select_option(alt);pg.locator('#btnProCatalogReplaceKFull').click();pg.wait_for_function('(id)=>window.AstroLabProFits._getState().result?.auto_selection?.requested_check_id===id',arg=alt,timeout=60000);ack();now=responses[-1];good_selection(now)
        check('ck-ui-replace-K-reanalyzes-native-not-relabel',lambda:require(len(calls)>=2 and calls[-1].get('customStars')=={'auto_check_id':alt} and now['auto_selection']['check_id']==alt and alt not in now['auto_selection']['comparison_ids'],{'calls':len(calls),'payload':calls[-1].get('customStars'),'result':summary(now)}))
        # Native returned roles must appear coherently in both panel surfaces.
        check('ck-ui-panel-updates-to-new-K',lambda:require(panel.locator('button[data-catalog-role="K"][data-catalog-id="'+alt+'"]').count()==1 and mini.locator('button[data-catalog-role="K"][data-catalog-id="'+alt+'"]').count()==1,{'full':panel.inner_text()}))
        pg.locator('#btnProCatalogAutomaticKFull').click();pg.wait_for_function('(id)=>window.AstroLabProFits._getState().result?.auto_selection?.check_id===id&&!window.AstroLabProFits._getState().result?.auto_selection?.requested_check_id',arg=K,timeout=60000);ack();check('ck-ui-reset-automatic-K-native',lambda:require(len(calls)>=3 and calls[-1].get('customStars') is None and responses[-1]['auto_selection']['check_id']==K,{'calls':len(calls),'result':summary(responses[-1])}))
        click('btnCloseProLightbox');pg.locator('#proFitsLightboxModal').wait_for(state='hidden');missing_catalog[0]=True;step(1);click('btnProReanalyzeFits')
        pg.wait_for_function("window.AstroLabProFits._getState().result?.auto_selection?.status==='no_verified_geometry'",timeout=60000);ack();step(2);check('ck-ui-no-geometry-no-export-or-pick',lambda:require(not responses[-1].get('aavso_eligible') and pg.locator('#btnProCatalogReplaceKMini').is_disabled(),summary(responses[-1])))
        require(not errors,errors);b.close();return {'native_calls':len(calls),'runtime_errors':errors}

check('ck-ui-journey',main);Path(args.out).write_text(json.dumps(results,default=str,indent=2));sys.exit(0 if args.baseline or not any(x['status']=='FAIL' for x in results) else 1)
