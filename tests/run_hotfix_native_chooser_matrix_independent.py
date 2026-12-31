#!/usr/bin/env python3
"""Independent acceptance of actual native chooser methods; fake window only.

No OS/network dialog is opened. OS Cancel, X, Escape all map to the native
empty result; the Windows manual smoke must exercise each action separately.
The full cross-modal busy matrix deliberately fails unguarded entry points.
"""
from pathlib import Path
from unittest.mock import patch
import os, tempfile, time, sys, threading, types, argparse
ROOT=Path(__file__).resolve().parents[1]

CONTENT=('#TYPE=EXTENDED\n#OBSCODE=TEST\n#SOFTWARE=QA fixture\n#DELIM=,\n#DATE=JD\n'
         '#OBSTYPE=CCD\n#STARID,DATE,MAG,MERR,FILT,TRANS,MTYPE,CNAME,CMAG,KNAME,KMAG,AMASS,GROUP,CHART,NOTES\n'
         'QA UMi,2461300.100000,10.4,0.02,TG,NO,STD,ENSEMBLE,na,na,na,na,na,na,na\n')
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--launcher-dir',type=Path,default=ROOT/'Source_and_Build');args=parser.parse_args()
    sys.path.insert(0,str(args.launcher_dir.resolve()));import desktop_launcher as dl
    failures=[]; pass_n=0
    def check(cond,label):
        nonlocal pass_n
        if cond:pass_n+=1
        else:failures.append(label); print("FAIL",label)
    fake_wv=types.SimpleNamespace(FileDialog=types.SimpleNamespace(FOLDER=20, OPEN=10, SAVE=30),
                                  FOLDER_DIALOG=20, OPEN_DIALOG=10, SAVE_DIALOG=30)
    assert dl.PhotometryBackendEngine.verify_converted_aavso_file(CONTENT).get('valid')
    with tempfile.TemporaryDirectory(prefix='astrolab-hotfix-independent-') as td:
        root=Path(td)
        profile=root/'profile'; profile.mkdir()
        (root/'index.html').write_text('<html></html>')
        folders=root/'Target_sub';folders.mkdir()
        (folders/'ok.csv').write_text('c,d\n1,2',encoding='utf-8')
        (folders/'ok.fit').write_bytes(b'SYNTHETIC FITS FIXTURE')
        calibration=root/'dark.fit'; calibration.write_bytes(b'SYNTHETIC DARK')
        output=root/'output.csv'
        def expect_cancel(res):return isinstance(res,dict) and res.get('cancelled') is True
        events=[]
        diag_dir=[str(root)]
        diag=types.SimpleNamespace(
          get_export_dir=lambda:diag_dir[0],set_export_dir=lambda path:(diag_dir.__setitem__(0,path) or {'ok':True,'exportDir':path}),
          log_event=lambda *a,**k:events.append((a,k)),log_exception=lambda *a,**k:None
        )
        with patch.dict(os.environ,{'ASTROLAB_PROFILE_DIR':str(profile)}),patch.object(dl,'AavsoNativeAndStorageService',None),patch.dict(sys.modules,{'webview':fake_wv}):
            bridge=dl.AstroLabDiskBridge(str(root/'index.html'))
            # Existing native methods are invoked, not reimplemented.
            bridge._seestar_probe_token=('qa-wifi','192.168.1.50',bridge._seestar_config_revision,time.monotonic())
            call={
                'local-fits':lambda:bridge.backend_choose_fits_folder(),
                'local-csv':lambda:bridge.backend_choose_csv_folder(),
                'wifi-fits':lambda:bridge.backend_choose_fits_folder('qa-wifi'),
                'wifi-csv':lambda:bridge.backend_choose_csv_folder('qa-wifi','qa-wifi-request'),
                'cal-dark':lambda:bridge.backend_choose_calibration_path('dark'),
                'cal-flat':lambda:bridge.backend_choose_calibration_path('flat'),
                'cal-directory':lambda:bridge.backend_choose_calibration_path('dark',True),
                'diagnostic-directory':lambda:bridge.backend_choose_diagnostic_log_dir(),
                'scientific-save':lambda:bridge.backend_save_scientific_csv({'fileName':'fixture.csv','content':CONTENT})
            }
            def refresh_token():
                bridge._seestar_probe_token=('qa-wifi','192.168.1.50',bridge._seestar_config_revision,time.monotonic())
            with patch.object(dl,'AstroLabDiagnosticLogger',diag),patch.object(sys,'platform','win32'):
                # Empty native dialog results, exceptions, subsequent retry.
                for kind,choose in call.items():
                    for returned in (None,[],(),['']):
                        refresh_token()
                        bridge._window=types.SimpleNamespace(create_file_dialog=lambda *a,**k:returned)
                        # Some SDKs return [""] instead of None; normalize to cancellation.
                        r=choose();check(expect_cancel(r) or (returned==[''] and not r.get('ok')),f'{kind} empty {returned!r}: {r!r}')
                    refresh_token()
                    def err(*a,**k):raise OSError('synthetic dialog failure')
                    bridge._window=types.SimpleNamespace(create_file_dialog=err)
                    r=choose();check(not r.get('ok'),f'{kind}: exception not failure')
                    bridge._window=types.SimpleNamespace(create_file_dialog=lambda *a,**k:None)
                    check(expect_cancel(choose()),f'{kind}: reopen after exception')
                # Accepted local selections after cancels must still work; no hidden file loss.
                for kind,respath in [('local-fits',folders),('local-csv',folders),('cal-dark',calibration),('cal-flat',calibration),('cal-directory',folders),('diagnostic-directory',folders),('scientific-save',output)]:
                    bridge._window=types.SimpleNamespace(create_file_dialog=lambda *a,**k:[str(respath)])
                    r=call[kind]();check(r.get('ok') is True and not r.get('cancelled'),f'{kind} choose after cancel {r!r}')
                check(output.read_text()==CONTENT,'scientific local save content')
                check((folders/'ok.fit').read_bytes()==b'SYNTHETIC FITS FIXTURE','FITS source bytes preserved')
                check((folders/'ok.csv').read_text()=='c,d\n1,2','CSV source bytes preserved')
                check(calibration.read_bytes()==b'SYNTHETIC DARK','calibration bytes preserved')
                # No click route may open a second native modal while any other
                # chooser is waiting, including a different type of file dialog.
                for first,fchoose in call.items():
                    for second,schoose in call.items():
                        refresh_token()
                        entered=threading.Event(); release=threading.Event(); n=[0]; lock=threading.Lock(); answers=[]
                        def window_pick(*args,**kwargs):
                            with lock:
                                n[0]+=1; ordinal=n[0]
                            if ordinal==1:
                                entered.set()
                                assert release.wait(5),'QA first chooser not released'
                            return None
                        bridge._window=types.SimpleNamespace(create_file_dialog=window_pick)
                        a=threading.Thread(target=lambda:answers.append(('first',fchoose())),daemon=True)
                        b=threading.Thread(target=lambda:answers.append(('second',schoose())),daemon=True)
                        a.start()
                        try:
                            assert entered.wait(1.5), (first,'first chooser never reached native dialog')
                            b.start();b.join(0.35)
                            check(n[0]==1,f'overlapping native dialogs {first}->{second}: {n[0]}')
                            # A queued call is allowed only if it never opens after a delayed stale click.
                            check(not b.is_alive(),f'{first}->{second}: rejected/busy should settle promptly')
                        finally:
                            release.set();a.join(5)
                            if b.ident is not None:b.join(5)
                        check(not a.is_alive() and not b.is_alive(),f'{first}->{second} completion')
                        check(len(answers)==2 and any(k=='first' and expect_cancel(v) for k,v in answers),f'{first}->{second} first cancel result {answers!r}')
                        check(n[0]==1,f'{first}->{second}: delayed stale modal')
                        bridge._window=types.SimpleNamespace(create_file_dialog=lambda *a,**k:None)
                        check(expect_cancel(fchoose()),f'{first}->{second} first button not recoverable')
                print(f'INDEPENDENT_NATIVE_MATRIX_PASSED_ASSERTIONS={pass_n}; FAILURES={len(failures)}')
    if failures: raise AssertionError(f'{len(failures)} native picker assertions failed')
if __name__=='__main__':main()
