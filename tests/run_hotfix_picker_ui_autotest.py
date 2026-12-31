#!/usr/bin/env python3
"""Actual shipped UI, mocked native dialog/transport results only. The Windows
Cancel/X/Esc result is None at native boundary; here it is a {cancelled:true}
bridge reply. Exercise retries, cross-dialog attempts, navigation, and failed
or missing replies without changing real measurements or contacting Seestar.
"""
import argparse, os
from pathlib import Path
from playwright.sync_api import sync_playwright
from capture_a9_guide_screens import startup,route,stage,click,csv_fixture,close_warnings
from ux_secondary_navigation import show_settings_control
ROOT=Path(__file__).resolve().parents[1]
JS=r'''(()=>{
  const qa=window.qaPicker={pending:null,calls:[],probes:0,analyses:0};
  const wait=(kind,args)=>{qa.calls.push([kind,...args]);if(qa.pending)throw Error('nested mock modal opened');return new Promise((resolve,reject)=>qa.pending={resolve,reject});};
  qa.finish=v=>{const p=qa.pending;if(!p)throw Error('no pending mock modal');qa.pending=null;if(v==='reject')p.reject(new Error('synthetic bridge failure'));else p.resolve(v);};
  window.pywebview={api:{save_store_item:async()=>true,
    backend_save_seestar_ip:async()=>({ok:true}),backend_get_seestar_ip:async()=>({ok:true,ip:'192.168.10.100',configured:true}),
    backend_check_seestar_availability:async()=>({ok:true,available:true,configured:true,token:'probe-'+(++qa.probes)}),
    backend_choose_fits_folder:(...args)=>wait('fits',args),backend_choose_csv_folder:(...args)=>wait('csv',args),
    backend_choose_calibration_path:(...args)=>wait('calibration',args),
    backend_choose_diagnostic_log_dir:(...args)=>wait('diagnostic',args),
    backend_get_diagnostic_logging_enabled:async()=>({ok:true,enabled:false,exportDir:'fixture/logs'}),
    backend_analyze_fits_folder:async()=>{qa.analyses++;return {ok:false,error:'fixture empty folder'}},
    backend_seestar_transfer_status:async()=>({active:false}),backend_fits_progress_status:async()=>({active:false}),
    backend_release_seestar_source:async()=>({ok:true})}};
})()'''

def main():
 p=argparse.ArgumentParser();p.add_argument('--ui-root',type=Path,default=ROOT/'Source_and_Build/pwa_mobile_and_electron');p.add_argument('--wifi-only',action='store_true');p.add_argument('--languages',nargs='+',default=['ru','en','es','de','fr','zh','cs','ber']);a=p.parse_args()
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE') or None,args=['--no-sandbox','--disable-dev-shm-usage'])
  for i,lang in enumerate(a.languages):
   ctx=browser.new_context(viewport={'width':1366 if i%2 else 1024,'height':768},reduced_motion='reduce',offline=True,service_workers='block');ctx.add_init_script(JS)
   page=ctx.new_page();errors=[];page.on('pageerror',lambda e: errors.append(str(e)));page.set_default_timeout(12000)
   page.goto((a.ui_root/'index.html').resolve().as_uri()+'?lang='+lang,wait_until='domcontentloaded');startup(page,True,lang);route(page,'session');stage(page,0)
   # Explicit FITS selection then normal wizard route; use original visible button.
   click(page,'btnModeProFits');stage(page,1)
   def go_mode(mode):
    route(page,'session');stage(page,0);click(page,mode);stage(page,1)
   def state():return page.evaluate('window.getAstroLabScientificDatasetState()')
   def start(button,kind):
    n=page.evaluate('qaPicker.calls.length');click(page,button);page.wait_for_function("n=>qaPicker.calls.length===n+1&&!!qaPicker.pending",arg=n)
    assert page.evaluate('qaPicker.calls.at(-1)[0]')==kind
    return n+1
   def finish(v):
    page.evaluate('v=>qaPicker.finish(v)',v);page.wait_for_function('!window.AstroLabFolderActivity.active() && !window.AstroLabProFits.isChoosing()')
   def enabled(button):page.wait_for_function('id=>!document.getElementById(id).disabled&&!document.getElementById(id).hasAttribute("aria-busy")',arg=button)
   def duplicate(id,n):
    # Deliberately adversarial dispatch while native reply delayed (trusted
    # Locator clicks are used for every first action and retry).
    page.evaluate('id=>document.getElementById(id).dispatchEvent(new MouseEvent("click"))',id);page.wait_for_timeout(30);assert page.evaluate('qaPicker.calls.length')==n
   before=state()
   # Wi-Fi null/malformed reply used to leave busy/polling locked forever.
   wifi=page.locator('#uxSeestarWifiFits');page.wait_for_function("document.getElementById('uxSeestarWifiFits').dataset.state==='available'")
   n=start('uxSeestarWifiFits','fits');assert page.evaluate('qaPicker.calls.at(-1).length')==2
   duplicate('btnProSelectFitsFolder',n)
   finish(None);assert state()==before and page.evaluate('qaPicker.analyses')==0
   page.wait_for_function("document.getElementById('uxSeestarWifiFits').dataset.state==='error'",timeout=1200)
   page.wait_for_function("document.getElementById('uxSeestarWifiFits').dataset.state==='available'",timeout=6000)
   n=start('uxSeestarWifiFits','fits');finish({'ok':False,'cancelled':True});page.wait_for_function("document.getElementById('uxSeestarWifiFits').dataset.state==='error'");assert state()==before
   if a.wifi_only:print('WIFI_NULL_RETRY_PASS',lang,flush=True);ctx.close();continue
   for v in [{'ok':False,'cancelled':True},'reject',{},None,{'ok':False,'errorCode':'PICKER_UNAVAILABLE'}]:
    n=start('btnProSelectFitsFolder','fits');duplicate('btnProSelectFitsFolder',n);duplicate('btnSelectPerFrameFolder',n)
    finish(v);enabled('btnProSelectFitsFolder');assert state()==before and page.evaluate('qaPicker.analyses')==0
   # Same-observation navigation alone does not discard an explicitly
   # selected folder. Changed target/mode still invalidates stale results.
   start('btnProSelectFitsFolder','fits');stage(page,0);finish({'ok':True,'folder':'fixture/empty_sub'});assert page.evaluate('qaPicker.analyses')==1;stage(page,1);enabled('btnProSelectFitsFolder')
   start('btnProSelectFitsFolder','fits');stage(page,0);page.locator('#starid').fill('SZ Lyn');changed=state();finish({'ok':True,'folder':'fixture/stale_sub'});assert page.evaluate('qaPicker.analyses')==1 and state()==changed
   page.locator('#starid').fill('W UMa');stage(page,1);enabled('btnProSelectFitsFolder')
   # Positive case: the quality-step empty source shortcut automatically
   # moves to Step2 after dispatch; this legitimate navigation is not stale.
   stage(page,2);start('btnEmptyStateSelectCsv','fits');page.wait_for_function('window.AstroLabUXSession.currentStep===1');finish({'ok':True,'folder':'fixture/empty_sub'});assert page.evaluate('qaPicker.analyses')==2;enabled('btnProSelectFitsFolder')
   start('btnProSelectFitsFolder','fits');finish({'ok':True,'folder':'fixture/empty_sub'});assert page.evaluate('qaPicker.analyses')==3;enabled('btnProSelectFitsFolder')
   # Cancel calibration file, switch Dark/Flat, reject, then successful choice.
   for kind in ['Dark','Flat']:
    bid='btnProPick'+kind;other='btnProPick'+('Flat' if kind=='Dark' else 'Dark');state_key=kind.lower()+'Path'
    old=page.evaluate('window.AstroLabProFits._getState()')[state_key]
    for v in [{'ok':False,'cancelled':True},'reject',None]:
     n=start(bid,'calibration');duplicate(other,n);duplicate('btnProSelectFitsFolder',n);finish(v);enabled(bid)
     assert page.evaluate('window.AstroLabProFits._getState()')[state_key]==old
    start(bid,'calibration');finish({'ok':True,'path':'fixture/'+kind+'.fit'});assert page.evaluate('window.AstroLabProFits._getState()')[state_key]=='fixture/'+kind+'.fit'
   # CSV native source and Wi-Fi chooser, cancel/error/retry preserves dataset.
   go_mode('btnModeExportAavso');before=state()
   for v in [{'ok':False,'cancelled':True},'reject',None,{'ok':False,'errorCode':'CSV_FOLDER_READ'}]:
    n=start('btnSelectPerFrameFolder','csv');duplicate('btnSelectPerFrameFolder',n);finish(v);enabled('btnSelectPerFrameFolder');assert state()==before
   page.wait_for_function("document.getElementById('uxSeestarWifiCsv').dataset.state==='available'",timeout=6000);start('uxSeestarWifiCsv','csv');finish({'ok':False,'cancelled':True});page.wait_for_function("document.getElementById('uxSeestarWifiCsv').dataset.state==='error'");assert state()==before
   fixture={'ok':True,'files':[{'name':f'frame_{j}.csv','text':csv_fixture(j)} for j in range(3)]}
   stage(page,0);page.locator('#starid').fill('W UMa');stage(page,2);start('btnEmptyStateSelectCsv','csv');page.wait_for_function('window.AstroLabUXSession.currentStep===1');finish(fixture);close_warnings(page);assert state()['source']=='seestar_per_frame'
   # Read/copy is combined with the native folder choice; other wizard
   # sections must not abort accepted files for the unchanged observation.
   stage(page,1);start('btnSelectPerFrameFolder','csv');stage(page,0);finish(fixture);close_warnings(page);assert state()['source']=='seestar_per_frame'
   stage(page,1);start('btnSelectPerFrameFolder','csv');stage(page,0);page.locator('#starid').fill('SZ Lyn');changed=state();finish(fixture);assert state()==changed
   # Diagnostic chooser can be reached from Settings and does not change dir
   # or source on cancel. Actual repeated clicks after exceptions.
   route(page,'settings');show_settings_control(page,'btnChooseDiagLogDir');before=page.locator('#diagLogExportDirLabel').inner_text()
   for v in [{'ok':True,'cancelled':True,'exportDir':'fixture/logs'},'reject',None]:
    n=start('btnChooseDiagLogDir','diagnostic');duplicate('btnChooseDiagLogDir',n);finish(v);enabled('btnChooseDiagLogDir')
    assert page.locator('#diagLogExportDirLabel').inner_text()==before
   start('btnChooseDiagLogDir','diagnostic');finish({'ok':True,'cancelled':False,'exportDir':'fixture/new-logs'});assert 'fixture/new-logs' in page.locator('#diagLogExportDirLabel').inner_text()
   assert not errors,errors;print('HOTFIX_PICKER_UI_PASS',lang,'calls',page.evaluate('qaPicker.calls.length'),flush=True);ctx.close()
  browser.close()
if __name__=='__main__':main()
