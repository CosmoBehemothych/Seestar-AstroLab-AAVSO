"""Regression for alpha.1 user report: tracking vs fixed pixel markers, and safe export."""
import math
from catalog_identity_fixture import with_catalog_fixture
import json
import pathlib
import tempfile
import re
import numpy as np
from run_fits_pro_v160_autotest import ROOT, fpe, loc, _write_synthetic_fits, _add_gaussian_star

def test_registered_manual_sequence():
    # Rectangular Seestar Bayer raw: target, comparison, check, excluded, field landmarks.
    points=np.array([[136,164],[252,92],[314,219],[78,70],[420,101],[75,251],[390,273],[180,55],[220,282],[331,40]],dtype=float)
    peaks=[12500,12500,6250,55000,10000,16000,11000,9500,8000,14000]
    with tempfile.TemporaryDirectory() as td:
        folder=pathlib.Path(td)
        truth=[]
        center=np.array([240,165])
        for i in range(5):
            phi=.025*i
            rot=np.array([[math.cos(phi),-math.sin(phi)],[math.sin(phi),math.cos(phi)]])
            coords=(points-center)@rot.T+center+np.array([6*i,-2*i])
            truth.append(coords)
            img=np.full((330,480),1200.,dtype=np.float32)
            for k,((x,y),peak) in enumerate(zip(coords,peaks)):
                if k==0 and i==3:continue # deliberately absent target
                _add_gaussian_star(img,x,y,peak if k!=0 or i!=4 else 55000,2.4)
            if i==2: # distractor does not prevent matching independent field landmarks
                _add_gaussian_star(img,210,210,22000,2.4)
            _write_synthetic_fits(folder/f'f{i}.fit',img.astype(np.uint16),{'FILTER':"'IRCUT'",'DATE-OBS':f"'2026-11-16T01:0{i}:00'",'DATE-EXP':f"'2026-11-16T01:0{i}:20'"})
        res=fpe.analyze_fits_folder(folder,generate_previews=True,use_vsp_wcs=False,ignore_csv=True)
        assert res['registration_reference']=='f0.fit'
        for i,f in enumerate(res['frames']):
            assert f['registration'], (i,f['registration'])
            M=f['registration']['matrix']
            mapped=np.array([fpe.map_registered_xy(M,x/480,y/330) for x,y in points])*[480,330]
            assert np.max(np.linalg.norm(mapped-truth[i],axis=1))<2.5,(i,mapped,truth[i])
            assert len(f['detected_stars'])>=4
        def rec(i,**kw):
            return dict(nx=points[i,0]/480,ny=points[i,1]/330,**kw)
        target=rec(0,name='TEST VAR',id='TEST VAR',ra_deg=150.,dec_deg=55.,identity_verified=True)
        comp=rec(1,id='000-AAA-001',ra_deg=150.1,dec_deg=55.1,catalog_mag=10.,identity_verified=True)
        check=rec(2,id='000-AAA-002',ra_deg=150.2,dec_deg=55.1,catalog_mag=10.7526,identity_verified=True)
        custom={'reference_frame':'f0.fit','target':target,'comps':[comp],'check':check,'excluded':[rec(3)]}
        # Independent synthetic catalogue target, separate from the manual click.
        independent_catalog=dict(name='TEST VAR',id='TEST VAR',ra_deg=150.,dec_deg=55.,verified=True)
        opts=dict(generate_previews=False,use_vsp_wcs=False,custom_stars=custom,target_catalog=independent_catalog,gain_e_per_adu=.16)
        result=fpe.analyze_fits_folder(folder,**opts)
        assert result['ok']
        for i,f in enumerate(result['frames'][:3]):
            assert f['peak_adu']>0 and abs(f['mag']-10)<.035,f
            assert np.linalg.norm(np.array([f['target_nx']*480,f['target_ny']*330])-truth[i][0])<2
            assert any(q['role']=='excluded' for q in f['overlay_stars'])
        assert result['frames'][3]['mag'] is None,'Missing target must not jump to another star'
        assert result['frames'][4]['target_saturated'] and not result['frames'][4]['aavso_eligible']
        assert result['exportable_count']==3,result['rejection_summary']
        assert fpe.analyze_fits_folder(folder,**dict(opts,custom_stars=dict(custom,target=None)))['error']=='CUSTOM_TARGET_REQUIRED'
        wrong=fpe.analyze_fits_folder(folder,**dict(opts,custom_stars=dict(custom,reference_frame='different.fit')))
        assert wrong['exportable_count']==0 and 'FIELD_REGISTRATION_FAILED' in wrong['rejection_summary']
        # A first cloud-covered image must not defeat registration of later clean
        # images. This frame is not assigned any arbitrary transform.
        _write_synthetic_fits(folder/'f-1.fit',np.full((330,480),1200,dtype=np.uint16),
            {'FILTER':"'IRCUT'",'DATE-OBS':"'2026-11-16T00:59:00'",'DATE-EXP':"'2026-11-16T00:59:20'"})
        cloud=fpe.analyze_fits_folder(folder,**opts)
        assert cloud['registration_reference']=='f0.fit'
        assert cloud['frames'][0]['registration'] is None
        assert 'FIELD_REGISTRATION_FAILED' in cloud['frames'][0]['reject_reasons']
        assert cloud['frames'][1]['registration'] is not None
        assert cloud['exportable_count']==3
    print('MANUAL_TRACKING_BACKEND_PASS: 5 frames, shift + rotation, missing target, saturation, exclusion, wrong reference')

def test_player_ui():
    base=ROOT/'Source_and_Build/pwa_mobile_and_electron'
    html=(base/'index.html').read_text(encoding='utf-8')
    css=(base/'astrolab_styles.css').read_text(encoding='utf-8')
    tpl=(base/'astrolab_view_template.js').read_text(encoding='utf-8')
    js=(base/'astrolab_engine_bridge.js').read_text(encoding='utf-8')
    bundled=re.sub(r'<link[^>]+astrolab_styles\.css[^>]*>',lambda m:f'<style>{css}</style>',html)
    bundled=re.sub(r'<script[^>]+astrolab_view_template\.js[^>]*></script>',lambda m:f'<script>{tpl}</script>',bundled)
    bundled=re.sub(r'<script[^>]+astrolab_engine_bridge\.js[^>]*></script>',lambda m:f'<script>{js}</script>',bundled)
    test=r"""
(async()=>{
 const $=id=>document.getElementById(id);
 $('splashModal')?.remove();$('btnModeProFits').click();
 const base={index:0,registration_reference:"f0.fit",frame_shape:[600,400],r_ap_px:4,peak_adu:0,rejected:true,reject_reasons:["NO_TARGET_FLUX"],overlay_stars:[],
  detected_stars:[{nx:.2,ny:.3},{nx:.6,ny:.7},{nx:.7,ny:.2},{nx:.33,ny:.6}], registration:{matrix:[1,0,0,1,0,0]}};
 const moved={...base,index:1,detected_stars:[{nx:.3,ny:.25},{nx:.7,ny:.65},{nx:.8,ny:.15},{nx:.43,ny:.55}],registration:{matrix:[1,0,0,1,.1,-.05]}};
 const res={ok:true,meta:{object:"W UMa"},frames_read:2,frames_measured:0,exportable_count:0,aavso_eligible:false,rejection_summary:{NO_TARGET_FLUX:2,UNVERIFIED_TARGET_IDENTITY:2},frames:[base,moved]};
 const app=window.AstroLabProFits;
 app.renderResult(res);
 const state=app._getState(),canvas=$("proFitsCanvas");
 canvas.width=400;canvas.height=600;
 const rect=()=>canvas.getBoundingClientRect();
 function click(x,y){
   const r=rect(),scale=Math.min(r.width/canvas.width,r.height/canvas.height);
   canvas.dispatchEvent(new MouseEvent("click",{bubbles:true,clientX:r.left+(r.width-canvas.width*scale)/2+x*canvas.width*scale,clientY:r.top+(r.height-canvas.height*scale)/2+y*canvas.height*scale}));
 }
 $("chkProStabilizeAnim").checked=false;
 app.drawFrame(1);
 $("proFitsClickRole").value="target";click(.3,.25);
 $("proFitsClickRole").value="comp";click(.7,.65);
 $("proFitsClickRole").value="check";click(.8,.15);
 $("proFitsClickRole").value="exclude";click(.43,.55);
 const tracks=app._buildCustomOverlayList(base), movedTracks=app._buildCustomOverlayList(moved);
 const canonical=Math.abs(tracks.find(q=>q.role==="target")?.nx-.2)<.01&&Math.abs(movedTracks.find(q=>q.role==="target")?.nx-.3)<.01;
 const fourRoles=tracks.length===4&&movedTracks.length===4;
 $("chkProStabilizeAnim").checked=true;
 const offsets=app._getStabilizeOffset(moved,400,600);
 const stabilized=Math.abs(offsets.dx+40)<.001&&Math.abs(offsets.dy-30)<.001;
 $("btnProRemoveStar").click();
 click(.2,.3);
 const removedTarget=state.customStars.target===null&&$("btnProApplyCustomStars").disabled;
 $("btnProClearSelections").click();
 const cleared=state.customStars.comps.length===0&&state.customStars.check===null&&state.customStars.excluded.length===0;
 $("chkCalibrationGuardInlineConfirm").checked=true;
 $("chkCalibrationGuardInlineConfirm").dispatchEvent(new Event("change",{bubbles:true}));
 const exportBlocked=$("btnConvert").disabled;
 const plainNotice=$("proFitsStatusBanner").querySelector("details")!==null&&!$("proFitsStatusBanner").querySelector("strong").textContent.includes("NO_TARGET_FLUX");
 // Test the softer review lock with an otherwise eligible dataset. Review can
 // lift only this lock, not the independent scientific-source gate.
 $("obscode").value="TEST";$("starid").value="W UMa";$("ra").value="145.939";$("dec").value="55.953";
 await window.qaVerifyCatalogue("W UMa",145.939,55.953,"000-BBQ-676");
 const csv="Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Source,JD Mid\nW UMa,Non-reference star,145.939,55.953,1,/,10.0370,0.0040,100,100,20s,2026.11.16 00:31:50,2461360.522044,,2026.11.16 00:32:10,2461360.522276,,true,300,FITS_VSP,2461360.522160";
 window.registerAstroLabFitsDataset({...res,export_csv_text:csv,csv_text:csv,observation_metadata:[{aavso_eligible:true}]});
 window.AstroLabCalibrationGuard.evaluateFromCsvText(csv,"test.csv");
 const reviewLocked=window.AstroLabCalibrationGuard.isLocked()&&$("btnConvert").disabled;
 $("chkCalibrationGuardInlineConfirm").checked=true;
 $("chkCalibrationGuardInlineConfirm").dispatchEvent(new Event("change",{bubbles:true}));
 const reviewCleared=!window.AstroLabCalibrationGuard.isLocked()&&!$("btnConvert").disabled;
 const notices=new Set();
 for(const lang of ["en","ru","es","de","fr","zh","cs","ber"]){
   document.documentElement.lang=lang;
   app.renderResult(res);
   notices.add($("proFitsStatusBanner").querySelector("li").textContent);
 }
 const allLocales=notices.size===8;
 return JSON.stringify({canonical,fourRoles,stabilized,removedTarget,cleared,exportBlocked,plainNotice,reviewLocked,reviewCleared,allLocales});
})()
"""
    result=json.loads(loc.eval_in_browser(with_catalog_fixture(bundled),test,port=9297,await_promise=True,wait_ms=1200))
    assert all(result.values()),result
    print('MANUAL_TRACKING_UI_PASS',result)

if __name__=='__main__':
    test_registered_manual_sequence()
    test_player_ui()
