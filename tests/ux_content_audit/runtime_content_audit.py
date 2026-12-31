#!/usr/bin/env python3
"""Compare original and integrated app via their real index.html in Chromium.

Usage: python runtime_content_audit.py BASE_REPO CANDIDATE_REPO --out report.json
Requires playwright + Chromium; report FAIL rather than silently skipping.
No network reads/writes; external services are deliberately aborted to test local content.
"""
import argparse,gzip,hashlib,json,os,pathlib,re,subprocess,sys
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).parent
PWA=pathlib.Path("Source_and_Build/pwa_mobile_and_electron")
LANGS=("en","ru","es","de","fr","cs","zh","ber")
LESSONS=(
 ("beginner","btnOpenBeginnerGuideTop","beginnerGuidePresentationModal","beginnerSlideStageContent","beginnerSlideCounterBadge","btnBeginnerNextSlide","btnCloseBeginnerGuideModal",21),
 ("graph","btnOpenGraphGuideTop","graphGuideModal","graphGuideStageContent","graphGuideCounterBadge","btnGraphGuideNext","btnCloseGraphGuide",8),
)
def report_error(report,message):report["issues"].append(message)
def maybe_click(page,selector,timeout=3000):
    el=page.locator(selector).first
    if el.count() and el.is_visible():
        el.click(timeout=timeout); return True
    return False
def go_route(page,route):
    # Click actual navigation, not script entry points.
    for selector in (f'#uxNav-{route}',f'#uxNav [data-route="{route}"]',f'#uxNav [data-ux-route="{route}"]', f'#uxNav a[href="#{route}"]',f'#uxNav button[value="{route}"]'):
        if maybe_click(page,selector):return True
    return False
def visible_control_ids(page):
    # getClientRects alone can incorrectly report descendants of closed details
    # as visible (Chromium may lay them out behind content-visibility:auto).
    return page.evaluate("""()=>[...document.querySelectorAll('button[id],input[id],select[id],a[id],summary[id],[role="button"][id]')].filter(el=>{
        const s=getComputedStyle(el);
        for(let p=el;p;p=p.parentElement){
          if(p.tagName==='DETAILS'&&!p.open){
            const summary=p.querySelector(':scope > summary');
            if(!summary||!summary.contains(el))return false;
          }
        }
        return el.getClientRects().length&&s.visibility!=='hidden'&&s.display!=='none'&&!el.closest('[inert]')&&!el.closest('[aria-hidden="true"]');
    }).map(x=>x.id)""")
def radar_filter_audit(page,report):
    disclosure=page.locator("#v6CollapsibleTypes")
    if not disclosure.count():
        report_error(report,"Radar section disclosure missing")
        return
    if not disclosure.evaluate("el=>el.open"):
        if not maybe_click(page,"#v6CollapsibleTypes > summary"):
            report_error(report,"Radar section disclosure summary inaccessible")
            return
    if not disclosure.evaluate("el=>el.open"):
        report_error(report,"Radar section disclosure failed to open")
        return
    chips=page.locator("#v6RadarFilters [data-radar-filter]")
    entries=chips.evaluate_all(r"""els=>els.map(el=>({code:el.dataset.radarFilter,text:el.innerText.replace(/\s+/g,' ').trim()}))""")
    expected=['all','ac','ep','cv','eb','spp','lpv','yso','het','misc']
    if [x['code'] for x in entries]!=expected:report_error(report,"Radar filter options missing or changed")
    for code in expected[1:]+expected[:1]:
        chip=page.locator(f'#v6RadarFilters [data-radar-filter="{code}"]')
        if not chip.count() or not chip.is_visible():
            report_error(report,f"Radar filter {code} not accessible after opening disclosure")
            continue
        chip.click(timeout=3000)
        if not chip.evaluate("el=>el.classList.contains('active')"):
            report_error(report,f"Radar filter {code} did not become active after click")
    report["radar_filters"]=entries
    report["visible_controls"]["radar_sections_expanded"]=visible_control_ids(page)
    # Restore original collapsed state so later guide snapshots are comparable.
    if disclosure.evaluate("el=>el.open"):maybe_click(page,"#v6CollapsibleTypes > summary")
def verified_dialog(page,report,old_id,new_id,modal,close):
    if not maybe_click(page,"#"+new_id):
        report_error(report,f"Original action {old_id} equivalent {new_id} inaccessible")
        return False
    page.wait_for_timeout(250)
    dialog=page.locator("#"+modal)
    if not dialog.count() or not dialog.is_visible():
        report_error(report,f"{new_id} did not open original dialog {modal}")
        return False
    report["visible_controls"]["dialog_"+modal]=visible_control_ids(page)
    if not maybe_click(page,"#"+close):
        report_error(report,f"Original dialog {modal} could not close")
        return False
    report.setdefault("equivalent_original_controls",{})[old_id]=new_id
    return True

def support_dialogs(page,report):
    for trigger,modal,close in (("btnOpenDonateModal","donateModal","btnCloseDonateModal"),("btnOpenAavsoDonateHeader","aavsoDonateModal","btnCloseAavsoDonateModal")):
        if not maybe_click(page,"#"+trigger):
            report_error(report,f"Original support action {trigger} inaccessible");continue
        page.wait_for_timeout(250)
        dialog=page.locator("#"+modal)
        if not dialog.is_visible():report_error(report,f"Original support modal {modal} inaccessible");continue
        report.setdefault("support_dialogs",{})[modal]=dialog.evaluate("""el=>({text:el.innerText.replace(/\\s+/g,' ').trim(),links:[...el.querySelectorAll('a')].map(a=>a.getAttribute('href'))})""")
        report["visible_controls"]["dialog_"+modal]=visible_control_ids(page)
        if not maybe_click(page,"#"+close):report_error(report,f"Original support modal {modal} cannot close")

def snapshot(page,stage,counter):
    return page.locator("#"+stage).evaluate("""(el,counter)=>({
      visible: !!el.getClientRects().length && getComputedStyle(el).visibility!=='hidden',
      text: el.innerText.replace(/\\s+/g,' ').trim(),
      counter: document.getElementById(counter)?.innerText,
      imgs: [...el.querySelectorAll('img')].map(x=>({src:x.getAttribute('src'),alt:x.alt,loaded:x.complete&&x.naturalWidth>0})),
      links: [...el.querySelectorAll('a')].map(x=>({href:x.getAttribute('href'),text:x.innerText.replace(/\\s+/g,' ').trim()}))
    })""",counter)
CATALOG_SOURCE_LABELS={
 "ru":("Встроенный каталог","Радар","прямой запрос","каталог","публичный доступ","измерений","верхних пределов","страниц"),
 "en":("Built-in catalogue","Radar","Direct","Catalog","public","measured","limits","pages"),
 "es":("Catálogo integrado","Radar","consulta directa","catálogo","acceso público","mediciones","límites superiores","páginas"),
 "de":("Integrierter Katalog","Radar","Direktabfrage","Katalog","öffentlich","Messungen","Obergrenzen","Seiten"),
 "fr":("Catalogue intégré","Radar","requête directe","catalogue","accès public","mesures","limites supérieures","pages"),
 "zh":("内置星表","目标雷达","直接查询","星表","公开访问","测量值","上限","页"),
 "cs":("Vestavěný katalog","Radar","přímý dotaz","katalog","veřejný přístup","měření","horních mezí","stránek"),
 "ber":("Akaram usliɣ","Radar","asuter usrid","akaram","anekcum azayez","tisekkinin","tilisa n ufella","isebtar"),
}
def catalogue_source_audit(page,report):
    # Display-only synthetic status injection using the actual application's
    # renderer; no catalogue lookup, observed data, or scientific gate change.
    # Check rendered DOM against independently fixed approved strings and
    # raw status snapshots against exactly the incoming provenance.
    if not page.evaluate("!!window.AstroLabCatalogStatus"):return
    field=page.locator("#starid")
    # Returning from stage 5 can leave a transitional visibility state for
    # a frame. Wait for the actual stage and original control, not a JS click
    # or a skipped provenance audit. Open only its real disclosure if closed.
    page.wait_for_function("window.AstroLabUXShell.currentRoute==='session' && window.AstroLabUXSession.currentStep===0 && document.querySelector('#appShell').dataset.uxswStep==='0'",timeout=10000)
    accordion=page.locator("#accObserverStar")
    if accordion.count() and accordion.get_attribute("open") is None:
        accordion.locator(":scope > summary").click(timeout=5000)
    try:
        field.wait_for(state="visible",timeout=10000)
    except Exception as e:
        report_error(report,"Target unavailable for catalogue provenance display audit after real stage wait: "+str(e));return
    original=field.input_value()
    name="QA DISPLAY ONLY"
    words=CATALOG_SOURCE_LABELS[report["lang"]]
    scenarios={
      "Built-in catalogue":words[0],"Radar":words[1],
      "AAVSO VSX Direct":"AAVSO VSX — "+words[2],
      "AAVSO VSX Catalog":"AAVSO VSX — "+words[3],
      "AAVSO AID public":"AAVSO AID — "+words[4],
      "AAVSO AID (api.delim, 7/8 measured, 9/10 limits)":f"AAVSO AID (api.delim, 7/8 {words[5]}, 9/10 {words[6]})",
      "AAVSO API v2 (1 measured, 2 limits, 3 pages) + AAVSO AID (api.delim)":f"AAVSO API v2 (1 {words[5]}, 2 {words[6]}, 3 {words[7]}) + AAVSO AID (api.delim)",
      "AAVSO VSP HTTPS":"AAVSO VSP HTTPS",
      "Unknown provenance 99":"Unknown provenance 99",
    }
    rows=[]
    try:
        field.fill(name)
        page.evaluate("name=>window.AstroLabCatalogStatus.begin(name)",name)
        for source,label in scenarios.items():
            raw=page.evaluate("""source=>{window.AstroLabCatalogStatus.update('identity',{state:'live',source});return window.AstroLabCatalogStatus.snapshot().identity.source}""",source)
            banner=page.locator("#serverErrorBanner")
            row=banner.locator(".catalogue-status-item").first
            if not banner.is_visible() or not row.count():
                report_error(report,"Catalogue provenance banner not rendered");break
            shown=row.inner_text()
            rows.append({"raw":raw,"expected":label,"shown":shown})
            if raw!=source or not shown.endswith(" — "+label):
                report_error(report,f"Catalogue provenance translation/source changed: {source!r} -> {shown!r}, raw={raw!r}")
    finally:
        page.evaluate("window.AstroLabCatalogStatus.reset()")
        field.fill(original)
    report["catalog_source_labels"]=rows

def run(browser,repo,lang,candidate,require_v_gate=False,require_limit_labels=False,require_a9_settings=False):
    report={"lang":lang,"issues":[],"lessons":{},"routes":{},"page_errors":[],"visible_controls":{}}
    context=browser.new_context(viewport={"width":1440,"height":900})
    page=context.new_page()
    page.route("https://**/*",lambda route:route.abort())
    page.route("http://**/*",lambda route:route.abort())
    page.on("pageerror",lambda e:report["page_errors"].append(str(e)))
    page.goto((repo/PWA/"index.html").resolve().as_uri()+"?lang="+lang,wait_until="domcontentloaded")
    page.wait_for_timeout(1600)
    # close the original splash via actual action, then dismiss first-run guidance using Escape
    maybe_click(page,"#btnCloseSplash")
    page.keyboard.press("Escape")
    page.wait_for_timeout(850)
    report["effective_lang"]=page.locator("#langSelect").input_value()
    report["dom_lang"]=page.locator("html").get_attribute("lang")
    report["ids"]=page.evaluate("""()=>{let m={};document.querySelectorAll('[id]').forEach(x=>m[x.id]=(m[x.id]||0)+1);return m}""")
    if report["effective_lang"]!=lang:

        # legacy language alias normalization is compared, not assumed
        report_error(report,f"Expected locale {lang}; selected {report['effective_lang']}")
    report["visible_controls"]["startup"]=visible_control_ids(page)
    if candidate:
        if require_limit_labels:
            labels=page.evaluate("""()=>{const a=window.AstroLabUpperLimits;return a?{legend:a.label(),tooltip:a.label(12.345)}:null}""")
            report["upper_limit_labels"]=labels
            if not labels or not labels.get("legend") or "12.345" not in labels.get("tooltip","") or "{mag}" in labels.get("tooltip",""):
                report_error(report,"Approved upper-limit localized legend/tooltip unavailable")
        maybe_click(page,"#uxgTourSkip")
        if page.evaluate("!!window.AstroLabCatalogStatus"):
            status_names=["live","cached","local","error","empty","partial","loading","none"]
            labels=page.evaluate("names=>names.map(name=>window.AstroLabCatalogStatus.label(name))",status_names)
            report["catalog_status_labels"]={k:v for k,v in zip(status_names,labels)}
            if any(not isinstance(x,str) or not x.strip() for x in labels) or len(set(labels))!=len(status_names):
                report_error(report,"Approved catalogue-status runtime labels incomplete or ambiguous")
        # New welcome may be skipped. Replay the separate existing guidance
        # action through its real Home button so hidden original splash/guide
        # routes are not replaced with mere screenshot evidence.
        if page.locator("#uxHomeTour").count() and page.locator("#uxgTour").count():
            if not go_route(page,"home") or not maybe_click(page,"#uxHomeTour"):
                report_error(report,"Home guidance replay is inaccessible")
            else:
                page.wait_for_timeout(250)
                if not page.locator("#uxgTour").is_visible():report_error(report,"Replay did not open the actual guidance tour")
                else:
                    report["visible_controls"]["guidance_replay"]=visible_control_ids(page)
                    if not page.locator("#uxgTourTitle").inner_text().strip():report_error(report,"Guidance replay has no localized title")
                    if not maybe_click(page,"#uxgTourNext"):report_error(report,"Actual guidance next action inaccessible")
                    else:
                        page.wait_for_timeout(250)
                        if not page.locator("#uxgTour").is_visible():report_error(report,"Guidance closed instead of moving to next step")
                        else:report["visible_controls"]["guidance_replay_next"]=visible_control_ids(page)
                    if not maybe_click(page,"#uxgTourSkip"):report_error(report,"Guidance replay cannot be dismissed")
                    else:
                        page.wait_for_timeout(150)
                        if page.locator("#uxgTour").is_visible():report_error(report,"Guidance remains visible after skip")
        # Fresh profile deliberately hides PRO navigation. Its dedicated toggle
        # must reveal that route; do not treat the intentional default as loss.
        if not page.locator("#uxNav-fits").is_visible():report_error(report,"Advanced navigation inaccessible")
        for route in ("home","radar","session","lab","fits","observations","learn","settings"):
            if not go_route(page,route):
                report_error(report,f"Route lacks clickable nav: {route}")
                continue
            page.wait_for_timeout(200)
            active=page.evaluate("window.AstroLabUXShell?.currentRoute")
            title=page.locator("#uxRouteTitle").inner_text() if page.locator("#uxRouteTitle").is_visible() else ""
            subtitle=page.locator("#uxRouteSubtitle").inner_text() if page.locator("#uxRouteSubtitle").is_visible() else ""
            report["routes"][route]={"active":active,"title":title,"subtitle":subtitle}
            if not title or not subtitle:report_error(report,f"Route {route}: heading/subtitle not visible")
            report["visible_controls"][route]=visible_control_ids(page)
            if route=="radar":
                radar_filter_audit(page,report)
                if page.evaluate("!!window.AstroLabUXSession"):
                    verified_dialog(page,report,"btnOpenUrgentModal","btnExpandUrgentModalFromDock","urgentStarsModal","btnCloseUrgentModal")
            if route=="session" and page.evaluate("!!window.AstroLabUXSession"):
                for step in range(5):
                    if not maybe_click(page,f"#uxStep-{step}"):
                        report_error(report,f"Session step {step+1} inaccessible");continue
                    page.wait_for_timeout(200)
                    if page.evaluate("window.AstroLabUXSession.currentStep")!=step or page.evaluate("window.AstroLabUXShell.currentRoute")!="session":
                        report_error(report,f"Session stage {step+1} did not display inline")
                    report["visible_controls"][f"session_step_{step+1}"]=visible_control_ids(page)
                if not maybe_click(page,"#uxStep-0",timeout=10000):
                    report_error(report,"Cannot return to actual Session stage 1 for provenance audit")
                else:
                    page.wait_for_function("window.AstroLabUXShell.currentRoute==='session' && window.AstroLabUXSession.currentStep===0",timeout=10000)
                    if page.locator("#stickyHeaderContainer").is_visible():report_error(report,"Redundant legacy header visible inside Session")
                    catalogue_source_audit(page,report)
            if route=="fits":
                if page.locator("#uxFitsActivate").count():report_error(report,"Unexpected legacy FITS activation button")
                if not page.evaluate("document.body.classList.contains('astrolab-pro-fits')"):report_error(report,"PRO FITS route is not active")
                page.wait_for_timeout(300)
                report["visible_controls"]["fits_active"]=visible_control_ids(page)
                # Approved TG→V moratorium is an intentional disabling, not
                # deletion: retain all original fields and teaching text, show
                # new explanation and a live reset action in every locale.
                restriction=page.locator("#proFitsVTransformRestriction")
                reset=page.locator("#btnProResetToTG")
                if require_v_gate or restriction.count() or reset.count():
                    report["v_transform_gate"]={}
                    calibration=page.locator("#proFitsVTransformRestriction").locator("xpath=ancestor::details[1]")
                    if calibration.count() and not calibration.evaluate("el=>el.open"):
                        maybe_click(page,"#"+calibration.get_attribute("id")+" > summary") if calibration.get_attribute("id") else calibration.locator("summary").first.click(timeout=3000)
                    for fid in ("proFitsColorCoeff","proFitsTargetBv","chkProColorValidated"):
                        field=page.locator("#"+fid)
                        ok=field.count()==1 and field.is_disabled()
                        report["v_transform_gate"][fid]={"disabled":bool(ok)}
                        if not ok:report_error(report,f"Approved V-transform moratorium field {fid} is not disabled")
                    if not restriction.count() or not restriction.is_visible() or not restriction.inner_text().strip():report_error(report,"Approved V-transform notice not visible")
                    if not reset.count() or not reset.is_visible() or not reset.is_enabled() or not reset.inner_text().strip():report_error(report,"Approved TG reset action inaccessible")
                    if restriction.count():report["v_transform_gate"]["notice"]=restriction.inner_text()
                    if reset.count():report["v_transform_gate"]["reset"]=reset.inner_text()
                maybe_click(page,"#btnModeExportAavso")
            if route=="observations":
                if page.evaluate("!!window.AstroLabUXSession"):
                    if not page.locator("#obsTrackerModal").is_visible():
                        report_error(report,"My observations route did not reveal original tracker")
                    else:
                        maybe_click(page,"#btnCloseObsTracker")
                        verified_dialog(page,report,"btnOpenObsTracker","uxObsOpen","obsTrackerModal","btnCloseObsTracker")
                else:maybe_click(page,"#btnCloseObsTracker")
            if route=="settings" and page.locator("#uxsSettingsTabs").count():
                # Actual new persistent settings page has four categories.
                # Sample the original controls after clicking each tab, not a
                # visibility waiver for controls in a hidden pane.
                required={"profile":["langSelect","headerObscodeQuick","headerScopeSelect"],
                          "site":["headerCitySelect","btnOpenSiteProfilesFromSettings"],
                          "api":["settingsAavsoApiKeyInput"],
                          "system":["btnExportDiagnosticLog"]}
                for cat,ids in required.items():
                    if not maybe_click(page,"#uxsSettingsTab-"+cat):
                        report_error(report,f"Settings tab {cat} inaccessible");continue
                    pane=page.locator("#uxsSettingsPanel-"+cat)
                    page.wait_for_timeout(150)
                    if not pane.is_visible():report_error(report,f"Settings tab {cat} did not expose its original section")
                    visible=visible_control_ids(page)
                    report["visible_controls"]["settings_"+cat]=visible
                    for id in ids:
                        if id not in visible:report_error(report,f"Original setting {id} unavailable in {cat} tab")
                if require_a9_settings:
                    # Owner-approved alpha.9 #1/#12: the obsolete gear stays
                    # in DOM, but the dedicated route and observer shortcut
                    # must both work. Start from the System category so a
                    # no-op shortcut cannot pass the test.
                    gear=page.locator("#btnSettingsGear")
                    menu=page.locator("#settingsPopoverMenu")
                    source_ok=gear.count()==1 and not gear.is_visible() and menu.count()==1 and menu.is_visible()
                    nav=page.locator("#uxNav-settings")
                    nav_ok=nav.count()==1 and nav.is_visible() and active=="settings"
                    system_ok=page.evaluate("window.AstroLabUXSecondary?.activeSettingsCategory")== "system"
                    clicked=maybe_click(page,"#uxObserverSettingsShortcut",timeout=5000)
                    if clicked:
                        page.wait_for_function("window.AstroLabUXSecondary.activeSettingsCategory==='profile' && document.activeElement?.id==='headerObscodeQuick'",timeout=5000)
                    observer_ok=clicked and page.locator("#uxsSettingObserver").is_visible() and page.locator("#headerObscodeQuick").is_visible()
                    menu_ids=set(i for category in required for i in required[category])
                    observed=set(i for category in required for i in report["visible_controls"].get("settings_"+category,[]))
                    verified=source_ok and nav_ok and system_ok and observer_ok and menu_ids.issubset(observed)
                    report["alpha9_settings_replacement"]={"verified":bool(verified),"gear_retained_hidden":bool(source_ok),"nav_clicked":bool(nav_ok),"system_before_shortcut":bool(system_ok),"observer_shortcut_clicked_profile":bool(observer_ok),"retained_settings_ids":sorted(menu_ids&observed)}
                    if verified:
                        report.setdefault("equivalent_original_controls",{})["btnSettingsGear"]="uxNav-settings + uxObserverSettingsShortcut"
                        report["visible_controls"]["settings_observer_shortcut"]=visible_control_ids(page)
                    else:
                        report_error(report,"Approved settings gear replacement or retained menu controls failed actual route/shortcut proof")
                else:
                    maybe_click(page,"#uxsSettingsTab-profile")
            if route=="settings" and page.locator("#uxPartnerDetails").count():
                if not page.locator("#uxPartnerDetails").evaluate("el=>el.open"):
                    maybe_click(page,"#uxPartnerDetails > summary")
                report["visible_controls"]["project_partners"]=visible_control_ids(page)
                support_dialogs(page,report)
            if active!=route: report_error(report,f"Route click {route} active={active}")
        if go_route(page,"home"):
            if maybe_click(page,"#uxContextDetails > summary"):
                report["visible_controls"]["disclosed_legacy_context"]=visible_control_ids(page)
                if page.evaluate("!!window.AstroLabUXSession"):
                    if page.locator("#stickyHeaderContainer").is_visible():report_error(report,"Legacy header appeared in the quick context")
                    maybe_click(page,"#uxContextDetails > summary")
        if not go_route(page,"learn"): report_error(report,"Cannot access Learn from navigation")
    if not candidate:
        radar_filter_audit(page,report)
        support_dialogs(page,report)
    for mode,opener,modal,stage,counter,advance,close,count in LESSONS:
        # Original opener remains the actual app action, whether relocated or not.
        if not maybe_click(page,("#uxGuideStart" if mode=="beginner" else "#uxGuideGraphs") if candidate else "#"+opener):
            report_error(report,f"{mode}: Original opener not visible/clickable")
            continue
        page.wait_for_timeout(250)
        report["visible_controls"][mode]=visible_control_ids(page)
        if not page.locator("#"+modal).is_visible():report_error(report,f"{mode}: opened dialog is not visible")
        values=[]
        for i in range(count):
            page.wait_for_timeout(120)
            value=snapshot(page,stage,counter)
            if value["counter"]!=f"{i+1} / {count}":report_error(report,f"{mode} #{i+1}: counter {value['counter']}")
            if not value["visible"] or not value["text"]:report_error(report,f"{mode} #{i+1}: content not visible")
            if any(not img["loaded"] for img in value["imgs"]):report_error(report,f"{mode} #{i+1}: image failed to load")
            values.append(value)
            if i<count-1 and not maybe_click(page,"#"+advance):report_error(report,f"{mode} #{i+1}: next inaccessible");break
        report["lessons"][mode]=values
        closed=maybe_click(page,"#"+close)
        if not closed:report_error(report,f"{mode}: close inaccessible")
        if candidate and closed and len(values)==count:
            report.setdefault("equivalent_original_controls",{})[opener]="uxGuideStart" if mode=="beginner" else "uxGuideGraphs"
    if candidate and page.evaluate("!!window.AstroLabUXSession"):
        # New brand button deliberately retains the original logo action which
        # opens the original welcome/splash, not a dead or duplicate image.
        if maybe_click(page,"#uxBrand"):
            page.wait_for_timeout(250)
            if page.locator("#splashModal").is_visible() and maybe_click(page,"#btnCloseSplash"):
                report.setdefault("equivalent_original_controls",{})["btnLogoHome"]="uxBrand"
            else:report_error(report,"Brand did not preserve original splash action")
        else:report_error(report,"Brand logo replacement inaccessible")
    context.close()
    return report

# Owner-approved alpha.12 course changes (defects #12/#13/#15 and
# exact Seestar automation clarification). Historical runtime baselines,
# old capture provenance and non-course comparisons remain intact.
APPROVED_GUIDE_MODULE_SHA256="46ee372e4b3cbc59a371894e203c1e780c0688b64c28e4f8510360b3573db9bf"
APPROVED_ACADEMY_MANIFEST_SHA256="a84634bef6f8a426e4a70a065aae8ada310b48e3f53bf238483e895a9f4af36b"
APPROVED_DIAGRAM_MANIFEST_SHA256="b742085e44f42f27430d43092a1da751818203a826ac74299f61bc9f8393b52a"
HISTORICAL_GUIDE_BEGINNER_SCREENSHOTS={5:"radar",7:"source",8:"quality",9:"export",12:"radar",14:"source",16:"quality",17:"lab"}
def legacy_guide_asset(mode,n):
    if mode=="beginner" and n==0:
        return "assets/pptx_slide_1.jpg"
    return "assets/guide_a12_"+("b" if mode=="beginner" else "g")+f"{n+1:02d}.svg"
def guide_asset(mode,n,lang):
    body="en" if lang=="ber" else lang
    name=f"guide_b{n+1:02d}.jpg" if mode=="beginner" else f"graph_slide_{n+1}.png"
    return f"assets/academy_review/{body}/{name}"
def approved_guide_data(candidate):
    p=candidate/PWA
    module=(p/"astrolab_guide_revision.js").read_bytes()
    if hashlib.sha256(module).hexdigest()!=APPROVED_GUIDE_MODULE_SHA256:
        raise ValueError("Tutorial revision is not the exact reviewed content module")
    source=module.decode("utf-8")
    data,_=json.JSONDecoder().raw_decode(source.split("const data = ",1)[1])
    refs,_=json.JSONDecoder().raw_decode(source.split("const refs = ",1)[1])
    assets=p/"assets"
    records=json.loads((assets/"guide_a9_ux_provenance.json").read_text(encoding="utf-8"))
    expected={f"guide_a9_ux_{state}_{lang}.jpg" for state in set(HISTORICAL_GUIDE_BEGINNER_SCREENSHOTS.values()) for lang in ("ru","en")}
    if {r["asset"] for r in records}!=expected or len(records)!=len(expected):
        raise ValueError("Tutorial capture manifest missing approved screenshot asset")
    for r in records:
        if r["edition"]!="ux" or r["locale"] not in ("ru","en") or r["viewport"]!=[1366,900] or not (r.get("source_commit_before_capture") or r.get("capture_source")=="pre-release synthetic UI recording; historical build, not a current release screenshot"):
            raise ValueError("Tutorial capture provenance mismatch: "+r["asset"])
        if hashlib.sha256((assets/r["asset"]).read_bytes()).hexdigest()!=r["sha256"]:
            raise ValueError("Tutorial capture hash mismatch: "+r["asset"])
    manifest=(assets/"guide_a12_diagram_provenance.json").read_bytes()
    if hashlib.sha256(manifest).hexdigest()!=APPROVED_DIAGRAM_MANIFEST_SHA256:
        raise ValueError("Approved course diagram manifest checksum mismatch")
    diagrams=json.loads(manifest)
    expected={legacy_guide_asset("beginner",n).split("/")[-1] for n in range(1,21)}|{legacy_guide_asset("graph",n).split("/")[-1] for n in range(8)}
    if {r["asset"] for r in diagrams}!=expected or len(diagrams)!=28:
        raise ValueError("Approved course teaching diagram asset set mismatch")
    for r in diagrams:
        if r["kind"]!="synthetic_teaching_diagram" or hashlib.sha256((assets/r["asset"]).read_bytes()).hexdigest()!=r["sha256"]:
            raise ValueError("Approved teaching diagram provenance/hash mismatch: "+r["asset"])
    caps,_=json.JSONDecoder().raw_decode(source.split("const academyCaptions = ",1)[1])
    visual=(assets/"academy_review_provenance.json").read_bytes()
    if hashlib.sha256(visual).hexdigest()!=APPROVED_ACADEMY_MANIFEST_SHA256:raise ValueError("Academy visual manifest mismatch")
    data_visual=json.loads(visual)
    expected={guide_asset(m,n,l).removeprefix("assets/") for l in ("ru","en","es","de","fr","zh","cs") for m,total in (("beginner",21),("graph",8)) for n in range(total)}
    records=data_visual["assets"]
    if len(records)!=203 or {r["asset"] for r in records}!=expected:raise ValueError("Academy localized asset inventory mismatch")
    for r in records:
        if hashlib.sha256((assets/r["asset"]).read_bytes()).hexdigest()!=r["sha256"]:raise ValueError("Academy asset checksum mismatch: "+r["asset"])
    return data,refs,caps

def compare_guide_revision(mode,i,before,after,lang,guide_data):
    errors=[];n=i-1
    data,refs,caps=guide_data
    lang_body=lang if lang!="ber" else "en"
    row=data[mode][lang_body][n]
    actual=" ".join(after["text"].split()).casefold()
    expected=[row[1],row[2],*row[3:]]
    if lang=="ber":expected.append("English (Taglizit)")
    if mode=="beginner":expected.append(caps[lang_body][f"b{n+1:02}"])
    for phrase in expected:
        if " ".join(phrase.split()).casefold() not in actual:
            errors.append(f"{mode} lesson {i}: missing approved wording {phrase[:80]!r}")
    img=[guide_asset(mode,n,lang)]
    # Approved by owner: no bibliographic links displayed in lesson body.
    links=[]
    if [x["src"] for x in after["imgs"]]!=img or any(not x["loaded"] or not x["alt"] for x in after["imgs"]):
        errors.append(f"{mode} lesson {i}: approved image source/loadability mismatch")
    if [x["href"] for x in after["links"]]!=links:
        errors.append(f"{mode} lesson {i}: bibliographic source links displayed")
    if before["counter"]!=after["counter"] or not after["visible"]:
        errors.append(f"{mode} lesson {i}: original counter or visibility changed")
    return errors

def compare(base,new,manifest,guide_data=None):
    issues=[]
    # Runtime original IDs should survive new UI. Differences caused by dynamic data
    # are still surfaced for manual review.
    removed_private={"btnProPrivateWebObsPreview","btnProPrivateTestCsv","btnPrivateTestCsv","btnProPrivateWebObsPreviewNote","btnProPrivateTestCsvNote","btnPrivateTestCsvNote"}
    for id in removed_private.intersection(new["ids"]):issues.append(f"Public release retains removed private control: {id}")
    for id,n in base["ids"].items():
        if id in removed_private:continue
        if id not in new["ids"]:issues.append(f"Runtime original ID missing: {id}")
        elif new["ids"][id]>n:issues.append(f"New duplicate original ID: {id} ({n}->{new['ids'][id]})")
    for id,n in new["ids"].items():
        if n>1 and id not in base["ids"]:issues.append(f"Duplicate new ID: {id} ({n})")
    if base.get("radar_filters")!=new.get("radar_filters"):issues.append("Radar section filter labels or option list changed")
    if base.get("support_dialogs")!=new.get("support_dialogs"):issues.append("Original donation/support dialog text or destination links changed")
    for mode,old in base["lessons"].items():
        newer=new["lessons"].get(mode,[])
        if len(newer)!=len(old):issues.append(f"{mode}: lesson count {len(old)}->{len(newer)}")
        for i,(before,after) in enumerate(zip(old,newer),1):
            if guide_data is None:
                for key in ("text","imgs","links"):
                    if before[key]!=after[key]:issues.append(f"{mode} lesson {i}: runtime {key} changed")
            else:
                issues.extend(compare_guide_revision(mode,i,before,after,new["lang"],guide_data))
                new.setdefault("approved_guide_revisions",[]).append({
                    "lesson":mode+"-"+str(i),
                    "changed_fields":[k for k in ("text","imgs","links") if before[k]!=after[k]],
                    "before_text_sha256":hashlib.sha256(before["text"].encode()).hexdigest(),
                    "after_text_sha256":hashlib.sha256(after["text"].encode()).hexdigest()
                })
    old_visible=set(x for a in base["visible_controls"].values() for x in a)
    new_visible=set(x for a in new["visible_controls"].values() for x in a)
    # This flags route surface differences for review, not a verdict that a
    # context-dependent or intentionally moved control is necessarily inaccessible.
    approved={
        "btnLogoHome":"uxBrand",
        "btnOpenUrgentModal":"btnExpandUrgentModalFromDock",
        "btnOpenObsTracker":"uxObsOpen",
        "btnOpenBeginnerGuideTop":"uxGuideStart",
        "btnOpenGraphGuideTop":"uxGuideGraphs",
    }
    # Intentional header elimination is not a blanket waiver. Each missing
    # original ID must survive in DOM above and have a specifically approved
    # equivalent that was actually clicked and exercised in this locale.
    new["distinct_mapped_original_controls"]={}
    for missing in sorted(old_visible-new_visible):
        if missing in removed_private:continue
        equivalent=new.get("equivalent_original_controls",{}).get(missing)
        if guide_data is not None and missing=="btnSettingsGear" and equivalent=="uxNav-settings + uxObserverSettingsShortcut" and new.get("alpha9_settings_replacement",{}).get("verified") is True:
            new["distinct_mapped_original_controls"][missing]=equivalent
            continue
        if missing in approved and equivalent==approved[missing]:
            new["distinct_mapped_original_controls"][missing]=equivalent
            continue
        issues.append(f"Original interactive control visible in baseline sampled state, not in candidate sampled states: {missing}")
    return issues
FROZEN_BASELINE_SHA256={"en":"8d1351be2c52ede5aea959418f987a92d0be48fa23b01e39b0b2f453797665b4","ru":"35b52128623b6bb743ca96a83445b56c07e938a927aa5783c173d3756e2bc1a4","es":"a475185840281f66a730735b0d6da1787bf8e7ee6ec9db375a9aec841e98f1d1","de":"a9e168cccce196068647f8a2ceac9b7dd7c9a7e994e73a4b2d9ded2e28f22137","fr":"29f168aa5463416d053a0b801c7c429836487136e16ee331a615c2a4c6061eed","cs":"bea40c01494619cd87d6b4028a79d207ce658555b14c2ca151546bb4bd985e39","zh":"b760e540a2d9bb94999864fb08b48d605eee680d2e6de515c6eaed62c98aaa84","ber":"734b8f0d4b9dc2e35d4f30b29cce4cc470976171833d8ae80107eb5c46ab4d74"}
def read_frozen_baseline(folder,lang):
    raw=gzip.decompress((folder/(lang+".json.gz")).read_bytes())
    if hashlib.sha256(raw).hexdigest()!=FROZEN_BASELINE_SHA256[lang]:
        raise ValueError("Frozen original runtime baseline checksum mismatch: "+lang)
    record=json.loads(raw)
    if record.get("lang")!=lang or record.get("issues") or record.get("page_errors") or set(record.get("lessons",{}))!={"beginner","graph"}:
        raise ValueError("Frozen runtime baseline incomplete: "+lang)
    if {k:len(v) for k,v in record["lessons"].items()}!={"beginner":21,"graph":8} or not record.get("ids") or not record.get("visible_controls") or not record.get("radar_filters") or not record.get("support_dialogs"):
        raise ValueError("Frozen runtime baseline lacks comparison evidence: "+lang)
    return record

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("base",type=pathlib.Path);parser.add_argument("candidate",type=pathlib.Path);parser.add_argument("--frozen-baseline",action="store_true",help="Read hash-pinned original-runtime observations instead of historical executable source");parser.add_argument("--out",type=pathlib.Path,default=ROOT/"runtime_report.json");parser.add_argument("--require-v-transform-gate",action="store_true",help="Require owner-approved temporary V-transform moratorium notice and disabled fields");parser.add_argument("--require-upper-limit-labels",action="store_true",help="Check approved upper-limit legend and tooltip from actual runtime in all eight locales");parser.add_argument("--approved-guide-revision",action="store_true",help="Require exact reviewed 29-lesson tutorial revision and actual 8-locale regression; original other content stays exact");args=parser.parse_args()
    output={"results":[],"blocked":None}
    manifest=json.loads((ROOT/"baseline.json").read_text())
    try:
        guide_data=None
        if args.approved_guide_revision:
            guide_data=approved_guide_data(args.candidate)
            test_out=args.out.resolve().with_name("a9-guide-qa.json")
            env={**os.environ,"ASTROLAB_GUIDE_QA_OUT":str(test_out)}
            subprocess.run([sys.executable,str(args.candidate.resolve()/"tests/run_a9_guide_revision_autotest.py")],cwd=args.candidate,env=env,check=True)
            result=json.loads(test_out.read_text(encoding="utf-8"))
            if result["edition"]!="ux" or result["lesson_counts"]!={l:29 for l in LANGS} or result["errors"]:
                raise ValueError("Approved guide regression evidence incomplete")
            output["approved_guide_test"]=str(test_out)
        with sync_playwright() as p:
            executable=os.environ.get("ASTROLAB_CHROMIUM_EXECUTABLE") or None
            browser=p.chromium.launch(headless=True,**({"executable_path":executable,"args":["--no-sandbox","--disable-dev-shm-usage"]} if executable else {}))
            for lang in LANGS:
                baseline=read_frozen_baseline(args.base,lang) if args.frozen_baseline else run(browser,args.base,lang,False)
                candidate=run(browser,args.candidate,lang,True,args.require_v_transform_gate,args.require_upper_limit_labels,args.approved_guide_revision)
                output["results"].append({"lang":lang,"base":baseline,"candidate":candidate,"differences":compare(baseline,candidate,manifest,guide_data)})
            browser.close()
    except Exception as e:
        output["blocked"]=str(e)
    args.out.write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding="utf-8")
    if output["blocked"]:print("BLOCKED: "+output["blocked"]);return 2
    base_count=sum(len(x["base"]["issues"]) for x in output["results"])
    count=sum(len(x["candidate"]["issues"])+len(x["differences"]) for x in output["results"])
    js_errors=sum(len(x["candidate"]["page_errors"])+len(x["base"]["page_errors"]) for x in output["results"])
    catalogue=[tuple((r["candidate"].get("catalog_status_labels") or {}).values()) for r in output["results"]]
    if any(catalogue):
        if any(len(x)!=8 for x in catalogue) or len(set(catalogue))!=len(LANGS):
            print("Catalogue-status runtime labels do not all distinguish the eight original locales")
            count+=1
    # Exactly nine independently expected real DOM provenance cases in every
    # locale; absence of any one cannot turn a failed test into a pass.
    if any(catalogue):
        for row in output["results"]:
            if len(row["candidate"].get("catalog_source_labels",[]))!=9:
                print("Missing complete catalogue-source runtime evidence in "+row["lang"])
                count+=1
    if args.require_upper_limit_labels:
        localized=[(r["candidate"].get("upper_limit_labels") or {}).get("legend","") for r in output["results"]]
        if len(set(localized))!=len(LANGS) or "" in localized:
            print("Upper-limit labels failed to distinguish all eight locales")
            count+=1
    print(f"{len(output['results'])} locales; {base_count} baseline issues; {count} candidate issues/differences; {js_errors} JavaScript errors.")
    return int(bool(count or base_count or js_errors))
if __name__=="__main__":sys.exit(main())
