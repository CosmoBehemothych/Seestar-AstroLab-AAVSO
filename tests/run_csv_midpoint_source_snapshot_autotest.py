#!/usr/bin/env python3
"""Exercise the actual bridge parser in Chromium, pin the science outputs, and detect per-row gate recomputation."""
import json, os, pathlib, sys
from playwright.sync_api import sync_playwright
from capture_a9_guide_screens import startup,close_warnings
ROOT=pathlib.Path(os.environ.get('ASTROLAB_TEST_REPO',pathlib.Path(__file__).resolve().parents[1]))
L=['ru','en','es','de','fr','zh','cs','ber']
strict=os.environ.get('ASTROLAB_BASELINE_ONLY')!='1'
keep=[]
header='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Source,JD Mid,Band,MTYPE,TRANS,Export Eligible'
with sync_playwright() as pw:
 opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
 if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
 b=pw.chromium.launch(**opts)
 for i,l in enumerate(L):
  width,height=[(1366,768),(1920,1080),(1024,768)][i%3]
  ctx=b.new_context(viewport={'width':width,'height':height},locale=l,reduced_motion='reduce',offline=True,service_workers='block')
  ctx.add_init_script('try{localStorage.setItem("seestar_donate_launch_count","1")}catch(e){}')
  p=ctx.new_page();err=[];p.on('pageerror',lambda e:err.append(str(e)))
  p.goto((ROOT/'Source_and_Build/pwa_mobile_and_electron/index.html').as_uri()+'?lang='+l,wait_until='domcontentloaded')
  startup(p,True,l);close_warnings(p)
  result=p.evaluate('''(header)=>{
    const rows=[header], obs=[];
    for(let i=0;i<100;i++){
      const start=2461357+i*.01, end=start+20/86400,supplied=start+.002;
      rows.push(['W UMa','Non-reference star','145.939','55.953','3','/',8.1+i*.001,i%3===0?'':'.02',100,100,'20s','2026.11.15 23:50:00',start,'','2026.11.15 23:50:20',end,'','true','20','FITS_RELATIVE',supplied,'TG','DIF','NO','NO'].join(','));
      obs.push({filename:'f'+i+'.fit',index:i,jd_mid:supplied,mag:8.1+i*.001,merr:.02,filter:'TG',mtype:'DIF',identity_verified:false,calibrated:false,aavso_eligible:false,target_saturated:i%2===0});
    }
    const original=window.getAstroLabScientificDatasetState;let count=0;
    window.getAstroLabScientificDatasetState=(...a)=>{count++;return original(...a)};
    function parse(lines){
      count=0;const points=window.parseCurrentCsvPoints(lines);
      return {points,calls:count};
    }
    try{
      window.clearAstroLabScientificDataset();
      const native=parse(rows);const nativeCached=parse(rows);
      window.registerAstroLabFitsDataset({meta:{object:'W UMa'},csv_text:rows.join('\\n'),frames:obs,observations:obs,observation_metadata:[],frames_read:100,frames_measured:100,export_csv_text:''});
      const fits=parse(rows),fitsCached=parse(rows);const gate=original();
      window.clearAstroLabScientificDataset();const again=parse(rows);
      const empty=parse([]);const bad=parse([header,'bad row']);
      const ext=parse(['#TYPE=EXTENDED','W UMa,2461357.123456,8.5,0.02,TG,NO,STD,ENSEMBLE,na,na,na,na,na,na,na']);
      return {native,nativeCached,fits,fitsCached,again,empty,bad,ext,gate,err:[]};
    }finally{window.getAstroLabScientificDatasetState=original}
  }''',header)
  native=result['native']['points'];fits=result['fits']['points']
  assert len(native)==len(fits)==100, (l,len(native),len(fits))
  assert native==result['nativeCached']['points']==result['again']['points']
  assert fits==result['fitsCached']['points']
  assert native[0]['jd']==2461357.000116 and fits[0]['jd']==2461357.002, (l,native[0],fits[0])
  assert all(x['source']=='fits_pro' and x['mtype']=='DIF' and not x['aavso_eligible'] for x in fits)
  assert native[0]['merr'] is None and fits[0]['merr'] is None
  assert result['gate']['blockReason']=='NO_ELIGIBLE_FITS' and result['gate']['exportable']==0
  assert result['empty']['points']==result['bad']['points']==[] and len(result['ext']['points'])==1
  assert result['ext']['points'][0]['source']=='existing_extended'
  if strict:
   for name in ['native','nativeCached','fitsCached','again','empty','bad','ext']:
    assert result[name]['calls']<=3,(name,result[name]['calls'])
   # Frame-link validation intentionally still reads the dataset generation for each FITS frame.
   assert result['fits']['calls']<=203,result['fits']['calls']
  assert not err,err
  keep.append({'locale':l,'viewport':[width,height],**result});ctx.close()
  print('CSV_MIDPOINT_SOURCE_PASS',l,'calls:',{k:result[k]['calls'] for k in ['native','fits','again']},flush=True)
 b.close()
if os.getenv('ASTROLAB_TEST_JSON'):pathlib.Path(os.environ['ASTROLAB_TEST_JSON']).write_text(json.dumps(keep,ensure_ascii=False,sort_keys=True))
print('ALL 8 PASS')
