"""Synthetic official-catalogue transport fixtures for tests only.
Exercises the real resolver and catalogue-load button. Never sets scientific
verification flags, never uses Radar as authority, never performs external I/O.
"""
from unittest.mock import patch
import io,xml.sax.saxutils as xml

def prime_native(service, name, ra, dec, auid='000-AAA-001'):
    body='<VSXObject><Name>{}</Name><AUID>{}</AUID><RA2000>{}</RA2000><Declination2000>{}</Declination2000></VSXObject>'.format(xml.escape(name),xml.escape(auid),ra,dec)
    def fetch(req,*a,**kw):
        if 'view=api.object' in req.full_url:return io.BytesIO(body.encode())
        raise TimeoutError('synthetic official catalogue fixture; no real network')
    with patch.object(service,'_urlopen_with_ssl_fallback',side_effect=fetch):
        result=service.query_aavso_star(name)
    assert result['ok'] and result['main_id']==name and result['ra']==ra and result['dec']==dec,result
    return result

JS_CATALOG_FIXTURE=r'''
window.qaVerifyCatalogue=async function(name,ra,dec,auid='000-AAA-001',chartid='QA-CHART'){
 const $=id=>document.getElementById(id), delay=ms=>new Promise(r=>setTimeout(r,ms));
 const api=window.pywebview?.api||{};
 api.backend_query_aavso_star=async p=>{
  if(!window.AstroLabCore.areSameStar(p.star,name))return {ok:false,error:'Synthetic catalogue fixture has only the requested target'};
  const prof=window.AstroLabCore.getScopeProfile(p.scopeModel||window._currentScopeModel||'S50');
  return {ok:true,star:name,main_id:name,ra,dec,auid,source:'AAVSO VSX api.object',identity_retrieved_at:Date.now()/1000,identity_provenance:'official_catalog_v1',requested_identifier:p.star,
   vsp_chart:{chartid,star:name,auid,ra,dec,photometry:[{auid:'000-BJR-416',bands:[{band:'V',mag:11.456,error:.02}]}]},vsp_requested_fov_arcmin:prof.vspFovArcmin,vsp_requested_mag_limit:prof.magLimit,vsp_retrieved_at:Date.now()/1000,vsp_source:'AAVSO VSP HTTPS'};
 };
 if(!api.backend_fetch_aavso_light_curve)api.backend_fetch_aavso_light_curve=async()=>({ok:true,hasAavsoData:false,otherObserversPoints:[],userAavsoPoints:[],networkStatus:'no_data'});
 window.pywebview={...(window.pywebview||{}),api};
 $('starid').value=name;$('starid').dispatchEvent(new Event('input',{bubbles:true}));
 // Actual application's catalogue-load handler and its operation lifecycle.
 $('btnFetchAll').click();
 const deadline=Date.now()+10000;
 while(Date.now()<deadline){const t=window.getAstroLabVerifiedTarget();if(t?.id===name&&Math.abs(t.ra_deg-ra)<1e-8&&Math.abs(t.dec_deg-dec)<1e-8)return t;await delay(20);}
 throw Error('Synthetic official catalogue lookup did not verify '+name+' '+JSON.stringify(window.AstroLabCatalogStatus?.snapshot()));
};
'''

def with_catalog_fixture(html):
    return html.replace('</body>','<script>'+JS_CATALOG_FIXTURE+'</script></body>')

def verify_ui(page,name,ra,dec,auid='000-AAA-001',chartid='QA-CHART'):
    page.evaluate("()=>{"+JS_CATALOG_FIXTURE+"}")
    return page.evaluate('args=>window.qaVerifyCatalogue(...args)',[name,ra,dec,auid,chartid])
