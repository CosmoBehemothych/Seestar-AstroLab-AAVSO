"""Private journal: authoritative storage, exact delete/undo, real UI and 8 languages.
No calls to AAVSO; all data synthetic and isolated.
"""
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Source_and_Build"))
from backend.astrolab_backend_core import AavsoNativeAndStorageService as S, atomic_write_json

def csv(jd,mag=10):
    return f"#TYPE=EXTENDED\n#OBSCODE=TEST\n#DELIM=,\n#DATE=JD\n#OBSTYPE=CCD\nSZ Lyn,{jd},{mag},0.03,TG,NO,STD,ENSEMBLE,na,na,na,na,na,na,SRC=seestar_per_frame\n"

def native():
    with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{"ASTROLAB_STORAGE_DIR":td}):
        a=S.save_converted_session("SZ Lyn","TEST","S50","same.csv",csv(2461300.1))
        b=S.save_converted_session("SZ Lyn","TEST","S50","same.csv",csv(2461300.2))
        assert a["ok"] and b["ok"] and a["sessionId"]!=b["sessionId"]
        aid,bid=a["sessionId"],b["sessionId"]
        j=S.journal_action()
        assert len(j["db"]["sessions"])==2 and all(s["submissionStatus"]=="pending" for s in j["db"]["sessions"])
        assert S.journal_action("mark",aid,"user_sent")["ok"]
        assert not S.journal_action("mark",bid,"verified")["ok"]
        j=S.journal_action()
        assert {s["id"]:s["submissionStatus"] for s in j["db"]["sessions"]}=={aid:"user_sent",bid:"pending"}
        assert all(p["status"]=="converted_not_submitted" for p in j["db"]["points"])
        removed=S.journal_action("delete",aid)
        assert removed["ok"] and removed["removedPoints"]==1 and len(removed["db"]["sessions"])==1
        assert removed["db"]["points"][0]["sessionId"]==bid
        restored=S.journal_action("undo",undo_token=removed["undoToken"])
        assert restored["ok"] and len(restored["db"]["points"])==2
        assert next(s for s in restored["db"]["sessions"] if s["id"]==aid)["submissionStatus"]=="user_sent"
        assert not S.journal_action("undo",undo_token=removed["undoToken"])["ok"]
        # Explicit reconversion creates a new local ID, old undo must not overwrite it.
        removed=S.journal_action("delete",aid)
        new=S.save_converted_session("SZ Lyn","TEST","S50","same.csv",csv(2461300.1))
        assert new["ok"] and new["sessionId"]!=aid
        assert not S.journal_action("undo",undo_token=removed["undoToken"])["ok"]
        # Legacy migration does not infer a submission from prior conversion.
        d=S.load_storage_db();d["sessions"].append({"star":"W UMa","fileName":"legacy.csv"})
        atomic_write_json(S.get_storage_db_path(),d)
        legacy=next(s for s in S.journal_action()["db"]["sessions"] if s["fileName"]=="legacy.csv")
        assert legacy["id"] and "submissionStatus" not in legacy
        assert S.reset_all_user_data()["ok"]
        assert S.journal_action()["db"]["sessions"]==[] and S.journal_action()["db"]["points"]==[]
        assert not S.journal_action("undo",undo_token=removed["undoToken"])["ok"]
    print("JOURNAL_NATIVE_PASS exact identity, marks, duplicate release, undo, legacy, reset")

def browser():
    from playwright.sync_api import sync_playwright
    from ux_stage_test_helpers import install_navigation, real_route, real_step
    from ux_secondary_navigation import show_settings_control
    install_navigation()
    index=ROOT/"Source_and_Build/pwa_mobile_and_electron/index.html"
    with sync_playwright() as pw:
        opts={"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage"]}
        if os.environ.get("ASTROLAB_CHROMIUM_EXECUTABLE"):opts["executable_path"]=os.environ["ASTROLAB_CHROMIUM_EXECUTABLE"]
        b=pw.chromium.launch(**opts); ctx=b.new_context(viewport={"width":1440,"height":1000})
        ctx.route("https://**/*",lambda r:r.abort());ctx.route("http://**/*",lambda r:r.abort())
        p=ctx.new_page();p.set_default_timeout(7000)
        errors=[];p.on("pageerror",lambda e: errors.append(str(e)))
        p.goto(index.as_uri());p.locator("#btnCloseSplash").click()
        def reveal_old_shortcuts():
            if p.evaluate('!!window.AstroLabUXShell'):
                if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
                if p.locator('#uxContextDetails').get_attribute('open') is None:p.locator('#uxContextSummary').click()
        reveal_old_shortcuts()
        payloads=[{"star":"SZ Lyn","obscode":"TEST","scopeModel":"S50","fileName":"same.csv","content":csv(jd),
                   "points":[{"star":"SZ Lyn","jd":jd,"mag":10,"merr":0.03,"band":"TG","source":"seestar_per_frame","mtype":"STD","obscode":"TEST"}]} for jd in (2461300.1,2461300.2)]
        ids=p.evaluate("(async xs=>{let ids=[];for(const x of xs)ids.push(await window.recordConvertedSessionAndRefreshCurve(x));return ids})",payloads)
        assert ids[0] and ids[1] and ids[0]!=ids[1],ids
        p.locator("#btnOpenObsTracker").click();p.locator("#btnObsTabConversions").click()
        p.wait_for_function("document.querySelectorAll('#journalTableBody tr[data-session-id]').length===2")
        p.locator(f'#journalTableBody tr[data-session-id="{ids[0]}"]').click()
        p.evaluate("window.webObsLaunches=[];window.open=(url)=>({opener:window,location:{replace:u=>window.webObsLaunches.push([url,u])}})")
        p.locator("#journalOpenWebObs").click();assert p.locator("#journalSubmissionPrompt").is_visible()
        assert p.evaluate("window.webObsLaunches")==[["about:blank","https://apps.aavso.org/v2/data/submit/photometry/?preview=false"]]
        p.locator("#journalConfirmLater").click();assert not p.locator("#journalSubmissionPrompt").is_visible()
        assert p.evaluate("window.getAstroLabLocalConvertedHistory().sessions.every(x=>x.submissionStatus==='pending')")
        p.locator("#journalOpenWebObs").click();p.locator("#journalConfirmNotSent").click()
        assert p.evaluate("(id)=>window.getAstroLabLocalConvertedHistory().sessions.find(x=>x.id===id).submissionStatus",ids[0])=="not_sent"
        p.locator("#journalOpenWebObs").click();p.locator("#journalConfirmSent").click()
        assert p.evaluate("(id)=>window.getAstroLabLocalConvertedHistory().sessions.find(x=>x.id===id).submissionStatus",ids[0])=="user_sent"
        p.locator("#journalStatusFilter").select_option("user_sent")
        assert p.locator("#journalTableBody tr[data-session-id]").count()==1
        p.locator("#journalStatusFilter").select_option("")
        p.locator("#journalSearch").fill("missing");assert p.locator("#journalTableBody tr[data-session-id]").count()==0
        p.locator("#journalSearch").fill("")
        p.locator(f'#journalTableBody tr[data-session-id="{ids[0]}"]').click()
        p.once("dialog",lambda d:d.dismiss());p.locator("#journalDeleteEntry").click()
        assert p.locator("#journalTableBody tr[data-session-id]").count()==2
        p.once("dialog",lambda d:d.accept());p.locator("#journalDeleteEntry").click()
        p.wait_for_function("window.getAstroLabLocalConvertedHistory().points.length===1")
        p.locator("#journalUndo").click();p.wait_for_function("window.getAstroLabLocalConvertedHistory().points.length===2")
        assert p.evaluate("(id)=>window.getAstroLabLocalConvertedHistory().sessions.find(x=>x.id===id).submissionStatus",ids[0])=="user_sent"
        p.locator("#btnObsTabSessions").click();assert not p.locator("#obsTabConversionsPane").is_visible()
        assert p.locator("#obsTabSessionsPane").is_visible()
        p.locator("#btnObsTabByStar").click();assert p.locator("#obsTabByStarPane").is_visible()
        p.locator("#btnObsTabConversions").click()
        # Persist across restart; do not make AAVSO API requests.
        p.reload();p.locator("#btnCloseSplash").click();reveal_old_shortcuts();p.locator("#btnOpenObsTracker").click();p.locator("#btnObsTabConversions").click()
        assert p.evaluate("(id)=>window.getAstroLabLocalConvertedHistory().sessions.find(x=>x.id===id).submissionStatus",ids[0])=="user_sent"
        translations=[]
        for lg in ("ru","en","de","fr","es","zh","cs","ber"):
            p.evaluate("(lg)=>{const s=document.querySelector('#langSelect');s.value=lg;s.dispatchEvent(new Event('change',{bubbles:true}));}",lg)
            p.wait_for_timeout(120);translations.append(p.locator("#journalSummary").text_content())
        assert len(set(translations))==8,translations
        p.once("dialog",lambda d:d.accept());p.locator("#journalDeleteAll").click()
        p.wait_for_function("window.getAstroLabLocalConvertedHistory().sessions.length===0&&window.getAstroLabLocalConvertedHistory().points.length===0&&window.getObsTrackerRecords().length===0")
        assert not p.locator("#journalSubmissionPrompt").is_visible()
        print("JOURNAL_BROWSER_PASS statuses, prompt later/no/yes, filter, exact delete/cancel/undo, tabs, reload, 8 languages, reset")
        assert not errors,errors
        b.close()

if __name__=="__main__":native();browser()
