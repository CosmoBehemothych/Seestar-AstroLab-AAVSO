#!/usr/bin/env python3
"""Actual empty-state shortcuts and same-target navigation during accepted source return."""
from pathlib import Path
import os,argparse
from playwright.sync_api import sync_playwright
from capture_a9_guide_screens import startup,route,stage,visible,csv_fixture,close_warnings
ROOT=Path(__file__).resolve().parents[1]
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=ROOT);args=ap.parse_args()
 opts=dict(headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--mute-audio'])
 if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
 failures=[];passed=0
 with sync_playwright() as pw:
  b=pw.chromium.launch(**opts)
  for lang in ('en','ru'):
   for mode in ('csv','fits'):
    for scenario in ('shortcut','step-jump','route-jump'):
     ctx=b.new_context(viewport={'width':1366,'height':900},reduced_motion='reduce')
     ctx.route('https://**/*',lambda r:r.abort());ctx.route('http://**/*',lambda r:r.abort())
     p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
     p.goto((args.root.resolve()/'Source_and_Build/pwa_mobile_and_electron/index.html').as_uri(),wait_until='domcontentloaded');startup(p,True,lang)
     route(p,'session');stage(p,0)
     p.locator('#btnModeProFits' if mode=='fits' else '#btnModeExportAavso').click();p.locator('#starid').fill('W UMa')
     files=[{'name':f'q{i}.csv','text':csv_fixture(i)} for i in range(3)]
     p.evaluate("""files=>{
        const deferred=()=>{let resolve;const promise=new Promise(a=>resolve=a);return{promise,resolve}};
        const q=window.shortcutQA={files,calls:[],pending:deferred()};
        const canvas=document.createElement('canvas');canvas.width=128;canvas.height=128;
        q.result={ok:true,meta:{object:'W UMa'},frames_read:1,frames_processed:1,frames_measured:0,frames_accepted:0,exportable_count:0,aavso_eligible:false,rejection_summary:{NO_TARGET_FLUX:1},frames:[{index:0,filename:'qa.fit',jd_mid:2461360.493,mag:null,merr:null,filter:'TG',preview_jpeg:canvas.toDataURL(),registration_reference:'qa.fit',frame_shape:[128,128],r_ap_px:4,peak_adu:3000,rejected:true,overlay_stars:[],detected_stars:[],registration:{matrix:[1,0,0,1,0,0]}}],csv_text:'',bin_minutes:0};
        const pick=m=>{q.calls.push(m);return q.pending.promise};
        window.pywebview={api:{...window.pywebview?.api,backend_choose_csv_folder:()=>pick('csv'),backend_choose_fits_folder:()=>pick('fits'),backend_analyze_fits_folder:async()=>{q.calls.push('analysis');return q.result},backend_fits_progress_status:async()=>({active:false}),save_store_item:async()=>true}};
     }""",files)
     try:
       if scenario=='shortcut':
        stage(p,2);assert visible(p,'btnEmptyStateSelectCsv'),(lang,mode,'empty-state action hidden')
        p.locator('#btnEmptyStateSelectCsv').click()
        p.wait_for_function("window.AstroLabUXSession.currentStep===1")
       else:
        stage(p,1);p.locator('#btnSelectPerFrameFolder' if mode=='csv' else '#btnProSelectFitsFolder').click()
       p.wait_for_function("m=>shortcutQA.calls.includes(m)",arg=mode)
       if scenario=='step-jump':stage(p,3)
       if scenario=='route-jump':route(p,'settings')
       p.evaluate("m=>shortcutQA.pending.resolve(m==='csv'?{ok:true,files:shortcutQA.files}:{ok:true,folder:'selected-fits-shortcut'})",mode)
       p.wait_for_function("!AstroLabFolderActivity.active()&&!AstroLabProFits.isChoosing()")
       if mode=='csv':
        p.wait_for_function("getAstroLabScientificDatasetState().source==='seestar_per_frame'",timeout=3500)
       else:
        p.wait_for_function("AstroLabProFits._getState().result?.frames_read===1",timeout=3500)
       assert p.locator('#btnConvert').is_disabled() and not errors,errors
       passed+=1;print('CHOOSER_PATH_PASS',lang,mode,scenario,flush=True)
     except Exception as exc:
       print('CHOOSER_PATH_FAIL',lang,mode,scenario,p.evaluate("({calls:shortcutQA.calls,source:getAstroLabScientificDatasetState(),step:window.AstroLabUXSession.currentStep,route:window.AstroLabUXShell.currentRoute,fits:AstroLabProFits._getState().result?.frames_read})"),str(exc),flush=True);failures.append((lang,mode,scenario,str(exc)))
     finally:ctx.close()
  b.close()
 print('CHOOSER_PATH_TOTAL',passed,len(failures),flush=True);assert not failures,failures
if __name__=='__main__':main()
