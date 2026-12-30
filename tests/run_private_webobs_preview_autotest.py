"""Public policy: legacy closed-test files are refused; no export/preview bypass exists."""
import json
import pathlib
import re
import sys
from unittest.mock import patch

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Source_and_Build"))
sys.path.insert(0,str(ROOT/"tests"))
from backend.export_contract import WEBOBS_PREVIEW_MARKER, PRIVATE_DIAGNOSTIC_MARKER, is_private_webobs_preview
from backend.astrolab_backend_core import PhotometryBackendEngine,AavsoNativeAndStorageService
from desktop_launcher import AstroLabDiskBridge
import run_localization_autotest as loc
from catalog_identity_fixture import with_catalog_fixture

def fixture(**overrides):
    """Synthetic metadata fixture, no real observation or AAVSO submission."""
    r=dict(jd_mid=2461360.492931609,mag=8.65204,merr=.056382,
           target_id="W UMa",identity_verified=True,calibrated=True,source="FITS_VSP",
           filter="TG",transformed=False,mtype="STD",chartid="XTEST1",time_scale="UTC",
           comparisons=[dict(id="C001",catalog_mag=9.0,inst_mag=-8.0,saturated=False),
                        dict(id="C002",catalog_mag=10.0,inst_mag=-7.0,saturated=False)],
           check=dict(id="K001",catalog_mag=10.5,inst_mag=-6.5,calculated_mag=10.51,saturated=False),
           cname="ENSEMBLE",cmag="na",kname="K001",kmag=10.51,valid_refs=2,
           target_saturated=True,aavso_eligible=False,
           export_reasons=["SAT_TARGET","UNCERTAINTY_UNVERIFIED_GAIN_AND_CHECK_REPEATABILITY"])
    r.update(overrides)
    return r


# Static fixture representing a historical marked file. No production generator,
# no real observation, no submission.
LEGACY_EXTENDED=("#TYPE=Extended\n#OBSCODE=TEST\n#SOFTWARE=AstroLab old private test\n"
                 "#DELIM=,\n#DATE=JD\n#OBSTYPE=CCD\n"
                 "QA UMi,2461300.100001,10.4000,0.0140,TG,NO,STD,ENSEMBLE,na,K1,11.0200,na,na,NEW123,WEBOBS_PREVIEW_ONLY; DO NOT SUBMIT; SAT_TARGET\n")
LEGACY_DIAGNOSTIC="diagnostic_only,scientific_eligible,frame_file\nTEST_NOT_FOR_AAVSO,NO,a.fit\n"

def test_native():
    b=object.__new__(AstroLabDiskBridge)
    assert not hasattr(b,"backend_save_private_webobs_preview") and not hasattr(b,"backend_private_test_report_enabled")
    for marker,content in [(WEBOBS_PREVIEW_MARKER,LEGACY_EXTENDED),(PRIVATE_DIAGNOSTIC_MARKER,LEGACY_DIAGNOSTIC)]:
        assert is_private_webobs_preview(content,"renamed.csv")
        assert is_private_webobs_preview("",marker.lower()+"_old.csv")
        assert not PhotometryBackendEngine.verify_converted_aavso_file(content)["valid"]
        with patch("backend.astrolab_backend_core.get_program_converted_storage_dir",side_effect=AssertionError("No storage access allowed")):
            result=AavsoNativeAndStorageService.save_converted_session("W UMa","TEST","S30PRO","renamed.csv",content)
            assert not result["ok"] and result["errorCode"]==WEBOBS_PREVIEW_MARKER
        assert b.backend_save_scientific_csv({"content":content,"fileName":"renamed.csv"})["errorCode"]=="INVALID_EXPORT"
    print("PUBLIC_LEGACY_PRIVATE_FILES_NATIVE_REJECTION_PASS")

def test_browser():
    ui=ROOT/"Source_and_Build/pwa_mobile_and_electron"
    html=(ui/"index.html").read_text(encoding="utf-8")
    for filename in ["astrolab_styles.css","astrolab_view_template.js","astrolab_engine_bridge.js"]:
        text=(ui/filename).read_text(encoding="utf-8")
        if filename.endswith(".css"):html=re.sub(r'<link[^>]+astrolab_styles\.css[^>]*>',lambda m:f"<style>{text}</style>",html)
        else:html=re.sub(r'<script[^>]+'+re.escape(filename)+r'[^>]*></script>',lambda m:f"<script>{text}</script>",html)
    js=r"""
(async()=>{
 const $=id=>document.getElementById(id),wait=ms=>new Promise(r=>setTimeout(r,ms));
 $("splashModal")?.remove();
 const absent=()=>!$("btnProPrivateWebObsPreview")&&!$("btnPrivateTestCsv")&&!$("btnProPrivateTestCsv");
 let privateCalls=0,nativeConverted=0,history=0,browser=0;
 window.pywebview={api:{
  backend_private_test_report_enabled:async()=>{privateCalls++;return true},
  backend_save_private_test_report:async()=>{privateCalls++;return {ok:true}},
  backend_save_private_webobs_preview:async()=>{privateCalls++;return {ok:true}},
  backend_convert_csv:async()=>{nativeConverted++;return {ok:false}},
  backend_save_converted_session:async()=>{history++;return {ok:false}},
  backend_open_webobs:async()=>{browser++;return {ok:false}}
 }};
 const absentBefore=absent();
 window.dispatchEvent(new Event("pywebviewready"));await wait(100);
 $("starid").value="W UMa";$("obscode").value="TEST";$("ra").value="145.939";$("dec").value="55.953";
 await window.qaVerifyCatalogue("W UMa",145.939,55.953,"000-BBQ-676");
 $("btnModeProFits").click();
 const f=FRAME;
 window.AstroLabProFits.renderResult({ok:true,meta:{object:"W UMa"},frames_read:1,frames_measured:1,exportable_count:0,aavso_eligible:false,rejection_summary:{SAT_TARGET:1},frames:[{filename:"a.fit",...f}]});
 await wait(100);
 const fitsBlocked=$("btnConvert").disabled&&$("btnProDirectConvertAavso").disabled;
 const archiveBefore=JSON.stringify(window.getAstroLabLocalConvertedHistory());
 let localReject=true,oldHistoryRejected=true,journalRejected=true;
 for(const content of TEST_CONTENTS){
   localReject&&=!window.verifyAstroLabExtendedStructure(content).valid;
   let refused=false;try{await window.registerSentFileContentToDb(content,"renamed.csv")}catch(error){refused=String(error?.message||error)==="INVALID_CONTENT";}
   oldHistoryRejected&&=refused&&JSON.stringify(window.getAstroLabLocalConvertedHistory())===archiveBefore;
   journalRejected&&=(await window.recordConvertedSessionAndRefreshCurve({content,fileName:"renamed.csv"}))===false;
 }
 const langs=Array.from($("langSelect").options).map(o=>o.value),warnings=new Set();
 let localizedAbsent=true;
 for(const lang of langs){$("langSelect").value=lang;$("langSelect").dispatchEvent(new Event("change"));await wait(50);localizedAbsent&&=absent();warnings.add(window.AstroLabPrivatePreviewWarning());}
 const noHistory=privateCalls===0&&nativeConverted===0&&history===0&&browser===0&&!window.STATE.lastConvertedContent;
 return JSON.stringify({absentBefore,fitsBlocked,localizedAbsent,localizedLegacyWarning:langs.length>=8&&warnings.size>=8,localReject,oldHistoryRejected,journalRejected,noHistory});
})()
""".replace("FRAME",json.dumps(fixture())).replace("TEST_CONTENTS",json.dumps([LEGACY_EXTENDED,LEGACY_DIAGNOSTIC]))
    result=json.loads(loc.eval_in_browser(with_catalog_fixture(html),js,port=9326,await_promise=True,wait_ms=1000))
    assert all(result.values()),result
    print("PUBLIC_PRIVATE_UI_ABSENT_LEGACY_REJECTION_PASS",result)

if __name__=="__main__":
    test_native()
    test_browser()
