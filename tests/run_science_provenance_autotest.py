"""Scientific provenance regression: no network or private observations required."""
import csv
import pathlib
import tempfile
from io import StringIO
import numpy as np
from run_fits_pro_v160_autotest import _write_synthetic_fits, _add_gaussian_star, fpe
from csv_schema import same_star_id, select_target_candidate, validate_frame_timing


def test_scientific_provenance():
    assert same_star_id('W Ursae Majoris','W UMa')
    assert not same_star_id('W UMi','W UMa')
    near={'name':'','ra':145.9387,'dec':55.9527}
    far={'name':'','ra':146.,'dec':55.95275}
    assert select_target_candidate([near,far],'W UMa',145.9387,55.95275)==near
    assert select_target_candidate([near,far],'') is None
    assert select_target_candidate([dict(near,name='W UMi')],'W UMa',145.9387,55.95275) is None
    assert select_target_candidate([near,dict(near,ra=145.93871)],'W UMa',145.9387,55.95275) is None
    assert not validate_frame_timing(2461000.,2460999.,20.)['valid']
    assert abs(validate_frame_timing(2461000.,None,20.)['jdMidEffective']-2461000.-10/86400)<1e-8
    assert fpe._fits_time({'EXPSTART':'61360.123'},(),('EXPSTART',))==2461360.623
    with tempfile.TemporaryDirectory() as td:
        folder=pathlib.Path(td)
        for i,peak in enumerate((12000,55000)):
            img=np.full((240,240),1200.,dtype=np.float32)
            _add_gaussian_star(img,120.,120.,peak,2.4)
            _add_gaussian_star(img,180.,60.,12000.,2.4)
            _write_synthetic_fits(folder/f'f{i}.fit',img.astype(np.uint16),{'FILTER':"'IRCUT'",'DATE-OBS':f"'2026-11-16T01:0{i}:00'",'DATE-EXP':f"'2026-11-16T01:0{i}:20'"})
        target={'name':'TEST VAR','id':'TEST VAR','ra_deg':150.,'dec_deg':55.,'identity_verified':True,'nx':.5,'ny':.5}
        comparison={'id':'000-AAA-001','ra_deg':150.1,'dec_deg':55.1,'catalog_mag':10.,'identity_verified':True,'nx':.75,'ny':.25}
        opts=dict(generate_previews=False,use_vsp_wcs=False,target_catalog=target,custom_stars={'target':target,'comps':[comparison]},gain_e_per_adu=.16)
        untrusted=fpe.analyze_fits_folder(folder,**dict(opts,target_catalog=None))
        assert untrusted['exportable_count']==0,untrusted['rejection_summary']
        assert all(not f['identity_verified'] for f in untrusted['frames'])
        r=fpe.analyze_fits_folder(folder,**opts)
        assert r['ok'],r
        assert r['aavso_eligible'] and r['exportable_count']==1,r['rejection_summary']
        assert r['frames'][1]['target_saturated'] and not r['frames'][1]['aavso_eligible']
        assert 'SAT_TARGET' in r['frames'][1]['export_reasons']
        row=r['observation_metadata'][0]
        assert row['cname']=='000-AAA-001' and abs(row['mag']-10)<.02 and row['merr']>0
        assert row['filter']=='TG' and not row['transformed']
        export=list(csv.DictReader(StringIO(r['export_csv_text'])))
        assert len(export)==1 and export[0]['Export Eligible']=='YES'
        assert len(list(csv.DictReader(StringIO(r['csv_text']))))==2
        unknown_gain=fpe.analyze_fits_folder(folder,**dict(opts,gain_e_per_adu=None))
        assert unknown_gain['exportable_count']==0
        assert 'UNCERTAINTY_UNVERIFIED_GAIN_AND_CHECK_REPEATABILITY' in unknown_gain['rejection_summary']
        unknown_id=fpe.analyze_fits_folder(folder,**dict(opts, custom_stars={'target':target,'comps':[dict(comparison,id='C1')]}))
        assert unknown_id['exportable_count']==0
        # Temporary owner-approved TG-only policy: fail before calculating
        # rather than returning apparently valid V or silently relabelling it TG.
        for comps in ([comparison], [comparison,dict(comparison,id='000-AAA-002',nx=.25,ny=.75)]):
            for verified in (False, True):
                colour_opts=dict(opts,custom_stars={'target':target,'comps':comps},
                                 color_coeff_tg=.1,target_bv=.4,color_calibration_verified=verified)
                result=fpe.analyze_fits_folder(folder,**colour_opts)
                assert not result['ok'] and result['errorCode']=='V_TRANSFORM_TEMPORARILY_DISABLED',result
                assert not result.get('export_csv_text') and not result.get('csv_text')
        checked_zero=fpe.analyze_fits_folder(folder,**dict(opts,color_calibration_verified=True,color_coeff_tg=0.))
        assert not checked_zero['ok'] and checked_zero['errorCode']=='V_TRANSFORM_TEMPORARILY_DISABLED'
        reset_tg=fpe.analyze_fits_folder(folder,**dict(opts,color_coeff_tg=0.,color_calibration_verified=False))
        assert reset_tg['export_csv_text']==r['export_csv_text']
        assert reset_tg['observation_metadata']==r['observation_metadata']
        binned=fpe.analyze_fits_folder(folder,**dict(opts,bin_minutes=5.))
        assert binned['exportable_count']==1
        assert len(list(csv.DictReader(StringIO(binned['csv_text']))))==1
        print('SCIENCE_PROVENANCE_PASS (identity, UTC, single C, saturation, gain, colour, separate Lab/export, binning)')

if __name__=='__main__':
    test_scientific_provenance()
