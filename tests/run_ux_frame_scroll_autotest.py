#!/usr/bin/env python3
"""Use real FITS chooser/result review with a synthetic read/measured/rejected fixture."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
from capture_a9_guide_screens import startup,click,route,stage,close_warnings
FIXTURE=r"""()=>{
 const c=document.createElement('canvas');c.width=64;c.height=64;
 const preview=c.toDataURL();
 window.qa={calls:0};
 window.pywebview={api:{...window.pywebview?.api,save_store_item:async()=>true,
 backend_choose_fits_folder:async()=>({ok:true,folder:'QA-folder'}),
 backend_analyze_fits_folder:async()=>{
 qa.calls++;
 const frames=Array.from({length:113},(_,i)=>({filename:'qa'+i+'.fit',index:i,date_obs:'2026-12-30T00:00:00Z',jd_mid:2461360.49+i/1440,mag:i<106?8.65:null,merr:.06,snr:40,filter:'TG',mtype:'STD',preview_jpeg:preview,frame_shape:[64,64],r_ap_px:4,peak_adu:45000,rejected:i>=106,target_saturated:i<106,saturated_refs_rejected:2,aavso_eligible:false,reject_reasons:i>=106?['NO_TARGET_FLUX']:[],export_reasons:i<106?['SAT_TARGET','NO_CHECK_STAR']:[],overlay_stars:[],detected_stars:[],registration:{matrix:[1,0,0,1,0,0]}}));
 return {ok:true,meta:{object:'W UMa'},frames_read:113,frames_measured:106,frames_accepted:106,frames_processed:113,exportable_count:0,aavso_eligible:false,rejection_summary:{SAT_TARGET:106,NO_TARGET_FLUX:7},frames,csv_text:'',bin_minutes:0};
 },backend_seestar_transfer_status:async()=>({active:false})}};
}"""
def main():
 with sync_playwright() as pw:
  opts={"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage","--mute-audio"]}
  if os.getenv("ASTROLAB_CHROMIUM_EXECUTABLE"):opts["executable_path"]=os.environ["ASTROLAB_CHROMIUM_EXECUTABLE"]
  b=pw.chromium.launch(**opts)
  c=b.new_context(viewport={"width":1366,"height":768},locale="ru",reduced_motion="reduce",offline=True,service_workers="block")
  p=c.new_page();errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
  p.goto((ROOT/"Source_and_Build/pwa_mobile_and_electron/index.html").as_uri()+"?lang=ru",wait_until="domcontentloaded")
  startup(p,True,"ru");route(p,'session');stage(p,0)
  p.locator('#starid').fill('W UMa');click(p,'btnModeProFits');p.evaluate(FIXTURE)
  stage(p,1);click(p,'btnProSelectFitsFolder')
  p.wait_for_function("qa.calls===1 && window.AstroLabProFits._getState().result?.frames?.length===113")
  close_warnings(p);stage(p,2);close_warnings(p)
  p.locator('#uxExpFrameReview').wait_for(state='visible')
  p.locator('#uxExpFrameReview').evaluate('(e)=>e.open=true')
  p.wait_for_function("document.querySelector('[data-review-fact=notMeasured] dd')?.textContent==='7'")
  facts=p.evaluate("Object.fromEntries([...document.querySelectorAll('#uxExpPassportFacts [data-review-fact]')].map(e=>[e.dataset.reviewFact,e.querySelector('dd').textContent]))")
  assert [facts[k] for k in ('read','measured','notMeasured','exportable')]==['113','106','7','0'],facts
  p.locator('#uxExpPassportCopy').click()
  assert 'Отбраковано / без измерения: 7' in p.locator('#uxExpPassportText').input_value()
  p.locator('#uxExpFrameFilter').select_option('unmeasured')
  assert p.locator('#uxExpFrameTable tbody tr[data-exp-frame-ordinal]').count()==7
  p.locator('#uxExpFrameFilter').select_option('all')
  assert p.locator('#uxExpFrameTable tbody tr[data-exp-frame-ordinal]').count()==25
  before=p.evaluate('JSON.stringify(window.getAstroLabScientificDatasetState())')
  for route_name,w,h in [('session',1366,768),('fits',1920,1080),('fits',1366,768),('fits',390,844)]:
   if p.evaluate('window.AstroLabUXShell.currentRoute')!=route_name:route(p,route_name)
   p.set_viewport_size({"width":w,"height":h})
   p.locator('#uxExpFrameReview').evaluate('(e)=>e.open=true')
   row=p.locator('#uxExpFrameTable tbody tr[data-exp-frame-ordinal]').nth(5)
   row.scroll_into_view_if_needed()
   # Genuine wheel on the row, not programmatic scroll. A scrollable ancestor
   # (the page or route panel) must move, even if the table overflows horizontally.
   p.wait_for_timeout(200)
   def scroll():return row.evaluate("""e=>{let v=0;for(let n=e.parentElement;n;n=n.parentElement)if(n.id!=='uxExpFrameTableWrap')v+=n.scrollTop;return v}""")
   box=row.bounding_box()
   x=min(w-30,max(20,box['x']+25));y=min(h-30,max(20,box['y']+box['height']/2))
   p.mouse.move(x,y);s=scroll();p.mouse.wheel(0,240)
   p.wait_for_timeout(300)
   assert scroll()>s,(route_name,w,'down',s,scroll(),box)
   s=scroll();p.mouse.wheel(0,-240);p.wait_for_timeout(300)
   assert scroll()<s,(route_name,w,'up',s,scroll())
   if w==390:
    wrap=p.locator('#uxExpFrameTableWrap');assert wrap.evaluate('e=>e.scrollWidth>e.clientWidth')
    wrap.evaluate('e=>e.scrollLeft=0');row.scroll_into_view_if_needed();box=row.bounding_box()
    p.mouse.move(min(w-30,max(20,box['x']+25)),min(h-30,max(20,box['y']+box['height']/2)))
    p.mouse.wheel(220,0);p.wait_for_timeout(300)
    assert wrap.evaluate('e=>e.scrollLeft')>0
   print('FRAME_SCROLL_PASS',route_name,w,flush=True)
  assert before==p.evaluate('JSON.stringify(window.getAstroLabScientificDatasetState())')
  assert not errors,errors
  c.close();b.close()
  print('FRAME_COUNTS_113_106_7_0_PASS')
if __name__=='__main__':main()
