#!/usr/bin/env python3
"""VSX public schema regression: no network or secrets. Actual public W UMa schema.
The REST singleton and combined XML shapes were observed over HTTPS GET on 28 Dec 2026.
"""
import io
import json
from pathlib import Path
import sys
import tempfile
import os
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Source_and_Build'))
from backend.astrolab_backend_core import AavsoNativeAndStorageService as S, PhotometryBackendEngine as E

# Actual public endpoint field names and W UMa catalog values (not owner observations).
SINGLE={'auid':'000-BBQ-676','name':'W UMa','ra':145.93945833,'dec':55.95252778,'magmin':8.48,'magmax':7.75,'vartype':'EW/KW'}
LEGACY={**{k:v for k,v in SINGLE.items() if k not in ('magmin','magmax','vartype')},'min_mag':8.48,'max_mag':7.75,'var_type':'EW/KW','period':0.3336334}
VSP={'chartid':'SYNTHETIC-CHART','auid':SINGLE['auid'],'star':'W UMa','ra':'09:43:45.47','dec':'55:57:09.10','photometry':[{'auid':'000-AAA-002','ra':'09:45:00.00','dec':'55:55:00.00','label':'109','bands':[{'band':'V','mag':10.9,'error':0.02}]}]}
XML_FIELDS=['auid','name','const','radec2000','varType','maxMag','maxPass','minMag','minPass','epoch','novaYr','period','riseDur','specType','disc']
XML_NAMES=['AUID','Name','Const','Coords(J2000)','VarType','MaxMag','MaxMagPassband','MinMag','MinMagPassband','Epoch','NovaYear','Period','RiseDuration','SpecType','Discoverer']
XML_ROW=['000-BBQ-676','W UMa','UMa','145.93945833,55.95252778','EW/KW','7.750','V','8.480','V','53761.97700','','0.3336334','','F8Vp+F8Vp','']

def table(fields,names,rows,only_id=False):
    fields_xml=''.join(f'<FIELD id="{i}"'+('' if only_id else f' name="{n}"')+'/>' for i,n in zip(fields,names))
    rows_xml=''.join('<TR>'+''.join(f'<TD>{v}</TD>' for v in row)+'</TR>' for row in rows)
    return '<TABLE>'+fields_xml+'<DATA><TABLEDATA>'+rows_xml+'</TABLEDATA></DATA></TABLE>'

def xml(fields=XML_FIELDS,names=XML_NAMES,rows=None,only_id=False):
    return '<VOTABLE xmlns="http://www.ivoa.net/xml/VOTable/v1.3"><RESOURCE>'+table(fields,names,rows or [XML_ROW],only_id)+'</RESOURCE></VOTABLE>'

def run_query(rest=None,vsx=None,vsp=None,vizier=None,star='W UMa',token='SYNTHETIC_NOT_REAL'):
    seen=[]
    def urlopen(req,*args,**kwargs):
        url=req.full_url;headers={k.lower():v for k,v in req.header_items()}
        if 'stars/search' in url:
            kind='rest'; value=rest
            assert headers.get('authorization')=='Token SYNTHETIC_NOT_REAL'
        elif 'query.votable' in url:
            kind='vsx';value=vsx
        elif '/vsp/api/chart/' in url:
            kind='vsp';value=vsp
        elif 'TAPVizieR' in url:
            kind='vizier';value=vizier
        else: raise AssertionError(f'Unexpected endpoint {url}')
        if kind!='rest': assert 'authorization' not in headers
        seen.append(kind)
        if value is None: raise TimeoutError('simulated unavailable')
        return io.BytesIO((value if isinstance(value,str) else json.dumps(value)).encode())
    with patch.object(S,'_urlopen_with_ssl_fallback',side_effect=urlopen):
        result=S.query_aavso_star(star,scope_model='S30PRO',api_token=token)
    return result,seen

def verify(r,source,exact_mag):
    assert r['ok'] and r['source']==source,r
    assert r['main_id']==r['star']=='W UMa' and r['auid']=='000-BBQ-676',r
    assert abs(r['ra']-145.93945833)<1e-8 and abs(r['dec']-55.95252778)<1e-8,r
    assert r['otype_txt']=='EW/KW' and r['magRange']==exact_mag,r

def main():
    with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'ASTROLAB_STORAGE_DIR':td,'ASTROLAB_LOG_DIR':td}):
        # JSON response families, both field vocabularies, older paginated wrapper.
        for obj in [SINGLE,[SINGLE],{'results':[SINGLE]},{'results':[LEGACY]},[LEGACY]]:
            r,seen=run_query(rest=obj)
            verify(r,'AAVSO API v2 (Stars)','7.75 - 8.48');assert 'vsx' not in seen and 'vsp' in seen
            if LEGACY in (obj if isinstance(obj,list) else obj.get('results',[]) if isinstance(obj,dict) else []):assert r['period']==LEGACY['period']
        print('VSX_JSON_SINGLETON_LIST_WRAPPED_PASS')
        # Exact alias/ID query preserves the catalog spelling and not the Seestar spelling.
        r,_=run_query(rest=SINGLE,star='W Ursae Majoris');verify(r,'AAVSO API v2 (Stars)','7.75 - 8.48')
        r,_=run_query(rest=SINGLE,star='000-BBQ-676');verify(r,'AAVSO API v2 (Stars)','7.75 - 8.48')
        # An unrelated first result must not silently win when the exact second result exists.
        unrelated={**SINGLE,'name':'R UMa','auid':'000-AAA-111','ra':200}
        r,_=run_query(rest=[unrelated,SINGLE]);verify(r,'AAVSO API v2 (Stars)','7.75 - 8.48')
        print('VSX_JSON_IDENTITY_PASS')
        # Real combined degree pair, current XML names and lowercase id-only variant.
        for tab in [xml(),xml(only_id=True)]:
            r,seen=run_query(vsx=tab,token='')
            verify(r,'AAVSO VSX Direct','7.750 - 8.480')
            assert r['period']=='0.3336334' and r['sp_type']=='F8Vp+F8Vp' and 'rest' not in seen,r
        # Legacy separate RAdeg/DEdeg names; zero is a valid coordinate, not missing.
        names=['AUID','Name','RAdeg','DEdeg','VarType','MaxMag','MinMag','Period']
        row=['000-AAA-002','W UMa','0','0','EW/KW','0','8.48','0.3336334']
        r,_=run_query(vsx=xml(names,names,[row]),token='');assert r['ok'] and (r['ra'],r['dec'])==(0,0) and r['magRange']=='0 - 8.48',r
        print('VSX_XML_COMBINED_LEGACY_ZERO_PASS')
        # Failed JSON has no partial invalid coordinates contaminating a valid XML fallback.
        for malformed in [dict(SINGLE,ra='NaN'),dict(SINGLE,dec=91),dict(SINGLE,ra=True),dict(SINGLE,ra=None),{'detail':'Not found'},[unrelated,{**unrelated,'name':'T UMa'}]]:
            r,seen=run_query(rest=malformed,vsx=xml(),vsp=VSP)
            verify(r,'AAVSO VSX Direct','7.750 - 8.480');assert 'rest' in seen and 'vsx' in seen and 'vsp' in seen
            assert r['chartid']==VSP['chartid'] and r['photometry']==VSP['photometry'],r
        # XML malformed pair, non-finite/out-of-range coordinates, and row-length mismatch.
        for coord in ('NaN,55','145.9,91','145.9,55,0','not a pair'):
            broken=XML_ROW.copy();broken[3]=coord
            r,seen=run_query(vsx=xml(rows=[broken]),vsp=VSP,token='');assert r['ok'] and r['source']=='AAVSO VSP API',r
        r,_=run_query(vsx=xml(rows=[XML_ROW[:-1]]),vsp=VSP,token='');assert r['ok'] and r['source']=='AAVSO VSP API'
        # All paths unavailable: no verified star; VizieR remains available as last resort.
        with E._identity_lock:E._catalog_identity_cache.clear()
        r,seen=run_query(rest={'detail':'Not found'});assert not r['ok'] and 'vizier' in seen
        r,_=run_query(vizier={'data':[['W UMa',145.93945833,55.95252778,'EW/KW',7.75,8.48,0.3336334]]},token='');assert r['ok'] and 'VizieR' in r['source'],r
        print('VSX_FALLBACK_VSP_VIZIER_AND_FAILURE_PASS')
    print('VSX_SCHEMA_ALL_PASS')
if __name__=='__main__':main()
