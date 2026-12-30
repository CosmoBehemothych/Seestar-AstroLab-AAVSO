#!/usr/bin/env python3
"""Real browser regression for localized common notices and safe history deletion."""
from pathlib import Path
import json
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tests"))
import run_localization_autotest as loc

def native_reset_unit():
    import tempfile
    from unittest.mock import patch
    import threading
    sys.path.insert(0,str(ROOT/"Source_and_Build"))
    import desktop_launcher as dl
    class FakeStorage:
        result = {"ok":False}
        @classmethod
        def reset_all_user_data(cls):return cls.result
    bridge=object.__new__(dl.AstroLabDiskBridge)
    bridge._lock=threading.Lock()
    bridge._store={"seestar_obs_tracker_db_v1":"[1]","seestar_converted_photometry_db_v1":json.dumps({"points":[1]}),"seestar_user_lang":"ru"}
    with tempfile.TemporaryDirectory() as td, patch.object(dl,"AavsoNativeAndStorageService",FakeStorage):
        bridge.json_path=str(Path(td)/"store.json");bridge.js_path=str(Path(td)/"store.js")
        before=dict(bridge._store)
        assert not bridge.backend_reset_all_user_data()["ok"] and bridge._store==before
        FakeStorage.result={"ok":True}
        assert bridge.backend_reset_all_user_data()["ok"]
        assert bridge._store["seestar_user_lang"]=="ru"
        assert bridge._store["seestar_obs_tracker_db_v1"]=="[]"
        assert not json.loads(bridge._store["seestar_converted_photometry_db_v1"])["points"]
        assert Path(bridge.json_path).is_file()
    print("NATIVE_RESET_SUCCESS_AND_FAILURE_PASS")

def main():
    native_reset_unit()
    p=ROOT/"Source_and_Build/pwa_mobile_and_electron"
    css=(p/"astrolab_styles.css").read_text(encoding="utf-8")
    tpl=(p/"astrolab_view_template.js").read_text(encoding="utf-8")
    js=(p/"astrolab_engine_bridge.js").read_text(encoding="utf-8")
    hdr="Star,Type,RA,Dec,RefStars,RefMag,Mag,Merr,X,Y,Exposure,UTC Start,JD Start,MJD Start,UTC End,JD End,MJD End,Target,SNR"
    row="W UMa,Non-reference star,145.943,55.954,15,/,7.580,0.181,926,2063,20.0s,2026.11.16 03:31:54,2461360.522160,61360.022160,2026.11.16 03:32:14,2461360.522395,61360.022395,true,157.0"
    obs=[{"id":"test1","star":"W UMa","date":"2026-11-16","frames":13,"scope":"S50","filter":"TG","durationMin":5,"fileName":"unlinked_tracker.csv"},{"id":"test2","star":"W Ursae Majoris","date":"2026-11-16","frames":2,"scope":"S50","filter":"TG","durationMin":1,"fileName":"old.csv"}]
    db={"version":"test","sessions":[{"star":"W UMa","fileName":"test.csv"}],"points":[{"star":"W UMa","jd":2461360.522278,"fileName":"test.csv","mag":7.5,"band":"TG","obscode":"TEST"}]}
    data={"seestar_user_lang":"en","lang":"en","seestar_obs_tracker_db_v1":json.dumps(obs),"seestar_converted_photometry_db_v1":json.dumps(db)}
    doc=f"""<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head>
    <body><div id="app"></div><script>{tpl}</script><script>window.__SEESTAR_DISK_STORE__={json.dumps(data)};window._testRows={json.dumps([hdr,row])};</script><script>{js}</script></body></html>"""
    result=loc.eval_in_browser(doc,r"""(async()=>{
      const sel=document.getElementById("langSelect"), tc=document.getElementById("toastContainer");
      const pause=()=>new Promise(r=>setTimeout(r,90));
      const removed=()=>window.analyzeAndFilterDuplicateAndOldCsvRows(window._testRows,"W UMa").removedRows.length;
      const before=JSON.stringify(window.getAstroLabLocalConvertedHistory()); const beforeDup=removed();
      window.pywebview={api:{save_store_item:async()=>true,backend_export_diagnostic_report:async()=>({ok:true,path:"fixture.txt"}),backend_reset_all_user_data:async()=>({ok:false,errorCode:"RESET_FAILED"})}};
      window.renderObsTrackerModal();
      sel.value="ru"; sel.dispatchEvent(new Event("change",{bubbles:true}));
      document.querySelector(".btn-obs-del").click();
      let afterRemove=window.getObsTrackerRecords().length, afterDup=removed(), afterDb=JSON.stringify(window.getAstroLabLocalConvertedHistory());
      const deleteNotice=tc.textContent;
      document.querySelector(".ios-toast-undo-btn").click();
      let afterUndo=window.getObsTrackerRecords().length, undoDb=JSON.stringify(window.getAstroLabLocalConvertedHistory());
      window.confirm=()=>false;
      document.getElementById("btnObsDeleteAll").click();
      const cancelDelete=window.getObsTrackerRecords().length;
      const msgs={};
      for(const lng of ["en","ru","es","de","fr","zh","cs","ber"]){
        sel.value=lng;sel.dispatchEvent(new Event("change",{bubbles:true}));
        await window.AstroLabDiagBridge.exportReport();
        const diag=tc.lastElementChild?.textContent||"";
        window.autoDetectFwhmForActiveConditions(true);
        const seeing=tc.lastElementChild?.textContent||"";
        const duplicate=window.analyzeAndFilterDuplicateAndOldCsvRows(window._testRows,"W UMa").warningSummaryPlain;
        const verify=window.AstroLabDesktopUX.verifyIssue("Required #OBSTYPE=CCD");
        const api=window.AstroLabDesktopUX.targetToolError("invalid_key");
        msgs[lng]={diag,seeing,duplicate,verify,api};
      }
      sel.value="ru";sel.dispatchEvent(new Event("change",{bubbles:true}));
      window.confirm=()=>true;
      const failedReset=await window.performFullUserDataReset(false);
      const failDb=JSON.stringify(window.getAstroLabLocalConvertedHistory());
      const failText=tc.lastElementChild?.textContent||"";
      window.pywebview.api.backend_reset_all_user_data=async()=>({ok:true});
      const succeededReset=await window.performFullUserDataReset(false);
      return {beforeDup,afterRemove,afterDup,afterUndo,cancelDelete,unchanged:before===afterDb&&before===undoDb&&before===failDb,
              deleteNotice,msgs,failedReset,failText,succeededReset,afterReset:window.getObsTrackerRecords().length,registryAfterReset:window.getAstroLabLocalConvertedHistory().points.length};
    })()""",port=9298,await_promise=True,wait_ms=1200)
    print("NOTICE_HISTORY_RESULT",json.dumps(result,ensure_ascii=False))
    assert result["beforeDup"]==result["afterDup"]==1
    assert result["afterRemove"]==1 and result["afterUndo"]==2 and result["cancelDelete"]==2 and result["unchanged"]
    assert "защита от дублей" in result["deleteNotice"]
    for field in ("diag","seeing","duplicate","verify","api"):
        values=[x[field] for x in result["msgs"].values()]
        assert len(set(values))==8 and all(values), (field,values)
    assert result["failedReset"] is False and "Сброс не завершён" in result["failText"]
    assert result["succeededReset"] is True and result["afterReset"]==0 and result["registryAfterReset"]==0
    print("NOTIFICATION_HISTORY_DEDUP_PROTECTION_ALL_PASS")

if __name__=="__main__": main()
