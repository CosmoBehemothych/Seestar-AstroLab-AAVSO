#!/usr/bin/env python3
"""Regression suite for credential upgrade and UI, synthetic keys only."""
import argparse
import contextlib
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Source_and_Build"))
from backend.credentials import CredentialStore
import desktop_launcher as dl

TARGET="synthetic_target_key_not_a_real_secret"
AID="synthetic_aid_token_not_a_real_secret"
NEW="synthetic_replacement_not_a_real_secret"

@contextlib.contextmanager
def secure_store_test():
    if os.name=="nt":
        yield # real Windows user DPAPI
    else:
        def mock_dpapi(data, decrypt=False):
            return bytes(x^0xA6 for x in data)
        with patch.object(CredentialStore,"_secure_available",return_value=True), patch.object(CredentialStore,"_dpapi",side_effect=mock_dpapi):
            yield

def native():
    with tempfile.TemporaryDirectory() as tmp,secure_store_test():
        profile=Path(tmp)/"profile"; profile.mkdir()
        file=profile/"credentials.dpapi.json"
        s=CredentialStore(str(file))
        assert s.status()["states"]=={"target_tool":"missing","aid":"missing"}
        assert s.set("target_tool",TARGET)["persisted"]
        assert s.set("aid",AID)["persisted"]
        assert TARGET not in file.read_text() and AID not in file.read_text()
        assert s.set("target_tool"," ")["persisted"] and s.get("target_tool")==TARGET
        assert CredentialStore(str(file)).get("target_tool")==TARGET
        assert s.migrate("target_tool",TARGET)["legacySafeToDelete"]
        assert not s.migrate("target_tool",NEW)["legacySafeToDelete"]
        with patch.object(s,"_write",side_effect=OSError("test failure")):
            assert s.set("target_tool",NEW)["state"]=="session"
            assert s.get("target_tool")==NEW
            assert not s.clear("target_tool")["ok"]
        assert CredentialStore(str(file)).get("target_tool")==TARGET
        assert s.clear("target_tool")["cleared"]
        s=CredentialStore(str(file))
        assert not s.get("target_tool") and s.get("aid")==AID
        assert s.migrate("target_tool",TARGET)["legacySafeToDelete"] and not s.get("target_tool")
        assert not s.set([],TARGET)["ok"] and not s.clear([])["ok"]
        file.write_text("invalid",encoding="utf-8")
        assert s.status()["states"]["target_tool"]=="error" and not s.clear("target_tool")["ok"]
        file.unlink()
        profile_json=profile/"user_persistent_store.json"
        profile_json.write_text(json.dumps({"aavso_target_tool_api_key":TARGET,"aavso_aid_api_token":AID,"obscode":"TEST"}),encoding="utf-8")
        index=Path(tmp)/"index.html";index.write_text("")
        with patch.dict(os.environ,{"ASTROLAB_PROFILE_DIR":str(profile)}),patch.object(dl,"AavsoNativeAndStorageService",None):
            with patch.object(CredentialStore,"_write",side_effect=OSError("test failure")):
                b=dl.AstroLabDiskBridge(str(index))
                assert b.backend_get_credential_status()["states"]["target_tool"]=="session"
                assert TARGET in profile_json.read_text()
                assert TARGET not in json.dumps(b.get_all_store())
                assert TARGET not in (index.parent/"user_persistent_store.js").read_text()
            b=dl.AstroLabDiskBridge(str(index))
            assert b.backend_get_credential_status()["states"]=={"target_tool":"saved","aid":"saved"}
            assert TARGET not in profile_json.read_text() and AID not in profile_json.read_text()
            assert b.backend_set_credential({"kind":"target_tool","value":""})["persisted"]
            assert b._credentials.get("target_tool")==TARGET
            assert b.backend_set_credential({"kind":"target_tool","clear":True})["cleared"]
            b=dl.AstroLabDiskBridge(str(index))
            assert not b._credentials.get("target_tool") and b._credentials.get("aid")==AID
        with patch.object(CredentialStore,"_secure_available",return_value=False):
            s=CredentialStore(str(profile/"unavailable.json"))
            assert s.set("target_tool",TARGET)["state"]=="session"
            assert not Path(s.path).exists()
            assert not CredentialStore(s.path).get("target_tool")
    print("CREDENTIAL_NATIVE_PASS", "Windows DPAPI" if os.name=="nt" else "mock round-trip; real DPAPI requires Windows")

def installer_profile(profile,seed):
    if os.name!="nt" or os.environ.get("GITHUB_ACTIONS")!="true":
        raise RuntimeError("Installer credential smoke restricted to disposable Windows CI")
    profile=Path(profile)
    s=CredentialStore(str(profile/"credentials.dpapi.json"))
    if seed:
        assert not Path(s.path).exists()
        assert s.set("target_tool",TARGET)["persisted"]
        assert s.set("aid",AID)["persisted"]
    assert s.get("target_tool")==TARGET and s.get("aid")==AID
    assert s.status()["states"]=={"target_tool":"saved","aid":"saved"}
    assert TARGET not in Path(s.path).read_text() and AID not in Path(s.path).read_text()
    assert TARGET not in (profile/"user_persistent_store.json").read_text()
    print("ACTUAL_WINDOWS_DPAPI_UPGRADE_PROFILE_PASS")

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
        page.on("pageerror",lambda e: print("BROWSER ERROR", str(e),flush=True))
        page.route("https://**/*",lambda route:route.abort())
        page.route("http://**/*",lambda route:route.abort())
        page.add_init_script(fake)
        page.goto((ROOT/"Source_and_Build"/"pwa_mobile_and_electron"/"index.html").as_uri(),wait_until="domcontentloaded")
        page.wait_for_function("document.querySelector('#settingsApiKeyStorageStatus')?.dataset.state==='saved'")
        page.wait_for_function("document.querySelector('#aidTokenStatus')?.dataset.state==='saved'")
        assert page.input_value("#settingsAavsoApiKeyInput")=="" and page.input_value("#settingsAavsoAidToken")==""
        assert page.evaluate("localStorage.getItem('aavso_target_tool_api_key')")=="synthetic_legacy"
        page.evaluate("credentialFixture.migration=true;document.querySelector('#btnSaveAavsoApiKey').click()")
        page.wait_for_function("!document.querySelector('#btnSaveAavsoApiKey').disabled")
        assert page.evaluate("localStorage.getItem('aavso_target_tool_api_key')") is None
        assert page.evaluate("credentialFixture.calls.filter(p=>!p.migrate).length")==0
        assert page.evaluate("credentialFixture.fetches.length>0&&credentialFixture.fetches.every(x=>x==='')")
        page.evaluate("document.querySelector('#btnAidTokenSave').click(); document.querySelector('#btnClearAavsoApiKey').click(); document.querySelector('#btnAidTokenClear').click()")
        assert page.evaluate("credentialFixture.calls.filter(p=>!p.migrate).length")==0
        localized=set()
        for lang in ("en","ru","es","de","fr","zh","cs","ber"):
            page.evaluate("(lang)=>{const s=document.querySelector('#langSelect');s.value=lang;s.dispatchEvent(new Event('change'));}",lang)
            localized.add(page.locator("#settingsApiKeyStorageStatus").text_content().strip())
        assert len(localized)==8 and all(localized)
        page.evaluate("window.confirm=()=>true;credentialFixture.fail=true;document.querySelector('#btnClearAavsoApiKey').click()")
        page.wait_for_function("!document.querySelector('#btnClearAavsoApiKey').disabled")
        assert page.locator("#settingsApiKeyStorageStatus").get_attribute("data-state")=="saved"
        page.evaluate("credentialFixture.fail=false;document.querySelector('#btnClearAavsoApiKey').click()")
        page.wait_for_function("document.querySelector('#settingsApiKeyStorageStatus').dataset.state==='missing'")
        assert page.locator("#aidTokenStatus").get_attribute("data-state")=="saved"
        page.evaluate("document.querySelector('#settingsAavsoApiKeyInput').value='session_only';document.querySelector('#btnSaveAavsoApiKey').click()")
        page.wait_for_function("document.querySelector('#settingsApiKeyStorageStatus').dataset.state==='session'&&!document.querySelector('#btnSaveAavsoApiKey').disabled")
        assert page.input_value("#settingsAavsoApiKeyInput")==""
        assert page.evaluate("!Object.values(localStorage).some(v=>v==='session_only')")
        page.evaluate("document.querySelector('#btnAidTokenClear').click()")
        page.wait_for_function("document.querySelector('#aidTokenStatus').dataset.state==='missing'")
        assert page.locator("#settingsApiKeyStorageStatus").get_attribute("data-state")=="session"
        browser.close()
    print("CREDENTIAL_UI_PASS: blank Save, explicit Clear, independent AID, legacy migration failure/success, password field, session warning")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--seed-profile");parser.add_argument("--verify-profile");parser.add_argument("--native-only",action="store_true")
    args=parser.parse_args()
    if args.seed_profile or args.verify_profile: installer_profile(args.seed_profile or args.verify_profile,bool(args.seed_profile))
    else:
        native()
        if not args.native_only:ui()
