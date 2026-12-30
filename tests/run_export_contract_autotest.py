#!/usr/bin/env python3
"""Fail-closed scientific export, transport, storage and security regression tests."""
import copy
import json
import os
import pathlib
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Source_and_Build'))
from backend import astrolab_backend_core as c
from backend.export_contract import angular_separation_deg
from desktop_launcher import AstroLabDiskBridge
from catalog_identity_fixture import prime_native

HEADER='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Source,JD Mid'
JD0=2461300.1; JD1=2461300.100115741; JDM=(JD0+JD1)/2

def csv_row(name='QA UMi',ra=0.01,dec=89.8,mag=10.4,merr=.014,source='FITS_VSP'):
    return f'{name},Non-reference star,{ra},{dec},3,/,{mag},{merr},100,100,10s,2026.11.01 00:00:00,{JD0:.6f},,2026.11.01 00:00:10,{JD1:.6f},,true,100,{source},{JDM:.6f}'

def valid_payload():
    row={'jd_mid':JDM,'jd_start':JD0,'jd_end':JD1,'target_id':'QA UMi','target_ra_deg':0.01,'target_dec_deg':89.8,
        'source':'FITS_VSP','identity_verified':True,'calibrated':True,'aavso_eligible':True,'reject_reasons':[],
        'filter':'TG','transformed':False,'mtype':'STD','chartid':'NEW123','comparisons':[{'id':'C1','catalog_mag':10.1,'inst_mag':-12.4},{'id':'C2','catalog_mag':11.1,'inst_mag':-11.4},{'id':'C3','catalog_mag':12.1,'inst_mag':-10.4}],
        'check':{'id':'K1','calculated_mag':11.02,'catalog_mag':11.05,'inst_mag':-11.48},'cname':'ENSEMBLE','cmag':'na','kname':'K1','kmag':'11.02','mag':10.4,'merr':.014,'target_saturated':False,
        'valid_refs':3,'time_scale':'JD_UTC','zero_point':22.5}
    return {'csvText':HEADER+'\n'+csv_row(),'datasetSource':'fits_pro','observationMetadata':[row],'starid':'QA Ursae Minoris','catalogStar':'QA UMi',
        'catalogRa':359.99,'catalogDec':89.8,'simbadLoaded':True,'obscode':'TEST','scopeModel':'S50','chart':'NEW123'}

class Contracts(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.env=patch.dict(os.environ,{'ASTROLAB_STORAGE_DIR':self.tmp.name,'ASTROLAB_LOG_DIR':self.tmp.name});self.env.start()
        prime_native(c.AavsoNativeAndStorageService,'QA UMi',359.99,89.8)
    def tearDown(self): self.env.stop();self.tmp.cleanup()
    def test_spherical_ra_wrap(self):
        self.assertLess(angular_separation_deg(.01,89.8,359.99,89.8),.05)
    def test_default_fail_closed_both_adapters(self):
        payload=valid_payload();payload.pop('datasetSource')
        self.assertFalse(AstroLabDiskBridge.backend_convert_csv(None,payload)['ok'])
        srv=c.start_background_rpc_server(0)
        try:
            port=srv.server_address[1]; payload['action']='convert_csv'
            url=f'http://127.0.0.1:{port}/api/rpc'; hdr={'Content-Type':'application/json','X-AstroLab-Token':c.get_rpc_auth_token()}
            req=urllib.request.Request(url,json.dumps(payload).encode(),hdr)
            with urllib.request.urlopen(req,timeout=4) as r:self.assertFalse(json.load(r)['ok'])
            with self.assertRaises(urllib.error.HTTPError) as err:urllib.request.urlopen(urllib.request.Request(url,b'[]',hdr),timeout=4)
            self.assertEqual(err.exception.code,400)
            with self.assertRaises(urllib.error.HTTPError) as err:urllib.request.urlopen(urllib.request.Request(url,b'{}',dict(hdr,Host='evil.example')),timeout=4)
            self.assertEqual(err.exception.code,403)
        finally:srv.shutdown();srv.server_close()
    def test_provenance_fields_and_no_implicit_storage(self):
        result=AstroLabDiskBridge.backend_convert_csv(None,valid_payload());self.assertTrue(result['ok'],result)
        self.assertFalse(result['storageSaved']); self.assertTrue(result['storagePending'])
        self.assertIn(',TG,NO,STD,ENSEMBLE,na,K1,11.02,',result['content'])
        self.assertIn('#OBSTYPE=CCD',result['content'])
        self.assertEqual(result['observationPoints'][0]['source'],'FITS_VSP')
        self.assertEqual(c.AavsoNativeAndStorageService.load_storage_db()['points'],[])
        self.assertTrue(c.PhotometryBackendEngine.verify_converted_aavso_file(result['content'])['valid'])
    def test_every_invalid_fits_provenance_rejected(self):
        bad=[('identity_verified',False),('target_saturated',True),('aavso_eligible',False),('calibrated',False),('mtype','DIF'),('source','FITS_RELATIVE'),('target_id','W UMa'),('mag',11.),('merr',.02),('jd_mid',JDM+.01),('time_scale','UNKNOWN'),('valid_refs',0)]
        for k,v in bad:
            with self.subTest(k=k):
                p=valid_payload();p['observationMetadata'][0][k]=v
                self.assertFalse(AstroLabDiskBridge.backend_convert_csv(None,p)['ok'])
        p=valid_payload();p['observationMetadata']=[];self.assertFalse(AstroLabDiskBridge.backend_convert_csv(None,p)['ok'])
    def test_single_comparison_and_independent_check_fields(self):
        p=valid_payload();m=p['observationMetadata'][0]
        m.update(source='FITS_CUSTOM',chartid='na',comparisons=m['comparisons'][:1],valid_refs=1,cname='C1',cmag=m['comparisons'][0]['inst_mag'],kmag=m['check']['inst_mag'])
        p['csvText']=p['csvText'].replace('FITS_VSP','FITS_CUSTOM').replace(',3,/,',',1,/,')
        good=AstroLabDiskBridge.backend_convert_csv(None,p)
        self.assertTrue(good['ok'],good)
        for k,v in [('cmag',10.1),('kmag',11.02),('valid_refs',2)]:
            q=copy.deepcopy(p);q['observationMetadata'][0][k]=v
            self.assertFalse(AstroLabDiskBridge.backend_convert_csv(None,q)['ok'])
        q=copy.deepcopy(p);q['observationMetadata'][0]['check']['saturated']=True
        self.assertFalse(AstroLabDiskBridge.backend_convert_csv(None,q)['ok'])
    def test_raw_per_frame_recalibrated_source(self):
        raw_header=HEADER.rsplit(',',2)[0]
        def row(name, role, ra, dec, ref, mag, err='.02', snr='100'):
            return f'{name},{role},{ra},{dec},4,{ref},{mag},{err},100,100,10s,2026.11.01 00:00:00,{JD0:.6f},,2026.11.01 00:00:10,{JD1:.6f},,true,{snr}'
        refs=[row('', 'reference star', f'{i+10}', '85', f'{m}', f'{m-.02}') for i,m in enumerate([10.,11.,12.,13.])]
        raw='\n'.join([raw_header]+refs+[row('QA UMi','Non-reference star','0.01','89.8','/','10.38')])
        p=valid_payload();p.update(datasetSource='seestar_per_frame',observationMetadata=[],csvText='not authoritative',perFrameFiles=[{'name':'raw.csv','text':raw}])
        res=AstroLabDiskBridge.backend_convert_csv(None,p)
        self.assertTrue(res['ok'],res)
        self.assertEqual(res['count'],1)
        self.assertIn(',10.4000,0.0200,TG,NO,STD,',res['content'])
        self.assertEqual(res['observationPoints'][0]['source'],'seestar_per_frame')
        # A summary/provenance derived file cannot be offered as a raw file.
        p['perFrameFiles'][0]['text']='\n'.join(line+',SEESTAR_PAIRED_CSV,2461300.1' for line in raw.splitlines()).replace(raw_header+',SEESTAR_PAIRED_CSV,2461300.1',raw_header+',Source,JD Mid',1)
        self.assertFalse(AstroLabDiskBridge.backend_convert_csv(None,p)['ok'])
    def test_temporary_v_export_guard(self):
        for single in (False,True):
            p=valid_payload();m=p['observationMetadata'][0]
            m.update(filter='V',transformed=True)
            if single:
                m.update(source='FITS_CUSTOM',chartid='na',comparisons=m['comparisons'][:1],valid_refs=1,
                         cname='C1',cmag=m['comparisons'][0]['inst_mag'],kmag=m['check']['inst_mag'])
                p['csvText']=p['csvText'].replace('FITS_VSP','FITS_CUSTOM').replace(',3,/,',',1,/,')
            result=AstroLabDiskBridge.backend_convert_csv(None,p)
            self.assertFalse(result['ok'],result);self.assertEqual(result['errorCode'],'V_TRANSFORM_TEMPORARILY_DISABLED')
            self.assertNotIn('content',result)
        legacy=c.PhotometryBackendEngine.convert_seestar_csv_to_aavso_extended(
            valid_payload()['csvText'],'TEST','QA UMi',filter_code='V',transformed=True)
        self.assertFalse(legacy['ok']);self.assertEqual(legacy['errorCode'],'V_TRANSFORM_TEMPORARILY_DISABLED')
        # A stale previously produced file remains structurally readable, but
        # the GUI cannot present a new "save scientific file" dialog for it.
        tg=AstroLabDiskBridge.backend_convert_csv(None,valid_payload())
        self.assertTrue(tg['ok'],tg)
        v=tg['content'].replace(',TG,NO,STD,',',V,YES,STD,')
        self.assertTrue(c.PhotometryBackendEngine.verify_converted_aavso_file(v)['valid'])
        b=object.__new__(AstroLabDiskBridge)
        denied=b.backend_save_scientific_csv({'content':v,'fileName':'stale.csv'})
        self.assertEqual(denied['errorCode'],'V_TRANSFORM_TEMPORARILY_DISABLED')
        # Normal untransformed TG conversion remains byte-identical.
        after=AstroLabDiskBridge.backend_convert_csv(None,valid_payload())
        self.assertEqual(tg['content'],after['content'])
    def test_summary_demo_and_second_row_mismatch(self):
        for source in ('summary','demo','seestar_per_frame'):
            p=valid_payload();p['datasetSource']=source
            self.assertFalse(AstroLabDiskBridge.backend_convert_csv(None,p)['ok'])
        p=valid_payload();p['csvText']+='\n'+csv_row(name='Wrong target')
        self.assertFalse(AstroLabDiskBridge.backend_convert_csv(None,p)['ok'])
    def test_storage_transaction_and_band(self):
        res=AstroLabDiskBridge.backend_convert_csv(None,valid_payload()); self.assertTrue(res['ok'],res)
        store=c.AavsoNativeAndStorageService
        # Synthetic historical V fixture, not a new export. Existing history
        # and structural verification are deliberately not invalidated by the moratorium.
        old_v_csv=res['content'].replace(',TG,NO,STD,',',V,YES,STD,')
        self.assertTrue(c.PhotometryBackendEngine.verify_converted_aavso_file(old_v_csv)['valid'])
        old_v_pts=[dict(q,band='V',transformed=True) for q in res['observationPoints']]
        self.assertTrue(store.save_converted_session('QA UMi','TEST','S50','ok.csv',old_v_csv,old_v_pts)['ok'])
        self.assertTrue(store.save_converted_session('QA UMi','TEST','S50','ok.csv',res['content'],res['observationPoints'])['ok'])
        self.assertEqual({x['band'] for x in store.load_storage_db()['points']},{'V','TG'})
        path=pathlib.Path(self.tmp.name)/'sessions'/'bad.csv';path.mkdir()
        p=valid_payload();p['observationMetadata'][0]['source']='FITS_CUSTOM';p['csvText']=p['csvText'].replace('FITS_VSP','FITS_CUSTOM')
        res3=AstroLabDiskBridge.backend_convert_csv(None,p);self.assertTrue(res3['ok'],res3)
        self.assertFalse(store.save_converted_session('QA UMi','TEST','S50','bad.csv',res3['content'],res3['observationPoints'])['ok'])
        self.assertEqual(len(store.load_storage_db()['points']),2)
    def test_corruption_and_redaction(self):
        path=pathlib.Path(self.tmp.name)/'user_converted_photometry_db.json';path.write_text('{bad json')
        self.assertFalse(c.AavsoNativeAndStorageService.get_converted_history('QA UMi')['ok'])
        self.assertEqual(path.read_text(),'{bad json')
        for inp in ('{"Authorization":"Basic secret+test="}',{'api_key':'secret!test','nested':{'token':'secret-xyz'}}):
            out=c.AstroLabDiagnosticLogger.sanitize_text(inp);self.assertNotIn('secret+',out);self.assertNotIn('secret!',out); self.assertNotIn('secret-xyz',out)
    def test_verifier_rejects_malformed_rows_and_fields(self):
        result=AstroLabDiskBridge.backend_convert_csv(None,valid_payload());self.assertTrue(result['ok'],result)
        invalid=result['content'].replace(',TG,NO,STD,',',TG,WRONG,STD,')
        self.assertFalse(c.PhotometryBackendEngine.verify_converted_aavso_file(invalid)['valid'])
        invalid=result['content']+'not,a,row\n'
        self.assertFalse(c.PhotometryBackendEngine.verify_converted_aavso_file(invalid)['valid'])

if __name__=='__main__':unittest.main(verbosity=2)
