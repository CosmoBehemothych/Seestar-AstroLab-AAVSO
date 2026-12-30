#!/usr/bin/env python3
"""Independent route-aware repeat of original alpha.5 journal browser fixture.
No external requests or observations sent. Original suite intentionally unchanged.
"""
import os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from run_conversion_journal_autotest import csv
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
        p.goto(index.as_uri());p.wait_for_function("!!window.AstroLabUXShell")
        if p.locator("#btnCloseSplash").is_visible():p.locator("#btnCloseSplash").click()
        if p.locator("#uxgTourSkip").is_visible():p.locator("#uxgTourSkip").click()
        payloads=[{"star":"SZ Lyn","obscode":"TEST","scopeModel":"S50","fileName":"same.csv","content":csv(jd),
                   "points":[{"star":"SZ Lyn","jd":jd,"mag":10,"merr":0.03,"band":"TG","source":"seestar_per_frame","mtype":"STD","obscode":"TEST"}]} for jd in (2461300.1,2461300.2)]
        ids=p.evaluate("(async xs=>{let ids=[];for(const x of xs)ids.push(await window.recordConvertedSessionAndRefreshCurve(x));return ids})",payloads)
        assert ids[0] and ids[1] and ids[0]!=ids[1],ids
        p.locator("#uxNav-observations").click();p.wait_for_function("window.AstroLabUXShell.currentRoute==='observations'");p.locator("#btnObsTabConversions").click()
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
        p.reload();p.wait_for_function("!!window.AstroLabUXShell");
        if p.locator("#btnCloseSplash").is_visible():p.locator("#btnCloseSplash").click()
        p.locator("#uxNav-observations").click();p.wait_for_function("window.AstroLabUXShell.currentRoute==='observations'");p.locator("#btnObsTabConversions").click()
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

if __name__=="__main__":browser()
