#!/usr/bin/env python3
"""Independent real conversion buttons + genuine native conversion/archive/save
backend. File chooser and external WebObs browser are simulated. No upload.
"""
import os,sys,time,tempfile,types
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Source_and_Build'))
sys.path.insert(0,str(ROOT/'tests'))
from desktop_launcher import AstroLabDiskBridge
from backend.astrolab_backend_core import AavsoNativeAndStorageService as S, PhotometryBackendEngine
from run_webobs_autotest import fixture
from catalog_identity_fixture import prime_native, verify_ui
from playwright.sync_api import sync_playwright
INDEX=ROOT/'Source_and_Build/pwa_mobile_and_electron/index.html'
URL='https://apps.aavso.org/v2/data/submit/photometry/?preview=false'

def main():
 with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'ASTROLAB_STORAGE_DIR':td}),sync_playwright() as pw:
    bridge=object.__new__(AstroLabDiskBridge)
    prime_native(S,"W UMa",145.939,55.953,"000-BBQ-676")
    path=Path(td)/'a9-test.csv';calls=[]
    bridge._window=types.SimpleNamespace(create_file_dialog=lambda *a,**k:[str(path)])
    def convert(payload):calls.append('convert');return bridge.backend_convert_csv(payload)
    def save(payload):
        calls.append('save')
        with patch.dict(sys.modules,{'webview':types.SimpleNamespace(FileDialog=types.SimpleNamespace(SAVE=30))}):return bridge.backend_save_scientific_csv(payload)
    def archive(payload):
        calls.append('journal');time.sleep(.45)
        return bridge.backend_save_converted_session(payload)
    def opener():
        calls.append('open')
        with patch('webbrowser.open',return_value=True) as mock:
            r=bridge.backend_open_webobs();mock.assert_called_once_with(URL,new=2);return r
    opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
    if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
    b=pw.chromium.launch(**opts);ctx=b.new_context(viewport={'width':1366,'height':768})
    ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort())
    p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
    for n,f in [('a9Convert',convert),('a9Save',save),('a9Archive',archive),('a9Open',opener)]:p.expose_function(n,f)
    p.goto(INDEX.as_uri()+'?lang=ru');ux=p.evaluate('!!window.AstroLabUXShell')
    if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
    if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
    if ux:p.locator('#uxNav-session').click()
    p.evaluate("""()=>{window.raw='';window.scenario='normal';window.pywebview={api:{
      backend_choose_csv_folder:async()=>({ok:true,files:[{name:'a.csv',text:window.raw}]}),
      backend_convert_csv:async p=>{let r=await a9Convert(p);if(window.scenario==='staleConvert')window.clearAstroLabScientificDataset();return r},
      backend_save_scientific_csv:async p=>{if(window.scenario==='cancel')return {ok:false,cancelled:true};if(window.scenario==='failure')return {ok:false,errorCode:'SAVE_FAILED'};
          let r=await a9Save(p);if(window.scenario==='staleSave')window.clearAstroLabScientificDataset();return r},
      backend_save_converted_session:async p=>a9Archive(p),
      backend_open_webobs:async()=>a9Open()
    }};window.dispatchEvent(new Event('pywebviewready'))}""")
    def click(id):
        el=p.locator('#'+id)
        for d in el.locator('xpath=ancestor::details[not(@open)]').all()[::-1]:
            if d.locator(':scope>summary').is_visible():d.locator(':scope>summary').click()
        el.click()
    def step(n):
        if ux:p.locator('#uxStep-'+str(n)).click()
    def ack():
        for _ in range(3):
            top=p.evaluate("""()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal']].filter(([id])=>{let e=document.getElementById(id);return e?.classList.contains('open')&&e.getClientRects().length}).sort((a,b)=>(parseInt(getComputedStyle(document.getElementById(b[0])).zIndex)||0)-(parseInt(getComputedStyle(document.getElementById(a[0])).zIndex)||0))[0]||null""")
            if not top:break
            click(top[1]);p.locator('#'+top[0]).wait_for(state='hidden')
    def load(jd,scenario='normal'):
        step(0);click('btnModeExportAavso')
        p.evaluate("""x=>{window.scenario=x[1];window.raw=x[0];const $=id=>document.getElementById(id);$('starid').value='W UMa';$('obscode').value='TEST';$('ra').value='145.939';$('dec').value='55.953';}""",[fixture(8.2,jd),scenario])
        verify_ui(p,'W UMa',145.939,55.953,'000-BBQ-676')
        step(1);click('btnSelectPerFrameFolder')
        p.wait_for_function("window.getAstroLabScientificDatasetState().source==='seestar_per_frame'")
        p.wait_for_timeout(300);ack();step(4)
        assert p.locator('#btnConvert').is_enabled(),p.evaluate("window.getAstroLabScientificDatasetState()")
    def see_prompt():
        p.locator('#nextObservationPrompt').wait_for(state='visible')
        p.locator('#journalSubmissionPrompt').wait_for(state='visible')
        assert calls[-4:]==['convert','save','journal','open'],calls
        assert path.exists() and PhotometryBackendEngine.verify_converted_aavso_file(path.read_text())['valid']
    for i,scenario in enumerate(['cancel','failure','staleConvert']):
        load(2461300.1+i*.1,scenario);before=len(calls);click('btnConvert')
        p.wait_for_timeout(1300)
        assert not p.locator('#nextObservationPrompt').is_visible(),scenario
        assert not p.locator('#journalSubmissionPrompt').is_visible(),scenario
        assert 'journal' not in calls[before:] and 'open' not in calls[before:],calls
    load(2461301.1);click('btnConvert');see_prompt()
    source=p.evaluate("window.getAstroLabScientificDatasetState().source")
    p.locator('#btnKeepObservation').click()
    assert not p.locator('#nextObservationPrompt').is_visible()
    assert p.locator('#starid').input_value()=='W UMa' and p.evaluate("window.getAstroLabScientificDatasetState().source")==source
    p.locator('#journalConfirmLater').click()
    before=len(calls);click('btnConvert');p.wait_for_timeout(1200)
    assert 'save' not in calls[before:] and not p.locator('#nextObservationPrompt').is_visible()
    # distinct file: accept Next instead of Keep. The archive and observer code survive.
    load(2461301.2);click('btnConvert');see_prompt()
    sessions=len(S.load_storage_db()['sessions']);obs=p.locator('#obscode').input_value()
    scope=p.locator('#headerScopeSelect').input_value()
    p.locator('#btnNextObservation').click()
    p.wait_for_function("document.querySelector('#starid').value==='' && window.getAstroLabScientificDatasetState().source==='unknown'")
    assert p.locator('#obscode').input_value()==obs and p.locator('#headerScopeSelect').input_value()==scope
    assert len(S.load_storage_db()['sessions'])==sessions and path.exists()
    assert not p.locator('#nextObservationPrompt').is_visible()
    if ux:assert p.evaluate('window.AstroLabUXSession.currentStep')==0
    # Journal may remain visible after Next; its data must not be deleted.
    if p.locator('#journalSubmissionPrompt').is_visible():p.locator('#journalConfirmLater').click()
    load(2461301.3,'staleSave');click('btnConvert');p.wait_for_timeout(1500)
    assert not p.locator('#nextObservationPrompt').is_visible() and not p.locator('#journalSubmissionPrompt').is_visible()
    assert not errors,errors
    b.close()
    print('A9_NEXT_INDEPENDENT_PASS: trusted CSV conversion; native convert/save/journal/WebObs, delay 450 ms, keep/next, history and profile preserved, cancel/failure/stale/duplicate no next prompt')
if __name__=='__main__':main()
