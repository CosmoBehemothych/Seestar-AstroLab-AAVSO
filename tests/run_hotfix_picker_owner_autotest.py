#!/usr/bin/env python3
"""Pinned native dialog boundary: fake WinForms owner but real threading/queue.
No physical Windows modal is asserted here. Covers dispatch and every return path.
"""
import argparse
import pathlib
import queue
import sys
import threading
import types
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser();p.add_argument('--launcher-dir',type=pathlib.Path,default=ROOT/'Source_and_Build');args=p.parse_args()
    sys.path.insert(0,str(args.launcher_dir.resolve()));import desktop_launcher as dl
    caller=threading.get_ident();q=queue.Queue();calls=[];checks=[];parses=[]
    bridge=object.__new__(dl.AstroLabDiskBridge)
    shown=threading.Event();shown.set()
    fake_result=[None];native_failure=[False];invoke_failure=[False];skip_callback=[False]
    class Owner:
        IsDisposed=False;IsHandleCreated=True
        @property
        def InvokeRequired(self):return threading.get_ident()!=caller
        def BeginInvoke(self, action):
            if invoke_failure[0]:raise OSError('synthetic unavailable owner')
            if skip_callback[0]:
                self.IsDisposed=True;return
            completion=threading.Event();q.put((action,completion))
    owner=Owner()
    def parse(spec):
        assert threading.get_ident()!=caller
        if spec=='malformed':raise ValueError('invalid filter')
        parses.append(spec)
    def dlg(*argv):
        assert threading.get_ident()==caller,'Windows dialogs must run on owner thread'
        calls.append(argv)
        # Reentrance while this modal is active must never open a nested modal.
        assert bridge._pick_dialog_once('nested','local',lambda: (_ for _ in ()).throw(AssertionError('nested modal entered')))==(None,'SEESTAR_BUSY')
        if native_failure[0]:raise OSError('synthetic native exception')
        return fake_result[0]
    gui=types.SimpleNamespace(__name__='webview.platforms.winforms',create_file_dialog=dlg)
    win=types.SimpleNamespace(gui=gui,native=owner,events=types.SimpleNamespace(shown=shown),uid='owner',create_file_dialog=lambda *a,**k:(_ for _ in ()).throw(AssertionError('unsafe worker modal invoked')))
    def exists(path):
        assert threading.get_ident()!=caller,'filesystem validation must be on worker';checks.append(path);return path=='C:\\valid'
    def request(kind=20,**kw):
        result=[];errors=[]
        def worker():
            try:result.append(bridge._pick_dialog_once('test','local',lambda:(dl._create_native_dialog(win,kind,**kw),None)))
            except BaseException as e:errors.append(e)
        thread=threading.Thread(target=worker);thread.start()
        try:
            action,complete=q.get(timeout=.6);action();complete.set()
        except queue.Empty:pass
        thread.join(4);assert not thread.is_alive() and not errors,(thread.is_alive(),errors)
        assert not bridge._folder_picker_active,'native gate stranded'
        return result[0]
    modules={'System':types.SimpleNamespace(Action=lambda f:f),'webview.util':types.SimpleNamespace(parse_file_type=parse)}
    with patch.dict(sys.modules,modules),patch.object(dl.sys,'platform','win32'),patch.object(dl.os.path,'exists',side_effect=exists),patch.object(dl,'AstroLabDiagnosticLogger',None):
        # Native cancellation signals: Cancel/X/Escape all return None in pywebview.
        for closed in [None,[],(),[''],None]:
            fake_result[0]=closed;assert request(directory='C:\\valid')==(closed,None)
        assert len(calls)==5 and all(c[1]=='C:\\valid' and c[-1]=='owner' for c in calls)
        assert len(checks)==5
        # All native dialogs marshal to owner's GUI thread. Save is string, never path[0].
        fake_result[0]='C:\\selected.csv';assert request(30,directory='invalid',save_filename='synthetic.csv',file_types=('CSV (*.csv)',))==(fake_result[0],None)
        assert calls[-1]==(30,'',False,'synthetic.csv',('CSV (*.csv)',),'owner')
        fake_result[0]=('C:\\dark.fit',);assert request(types.SimpleNamespace(value=10),file_types=('FITS (*.fit)',))==(fake_result[0],None)
        assert parses==['CSV (*.csv)','FITS (*.fit)']
        assert request(file_types=('malformed',))==(None,'PICKER_UNAVAILABLE')
        assert request(999)==(None,'PICKER_UNAVAILABLE')
        # UNC initial directory must not synchronously probe an unreachable share.
        prior=len(checks);unc=r'\\192.168.10.100\MyWorks';fake_result[0]=None
        assert request(directory=unc)==(None,None) and len(checks)==prior and calls[-1][1]==unc
        native_failure[0]=True;assert request()==(None,'PICKER_UNAVAILABLE');native_failure[0]=False
        invoke_failure[0]=True;assert request()==(None,'PICKER_UNAVAILABLE');invoke_failure[0]=False
        skip_callback[0]=True;assert request()==(None,'PICKER_UNAVAILABLE');skip_callback[0]=False;owner.IsDisposed=False
        owner.IsDisposed=True;assert request()==(None,'PICKER_UNAVAILABLE');owner.IsDisposed=False
        owner.IsHandleCreated=False;assert request()==(None,'PICKER_UNAVAILABLE');owner.IsHandleCreated=True
        win.events.shown=types.SimpleNamespace(wait=lambda sec:False);assert request()==(None,'PICKER_UNAVAILABLE');win.events.shown=shown
        assert request()==(None,None),'fresh dialog after errors is possible'
    assert dl._selected_dialog_path(None)=='' and dl._selected_dialog_path([''])=='' and dl._selected_dialog_path('C:\\selected.csv')=='C:\\selected.csv' and dl._selected_dialog_path(['  named folder'])=='  named folder'
    print('HOTFIX_PICKER_OWNER_PASS: STA dispatch, native owner/handle/readiness checks, filter contract, cancellation, nested-modal guard, retry after failures, scoped UNC no pre-stat')
if __name__=='__main__':main()
