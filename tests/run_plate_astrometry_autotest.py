"""PRO target-location regression: raw Seestar FITS, no CSV, no network keys."""
import pathlib
import re
import json
import tempfile
from unittest.mock import patch
import numpy as np
from run_fits_pro_v160_autotest import ROOT, loc, fpe, _write_synthetic_fits, _add_gaussian_star
import plate_astrometry as pa


def sky_from_pixel(xy, crpix, cd, ra0, dec0):
    """Independent inverse TAN; green centres correspond to full pixels 2*x + .5."""
    q=(np.asarray(xy)*2+.5+1-crpix)@cd.T
    xi,eta=np.radians(q).T
    a=np.radians(ra0);d=np.radians(dec0)
    ra=(a+np.arctan2(xi,np.cos(d)-eta*np.sin(d)))
    dec=np.arctan2(np.sin(d)+eta*np.cos(d),np.hypot(np.cos(d)-eta*np.sin(d),xi))
    return np.column_stack((np.degrees(ra)%360,np.degrees(dec)))


def test_plate_search():
    rng=np.random.default_rng(42)
    shape=(360,480)
    scale=2*206.265*2.9/160
    scale_deg=scale/7200
    ra0,dec0=359.98,55.
    cd=np.array([[-scale_deg,0.],[0.,scale_deg]])
    crpix=np.array([480.,360.])
    points=np.array([[65,62],[420,53],[360,280],[95,260],[265,110],[230,310],[340,150],[80,155],[430,200],[130,310],[185,42],[270,248],[145,205],[320,45],[230,205],[390,340]],dtype=float)
    sky=sky_from_pixel(points,crpix,cd,ra0,dec0)
    refs=[dict(ra=a,dec=d,mag=9+i*.1,id=f'gaia{i}') for i,(a,d) in enumerate(sky)]
    target=refs[4]
    cat=dict(name='TEST VAR',ra=target['ra'],dec=target['dec'],verified=True)
    label_refs=[dict(auid=f'000-AAA-{i:03d}',label=str(100+i),ra=refs[i]['ra'],dec=refs[i]['dec'],vmag=10.,vmag_error=.01,bv=.5) for i in [3,6,9]]
    hdr=dict(CTYPE1="'RA---TAN'",CTYPE2="'DEC--TAN'",CRVAL1=str(ra0),CRVAL2=str(dec0),CRPIX1=str(crpix[0]),CRPIX2=str(crpix[1]),CD1_1=str(cd[0,0]),CD1_2='0',CD2_1='0',CD2_2=str(cd[1,1]),RADESYS="'ICRS'")
    with tempfile.TemporaryDirectory() as td:
        folder=pathlib.Path(td)
        for i in range(4):
            img=np.full((720,960),1200.,dtype=np.float32)
            for k,(x,y) in enumerate(points):
                if i==2 and k==4:continue
                _add_gaussian_star(img,2*x+.5,2*y+.5,55000 if i==3 and k==4 else 15000-k*350,sigma=2.6)
            # Frame 0 is good WCS, frame 1 deliberately wrong WCS; matcher must recover.
            cards=dict(hdr,FILTER="'IRCUT'",**{"DATE-OBS":f"'2026-11-16T01:0{i}:00'","DATE-EXP":f"'2026-11-16T01:0{i}:20'"})
            if i==1:cards["CRPIX1"]="570"
            _write_synthetic_fits(folder/f'f{i}.fit',img.astype(np.uint16),cards)
        with patch.object(fpe.pa,"catalogue",return_value=refs),patch.object(fpe,"fetch_aavso_vsp_stars",return_value={"chartid":"TESTCHART","stars":label_refs}):
            r=fpe.analyze_fits_folder(folder,ignore_csv=True,generate_previews=False,target_catalog=cat)
        assert r['ok'],r
        found=[f['target_location'] for f in r['frames']]
        assert [f['state'] for f in found]==["found","found","position_only","saturated"],found
        assert found[0]["method"]=="FITS_WCS" and found[1]["method"]!="FITS_WCS",found
        for f in found:
            assert np.linalg.norm(np.array([f['nx']*shape[1],f['ny']*shape[0]])-points[4])<2.3,f
        assert not r['frames'][2]['identity_verified'] and not r['frames'][2]['aavso_eligible']
        assert not r['frames'][3]['aavso_eligible']
        assert any(z['identity_verified'] and z['auid'] in [s['auid'] for s in label_refs] and z['cat_mag']==10 for z in r['frames'][0]['overlay_stars'])
        # Missing catalogue or disabled solve must not claim any sky-coordinate target,
        # even though a header points at the star.
        with patch.object(fpe.pa,"catalogue",return_value=None),patch.object(fpe,"fetch_aavso_vsp_stars",return_value=None):
            outage=fpe.analyze_fits_folder(folder,ignore_csv=True,generate_previews=False,target_catalog=cat)
        assert all(q['target_location']['reason']=="CATALOGUE_UNAVAILABLE" and 'nx' not in q['target_location'] for q in outage['frames'])
        assert outage['exportable_count']==0
        with patch.object(fpe.pa,"catalogue",return_value=refs),patch.object(fpe,"fetch_aavso_vsp_stars",return_value=None):
            uncal=fpe.analyze_fits_folder(folder,ignore_csv=True,generate_previews=False,target_catalog=cat)
        assert uncal['target_search']['found']==2 and uncal['exportable_count']==0
        assert all('NO_CATALOG_ZERO_POINT' in q['export_blockers'] for q in uncal['frames'])
        disabled=fpe.analyze_fits_folder(folder,ignore_csv=True,generate_previews=False,use_vsp_wcs=False,target_catalog=cat)
        assert all('nx' not in q['target_location'] for q in disabled['frames'])
    # Direct solve for a rotated, mirrored and shifted field without any header.
    theta=.35
    matrix=np.array([[np.cos(theta),np.sin(theta)],[np.sin(theta),-np.cos(theta)]])
    truth=(points-[240,180])@matrix+[245,180]
    detections=[dict(x=x,y=y,snr=100,saturated=False,flux=20000-i*500) for i,(x,y) in enumerate(truth)]
    sol=pa.solve_pattern(detections,refs,ra0,dec0,scale,shape)
    assert sol and np.max(np.linalg.norm(sol['project'](sky)-truth,axis=1))<.1,sol
    corrupt=[dict(x=x,y=y,snr=100,saturated=False,flux=1000-i) for i,(x,y) in enumerate(rng.uniform([25,25],[450,330],size=(16,2)))]
    assert pa.solve_pattern(corrupt,refs,ra0,dec0,scale,shape) is None
    print("PLATE_ASTROMETRY_PASS: TAN + independent validation + mirrored/rotated solve + missing/saturated target + no catalogue / no calibration / no guess")


def test_target_search_ui():
    path=ROOT/"Source_and_Build/pwa_mobile_and_electron"
    html=(path/"index.html").read_text(encoding="utf-8")
    css=(path/"astrolab_styles.css").read_text(encoding="utf-8")
    tpl=(path/"astrolab_view_template.js").read_text(encoding="utf-8")
    eng=(path/"astrolab_engine_bridge.js").read_text(encoding="utf-8")
    html=re.sub(r'<link[^>]+astrolab_styles\.css[^>]*>',lambda m:f"<style>{css}</style>",html)
    html=re.sub(r'<script[^>]+astrolab_view_template\.js[^>]*></script>',lambda m:f"<script>{tpl}</script>",html)
    html=re.sub(r'<script[^>]+astrolab_engine_bridge\.js[^>]*></script>',lambda m:f"<script>{eng}</script>",html)
    result=json.loads(loc.eval_in_browser(html,r'''
(async()=>{
 const $=id=>document.getElementById(id);
 $('splashModal')?.remove();$('btnModeProFits').click();
 const common={registration:{matrix:[1,0,0,1,0,0]},r_ap_norm:.015,overlay_stars:[],rejected:true,reject_reasons:["NO_TARGET_FLUX"]};
 const found={...common,target_location:{state:"found",reason:"TARGET_FOUND",nx:.3,ny:.6}};
 const expected={...common,target_location:{state:"position_only",reason:"NO_UNAMBIGUOUS_TARGET_DETECTION",nx:.3,ny:.6}};
 const absent={...common,target_location:{state:"not_found",reason:"CATALOGUE_UNAVAILABLE"}};
 const app=window.AstroLabProFits;
 app.renderResult({ok:true,meta:{object:"W UMa"},frames_read:3,frames_measured:0,exportable_count:0,aavso_eligible:false,rejection_summary:{NO_TARGET_FLUX:3},frames:[found,expected,absent]});
 const codes=[];
 for (const lang of ["en","ru","es","de","fr","zh","cs","ber"]) {
   document.documentElement.lang=lang;
   app.drawFrame(2);
   codes.push($("proTargetSearchMini").querySelector("[data-location-status]").textContent);
 }
 const translated=new Set(codes).size===8;
 app.drawFrame(1);
 const center=$("proTargetSearchMini").querySelector("[data-location-center]");
 const enabled=!center.disabled;
 center.click();
 const full=$("proFitsLightboxModal").classList.contains("open")&&app._getState().lbZoom>=2;
 app.drawFrame(2);
 const disabled=center.disabled&&$("proTargetSearchFull").querySelector("[data-location-center]").disabled;
 const chart=$("proTargetSearchMini").querySelector("[data-location-chart]").href;
 const chartCorrect=chart.includes("aavso.org/vsp")&&chart.includes("W%20UMa");
 return JSON.stringify({translated,enabled,full,disabled,chartCorrect,exportBlocked:$("btnConvert").disabled});
})()
''',port=9308,await_promise=True,wait_ms=1200))
    assert all(result.values()),result
    print("TARGET_SEARCH_UI_PASS",result)


if __name__=="__main__":
    test_plate_search()
    test_target_search_ui()
