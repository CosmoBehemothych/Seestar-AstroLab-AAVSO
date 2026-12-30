#!/usr/bin/env python3
"""Actual Chromium, original native chooser/analyzer RPC mocked; no external requests."""
from pathlib import Path
import os,json
from playwright.sync_api import sync_playwright
from capture_a9_guide_screens import startup,route,stage,click,csv_fixture,close_warnings
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ['QA_SCREENSHOTS']) if os.getenv('QA_SCREENSHOTS') else None
if OUT:OUT.mkdir(parents=True,exist_ok=True)
LANGS=('ru','en','es','de','fr','zh','cs','ber')
def main():
 with sync_playwright() as pw:
  opts=dict(headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
  if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
  b=pw.chromium.launch(**opts)
  errors=[]
  for lang in LANGS:
   c=b.new_context(viewport={'width':1366,'height':768},locale=lang,reduced_motion='reduce',offline=True,service_workers='block')
   c.add_init_script('''(()=>{window.qa={pick:'cancel',calls:[],files:[]};window.pywebview={api:{save_store_item:async()=>true,backend_choose_csv_folder:async()=>({ok:true,files:qa.files}),backend_choose_fits_folder:async(...a)=>{qa.calls.push(['choose',...a]);if(qa.pick==='cancel')return {cancelled:true};if(qa.pick==='error')return {ok:false,error:'fixture chooser error'};return {ok:true,folder:'QA-folder'}},backend_analyze_fits_folder:async p=>{qa.calls.push(['analyze',p]);const c=document.createElement('canvas');c.width=128;c.height=192;const frames=[7,8].map((n,i)=>({filename:'qa'+i+'.fit',index:i,date_obs:'2026-12-30T00:00:00Z',jd_mid:2461360.492931609+i/1440,mag:8.65,merr:.06,snr:40,filter:'TG',mtype:'STD',preview_jpeg:c.toDataURL(),frame_shape:[192,128],r_ap_px:4,peak_adu:45000,rejected:false,target_saturated:true,saturated_refs_rejected:n,aavso_eligible:false,export_reasons:['SAT_TARGET'],overlay_stars:[],detected_stars:[],registration:{matrix:[1,0,0,1,0,0]}}));return {ok:true,meta:{object:'W UMa'},frames_read:2,frames_measured:2,frames_accepted:2,frames_processed:2,exportable_count:0,aavso_eligible:false,rejection_summary:{SAT_TARGET:2},avg_sat_refs_rejected:7.5,frames,csv_text:'',bin_minutes:0}}}}})()''')
   p=c.new_page();p.on('pageerror',lambda e:errors.append([lang,str(e)]));p.set_default_timeout(12000)
   p.goto((ROOT/'Source_and_Build/pwa_mobile_and_electron/index.html').as_uri()+'?lang='+lang,wait_until='domcontentloaded');startup(p,True,lang);route(p,'session');stage(p,0)
   p.locator('#starid').fill('W UMa');p.locator('#obscode').fill('TEST');click(p,'btnModeExportAavso');stage(p,1)
   btn=p.locator('#uxSessionChooseFitsFolder');assert btn.is_visible() and p.locator('#btnSelectPerFrameFolder').is_visible()
   for width in ([1920,1366,390] if lang=='ru' else [1366,390]):
    p.set_viewport_size({'width':width,'height':900})
    assert btn.evaluate('(e)=>{const r=e.getBoundingClientRect();return r.width>0&&r.left>=0&&r.right<=innerWidth+2}')
    if OUT and lang=='ru':p.screenshot(path=str(OUT/f'source-{width}.png'),animations='disabled')
   p.set_viewport_size({'width':1366,'height':768})
   source=lambda:p.evaluate('window.getAstroLabScientificDatasetState()')
   mode=lambda:p.evaluate('document.querySelector("#astrolabModeSwitch [aria-selected=true]").id')
   cur=lambda:p.evaluate('window.AstroLabUXShell.currentRoute')
   calls=lambda:p.evaluate('qa.calls.length')
   # Actual browser/PWA without native bridge, even with no toast permission.
   p.evaluate("window.qaNativeBridge=window.pywebview;delete window.pywebview")
   before=source();old=calls();click(p,'uxSessionChooseFitsFolder')
   notice=p.locator('#uxSessionFitsDesktopNotice')
   assert notice.is_visible() and notice.get_attribute('role')=='status' and notice.inner_text().strip() and 'AstroLab' in notice.inner_text()
   assert source()==before and calls()==old and mode()=='btnModeExportAavso' and cur()=='session'
   p.evaluate("window.pywebview=window.qaNativeBridge")
   before=source();click(p,'uxSessionChooseFitsFolder');p.wait_for_function('qa.calls.length===1 && !document.querySelector("#uxSessionChooseFitsFolder").disabled')
   assert source()==before and mode()=='btnModeExportAavso' and cur()=='session' and not notice.is_visible()
   p.evaluate("AstroLabOperationProgress.begin('fits','W UMa','processing')");click(p,'uxNav-fits');assert cur()=='session' and mode()=='btnModeExportAavso';p.evaluate("AstroLabOperationProgress.clear('fits')")
   route(p,'fits');assert p.locator('#btnProSelectFitsFolder').is_visible() and p.locator('#uxFitsActivate').count()==0 and mode()=='btnModeProFits'
   route(p,'session');stage(p,0);click(p,'btnModeExportAavso');stage(p,1)
   p.evaluate('files=>qa.files=files',[{'name':f'frame_{i}.csv','text':csv_fixture(i)} for i in range(3)])
   click(p,'btnSelectPerFrameFolder');p.wait_for_function('window.getAstroLabScientificDatasetState().source==="seestar_per_frame"');close_warnings(p);stage(p,1)
   before=source();old=calls();messages=[]
   p.evaluate("window.qaNativeBridge=window.pywebview;delete window.pywebview")
   click(p,'uxSessionChooseFitsFolder')
   assert notice.is_visible() and source()==before and calls()==old
   p.evaluate("window.pywebview=window.qaNativeBridge")
   p.once('dialog',lambda d:(messages.append(d.message),d.dismiss()));click(p,'uxSessionChooseFitsFolder')
   assert messages and calls()==old and source()==before and cur()=='session'
   p.once('dialog',lambda d:d.accept());click(p,'uxSessionChooseFitsFolder');p.wait_for_function(f'qa.calls.length==={old+1} && !document.querySelector("#uxSessionChooseFitsFolder").disabled')
   assert source()==before and mode()=='btnModeExportAavso'
   p.evaluate("qa.pick='error'");p.once('dialog',lambda d:d.accept());click(p,'uxSessionChooseFitsFolder');p.wait_for_function(f'qa.calls.length==={old+2} && !document.querySelector("#uxSessionChooseFitsFolder").disabled')
   assert source()==before and mode()=='btnModeExportAavso'
   p.once('dialog',lambda d:d.dismiss());click(p,'uxNav-fits');assert cur()=='session' and source()==before
   p.once('dialog',lambda d:d.accept());click(p,'uxNav-fits');p.wait_for_function("window.AstroLabUXShell.currentRoute==='fits'")
   assert source()==before and mode()=='btnModeProFits' and p.locator('#btnProSelectFitsFolder').is_visible()
   if OUT and lang=='ru':p.screenshot(path=str(OUT/'fits-active.png'),animations='disabled')
   route(p,'session');stage(p,0);click(p,'btnModeLabOnly');stage(p,1);assert p.locator('#btnSelectCsvFile').is_visible() and btn.is_visible() and mode()=='btnModeLabOnly'
   p.once('dialog',lambda d:d.dismiss());click(p,'uxSessionChooseFitsFolder');assert mode()=='btnModeLabOnly' and source()==before
   p.evaluate("qa.pick='ok'");p.once('dialog',lambda d:d.accept());click(p,'uxSessionChooseFitsFolder');p.wait_for_function("window.AstroLabUXShell.currentRoute==='fits'&&window.AstroLabProFits._getState().result?.frames?.length===2")
   assert source()['source']=='fits_pro' and mode()=='btnModeProFits' and p.locator('#starid').input_value()=='W UMa'
   assert p.locator('#btnProDirectConvertAavso').is_disabled() and p.locator('#btnConvert').is_disabled()
   assert p.evaluate("qa.calls.filter(c=>c[0]==='analyze').length")==1
   # Start an empty session again through original state resets, then accept the
   # direct FITS chooser without any confirmation or preceding sidebar action.
   p.evaluate("window.AstroLabProFits.clearObservation();window.clearAstroLabScientificDataset();window.refreshScientificExportGate()")
   route(p,'session');stage(p,0);click(p,'btnModeExportAavso');stage(p,1)
   click(p,'uxSessionChooseFitsFolder');p.wait_for_function("window.AstroLabUXShell.currentRoute==='fits'&&qa.calls.filter(c=>c[0]==='analyze').length===2")
   assert p.locator('#starid').input_value()=='W UMa'
   print('PRO_AUTO_ROUTE_PASS',lang,flush=True);c.close()
  b.close()
  assert not errors,errors
  print('PRO_AUTO_ROUTE_ALL_PASS 8 locales; direct source chooser, loaded confirmation/cancel/error, mode and source retention, action and gates')
if __name__=='__main__':main()
