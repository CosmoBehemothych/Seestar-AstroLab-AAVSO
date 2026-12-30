#!/usr/bin/env python3
"""Deterministic native diagnostic tests, covering exact public request contracts.
No external requests, no current-observation mutation, no secrets.
"""
import io, json, pathlib, sys, urllib.parse, urllib.error, copy, threading
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Source_and_Build'))
from backend.astrolab_backend_core import AavsoNativeAndStorageService as S, PhotometryBackendEngine as E

class Reply(io.BytesIO):
    status=200
    def __init__(self,url,raw):super().__init__(raw);self.url=url
    def geturl(self):return self.url
calls=[]
lock=threading.Lock()
mode='success'
def mock(req,timeout):
    url=req.full_url; p=urllib.parse.urlparse(url); q=urllib.parse.parse_qs(p.query)
    with lock:calls.append((url,req.header_items(),timeout))
    assert p.scheme=='https' and timeout==5 and not req.has_header('Authorization')
    assert req.get_method()=='GET' and ('W UMa' in q.get('ident',[]) or 'W UMa' in q.get('star',[]) or 'SELECT TOP 1' in q.get('query',[''])[0])
    assert 'apiToken' not in q and 'obscode' not in q
    if mode=='offline':raise urllib.error.URLError(TimeoutError())
    if q.get('view')==['query.votable']:
        raw=b'<VOTABLE><FIELD/><TR><TD>W UMa</TD></TR></VOTABLE>'
    elif q.get('view')==['api.delim']:
        assert float(q['tojd'][0])-float(q['fromjd'][0])<=0.101 and q['delimiter']==['^']
        raw=b'JD^Magnitude^Band\n'
        if mode=='partial':raw=b'<html>Access denied</html>'
    elif p.path=='/vsp/api/chart/':
        raw=b'{"chartid":"A-123","photometry":[]}'
        if mode=='partial':raise urllib.error.HTTPError(url,429,'rate limited',None,None)
    else:
        raw=b'{"metadata":[{"name":"Name"}],"data":[["W UMa"]]}'
        if mode=='partial' and p.hostname=='simbad.idia.ac.za':raise TimeoutError()
        if mode=='partial' and p.hostname=='simbad.cfa.harvard.edu':url='https://invalid.example/'
    return Reply(url,raw)

original=copy.deepcopy(E._catalog_identity_cache)
for mode in ('success','partial','offline'):
    calls.clear()
    with patch.object(S,'_urlopen_with_ssl_fallback',side_effect=mock):result=S.diagnose_public_catalogues()
    assert result['ok'] is True and result['target']=='W UMa' and len(result['rows'])==8 and len(calls)==8
    assert E._catalog_identity_cache==original
    assert all(set(r)<= {'service','name','state','http'} for r in result['rows'])
    states=[x['state'] for x in result['rows']]
    if mode=='success':assert states==['ok']*8,states
    if mode=='partial':assert states==['ok','http','unexpected','ok','ok','ok','timeout','unexpected'],states
    if mode=='offline':assert states==['timeout']*8,states
    print('NETWORK_BACKEND_PASS',mode,states)
print('NETWORK_BACKEND_ALL_PASS')
