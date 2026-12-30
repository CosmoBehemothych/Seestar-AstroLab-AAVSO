#!/usr/bin/env python3
"""Public catalogue dossier via real native bridge with isolated synthetic catalogue responses."""
import io,json,sys,urllib.parse,urllib.error,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Source_and_Build'))
from backend.astrolab_backend_core import AavsoNativeAndStorageService as S, PhotometryBackendEngine as E
from desktop_launcher import AstroLabDiskBridge
VSX={'VSXObject':{'Name':'V1687 Cyg','AUID':'000-BCV-759','Constellation':'Cyg','Period':'2895.0','Epoch':'2460636.23','SpectralType':'WC7pd+O5.5Ifc','ProperMotionRA':'-4.741','ProperMotionDec':'-1.511'}}
COLS=['main_id','sp_type','pmra','pmdec','ids','query_id']
SIM={'metadata':[{'name':x} for x in COLS],'data':[['HD 193793','WC7pd+O5.5fc',-4.275,-1.874,'WR 140|V* V1687 Cyg','V* V1687 Cyg']]}
SESAME=b'<Sesame><Target option="S"><name>V1687 Cyg</name><Resolver name="S=Simbad"><oname>WR 140</oname><jradeg>305.11658</jradeg><jdedeg>43.85453</jdedeg><alias>V* V1687 Cyg</alias><spType>WC7</spType><pm><pmRA>-4.275</pmRA><pmDE>-1.874</pmDE></pm></Resolver></Target></Sesame>'
class Resp(io.BytesIO):
    status=200
    def __init__(self,url,body):super().__init__(body);self.url=url
    def geturl(self):return self.url

class Dossier(unittest.TestCase):
    def probe(self,vsx=VSX,sim=SIM,sesame=SESAME):
        seen=[]
        def fetch(req,timeout):
            assert not req.has_header('Authorization')
            u=urllib.parse.urlparse(req.full_url);q=urllib.parse.parse_qs(u.query)
            if u.hostname=='vsx.aavso.org':code='vsx';value=vsx;assert q['ident']==['V1687 Cyg']
            elif u.hostname=='simbad.idia.ac.za':code='simbad';value=sim;assert "WHERE i.id='V1687 Cyg'" in q['query'][0]
            elif u.hostname=='cds.unistra.fr':code='sesame';value=sesame;assert '-oxp/S' in u.path and 'NSV' not in u.path
            else:raise AssertionError(req.full_url)
            seen.append(code)
            if isinstance(value,Exception):raise value
            body=value if isinstance(value,bytes) else json.dumps(value).encode()
            return Resp(req.full_url,body)
        before=dict(E._catalog_identity_cache)
        bridge=object.__new__(AstroLabDiskBridge)
        with patch.object(S,'_urlopen_with_ssl_fallback',side_effect=fetch):
            result=bridge.backend_fetch_live_star_dossier({'star':'V1687 Cyg','apiToken':'SYNTHETIC_IGNORED'})
        self.assertEqual(E._catalog_identity_cache,before)
        self.assertEqual(result['requested'],'V1687 Cyg')
        return result,seen
    def test_native_both(self):
        r,seen=self.probe(); self.assertEqual(set(seen),{'vsx','simbad'})
        self.assertEqual([x['state'] for x in r['sourceStatus'].values()],['ok','ok'])
        self.assertIn('AAVSO AUID 000-BCV-759',r['aliases']);self.assertIn('WR 140',r['aliases'])
        self.assertEqual(r['periodStr'],'2895.0 d');self.assertIn('-4.275',r['pmStr'])
    def test_vsx_only(self):
        r,_=self.probe(sim=TimeoutError(),sesame=TimeoutError())
        self.assertTrue(r['gotAnyOnline']);self.assertEqual(r['sourceStatus']['simbad']['state'],'timeout')
        self.assertEqual(r['periodStr'],'2895.0 d')
    def test_simbad_only(self):
        r,_=self.probe(vsx=TimeoutError());self.assertTrue(r['gotAnyOnline'])
        self.assertEqual(r['sourceStatus']['vsx']['state'],'timeout')
        self.assertEqual(r['periodStr'],'');self.assertIn('WR 140',r['aliases'])
    def test_fallback_only_simbad_specific(self):
        r,seen=self.probe(sim=OSError('synthetic'));self.assertEqual(set(seen),{'vsx','simbad','sesame'})
        self.assertEqual(r['sourceStatus']['simbad']['provider'],'CDS SIMBAD · Sesame')
        self.assertIn('WR 140',r['aliases'])
    def test_ambiguous_mismatch_and_ned_not_simbad(self):
        bad={**SIM,'data':[['foreign','WC7',0,0,'wrong','Other Star']]}
        ned=SESAME.replace(b'S=Simbad',b'N=NED')
        r,_=self.probe(vsx={'VSXObject':{}},sim=bad,sesame=ned)
        self.assertFalse(r['gotAnyOnline']);self.assertEqual(r['sourceStatus']['vsx']['state'],'empty')
        self.assertEqual(r['sourceStatus']['simbad']['state'],'unexpected');self.assertFalse(r['aliases'])
    def test_bad_rows_and_offline(self):
        r,_=self.probe(vsx=b'<html>not JSON</html>',sim={'metadata':SIM['metadata'],'data':[]},sesame=TimeoutError())
        self.assertFalse(r['gotAnyOnline']);self.assertEqual(r['sourceStatus']['vsx']['state'],'unexpected')
        self.assertEqual(r['sourceStatus']['simbad']['state'],'empty')
    def test_invalid_input_no_network(self):
        with patch.object(S,'_urlopen_with_ssl_fallback',side_effect=AssertionError('no request')):
            self.assertFalse(S.fetch_live_star_dossier('')['ok'])

if __name__=='__main__':unittest.main(verbosity=2)
