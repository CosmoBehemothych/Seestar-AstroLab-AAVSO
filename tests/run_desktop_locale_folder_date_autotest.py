#!/usr/bin/env python3
"""Regressions for alpha.2: installer language, native CSV folder, date, hover."""
from pathlib import Path
from unittest.mock import patch
import json
import os
import shutil
import sys
import tempfile
import types
import re

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Source_and_Build"))
sys.path.insert(0, str(ROOT / "tests"))
import desktop_launcher as dl
import run_localization_autotest as loc

LANGS = ("en", "ru", "es", "de", "fr", "zh", "cs", "ber")
INSTALLER_LANGS = {"english":"en","russian":"ru","spanish":"es","german":"de","french":"fr","chinese":"zh","czech":"cs"}

def test_installed_profile(profile, chosen, install_dir=None):
    """Used by Windows installer smoke with actual installer-produced markers."""
    profile = Path(profile)
    ui = profile / "smoke_ui"
    ui.mkdir(exist_ok=True)
    (ui / "index.html").write_text("<html></html>", encoding="utf-8")
    store_path = profile / "user_persistent_store.json"
    previous = json.loads(store_path.read_text(encoding="utf-8")) if store_path.exists() else {}
    env = patch.dict(os.environ, {"ASTROLAB_PROFILE_DIR":str(profile)})
    if install_dir is None:
        context = patch.object(dl.sys, "frozen", False, create=True)
        executable = patch.object(dl.sys, "executable", sys.executable)
    else:
        context = patch.object(dl.sys, "frozen", True, create=True)
        executable = patch.object(dl.sys, "executable", str(Path(install_dir) / "Seestar AstroLab.exe"))
    with env, context, executable, patch.object(dl, "AavsoNativeAndStorageService", None):
        bridge = dl.AstroLabDiskBridge(str(ui / "index.html"))
        result = bridge.get_all_store()
        assert all(result[k] == chosen for k in ("lang", "seestar_lang", "seestar_user_lang"))
        assert not (profile / "installer_lang.txt").exists()
        for k, v in previous.items():
            if k not in ("lang","seestar_lang","seestar_user_lang","installer_lang","seestar_installer_language_generation","seestar_donate_launch_count","seestar_host_counted_this_launch"):
                assert result[k] == v, k
        mirror = (ui / "user_persistent_store.js").read_text(encoding="utf-8")
        assert json.loads(mirror.split(" = ", 1)[1].rstrip(";\n")) == result
        # A manual language choice persists on normal restart even with install-dir marker present.
        manual = "ru" if chosen != "ru" else "en"
        bridge.save_store_item("seestar_user_lang", manual)
        again = dl.AstroLabDiskBridge(str(ui / "index.html"))
        assert again.get_all_store()["seestar_user_lang"] == manual
    print("INSTALLER_LANGUAGE_PRESERVES_PROFILE_PASS", chosen)


def test_native_language_and_folder():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        profile = root / "profile"
        profile.mkdir()
        (profile / "user_persistent_store.json").write_text(json.dumps({
            "lang":"ru","seestar_lang":"ru","seestar_user_lang":"ru",
            "obscode":"XTEST","history":"KEEP_THIS_HISTORY"
        }), encoding="utf-8")
        for idx, lang in enumerate(LANGS):
            (profile / "installer_lang.txt").write_text(f"{lang}|202612280000{idx:02d}", encoding="utf-8")
            test_installed_profile(profile, lang)
        # Failed JSON or JS sync must not consume one-shot marker.
        (profile / "installer_lang.txt").write_text("en|20261228000100", encoding="utf-8")
        with patch.dict(os.environ, {"ASTROLAB_PROFILE_DIR":str(profile)}), patch.object(dl,"AavsoNativeAndStorageService",None), patch.object(dl,"atomic_write_text",side_effect=OSError("test mirror failure")):
            try: dl.AstroLabDiskBridge(str(profile / "smoke_ui/index.html"))
            except OSError: pass
            else: raise AssertionError("mirror failure silently accepted")
        assert (profile / "installer_lang.txt").exists()
        test_installed_profile(profile, "en")
        files = root / "W UMa_sub"
        files.mkdir(); (files/"sub").mkdir()
        # Test both Unix and Windows separators on every OS, including UTF-8 BOM.
        (files/"a.CSV").write_bytes(b"a,b\n1,2")
        (files/"sub/b.csv").write_bytes("a,b\r\n3,4".encode("utf-8-sig"))
        (files/"not_csv.fits").write_bytes(b"FITS should not be read")
        (files/"sub/not_csv.jpg").write_bytes(b"IMG should not be read")
        try:
            (files / "file-link.csv").symlink_to(root / "private.csv")
            (root / "private.csv").write_text("DO_NOT_READ")
        except OSError: pass
        fake_window = types.SimpleNamespace(create_file_dialog=lambda *_, **_kwargs: [str(files)])
        fake_webview = types.SimpleNamespace(windows=[fake_window], FileDialog=types.SimpleNamespace(FOLDER=20))
        bridge = object.__new__(dl.AstroLabDiskBridge)
        # This isolated legacy test bypasses __init__; supply its real chooser state.
        bridge._seestar_lock = dl.threading.Lock()
        bridge._folder_picker_active = False
        with patch.dict(sys.modules, {"webview":fake_webview}):
            res = bridge.backend_choose_csv_folder()
            assert res["ok"] and not res["cancelled"]
            assert sorted((x["name"],x["text"]) for x in res["files"]) == [("a.CSV","a,b\n1,2"),("b.csv","a,b\n3,4")]
            assert res["ignoredNonCsvCount"] >= 2
            fake_window.create_file_dialog = lambda *_, **_kwargs: []
            assert bridge.backend_choose_csv_folder()["cancelled"]
            fake_window.create_file_dialog = lambda *_, **_kwargs: [str(files)]
            (files/"too_big.csv").write_bytes(b"x"*(8*1024*1024+1))
            assert bridge.backend_choose_csv_folder()["errorCode"] == "CSV_FOLDER_LIMIT"
        print("NATIVE_FOLDER_RECURSIVE_CSV_ONLY_CANCEL_LIMIT_PASS")


def test_browser():
    pwa = ROOT / "Source_and_Build/pwa_mobile_and_electron"
    css=(pwa/"astrolab_styles.css").read_text(encoding="utf-8")
    tpl=(pwa/"astrolab_view_template.js").read_text(encoding="utf-8")
    js=(pwa/"astrolab_engine_bridge.js").read_text(encoding="utf-8")
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head>
    <body><div id="app"></div><script>{tpl}</script><script>
    try {{ localStorage.setItem("seestar_user_lang","ru"); }} catch (_) {{}}
    window.__SEESTAR_DISK_STORE__={{seestar_user_lang:"en",lang:"en",seestar_host_counted_this_launch:"1"}};
    </script><script>{js}</script></body></html>"""
    result=loc.eval_in_browser(html,r"""(async()=>{
        const o={initial:document.documentElement.lang};
        const sel=document.getElementById("langSelect");
        const btn=document.getElementById("btnSelectPerFrameFolder");
        const webPicker=document.getElementById("csvFolderInput");
        let webClicks=0,nativeCalls=0;
        webPicker.click=()=>{webClicks++};
        window.pywebview={api:{backend_choose_csv_folder:async()=>{nativeCalls++;return {ok:true,files:[],ignoredNonCsvCount:4}},save_store_item:async()=>true}};
        o.msgs={};
        for(const l of ["en","ru","es","de","fr","zh","cs","ber"]){
            sel.value=l; sel.dispatchEvent(new Event("change",{bubbles:true}));
            btn.click(); await new Promise(r=>setTimeout(r,20));
            const msg=document.getElementById("csvModePipelineBadge").textContent;
            o.msgs[l]=msg;
            if(!msg.includes("4")||msg.includes("{ignored}"))throw Error("CSV notice "+l);
        }
        o.nativeCalls=nativeCalls;
        o.webClicks=webClicks;
        const before=document.getElementById("csvModePipelineBadge").textContent;
        window.pywebview.api.backend_choose_csv_folder=async()=>({ok:false,cancelled:true});
        btn.click();await new Promise(r=>setTimeout(r,20));
        o.cancelPreserves=before===document.getElementById("csvModePipelineBadge").textContent;
        window.pywebview.api.backend_choose_csv_folder=async()=>({ok:false,errorCode:"CSV_FOLDER_READ"});
        sel.value="ru";sel.dispatchEvent(new Event("change",{bubbles:true}));
        btn.click();await new Promise(r=>setTimeout(r,20));
        o.readError=document.getElementById("toastContainer").textContent;
        const d=document.getElementById("obsFilterDate");
        d.value="abc";d.dispatchEvent(new Event("input",{bubbles:true}));
        o.letters=d.value;
        d.value="31.02.2026";d.dispatchEvent(new Event("input",{bubbles:true}));
        o.invalid=d.getAttribute("aria-invalid")==="true"&&!d.checkValidity();
        d.dispatchEvent(new Event("change",{bubbles:true}));
        o.invalidRejected=d.value==="";
        d.value="29022024";d.dispatchEvent(new Event("input",{bubbles:true}));
        d.dispatchEvent(new Event("change",{bubbles:true}));
        o.leap=d.value;
        const ev=new InputEvent("beforeinput",{cancelable:true,bubbles:true,data:"x",inputType:"insertText"});
        d.dispatchEvent(ev);o.beforeinputBlocked=ev.defaultPrevented;
        const tr=document.createElement("tr");tr.className="obs-clickable-row";
        tr.innerHTML="<td><button>test</button></td>";
        const obs=document.getElementById("obsByStarTableBody");obs.appendChild(tr);
        o.hoverStyle=[...document.styleSheets].some(st=>[...st.cssRules].some(r=>r.selectorText?.includes("#obsByStarTableBody tr.obs-clickable-row:hover")));
        o.cursor=getComputedStyle(tr).cursor;
        return o;
    })()""",port=9297,await_promise=True,wait_ms=1200)
    print("DESKTOP_BROWSER_RESULT",json.dumps(result,ensure_ascii=False))
    assert result["initial"]=="en" and len(set(result["msgs"].values()))==8
    assert result["nativeCalls"]==8 and result["webClicks"]==0 and result["cancelPreserves"]
    assert "Не удалось прочитать" in result["readError"]
    assert result["letters"]=="" and result["invalid"] and result["invalidRejected"]
    assert result["leap"]=="29.02.2024" and result["beforeinputBlocked"]
    assert result["hoverStyle"] and result["cursor"]=="pointer"

def main():
    if len(sys.argv)>1 and sys.argv[1]=="--installed-profile":
        test_installed_profile(sys.argv[2],sys.argv[3],sys.argv[4])
        return
    test_native_language_and_folder()
    test_browser()
    print("DESKTOP_LOCALE_FOLDER_DATE_ALL_PASS")

if __name__=="__main__":
    main()
