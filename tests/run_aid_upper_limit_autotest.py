#!/usr/bin/env python3
"""Read-only AID parser regression, real schema + synthetic rows; no external calls."""
from pathlib import Path
import sys,os,time,io,json,tempfile,urllib.parse
from unittest.mock import patch
ROOT=Path(os.environ.get('ASTROLAB_CHECKOUT',str(Path(__file__).resolve().parents[1])))
sys.path.insert(0,str(ROOT/'Source_and_Build'))
from backend.astrolab_backend_core import AavsoNativeAndStorageService as S
NOW=time.time()/86400+2440587.5
FIELDS='JD,mag,uncert,band,by,comCode,compStar1,compStar2,charts,comment,transformed,airmass,val,cmag,kmag,starName,obsAffil,mtype,adsRef,digitizer,credit,obsID,fainterThan,obsType,software,obsName,obsCountry'.split(',')
LOCAL={'ok':True,'hasData':True,'points':[{'jd':NOW-8,'mag':8.3,'source':'local_converted'}],'sessions':[]}

def row(jd,mag='8.9',code='TEST',flag='0',comment='ordinary',delim='^'):
    return delim.join([f'{jd:.8f}',mag,'0.02','TG',code,'','000-AAA-001','000-AAA-002','MOCK',comment,'0','1.2','Z','10.1','10.3','W UMa','AAVSO','STD','','','','123',flag,'CCD','synthetic','observer','XX'])

def run(csv,rest=None,obs='TEST',max_points=3000):
    seen=[]
    def fake(req,*a,**kw):
        u=req.full_url;headers={k.lower():v for k,v in req.header_items()};seen.append(u)
        if 'api.delim' in u:
            assert urllib.parse.parse_qs(urllib.parse.urlparse(u).query)['delimiter']==['^'],u
            assert 'authorization' not in headers
            if csv is None:raise TimeoutError('synthetic public outage')
            value=csv
        elif '/api/observations/photometry/' in u:
            assert headers.get('authorization')=='Token synthetic-only'
            value=json.dumps(rest)
        else: raise AssertionError(u)
        return io.BytesIO(value.encode())
    with patch.object(S,'_urlopen_with_ssl_fallback',side_effect=fake),patch.object(S,'get_converted_history',return_value=LOCAL):
        result=S.fetch_aavso_light_curve('W UMa',90,api_token='synthetic-only' if rest is not None else '',user_obscode=obs,max_points=max_points)
    assert result['localConvertedHistory']==LOCAL
    measured=result['otherObserversPoints']+result['userAavsoPoints']
    upper=result['otherObserversUpperLimits']+result['userAavsoUpperLimits']
    assert result['totalAavsoPoints']==len(measured) and result['totalAavsoUpperLimits']==len(upper),result
    assert all(not x['upper_limit'] and not x['fainterThan'] for x in measured),result
    assert all(x['upper_limit'] and x['fainterThan'] and x['merr'] is None for x in upper),result
    return result,seen


def main():
    with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'ASTROLAB_STORAGE_DIR':td,'ASTROLAB_LOG_DIR':td}):
        header='^'.join(FIELDS)
        data='\n'.join([header,row(NOW-1,comment='real API unquoted comma, remains in one caret field'),row(NOW-2,mag='12.1',code='OTHER',flag='1'),row(NOW-3,mag='13.2',flag='1')])
        r,seen=run(data)
        assert len(seen)==1 and r['networkStatus']=='ok' and r['userAavsoCount']==1 and r['otherObserversCount']==0,r
        assert r['otherObserversUpperLimitCount']==1 and r['userAavsoUpperLimitCount']==1,r
        assert r['otherObserversUpperLimits'][0]['mag']==12.1 and r['userAavsoUpperLimits'][0]['mag']==13.2,r
        assert r['userAavsoPoints'][0]['mtype']=='STD' and r['rejectedMalformedAavsoRows']==0,r
        print('AID_CARET_MEASUREMENT_LIMIT_SPLIT_PASS')
        # Old well-formed response has no explicit flag; '<' still indicates a threshold.
        old=f'JD,Magnitude,Uncertainty,Band,Observer Code\n{NOW-1},<12.5,.02,TG,TEST\n{NOW-2},9.1,.02,V,OTHER\n'
        r,_=run(old);assert r['totalAavsoPoints']==1 and r['totalAavsoUpperLimits']==1 and r['userAavsoUpperLimits'][0]['mag']==12.5,r
        print('AID_LEGACY_PREFIX_AND_COMMA_PASS')
        # Shifted rows, invalid/empty/conflicting flags and invalid numeric magnitudes.
        data='\n'.join([header,row(NOW-1),row(NOW-2,flag='1',mag='<13.4'),row(NOW-3,flag='0',mag='<14.2'),row(NOW-4,flag='123456789'),row(NOW-5,flag=''),row(NOW-6,flag='1',mag='NaN'),row(NOW-7,comment='caret^in note'),row(NOW-8).rsplit('^',1)[0],row(NOW-9,comment='"unclosed quotation'),row(NOW-10)])
        r,_=run(data);assert r['totalAavsoPoints']==2 and r['totalAavsoUpperLimits']==1 and r['rejectedMalformedAavsoRows']==7 and r['networkStatus']=='partial',r
        assert 'malformed' in str(r['networkErrors']),r
        # All malformed, no data is not authoritative. Duplicate field names rejected at header.
        r,_=run(header+'\n'+row(NOW-1,flag='234567'));assert not r['hasAavsoData'] and r['networkStatus']=='error' and r['rejectedMalformedAavsoRows']==1,r
        r,_=run('JD^mag^mag\n1^2^3');assert not r['hasAavsoData'] and r['networkStatus']=='error',r
        r,_=run(header);assert not r['hasAavsoData'] and r['networkStatus']=='no_data' and r['rejectedMalformedAavsoRows']==0,r
        # Explicit mismatch of both flag vocabularies is not recognized as a measurement.
        r,_=run(f'JD^mag^fainterThan^fainter_than\n{NOW-1}^12.0^0^1');assert not r['hasAavsoData'] and r['networkStatus']=='error',r
        print('AID_MALFORMED_ROWS_HEADER_FLAGS_AND_NO_DATA_PASS')
        # Genuine limit-only dataset is data, but has zero measured points.
        r,_=run(header+'\n'+row(NOW-1,flag='1',mag='14.2'));assert r['hasAavsoData'] and r['networkStatus']=='ok' and r['totalAavsoPoints']==0 and r['totalAavsoUpperLimits']==1,r
        print('AID_VALID_LIMIT_ONLY_PASS')
        # REST v2 flags (bool, numeric, strings), old prefix; invalid/contradictory rejected.
        def item(i,mag,flag='missing',key='fainterthan'):
            x={'jd_dbl':NOW-i*.01-1,'magnitude':mag,'uncertainty':.03,'obscode':'TEST','band':'22'}
            if flag!='missing':x[key]=flag
            return x
        entries=[item(1,'8.1',False),item(2,'8.2','0'),item(3,'12.3',True),item(4,'12.4','1','fainterThan'),item(5,'<12.5'),item(6,'<13.6',False),item(7,'12.7',None),item(8,'12.8','???'),{'notanobservation':True}]
        r,seen=run(None,rest={'results':entries,'next':None});assert r['totalAavsoPoints']==2 and r['totalAavsoUpperLimits']==3 and r['rejectedMalformedAavsoRows']==4,r
        assert all(x['source']=='AAVSO_API_V2' for x in r['userAavsoPoints']+r['userAavsoUpperLimits'])
        assert r['networkStatus']=='partial';assert len(seen)==3
        print('AID_API_V2_FLAG_FORMS_PASS')
        # Keep valid public upper limits if API has more measurements but fewer limits.
        d=header+'\n'+row(NOW-1,flag='1',mag='14.1')
        r,_=run(d,{'results':[item(1,'8.1',False),item(2,'8.2',False)],'next':None});assert r['totalAavsoPoints']==2 and r['totalAavsoUpperLimits']==1 and r['userAavsoUpperLimits'][0]['source']=='AAVSO_DELIM',r
        print('AID_MIXED_FALLBACK_RETAINS_LIMITS_PASS')
        # Bounds independent: newest thresholds never evict measured magnitudes.
        rows=[header]+[row(NOW-9+i*.0001,flag='0') for i in range(60)]+[row(NOW-3+i*.0001,flag='1',mag='14.2') for i in range(60)]
        r,_=run('\n'.join(rows),max_points=50);assert r['totalAavsoPoints']==50 and r['totalAavsoUpperLimits']==50,r
        assert abs(r['userAavsoPoints'][0]['jd']-(NOW-9+.001))<1e-5,r
        print('AID_LIMIT_AND_MEASUREMENT_INDEPENDENT_TAIL_PASS')
    print('AID_UPPER_LIMIT_ALL_PASS')
if __name__=='__main__':main()
