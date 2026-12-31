#!/usr/bin/env python3
"""Independent real DOM user-route acceptance, synthetic bridge transport only.
No scientific upload/export, no external traffic, no real OS modal in this test.
Native matrix and Windows physical Cancel/X/Escape smoke complement this test.
"""
import argparse, os, pathlib, random, json, traceback
from playwright.sync_api import sync_playwright
from capture_a9_guide_screens import startup,close_warnings,csv_fixture
ROOT=pathlib.Path(__file__).resolve().parents[1]
LANGS=("en","ru","es","de","fr","zh","cs","ber")
FITS="btnProSelectFitsFolder"; CSV="btnSelectPerFrameFolder"; EXTRA="uxSessionChooseFitsFolder"; LAB="btnSelectCsvFile"
MODE={"csv":"btnModeExportAavso","fits":"btnModeProFits","lab":"btnModeLabOnly"}
SEQUENCES=((2,4,0,3,1),(4,1,3,0,2),(3,2,1,4,0),(1,0,4,2,3))
RAW=[{"name":f"qa{i:02}.csv","text":csv_fixture(i)} for i in range(5)]
def run(browser, root, lang,width, full):
    ctx=browser.new_context(viewport={"width":width,"height":920 if width>=1300 else 680},locale=lang,reduced_motion="reduce")
    ctx.route("https://**/*",lambda r:r.abort());ctx.route("http://**/*",lambda r:r.abort())
    ctx.add_init_script('try{localStorage.setItem("seestar_donate_launch_count","1")}catch(e){}')
    p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
    checks=0;failures=[];accept_confirm=[True]
    p.on('dialog',lambda d:d.accept() if accept_confirm[0] and d.type=='confirm' else d.dismiss())
    def check(v,label):
        nonlocal checks
        if not v:failures.append(label);print("FAIL",lang,width,label,flush=True)
        else:checks+=1
    def loc(i):return p.locator('#'+i)
    def vis(i):return loc(i).count()==1 and loc(i).is_visible() and loc(i).evaluate("e=>!e.closest('[inert]')&&getComputedStyle(e).visibility!=='hidden'")
    def click(i):
        loc(i).click(timeout=5000)
    def route(r):
        if p.evaluate("window.AstroLabUXShell.currentRoute")!=r:click("uxNav-"+r)
        p.wait_for_function("r=>window.AstroLabUXShell.currentRoute===r",arg=r)
    def step(i):
        route('session')
        if p.evaluate("window.AstroLabUXSession.currentStep")!=i:click("uxStep-"+str(i))
        p.wait_for_function("i=>window.AstroLabUXSession.currentStep===i&&window.AstroLabUXShell.currentRoute==='session'&&document.getElementById('appShell').dataset.uxswStep===String(i)",arg=i)
        check(loc("uxStep-"+str(i)).get_attribute("aria-current")=="step",f"step {i+1} selected")
    def select(m):
        step(0)
        if loc(MODE[m]).get_attribute("aria-selected")!="true":click(MODE[m])
        p.wait_for_function("id=>document.getElementById(id).getAttribute('aria-selected')==='true'",arg=MODE[m])
    def source_state():
        return p.evaluate("window.getAstroLabScientificDatasetState()")
    def state():
        return p.evaluate("""()=>({source:getAstroLabScientificDatasetState(),star:document.getElementById('starid').value,
            text:String(window._exposedCurrentCsvText||""),fitsFolder:window.AstroLabProFits._getState().folderPath,
            fitsRows:window.AstroLabProFits._getState().result?.frames_read||0,
            convert:document.getElementById('btnConvert').disabled})""")
    def guard_idle():
        p.wait_for_function("!window.AstroLabFolderActivity.active()&&!window.AstroLabProFits.isChoosing()")
        check(not loc("uxOperationProgress").locator("[data-operation=folder]").count(),"folder activity row clears")
    def click_source(mode):
        step(1);click(CSV if mode=="csv" else FITS)
    def native_count(mode):
        return p.evaluate("m=>qa.calls.filter(c=>c===m).length",mode)
    def start_picker(mode):
        p.evaluate("m=>qa.start(m)",mode)
        click_source(mode)
        p.wait_for_function("window.AstroLabFolderActivity.active()")
        check(loc(CSV).is_disabled() and loc(FITS).is_disabled(),f"{mode} native buttons locked while pending")
    def settle(mode,result):
        p.evaluate("a=>qa.finish(a[0],a[1])",[mode,result])
        guard_idle()
    def seq(seq_id,expect,mode):
        for i in SEQUENCES[seq_id]:
            step(i)
            got=state()
            # Source/provenance and explicitly typed target are invariant on pure tab jumps.
            for k in ('source','star','text','fitsFolder','fitsRows'):
                check(got[k]==expect[k],f"{mode} sequence {seq_id} step {i+1} preserved {k}")
            check(got['convert'],f"{mode} sequence {seq_id} step {i+1} no unverified scientific export")
            if i==1:
                if mode=="csv":
                    check(vis(CSV) and not vis(FITS) and not vis(EXTRA),f"CSV has only CSV selector / no obsolete cross-mode FITS")
                elif mode=="fits":
                    check(vis(FITS) and not vis(CSV) and not vis(EXTRA),"FITS has only FITS selector")
                elif mode=="lab":
                    check(vis(LAB) and not vis(FITS) and not vis(EXTRA),"Lab retains summary CSV without FITS selector")
    try:
        index=root/'Source_and_Build/pwa_mobile_and_electron/index.html'
        p.goto(index.as_uri()+'?lang='+lang,wait_until='domcontentloaded');startup(p,True,lang)
        p.evaluate("""files=>{
            const deferred=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject}};
            const qa=window.qa={calls:[],files,pending:{},start:m=>qa.pending[m]=deferred(),
              finish:(m,result)=>{const a=qa.pending[m];delete qa.pending[m];a.resolve(result)},
              fail:m=>{const a=qa.pending[m];delete qa.pending[m];a.reject(new Error('synthetic native exception'))}};
            const c=document.createElement('canvas');c.width=128;c.height=128;
            const x=c.getContext('2d');x.fillStyle='#111';x.fillRect(0,0,128,128);x.fillStyle='#fff';x.fillRect(64,64,3,3);
            qa.syntheticFits={ok:true,meta:{object:'W UMa'},frames_read:3,frames_processed:3,frames_measured:0,frames_accepted:0,exportable_count:0,aavso_eligible:false,rejection_summary:{NO_TARGET_FLUX:3},frames:Array.from({length:3},(_,i)=>({index:i,filename:'qa_'+i+'.fit',jd_mid:2461360.493+i*.01,mag:null,merr:null,filter:'TG',preview_jpeg:c.toDataURL(),registration_reference:'qa_0.fit',frame_shape:[128,128],r_ap_px:4,peak_adu:3000,rejected:true,overlay_stars:[],detected_stars:[],registration:{matrix:[1,0,0,1,0,0]}})),csv_text:'',bin_minutes:0};
            const pick=m=>{qa.calls.push(m);return qa.pending[m]?.promise||Promise.resolve({cancelled:true})};
            window.pywebview={api:{...window.pywebview?.api,backend_choose_csv_folder:()=>pick('csv'),backend_choose_fits_folder:()=>pick('fits'),backend_analyze_fits_folder:()=>pick('analysis'),backend_choose_calibration_path:()=>pick('calibration'),backend_choose_diagnostic_log_dir:()=>pick('diagnostic'),backend_fits_progress_status:async()=>({active:false}),
                  backend_get_seestar_ip:async()=>({ok:true,configured:false,ip:''}),backend_save_seestar_ip:async()=>({ok:true}),backend_check_seestar_availability:async()=>({available:false}),save_store_item:async()=>true,
                  backend_convert_csv:async()=>{qa.calls.push('export');return {ok:false}},backend_save_scientific_csv:async()=>{qa.calls.push('save');return {cancelled:true}},backend_open_webobs:async()=>{qa.calls.push('webobs');return {ok:false}}}};
            window.dispatchEvent(new Event('pywebviewready'));
        }""",RAW)
        if full:
            # User's exact requested order (3→5→1→4→2) plus permutations,
            # while initially blank and for every source mode.
            for m in ('csv','fits','lab'):
                select(m);initial=state()
                check(initial['source']['source']=='unknown' and initial['convert'] and initial['fitsRows']==0,'initial source is unknown/blocked')
                seq(0,initial,m);seq(1,initial,m)
        else:
            for m in ('csv','fits','lab'):
                select(m);seq(0,state(),m)
        if not full:return checks,failures
        select('csv');loc('starid').fill('W UMa');initial=state()
        n=native_count('csv');start_picker('csv')
        # Rapid/keyboard repeat: native dialog count cannot increase.
        p.evaluate("document.getElementById('btnSelectPerFrameFolder').dispatchEvent(new MouseEvent('click'))")
        check(native_count('csv')==n+1,'CSV retry while pending cannot open second picker')
        seq(0,initial,'csv')
        # Leaving entire observation shell and returning does not discard values.
        route('settings');route('session');step(1)
        settle('csv',{'cancelled':True})
        check(not loc(CSV).is_disabled(),'CSV cancellation re-enables button')
        check(state()==initial,'CSV cancel after arbitrary route jumps retains previous state')
        # Repeat valid local selection then exercise jumps on loaded data.
        start_picker('csv');settle('csv',{'ok':True,'files':RAW})
        p.wait_for_function("getAstroLabScientificDatasetState().source==='seestar_per_frame'")
        close_warnings(p);loaded=state()
        check(loaded['source']['csvReview']['read']==len(RAW),'CSV loaded 5 exact source frames')
        check(loaded['convert'],'CSV loaded but catalog unverified -> no export')
        seq(0,loaded,'csv');seq(1,loaded,'csv');seq(2,loaded,'csv')
        # On loaded CSV, rejected native choice must preserve loaded data
        start_picker('csv');p.evaluate("qa.fail('csv')");guard_idle();check(state()==loaded,'CSV exception retains current results')
        start_picker('csv');settle('csv',{'cancelled':True});check(state()==loaded,'CSV retry cancellation retains results')
        # The approved alternative standalone FITS entry preserves current source
        # on declining transfer confirmation.
        step(0)
        accept_confirm[0]=False;click('uxNav-fits');accept_confirm[0]=True
        check(p.evaluate("window.AstroLabUXShell.currentRoute")== 'session','standalone FITS cancel keeps current route')
        check(state()==loaded,'standalone FITS cancel keeps existing data')
        select('fits');fit_prior=state()
        n=native_count('fits');start_picker('fits')
        p.evaluate("document.getElementById('btnProSelectFitsFolder').dispatchEvent(new MouseEvent('click'))")
        check(native_count('fits')==n+1,'FITS rapid repeat blocked')
        seq(0,fit_prior,'fits');route('lab');route('session');step(1)
        settle('fits',{'cancelled':True})
        check(not loc(FITS).is_disabled(),'FITS cancellation re-enables button')
        check(state()==fit_prior,'FITS cancel while switching steps and routes preserved loaded CSV')
        # Stale chooser completion after switching mode must not replace CSV or analyze.
        start_picker('fits');select('csv');n=native_count('analysis')
        settle('fits',{'ok':True,'folder':'stale-fit-fixture'})
        check(native_count('analysis')==n,'stale FITS selection after mode switch never measured')
        check(state()==loaded,'stale FITS selection leaves prior CSV intact')
        # Return to FITS and accept a fresh fixture. Delayed synthetic result during
        # arbitrary step jumps is permitted only for same context, counts stay exact.
        select('fits');fit_prior=state();p.evaluate("qa.start('analysis')")
        start_picker('fits');p.evaluate("qa.finish('fits',{ok:true,folder:'selected-fits-fixture'})")
        p.wait_for_function("qa.calls.filter(x=>x==='analysis').length>0")
        for i in SEQUENCES[2]:
            step(i)
            check(loc('starid').input_value()=='W UMa','target retained while analyzing FITS')
            check(loc('btnConvert').is_disabled(),'no export while FITS analyzing')
        p.evaluate("qa.finish('analysis',qa.syntheticFits)");guard_idle()
        p.wait_for_function("window.AstroLabProFits._getState().result?.frames_read===3")
        close_warnings(p);fit_loaded=state()
        check(fit_loaded['fitsRows']==3 and fit_loaded['convert'],'exact 3 unreadable synthetic FITS frames, export blocked')
        seq(0,fit_loaded,'fits');seq(3,fit_loaded,'fits')
        # Cancel and native exception while result is retained; button usable again.
        start_picker('fits');settle('fits',{'cancelled':True});check(state()==fit_loaded,'FITS loaded result preserved on cancellation')
        start_picker('fits');p.evaluate("qa.fail('fits')");guard_idle();check(state()==fit_loaded,'FITS loaded result preserved on native exception')
        check(p.evaluate("qa.calls.every(x=>!['export','save','webobs'].includes(x))"),'no science/export transport invoked')
        check(not errors,f'page errors: {errors!r}')
        return checks,failures
    except Exception as exc:
        failures.append(f'exception: {exc}');traceback.print_exc()
        return checks,failures
    finally:
        ctx.close()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=pathlib.Path,default=ROOT)
    parser.add_argument('--locales',nargs='+',choices=LANGS,default=list(LANGS))
    parser.add_argument('--widths',nargs='+',type=int,default=[1366,900])
    parser.add_argument('--full-all',action='store_true',help='run complete loaded/pending sequence in every locale/width instead of only EN+RU wide')
    args=parser.parse_args();all_fail=[]; passed=0
    with sync_playwright() as pw:
        opts=dict(headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--mute-audio'])
        if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts)
        for lang in args.locales:
            for w in args.widths:
                full=args.full_all or lang in ('en','ru') and w==1366
                count,failed=run(b,args.root.resolve(),lang,w,full);passed+=count;all_fail.extend([(lang,w,x) for x in failed])
                print('QA_WORKFLOW',lang,w,'FULL' if full else 'BLANK',count,len(failed),flush=True)
        b.close()
    print('QA_WORKFLOW_TOTAL',passed,len(all_fail))
    if all_fail:raise AssertionError(json.dumps(all_fail,ensure_ascii=False))
if __name__=='__main__':main()
