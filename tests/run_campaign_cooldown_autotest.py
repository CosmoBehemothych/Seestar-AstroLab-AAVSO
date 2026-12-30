#!/usr/bin/env python3
"""Synthetic public campaign coalescing, actual UTC timestamp and rate-limit stop."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from email.message import Message
from pathlib import Path
import os,sys,threading,time,urllib.error
from unittest.mock import patch
ROOT=Path(os.environ.get('ASTROLAB_CHECKOUT',str(Path(__file__).resolve().parents[1])))
sys.path.insert(0,str(ROOT/'Source_and_Build'))
from backend.astrolab_backend_core import AavsoNativeAndStorageService as S
from backend import active_campaigns as A
from run_active_campaign_schema_autotest import list_page,campaign,detail,target,vsx
from contextlib import contextmanager

@contextmanager
def empty_process_cache():
    with patch.object(S,'_campaign_feed_lock',threading.Lock()),patch.object(S,'_campaign_feed_cache',{}),patch.object(S,'_campaign_feed_rate_limit',None):yield


def test_coalesce_and_cooldown():
    clock=[100.0]; calls=[]; barrier=threading.Barrier(2)
    def fetch(max_stars, resolve):
        calls.append((max_stars,resolve));time.sleep(.02)
        n=len(calls)
        return {'ok':True,'networkStatus':'partial','source':'AAVSO Active Campaigns','officialUrl':A.OFFICIAL_URL,
            'fetchedAt':f'2026-12-28T00:0{n}:00+00:00','targets':[{'star':'Synthetic'}]*max_stars,'error':'test partial','truncated':True,'rateLimited':False}
    def request():barrier.wait();return S.fetch_live_aavso_campaign_targets(max_stars=10)
    with empty_process_cache(),patch('time.monotonic',side_effect=lambda:clock[0]),patch.object(S,'_fetch_active_campaign_feed_uncached',side_effect=fetch):
        with ThreadPoolExecutor(max_workers=2) as pool:r=list(pool.map(lambda _:request(),range(2)))
        assert calls==[(10,True)] and len(r[0]['targets'])==10 and len(r[1]['targets'])==10
        assert sorted(x['cachedWithinProcess'] for x in r)==[False,True]
        assert r[0]['fetchedAt']==r[1]['fetchedAt']=='2026-12-28T00:01:00+00:00'
        assert all(x['networkStatus']=='partial' and x['cooldownSecondsRemaining']==120 for x in r)
        # Changing maxStars cannot defeat target-mode cooldown; the exact original UTC stays.
        clock[0]+=30
        small=S.fetch_live_aavso_campaign_targets(5);big=S.fetch_live_aavso_campaign_targets(25)
        assert len(small['targets'])==5 and len(big['targets'])==10 and big['truncated']
        assert small['requestedMaxStars']==5 and big['retrievedMaxStars']==10
        assert small['fetchedAt']==big['fetchedAt']==r[0]['fetchedAt'] and big['cooldownSecondsRemaining']==90 and len(calls)==1
        small['targets'][0]['star']='mutated'
        assert S.fetch_live_aavso_campaign_targets(5)['targets'][0]['star']=='Synthetic'
        # Reuse never extends the original expiry. A fresh request is allowed at 120 s.
        clock[0]=220.0
        fresh=S.fetch_live_aavso_campaign_targets(12)
        assert len(calls)==2 and not fresh['cachedWithinProcess'] and fresh['fetchedAt']!=r[0]['fetchedAt']
    print('CAMPAIGN_PROCESS_COALESCE_ORIGINAL_TIMESTAMP_EXPIRY_PASS')


def http_error(url,code,waf=None):
    headers=Message()
    if waf:headers['X-Amzn-Waf-Action']=waf
    return urllib.error.HTTPError(url,code,'synthetic service refusal',headers,None)


class Resp:
    def __init__(self,url,value,status=200,headers=None):self.url=url;self.value=value.encode();self.status=status;self.headers=headers or {}
    def geturl(self):return self.url
    def read(self,n):assert n<=2*1024*1024+1;return self.value
    def __enter__(self):return self
    def __exit__(self,*args):return False


def test_rate_stop_preserves_first_target():
    today=datetime.now(timezone.utc).date().isoformat();dates=f'{today} – {today}'
    listing=list_page([campaign(i,f'campaign {i}',start=today+' (UTC)',end=today+' (UTC)') for i in (1,2,3)])
    calls=[];clock=[100.0]
    def fake(req,*a,**kw):
        url=req.full_url;calls.append(url);assert not req.has_header('Authorization')
        if url==A.ACTIVE_URL:return Resp(url,listing)
        if url==A.OFFICIAL_URL+'3':return Resp(url,detail([target('RU Peg',25135)],dates=dates))
        if url==A.OFFICIAL_URL+'2':return Resp(url,detail([target('T CrB',1234)],dates=dates))
        if 'ident=RU+Peg' in url:return Resp(url,vsx('RU Peg',25135))
        if 'ident=T+CrB' in url:raise http_error(url,429)
        raise AssertionError('Network continued after rate limit: '+url)
    with empty_process_cache(),patch.object(A,'MAX_WORKERS',1),patch('time.monotonic',side_effect=lambda:clock[0]),patch.object(S,'_urlopen_with_ssl_fallback',side_effect=fake):
        result=S.fetch_live_aavso_campaign_targets()
        assert result['ok'] and result['networkStatus']=='partial' and result['rateLimited'] and result['truncated'],result
        assert [x['star'] for x in result['targets']]==['RU Peg'] and len(calls)==5,calls
        reused=S.fetch_live_aavso_campaign_targets(10)
        assert reused['cachedWithinProcess'] and reused['fetchedAt']==result['fetchedAt'] and reused['networkStatus']=='partial' and len(calls)==5
        # Other public campaign mode cannot bypass a service-imposed cooldown.
        blocked=S.fetch_live_aavso_notices()
        assert not blocked['ok'] and blocked['rateLimited'] and blocked['cachedWithinProcess'] and blocked['fetchedAt']==result['fetchedAt'] and len(calls)==5
    print('CAMPAIGN_HTTP429_STOPS_QUEUED_PRESERVES_EARLY_TARGET_PASS')


def test_captcha_waf_and_no_retry():
    for code,header,exception in [(405,'captcha',True),(202,'challenge',False),(429,None,True)]:
        calls=[]
        def fake(req,*args,**kw):
            calls.append(req.full_url);assert not req.has_header('Authorization')
            if exception:raise http_error(req.full_url,code,header)
            return Resp(req.full_url,'challenge body',code,{'X-Amzn-Waf-Action':header})
        with empty_process_cache(),patch.object(S,'_urlopen_with_ssl_fallback',side_effect=fake):
            r=S.fetch_live_aavso_campaign_targets();again=S.fetch_live_aavso_campaign_targets()
            assert not r['ok'] and r['networkStatus']=='error' and r['rateLimited'] and r['truncated'],r
            assert again['cachedWithinProcess'] and again['fetchedAt']==r['fetchedAt'] and len(calls)==1,calls
    print('CAMPAIGN_WAF_CAPTCHA_AND_429_NO_RETRY_PASS')


if __name__=='__main__':
    test_coalesce_and_cooldown();test_rate_stop_preserves_first_target();test_captcha_waf_and_no_retry();print('CAMPAIGN_COOLDOWN_ALL_PASS')
