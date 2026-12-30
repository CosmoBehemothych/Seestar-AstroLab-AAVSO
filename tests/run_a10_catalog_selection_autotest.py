"""Actual page / UI replay. The injected backend response is a clearly synthetic fixture;
no catalogues are contacted and no export is performed. Native selection itself is
covered independently by run_a10_auto_ck_engine tests."""
import argparse, base64, copy, io, json, os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw

T='W UMa'; RA=145.93946; DEC=55.95253
C1='000-BBQ-609'; C2='000-BBQ-594'; K='000-BBQ-598'; ALT='000-AAA-001'; BAD='000-AAA-002'
IDS=[C1,C2,K,ALT,BAD]
COORDS={C1:(145.2,55.7),C2:(145.4,55.6),K:(145.3,55.8),ALT:(145.6,55.4),BAD:(145.7,55.7)}
POS={C1:(.25,.25),C2:(.7,.3),K:(.73,.65),ALT:(.2,.7),BAD:(.6,.8)}
MAGS={C1:10.132,C2:10.383,K:10.898,ALT:11.2,BAD:7.8}

def fixture(check=K,revision=0,rejected=False):
    comps=[C1,C2] if check!=C1 else [C2,K]
    if rejected: comps=[];check=None
    a=[]
    for id in IDS:
        ra,dec=COORDS[id];status='comparison' if id in comps else 'check' if check==id else 'rejected' if id==BAD else 'eligible'
        a.append(dict(id=id,ra_deg=ra,dec_deg=dec,catalog_mag=MAGS[id],catalog_band='V',label=id,quality_frames=0 if id==BAD else 1 if id==check else 2,seen_frames=1 if id==check else 2,saturated_frames=2 if id==BAD else 0,median_snr=85,status=status,reason='SATURATED' if id==BAD else 'NONE'))
    frames=[]
    csv=[]
    header='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Source,JD Mid,Band,MTYPE,TRANS,Export Eligible'
    for i in range(2):
        shift=i*.025;im=Image.new('RGB',(480,480),'#10141c');dr=ImageDraw.Draw(im)
        for x,y in [(.5,.5),*POS.values(),(.08,.2),(.83,.12),(.42,.79),(.95,.3),(.33,.9)]:
            x=(x+shift)*480;y=(y+shift)*480;dr.ellipse((x-2,y-2,x+2,y+2),fill='#f0f0f0')
        buf=io.BytesIO();im.save(buf,format='JPEG');jpeg='data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()
        overlays=[dict(role='target',label='T '+T,id=T,auid='000-BBQ-676',identity_verified=True,ra_deg=RA,dec_deg=DEC,nx=.5+shift,ny=.5+shift,peak_adu=49000,saturated=True)]
        cands=[]; measurements=[]; checkrow=None
        for q in a:
            id=q['id'];x,y=POS[id];nx,ny=x+shift,y+shift
            # K absent in second frame: no measured position and no highlight.
            lost=(id==check and i==1)
            if lost:
                cands.append(dict(q,status='rejected',reason='MISSING_MEASUREMENT',nx=None,ny=None,peak_adu=None,snr=None));continue
            cands.append(dict(q,nx=nx,ny=ny,peak_adu=49000 if id==BAD else 19000,snr=90))
            measurement=dict(id=id,ra_deg=q['ra_deg'],dec_deg=q['dec_deg'],catalog_mag=MAGS[id],inst_mag=-11.2,calculated_mag=MAGS[id]+.025,merr=.02,saturated=id==BAD,noise_model='BACKGROUND_ONLY_LOWER_LIMIT')
            if id in comps or id==check or id==BAD:
                role='ref' if id in comps else 'check' if id==check else 'saturated'
                overlays.append(dict(role=role,label=id,id=id,identity_verified=True,ra_deg=q['ra_deg'],dec_deg=q['dec_deg'],cat_mag=MAGS[id],nx=nx,ny=ny,peak_adu=19000,saturated=id==BAD))
            if id in comps:measurements.append(measurement)
            if id==check:checkrow=measurement
        jd=2461360.493+i*.01
        frames.append(dict(index=i,filename=f'demo-{i}.fit',jd_mid=jd,mag=8.33,merr=.08,filter='TG',target_id=T,target_ra_deg=RA,target_dec_deg=DEC,target_saturated=True,identity_verified=True,preview_jpeg=jpeg,registration_reference='demo-0.fit',registration=dict(matrix=[1,0,0,1,shift,shift]),frame_shape=[480,480],r_ap_px=4,peak_adu=49000,rejected=False,overlay_stars=overlays,catalogue_candidates=cands,comparisons=measurements,check=checkrow,detected_stars=[dict(nx=.5+shift,ny=.5+shift)],target_location=dict(state='saturated',nx=.5+shift,ny=.5+shift)))
        csv.append(','.join(map(str,[T,'Non-reference star',RA,DEC,2,'/',8.33,.08,100,100,'20s','2026.11.15 23:50:00',jd-.000115741,'','2026.11.15 23:50:20',jd+.000115741,'','true',20,'FITS_VSP',jd,'TG','STD','NO','NO'])))
    return dict(ok=True,meta=dict(object=T,ra_deg=RA,dec_deg=DEC),mode_used='pure_fits_vsp_wcs',wcs_info=dict(solved=True,chartid='SYNTHETIC-DEMO',n_matched=42,rms_arcsec=.8),auto_selection=dict(enabled=True,method='VSP_WCS_SERIES',status='override_rejected' if rejected else 'selected',comparison_ids=comps,check_id=check,requested_check_id=check if revision else None,frames_considered=2,frames_with_full_set=1 if check else 0,candidates=a),frames_read=2,frames_measured=2,frames_accepted=2,frames_processed=2,exportable_count=0,aavso_eligible=False,rejection_summary={'SAT_TARGET':2},frames=frames,csv_text=header+'\n'+'\n'.join(csv),export_csv_text='',observation_metadata=[],bin_minutes=0)

def run(site,flavor,output):
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE') or None,args=['--no-sandbox','--disable-dev-shm-usage'])
        ctx=browser.new_context(viewport={'width':1920,'height':1080});ctx.route('https://**/*',lambda route:route.abort());ctx.route('http://**/*',lambda route:route.abort())
        page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto((site/'index.html').resolve().as_uri(),wait_until='domcontentloaded');page.wait_for_function('!!window.AstroLabCatalogueSelection')
        if page.locator('#btnCloseSplash').is_visible():page.locator('#btnCloseSplash').click()
        if page.locator('#uxgTourSkip').is_visible():page.locator('#uxgTourSkip').click()
        if flavor=='ux':
            assert page.locator('#uxNav-fits').is_visible()
            page.locator('#uxNav-session').click();page.wait_for_function("window.AstroLabUXShell.currentRoute==='session'")
            page.locator('#btnModeProFits').click()
        else:page.locator('#btnModeProFits').click()
        page.evaluate('''([base,replacement,rejected])=>{window.qaCkCalls=[];window.qaDelay=0;window.qaReject=false;window.qaFixtures={base,replacement,rejected};
          window.pywebview={api:{backend_query_aavso_star:async()=>({ok:true,source:'AAVSO VSX api.object',main_id:'W UMa',ra:145.93946,dec:55.95253,identity_retrieved_at:Date.now()/1000,auid:'000-BBQ-676',aliases:[],otype_txt:'EW',vsp_ok:false}),backend_fetch_aavso_light_curve:async()=>({ok:false,hasAavsoData:false,otherObserversPoints:[],userAavsoPoints:[],networkStatus:'error'}),save_store_item:async()=>true,backend_choose_fits_folder:async()=>({ok:true,folder:'synthetic/_sub'}),backend_analyze_fits_folder:async payload=>{
             window.qaCkCalls.push(payload);if(window.qaDelay)await new Promise(r=>setTimeout(r,window.qaDelay));return structuredClone(window.qaReject?rejected:payload.customStars?.auto_check_id?replacement:base);
          }}};
        }''',[fixture(),fixture(C1,1),fixture(C1,1,True)])
        page.locator('#starid').fill('W UMa');page.locator('#obscode').fill('TEST');page.locator('#btnFetchAll').click();page.wait_for_function("window.getAstroLabVerifiedTarget?.()?.id==='W UMa'",timeout=30000)
        def acknowledge():
            for _ in range(6):
                top=page.evaluate('''()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal'],['criticalMismatchModal','btnCritModalClose']].filter(([id])=>{let e=document.getElementById(id);return e?.classList.contains('open')&&e.getClientRects().length}).sort((a,b)=>(parseInt(getComputedStyle(document.getElementById(b[0])).zIndex)||0)-(parseInt(getComputedStyle(document.getElementById(a[0])).zIndex)||0))[0]||null''')
                if not top:break
                page.locator('#'+top[1]).click();page.locator('#'+top[0]).wait_for(state='hidden')
        acknowledge()
        if flavor=='ux':page.locator('#uxStep-1').click()
        page.locator('#btnProSelectFitsFolder').click();page.wait_for_timeout(500)
        print('DEBUG after analysis',page.evaluate('''()=>({calls:window.qaCkCalls.length,result:window.AstroLabProFits._getState().result?.ok,error:window.AstroLabProFits._getState().result?.error,status:document.getElementById('proFitsStatusBanner').textContent,mini:document.getElementById('proCatalogStarsMini')?.hidden,verified:window.getAstroLabVerifiedTarget()})'''),errors,flush=True)
        if output:page.screenshot(path=str(output/f'{flavor}-debug.png'))
        page.wait_for_function("window.qaCkCalls.length===1 && document.getElementById('proCatalogStarsMini').hidden===false")
        assert page.evaluate('window.qaCkCalls[0].customStars===null')
        acknowledge()
        if flavor=='ux':page.locator('#uxStep-2').click()
        mini=page.locator('#proCatalogStarsMini');mini.wait_for(state='visible');assert mini.is_visible() and mini.get_attribute('open') is not None
        def row(panel,role):return page.locator(f'#proCatalogStars{panel} button[data-catalog-role="{role}"]')
        assert row('Mini','C1').get_attribute('data-catalog-id')==C1
        assert row('Mini','K').get_attribute('data-catalog-id')==K
        assert '10.132' in row('Mini','C1').inner_text() and '10.157' in row('Mini','C1').inner_text()
        assert '≥0.020' in row('Mini','C1').inner_text()
        assert 'TG' in row('Mini','C1').inner_text() and '145.20000' in row('Mini','C1').inner_text()
        assert '2/2' in row('Mini','C1').inner_text()
        assert page.locator('#btnProDirectConvertAavso').is_disabled()
        assert page.locator('#proCatalogCheckSelectMini option[value="'+BAD+'"]').is_disabled()
        assert not page.evaluate(f"window.AstroLabProFits.replaceCatalogueCheck('{BAD}')")
        row('Mini','K').click();page.wait_for_function("document.getElementById('proFitsLightboxModal').classList.contains('open')")
        full=page.locator('#proCatalogStarsFull');assert full.is_visible();full.locator('summary').click();assert full.get_attribute('open') is not None
        assert row('Full','K').get_attribute('aria-pressed')=='true';assert page.evaluate("window.AstroLabProFits._getState().lbZoom>=2")
        marker=page.evaluate("window.AstroLabCatalogueSelection.highlight(window.AstroLabProFits._getState().previewFrames[0])")
        assert marker['id']==K and marker['nx']==POS[K][0]
        page.locator('#btnProLbNext').click();assert row('Full','K').is_disabled();assert page.evaluate("window.AstroLabCatalogueSelection.highlight(window.AstroLabProFits._getState().previewFrames[1])===null")
        page.locator('#btnProLbPrev').click();assert row('Full','K').is_enabled()
        row('Full','C1').click();assert row('Full','C1').get_attribute('aria-pressed')=='true'
        # Label all screenshots as a synthetic QA demonstration, never real science.
        shots=[]
        def locale(code):
            page.evaluate("l=>{const s=document.querySelector('#langSelect');s.value=l;s.dispatchEvent(new Event('change',{bubbles:true}));}",code);page.wait_for_timeout(120)
        labels=set()
        opts=page.evaluate("Array.from(document.querySelector('#langSelect').options).map(o=>o.value)")
        for l in opts:
            locale(l);labels.add(full.locator('summary').inner_text())
        assert len(labels)>=8,labels
        for l in ('ru','en'):
            locale(l)
            if output:
                page.evaluate("""()=>{let b=document.getElementById('syntheticQaBanner');if(!b){b=document.createElement('div');b.id='syntheticQaBanner';b.textContent='SYNTHETIC QA DEMONSTRATION • NOT OBSERVATIONAL DATA';b.style.cssText='position:fixed;bottom:2px;left:2px;z-index:999999;background:#ffffd0;color:#111;padding:4px 8px;font:12px sans-serif;pointer-events:none';document.body.append(b);}}""")
            for w,h in [(1920,1080),(1366,768),(1024,768)]:
                page.set_viewport_size({'width':w,'height':h});page.wait_for_timeout(120)
                b=full.bounding_box();assert b and b['width']<=w and b['x']>=-1 and b['y']+b['height']<=h+2,(flavor,w,h,b)
                assert full.evaluate('e=>e.scrollWidth<=e.clientWidth+3'),(flavor,w,h,'horizontal overflow')
                kb=page.locator('#proCatalogCheckSelectFull').bounding_box();assert kb and kb['y']+kb['height']<=b['y']+b['height']+2,(flavor,w,h,'K selector clipped',b,kb)
                if output:
                    p=output/f'{flavor}-ck-full-{l}-{w}x{h}.png';page.screenshot(path=str(p));shots.append(str(p))
        page.set_viewport_size({'width':1920,'height':1080});locale('ru')
        page.locator('#proCatalogCheckSelectFull').select_option(C1);assert page.locator('#proCatalogKGuideFull').inner_text().strip()
        page.locator('#btnProCatalogReplaceKFull').click();page.wait_for_function(f"window.qaCkCalls.length===2 && window.AstroLabProFits._getState().result.auto_selection.check_id==='{C1}'")
        acknowledge()
        assert page.evaluate('window.qaCkCalls[1].customStars')=={'auto_check_id':C1}
        assert row('Full','K').get_attribute('data-catalog-id')==C1
        assert C1 not in page.evaluate('window.AstroLabProFits._getState().result.auto_selection.comparison_ids')
        assert page.locator('#btnProDirectConvertAavso').is_disabled()
        if output:
            p=output/f'{flavor}-ck-replacement-ru.png';page.screenshot(path=str(p));shots.append(str(p))
        page.locator('#btnProCatalogAutomaticKFull').click();page.wait_for_function(f"window.qaCkCalls.length===3 && window.AstroLabProFits._getState().result.auto_selection.check_id==='{K}'")
        acknowledge()
        assert page.evaluate('window.qaCkCalls[2].customStars') is None
        page.locator('#btnCloseProLightbox').click()
        if output:
            mini.scroll_into_view_if_needed();p=output/f'{flavor}-ck-mini-ru.png';page.screenshot(path=str(p));shots.append(str(p))
        # Reanalysis delayed, then next observation clears the current series.
        page.evaluate('window.qaDelay=450');page.locator('#proCatalogCheckSelectMini').select_option(C1);page.locator('#btnProCatalogReplaceKMini').click();page.wait_for_function('window.qaCkCalls.length===4')
        assert page.locator('#btnProCatalogReplaceKMini').is_disabled()
        assert not page.evaluate(f"window.AstroLabProFits.replaceCatalogueCheck('{ALT}')")
        page.evaluate('window.AstroLabProFits.clearObservation()');page.wait_for_timeout(650)
        assert page.evaluate('window.AstroLabProFits._getState().result===null') and not mini.is_visible()
        assert not errors,errors
        print(json.dumps({'flavor':flavor,'locales':len(labels),'native_calls':4,'screenshots':shots,'result':'PASS'},ensure_ascii=False))
        browser.close()

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--site',type=Path);parser.add_argument('--flavor',choices=['classic','ux']);parser.add_argument('--screenshots',type=Path);args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    site=args.site or root/'Source_and_Build/pwa_mobile_and_electron';flavor=args.flavor or ('ux' if (site/'astrolab_ux_shell.js').is_file() else 'classic')
    if args.screenshots:args.screenshots.mkdir(parents=True,exist_ok=True)
    run(site,flavor,args.screenshots)
