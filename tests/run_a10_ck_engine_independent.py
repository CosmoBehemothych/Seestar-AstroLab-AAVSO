#!/usr/bin/env python3
'''Independent synthetic real FITS and validated WCS.
No network calls/uploads; external catalogue fixture replaces only transport.
No user-provided observation is needed.
'''
import argparse, json, os, sys, tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
def configure(engine_dir):
    global F,PA
    sys.path.insert(0,str(Path(engine_dir).resolve()));import fits_photometry_engine as F;import plate_astrometry as PA
results=[]
def check(name,fn):
    try:out=fn();status='PASS';ev=out or 'assertions satisfied'
    except Exception as e:status='FAIL';ev=str(e)
    results.append(dict(case=name,status=status,evidence=ev));print(json.dumps(results[-1],default=str,ensure_ascii=False),flush=True)
def require(v,msg):
    if not v:raise AssertionError(str(msg))
RA,DEC=100.,20.;sz=256;full=sz*2;scale=2.;pix=scale*250/(206.265*2)
header={'SIMPLE':'T','BITPIX':16,'NAXIS':2,'NAXIS1':full,'NAXIS2':full,'BZERO':32768,'BSCALE':1,'BAYERPAT':'GRBG','XPIXSZ':pix,'FOCALLEN':250,'EXPTIME':20,'STACKCNT':1,'GAIN':200,'FILTER':'IRCUT','E_PER_ADU':1.2,'TIMESYS':'UTC','CTYPE1':'RA---TAN','CTYPE2':'DEC--TAN','RADESYS':'ICRS','CUNIT1':'deg','CUNIT2':'deg','CRVAL1':RA,'CRVAL2':DEC,'CRPIX1':full/2+.5,'CRPIX2':full/2+.5,'CD1_1':-scale/7200,'CD1_2':0,'CD2_1':0,'CD2_2':scale/7200,'OBJECT':'QA Synthetic','TELESCOP':'Seestar S50 QA'}
# Known positions and nominal reference V magnitudes. Magnitudes are synthetic.
xy=np.array([[45,43],[85,37],[128,32],[174,43],[214,38],[42,102],[212,100],[39,171],[83,202],[144,210],[210,188]],float);mags=np.array([9.8,10.05,10.2,10.4,10.6,10.75,10.9,11.0,11.15,11.2,11.4]);center=np.array([sz/2-.5,sz/2-.5]);coords=np.column_stack([RA-(xy[:,0]-center[0])*scale/3600/np.cos(np.deg2rad(DEC)),DEC+(xy[:,1]-center[1])*scale/3600]);refs=[dict(auid=f'QA-C{i:02}',label=str(i),ra=float(ra),dec=float(dec),vmag=float(m),vmag_error=.01,bv=.6) for i,((ra,dec),m) in enumerate(zip(coords,mags),1)];target={'id':'QA Synthetic','name':'QA Synthetic','ra_deg':RA,'dec_deg':DEC,'verified':True,'auid':'QA-T'}
def card(k,v):
    raw= str(v) if not isinstance(v,str) or v=='T' else "'"+v+"'"
    return f'{k:<8}= {raw:>20}'[:80].ljust(80)
def fits(path,frame,drop=(),sat=False,missing_target=False,scale_overrides=None):
    hdr=dict(header);hdr['JD-OBS']=2461000.1+frame*30/86400
    project=PA.header_projection({k:str(v) for k,v in hdr.items()},scale,True,(sz,sz));positions=project(coords)
    yy,xx=np.mgrid[:sz,:sz];image=np.full((sz,sz),800.,dtype=float)+np.random.default_rng(frame).normal(0,2,(sz,sz))
    for i,((x,y),mag) in enumerate(zip(positions,mags),1):
        if i in drop:continue
        amp=12000*10**(-.4*(mag-10))*(scale_overrides or {}).get(i,1);image+=amp*np.exp(-((xx-x)**2+(yy-y)**2)/(2*1.25**2))
    if not missing_target:
        x,y=project(np.array([[RA,DEC]]))[0];amp=65000 if sat else 9500;image+=amp*np.exp(-((xx-x)**2+(yy-y)**2)/(2*1.25**2))
    image=np.clip(np.repeat(np.repeat(image,2,axis=0),2,axis=1),0,65535);payload=(np.rint(image)-32768).astype('>i2').tobytes();h=(''.join(card(k,v) for k,v in hdr.items())+'END'.ljust(80)).encode();h+=b' '*((-len(h))%2880);payload+=b'\0'*((-len(payload))%2880);path.write_bytes(h+payload)
def run(folder,manual=None,geometry=True,use_catalog=True,vsp_override=None):
    # Geometry is full external source, not a mock of solve/measure/select.
    gaia=[dict(ra=x['ra'],dec=x['dec'],mag=x['vmag']) for x in refs]
    with patch.object(F,'fetch_aavso_vsp_stars',return_value={'chartid':'QA-VSP','stars':refs if vsp_override is None else vsp_override} if use_catalog else None),patch.object(PA,'catalogue',return_value=gaia if geometry else []),patch.object(PA,'astap_header',return_value=None):
        return F.analyze_fits_folder(folder,ignore_csv=True,use_vsp_wcs=True,target_catalog=target,custom_stars=({'auto_check_id':manual} if manual else None),generate_previews=False,gain_e_per_adu=1.2)
def summary(r):
    a=r.get('auto_selection',{});return {k:a.get(k) for k in ('status','comparison_ids','check_id','requested_check_id','frames_considered','frames_with_full_set')}|{k:r.get(k) for k in ('ok','exportable_count','aavso_eligible','mode_used')}
def good_selection(r):
    a=r.get('auto_selection') or {};require(a.get('status')=='selected',summary(r));C=a.get('comparison_ids',[]);K=a.get('check_id');require(len(C)>=2 and len(C)==len(set(C)) and K and K not in C,(C,K));require(r.get('exportable_count',0)>0,summary(r));
    for o in r.get('observations',[]):
        if o.get('aavso_eligible'):
            ids=[x.get('id') for x in o.get('comparisons',[])];require(set(ids)<=set(C) and o.get('check',{}).get('id')==K and K not in ids and o.get('filter')=='TG' and o.get('identity_verified'),{k:o.get(k) for k in ('filter','identity_verified','comparisons','check')})
    for f in r.get('frames',[]):
        for c in f.get('catalogue_candidates',[]):
            if c.get('nx') is not None:require(0<=c['nx']<=1 and 0<=c['ny']<=1,c)
    return summary(r)
def main():
    p=argparse.ArgumentParser();p.add_argument('--engine-dir',required=True);p.add_argument('--out',default='a10-ck-independent.json');p.add_argument('--baseline',action='store_true');args=p.parse_args();configure(args.engine_dir)
    with tempfile.TemporaryDirectory() as td:
        folder=Path(td)
        for i in range(5):fits(folder/f'f{i}.fit',i)
        clean=run(folder);print('CK_CLEAN_SUMMARY',summary(clean),'REASONS',[(f.get('export_reasons'),f.get('valid_refs'),f.get('target_saturated'),f.get('kname'),f.get('fwhm_arcsec'),f.get('peak_adu')) for f in clean.get('frames',[])],flush=True);check('ck-real-synthetic-auto-verified-disjoint',lambda:good_selection(clean))
        a=clean.get('auto_selection') or {};C=a.get('comparison_ids',[]);K=a.get('check_id');cand=a.get('candidates',[])
        alternate=next((x.get('id') for x in cand if x.get('status') in ('eligible','comparison') and x.get('id')!=K),None)
        def replacement():
            require(alternate,'no candidate for independent manual replacement');r=run(folder,alternate);good_selection(r);q=r['auto_selection'];require(q.get('check_id')==alternate and alternate not in q.get('comparison_ids',[]) and q.get('requested_check_id')==alternate,summary(r));return summary(r)
        check('ck-manual-replacement-never-overlaps-C',replacement)
        def wrong():
            r=run(folder,'QA-NOT-IN-CATALOG');require(not r.get('aavso_eligible') and not r.get('exportable_count') and (r.get('auto_selection') or {}).get('status')=='override_rejected',summary(r));return summary(r)
        check('ck-unknown-manual-candidate-fails-closed',wrong)
        def no_catalog():
            r=run(folder,use_catalog=False,geometry=False);require(not r.get('aavso_eligible') and not r.get('exportable_count'),summary(r));return summary(r)
        check('ck-no-verified-catalogue-fails-closed',no_catalog)
        def ambiguous_catalogue():
            duplicate=dict(refs[0],auid='QA-BLEND');r=run(folder,vsp_override=[*refs,duplicate]);a=r.get('auto_selection') or {};bad={'QA-C01','QA-BLEND'};selected=set(a.get('comparison_ids',[]))|{a.get('check_id')};require(not bad&selected,summary(r));q={x.get('id'):x for x in a.get('candidates',[])};require(all(q.get(k,{}).get('status')=='rejected' for k in bad),{k:q.get(k) for k in bad});
            for f in r.get('frames',[]):
                ambiguous=[x for x in f.get('catalogue_candidates',[]) if x.get('id') in bad];require(all(x.get('nx') is None and x.get('ny') is None for x in ambiguous) and not any(x.get('id') in bad for x in f.get('overlay_stars',[])),ambiguous)
            rejected=run(folder,'QA-BLEND',vsp_override=[*refs,duplicate]);require(not rejected.get('exportable_count') and (rejected.get('auto_selection') or {}).get('status')=='override_rejected',summary(rejected));return summary(r)
        check('ck-ambiguous-catalogue-no-fabricated-pixels-or-K',ambiguous_catalogue)
        def one_frame():
            with tempfile.TemporaryDirectory() as single:
                path=Path(single);fits(path/'only.fit',0);r=run(path);require(not r.get('exportable_count') and not r.get('aavso_eligible'),summary(r));return summary(r)
        check('ck-single-frame-known-gain-still-not-repeatability-verified',one_frame)
        def missing_k():
            require(K and K.startswith('QA-C'),'selected K unavailable');i=int(K.split('QA-C')[-1]);fits(folder/'f2.fit',2,drop=(i,));r=run(folder,K);q=r.get('auto_selection') or {};require(q.get('check_id')==K or q.get('status')=='override_rejected',summary(r));frames=r.get('frames',[]);require(r.get('exportable_count',0)<=4 and any(not f.get('aavso_eligible',False) for f in frames),summary(r));require(all(o.get('check',{}).get('id')==K for o in r.get('observations',[]) if o.get('aavso_eligible')),summary(r));fits(folder/'f2.fit',2);return summary(r)
        check('ck-missing-selected-K-never-silent-replacement',missing_k)
        def unstable_k():
            require(K and K.startswith('QA-C'),'selected K unavailable');i=int(K.split('QA-C')[-1]);
            # K observed to vary over three frames, while all C measurements remain fixed.
            for f,mul in enumerate((1.,1.35,.67,1.4,1.)):fits(folder/f'f{f}.fit',f,scale_overrides={i:mul})
            r=run(folder,K);q=r.get('auto_selection') or {};require(not r.get('exportable_count') and not r.get('aavso_eligible'),summary(r));require(q.get('check_id')==K or q.get('status')=='override_rejected',summary(r));auto=run(folder);require((auto.get('auto_selection') or {}).get('check_id')==K and not auto.get('exportable_count'),summary(auto));return {'manual':summary(r),'automatic':summary(auto)}
        check('ck-unstable-K-blocked-not-cherry-picked',unstable_k)
        for i in range(5):fits(folder/f'f{i}.fit',i,missing_target=True)
        absent=run(folder);check('ck-no-detected-target-no-science-export',lambda:require(not absent.get('aavso_eligible') and not absent.get('exportable_count') and all(not f.get('identity_verified',False) for f in absent.get('frames',[])),summary(absent)))
        for i in range(5):fits(folder/f'f{i}.fit',i,sat=True)
        saturated=run(folder);check('ck-saturated-synthetic-target-blocked',lambda:require(not saturated.get('aavso_eligible') and not saturated.get('exportable_count') and any(x.get('target_saturated') for x in saturated.get('frames',[])),summary(saturated)))
    Path(args.out).write_text(json.dumps(results,default=str,indent=2));sys.exit(0 if args.baseline or not any(x['status']=='FAIL' for x in results) else 1)

if __name__=='__main__':main()
