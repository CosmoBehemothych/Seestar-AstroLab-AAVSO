"""Offline save-to-WebObs acceptance test. Never sends observations or opens real portal."""
import os
from pathlib import Path
import sys
import tempfile
import time
import types
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Source_and_Build"))
sys.path.insert(0,str(ROOT/"tests"))
from desktop_launcher import AstroLabDiskBridge
import desktop_launcher as launcher
from backend.astrolab_backend_core import AavsoNativeAndStorageService as S, PhotometryBackendEngine
from run_export_contract_autotest import valid_payload, HEADER
from catalog_identity_fixture import prime_native, verify_ui, JS_CATALOG_FIXTURE

URL="https://apps.aavso.org/v2/data/submit/photometry/?preview=false"

def fixture(mag=8.2,jd=2461300.1):
    end=jd+10/86400
    def row(n,role,ra,dec,ref,m):
        return ",".join(map(str,[n,role,ra,dec,4,ref,m,.03,100,100,"10s","2026.11.01 00:00:00",f"{jd:.9f}","","2026.11.01 00:00:10",f"{end:.9f}","","true",100]))
    return "\n".join([HEADER.rsplit(",",2)[0]]+[row("","reference star",150+i,56,m,m-.02) for i,m in enumerate([10,11,12,13])]+[row("W UMa","Non-reference star",145.939,55.953,"/",mag)])

def native():
    with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{"ASTROLAB_STORAGE_DIR":td}):
        bridge=object.__new__(AstroLabDiskBridge)
        path=Path(td)/"chosen.csv"
        prime_native(S,"QA UMi",359.99,89.8)
        result=bridge.backend_convert_csv(valid_payload())
        assert result["ok"],result
        payload={"fileName":"suggested.csv","content":result["content"]}
        bridge._window=types.SimpleNamespace(create_file_dialog=lambda *args,**kwargs:[str(path)])
        with patch.dict(sys.modules,{"webview":types.SimpleNamespace(FileDialog=types.SimpleNamespace(SAVE=30))}):
            assert bridge.backend_save_scientific_csv(payload)=={"ok":True,"fileName":"chosen.csv"}
            assert path.read_text()==payload["content"]
            bridge._window.create_file_dialog=lambda *a,**k:None
            assert bridge.backend_save_scientific_csv(payload)=={"ok":False,"cancelled":True}
            bridge._window.create_file_dialog=lambda *a,**k:[str(path)]
            with patch.object(launcher,"atomic_write_text",side_effect=OSError):
                assert bridge.backend_save_scientific_csv(payload)["errorCode"]=="SAVE_FAILED"
            assert bridge.backend_save_scientific_csv(dict(payload,content="TEST_NOT_FOR_AAVSO"))["errorCode"]=="INVALID_EXPORT"
            assert bridge.backend_save_scientific_csv(dict(payload,fileName="TEST_NOT_FOR_AAVSO_a.csv"))["errorCode"]=="INVALID_EXPORT"
        with patch("webbrowser.open",return_value=True) as open_browser:
            assert bridge.backend_open_webobs()["ok"]
            open_browser.assert_called_once_with(URL,new=2)
        with patch("webbrowser.open",return_value=False):
            assert not bridge.backend_open_webobs()["ok"]
    print("WEBOBS_NATIVE_PASS actual conversion, structure and local atomic write, cancel/failure, fixed URL only")

def browser():
    from playwright.sync_api import sync_playwright
    # Redesigned routes require real stage navigation; Classic retains its controls.
    if (ROOT / 'tests/ux_stage_test_helpers.py').exists():
        from ux_stage_test_helpers import install_navigation
        install_navigation()
    index=ROOT/"Source_and_Build/pwa_mobile_and_electron/index.html"
    with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{"ASTROLAB_STORAGE_DIR":td}), sync_playwright() as pw:
        bridge=object.__new__(AstroLabDiskBridge)
        prime_native(S,"W UMa",145.939,55.953,"000-BBQ-676")
        calls=[]
        delay_pro_journal=False
        path=Path(td)/"out.csv"
        bridge._window=types.SimpleNamespace(create_file_dialog=lambda *a,**kw:[str(path)])
        opts={"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage"]}
        if os.environ.get("ASTROLAB_CHROMIUM_EXECUTABLE"):opts["executable_path"]=os.environ["ASTROLAB_CHROMIUM_EXECUTABLE"]
        browser=pw.chromium.launch(**opts)
        ctx=browser.new_context()
        ctx.route("https://**/*",lambda r:r.abort());ctx.route("http://**/*",lambda r:r.abort())
        p=ctx.new_page()
        def convert(payload):
            calls.append("convert")
            return bridge.backend_convert_csv(payload)
        def save(payload):
            calls.append("save")
            with patch.dict(sys.modules,{"webview":types.SimpleNamespace(FileDialog=types.SimpleNamespace(SAVE=30))}):
                return bridge.backend_save_scientific_csv(payload)
        def journal(payload):
            calls.append("journal")
            if delay_pro_journal: time.sleep(.45)
            return bridge.backend_save_converted_session(payload)
        def opener():
            calls.append("open")
            with patch("webbrowser.open",return_value=True) as mocked:
                result=bridge.backend_open_webobs()
                mocked.assert_called_once_with(URL,new=2)
                return result
        for n,f in [("nativeConvert",convert),("nativeSave",save),("nativeJournal",journal),("nativeOpen",opener)]:
            p.expose_function(n,f)
        p.goto(index.as_uri());p.locator("#btnCloseSplash").click()
        p.evaluate("""raw=>{window.raw=raw;window.scenario='normal';window.pywebview={api:{
            backend_choose_csv_folder:async()=>({ok:true,files:[{name:'a.csv',text:window.raw}]}),
            backend_convert_csv:async p=>{let r=await nativeConvert(p);if(window.scenario==='staleConvert')window.clearAstroLabScientificDataset();return r;},
            backend_save_scientific_csv:async p=>{if(window.scenario==='cancel')return {ok:false,cancelled:true};if(window.scenario==='failure')return {ok:false,errorCode:'SAVE_FAILED'};
               let r=await nativeSave(p);if(window.scenario==='staleSave')window.clearAstroLabScientificDataset();return r;},
            backend_save_converted_session:async p=>nativeJournal(p),
            backend_open_webobs:async()=>nativeOpen()
          }};window.dispatchEvent(new Event('pywebviewready'));
          const $=id=>document.getElementById(id);$('starid').value='W UMa';$('obscode').value='TEST';$('ra').value='145.939';$('dec').value='55.953';
          
        }""",fixture())
        verify_ui(p,'W UMa',145.939,55.953,'000-BBQ-676')
        def load(mag=8.2,jd=2461300.1):
            p.evaluate("""raw=>{window.raw=raw;document.querySelector('#btnModeExportAavso').click();document.querySelector('#btnSelectPerFrameFolder').click()}""",fixture(mag,jd))
            p.wait_for_function("window.getAstroLabScientificDatasetState().source==='seestar_per_frame'")
            p.wait_for_timeout(300)
        def click():
            p.evaluate("document.getElementById('btnConvert').click()")
            p.wait_for_timeout(800)
        for scenario in ("cancel","failure","staleConvert"):
            load()
            assert p.evaluate("!document.querySelector('#btnConvert').disabled"),p.evaluate("({d:window.getAstroLabScientificDatasetState(),t:window.getAstroLabVerifiedTarget(),g:window.AstroLabCalibrationGuard.isLocked(),m:window.STATE.isConversionBlockedByMismatch,why:window.STATE.lastMismatchReasons,obs:document.querySelector('#obscode').value})")
            p.evaluate("s=>window.scenario=s",scenario);before=len(calls);click()
            assert calls[before:]==["convert"],(scenario,calls)
            assert not path.exists()
            assert not p.locator("#journalSubmissionPrompt").is_visible()
            assert not p.locator("#nextObservationPrompt").is_visible(),scenario
        load();p.evaluate("window.scenario='normal'");click()
        assert calls[-4:]==["convert","save","journal","open"],calls
        assert path.exists() and PhotometryBackendEngine.verify_converted_aavso_file(path.read_text())["valid"]
        assert p.locator("#journalSubmissionPrompt").is_visible()
        assert p.evaluate("window.getAstroLabLocalConvertedHistory().sessions[0].submissionStatus")=="pending"
        assert p.locator("#journalSubmissionPrompt strong").text_content()=="out.csv"
        p.locator("#nextObservationPrompt").wait_for(state="visible")
        previous=p.evaluate("({star:document.querySelector('#starid').value,source:window.getAstroLabScientificDatasetState().source,generation:window.getAstroLabScientificDatasetState().generation})")
        p.locator("#btnKeepObservation").click()
        assert not p.locator("#nextObservationPrompt").is_visible()
        assert previous==p.evaluate("({star:document.querySelector('#starid').value,source:window.getAstroLabScientificDatasetState().source,generation:window.getAstroLabScientificDatasetState().generation})")
        assert p.locator("#journalSubmissionPrompt").is_visible()
        p.locator("#journalConfirmLater").click()
        before=len(calls);click()
        assert calls[before:]==["convert"],calls  # duplicate
        assert not p.locator("#journalSubmissionPrompt").is_visible()
        assert not p.locator("#nextObservationPrompt").is_visible()
        load(6.0);before=len(calls);click()
        assert p.evaluate("document.querySelector('#btnConvert').disabled") and len(calls)==before
        load(jd=2461300.2); p.evaluate("window.scenario='staleSave'"); before=len(calls);click()
        assert calls[before:]==["convert","save","journal"],calls
        assert not p.locator("#journalSubmissionPrompt").is_visible()
        assert not p.locator("#nextObservationPrompt").is_visible()
        assert len(S.load_storage_db()["sessions"])==2
        # A real PRO validation payload, through the visible PRO direct-convert handler.
        fits=valid_payload()
        row=fits["observationMetadata"][0]
        row.update(target_id="W UMa",target_ra_deg=145.939,target_dec_deg=55.953,mag=8.2)
        data=fits["csvText"].replace("QA UMi,Non-reference star,0.01,89.8,3,/,10.4","W UMa,Non-reference star,145.939,55.953,3,/,8.2")
        # Use a distinct midtime from previous raw frames.
        data=data.replace("2461300.100","2461301.100").replace("2461300.1","2461301.1")
        for key in ("jd_mid","jd_start","jd_end"):row[key]+=1
        pro={"ok":True,"meta":{"object":"W UMa"},"csv_text":data,"export_csv_text":data,"observation_metadata":[row],
             "frames_read":1,"frames_measured":1,"exportable_count":1,"aavso_eligible":True,"frames":[]}
        delay_pro_journal=True
        p.evaluate("""res=>{window.scenario='normal';window.qaAutoFetchClicks=0;document.querySelector('#btnFetchAll').addEventListener('click',()=>window.qaAutoFetchClicks++);document.querySelector('#btnModeProFits').click();
          window.AstroLabProFits.renderResult(res);
          document.querySelector('#chart').value='';
          // Ordinary Lab transfer has queued a catalogue refresh. Direct conversion
          // immediately afterwards must cancel that queued refresh too.
          document.querySelector('#btnProSendToLabAndAavso').click();
          document.querySelector('#btnProDirectConvertAavso').click();}""",pro)
        p.wait_for_function("window.isAstroLabScientificExportBusy()")
        assert not p.locator("#nextObservationPrompt").is_visible(),"must wait for native save, delayed journal and WebObs"
        p.locator("#journalSubmissionPrompt").wait_for(state="visible",timeout=15000)
        p.locator("#nextObservationPrompt").wait_for(state="visible")
        assert p.evaluate("window.qaAutoFetchClicks")==0, "direct PRO export must not refresh verified catalogue mid-save"
        assert calls[-4:]==["convert","save","journal","open"],(calls,p.evaluate("window.getAstroLabScientificDatasetState()"),p.evaluate("window.STATE.lastMismatchReasons"))
        assert p.locator("#journalSubmissionPrompt").is_visible()
        assert len(S.load_storage_db()["sessions"])==3
        # Lab-only and research data cannot reach the save / portal.
        p.locator("#journalConfirmLater").click()
        # A repeat must not save or open the portal again.
        p.locator("#btnKeepObservation").click()
        before=len(calls)
        p.evaluate("document.querySelector('#btnProDirectConvertAavso').click()")
        p.wait_for_timeout(800)
        assert calls[before:]==["convert"],calls
        assert not p.locator("#journalSubmissionPrompt").is_visible()
        # Explicit source change during a distinct PRO save still blocks opening.
        import copy
        stale=copy.deepcopy(pro)
        stale["csv_text"]=stale["csv_text"].replace("2461301.1","2461302.1")
        stale["export_csv_text"]=stale["csv_text"]
        for key in ("jd_mid","jd_start","jd_end"):stale["observation_metadata"][0][key]+=1
        p.evaluate("""res=>{window.scenario='staleSave';window.AstroLabProFits.renderResult(res);
          document.querySelector('#btnProDirectConvertAavso').click();}""",stale)
        p.wait_for_function("window.getAstroLabScientificDatasetState().source==='unknown'")
        p.wait_for_function("document.querySelector('#statusBox').textContent.includes('SOURCE_CHANGED')")
        assert calls[before:]==["convert","convert","save","journal"],calls
        assert not p.locator("#journalSubmissionPrompt").is_visible()
        assert len(S.load_storage_db()["sessions"])==4
        assert not p.locator("#nextObservationPrompt").is_visible()
        # A missing verified target cannot open the portal, even if FITS metadata looked usable.
        before=len(calls)
        p.evaluate("""res=>{window.scenario='normal';Object.assign(window.STATE,{catalogStarName:null,catalogRa:null,catalogDec:null,simbadCatalogLoaded:false});
          window.AstroLabProFits.renderResult(res);document.querySelector('#btnProDirectConvertAavso').click();}""",stale)
        p.wait_for_timeout(800)
        assert not any(c in ("save","journal","open") for c in calls[before:]),calls
        assert not p.locator("#journalSubmissionPrompt").is_visible()
        p.evaluate("document.querySelector('#btnModeLabOnly').click()")
        before=len(calls);click();assert len(calls)==before
        # Distinct eligible PRO conversion, same native delayed journal path.
        # Start next observation must clear only current source/folder and not
        # the pending journal, configuration, or previously saved archive.
        nextcase=copy.deepcopy(pro)
        nextcase["csv_text"]=nextcase["csv_text"].replace("2461301.1","2461303.1");nextcase["export_csv_text"]=nextcase["csv_text"]
        for key in ("jd_mid","jd_start","jd_end"):nextcase["observation_metadata"][0][key]+=2
        p.evaluate("()=>{"+JS_CATALOG_FIXTURE+"}")
        p.evaluate("""async res=>{
          window.scenario='normal';document.querySelector('#btnModeProFits').click();
          document.querySelector('#starid').value='W UMa';document.querySelector('#chart').value='';
          await window.qaVerifyCatalogue('W UMa',145.939,55.953,'000-BBQ-676');document.querySelector('#chart').value='';
          const a=window.AstroLabProFits,s=a._getState();s.folderPath='night/W_UMa_sub';s.darkPath='dark_session.fit';s.flatPath='flat_session.fit';
          document.querySelector('#proFitsAduCeiling').value='45000';
          a.renderResult(res);document.querySelector('#btnProDirectConvertAavso').click();
        }""",nextcase)
        p.locator("#nextObservationPrompt").wait_for(state="visible",timeout=15000)
        assert p.locator("#journalSubmissionPrompt").is_visible()
        assert calls[-4:]==["convert","save","journal","open"],calls
        history_before=S.load_storage_db()
        assert len(history_before["sessions"])==5
        p.locator("#btnNextObservation").click()
        p.wait_for_function("window.getAstroLabScientificDatasetState().source==='unknown'")
        assert not p.locator("#nextObservationPrompt").is_visible()
        assert p.locator("#journalSubmissionPrompt").is_visible(),"next observation must leave journal mark available"
        reset_state=p.evaluate("""()=>{const s=window.AstroLabProFits._getState();return {star:document.querySelector('#starid').value,folder:s.folderPath,frames:s.previewFrames.length,result:s.result,custom:s.customStars,source:window.getAstroLabScientificDatasetState().source,csv:window._exposedCurrentCsvText,obs:document.querySelector('#obscode').value,adu:document.querySelector('#proFitsAduCeiling').value,dark:s.darkPath,flat:s.flatPath,timer:s.timerId}}""")
        assert reset_state==dict(star="",folder="",frames=0,result=None,custom=None,source="unknown",csv="",obs="TEST",adu="45000",dark="dark_session.fit",flat="flat_session.fit",timer=None),reset_state
        assert history_before==S.load_storage_db(),"next observation must not change durable history"
        if p.evaluate("!!window.AstroLabUXSession"):assert p.evaluate("window.AstroLabUXSession.currentStep")==0
        p.locator("#journalConfirmLater").click()
        before=len(calls)
        # The ordinary Lab transfer and explicit user catalogue action remain available.
        # All HTTPS routes are aborted, so this only observes the existing real listener.
        p.evaluate("""res=>{window.scenario='normal';document.querySelector('#btnModeProFits').click();
          document.querySelector('#starid').value='W UMa';document.querySelector('#chart').value='';
          window.AstroLabProFits.renderResult(res);window.qaAutoFetchClicks=0;
          document.querySelector('#btnProSendToLabAndAavso').click();}""",pro)
        p.wait_for_function("window.qaAutoFetchClicks===1")
        assert len(calls)==before and not p.locator("#journalSubmissionPrompt").is_visible()
        browser.close()
    print("WEBOBS_UI_PASS actual CSV and PRO convert buttons + native converter and archive, save cancel/failure/stale, success, prompt, duplicate, saturation, Lab-only")

if __name__=="__main__":
    native()
    browser()
