#!/usr/bin/env python3
"""AID observer-code regression, actual public schema, synthetic rows only; no network."""
import io
from pathlib import Path
import sys
import tempfile
import time
import os
from unittest.mock import patch

ROOT=Path(os.environ.get('ASTROLAB_CHECKOUT',str(Path(__file__).resolve().parents[1])))
sys.path.insert(0,str(ROOT/'Source_and_Build'))
from backend.astrolab_backend_core import AavsoNativeAndStorageService as S

# Actual header observed at VSX AID api.delim on 28 Dec 2026. Data values invented.
HEADER='JD,mag,uncert,band,by,comCode,compStar1,compStar2,charts,comment,transformed,airmass,val,cmag,kmag,starName,obsAffil,mtype,adsRef,digitizer,credit,obsID,fainterThan,obsType,software,obsName,obsCountry'.replace(',', '^')
NOW=time.time()/86400+2440587.5
LOCAL={'ok':True,'hasData':True,'points':[{'jd':NOW-9,'mag':8.3,'obscode':'TEST','source':'local_converted'}],'sessions':[{'id':'synthetic-local-session'}]}

def row(jd,code,comment='normal'):
    # Deliberately retain unquoted comma in one comment; caret format is unaffected.
    # Observer `by` and all following fields must still be correctly read.
    return '^'.join([f'{jd:.7f}','8.9','0.01','TG',code,'','000-AAA-001','000-AAA-002','MOCK',comment,'0','1.2','Z','10.1','10.3','W UMa','AAVSO','STD','','','','123','0','CCD','synthetic','observer','XX'])


def fetch(csv,observer='TEST'):
    with patch.object(S,'_urlopen_with_ssl_fallback',side_effect=lambda *a,**k:io.BytesIO(csv.encode())),patch.object(S,'get_converted_history',return_value=LOCAL) as hist:
        response=S.fetch_aavso_light_curve('W UMa',90,user_obscode=observer)
        hist.assert_called_once_with('W UMa')
    assert response['localConvertedHistory']==LOCAL
    assert all(p['source']=='AAVSO_DELIM' for p in response['otherObserversPoints']+response['userAavsoPoints'])
    return response


def main():
    with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'ASTROLAB_STORAGE_DIR':td,'ASTROLAB_LOG_DIR':td}):
        payload='\n'.join([HEADER,row(NOW-1,'test'),row(NOW-2,'OTHER'),row(NOW-3,' TEST ','unquoted, comma in comment'),row(NOW-4,''),row(NOW-5,'   ')])+'\n'
        r=fetch(payload,' test ')
        assert r['totalAavsoPoints']==5 and r['userAavsoCount']==2 and r['otherObserversCount']==3,r
        assert [p['obscode'] for p in r['userAavsoPoints']]==['TEST','TEST'],r
        assert sorted(p['obscode'] for p in r['otherObserversPoints'])==['','','OTHER'],r
        assert len(r['localConvertedHistory']['points'])==1 and r['localConvertedHistory']['points'][0]['source']=='local_converted'
        print('AID_BY_OWN_OTHER_LOCAL_AND_UNQUOTED_NOTE_PASS')
        # Do not silently attribute unknown observer rows to an observer.
        r=fetch(payload,''); assert r['userAavsoCount']==0 and r['otherObserversCount']==5,r
        r=fetch(payload,'NO_MATCH'); assert r['userAavsoCount']==0 and r['otherObserversCount']==5,r
        print('AID_UNKNOWN_OR_NO_OBSERVER_PASS')
        for codefield in ['Observer Code',' OBSCODE ','by']:
            data=f'JD,mag,uncert,band,{codefield}\n{NOW-1},8.9,.01,TG,TEST\n{NOW-2},9.0,.02,TG,OTHER\n'
            r=fetch(data);assert r['userAavsoCount']==1 and r['otherObserversCount']==1,r
        print('AID_LEGACY_CODE_ALIASES_PASS')
        # Prefer actual field when present; whitespace-only by can fall back to legacy code.
        data=f'JD,mag,uncert,band,by,obscode\n{NOW-1},8.9,.01,TG,TEST,\n{NOW-2},9.0,.02,TG, ,TEST\n'
        r=fetch(data);assert r['userAavsoCount']==2 and r['otherObserversCount']==0,r
        print('AID_CODE_FIELD_FALLBACK_PASS')
    print('AID_OBSERVER_CODE_ALL_PASS')
if __name__=='__main__':main()
