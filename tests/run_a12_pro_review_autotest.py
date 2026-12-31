#!/usr/bin/env python3
"""Actual Chromium PRO review/focus/K/source regression; synthetic external catalogues.
Fully synthetic data, no owner observation files or external upload.
"""
import argparse,io,json,os,sys,tempfile,threading
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright
ap=argparse.ArgumentParser();ap.add_argument('--root',default=Path(__file__).resolve().parents[1],type=Path);a=ap.parse_args();ROOT=a.root.resolve()
sys.path.insert(0,str(ROOT/'tests'));sys.path.insert(0,str(ROOT/'Source_and_Build'))
import run_a10_ck_engine_independent as F
F.configure(ROOT/'Source_and_Build/backend')
from desktop_launcher import AstroLabDiskBridge
from backend.astrolab_backend_core import AavsoNativeAndStorageService as S
def check(cond,label,ev=None):
 print(label,'PASS' if cond else 'FAIL',ev if ev is not None else '',flush=True)
 if not cond:raise AssertionError(label)
with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'ASTROLAB_STORAGE_DIR':td,'ASTROLAB_LOG_DIR':td}),sync_playwright() as pw:
 folder=Path(td)/'frames';folder.mkdir()
 for i in range(5):F.fits(folder/f'f{i}.fit',i)
 # Isolated fixture bypasses __init__ to avoid persistent user-profile writes.
 # Preserve real native synchronization/progress state used by FITS analysis.
 bridge=object.__new__(AstroLabDiskBridge);bridge._credentials={}
 bridge._seestar_lock=threading.Lock();bridge._fits_progress={};bridge._seestar_transfer=None;bridge._seestar_fits_source=None
 calls=[];responses=[];missing=[False];chosen=[str(folder)];star=['QA Synthetic']
 def native_query(payload):
  def response(req,*args,**kwargs):
   if 'view=api.object' in req.full_url:
    ra,dec,id=100,20,'QA-T'
    return io.BytesIO(f'<VSXObject><Name>{star[0]}</Name><AUID>{id}</AUID><RA2000>{ra}</RA2000><Declination2000>{dec}</Declination2000><VariabilityType>VAR</VariabilityType></VSXObject>'.encode())
   raise OSError('synthetic unavailable route')
  with patch.object(S,'_urlopen_with_ssl_fallback',side_effect=response):return bridge.backend_query_aavso_star(payload)
 def analyze(payload):
  gaia=[dict(ra=x['ra'],dec=x['dec'],mag=x['vmag']) for x in F.refs]
  calls.append(payload)
  with patch.object(F.F,'fetch_aavso_vsp_stars',return_value={'chartid':'QA-VSP','stars':[]} if missing[0] else {'chartid':'QA-VSP','stars':F.refs}),patch.object(F.PA,'catalogue',return_value=[] if missing[0] else gaia),patch.object(F.PA,'astap_header',return_value=None):r=bridge.backend_analyze_fits_folder(payload)
  responses.append(r);return r
 opts=dict(headless=True,args=['--no-sandbox','--disable-dev-shm-usage']);
 if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
 b=pw.chromium.launch(**opts)
 c=b.new_context(viewport={'width':1500,'height':1000},locale='ru-RU');c.add_init_script("localStorage.setItem('astrolab_seasonal_mode_v1','off')");c.route('http://**/*',lambda r:r.abort());c.route('https://**/*',lambda r:r.abort())
 p=c.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e: errors.append(str(e)));p.expose_function('qaNativeQuery',native_query);p.expose_function('qaNativeAnalyze',analyze);p.expose_function('qaFolder',lambda:chosen[0])
 p.goto((ROOT/'Source_and_Build/pwa_mobile_and_electron/index.html').as_uri(),wait_until='domcontentloaded')
 if p.locator('#splashLangSelect').is_visible():p.locator('#splashLangSelect').select_option('ru')
 if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
 if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
 assert p.locator('#uxNav-fits').is_visible();p.locator('#uxNav-session').click()
 def click(id):
  el=p.locator('#'+id)
  for _ in range(6):
   opened=False
   for d in el.locator('xpath=ancestor::details[not(@open)]').all()[::-1]:
    summary=d.locator(':scope > summary')
    if summary.is_visible():summary.click();opened=True;break
   if not opened:break
  el.click()
 def step(n):
  if p.evaluate('window.AstroLabUXShell.currentRoute')!='session':
   p.locator('#uxNav-session').click()
   p.wait_for_function("window.AstroLabUXShell.currentRoute==='session'")
  target=p.locator('#uxStep-'+str(n));target.wait_for(state='visible')
  if p.evaluate('window.AstroLabUXSession.currentStep')!=n:target.click()
  p.wait_for_function('(n)=>window.AstroLabUXShell.currentRoute==="session"&&window.AstroLabUXSession.currentStep===n',arg=n)
  assert target.get_attribute('aria-current')=='step'
 def ack():
  for _ in range(6):
   top=p.evaluate("""()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal'],['criticalMismatchModal','btnCritModalClose']].filter(([id])=>{let e=document.getElementById(id);return e?.classList.contains('open')&&e.getClientRects().length}).sort((a,b)=>(parseInt(getComputedStyle(document.getElementById(b[0])).zIndex)||0)-(parseInt(getComputedStyle(document.getElementById(a[0])).zIndex)||0))[0]||null""")
   if not top:break
   click(top[1]);p.locator('#'+top[0]).wait_for(state='hidden')
 p.evaluate("""()=>{window.pywebview={api:{backend_query_aavso_star:async x=>qaNativeQuery(x),backend_analyze_fits_folder:async x=>qaNativeAnalyze(x),backend_choose_fits_folder:async()=>({ok:true,folder:await qaFolder()}),backend_fetch_aavso_light_curve:async()=>({ok:false,hasAavsoData:false,otherObserversPoints:[],userAavsoPoints:[],networkStatus:'error'}),save_store_item:async()=>true}}}""")
 def select_target(name):
  step(0)
  # Re-enter the actual target step after clearing a reviewed source. Do not
  # toggle an already-selected scientific mode (PRO is available directly).
  mode=p.locator('#btnModeProFits');mode.wait_for(state='visible')
  if mode.get_attribute('aria-selected')!='true':click('btnModeProFits')
  p.wait_for_function("document.querySelector('#btnModeProFits').getAttribute('aria-selected')==='true'")
  p.locator('#starid').wait_for(state='visible');p.locator('#starid').fill(name);p.locator('#obscode').fill('TEST');click('btnFetchAll');p.wait_for_function('(name)=>window.getAstroLabVerifiedTarget?.()?.id===name',arg=name,timeout=30000);p.wait_for_timeout(500);ack()
 def load():
  step(1);before=len(calls);click('btnProSelectFitsFolder');p.wait_for_function("window.AstroLabProFits._getState().result?.ok===true && window.getAstroLabScientificDatasetState().source==='fits_pro'",timeout=60000);ack();step(2);p.wait_for_timeout(400);return before
 select_target(star[0]);load()
 panel=p.locator('#uxExpFrameReview');panel.wait_for(state='visible')
 check(not panel.evaluate('e=>e.open'),'default-collapsed')
 if not panel.evaluate('e=>e.open'):panel.locator(':scope>summary').click()
 check(p.locator('#uxExpFrameTable tbody tr').count()==5,'real-synthetic-five-rows')
 before=p.evaluate('window.getAstroLabScientificDatasetState()');check(before['source']=='fits_pro','active-source')
 remove=p.locator('#btnProCatalogRemoveKMini')
 if remove.count()==1:
  remove.click();p.wait_for_timeout(150)
  st=p.evaluate('window.AstroLabProFits._getState().customStars');check(st and st['check'] is None,'direct-K-removal-no-relabel')
  ds=p.evaluate('window.getAstroLabScientificDatasetState()');check(ds['source']=='unknown' and p.locator('#btnConvert').is_disabled(),'stale-not-export')
  check(p.locator('#uxExpFrameTable tbody tr').count()==5 and p.locator('#uxExpFrameNotice').is_visible(),'stale-review-visible')
 else:check(False,'direct-K-removal-button')
 # Independent synthetic paired frames for relative diagnostic: identical
 # known pixels, but transport deliberately has no independent field solution.
 import csv,math,numpy as np
 header=['Name','Type','RA','DEC','Valid Reference Stars','Reference magnitude','Mag(obs)','Mag(err)','X Axis','Y Axis','EXP','EXP start','EXP start(JD)','EXP start(MJD)','EXP end','EXP end(JD)','EXP end(MJD)','Is Variable','SNR']
 fields=F.PA.header_projection({k:str(v) for k,v in F.header.items()},F.scale,True,(F.sz,F.sz))
 xy=fields(F.coords); tx,ty=fields(np.array([[F.RA,F.DEC]]))[0]
 for i,ff in enumerate(sorted(folder.glob('*.fit'))):
  st=2461000.1+i*30/86400
  def row(n,t,ra,dec,mag,x,y):return [n,t,ra,dec,len(F.refs),mag,mag,.03,x*2,y*2,'20s','2026-01-01T00:00:00',st,'','2026-01-01T00:00:20',st+20/86400,'','true',100]
  with ff.with_suffix('.csv').open('w',newline='') as fp:
   w=csv.writer(fp);w.writerow(header);w.writerow(row('QA Synthetic','Non-reference star',F.RA,F.DEC,10.2,tx,ty))
   for q,(x,y) in zip(F.refs,xy):w.writerow(row(q['auid'],'Reference star',q['ra'],q['dec'],q['vmag'],x,y))
 star[0]='QA Synthetic';chosen[0]=str(folder)
 missing[0]=True;p.evaluate('window.AstroLabProFits.clearObservation()');select_target(star[0]);load()
 r=responses[-1];check(r['frames'][0]['mtype']=='DIF' and r['exportable_count']==0,'paired-relative-safe')
 p.wait_for_timeout(200)
 text=p.locator('#previewTable').inner_text();check('Δm' in text and 'Сильное расхождение' not in text,'relative-not-absolute-mismatch',text)
 center=p.locator('#proTargetSearchMini [data-location-center]');check(center.is_enabled(),'relative-candidate-center')
 center.click();p.locator('#proFitsLightboxModal').wait_for(state='visible');check(p.evaluate('window.AstroLabProFits._getState().lbZoom')>=2,'actual-center-zoom');click('btnCloseProLightbox')
 check(p.locator('#btnProCatalogReplaceKMini').is_disabled(),'unknown-K-not-selectable')
 step(1);p.locator('#chkProIgnoreCsv').check();click('btnProReanalyzeFits');p.wait_for_function("window.AstroLabProFits._getState().result?.ignore_csv===true",timeout=60000);ack();step(2);p.wait_for_timeout(150)
 check(responses[-1]['frames_measured']==0 and responses[-1]['exportable_count']==0,'raw-only-no-guessed-T')
 check(p.locator('#proTargetSearchMini [data-location-center]').is_disabled() and p.locator('#proTargetSearchMini [data-location-retry]').is_visible(),'raw-only-no-false-center-retry')
 check(p.evaluate("window.getAstroLabScientificDatasetState().source")== 'fits_pro','raw-only-source-registered')
 if not panel.evaluate('e=>e.open'):panel.locator(':scope>summary').click()
 check(p.locator('#uxExpFrameTable tbody tr').count()==len(responses[-1]['frames']),'raw-only-real-frame-review')
 check(not errors,'no-runtime-errors',errors)
 b.close()
