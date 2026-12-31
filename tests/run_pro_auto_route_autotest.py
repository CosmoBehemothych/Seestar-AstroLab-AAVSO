#!/usr/bin/env python3
"""Real observation UI: mode-exclusive source actions, arbitrary stage order, protected
source replacement and standalone FITS routes. Native picker/analyzer/Wi-Fi only
are mocked; no external requests or scientific export."""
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
   c.add_init_script('''(()=>{window.qa={pick:'cancel',calls:[],files:[]};window.pywebview={api:{save_store_item:async()=>true,backend_get_seestar_ip:async()=>({ok:true,configured:true,ip:'192.0.2.1'}),backend_save_seestar_ip:async()=>({ok:true}),backend_check_seestar_availability:async()=>({ok:true,available:true,token:'qa-wifi'}),backend_choose_csv_folder:async()=>({ok:true,files:qa.files}),backend_choose_fits_folder:async(...a)=>{qa.calls.push(['choose',...a]);if(qa.pick==='cancel')return {cancelled:true};if(qa.pick==='error')return {ok:false,error:'fixture chooser error'};return {ok:true,folder:'QA-folder'}},backend_analyze_fits_folder:async p=>{qa.calls.push(['analyze',p]);if(qa.analysisMode==='error')return {ok:false,error:'fixture empty-state analysis'};const c=document.createElement('canvas');c.width=128;c.height=192;const frames=[7,8].map((n,i)=>({filename:'qa'+i+'.fit',index:i,date_obs:'2026-12-30T00:00:00Z',jd_mid:2461360.492931609+i/1440,mag:8.65,merr:.06,snr:40,filter:'TG',mtype:'STD',preview_jpeg:c.toDataURL(),frame_shape:[192,128],r_ap_px:4,peak_adu:45000,rejected:false,target_saturated:true,saturated_refs_rejected:n,aavso_eligible:false,export_reasons:['SAT_TARGET'],overlay_stars:[],detected_stars:[],registration:{matrix:[1,0,0,1,0,0]}}));return {ok:true,meta:{object:'W UMa'},frames_read:2,frames_measured:2,frames_accepted:2,frames_processed:2,exportable_count:0,aavso_eligible:false,rejection_summary:{SAT_TARGET:2},avg_sat_refs_rejected:7.5,frames,csv_text:'',bin_minutes:0}}}}})()''')
   p=c.new_page();p.on('pageerror',lambda e:errors.append([lang,str(e)]));p.set_default_timeout(12000)
   p.goto((ROOT/'Source_and_Build/pwa_mobile_and_electron/index.html').as_uri()+'?lang='+lang,wait_until='domcontentloaded');startup(p,True,lang);route(p,'session');stage(p,0)
   p.locator('#starid').fill('W UMa');p.locator('#obscode').fill('TEST')
   source=lambda:p.evaluate('window.getAstroLabScientificDatasetState()')
   mode=lambda:p.evaluate('document.querySelector("#astrolabModeSwitch [aria-selected=true]").id')
   cur=lambda:p.evaluate('window.AstroLabUXShell.currentRoute')
   calls=lambda:p.evaluate('qa.calls.length')
   def actionable(id):
    n=p.locator('#'+id)
    return n.count()==1 and n.is_visible() and n.evaluate("e=>!e.closest('[inert]')")
   ids={'btnModeExportAavso':('btnSelectPerFrameFolder','uxSeestarWifiCsv'),
        'btnModeProFits':('btnProSelectFitsFolder','uxSeestarWifiFits'),
        'btnModeLabOnly':('btnSelectPerFrameFolder','uxSeestarWifiCsv','btnSelectCsvFile')}
   all_controls=set(sum((list(v) for v in ids.values()),[]))
   def assert_sources(selected,width):
    p.wait_for_function("()=>AstroLabUXSession.currentStep===1 && !document.getElementById('uxSessionChooseFitsFolder')")
    assert mode()==selected and cur()=='session'
    expect=set(ids[selected]);actual={i for i in all_controls if actionable(i)}
    assert actual==expect,(lang,selected,width,expect,actual)
    for id in expect:
     assert p.locator('#'+id).evaluate('(e)=>{const r=e.getBoundingClientRect();return r.width>0&&r.left>=-1&&r.right<=innerWidth+2}'),(lang,width,id)
    for id in all_controls-expect:
     # A parked or display:none control must not become the focus target.
     assert p.locator('#'+id).evaluate("e=>{e.focus();return document.activeElement!==e}"),(lang,selected,id)
    if OUT and lang=='ru':p.screenshot(path=str(OUT/f'source-{selected}-{width}.png'),animations='disabled')
   # Explicitly jump 3→5→1→4→2, including empty quality/export before selecting
   # any source. Revisit sources via rail, footer and keyboard in every mode.
   before=source()
   for selected in ids:
    stage(p,0);click(p,selected)
    for n in (2,4,0,3,1):
     stage(p,n);assert mode()==selected
     assert not source()['exportable'],(lang,selected,n,source())
     for exp in ('btnConvert','btnProDirectConvertAavso'):
      assert not actionable(exp) or p.locator('#'+exp).is_disabled(),(lang,selected,n,exp)
    for width in (1920,1366,390):
     p.set_viewport_size({'width':width,'height':900})
     assert_sources(selected,width)
    p.set_viewport_size({'width':1366,'height':768})
    click(p,'uxSessionPrevious');p.wait_for_function('AstroLabUXSession.currentStep===0')
    p.locator('#'+selected).focus();p.locator('#'+selected).press('Enter')
    p.locator('#uxSessionNext').focus();p.locator('#uxSessionNext').press('Enter');p.wait_for_function('AstroLabUXSession.currentStep===1')
    assert_sources(selected,1366)
    assert source()['source']==before['source'] and source()['generation']==before['generation']
   # The quality-empty source action delegates to the original native picker,
   # with an intended automatic jump to source step. Trusted clicks and nested
   # programmatic clicks do not have identical microtask timing. Both must reach
   # analysis after a valid picker response, not be falsely rejected as stale.
   if lang in ('ru','en'):
    stage(p,0);click(p,'btnModeProFits')
    p.evaluate("qa.pick='ok';qa.analysisMode='error'")
    for scripted in (False,True):
     stage(p,2);assert actionable('btnEmptyStateSelectCsv')
     old=calls()
     if scripted:p.evaluate("document.getElementById('btnEmptyStateSelectCsv').click()")
     else:click(p,'btnEmptyStateSelectCsv')
     p.wait_for_function("n=>qa.calls.length===n&&!AstroLabFolderActivity.active()",arg=old+2)
     assert cur()=='session' and p.evaluate('AstroLabUXSession.currentStep')==1
     assert p.evaluate('qa.calls.slice(-2).map(c=>c[0])')==['choose','analyze']
     assert not source()['exportable']
     p.evaluate("AstroLabProFits.clearObservation();clearAstroLabScientificDataset();refreshScientificExportGate()")
    p.evaluate("qa.calls=[];qa.pick='cancel';qa.analysisMode=null")
    print('EMPTY_STATE_SOURCE_ROUTE_PASS',lang,'trusted and nested click',flush=True)
   # Browser/PWA lacks a native FITS bridge. Preserve the explicit status at
   # the actual FITS button, without exposing a useless second source action.
   stage(p,0);click(p,'btnModeProFits');stage(p,1)
   btn=p.locator('#btnProSelectFitsFolder');notice=p.locator('#uxSessionFitsDesktopNotice')
   p.evaluate("window.qaNativeBridge=window.pywebview;delete window.pywebview")
   before=source();old=calls();click(p,'btnProSelectFitsFolder')
   assert notice.is_visible() and notice.get_attribute('role')=='status' and notice.inner_text().strip() and 'AstroLab' in notice.inner_text()
   assert source()==before and calls()==old and mode()=='btnModeProFits' and cur()=='session'
   stage(p,2);assert not actionable('uxSessionFitsDesktopNotice');stage(p,1)
   p.evaluate("window.pywebview=window.qaNativeBridge")
   click(p,'btnProSelectFitsFolder');p.wait_for_function('qa.calls.length===1 && !document.querySelector("#btnProSelectFitsFolder").disabled')
   assert source()==before and mode()=='btnModeProFits' and cur()=='session' and not notice.is_visible()
   # A busy scientific operation still blocks the alternate sidebar mode entry.
   stage(p,0);click(p,'btnModeExportAavso');stage(p,1)
   p.evaluate("AstroLabOperationProgress.begin('fits','W UMa','processing')");click(p,'uxNav-fits');assert cur()=='session' and mode()=='btnModeExportAavso';p.evaluate("AstroLabOperationProgress.clear('fits')")
   route(p,'fits');assert p.locator('#btnProSelectFitsFolder').is_visible() and p.locator('#uxFitsActivate').count()==0 and mode()=='btnModeProFits'
   route(p,'session');stage(p,0);click(p,'btnModeExportAavso');stage(p,1)
   p.evaluate('files=>qa.files=files',[{'name':f'frame_{i}.csv','text':csv_fixture(i)} for i in range(3)])
   click(p,'btnSelectPerFrameFolder');p.wait_for_function('window.getAstroLabScientificDatasetState().source==="seestar_per_frame"');close_warnings(p);stage(p,1)
   before=source();old=calls();messages=[]
   # Return to Step 1, explicitly select FITS, then try the native selector.
   # The current CSV record, target and generation survive all failed picks.
   stage(p,0);click(p,'btnModeProFits');stage(p,1)
   assert source()['source']==before['source'] and source()['generation']==before['generation']
   p.evaluate("window.qaNativeBridge=window.pywebview;delete window.pywebview")
   click(p,'btnProSelectFitsFolder')
   assert notice.is_visible() and source()==before and calls()==old
   p.evaluate("window.pywebview=window.qaNativeBridge")
   p.once('dialog',lambda d:(messages.append(d.message),d.dismiss()));click(p,'btnProSelectFitsFolder')
   assert messages and calls()==old and source()==before and cur()=='session'
   p.once('dialog',lambda d:d.accept());click(p,'btnProSelectFitsFolder');p.wait_for_function(f'qa.calls.length==={old+1} && !document.querySelector("#btnProSelectFitsFolder").disabled')
   assert source()==before and mode()=='btnModeProFits'
   p.evaluate("qa.pick='error'");p.once('dialog',lambda d:d.accept());click(p,'btnProSelectFitsFolder');p.wait_for_function(f'qa.calls.length==={old+2} && !document.querySelector("#btnProSelectFitsFolder").disabled')
   assert source()==before and mode()=='btnModeProFits'
   stage(p,0);click(p,'btnModeExportAavso');stage(p,1)
   p.once('dialog',lambda d:d.dismiss());click(p,'uxNav-fits');assert cur()=='session' and source()==before and mode()=='btnModeExportAavso'
   p.once('dialog',lambda d:d.accept());click(p,'uxNav-fits');p.wait_for_function("window.AstroLabUXShell.currentRoute==='fits'")
   assert source()==before and mode()=='btnModeProFits' and p.locator('#btnProSelectFitsFolder').is_visible()
   if OUT and lang=='ru':p.screenshot(path=str(OUT/'fits-active.png'),animations='disabled')
   route(p,'session');stage(p,0);click(p,'btnModeLabOnly');stage(p,1)
   assert_sources('btnModeLabOnly',1366)
   assert source()['source']==before['source'] and source()['generation']==before['generation']
   # Explicit Lab-to-FITS transition does not discard data until native choice
   # succeeds; remains in the five-step observation workflow rather than jumping.
   stage(p,0);click(p,'btnModeProFits');stage(p,1)
   p.evaluate("qa.pick='ok'");p.once('dialog',lambda d:d.accept());click(p,'btnProSelectFitsFolder');p.wait_for_function("window.AstroLabUXShell.currentRoute==='session'&&window.AstroLabProFits._getState().result?.frames?.length===2")
   assert source()['source']=='fits_pro' and mode()=='btnModeProFits' and p.locator('#starid').input_value()=='W UMa'
   assert p.locator('#btnProDirectConvertAavso').is_disabled() and p.locator('#btnConvert').is_disabled()
   assert p.evaluate("qa.calls.filter(c=>c[0]==='analyze').length")==1
   # A fresh explicit FITS choice has no replacement prompt and no hidden CSV
   # source control, yet reaches the same native analysis callback.
   p.evaluate("window.AstroLabProFits.clearObservation();window.clearAstroLabScientificDataset();window.refreshScientificExportGate()")
   stage(p,0);click(p,'btnModeProFits');stage(p,1)
   click(p,'btnProSelectFitsFolder');p.wait_for_function("window.AstroLabUXShell.currentRoute==='session'&&qa.calls.filter(c=>c[0]==='analyze').length===2")
   assert p.locator('#starid').input_value()=='W UMa'
   print('PRO_MODE_SOURCE_PASS',lang,'3 modes x 3 sizes, arbitrary stages, keyboard, native notice, cancel/error/accept, no export',flush=True);c.close()
  b.close()
  assert not errors,errors
  print('PRO_AUTO_ROUTE_ALL_PASS 8 locales; exclusive mode source controls, arbitrary stages, loaded confirmation/cancel/error, native route and gates')
if __name__=='__main__':main()
