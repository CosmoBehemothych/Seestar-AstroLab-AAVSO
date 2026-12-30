"""Actual redesigned-route save-to-WebObs acceptance test. Never sends observations or opens real portal."""
import os
from pathlib import Path
import sys
import tempfile
import types
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Source_and_Build"))
sys.path.insert(0,str(ROOT/"tests"))
from desktop_launcher import AstroLabDiskBridge
import desktop_launcher as launcher
from backend.astrolab_backend_core import AavsoNativeAndStorageService as S, PhotometryBackendEngine
from run_export_contract_autotest import valid_payload, HEADER
from catalog_identity_fixture import prime_native, verify_ui

URL="https://apps.aavso.org/v2/data/submit/photometry/?preview=false"

def fixture(mag=8.2,jd=2461300.1):
    end=jd+10/86400
    def row(n,role,ra,dec,ref,m):
        return ",".join(map(str,[n,role,ra,dec,4,ref,m,.03,100,100,"10s","2026.11.01 00:00:00",f"{jd:.9f}","","2026.11.01 00:00:10",f"{end:.9f}","","true",100]))
    return "\n".join([HEADER.rsplit(",",2)[0]]+[row("","reference star",150+i,56,m,m-.02) for i,m in enumerate([10,11,12,13])]+[row("W UMa","Non-reference star",145.939,55.953,"/",mag)])

def browser():
    from playwright.sync_api import sync_playwright
    from ux_stage_test_helpers import install_navigation, real_route, real_step
    from ux_secondary_navigation import show_settings_control
    install_navigation()
    index=ROOT/"Source_and_Build/pwa_mobile_and_electron/index.html"
    with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{"ASTROLAB_STORAGE_DIR":td}), sync_playwright() as pw:
        prime_native(S,'W UMa',145.939,55.953)
        bridge=object.__new__(AstroLabDiskBridge)
        calls=[]
        path=Path(td)/"out.csv"
        bridge._window=types.SimpleNamespace(create_file_dialog=lambda *a,**kw:[str(path)])
        opts={"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage"]}
        if os.environ.get("ASTROLAB_CHROMIUM_EXECUTABLE"):opts["executable_path"]=os.environ["ASTROLAB_CHROMIUM_EXECUTABLE"]
        browser=pw.chromium.launch(**opts)
        ctx=browser.new_context(viewport={"width":1500,"height":1000})
        ctx.route("https://**/*",lambda r:r.abort());ctx.route("http://**/*",lambda r:r.abort())
        p=ctx.new_page();errors=[];p.on("pageerror",lambda e: errors.append(str(e)))
        def convert(payload):
            calls.append("convert")
            return bridge.backend_convert_csv(payload)
        def save(payload):
            calls.append("save")
            with patch.dict(sys.modules,{"webview":types.SimpleNamespace(FileDialog=types.SimpleNamespace(SAVE=30))}):
                return bridge.backend_save_scientific_csv(payload)
        def journal(payload):
            calls.append("journal")
            return bridge.backend_save_converted_session(payload)
        def opener():
            calls.append("open")
            with patch("webbrowser.open",return_value=True) as mocked:
                result=bridge.backend_open_webobs()
                mocked.assert_called_once_with(URL,new=2)
                return result
        for n,f in [("nativeConvert",convert),("nativeSave",save),("nativeJournal",journal),("nativeOpen",opener)]:
            p.expose_function(n,f)
        p.goto(index.as_uri());p.wait_for_function("!!window.AstroLabUXShell")
        if p.locator("#btnCloseSplash").is_visible():p.locator("#btnCloseSplash").click()
        if p.locator("#uxgTourSkip").is_visible():p.locator("#uxgTourSkip").click()
        p.locator("#uxNav-session").click();p.wait_for_function("window.AstroLabUXShell.currentRoute==='session'")
        def real_click(id):
            target=p.locator('#'+id)
            if not target.is_visible():
                for d in target.locator('xpath=ancestor::details[not(@open)]').all():
                    if d.locator(':scope > summary').is_visible():d.locator(':scope > summary').click()
            target.click()
        p.evaluate("""raw=>{window.raw=raw;window.scenario='normal';window.pywebview={api:{
            backend_choose_csv_folder:async()=>({ok:true,files:[{name:'a.csv',text:window.raw}]}),
            backend_convert_csv:async p=>{let r=await nativeConvert(p);if(window.scenario==='staleConvert')window.clearAstroLabScientificDataset();return r;},
            backend_save_scientific_csv:async p=>{if(window.scenario==='cancel')return {ok:false,cancelled:true};if(window.scenario==='failure')return {ok:false,errorCode:'SAVE_FAILED'};
               let r=await nativeSave(p);if(window.scenario==='staleSave')window.clearAstroLabScientificDataset();return r;},
            backend_save_converted_session:async p=>nativeJournal(p),
            backend_open_webobs:async()=>nativeOpen()
          }};window.dispatchEvent(new Event('pywebviewready'));
          const $=id=>document.getElementById(id);$('starid').value='W UMa';$('obscode').value='TEST';$('ra').value='145.939';$('dec').value='55.953';
          // Catalogue fields are no longer sufficient authority; verify through fixture transport below.
        }""",fixture())
        verify_ui(p,"W UMa",145.939,55.953)
        def acknowledge_warnings():
            # Original astronomy warning was bypassed by legacy DOM .click().
            # Explicitly acknowledge the real user warning; do not alter flags.
            # The saturation scenario can display a calibration guard above
            # the altitude warning. Close only the actual top warning, never
            # tick a permission/override checkbox or click through a modal.
            for _ in range(3):
                top=p.evaluate('''()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal']].filter(([id])=>{const e=document.getElementById(id);return e?.classList.contains('open')&&e.getClientRects().length}).sort((a,b)=>(parseInt(getComputedStyle(document.getElementById(b[0])).zIndex)||0)-(parseInt(getComputedStyle(document.getElementById(a[0])).zIndex)||0))[0]||null''')
                if not top:break
                real_click(top[1]);p.locator('#'+top[0]).wait_for(state='hidden')
        def load(mag=8.2,jd=2461300.1):
            p.evaluate("raw=>{window.raw=raw}",fixture(mag,jd));real_click("btnModeExportAavso");real_click("btnSelectPerFrameFolder")
            p.wait_for_function("window.getAstroLabScientificDatasetState().source==='seestar_per_frame'")
            p.wait_for_timeout(300);acknowledge_warnings()
        def click():
            # The catalogue operation now follows the actual asynchronous UI path.
            # Explicitly enter the Export step after the source/quality transition;
            # never rely on the generic test helper's opportunistic hidden-control move.
            if p.locator('#btnConvert').is_enabled():
                real_route(p,'session');real_step(p,4)
                p.locator('#btnConvert').wait_for(state='visible');p.wait_for_timeout(350)
                if p.evaluate('window.AstroLabUXSession.currentStep')!=4:real_step(p,4)
                acknowledge_warnings()
                try:real_click('btnConvert')
                except Exception:
                    print('UX_WEBOBS_CLICK_DIAGNOSTIC',p.evaluate("()=>({route:window.AstroLabUXShell.currentRoute,step:window.AstroLabUXSession.currentStep,mode:document.body.className,visible:document.querySelector('#btnConvert').getClientRects().length,parked:!!document.querySelector('#btnConvert').closest('[inert],.uxsw-parked,.ux-parked'),dialogs:[...document.querySelectorAll('.ios-modal-backdrop.open')].map(e=>e.id)})"))
                    raise
            else:assert p.locator('#btnConvert').is_disabled()
            p.wait_for_timeout(800)
        for scenario in ("cancel","failure","staleConvert"):
            load()
            assert p.evaluate("!document.querySelector('#btnConvert').disabled"),p.evaluate("({d:window.getAstroLabScientificDatasetState(),t:window.getAstroLabVerifiedTarget(),g:window.AstroLabCalibrationGuard.isLocked(),m:window.STATE.isConversionBlockedByMismatch,why:window.STATE.lastMismatchReasons,obs:document.querySelector('#obscode').value})")
            p.evaluate("s=>window.scenario=s",scenario);before=len(calls);click()
            assert calls[before:]==["convert"],(scenario,calls)
            assert not path.exists()
            assert not p.locator("#journalSubmissionPrompt").is_visible()
        load();p.evaluate("window.scenario='normal'");click()
        assert calls[-4:]==["convert","save","journal","open"],calls
        assert path.exists() and PhotometryBackendEngine.verify_converted_aavso_file(path.read_text())["valid"]
        assert p.locator("#journalSubmissionPrompt").is_visible()
        assert p.evaluate("window.getAstroLabLocalConvertedHistory().sessions[0].submissionStatus")=="pending"
        assert p.locator("#journalSubmissionPrompt strong").text_content()=="out.csv"
        p.locator("#journalConfirmLater").click()
        before=len(calls);click()
        assert calls[before:]==["convert"],calls  # duplicate
        assert not p.locator("#journalSubmissionPrompt").is_visible()
        load(6.0);before=len(calls);click()
        assert p.evaluate("document.querySelector('#btnConvert').disabled") and len(calls)==before
        # Saturated/out-of-range synthetic input may also raise identity/brightness
        # mismatch. Acknowledge only after checking strict lock; do not override it.
        if p.locator('#criticalMismatchModal').is_visible():
            real_click('btnCritModalClose');p.locator('#criticalMismatchModal').wait_for(state='hidden')
            assert p.evaluate("document.querySelector('#btnConvert').disabled") and len(calls)==before
        load(jd=2461300.2); p.evaluate("window.scenario='staleSave'"); before=len(calls);click()
        assert calls[before:]==["convert","save","journal"],calls
        assert not p.locator("#journalSubmissionPrompt").is_visible()
        assert len(S.load_storage_db()["sessions"])==2
        # A real PRO validation payload, through the visible PRO direct-convert handler.
        fits=valid_payload()
        row=fits["observationMetadata"][0]
        row.update(target_id="W UMa",target_ra_deg=145.939,target_dec_deg=55.953,mag=8.2)
        data=fits["csvText"].replace("SZ Lyn,Non-reference star,0.01,89.8,3,/,10.4","W UMa,Non-reference star,145.939,55.953,3,/,8.2").replace("QA UMi,Non-reference star,0.01,89.8,3,/,10.4","W UMa,Non-reference star,145.939,55.953,3,/,8.2")
        # Use a distinct midtime from previous raw frames.
        data=data.replace("2461300.100","2461301.100").replace("2461300.1","2461301.1")
        for key in ("jd_mid","jd_start","jd_end"):row[key]+=1
        pro={"ok":True,"meta":{"object":"W UMa"},"csv_text":data,"export_csv_text":data,"observation_metadata":[row],
             "frames_read":1,"frames_measured":1,"exportable_count":1,"aavso_eligible":True,"frames":[]}
        real_click('btnModeProFits')
        if p.evaluate('!!window.AstroLabUXSession'):real_route(p,'fits')
        p.wait_for_function("window.AstroLabUXShell.currentRoute==='fits'")
        p.evaluate("res=>{window.scenario='normal';window.AstroLabProFits.renderResult(res)}",pro)
        # Valid synthetic PRO results may also show an observational altitude
        # warning (round4 genuine modal blocked the click). Acknowledge the real
        # display warning, never check an override or bypass validation.
        p.wait_for_function("window.getAstroLabScientificDatasetState().source==='fits_pro'")
        p.wait_for_timeout(300);acknowledge_warnings()
        assert p.locator('#btnProDirectConvertAavso').is_enabled(),p.evaluate("window.getAstroLabScientificDatasetState()")
        real_click('btnProDirectConvertAavso')
        p.wait_for_timeout(1000)
        assert calls[-4:]==["convert","save","journal","open"],(calls,p.evaluate("window.getAstroLabScientificDatasetState()"),p.evaluate("window.STATE.lastMismatchReasons"))
        assert p.locator("#journalSubmissionPrompt").is_visible()
        assert len(S.load_storage_db()["sessions"])==3
        # Lab-only and research data cannot reach the save / portal.
        p.locator("#journalConfirmLater").click();real_click("btnModeLabOnly");p.wait_for_function("window.AstroLabUXShell.currentRoute==='session'")
        before=len(calls);click();assert len(calls)==before
        assert not errors,errors
        browser.close()
    print("UX_WEBOBS_ROUTE_PASS actual CSV and PRO convert buttons + native converter and archive, save cancel/failure/stale, success, prompt, duplicate, saturation, Lab-only")


if __name__=="__main__":browser()
