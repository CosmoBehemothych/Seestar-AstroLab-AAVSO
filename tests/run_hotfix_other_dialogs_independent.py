#!/usr/bin/env python3
"""Real app browser UI: dark/flat, diagnostic, summary CSV and verify file chooser.
Transport doubles reproduce pending, cancel, exception; no actual native OS popup,
real file inputs use isolated synthetic fixtures; no AAVSO upload or data export.
"""
import os,argparse,pathlib,tempfile
from playwright.sync_api import sync_playwright
from capture_a9_guide_screens import startup,visible,route,stage,open_control,close_warnings
ROOT=pathlib.Path(__file__).resolve().parents[1]
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--root',type=pathlib.Path,default=ROOT);args=ap.parse_args()
 opts=dict(headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--mute-audio'])
 if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
 failures=[];passed=0
 def check(v,l):
  nonlocal passed
  if not v:failures.append(l);print('FAIL',l,flush=True)
  else:passed+=1
 with tempfile.TemporaryDirectory() as t,sync_playwright() as pw:
  root=pathlib.Path(t)
  csv=root/'research.csv';csv.write_text('JD,Magnitude,Error\n2461300.1,10.4,.02\n')
  verified=root/'verified.csv';verified.write_text('#TYPE=EXTENDED\n#OBSCODE=TEST\n#DELIM=,\n#DATE=JD\n#OBSTYPE=CCD\nQA UMi,2461300.100000,10.4,0.02,TG,NO,STD,ENSEMBLE,na,na,na,na,na,na,na\n')
  b=pw.chromium.launch(**opts);ctx=b.new_context(viewport={'width':1500,'height':1000},reduced_motion='reduce')
  ctx.route('https://**/*',lambda r:r.abort());ctx.route('http://**/*',lambda r:r.abort())
  ctx.add_init_script("""(()=>{
    const deferred=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject}};
    const q=window.otherQa={calls:[],pending:{},dir:'QA-folder/initial',start:m=>q.pending[m]=deferred(),
      finish:(m,result)=>{const a=q.pending[m];delete q.pending[m];a.resolve(result)},fail:m=>{const a=q.pending[m];delete q.pending[m];a.reject(new Error('synthetic '+m+' dialog rejection'))}};
    const pick=m=>{q.calls.push(m);return q.pending[m]?.promise||Promise.resolve({cancelled:true})};
    window.pywebview={api:{backend_choose_calibration_path:kind=>pick(kind),backend_choose_diagnostic_log_dir:()=>pick('diag'),backend_get_diagnostic_logging_enabled:async()=>({ok:true,enabled:false,exportDir:q.dir}),backend_choose_fits_folder:()=>pick('fits'),backend_choose_csv_folder:()=>pick('csv'),backend_get_seestar_ip:async()=>({ok:true,configured:false,ip:''}),backend_save_seestar_ip:async()=>({ok:true}),backend_check_seestar_availability:async()=>({available:false}),save_store_item:async()=>true}};
  })()""")
  p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
  p.goto((args.root.resolve()/'Source_and_Build/pwa_mobile_and_electron/index.html').as_uri(),wait_until='domcontentloaded');startup(p,True,'en')
  def loc(id):return p.locator('#'+id)
  def click(id):open_control(p,id).click()
  def count(m):return p.evaluate("m=>otherQa.calls.filter(x=>x===m).length",m)
  def start(m,id):
   before=count(m);p.evaluate("m=>otherQa.start(m)",m);click(id)
   p.wait_for_function("a=>otherQa.calls.filter(x=>x===a[0]).length===a[1]",arg=[m,before+1])
  def resolve(m,v):
   p.evaluate("a=>otherQa.finish(a[0],a[1])",[m,v]);p.wait_for_timeout(120)
  def idle(id):check(loc(id).is_enabled(),id+' enabled after operation')
  route(p,'session');stage(p,0);click('btnModeProFits');stage(p,1)
  for m in ['dark','flat']:
   id='btnProPick'+m.title();status='lblPro'+m.title()+'Status';field=m+'Path'
   start(m,id);resolve(m,{'ok':True,'path':'QA/'+m+'.fit'})
   check('QA/'+m+'.fit'==p.evaluate("f=>window.AstroLabProFits._getState()[f]",field),m+' positive input')
   check(m+'.fit' in loc(status).inner_text(),m+' label positive')
   idle(id)
   before=p.evaluate("f=>window.AstroLabProFits._getState()[f]",field)
   start(m,id)
   # Duplicate event dispatch while modal pending: do not open second OS chooser even if control not visibly disabled.
   n=count(m);p.evaluate("id=>document.getElementById(id).dispatchEvent(new MouseEvent('click'))",id);check(count(m)==n,m+' duplicate native click suppressed')
   resolve(m,{'cancelled':True});idle(id)
   check(p.evaluate("f=>window.AstroLabProFits._getState()[f]",field)==before,m+' cancel leaves existing file')
   start(m,id);p.evaluate("m=>otherQa.fail(m)",m);p.wait_for_timeout(120);idle(id)
   check(p.evaluate("f=>window.AstroLabProFits._getState()[f]",field)==before,m+' native rejection leaves existing file')
   start(m,id);resolve(m,{'cancelled':True});idle(id)
  route(p,'settings');click('uxsSettingsTab-system')
  diag='btnChooseDiagLogDir';lbl='diagLogExportDirLabel'
  start('diag',diag);resolve('diag',{'ok':True,'exportDir':'QA-folder/selected'})
  before=loc(lbl).inner_text();check('QA-folder/selected' in before,'diag path displayed')
  start('diag',diag);n=count('diag');p.evaluate("id=>document.getElementById(id).dispatchEvent(new MouseEvent('click'))",diag);check(count('diag')==n,'diag duplicate native click suppressed')
  resolve('diag',{'ok':True,'cancelled':True,'exportDir':'QA-folder/selected'});idle(diag);check(loc(lbl).inner_text()==before,'diag cancel retains path')
  start('diag',diag);p.evaluate("otherQa.fail('diag')");p.wait_for_timeout(120);idle(diag);check(loc(lbl).inner_text()==before,'diag rejection retains path')
  start('diag',diag);resolve('diag',{'ok':True,'cancelled':True,'exportDir':'QA-folder/selected'});idle(diag)
  # Browser file chooser event is observed from actual control; a fake cancellation does
  # not pretend to be a physical Windows modal. Repeat same button must still open dialog.
  route(p,'session');stage(p,0);click('btnModeLabOnly');stage(p,1)
  for id,inp,file in [('btnSelectCsvFile','csvFile',csv),('btnVerifyConvertedFile','verifyConvertedInput',verified)]:
   # Verify-converted is visible in the CSV mode if absent from the lab view.
   if not visible(p,id):
    stage(p,0);click('btnModeExportAavso');stage(p,1)
   open_control(p,id)
   with p.expect_file_chooser(timeout=3000):click(id)
   p.evaluate("inp=>document.getElementById(inp).dispatchEvent(new Event('cancel',{bubbles:true}))",inp);idle(id)
   with p.expect_file_chooser(timeout=3000) as ev:click(id)
   ev.value.set_files(str(file));p.wait_for_timeout(180);close_warnings(p)
   if visible(p,'btnCritModalClose'):click('btnCritModalClose');p.locator('#criticalMismatchModal').wait_for(state='hidden')
   idle(id)
   with p.expect_file_chooser(timeout=3000):click(id)
   p.evaluate("inp=>document.getElementById(inp).dispatchEvent(new Event('cancel',{bubbles:true}))",inp);idle(id)
  check(not errors,f'page errors: {errors!r}')
  b.close()
 print('INDEPENDENT_OTHER_DIALOGS',passed,len(failures),flush=True)
 assert not failures,failures
if __name__=='__main__':main()
