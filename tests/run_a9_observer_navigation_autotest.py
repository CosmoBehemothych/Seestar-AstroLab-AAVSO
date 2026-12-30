#!/usr/bin/env python3
"""Alpha.9 user reports 1,3–8,10–12; actual packaged UI, isolated profile."""
from pathlib import Path
import tempfile
import os
from playwright.sync_api import sync_playwright

INDEX=Path(__file__).resolve().parents[1]/"Source_and_Build/pwa_mobile_and_electron/index.html"
OUT=Path(os.environ.get("ASTROLAB_A9_OBSERVER_QA",tempfile.mkdtemp(prefix="a9-observer-")))
OUT.mkdir(parents=True,exist_ok=True)
LANGS=("ru","en","es","de","fr","zh","cs","ber")
FOLDER="Укажите папку с файлами звезды, расположенную в Вашем телескопе. MyWorks/<Звезда>_sub"
with sync_playwright() as pw:
    opts=dict(headless=True,args=["--no-sandbox","--disable-dev-shm-usage","--mute-audio"])
    if os.getenv("ASTROLAB_CHROMIUM_EXECUTABLE"):opts["executable_path"]=os.environ["ASTROLAB_CHROMIUM_EXECUTABLE"]
    b=pw.chromium.launch(**opts)
    ctx=b.new_context(viewport={"width":1366,"height":768}, reduced_motion="reduce")
    ctx.route("https://**/*",lambda r:r.abort())
    ctx.route("http://**/*",lambda r:r.abort())
    p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on("pageerror",lambda e: errors.append(str(e)))
    popups=[];p.on("popup",lambda pg:popups.append(pg))
    def q(id):return p.locator("#"+id)
    def click(id):q(id).click()
    def route(id):
        click("uxNav-"+id)
        p.wait_for_function("(x)=>window.AstroLabUXShell.currentRoute===x",arg=id)
        p.evaluate("window.scrollTo(0,0)")
    def category(id):
        click("uxsSettingsTab-"+id)
        p.wait_for_function("(x)=>window.AstroLabUXSecondary.activeSettingsCategory===x",arg=id)
    def screen(name):
        p.screenshot(path=str(OUT/(name+".png")),animations="disabled")
    p.goto(INDEX.as_uri(),wait_until="domcontentloaded")
    p.wait_for_function("!!window.AstroLabUXSecondary && !!window.AstroLabUXSession")
    if q("btnCloseSplash").is_visible():click("btnCloseSplash")
    if q("uxgTourSkip").is_visible():click("uxgTourSkip")
    route("settings");category("profile");q("langSelect").select_option("ru")
    for width,height in [(1920,1080),(1366,768),(1024,768),(900,600)]:
        p.set_viewport_size({"width":width,"height":height})
        route("home");click("uxContextSummary")
        q("uxQuickObserverPanel").wait_for(state="visible")
        assert q("uxQuickObserverPanel").locator("#settingsGearWrap,#settingsPopoverMenu").count()==0
        assert not q("btnSettingsGear").is_visible()
        for id in ["headerObscodeQuick","headerScopeSelect","btnHeaderSkyClarity","headerMoonPhaseChip"]:
            assert q(id).is_visible(),id
        info=q("uxQuickObserverPanel").evaluate("""e=>{const box=e.getBoundingClientRect();
            const r=[...e.querySelectorAll('#headerObscodeQuick,#headerScopeSelect,#btnHeaderSkyClarity,#headerMoonPhaseChip')].map(n=>n.getBoundingClientRect());
            return {left:box.left,right:box.right,client:document.documentElement.clientWidth,scroll:e.scrollWidth,width:e.clientWidth,
              contained:r.every(x=>x.left>=box.left-2&&x.right<=box.right+2)};}""")
        assert info["left"]>=-2 and info["right"]<=info["client"]+2 and info["scroll"]<=info["width"]+2 and info["contained"],(width,height,info)
        screen("observer-home-%sx%s"%(width,height));click("uxContextSummary")
        route("settings");category("system")
        assert not q("uxContextSummary").is_visible()
        assert q("uxObserverSettingsShortcut").is_visible()
        click("uxObserverSettingsShortcut")
        p.wait_for_function("window.AstroLabUXSecondary.activeSettingsCategory==='profile'")
        p.wait_for_function("document.activeElement?.id==='headerObscodeQuick'")
        assert q("uxsSettingObserver").is_visible() and q("headerScopeSelect").is_visible()
        assert q("uxQuickObserverPanel").locator("#uiThemeToggleBar").count()==0
        assert q("uxSettingsMount").locator("#settingsGearWrap").count()==1
        screen("observer-settings-%sx%s"%(width,height))
        route("home");assert q("uxQuickObserverPanel").locator("#uiThemeToggleBar").count()==1
        assert q("uxSettingsMount").locator("#settingsGearWrap").count()==1
        assert not q("settingsPopoverMenu").is_visible()
    p.set_viewport_size({"width":1366,"height":768})
    for lang in LANGS:
        route("settings");category("profile");q("langSelect").select_option(lang)
        route("session");q("uxSessionSteps").locator("[data-ux-step='0']").click()
        ids=p.locator("#astrolabModeSwitch [role=tab]").evaluate_all("els=>els.map(e=>e.id)")
        assert ids==["btnModeExportAavso","btnModeProFits","btnModeLabOnly"],ids
        before=p.evaluate("document.body.classList.contains('astrolab-pro-fits')")
        q("uxSessionSteps").locator("[data-ux-step='1']").click()
        desc=q("uxSessionStageDescription").inner_text()
        assert "MyWorks/" in desc and "_sub" in desc
        if lang=="ru":assert desc==FOLDER,desc
        assert q("uxSessionSafety").count()==0
        q("uxSessionSteps").locator("[data-ux-step='3']").click()
        if lang=="ru":assert q("uxSessionStageDescription").inner_text()=="Сравните текущую сессию, свой архив и ряд AAVSO."
        q("uxSessionSteps").locator("[data-ux-step='4']").click()
        assert q("uxSessionStageDescription").inner_text()=="AstroLab"
        assert p.evaluate("document.body.classList.contains('astrolab-pro-fits')")==before
        assert q("btnConvert").is_disabled(), "No source files; export gate must remain locked"
        assert q("uxgLink-support").get_attribute("href") is None
        popup_count=len(popups)
        click("uxgLink-support");p.locator("#donateModal.open").wait_for(state="visible")
        assert q("btnDonateGoBoosty").get_attribute("href")=="https://boosty.to/cosmobehemothych"
        p.wait_for_timeout(150)
        screen("author-support-"+lang)
        diagnostic=q("donateLiteraryText").evaluate("""e=>({raw:e.textContent,inner:e.innerText,html:e.innerHTML,rect:e.getBoundingClientRect().toJSON(),display:getComputedStyle(e).display,visibility:getComputedStyle(e).visibility,opacity:getComputedStyle(e).opacity,title:document.querySelector('#donateModalTitle').textContent,lang:document.documentElement.lang})""")
        assert diagnostic["raw"].strip() and diagnostic["rect"]["height"]>0 and len(popups)==popup_count, (lang,diagnostic,popup_count,len(popups),[pg.url for pg in popups])
        click("btnCloseDonateModal");q("donateModal").wait_for(state="hidden")
    assert not errors,errors
    print("A9_OBSERVER_NAVIGATION_PASS: 4 viewport observer layouts, 8 languages, exact wording, app modal, real mode order, no export bypass, no external popups")
    b.close()
