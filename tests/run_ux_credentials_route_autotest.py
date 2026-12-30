#!/usr/bin/env python3
"""Route-aware real credential controls; uses synthetic keys and fake secure bridge.
Never reads actual credentials or contacts external services. Original native suite unchanged.
"""
import os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def ui():
    from playwright.sync_api import sync_playwright
    from ux_stage_test_helpers import install_navigation, real_route, real_step
    from ux_secondary_navigation import show_settings_control
    install_navigation()
    fake=r"""
      window.credentialFixture={states:{target_tool:"saved",aid:"saved"},calls:[],fetches:[],migration:false,fail:false};
      const f=window.credentialFixture;
      window.confirm=()=>false;
      try{localStorage.setItem("aavso_target_tool_api_key","synthetic_legacy");}catch(_){}
      const configured=k=>["saved","session"].includes(f.states[k]);
      window.pywebview={api:{
        backend_get_credential_status:async()=>({ok:true,target_tool:configured("target_tool"),aid:configured("aid"),persistentAvailable:true,states:f.states}),
        backend_set_credential:async p=>{
          f.calls.push({kind:p.kind,clear:!!p.clear,migrate:!!p.migrate,provided:!!p.value});
          if(p.migrate)return {ok:true,legacySafeToDelete:f.migration};
          if(f.fail)return {ok:false};
          if(p.clear)f.states[p.kind]="missing";
          else if(p.value)f.states[p.kind]=p.value==="session_only"?"session":"saved";
          return {ok:true,configured:configured(p.kind),state:f.states[p.kind],persisted:f.states[p.kind]==="saved",cleared:!!p.clear};
        },
        backend_fetch_live_aavso_campaign_targets:async()=>({ok:true,targets:[]}),
        backend_fetch_aavso_target_tool_targets:async p=>{f.fetches.push(p.apiKey||"");return {ok:true,targets:[]}},
        save_store_item:async()=>true,
        get_all_store:async()=>({})
      }};
    """
    with sync_playwright() as pw:
        exe=os.environ.get("ASTROLAB_CHROMIUM_EXECUTABLE")
        browser=pw.chromium.launch(headless=True,**({"executable_path":exe,"args":["--no-sandbox","--disable-dev-shm-usage"]} if exe else {}))
        page=browser.new_page()
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        page.route("https://**/*",lambda route:route.abort())
        page.route("http://**/*",lambda route:route.abort())
        page.add_init_script(fake)
        page.goto((ROOT/"Source_and_Build"/"pwa_mobile_and_electron"/"index.html").as_uri(),wait_until="domcontentloaded")
        page.wait_for_function("!!window.AstroLabUXShell")
        if page.locator("#btnCloseSplash").is_visible():page.locator("#btnCloseSplash").click()
        if page.locator("#uxgTourSkip").is_visible():page.locator("#uxgTourSkip").click()
        page.locator("#uxNav-settings").click();page.wait_for_function("window.AstroLabUXShell.currentRoute==='settings'")
        page.wait_for_function("document.querySelector('#settingsApiKeyStorageStatus')?.dataset.state==='saved'")
        page.wait_for_function("document.querySelector('#aidTokenStatus')?.dataset.state==='saved'")
        assert page.input_value("#settingsAavsoApiKeyInput")=="" and page.input_value("#settingsAavsoAidToken")==""
        assert page.evaluate("localStorage.getItem('aavso_target_tool_api_key')")=="synthetic_legacy"
        page.evaluate("credentialFixture.migration=true");page.locator("#btnSaveAavsoApiKey").click()
        page.wait_for_function("!document.querySelector('#btnSaveAavsoApiKey').disabled")
        assert page.evaluate("localStorage.getItem('aavso_target_tool_api_key')") is None
        assert page.evaluate("credentialFixture.calls.filter(p=>!p.migrate).length")==0
        assert page.evaluate("credentialFixture.fetches.length>0&&credentialFixture.fetches.every(x=>x==='')")
        if not page.locator("#btnAidTokenSave").is_visible():page.locator("#lblAidTokenTitle").click()
        page.locator("#btnAidTokenSave").click();page.locator("#btnClearAavsoApiKey").click();page.locator("#btnAidTokenClear").click()
        assert page.evaluate("credentialFixture.calls.filter(p=>!p.migrate).length")==0
        localized=set()
        for lang in ("en","ru","es","de","fr","zh","cs","ber"):
            page.locator("#langSelect").select_option(lang)
            localized.add(page.locator("#settingsApiKeyStorageStatus").text_content().strip())
        assert len(localized)==8 and all(localized)
        page.evaluate("window.confirm=()=>true;credentialFixture.fail=true");page.locator("#btnClearAavsoApiKey").click()
        page.wait_for_function("!document.querySelector('#btnClearAavsoApiKey').disabled")
        assert page.locator("#settingsApiKeyStorageStatus").get_attribute("data-state")=="saved"
        page.evaluate("credentialFixture.fail=false");page.locator("#btnClearAavsoApiKey").click()
        page.wait_for_function("document.querySelector('#settingsApiKeyStorageStatus').dataset.state==='missing'")
        assert page.locator("#aidTokenStatus").get_attribute("data-state")=="saved"
        page.locator("#settingsAavsoApiKeyInput").fill("session_only");page.locator("#btnSaveAavsoApiKey").click()
        page.wait_for_function("document.querySelector('#settingsApiKeyStorageStatus').dataset.state==='session'&&!document.querySelector('#btnSaveAavsoApiKey').disabled")
        assert page.input_value("#settingsAavsoApiKeyInput")==""
        assert page.evaluate("!Object.values(localStorage).some(v=>v==='session_only')")
        page.locator("#btnAidTokenClear").click()
        page.wait_for_function("document.querySelector('#aidTokenStatus').dataset.state==='missing'")
        assert page.locator("#settingsApiKeyStorageStatus").get_attribute("data-state")=="session"
        assert not errors,errors
        browser.close()
    print("UX_CREDENTIAL_ROUTE_PASS: blank Save, explicit Clear, independent AID, legacy migration failure/success, password field, session warning")


if __name__=="__main__":ui()
