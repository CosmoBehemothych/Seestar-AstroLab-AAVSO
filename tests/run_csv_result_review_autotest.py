import pathlib,sys,datetime,json,hashlib,os,tempfile
from playwright.sync_api import sync_playwright
root=pathlib.Path(__file__).resolve().parents[1];R=pathlib.Path(tempfile.mkdtemp(prefix='astrolab-review-'));sys.path.insert(0,str(root/'tests'));from capture_a9_guide_screens import startup,click,route,stage,visible,open_control,close_warnings,HEADER
L=['ru','en','es','de','fr','zh','cs','ber']
def sample(n,idx,mag=6.5):
 jd=2461300.1+idx/1440;end=jd+10/86400
 a=datetime.datetime.fromtimestamp((jd-2440587.5)*86400,datetime.timezone.utc);b=a+datetime.timedelta(seconds=10)
 def row(name,role,ra,dec,ref,m):return ','.join(map(str,[name,role,ra,dec,6,ref,m,.03,100,100,'10s',a.strftime('%Y.%m.%d %H:%M:%S'),f'{jd:.9f}','',b.strftime('%Y.%m.%d %H:%M:%S'),f'{end:.9f}','','true',100]))
 refs=[row('','reference star',150+i,56,ref,ref-.02) for i,ref in enumerate([12,13,14,15,16,17])]+[row('','reference star',160+i,56,2+i,2+i+.50) for i in range(n)]
 return {'name':f'frame_{idx}.csv','text':'\n'.join([HEADER]+refs+[row('W UMa','Non-reference star',145.939,55.953,'/',mag)])}
files=[sample(7,1),sample(8,2)];good=[sample(0,3,10),sample(0,4,10)]
opts={'headless':True,**({'executable_path':os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']} if os.environ.get('ASTROLAB_CHROMIUM_EXECUTABLE') else {}),'args':['--no-sandbox','--disable-dev-shm-usage']};results=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(**opts)
 for l in L:
  ctx=browser.new_context(viewport={'width':1366,'height':768},locale=l,reduced_motion='reduce',offline=True,service_workers='block');ctx.add_init_script('''(()=>{window.qa={files:[],calls:[],mode:'folder'};window.pywebview={api:{save_store_item:async()=>true,backend_get_seestar_ip:async()=>({ok:true,ip:'192.168.1.50',configured:true}),backend_save_seestar_ip:async()=>({ok:true}),backend_check_seestar_availability:async()=>({ok:true,available:true,configured:true,token:'qa-check'}),backend_choose_csv_folder:async(...a)=>{qa.calls.push(a);return {ok:true,files:qa.files,ignoredNonCsvCount:340}},backend_choose_fits_folder:async()=>({ok:false,cancelled:true}),backend_seestar_transfer_status:async()=>({active:false})}}})()''');p=ctx.new_page();err=[];p.on('pageerror',lambda e:err.append(str(e)));p.goto((root/'Source_and_Build/pwa_mobile_and_electron/index.html').as_uri()+'?lang='+l,wait_until='domcontentloaded');startup(p,True,l);route(p,'session');stage(p,0);click(p,'btnModeExportAavso');open_control(p,'starid').fill('W UMa');
  if visible(p,'obscode'):p.locator('#obscode').fill('DEMO')
  # Compare exact recalibrated science bytes against the unchanged source outside UI.
  rec=p.evaluate('(f)=>window.recalibrateSeestarPerFrameCsvFiles(f,"W UMa",145.939,55.953)',files);assert rec['framesProcessed']==2 and rec['avgSaturatedRefs']==7.5 and rec['rejectedComparisonsMin']==7 and rec['rejectedComparisonsMax']==8,(l,rec)
  def show_review():
   stage(p,2);close_warnings(p);p.locator('#uxExpFrameReview').wait_for(state='visible');p.locator('#uxExpFrameReview').evaluate('(el)=>{el.open=true}');p.wait_for_function("document.querySelector('[data-review-fact=read] dd')?.textContent!=='—'")
  def facts():return p.evaluate("Object.fromEntries([...document.querySelectorAll('#uxExpPassportFacts [data-review-fact]')].map(e=>[e.dataset.reviewFact,e.querySelector('dd').textContent]))")
  def settle_warnings():
   # Quality notices are delivered asynchronously by real UI; acknowledge only their normal close action.
   p.wait_for_timeout(450);close_warnings(p)
  def wait_csv(n):p.wait_for_function('(n)=>window.getAstroLabScientificDatasetState()?.csvReview?.measured===n',arg=n);settle_warnings()
  # Single local file goes through the actual input handler.
  stage(p,1);p.locator('#csvFile').set_input_files({'name':files[0]['name'],'mimeType':'text/csv','buffer':files[0]['text'].encode()});wait_csv(1);b1=p.locator('#csvModePipelineBadge').inner_text();assert '7' in b1 and '7.5' not in b1,(l,b1);show_review();f1=facts();assert f1['read']=='1' and f1['measured']=='1' and f1['notMeasured']=='0' and f1['exportable']=='0' and f1['filter'].startswith('TG'),(l,f1)
  # Native local folder route and genuine range 7–8.
  stage(p,1);settle_warnings();p.evaluate('(f)=>qa.files=f',files);click(p,'btnSelectPerFrameFolder');wait_csv(2);b2=p.locator('#csvModePipelineBadge').inner_text();assert '7–8' in b2 and '7.5' not in b2,(l,b2);show_review();f2=facts();assert f2['read']=='2' and f2['measured']=='2' and f2['notMeasured']=='0' and f2['exportable']=='0' and f2['filter'].startswith('TG'),(l,f2)
  if l=='ru':p.locator('#uxExpFrameReview').scroll_into_view_if_needed();p.screenshot(path=str(R/'csv_review_ru_verified.png'),animations='disabled')
  # Wi-Fi: actual button / native picker, not direct scientific API assignment.
  stage(p,1);settle_warnings();p.wait_for_function("document.getElementById('uxSeestarWifiCsv')?.dataset.state==='available'");p.evaluate('(f)=>qa.files=f',good);click(p,'uxSeestarWifiCsv');p.wait_for_function("qa.calls.some(a=>a[0]==='qa-check') && window.getAstroLabScientificDatasetState()?.csvReview?.measured===2 && document.getElementById('csvModePipelineBadge').textContent.includes('0')");close_warnings(p);show_review();f3=facts();assert f3['read']=='2' and f3['measured']=='2' and f3['notMeasured']=='0' and f3['exportable'] not in ['0','2','—'] and f3['filter'].startswith('TG'),(l,f3)
  # Lab mode has no AAVSO admission. Its source facts remain based on a fresh CSV import.
  stage(p,0);settle_warnings();click(p,'btnModeLabOnly');stage(p,1);settle_warnings();p.evaluate('(f)=>qa.files=f',good);click(p,'btnSelectPerFrameFolder');wait_csv(2);show_review();fl=facts();assert fl['read']=='2' and fl['measured']=='2' and fl['notMeasured']=='0' and fl['exportable'] not in ['0','2','—',f3['exportable']] and fl['filter'].startswith('TG'),(l,fl)
  # Source change must clear the old CSV facts.
  p.evaluate('window.clearAstroLabScientificDataset()');p.evaluate('window.AstroLabUXResultReview.refresh()');f4=facts();assert f4['read']==f4['measured']==f4['notMeasured']==f4['exportable']==f4['filter']=='—',(l,f4);assert not err,err
  results.append({'locale':l,'single':f1,'folder':f2,'wifi':f3,'lab':fl,'cleared':f4,'single_badge':b1,'folder_badge':b2,'csv_sha256':hashlib.sha256(rec['csvText'].encode()).hexdigest()});ctx.close();print('CSV_REVIEW_PASS',l,flush=True)
 browser.close()
(R/'csv_review_qa.json').write_text(json.dumps(results,ensure_ascii=False,indent=2));print('ALL',len(results))
