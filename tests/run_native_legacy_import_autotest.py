#!/usr/bin/env python3
"""Actual native archive importer, restart, races, atomic failures, actual browser picker.
Uses only synthetic data and temporary user dirs, no external communications.
"""
import os,json,tempfile,sys,concurrent.futures,shutil
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Source_and_Build'))
from backend import astrolab_backend_core as core
from desktop_launcher import AstroLabDiskBridge
S=core.AavsoNativeAndStorageService
HEADER='#TYPE=EXTENDED\n#OBSCODE=TEST\n#DELIM=,\n#DATE=JD\n'
def row(star,band,merr,jd=2461350.1):
 return ','.join(map(str,[star,jd,8.2,merr,band,'NO','STD','ENSEMBLE','na','na','na','na','na','na','na']))+'\n'
RAW=HEADER+row('W UMa','TG','0.015')+row('W UMa','B','')+row('W UMa','V','NA')+row('W UMa','','0')+row('SZ Lyn','TG','0.04')+row('W Ursae Majoris','TG','0.015')
def main():
 with tempfile.TemporaryDirectory() as td:
  os.environ['ASTROLAB_STORAGE_DIR']=str(Path(td)/'archive')
  os.environ['ASTROLAB_PROFILE_DIR']=str(Path(td)/'profile')
  # Native bridge mirror writes adjacent file; use synthetic UI copy, never touch source fixture.
  ui=Path(td)/'ui';shutil.copytree(ROOT/'Source_and_Build/pwa_mobile_and_electron',ui)
  html=ui/'index.html';bridge=AstroLabDiskBridge(str(html))
  seed=S.save_converted_session('SS Cyg','TEST','S50','seed.csv',HEADER+row('SS Cyg','TG','0.04',2461300.1));assert seed['ok'],seed
  old=S.load_storage_db()
  def imp(content,filename='legacy.csv'):
   return bridge.backend_import_legacy_archive({'content':content,'fileName':filename})
  # Native actual bridge + chooser in same browser (real JS->Python method, no mock persistence).
  from playwright.sync_api import sync_playwright
  with sync_playwright() as pw:
   opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
   if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
   browser=pw.chromium.launch(**opts); ctx=browser.new_context(viewport={'width':1500,'height':1000})
   ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort())
   page=ctx.new_page();calls=[];errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.expose_function('actualArchiveImport',lambda payload:(calls.append(payload),bridge.backend_import_legacy_archive(payload))[1])
   page.goto(html.as_uri(),wait_until='domcontentloaded')
   if page.locator('#btnCloseSplash').is_visible():page.locator('#btnCloseSplash').click()
   if page.locator('#uxgTourSkip').is_visible():page.locator('#uxgTourSkip').click()
   if page.evaluate('!!window.AstroLabUXShell'):
    assert page.locator('#uxgPro').count()==0 and page.locator('#uxNav-fits').is_visible();page.locator('#uxNav-session').click()
   page.evaluate("""db=>{window.pywebview={api:{backend_import_legacy_archive:payload=>window.actualArchiveImport(payload),backend_fetch_aavso_light_curve:async()=>({ok:true,otherObserversPoints:[],userAavsoPoints:[],networkStatus:'no_data'}),save_store_item:async()=>true}};
     window.applyAstroLabJournalDb(db);
     const st=document.getElementById('starid');st.value='SS Cyg';
     const hdr='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR';
     const r=['SS Cyg','Non-reference star',122,44,12,'/',9.2,.03,800,900,'20s','2026.11.16 00:00:00',2461300.1,'','',2461300.1,'','true',36].join(',');
     window.updateDuplicateFilterBannerUI([hdr,r,r],'SS Cyg',false);
   }""",old)
   # The cause-banner is opened using actual duplicate analysis; click the actual import picker.
   button=page.locator('#btnRegisterOldCsvAsSent')
   for d in button.locator('xpath=ancestor::details[not(@open)]').all()[::-1]:
    summary=d.locator(':scope > summary')
    if summary.is_visible():summary.click()
   if not button.is_visible() and page.evaluate('!!window.AstroLabUXShell'):
    for idx in [1,2,3,4,0]:
     if button.is_visible():break
     page.locator('#uxStep-'+str(idx)).click()
   button.wait_for(state='visible')
   with page.expect_file_chooser() as fc:button.click()
   fc.value.set_files({'name':'legacy-import.csv','mimeType':'text/csv','buffer':RAW.encode()})
   page.wait_for_function("window._lastLegacyArchiveImportResult?.added===5 && !document.getElementById('btnRegisterOldCsvAsSent').disabled")
   assert len(calls)==1 and calls[0]['content']==RAW,calls
   assert page.evaluate("window.getAstroLabLocalConvertedHistory().points.length===6")
   assert not errors,errors
   # Direct replay of exact bytes through real UI contract; import result contains actual committed counts.
   assert page.evaluate("async raw=>await window.registerSentFileContentToDb(raw,'same-content-new-name.csv')",RAW)==0
   assert len(calls)==2
   browser.close()
  after=S.load_storage_db();assert after['sessions']==old['sessions'] and after['points'][0]==old['points'][0]
  new=after['points'][1:];assert [p['merr'] for p in new]==[.015,None,None,None,.04],new
  assert [p['band'] for p in new]==['TG','B','V','UNKNOWN','TG'] and all(p['submissionStatus']=='unknown' and p['status']=='imported_locally' and p['source_sha256'] for p in new)
  # Reinitialization runs the actual native startup loader on exact same profile/storage.
  del bridge
  bridge=AstroLabDiskBridge(str(html))
  assert json.loads(bridge._store['seestar_converted_photometry_db_v1'])==after
  assert imp(RAW)['added']==0
  baseline=Path(S.get_storage_db_path()).read_bytes()
  # Invalid content and simulated atomic-write error must not modify existing archive.
  assert not imp('invalid unrelated file')['ok']
  assert not imp('#WEBOBS_PREVIEW_ONLY\n'+RAW)['ok']
  with patch.object(core,'atomic_write_json',side_effect=OSError('simulated disk write failure')):
   failed=imp(HEADER+row('W UMa','B','.02',2461351.1))
  assert not failed['ok'] and failed['errorCode']=='STORAGE_WRITE_FAILED'
  assert Path(S.get_storage_db_path()).read_bytes()==baseline
  # Parallel native storage calls must serialize and preserve all unique rows.
  payloads=[HEADER+row('RW Tau',x,'.03',2461352.1) for x in ('TG','B','V','TG','B','V')]
  with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
   results=list(pool.map(imp,payloads))
  assert sum(r['added'] for r in results)==3 and all(r['ok'] for r in results),results
  # Native DB is saved even if the secondary UI mirror cannot be written; explicit warning.
  with patch.object(bridge,'_save_to_disk',side_effect=OSError('simulated mirror failure')):
   result=imp(HEADER+row('SZ Lyn','V','.02',2461353.1))
  assert result['ok'] and result['mirrorWarning'] and result['added']==1
  bridge=AstroLabDiskBridge(str(html))
  assert len(json.loads(bridge._store['seestar_converted_photometry_db_v1'])['points'])==10
  print('NATIVE_LEGACY_IMPORT_ACTUAL_PICKER_RESTART_DUPLICATES_RACE_ATOMIC_FAILURE_PASS')
def windows_read_sharing_regression():
 """Model Win32 replace/delete sharing conflict for the authoritative DB.

 Hold a real Python read handle in a separate thread. Linux permits rename
 while open; inject the Windows-style sharing violation only when that handle
 is live. A writer must wait for the service read lock, not return success
 with guessed counts nor lose data. No timing assumption about Windows host.
 """
 import builtins,contextlib,threading
 with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {'ASTROLAB_STORAGE_DIR':str(Path(td)/'archive'),'ASTROLAB_PROFILE_DIR':str(Path(td)/'profile')}):
  existing=HEADER+row('SS Cyg','TG','.04',2461300.1)
  incoming=HEADER+row('RW Tau','B','.03',2461352.1)
  assert S.import_legacy_archive(existing,'seed.csv')['added']==1
  db_path=os.path.abspath(S.get_storage_db_path())
  held=threading.Event();released=threading.Event();reader_closed=threading.Event();writer_attempt=threading.Event();replace_attempt=threading.Event();reader_lock_entered=threading.Event()
  failures=[];results={};real_open=builtins.open;real_replace=os.replace

  @contextlib.contextmanager
  def held_reader(*args,**kwargs):
   try:
    with real_open(*args,**kwargs) as f:
     held.set()
     if not released.wait(10):raise TimeoutError('regression did not release reader')
     yield f
   finally:
    reader_closed.set()

  def model_open(path,*args,**kwargs):
   if threading.current_thread().name=='archive-bridge-reader' and os.path.abspath(path)==db_path:
    return held_reader(path,*args,**kwargs)
   return real_open(path,*args,**kwargs)

  def model_replace(src,dst,*args,**kwargs):
   if os.path.abspath(dst)==db_path:
    if held.is_set() and not reader_closed.is_set():
     failures.append('replace attempted during live Windows-style read handle')
     replace_attempt.set()
     raise PermissionError(13,'simulated Windows sharing violation',dst)
    replace_attempt.set()
   return real_replace(src,dst,*args,**kwargs)

  def read():
   try:results['snapshot']=S.load_storage_db()
   except BaseException as e:results['read_error']=repr(e)

  # Instrument the actual write transaction lock so the test observes it
  # requesting ownership; this is not a substituted lock implementation.
  service_lock=S._lock
  class ObservedLock:
   def __enter__(self):
    if threading.current_thread().name=='archive-writer':writer_attempt.set()
    acquired=service_lock.__enter__()
    if threading.current_thread().name=='archive-bridge-reader':reader_lock_entered.set()
    return acquired
   def __exit__(self,*args):return service_lock.__exit__(*args)
  def write():
   try:results['import']=S.import_legacy_archive(incoming,'new.csv')
   except BaseException as e:results['write_error']=repr(e)

  with patch.object(core,'open',side_effect=model_open,create=True),patch.object(core.os,'replace',side_effect=model_replace),patch.object(S,'_lock',ObservedLock()):
   reader=threading.Thread(target=read,name='archive-bridge-reader',daemon=True)
   writer=threading.Thread(target=write,name='archive-writer',daemon=True)
   reader.start()
   try:
    assert held.wait(5),'reader did not hold an open archive handle'
    writer.start()
    assert writer_attempt.wait(5),'writer did not attempt archive transaction'
    # Windows would reject replacement before the reader is closed. For an
    # actually locked reader we have also observed the writer waiting on
    # that lock; release promptly without waiting for its completion.
    if not reader_lock_entered.is_set():
     assert replace_attempt.wait(5),'unlocked reader did not expose replace attempt'
    else:
     assert not service_lock.acquire(blocking=False),'reader did not retain the service lock'
   finally:
    released.set()
   reader.join(10);writer.join(10)
   assert not reader.is_alive() and not writer.is_alive(),'lock-order deadlock'
  assert not failures,(failures,results)
  assert results.get('import',{}).get('ok') and results['import']['added']==1,results
  assert results['snapshot']['points'][0]['star']=='SS Cyg' and len(results['snapshot']['points'])==1,results
  after=S.load_storage_db()
  assert len(after['points'])==2 and [p['star'] for p in after['points']]==['SS Cyg','RW Tau'],after
  baseline=Path(db_path).read_bytes()
  replay=S.import_legacy_archive(incoming,'duplicate.csv')
  assert replay['ok'] and replay['added']==0 and replay['duplicates']==1,replay
  assert Path(db_path).read_bytes()==baseline
  # Reentrant lock must not deadlock when existing save opens history under
  # the writer lock (duplicate-session path).
  seed=S.save_converted_session('SZ Lyn','TEST','S50','seed.csv',HEADER+row('SZ Lyn','TG','.04',2461320.1))
  assert seed['ok'],seed
  session_result={}
  def retry_session():session_result.update(S.save_converted_session('SZ Lyn','TEST','S50','duplicate.csv',HEADER+row('SZ Lyn','TG','.04',2461320.1)))
  retry=threading.Thread(target=retry_session,daemon=True);retry.start();retry.join(10)
  assert not retry.is_alive(),'nested duplicate-session read deadlocked'
  assert session_result.get('ok') and session_result['sessionId']==seed['sessionId'],session_result
  print('NATIVE_ARCHIVE_WINDOWS_READ_SHARING_AND_REENTRANT_DUPLICATES_PASS')
if __name__=='__main__':
 main()
 windows_read_sharing_regression()
