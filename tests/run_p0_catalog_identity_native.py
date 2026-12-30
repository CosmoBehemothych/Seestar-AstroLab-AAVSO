import sys, pathlib, importlib.util, json, time, urllib.parse, contextlib, io
from unittest.mock import patch
root=pathlib.Path(__file__).resolve().parents[1]/"Source_and_Build"/"backend"
sys.path.insert(0,str(root))
header=['Name','Type','RA','DEC','Valid Reference Stars','Reference magnitude','Mag(obs)','Mag(err)','X Axis','Y Axis','EXP','EXP start','EXP start(JD)','EXP start(MJD)','EXP end','EXP end(JD)','EXP end(MJD)','Is Variable','SNR']
def raw(ra,dec):
 def row(name,typ,r,d,ref,m): return [name,typ,r,d,4,ref,m,.02,100,100,10,'2026-10-25T01:00:00',2461300.1,61300,'2026-10-25T01:00:10',2461300.100115741,61300.000115741,'true',100]
 rows=[header]+[row('ref'+str(i),'Reference star',ra+.01*i,dec,m,m-.02) for i,m in enumerate([10,11,12,13])]+[row('','Non-reference star',ra,dec,'/',10.38)]
 return '\n'.join(','.join(map(str,r)) for r in rows)
def payload(star, ra,dec,raw_ra,raw_dec):
 return dict(datasetSource='seestar_per_frame',simbadLoaded=True,catalogRa=ra,catalogDec=dec,catalogStar=star,starid=star,perFrameFiles=[dict(name='synthetic.csv',text=raw(raw_ra,raw_dec))],scopeModel='S30PRO',obscode='TEST',ra=str(ra),dec=str(dec),chart='na')
for v in ['candidate']:
 spec=importlib.util.spec_from_file_location('identity_core_'+v,root/'astrolab_backend_core.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 E=mod.PhotometryBackendEngine;S=mod.AavsoNativeAndStorageService
 wrong=payload('V1309 Sco',260.28333,-30.71667,260.28333,-30.71667)
 def mock_open(req,timeout=0):
  url=req.full_url; q=urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
  if q.get('view')!=['api.object']: raise OSError('synthetic endpoint unavailable')
  ident=q.get('ident',[''])[0]
  if ident.upper()=='000-BBP-815':name,auid,ra,dec='AA Cnc','000-BBP-815',129.34521,26.20656
  elif ident.lower()=='v1309 sco':name,auid,ra,dec='V1309 Sco','000-BFT-812',269.38725,-30.71944
  elif ident.lower()=='w uma':name,auid,ra,dec='W UMa','000-BBQ-676',145.93946,55.95253
  else:raise OSError('fixture not present')
  return contextlib.closing(io.BytesIO(f'<VSXObject><Name>{name}</Name><AUID>{auid}</AUID><RA2000>{ra}</RA2000><Declination2000>{dec}</Declination2000></VSXObject>'.encode()))
 with patch.object(S,'_urlopen_with_ssl_fallback',side_effect=mock_open),patch.object(S,'load_storage_db',return_value={'points':[]}):
  ret=E.convert_export_payload(wrong);assert not ret['ok'],ret
  wrong['catalogIdentity']={'verified':True,'source':'AAVSO VSX api.object','retrieved_at':time.time()*1000,'ra_deg':260.28333,'dec_deg':-30.71667};assert not E.convert_export_payload(wrong)['ok']
  assert E.verified_fits_target({'verified':True,'id':'V1309 Sco','ra_deg':260.28333,'dec_deg':-30.71667}) is None
  live=S.query_aavso_star('V1309 Sco','S30PRO');assert live['ok'] and live['auid']=='000-BFT-812',live
  assert not E.convert_export_payload(wrong)['ok']
  assert not E.convert_export_payload(payload('V1309 Sco',269.38725,-30.71944,260.28333,-30.71667))['ok']
  right=payload('V1309 Sco',269.38725,-30.71944,269.38725,-30.71944)
  result=E.convert_export_payload(right);assert result['ok'] and result['count']==1 and not result['storageSaved'],result
  assert E.verified_fits_target({'verified':True,'id':'V1309 Sco','ra_deg':269.38725,'dec_deg':-30.71944,'chartid':'FAKE'})['chartid'] is None
  aa=S.query_aavso_star('000-BBP-815','S30PRO');assert aa['ok'] and aa['main_id']=='AA Cnc',aa
  wu=S.query_aavso_star('W UMa','S30PRO');assert wu['ok'] and wu['auid']=='000-BBQ-676',wu
  assert E.verified_catalog_identity('W UMa',129.34521,26.20656) is None
  # Cache remains useful after hour and offline; no new query on converter.
  with patch.object(mod.time,'time',return_value=time.time()+2*3600),patch.object(S,'_urlopen_with_ssl_fallback',side_effect=OSError('offline')):
   assert E.convert_export_payload(right)['ok']
  with patch.object(mod.time,'time',return_value=time.time()+31*86400):assert not E.convert_export_payload(right)['ok']
  print(v,'PASS: forged identity, wrong coords, official identity + science row, FITS forged chart, AA Cnc vs W UMa, valid 2h cache, expiry 31d')
