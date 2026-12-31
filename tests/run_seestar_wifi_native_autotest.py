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
    # Local chooser uses an explicitly local directory, even if a redirected
    # profile points to a network share. A selected manual UNC path is still accepted.
    sample=r"C:\Users\Fixture"
    with patch.dict(os.environ,{"SystemDrive":"C:","USERPROFILE":sample}),patch.object(sys,"platform","win32"):
        import stat
        with patch.object(dl.os,"lstat",return_value=types.SimpleNamespace(st_mode=stat.S_IFDIR,st_file_attributes=0)):
            assert dl._local_folder_start()==sample
            local_win=Win();local_win.chosen=[]
            assert dl._seestar_pick_directory(local_win,20,None)==([],None)
            assert local_win.calls[-1]=={"directory":sample}
        with patch.object(dl.os,"lstat",return_value=types.SimpleNamespace(st_mode=stat.S_IFDIR,st_file_attributes=0x400)):
            assert dl._local_folder_start()=="C:\\"
    with patch.dict(os.environ,{"SystemDrive":"C:","USERPROFILE":example}):
        assert dl._local_folder_start()=="C:\\"
    # Concurrent requests cannot open another native modal; after cancel/failure,
    # lock is released, and log contains lifecycle only (no selected path/IP).
    gate=threading.Event();resume=threading.Event();calls=[];logs=[]
    class BlockingWin:
        def create_file_dialog(self,kind,**kwargs):
            calls.append(kwargs);gate.set()
            assert resume.wait(10)
            return []
    logger=types.SimpleNamespace(log_event=lambda *a:logs.append(a))
    with patch.object(dl,"AstroLabDiagnosticLogger",logger):
        result=[];t=threading.Thread(target=lambda:result.append(bridge._pick_folder_once(BlockingWin(),20,None,"fits")))
        t.start()
        try:
            assert gate.wait(5)
            assert bridge._pick_folder_once(BlockingWin(),20,None,"csv")== (None,"SEESTAR_BUSY")
            assert len(calls)==1
        finally:
            resume.set();t.join(10)
        assert not t.is_alive() and result==[([],None)] and not bridge._folder_picker_active
        class BadWin:
            def create_file_dialog(self,*a,**kw):raise OSError(example)
        assert bridge._pick_folder_once(BadWin(),20,None,"fits")== (None,"PICKER_UNAVAILABLE")
        assert not bridge._folder_picker_active
        assert bridge._pick_folder_once(BlockingWin(),20,None,"fits")==([],None)
    assert any(x[2]=="busy" for x in logs) and any(x[2]=="cancelled" for x in logs) and any(x[2]=="error" for x in logs)
    assert all(example not in repr(x) and sample not in repr(x) for x in logs)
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
        # No total, percentage or success is invented for empty and zero-length inputs.
        empty=root/"empty_sub";empty.mkdir()
        result=dl._seestar_stage(bridge,str(root),str(empty),"fits",True,timeout=30,request_id="empty-qa")
        assert result==(None,"SEESTAR_EMPTY",0) and bridge.backend_seestar_transfer_status("empty-qa")=={"active":False}
        (empty/"zero.fit").write_bytes(b"")
        result=dl._seestar_stage(bridge,str(root),str(empty),"fits",True,timeout=30,request_id="zero-qa")
        assert result==(None,"SEESTAR_INTERRUPTED",0) and bridge.backend_seestar_transfer_status("zero-qa")=={"active":False}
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
        assert bridge.backend_seestar_transfer_status("fixture-a")["stage"]=="scan"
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
        assert messages[-1]=="SEESTAR_INTERRUPTED" and all(x[0]=="PROGRESS" for x in messages[:-1]),messages
        messages.clear()
        real=dl._network_manifest(root,folder,True,{".csv"})
        with patch.object(dl,"_network_manifest",side_effect=[real,{}]):
            dl._seestar_copy_worker(str(root),str(folder),str(dest),"csv",False,Sink())
        assert messages[-1]=="SEESTAR_INTERRUPTED" and all(x[0]=="PROGRESS" for x in messages[:-1]),messages
        assert (folder/"a.csv").read_bytes()==csv_original
        # Actual byte/block events from the exact worker on temporary files.
        # A controlled monotonic clock forces intermediate samples, not fake counts.
        progress_source=root/"progress_sub";progress_source.mkdir()
        (progress_source/"one.fit").write_bytes(b"a"*(2*1024*1024))
        (progress_source/"two.fit").write_bytes(b"b"*(3*1024*1024))
        progress_dest=share/"progress-dest";progress_dest.mkdir()
        messages.clear();ticks=iter(range(10000))
        with patch.object(time,"monotonic",side_effect=lambda:float(next(ticks))):
            dl._seestar_copy_worker(str(root),str(progress_source),str(progress_dest),"fits",True,Sink())
        rows=[x[1] for x in messages if isinstance(x,tuple) and x[0]=="PROGRESS"]
        assert rows[0]=={"stage":"copy","bytesCopied":0,"bytesTotal":5*1024*1024,"filesCopied":0,"filesTotal":2}
        assert rows[-1]=={"stage":"verify","bytesCopied":5*1024*1024,"bytesTotal":5*1024*1024,"filesCopied":2,"filesTotal":2}
        assert any(0<x["bytesCopied"]<x["bytesTotal"] for x in rows)
        assert [x["bytesCopied"] for x in rows]==sorted(x["bytesCopied"] for x in rows)
        assert [x["filesCopied"] for x in rows]==sorted(x["filesCopied"] for x in rows)
        assert messages[-1]==("OK",0) and all("progress_sub" not in repr(x) and "one.fit" not in repr(x) for x in rows)
        assert (progress_dest/"one.fit").read_bytes()==(progress_source/"one.fit").read_bytes()
        assert (progress_dest/"two.fit").read_bytes()==(progress_source/"two.fit").read_bytes()
        # Real engine attempts include invalid files (no fabricated photometry counts).
        sys.path.insert(0,str(args.launcher_dir.resolve()/"backend"))
        import fits_photometry_engine as actual_engine
        calls=[]
        with patch.object(actual_engine,"read_seestar_fits",return_value={"ok":False,"reason":"fixture-invalid"}):
            result=actual_engine.analyze_fits_folder(progress_source,ignore_csv=True,use_vsp_wcs=False,star_name_hint="QA",progress=lambda stage,**counts:calls.append((stage,counts)))
        assert not result["ok"] and calls==[("prepare",{}),("measure",{"attempts":0,"total":2}),("measure",{"attempts":1,"total":2}),("finalize",{"attempts":2,"total":2})],calls
        # Telemetry callback failure does not alter scientific failure or counts.
        with patch.object(actual_engine,"read_seestar_fits",return_value={"ok":False,"reason":"fixture-invalid"}):
            failed_callback=actual_engine.analyze_fits_folder(progress_source,ignore_csv=True,use_vsp_wcs=False,star_name_hint="QA",progress=lambda *a,**k:(_ for _ in ()).throw(RuntimeError("fixture")))
        assert failed_callback==result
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
            assert bridge.backend_fits_progress_status("network-qa")=={"active":True,"stage":"prepare"}
            kwargs["progress"]("measure",attempts=0,total=1)
            assert bridge.backend_fits_progress_status("network-qa")=={"active":True,"stage":"measure","attempts":0,"total":1}
            assert bridge.backend_fits_progress_status("unrelated")=={"active":False}
            return {"ok":True,"frames_processed":1,"invalid_frames_count":0}
        module=types.SimpleNamespace(DEFAULT_ADU_CEILING=45000,analyze_fits_folder=analyze)
        with patch.dict(sys.modules,{"fits_photometry_engine":module,"numpy":types.SimpleNamespace()}),patch.object(dl,"_seestar_stage",return_value=(str(stage),None,0)):
            assert bridge.backend_analyze_fits_folder({"folder":r"\\8.8.8.8\x"})["errorCode"]=="SEESTAR_FOLDER"
            assert bridge.backend_analyze_fits_folder({"folder":"seestar-smb:forged"})["errorCode"]=="SEESTAR_FOLDER"
            assert bridge.backend_analyze_fits_folder({"folder":token,"ignoreCsv":True,"progressRequestId":"network-qa"})["ok"]
            assert bridge.backend_fits_progress_status("network-qa")=={"active":False}
            assert len(engine_calls)==1 and not stage.exists()
        ready=threading.Event();resume=threading.Event()
        def local_analyze(path,**kwargs):
            assert path==str(progress_source)
            kwargs["progress"]("measure",attempts=1,total=2)
            ready.set()
            assert resume.wait(10)
            kwargs["progress"]("finalize",attempts=2,total=2)
            return {"ok":True,"frames_processed":2}
        module.analyze_fits_folder=local_analyze
        with patch.dict(sys.modules,{"fits_photometry_engine":module,"numpy":types.SimpleNamespace()}):
            result=[]
            t=threading.Thread(target=lambda:result.append(bridge.backend_analyze_fits_folder({"folder":str(progress_source),"progressRequestId":"local-qa"})))
            t.start()
            try:
                assert ready.wait(5)
                # Independent bridge call while the analysis worker is still running.
                assert bridge.backend_fits_progress_status("local-qa")=={"active":True,"stage":"measure","attempts":1,"total":2}
                assert bridge.backend_fits_progress_status("unrelated")=={"active":False}
                assert bridge.backend_cancel_seestar_transfer("local-qa")=={"ok":False}
            finally:
                resume.set();t.join(10)
            assert not t.is_alive() and result[0]["ok"]
            assert bridge.backend_fits_progress_status("local-qa")=={"active":False}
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
