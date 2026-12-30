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
if __name__=='__main__':main()
