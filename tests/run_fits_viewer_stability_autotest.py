#!/usr/bin/env python3
"""Visual-only FITS stability: actual desktop UI and synthetic JPEG/native registration fixture.
Optional --real-data replays three already available W UMa FITS without network.
"""
import argparse, json, os, pathlib, sys, time
from playwright.sync_api import sync_playwright
from capture_a9_guide_screens import startup,click,route,visible
ROOT=pathlib.Path(__file__).resolve().parents[1]

def real_fixture(root,folder):
    sys.path.insert(0,str(root/'Source_and_Build'))
    from backend.fits_photometry_engine import read_seestar_fits,detect_stars_in_green,register_star_field,render_preview_jpeg_b64
    records=[];anchor=None;reference=None
    for i,p in enumerate(sorted(folder.glob('*.fit'),key=lambda p:p.name.split('_')[-1])):
        f=read_seestar_fits(p);assert f['ok'],p
        g=f['g_img'];h,w=g.shape
        stars=detect_stars_in_green(g,f['g_max'],adu_ceiling=45000,g_scale_arcsec=f['g_scale_arcsec'],max_stars=100,r_ap=3.5)[:30]
        if anchor is None:anchor=stars;reference=p.name;reg={'matrix':[1,0,0,1,0,0],'matched':len(stars),'rms_px':0}
        else:reg=register_star_field(anchor,stars,w,h)
        assert reg,p
        detections=[dict(nx=s['x']/w,ny=s['y']/h,snr=s['snr'],saturated=s['saturated']) for s in stars]
        records.append(dict(index=i,filename=p.name,frame_shape=[h,w],preview_jpeg=render_preview_jpeg_b64(g),registration=reg,registration_reference=reference,detected_stars=detections,overlay_stars=[],jd_mid=2461360.5+i*.01,mag=8+i*.1,merr=.04,filter='TG',rejected=False,r_ap_px=4,peak_adu=3000,target_saturated=False,identity_verified=False))
    return records

SYNTHETIC=r'''()=>{
 const W=480,H=840, stars=[[.21,.17],[.48,.15],[.77,.22],[.24,.37],[.61,.39],[.8,.47],[.16,.60],[.41,.63],[.69,.67],[.25,.78],[.51,.85],[.77,.81]];
 const configs=[{x:0,y:0,dx:0,dy:0},{x:13,y:-19,dx:26,dy:-24},{x:-18,y:23,dx:-25,dy:31},{x:21,y:18,dx:0,dy:0},{x:-12,y:-14,dx:18,dy:19},{x:9,y:11,dx:-15,dy:26},{x:5,y:-4,dx:20,dy:-20,weak:true}];
 const frames=configs.map((z,i)=>{
 const c=document.createElement('canvas');c.width=W;c.height=H;const ctx=c.getContext('2d');ctx.fillStyle='#101010';ctx.fillRect(0,0,W,H);
 const points=stars.map(([x,y],j)=>({nx:x+z.x/W,ny:y+z.y/H,snr:45,saturated:false,j}));
 for(const [j,p] of points.entries()){if(z.weak&&j>2)continue;const x=p.nx*W,y=p.ny*H,r=6+(j%3)*1.5,g=ctx.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,`rgb(${215-j*2},${215-j*2},${215-j*2})`);g.addColorStop(.38,'#888');g.addColorStop(1,'#101010');ctx.fillStyle=g;ctx.fillRect(x-r,y-r,2*r,2*r);}
 return {index:i,filename:`f${i}.fit`,frame_shape:[H,W],preview_jpeg:c.toDataURL('image/jpeg',.92),registration:{matrix:[1,0,0,1,(z.x+z.dx)/W,(z.y+z.dy)/H],matched:12,rms_px:.1},registration_reference:'f0.fit',detected_stars:points,overlay_stars:[{...points[5],role:'target',label:'T'}],jd_mid:2461360.5+i*.01,mag:8+i*.1,merr:.04,filter:'TG',rejected:false,r_ap_px:4,peak_adu:3000,target_saturated:false,identity_verified:false,expectedOffset:[-z.x,-z.y],nativeOffset:[-(z.x+z.dx),-(z.y+z.dy)],weak:!!z.weak};
 });return frames;
}'''

INSTALL=r'''frames=>{
 const A=window.AstroLabProFits,$=id=>document.getElementById(id);
 $('starid').value='W UMa';
 const header='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Source,JD Mid,Band,MTYPE,TRANS,Export Eligible';
 const csv=header+'\n'+frames.filter(f=>!f.rejected).map(f=>['W UMa','Non-reference star','145.939','55.953','3','/',f.mag.toFixed(6),'0.04','100','100','20s','2026.11.15 23:50:00',f.jd_mid-.000115741,'','2026.11.15 23:50:20',f.jd_mid+.000115741,'','true','20','FITS_RELATIVE',f.jd_mid.toFixed(6),'TG','STD','NO','NO'].join(',')).join('\n')+'\n';
 const res={ok:true,meta:{object:'W UMa'},frames_read:frames.length,frames_measured:frames.length,exportable_count:0,aavso_eligible:false,rejection_summary:{},frames,csv_text:csv,bin_minutes:0};
 window.testFitsResult=res;A.renderResult(res);
}'''


def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,default=ROOT);p.add_argument('--baseline',action='store_true');p.add_argument('--real-data',type=pathlib.Path);p.add_argument('--report',type=pathlib.Path);p.add_argument('--cpu-throttle',type=float,default=3.0,help='CPU slowdown on the 1366x768 viewport; deterministic workload regression');a=p.parse_args();results=[]
 opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']};
 if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
 with sync_playwright() as pw:
  b=pw.chromium.launch(**opts)
  for viewport in [{'width':1920,'height':1080},{'width':1366,'height':768}]:
   ctx=b.new_context(viewport=viewport,locale='ru',reduced_motion='reduce',service_workers='block');ctx.route('https://**/*',lambda r:r.abort());ctx.route('http://**/*',lambda r:r.abort());page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto((a.root/'Source_and_Build/pwa_mobile_and_electron/index.html').as_uri()+'?lang=ru',wait_until='domcontentloaded');page.wait_for_timeout(350);startup(page,True,'ru');route(page,'fits')
   if visible(page,'uxFitsActivate'):click(page,'uxFitsActivate')
   else:click(page,'btnModeProFits')
   if viewport['width']==1366 and a.cpu_throttle>1:ctx.new_cdp_session(page).send('Emulation.setCPUThrottlingRate',{'rate':a.cpu_throttle})
   frames=page.evaluate(SYNTHETIC);page.evaluate(INSTALL,frames);page.wait_for_function("AstroLabProFits._getState().imgCache[0]?.complete&&document.getElementById('proFitsHudOverlay').textContent.includes('#1/')")
   page.locator('#chkProStabilizeAnim').check();page.locator('#proFitsCanvas').scroll_into_view_if_needed();page.wait_for_timeout(100)
   original=page.evaluate('JSON.stringify(testFitsResult)'); before=page.evaluate('JSON.stringify(getAstroLabScientificDatasetState())')
   rect0=page.locator('#proFitsCanvas').bounding_box();metrics=[]
   for i,f in enumerate(frames):
    v=page.evaluate('''i=>{const t=performance.now();AstroLabProFits.drawFrame(i);return performance.now()-t}''',i)
    page.wait_for_function("i=>AstroLabProFits._getState().frameIdx===i&&document.getElementById('proFitsHudOverlay').textContent.includes('#'+(i+1)+'/')",arg=i)
    m=page.evaluate('(i)=>AstroLabProFits._getStabilizeOffset(testFitsResult.frames[i],480,840)',i);rect=page.locator('#proFitsCanvas').bounding_box();err=((m['dx']-f['expectedOffset'][0])**2+(m['dy']-f['expectedOffset'][1])**2)**.5
    metrics.append({'frame':i,'offset':m,'expected':f['expectedOffset'],'native':f['nativeOffset'],'residual_error':err,'draw_ms':v,'rect':rect})
    assert abs(rect['width']-rect0['width'])<.1 and abs(rect['height']-rect0['height'])<.1,(viewport,rect,rect0)
    if f['weak']:
     assert abs(m['dx']-f['nativeOffset'][0])<.01 and abs(m['dy']-f['nativeOffset'][1])<.01,(viewport,i,m)
    elif not a.baseline:assert err<3.0,(viewport,i,m,err)
    if i==1 and a.report:
     a.report.mkdir(parents=True,exist_ok=True);page.screenshot(path=str(a.report/f'frame1-{viewport["width"]}.png'),animations='disabled')
   # Playback: repeatedly read HUD and matching selected frame; canvas geometry remains unchanged.
   page.evaluate('AstroLabProFits.drawFrame(0)');page.locator('#proFitsAnimFps').select_option('8');click(page,'btnProAnimPlayPause');seen=[]
   for i in range(24):
    page.wait_for_timeout(90);x=page.evaluate("()=>({frame:AstroLabProFits._getState().frameIdx,hud:document.getElementById('proFitsHudOverlay').textContent,slider:+document.getElementById('proFitsFrameSlider').value,playing:AstroLabProFits._getState().playing})");assert x['playing'] and x['slider']==x['frame'] and x['hud'].startswith('#'+str(x['frame']+1)+'/'),x;seen.append(x['frame'])
   click(page,'btnProAnimPlayPause');assert len(set(seen))>=5,seen
   assert page.evaluate('JSON.stringify(testFitsResult)')==original and page.evaluate('JSON.stringify(getAstroLabScientificDatasetState())')==before
   # Show native raw mode and full-screen with same corrected offset.
   page.evaluate('AstroLabProFits.drawFrame(1)');page.locator('#chkProStabilizeAnim').uncheck();m=page.evaluate('AstroLabProFits._getStabilizeOffset(testFitsResult.frames[1],480,840)');assert m=={'dx':0,'dy':0},m
   page.locator('#chkProStabilizeAnim').check();click(page,'btnProFullscreenViewer');page.wait_for_function("document.getElementById('proFitsLightboxHud').textContent.startsWith('#2/')");assert page.locator('#proFitsLightboxCanvas').is_visible();full=page.locator('#proFitsLightboxCanvas').bounding_box();assert full['width']>0 and full['height']>0
   click(page,'btnCloseProLightbox')
   # Click on corrected target output and verify manual science selection is in native reference coordinates only.
   page.locator('#proFitsClickRole').select_option('target');q=frames[1]['overlay_stars'][0];m=page.evaluate('AstroLabProFits._getStabilizeOffset(testFitsResult.frames[1],480,840)');rect=page.locator('#proFitsCanvas').bounding_box();scale=min(rect['width']/480,rect['height']/840);x=rect['x']+(rect['width']-480*scale)/2+(q['nx']*480+m['dx'])*scale;y=rect['y']+(rect['height']-840*scale)/2+(q['ny']*840+m['dy'])*scale;page.locator('#proFitsCanvas').click(position={'x':x-rect['x'],'y':y-rect['y']})
   sel=page.evaluate('AstroLabProFits._getState().customStars?.target');expect=(q['nx']+frames[1]['nativeOffset'][0]/480,q['ny']+frames[1]['nativeOffset'][1]/840);assert sel and abs(sel['nx']-expect[0])<1e-6 and abs(sel['ny']-expect[1])<1e-6,(sel,expect)
   assert not errors,errors;results.append({'viewport':viewport,'synthetic':metrics,'playback_frames':seen,'click_reference':sel,'full_rect':full});print('FITS_STABILITY_SYNTHETIC',viewport['width'],'rms',max(x['residual_error'] for x in metrics[:-1]),'playback',len(set(seen)),flush=True)
   # Regression for a real reported raw-first sequence: the first stored
   # exposure has no usable registration; playback must not jump to the aligned
   # coordinate system on its first click. Raw remains manually inspectable.
   page.locator('#chkProStabilizeAnim').check();page.evaluate('AstroLabProFits.clearObservation()')
   raw_first=page.evaluate(SYNTHETIC);raw_first[0]['registration']=None
   page.evaluate(INSTALL,raw_first)
   page.wait_for_function("AstroLabProFits._getState().frameIdx===1&&document.getElementById('proFitsHudOverlay').textContent.startsWith('#2/')")
   assert page.locator('#proFitsFrameSlider').input_value()=='1'
   assert page.evaluate('AstroLabProFits._getState().previewFrames.length')==len(raw_first)
   first_aligned=page.evaluate("document.getElementById('proFitsCanvas').toDataURL()")
   # Observe playback state synchronously in the actual button click before the first tick.
   page.evaluate("""()=>{document.getElementById('btnProAnimPlayPause').addEventListener('click',()=>{window.startFrame=AstroLabProFits._getState().frameIdx;window.startCanvas=document.getElementById('proFitsCanvas').toDataURL()},{once:true});}""")
   click(page,'btnProAnimPlayPause');assert page.evaluate('startFrame')==1
   assert page.evaluate('startCanvas')==first_aligned
   click(page,'btnProAnimPlayPause')
   page.locator('#proFitsFrameSlider').fill('0');page.wait_for_function("AstroLabProFits._getState().frameIdx===0&&document.getElementById('proFitsHudOverlay').textContent.startsWith('#1/')")
   page.locator('#chkProStabilizeAnim').uncheck();assert page.evaluate('AstroLabProFits._getState().frameIdx')==0
   page.locator('#chkProStabilizeAnim').check();page.wait_for_function("AstroLabProFits._getState().frameIdx===1&&document.getElementById('proFitsHudOverlay').textContent.startsWith('#2/')")
   # All-raw results are still manually visible but stabilized animation cannot start.
   page.evaluate('AstroLabProFits.clearObservation()');all_raw=[{**f,'registration':None} for f in raw_first]
   page.evaluate(INSTALL,all_raw);page.wait_for_function("document.getElementById('proFitsHudOverlay').textContent.startsWith('#1/')")
   click(page,'btnProAnimPlayPause');assert not page.evaluate('AstroLabProFits._getState().playing')
   page.locator('#proFitsFrameSlider').fill('2');page.wait_for_function("document.getElementById('proFitsHudOverlay').textContent.startsWith('#3/')")
   assert not errors,errors;print('FITS_STABILITY_RAW_FIRST_PASS',viewport['width'],flush=True)
   if a.real_data and viewport['width']==1920:
    page.evaluate('AstroLabProFits.clearObservation()');real=real_fixture(a.root,a.real_data);page.evaluate(INSTALL,real);page.wait_for_function("AstroLabProFits._getState().imgCache[0]?.complete&&document.getElementById('proFitsHudOverlay').textContent.includes('#1/')");original=page.evaluate('JSON.stringify(testFitsResult)');m=[]
    for i,fr in enumerate(real):
     page.evaluate('i=>AstroLabProFits.drawFrame(i)',i);page.wait_for_function('i=>AstroLabProFits._getState().frameIdx===i',arg=i);v=page.evaluate('i=>{const im=AstroLabProFits._getState().imgCache[i];return AstroLabProFits._getStabilizeOffset(testFitsResult.frames[i],im.naturalWidth,im.naturalHeight)}',i);m.append({'frame':i,'matrix':fr['registration'],'viewer_offset':v})
    assert page.evaluate('JSON.stringify(testFitsResult)')==original
    results.append({'real_W_UMa_frames':m});print('FITS_STABILITY_REAL',len(real),m,flush=True)
   ctx.close()
  b.close()
 if a.report:a.report.mkdir(parents=True,exist_ok=True);(a.report/'result.json').write_text(json.dumps(results,indent=2))
 print('FITS_VIEWER_STABILITY_PASS')
if __name__=='__main__':main()
