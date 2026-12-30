#!/usr/bin/env python3
"""Seestar Wi-Fi native source tests: real spawn/local snapshot, mocked UNC picker only."""
import argparse
import json
import os
import pathlib
import shutil
import sys
import tempfile
import threading
import time
import types
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--launcher-dir",type=pathlib.Path,default=ROOT/"Source_and_Build")
    args=parser.parse_args()
    sys.path.insert(0,str(args.launcher_dir.resolve()))
    import desktop_launcher as dl
    example=r"\\192.168.1.50\EMMC Images\MyWorks"
    selected=example+r"\SZ Lyn_sub"
    assert dl._seestar_smb_root("192.168.1.50")==example
    assert dl._seestar_smb_root(example)==example
    assert dl._seestar_smb_root(r"\\10.0.0.1\MyWorks")==r"\\10.0.0.1\MyWorks"
    for bad in ["8.8.8.8","127.0.0.1","https://192.168.1.50","192.168.1.50:445","192.168.1.50/whatever",r"\\192.168.1.50\bad",r"\\192.168.1.50\..\MyWorks",r"\\192.168.1.50\admin$\MyWorks"]:
        try:dl._seestar_smb_root(bad)
        except ValueError:pass
        else:raise AssertionError(bad)
    assert dl._seestar_selected_sub(example,selected)
    assert dl._seestar_root_for_selection(selected)==example
    assert dl._seestar_selected_sub(example,example+r"\Season\SZ Lyn_sub")
    for bad in [example,example+r"\SZ Lyn",example+r"\..\SZ Lyn_sub",example+r"\SZ Lyn_sub\..\X_sub",example+r"2\X_sub",r"\\192.168.1.51\EMMC Images\MyWorks\X_sub",r"C:\X_sub"]:
        assert not dl._seestar_selected_sub(example,bad),bad
    class Win:
        chosen=[selected]
        calls=[]
        def create_file_dialog(self, kind, **kwargs):
            self.calls.append(kwargs)
            return self.chosen
    win=Win(); fake=types.SimpleNamespace(windows=[win],FileDialog=types.SimpleNamespace(FOLDER=20))
    bridge=object.__new__(dl.AstroLabDiskBridge)
    bridge._seestar_lock=threading.Lock();bridge._seestar_transfer=None;bridge._seestar_fits_source=None
    bridge._seestar_probe_token=None;bridge._seestar_probe_active=False;bridge._seestar_config_revision=0
    bridge._lock=threading.Lock();bridge._store={"lang":"ru"};bridge._legacy_credentials={}
    with tempfile.TemporaryDirectory() as td:
        bridge.json_path=str(pathlib.Path(td)/"profile.json");bridge.js_path=str(pathlib.Path(td)/"profile.js")
        with patch.object(dl,"atomic_write_json",side_effect=lambda p,d:pathlib.Path(p).write_text(json.dumps(d),encoding="utf-8"),create=True),patch.object(dl,"atomic_write_text",side_effect=lambda p,t:pathlib.Path(p).write_text(t,encoding="utf-8"),create=True):
            assert not bridge.backend_get_seestar_ip()["configured"]
            assert bridge.backend_save_seestar_ip("8.8.8.8")["errorCode"]=="SEESTAR_ADDRESS"
            assert not pathlib.Path(bridge.json_path).exists()
            assert bridge.backend_save_seestar_ip("192.168.1.50")["ok"]
            assert json.loads(pathlib.Path(bridge.json_path).read_text())["seestar_wifi_ip"]=="192.168.1.50"
            assert not pathlib.Path(bridge.js_path).exists()
            bridge._write_sync_js()
            assert "192.168.1.50" not in pathlib.Path(bridge.js_path).read_text()
            assert "seestar_wifi_ip" not in bridge.get_all_store()
            assert bridge.backend_get_seestar_ip()["ip"]=="192.168.1.50"
            assert bridge.save_store_item("seestar_wifi_ip","8.8.8.8") is False
            assert bridge.remove_store_item("seestar_wifi_ip") is False
            with patch.object(sys,"platform","win32"),patch.object(dl,"_seestar_probe_read",return_value=False):
                assert not bridge.backend_check_seestar_availability()["available"]
                assert bridge.backend_choose_fits_folder("192.168.1.50")["errorCode"]=="SEESTAR_CHECK_REQUIRED"
            with patch.object(sys,"platform","win32"),patch.object(dl,"_seestar_probe_read",return_value=True) as probe:
                r=bridge.backend_check_seestar_availability();check_token=r["token"]
                assert r["available"] and probe.call_args.args==(example,)
                # Saving a new address invalidates the successful old probe.
                assert bridge.backend_save_seestar_ip("192.168.1.51")["ok"]
                assert bridge.backend_choose_fits_folder(check_token)["errorCode"]=="SEESTAR_CHECK_REQUIRED"
                def stale_probe(_):
                    bridge.backend_save_seestar_ip("192.168.1.50")
                    return True
                probe.side_effect=stale_probe
                assert bridge.backend_check_seestar_availability()["errorCode"]=="SEESTAR_STALE"
                probe.side_effect=None
                check_token=bridge.backend_check_seestar_availability()["token"]
                old=bridge._seestar_probe_token
                bridge._seestar_probe_token=(old[0],old[1],old[2],time.monotonic()-31)
                assert bridge.backend_choose_fits_folder(check_token)["errorCode"]=="SEESTAR_CHECK_REQUIRED"
                check_token=bridge.backend_check_seestar_availability()["token"]
    with patch.dict(sys.modules,{"webview":fake}),patch.object(sys,"platform","win32"):
        result=bridge.backend_choose_fits_folder(check_token)
        assert result["ok"] and result["networkSource"] and result["folder"].startswith("seestar-smb:") and example not in str(result)
        token=result["folder"];assert win.calls[-1]=={"directory":example}
        win.chosen=[];assert bridge.backend_choose_fits_folder(check_token)["cancelled"]
        assert bridge._seestar_fits_source[0]==token
        win.chosen=[r"C:\X_sub"];assert bridge.backend_choose_fits_folder(check_token)["errorCode"]=="SEESTAR_FOLDER"
        assert bridge.backend_choose_csv_folder("8.8.8.8")["errorCode"]=="SEESTAR_CHECK_REQUIRED"
        win.create_file_dialog=lambda *a,**kw: (_ for _ in ()).throw(OSError(example))
        with patch.object(dl,"AstroLabDiagnosticLogger",types.SimpleNamespace(log_event=lambda *a: (_ for _ in ()).throw(AssertionError("network exception logged")),log_exception=lambda *a: (_ for _ in ()).throw(AssertionError("network exception logged")))):
            failure=bridge.backend_choose_csv_folder(check_token)
            assert failure=={"ok":False,"errorCode":"SEESTAR_UNAVAILABLE"},failure
    with tempfile.TemporaryDirectory() as td:
        share=pathlib.Path(td)/"share";share.mkdir()
        root=share/"MyWorks";root.mkdir()
        folder=root/"QA UMi_sub";folder.mkdir()
        assert dl._seestar_probe_read(str(root),timeout=10)
        assert not dl._seestar_probe_read(str(root/"missing"),timeout=10)
        assert not dl._seestar_probe_read(str(root),timeout=0)
        (folder/"a.csv").write_bytes(b"a,b\r\n1,2\r\n")
        (folder/"a.fit").write_bytes(b"synthetic raw fixture")
        (folder/"not-an-input.txt").write_bytes(b"untouched")
        csv_original=(folder/"a.csv").read_bytes()
        # Real spawned process, no actual SMB network access.
        snapshot,error,ignored=dl._seestar_stage(bridge,str(root),str(folder),"csv",timeout=30)
        assert pathlib.Path(snapshot).name==folder.name
        assert not error and ignored==2 and (pathlib.Path(snapshot)/"a.csv").read_bytes()==csv_original
        assert [p.name for p in pathlib.Path(snapshot).iterdir()]==["a.csv"]
        dl._seestar_cleanup(snapshot)
        snapshot,error,_=dl._seestar_stage(bridge,str(root),str(folder),"fits",timeout=30)
        assert not error and {p.name for p in pathlib.Path(snapshot).iterdir()}=={"a.csv","a.fit"}
        dl._seestar_cleanup(snapshot)
        (folder/"a.csv").unlink()
        snapshot,error,_=dl._seestar_stage(bridge,str(root),str(folder),"fits",timeout=30)
        assert snapshot is None and error=="SEESTAR_PAIRED_MISSING",(snapshot,error)
        snapshot,error,_=dl._seestar_stage(bridge,str(root),str(folder),"fits",True,timeout=30)
        assert not error and [p.name for p in pathlib.Path(snapshot).iterdir()]==["a.fit"]
        dl._seestar_cleanup(snapshot)
        (folder/"a.csv").write_bytes(csv_original)
        # Native timeout and cancel terminate the spawned worker before scientific use.
        snapshot,error,_=dl._seestar_stage(bridge,str(root),str(folder),"csv",timeout=0)
        assert snapshot is None and error=="SEESTAR_TIMEOUT" and bridge._seestar_transfer is None
        output=[]
        def transfer():output.append(dl._seestar_stage(bridge,str(root),str(folder),"csv",timeout=30,request_id="fixture-a"))
        thread=threading.Thread(target=transfer)
        thread.start()
        deadline=time.monotonic()+3
        while not bridge.backend_seestar_transfer_status("fixture-a")["active"] and time.monotonic()<deadline:time.sleep(.001)
        assert not bridge.backend_seestar_transfer_status("fixture-b")["active"]
        assert not bridge.backend_cancel_seestar_transfer("fixture-b")["ok"]
        assert bridge.backend_cancel_seestar_transfer("fixture-a")["ok"]
        thread.join(10);assert not thread.is_alive()
        assert output==[(None,"SEESTAR_CANCELLED",0)],output
        assert bridge._seestar_transfer is None
        # Cancellation after real copy has started, not only before spawn.
        many=root/"many_sub";many.mkdir()
        for i in range(128):
            (many/f"{i:04d}.fit").write_bytes(b"x" * (256 * 1024))
        stage_dir=share/"cancel-stage";stage_dir.mkdir()
        output.clear()
        def copy_many():output.append(dl._seestar_stage(bridge,str(root),str(many),"fits",True,timeout=30,request_id="fixture-a"))
        with patch.object(tempfile,"mkdtemp",return_value=str(stage_dir)):
            thread=threading.Thread(target=copy_many);thread.start()
            deadline=time.monotonic()+10
            while not any(stage_dir.glob("many_sub/*.fit")) and thread.is_alive() and time.monotonic()<deadline:time.sleep(.001)
            assert any(stage_dir.glob("many_sub/*.fit")), "worker did not begin reading fixture"
            assert not bridge.backend_cancel_seestar_transfer("fixture-b")["ok"]
            assert bridge.backend_cancel_seestar_transfer("fixture-a")["ok"]
            thread.join(10);assert not thread.is_alive()
        assert output==[(None,"SEESTAR_CANCELLED",0)] and not stage_dir.exists(),output
        assert len(list(many.glob("*.fit")))==128
        # Exact worker with source read failure injected after manifest.
        messages=[]
        class Sink:
            def send(self,x):messages.append(x)
            def close(self):pass
        dest=share/"partial";dest.mkdir()
        with patch.object(dl.os,"open",side_effect=OSError(example)):
            dl._seestar_copy_worker(str(root),str(folder),str(dest),"csv",False,Sink())
        assert messages==["SEESTAR_INTERRUPTED"],messages
        messages.clear()
        real=dl._network_manifest(root,folder,True,{".csv"})
        with patch.object(dl,"_network_manifest",side_effect=[real,{}]):
            dl._seestar_copy_worker(str(root),str(folder),str(dest),"csv",False,Sink())
        assert messages==["SEESTAR_INTERRUPTED"],messages
        assert (folder/"a.csv").read_bytes()==csv_original
        # Reparse ancestor rejected: portable Windows attribute fixture.
        intermediate=root/"nested";intermediate.mkdir()
        leaf=intermediate/"X_sub";leaf.mkdir()
        real_lstat=dl.os.lstat
        def reparse(path,*a,**kw):
            st=real_lstat(path,*a,**kw)
            if pathlib.Path(path)==intermediate:return types.SimpleNamespace(st_mode=st.st_mode,st_file_attributes=0x400)
            return st
        with patch.object(dl.os,"lstat",side_effect=reparse):
            try:dl._seestar_check_path(root,leaf)
            except OSError:pass
            else:raise AssertionError("intermediate reparse accepted")
        # Actual native bridge only sends local snapshot to the photometry engine.
        stage=share/"staged";stage.mkdir()
        (stage/"a.fit").write_bytes(b"synthetic")
        engine_calls=[]
        def analyze(path,**kwargs):
            engine_calls.append((path,kwargs))
            assert path==str(stage)
            assert not str(path).startswith("\\\\")
            return {"ok":True,"frames_processed":1,"invalid_frames_count":0}
        module=types.SimpleNamespace(DEFAULT_ADU_CEILING=45000,analyze_fits_folder=analyze)
        with patch.dict(sys.modules,{"fits_photometry_engine":module,"numpy":types.SimpleNamespace()}),patch.object(dl,"_seestar_stage",return_value=(str(stage),None,0)):
            assert bridge.backend_analyze_fits_folder({"folder":r"\\8.8.8.8\x"})["errorCode"]=="SEESTAR_FOLDER"
            assert bridge.backend_analyze_fits_folder({"folder":"seestar-smb:forged"})["errorCode"]=="SEESTAR_FOLDER"
            assert bridge.backend_analyze_fits_folder({"folder":token,"ignoreCsv":True})["ok"]
            assert len(engine_calls)==1 and not stage.exists()
        stale_stage=share/"stale";stale_stage.mkdir()
        def stale_analyze(path,**kwargs):
            assert bridge.backend_release_seestar_source(token)["ok"]
            return {"ok":True,"frames_processed":1}
        module.analyze_fits_folder=stale_analyze
        with patch.dict(sys.modules,{"fits_photometry_engine":module,"numpy":types.SimpleNamespace()}),patch.object(dl,"_seestar_stage",return_value=(str(stale_stage),None,0)):
            assert bridge.backend_analyze_fits_folder({"folder":token,"ignoreCsv":True})["errorCode"]=="SEESTAR_STALE"
            assert not stale_stage.exists()
        assert not bridge.backend_release_seestar_source(token)["ok"]
        # Explicit network CSV flow hands bytes from the verified local snapshot only.
        csvstage=share/"csvstage";csvstage.mkdir()
        (csvstage/"a.csv").write_bytes(csv_original)
        win.create_file_dialog=lambda *a,**kw:[selected]
        with patch.dict(sys.modules,{"webview":fake}),patch.object(sys,"platform","win32"),patch.object(dl.os.path,"abspath",side_effect=lambda x:str(x)),patch.object(dl,"_seestar_stage",return_value=(str(csvstage),None,2)),patch.object(dl,"_seestar_probe_read",return_value=True):
            check_token=bridge.backend_check_seestar_availability()["token"]
            result=bridge.backend_choose_csv_folder(check_token)
            assert result["ok"] and result["networkSource"] and result["ignoredNonCsvCount"]==2
            assert result["files"]==[{"name":"a.csv","text":"a,b\n1,2\n"}]
            assert not csvstage.exists() and example not in str(result)
        # Normal local CSV still uses unchanged read path, including no final newline.
        (folder/"a.csv").write_bytes(b"a,b\n1,2")
        win.create_file_dialog=lambda *a,**kw:[str(folder)]
        with patch.dict(sys.modules,{"webview":fake}):
            result=bridge.backend_choose_csv_folder()
            assert result["ok"] and result["files"][0]["text"]=="a,b\n1,2",result
        assert (folder/"not-an-input.txt").read_bytes()==b"untouched"
    print("PASS: explicit IP save/privacy, actual bounded probe, token expiry/config invalidation, verified chooser, real spawned copy+timeout+cancel, pairing, reparse exclusion, local engine and local folder")
if __name__=="__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    main()
