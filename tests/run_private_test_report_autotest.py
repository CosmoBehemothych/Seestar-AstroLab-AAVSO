"""Public policy: closed-test CSV generator and APIs are absent; scientific gates remain."""
import importlib.util
import json
import pathlib
import re
import sys
import tempfile
import types
from unittest.mock import patch

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Source_and_Build"))
sys.path.insert(0,str(ROOT/"tests"))
sys.path.insert(0,str(ROOT/"Source_and_Build/tools"))
from backend.astrolab_backend_core import PhotometryBackendEngine,AavsoNativeAndStorageService
from desktop_launcher import AstroLabDiskBridge
import run_localization_autotest as loc
from verify_private_test_archive import verify_archive

REMOVED_APIS=("backend_private_test_report_enabled","backend_save_private_test_report","backend_save_private_webobs_preview")
def test_native():
    assert importlib.util.find_spec("backend.private_test_report") is None
    b=object.__new__(AstroLabDiskBridge)
    assert all(not hasattr(b,api) for api in REMOVED_APIS)
    with tempfile.TemporaryDirectory() as td:
        folder=pathlib.Path(td)
        (folder/"private_test_report.flag").write_text("ASTROLAB_PRIVATE_ALPHA11_TEST_NOT_FOR_AAVSO",encoding="ascii")
        with patch.object(sys,"frozen",True,create=True),patch.object(sys,"_MEIPASS",str(folder),create=True):
            assert all(not hasattr(b,api) for api in REMOVED_APIS)
        # No private generator in the source or packer even with a legacy marker present.
        assert not (ROOT/"Source_and_Build/backend/private_test_report.py").exists()
        build=(ROOT/"Build_Local_Windows.ps1").read_text()
        workflow=(ROOT/".github/workflows/build.yml").read_text()
        assert "PrivateTestReport" not in build and "private_test_report.flag" not in build
        assert "backend.private_test_report" not in build and "-PrivateTestReport" not in workflow
        legacy="diagnostic_only,scientific_eligible,frame_file\nTEST_NOT_FOR_AAVSO,NO,a.fit\n"
        assert not PhotometryBackendEngine.verify_converted_aavso_file(legacy)["valid"]
        with patch("backend.astrolab_backend_core.get_program_converted_storage_dir",side_effect=AssertionError("No storage access allowed")):
            assert not AavsoNativeAndStorageService.save_converted_session("W UMa","TEST","S30PRO","renamed.csv",legacy)["ok"]
        assert not b.backend_save_scientific_csv({"content":legacy,"fileName":"renamed.csv"})["ok"]
    # Unit-check the archive policy itself; the actual one-file archive is checked
    # after packaging on Windows, so a missing PYZ or UI cannot pass.
    class Archive:
        def __init__(self, names=(), modules=(), ui=b"legitimate scientific UI"):
            self.toc={"PYZ.pyz":(0,0,0,0,'z'),"pwa_mobile_and_electron/astrolab_engine_bridge.js":(0,0,0,0,'x')}
            self.toc.update({n:(0,0,0,0,'x') for n in names})
            self.modules=modules;self.ui=ui
        def open_embedded_archive(self,name):return types.SimpleNamespace(toc={n:None for n in self.modules})
        def extract(self,name):return self.ui
    verify_archive(Archive())
    tampered=[Archive(names=["private_test_report.flag"]),Archive(names=["backend/private_test_report.py"]),
              Archive(modules=["backend.private_test_report"]),Archive(ui=b"backend_save_private_webobs_preview")]
    a=Archive();a.toc.pop("PYZ.pyz");tampered.append(a)
    for archive in tampered:
        try:verify_archive(archive)
        except ValueError:pass
        else:raise AssertionError("Private/malformed archive escaped policy")
    print("PUBLIC_PRIVATE_CAPABILITY_NATIVE_ABSENCE_PASS")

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
 const absent=()=>!$("btnPrivateTestCsv")&&!$("btnProPrivateTestCsv")&&!$("btnProPrivateWebObsPreview");
 let privateCalls=0,nativeConverted=0,history=0,browser=0;
 const jd=2461300.1, end=2461300.1002314815;
 const header="Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR";
 const row=(n,r,ra,dec,ref,mag)=>[n,r,ra,dec,4,ref,mag,.03,100,100,"20s","2026.11.01 00:00:00",jd,"","2026.11.01 00:00:20",end,"","true",100].join(",");
 const raw=[header,...[10,11,12,13].map((m,i)=>row("","reference star",150+i,56,m,m-.02)),row("W UMa","Non-reference star",145.939,55.953,"/",7.1)].join("\n");
 window.pywebview={api:{
   backend_private_test_report_enabled:async()=>{privateCalls++;return true},
   backend_save_private_test_report:async()=>{privateCalls++;return {ok:true}},
   backend_save_private_webobs_preview:async()=>{privateCalls++;return {ok:true}},
   backend_choose_csv_folder:async()=>({ok:true,files:[{name:"good.csv",text:raw},{name:"invalid.csv",text:"invalid"}]}),
   backend_convert_csv:async()=>{nativeConverted++;return {ok:false}},
   backend_save_converted_session:async()=>{history++;return {ok:true}},
   backend_open_webobs:async()=>{browser++;return {ok:true}}
 }};
 const absentBefore=absent();
 window.dispatchEvent(new Event("pywebviewready"));await wait(150);
 $("starid").value="W UMa";$("obscode").value="TEST";$("ra").value="145.939";$("dec").value="55.953";
 Object.assign(window.STATE,{catalogStarName:"W UMa",catalogRa:145.939,catalogDec:55.953,simbadCatalogLoaded:true,isConversionBlockedByMismatch:false});
 $("btnSelectPerFrameFolder").click();await wait(400);
 const csvBlocked=$("btnConvert").disabled&&window.getAstroLabScientificDatasetState().blockReason==="SATURATION_RISK";
 const csvPrivateAbsent=absent();
 $("btnModeProFits").click();
 window.AstroLabProFits.renderResult({ok:true,meta:{object:"W UMa"},frames_read:2,frames_measured:1,exportable_count:0,aavso_eligible:false,rejection_summary:{SAT_TARGET:1,NO_TARGET_FLUX:1},frames:[{filename:"a.fit",mag:7.1,merr:.1,target_saturated:true,export_reasons:["SAT_TARGET"]},{filename:"b.fit",mag:null,merr:null,export_reasons:["NO_TARGET_FLUX"]}]});
 await wait(100);
 const fitsBlocked=$("btnConvert").disabled&&$("btnProDirectConvertAavso").disabled;
 const fitsPrivateAbsent=absent();
 const noHistory=privateCalls===0&&nativeConverted===0&&history===0&&browser===0&&!window.STATE.lastConvertedContent;
 return JSON.stringify({absentBefore,csvBlocked,csvPrivateAbsent,fitsBlocked,fitsPrivateAbsent,noHistory});
})()
"""
    result=json.loads(loc.eval_in_browser(html,js,port=9298,await_promise=True,wait_ms=1000))
    assert all(result.values()),result
    print("PUBLIC_SATURATION_AND_PRIVATE_UI_ABSENCE_PASS",result)

if __name__=="__main__":
    test_native()
    test_browser()
