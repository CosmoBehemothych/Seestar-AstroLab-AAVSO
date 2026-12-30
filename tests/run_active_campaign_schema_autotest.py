#!/usr/bin/env python3
"""Read-only active campaign HTML/VSX schema regression; all network mocked."""
from datetime import date, datetime, timedelta, timezone
import datetime as datetime_module
from types import SimpleNamespace
import json,sys,os
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from unittest.mock import patch
ROOT=Path(os.environ.get('ASTROLAB_CHECKOUT',str(Path(__file__).resolve().parents[1])))
sys.path.insert(0,str(ROOT/'Source_and_Build'))
from backend.active_campaigns import fetch_active_campaigns,parse_active_list,parse_detail,parse_catalog_object,OFFICIAL_URL,ACTIVE_URL,MAX_DETAILS,MAX_PAGES
from backend.astrolab_backend_core import AavsoNativeAndStorageService as S
from backend import astrolab_backend_core as core
TODAY=date(2026,12,28)

def list_page(rows, pages=()):
    fields=['#','Title','Status','Principal Investigator','Start date','End date','Requested data types']
    head=''.join(f'<th>{x}</th>' for x in fields)
    cells=''.join('<tr>'+''.join(f'<td>{x}</td>' for x in row)+'</tr>' for row in rows)
    links=''.join(f'<a href="?state=Active&amp;page={n}">{n}</a>' for n in pages)
    return f'<html><table id="table"><thead><tr>{head}</tr></thead><tbody>{cells}</tbody></table>{links}</html>'

def campaign(num,title,typ='Photometry',start='2026-01-01 (UTC)',end='2027-01-01 (UTC)',state='Active',url=None):
    return [str(num),f'<a href="{url or "/v2/campaigns/"+str(num)}">{title}</a>',state,'Example',start,end,typ]

def target(name,oid,notes='Nightly',href=None):
    url=href or f'https://vsx.aavso.org/index.php?view=detail.top&amp;oid={oid}'
    return f'<tr><td><a href="{url}">{name}</a></td><td>9.50</td><td>UGSS</td><td>{notes}</td><td>Not Requested</td></tr>'

def detail(rows,types='Photometry',dates='Jan. 1, 2026 – Jan. 1, 2027',filters='V (Johnson)'):
    head=''.join(f'<th>{x}</th>' for x in ['Name','Magnitude','Variability Type','Photometry Notes','Spectroscopy Notes'])
    return f'<p class="inline">Active Dates: {dates}</p><p id="detail-requested data types">{types}</p><p id="detail-photometry filters">{filters}</p><table><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table>'

def vsx(name,oid,ra='333.51063',dec='12.70314',bright='9.5 V',faint='13.0 V'):
    return json.dumps({'VSXObject':{'Name':name,'OID':str(oid),'AUID':'000-AAA-001','RA2000':ra,'Declination2000':dec,'MaxMag':bright,'MinMag':faint,'VariabilityType':'UGSS','Constellation':'Peg'}})


def suite():
    def run(mapping,max_stars=25,resolve=True):
        calls=[]
        def fetch(url):
            calls.append(url)
            if url not in mapping:raise TimeoutError('synthetic endpoint unavailable')
            value=mapping[url]
            if isinstance(value,Exception):raise value
            return value
        return fetch_active_campaigns(fetch,TODAY,max_stars,resolve),calls
    # The title contains a misleading object; only exact detail VSX link should be used.
    page1=list_page([campaign(101,'Photometry of NOT THE TARGET'),campaign(102,'spectroscopy only','Spectroscopy'),campaign(103,'expired',end='2026-01-02 (UTC)'),campaign(104,'future',start='2027-01-01 (UTC)',end='2027-04-02 (UTC)'),campaign(105,'archived',state='Archived'),campaign(106,'Spectrophotometry only','Spectrophotometry')],[2])
    page2=list_page([campaign(107,'Ongoing campaign','Photometry, Spectroscopy',start='2024-01-01 (UTC)',end='Ongoing')],[1,2])
    vurl=lambda name:'https://vsx.aavso.org/index.php?view=api.object&ident='+name.replace(' ','+')+'&format=json'
    data={ACTIVE_URL:page1,ACTIVE_URL+'&page=2':page2,OFFICIAL_URL+'101':detail([target('RU Peg',25135),target('No Photo',123,'Not Requested')]),OFFICIAL_URL+'107':detail([target('T CrB',1234)],types='Photometry, Spectroscopy',dates='Jan. 1, 2024 – None',filters='B (Johnson), V (Johnson)'),vurl('RU Peg'):vsx('RU Peg',25135),vurl('T CrB'):vsx('T CrB',1234,ra='239.875',dec='25.9')}
    r,calls=run(data);assert r['ok'] and r['networkStatus']=='ok' and len(r['targets'])==2,r
    assert {t['star'] for t in r['targets']}=={'RU Peg','T CrB'} and len(calls)==6,r
    assert OFFICIAL_URL+'102' not in calls and OFFICIAL_URL+'103' not in calls and OFFICIAL_URL+'104' not in calls and OFFICIAL_URL+'105' not in calls and OFFICIAL_URL+'106' not in calls
    one=next(t for t in r['targets'] if t['star']=='RU Peg');ongoing=next(t for t in r['targets'] if t['star']=='T CrB')
    assert one['vsxOid']=='25135' and one['brightMag']==9.5 and one['faintMag']==13.0 and one['requestedPhotometryFilters']=='V (Johnson)' and one['campaignUrl']==OFFICIAL_URL+'101'
    assert ongoing['campaignEnd'] is None and ongoing['published']=='',ongoing
    print('CAMPAIGN_ACTIVE_DATES_TYPES_ONGOING_EXACT_VSX_PAGINATION_PASS')
    # Catalog mismatch and malformed/foreign target URL; good target remains partial.
    broken=dict(data);broken[vurl('T CrB')]=vsx('T CrB',99999);broken[OFFICIAL_URL+'101']=detail([target('RU Peg',25135),target('foreign',9,href='https://evil.invalid/index.php?view=detail.top&amp;oid=9')]);r,calls=run(broken)
    assert r['ok'] and r['networkStatus']=='partial' and len(r['targets'])==1 and r['rejectedCampaignCount']==2 and 'evil.invalid' not in ''.join(calls),r
    # Contradictory status/date/type between list and detail must not be assigned to targets.
    for wrong in [detail([target('RU Peg',25135)],types='Spectroscopy'),detail([target('RU Peg',25135)],dates='Jan. 1, 2026 – Jan. 2, 2027')]:
        d={ACTIVE_URL:list_page([campaign(101,'one')]),OFFICIAL_URL+'101':wrong,vurl('RU Peg'):vsx('RU Peg',25135)}
        r,calls=run(d);assert not r['ok'] and r['networkStatus']=='error' and not r['targets'] and vurl('RU Peg') not in calls,r
    print('CAMPAIGN_ID_MISMATCH_FOREIGN_LINK_DETAIL_CONFLICT_PASS')
    # Empty verified list is valid; malformed list, missing detail and failure are not empty success.
    for data0 in [{}, {ACTIVE_URL:'<html>login required</html>'}, {ACTIVE_URL:list_page([campaign(101,'one')])}, {ACTIVE_URL:list_page([campaign(101,'one',url='https://evil.invalid/v2/campaigns/101')])}]:
        r,_=run(data0);assert not r['ok'] and r['networkStatus']=='error' and not r['targets'],r
    r,_=run({ACTIVE_URL:list_page([])});assert r['ok'] and r['networkStatus']=='ok' and not r['targets'],r
    print('CAMPAIGN_VERIFIED_EMPTY_VS_NETWORK_FAILURE_PASS')
    # Missing/invalid coordinates cannot be verified; cross-band range is not a numeric pair.
    for obj in [vsx('RU Peg',25135,ra='NaN'),vsx('RU Peg',25135,dec='91')]:
        d={ACTIVE_URL:list_page([campaign(101,'one')]),OFFICIAL_URL+'101':detail([target('RU Peg',25135)]),vurl('RU Peg'):obj};r,_=run(d);assert not r['ok'] and not r['targets'],r
    d={ACTIVE_URL:list_page([campaign(101,'one')]),OFFICIAL_URL+'101':detail([target('RU Peg',25135)]),vurl('RU Peg'):vsx('RU Peg',25135,bright='9.5 V',faint='13.0 B')};r,_=run(d);assert r['targets'][0]['brightMag'] is None and r['targets'][0]['faintMag'] is None and '/' in r['targets'][0]['magRange'],r
    print('CAMPAIGN_COORDINATE_AND_SAME_BAND_RANGE_PASS')
    # Hard bounds and duplicate exact OID (multiple campaigns) select latest once.
    rows=[campaign(i,'campaign '+str(i)) for i in range(1,35)]
    d={ACTIVE_URL:list_page(rows,[MAX_PAGES+1])}
    for i in range(1,35):d[OFFICIAL_URL+str(i)]=detail([target('RU Peg',25135)])
    d[vurl('RU Peg')]=vsx('RU Peg',25135)
    r,calls=run(d,max_stars=1);assert r['ok'] and r['truncated'] and len(r['targets'])==1 and len(calls)==3 and len(r['notices'])==MAX_DETAILS,r
    print('CAMPAIGN_BOUNDED_DEDUP_PASS')
    # Later detail timeout preserves targets already verified in an early batch.
    rows=[campaign(i,'campaign '+str(i)) for i in range(1,9)]
    d={ACTIVE_URL:list_page(rows)}
    for i in range(3,9):d[OFFICIAL_URL+str(i)]=detail([target('RU Peg',25135)])
    d[vurl('RU Peg')]=vsx('RU Peg',25135)
    # Missing details #2 and #1 simulate later-batch timeouts, not empty campaigns.
    r,calls=run(d,max_stars=25)
    assert r['ok'] and r['networkStatus']=='partial' and r['truncated'] and len(r['targets'])==1,r
    assert calls.count(vurl('RU Peg'))==1 and calls.index(vurl('RU Peg')) < calls.index(OFFICIAL_URL+'2'),calls
    print('CAMPAIGN_LATER_BATCH_TIMEOUT_PRESERVES_EARLY_TARGET_PASS')
    # Public native entrypoint delegates new feed, uses no authentication and limits reads.
    class Resp:
        def __init__(self,url,text):self.url=url;self.text=text.encode()
        def geturl(self):return self.url
        def read(self,n):assert 0<n<=2*1024*1024+1;return self.text
        def __enter__(self):return self
        def __exit__(self,*a):return False
    # Campaign dates are UTC, not the user's local calendar date. Exercise
    # both sides of midnight explicitly, independently of the host timezone.
    clock_cases=[
        (datetime(2026,12,29,21,0,0,tzinfo=timezone.utc), timezone(timedelta(hours=3))),
        (datetime(2026,12,30,1,0,0,tzinfo=timezone.utc), timezone(timedelta(hours=-7))),
        (datetime(2026,12,30,12,0,0,tzinfo=timezone.utc), timezone.utc),
    ]
    for frozen,local_zone in clock_cases:
        class FrozenDateTime(datetime):
            @classmethod
            def now(cls,tz=None):
                if tz is None:return frozen.astimezone(local_zone).replace(tzinfo=None)
                return frozen.astimezone(tz)
        assert FrozenDateTime.now(timezone.utc).date()==frozen.date()
        if local_zone!=timezone.utc:assert FrozenDateTime.now().date()!=frozen.date()
        start=end=frozen.date().isoformat()
        public={ACTIVE_URL:list_page([campaign(101,'one',start=start+' (UTC)',end=end+' (UTC)')]),OFFICIAL_URL+'101':detail([target('RU Peg',25135)],dates=f'{start} – {end}'),vurl('RU Peg'):vsx('RU Peg',25135)}
        def fake(req,*a,**kw):
            assert not req.has_header('Authorization');assert kw.get('timeout',7)<=6
            return Resp(req.full_url,public[req.full_url])
        # Replace only the backend's clock reference, not the global datetime
        # module used by parsers or other tests. Isolate in-process feed caches.
        clock=SimpleNamespace(**{**vars(datetime_module),'datetime':FrozenDateTime})
        with patch.object(core,'datetime',clock), patch.object(S,'_campaign_feed_cache',{}), patch.object(S,'_campaign_feed_rate_limit',None), patch.object(S,'_urlopen_with_ssl_fallback',side_effect=fake):
            r=S.fetch_live_aavso_campaign_targets();n=S.fetch_live_aavso_notices()
        assert r['ok'] and len(r['targets'])==1 and r['officialUrl']==OFFICIAL_URL and r['fetchedAt']==frozen.isoformat(),r
        assert n['ok'] and len(n['notices'])==1 and not n['targets'] and n['fetchedAt']==frozen.isoformat(),n
        print('CAMPAIGN_NATIVE_UTC_BOUNDARY_PASS', frozen.isoformat(), local_zone)
    print('CAMPAIGN_NATIVE_ACTIONS_PASS')
    print('ACTIVE_CAMPAIGN_ALL_PASS')
if __name__=='__main__':suite()
