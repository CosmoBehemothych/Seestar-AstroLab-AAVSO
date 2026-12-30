#!/usr/bin/env python3
"""Real session route: safe current-session reset in step one, CSV/FITS and 8 locales.
Synthetic files/native replies, no external requests and no actual export.
"""
import argparse,json,os,pathlib
from playwright.sync_api import sync_playwright
from capture_a9_guide_screens import startup,click,visible,route,stage,open_control,close_warnings,csv_fixture
ROOT=pathlib.Path(__file__).resolve().parents[1]
LANGS=("ru","en","es","de","fr","zh","cs","ber")
PORTABLE_FIXTURES=r"""files=>{
    const canvas=document.createElement('canvas');canvas.width=128;canvas.height=192;
    const c=canvas.getContext('2d');c.fillStyle='#111';c.fillRect(0,0,128,192);c.fillStyle='#fff';c.fillRect(64,96,3,3);
    const frames=[0,1].map(i=>({filename:'qa'+i+'.fit',index:i,date_obs:'2026-12-30T00:00:00Z',jd_mid:2461360.492931609+i/1440,mag:8.65,merr:.06,snr:40,filter:'TG',mtype:'STD',preview_jpeg:canvas.toDataURL(),frame_shape:[192,128],r_ap_px:4,peak_adu:45000,rejected:false,target_saturated:true,saturated_refs_rejected:7,aavso_eligible:false,export_reasons:['SAT_TARGET'],overlay_stars:[],detected_stars:[],registration:{matrix:[1,0,0,1,0,0]}}));
    window.qaReset={oldClicks:0,csv:0,fits:0,exports:0};
    document.addEventListener('click',e=>{const id=e.target.closest('button')?.id;if(id==='btnClearAll')qaReset.oldClicks++;if(['btnConvert','btnProDirectConvertAavso','btnProSendToLabAndAavso','btnOpenAavsoCard'].includes(id))qaReset.exports++;},true);
    window.pywebview={api:{...window.pywebview?.api,
      save_store_item:async()=>true,
      backend_choose_csv_folder:async()=>{qaReset.csv++;return {ok:true,files}},
      backend_choose_fits_folder:async()=>({ok:true,folder:'QA-folder'}),
      backend_analyze_fits_folder:async()=>{qaReset.fits++;return {ok:true,meta:{object:'W UMa'},frames_read:2,frames_measured:2,frames_accepted:2,frames_processed:2,exportable_count:0,aavso_eligible:false,rejection_summary:{SAT_TARGET:2},avg_sat_refs_rejected:7,frames,csv_text:'',bin_minutes:0}},
      backend_seestar_transfer_status:async()=>({active:false}),
      backend_convert_csv:async()=>{qaReset.exports++;return {ok:false}}
    }};
    window.applyAstroLabJournalDb({version:'1.1.1 beta',sessions:[{id:'qa-history',convertedAt:'2026-12-01T00:00:00Z',star:'SZ Lyn',obscode:'DEMO',scopeModel:'S50',fileName:'qa.csv',pointsCount:1,newUniquePoints:1,submissionStatus:'pending'}],points:[{star:'SZ Lyn',jd:2461370.1,mag:8.3,merr:.03,band:'TG',obscode:'DEMO',sessionId:'qa-history'}]});
}"""
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=pathlib.Path,default=ROOT);ap.add_argument('--screenshots',type=pathlib.Path);a=ap.parse_args()
 opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage','--mute-audio']}
 if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
 errors=[];labels=[];questions=[]
 with sync_playwright() as pw:
  b=pw.chromium.launch(**opts)
  for lang in LANGS:
   ctx=b.new_context(viewport={'width':1500,'height':1000},locale=lang,reduced_motion='reduce',offline=True,service_workers='block')
   ctx.add_init_script('(()=>{try{for(const k of ["lang","seestar_lang","seestar_user_lang"])localStorage.setItem(k,'+json.dumps(lang)+');localStorage.setItem("seestar_donate_launch_count","1")}catch(e){}})()')
   p=ctx.new_page();p.set_default_timeout(12000);p.on('pageerror',lambda e:errors.append(str(e)))
   p.goto((a.root.resolve()/'Source_and_Build/pwa_mobile_and_electron/index.html').as_uri()+'?lang='+lang,wait_until='domcontentloaded');startup(p,True,lang);route(p,'session');stage(p,0)
   button=p.locator('#uxSessionClear');assert button.is_visible(),lang
   labels.append(button.inner_text());assert labels[-1].startswith('🗑 '),lang
   assert button.evaluate("e=>e.parentElement.id==='uxSessionTools' && getComputedStyle(e).borderColor==='rgb(184, 84, 96)'")
   assert button.evaluate("e=>Math.abs(e.parentElement.getBoundingClientRect().right-e.getBoundingClientRect().right)<3"),lang
   stage(p,1);assert not button.is_visible();stage(p,4);assert not button.is_visible();stage(p,0)
   p.evaluate(PORTABLE_FIXTURES,[{'name':f'demo_{i}.csv','text':csv_fixture(i)} for i in range(3)])
   def set_target():
    open_control(p,'starid').fill('W UMa')
    if visible(p,'obscode'):p.locator('#obscode').fill('DEMO')
    else:p.evaluate("document.getElementById('obscode').value='DEMO'")
   def snapshot():
    return p.evaluate("""()=>({star:document.getElementById('starid').value,observer:document.getElementById('obscode').value,history:JSON.stringify(window.getAstroLabLocalConvertedHistory()),scope:safeGetStorage('seestar_scope_model','S50'),theme:safeGetStorage('seestar_color_theme_v6','dark'),data:window.getAstroLabScientificDatasetState(),fitsResult:window.AstroLabProFits._getState().result?.frames?.length||0,folder:window.AstroLabProFits._getState().folderPath,oldClicks:qaReset.oldClicks,exports:qaReset.exports})""")
   def cancel():
    before=snapshot()
    def dlg(d):
     assert d.type=='confirm';questions.append(d.message);d.dismiss()
    p.once('dialog',dlg);button.click();p.wait_for_timeout(100)
    assert snapshot()==before,(lang,'cancel',before,snapshot())
    assert p.evaluate('AstroLabUXSession.currentStep')==0
   def accept(expected):
    before=snapshot()
    p.once('dialog',lambda d:d.accept());button.click()
    p.wait_for_function("document.getElementById('starid').value==='' && AstroLabUXSession.currentStep===0 && window.getAstroLabScientificDatasetState().source==='unknown'")
    after=snapshot()
    assert after['observer']==before['observer']=='DEMO',(lang,before,after)
    assert all(after[k]==before[k] for k in ['history','scope','theme']), (lang,before,after)
    assert after['oldClicks']==before['oldClicks']+1==expected and after['exports']==before['exports']==0,(lang,after)
    assert after['fitsResult']==0 and not after['folder'],after
   # Every locale has a real, cancelable confirmation.
   set_target();cancel()
   if lang=='ru':
    # A real per-frame chooser routes the synthetic CSV through the app importer.
    click(p,'btnModeExportAavso');stage(p,1);click(p,'btnSelectPerFrameFolder')
    p.wait_for_function("qaReset.csv===1 && window.getAstroLabScientificDatasetState().source==='seestar_per_frame'",timeout=20000)
    close_warnings(p);stage(p,0);set_target();cancel()
    if a.screenshots:
     a.screenshots.mkdir(parents=True,exist_ok=True);p.screenshot(path=str(a.screenshots/'session-clear-target-ru.png'),animations='disabled')
    stage(p,4);assert visible(p,'btnClearAll');stage(p,0);accept(1);print('SESSION_CLEAR_CSV_PASS',flush=True)
    # FITS native picker with deterministic, non-exportable synthetic reply.
    set_target();click(p,'btnModeProFits');stage(p,1);click(p,'btnProSelectFitsFolder')
    p.wait_for_function("qaReset.fits===1 && window.AstroLabProFits._getState().result?.frames?.length===2",timeout=20000)
    close_warnings(p);stage(p,0);set_target();cancel();accept(2);print('SESSION_CLEAR_FITS_PASS',flush=True)
    p.set_viewport_size({'width':390,'height':844});p.wait_for_timeout(150)
    assert button.is_visible() and button.evaluate('e=>e.getBoundingClientRect().right<=window.innerWidth+1'),lang
    if a.screenshots:p.screenshot(path=str(a.screenshots/'session-clear-mobile-ru.png'),animations='disabled')
   ctx.close()
  b.close()
 assert len(set(labels))==len(LANGS) and len(set(questions))==len(LANGS),(labels,questions)
 assert not errors,errors
 print('UX_SESSION_CLEAR_PASS: 8 locales, prototype layout, step-one only, original reset exactly once, CSV/FITS cancellation and reset, observer/profile/history intact, no export')
if __name__=='__main__':main()
