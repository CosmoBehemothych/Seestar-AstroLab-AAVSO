from pathlib import Path
import sys,json,time
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
index=root/'Source_and_Build/pwa_mobile_and_electron/index.html'
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,args=['--no-sandbox'])
 for v in ['ux' if (index.parent/'astrolab_ux_shell.js').exists() and 'astrolab_ux_shell.js' in index.read_text() else 'classic']:
  c=b.new_context(viewport={'width':1920,'height':1080},locale='ru-RU');c.route('http://**/*',lambda r:r.abort());c.route('https://**/*',lambda r:r.abort())
  c.add_init_script("try {localStorage.setItem('seestar_user_lang','ru');localStorage.setItem('seestar_lang','ru')} catch(e) {}")
  p=c.new_page();p.set_default_timeout(10000);errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
  p.goto(index.as_uri()+'?lang=ru',wait_until='domcontentloaded')
  for id in ['btnCloseSplash','uxgTourSkip']:
   if p.locator('#'+id).is_visible():p.locator('#'+id).click()
  p.wait_for_function('!!window.getAstroLabVerifiedTarget && Array.isArray(window.AAVSO_URGENT_CATALOGUE)')
  print(v,'loaded',len(p.evaluate('window.AAVSO_URGENT_CATALOGUE')),errors,flush=True)
  assert not errors,errors
  print('fields', p.evaluate("()=>[...document.querySelectorAll('input')].map(e=>e.id).filter(k=>/Radar|starid|^ra$|^dec$/.test(k))"),flush=True)
  baseline=p.evaluate("()=>window.AAVSO_URGENT_CATALOGUE.map(({star,auid,ra,dec,chart,kname,kmag,identityStatus,identitySource,pubDate})=>({star,auid,ra,dec,chart,kname,kmag,identityStatus,identitySource,pubDate}))")
  assert len(baseline)==1000 and len({x['star'] for x in baseline})==1000
  official={'W UMa':'000-BBQ-676','SZ Lyn':'000-BBP-158','T CrB':'000-BBW-825','SS Cyg':'000-BCP-220','CH Cyg':'000-BCG-667','R CrB':'000-BBW-575','U Gem':'000-BBN-884','RS Oph':'000-BBZ-452','SY Mus':'000-BCW-457','U Sco':'000-BBX-412','S CrB':'000-BBW-063','V1309 Sco':'000-BFT-812','RZ Cas':'000-BBF-490'}
  assert {x['star']:x['auid'] for x in baseline if x['auid']}==official
  assert all(x['chart']==x['kname']==x['kmag']=='' and x['identityStatus']=='planning' and not x.get('pubDate') for x in baseline)
  assert all(x['identitySource'].startswith('https://vsx.aavso.org/') if x['star'] in official else not x['identitySource'] for x in baseline)
  # Contradictory live-cache row cannot overwrite independently checked planning identity, and a new malformed AUID is not displayed as an ID.
  merged=p.evaluate(r"""()=>{window.mergeLiveAavsoTargetsIntoCatalog([{star:'V1309 Sco',ra:260.28333,dec:-30.71667,auid:'000-BSK-301',chart:'FAKE',kname:'FAKE',kmag:'10.0',isLiveTargetTool:true},{star:'QA LIVE PLANNING',ra:150,dec:30,auid:'AAVSO',chart:'FAKE',kname:'FAKE',kmag:'10.0',isLiveTargetTool:true}],'target_tool',false);return window.AAVSO_URGENT_CATALOGUE.filter(x=>['V1309 Sco','QA LIVE PLANNING'].includes(x.star)).map(({star,auid,ra,dec,chart,kname,kmag})=>({star,auid,ra,dec,chart,kname,kmag}))}""")
  assert next(x for x in merged if x['star']=='V1309 Sco')['ra']==269.38725
  assert next(x for x in merged if x['star']=='V1309 Sco')['auid']=='000-BFT-812'
  assert next(x for x in merged if x['star']=='QA LIVE PLANNING')['auid']==''
  assert all(x['chart']==x['kname']==x['kmag']=='' for x in merged)
  assert p.evaluate('window.getAstroLabVerifiedTarget()===null')
  p.evaluate('window.resetLiveAavsoTargetsToBaseline()')
  seed=p.evaluate("()=>window.AAVSO_URGENT_CATALOGUE.filter(x=>['W UMa','V1309 Sco','SY Mus'].includes(x.star)).map(({star,auid,ra,dec,chart,kname,kmag,identityStatus})=>({star,auid,ra,dec,chart,kname,kmag,identityStatus}))")
  assert all(x['chart']==x['kname']==x['kmag']=='' and x['identityStatus']=='planning' for x in seed)
  assert next(x for x in seed if x['star']=='V1309 Sco')['ra']==269.38725
  assert next(x for x in seed if x['star']=='W UMa')['auid']=='000-BBQ-676'
  assert p.evaluate("()=>!window.AstroLabCore.areSameStar('W UMa','000-BBP-815')&&window.AstroLabCore.areSameStar('W UMa','000-BBQ-676')")
  if v=='ux':
   p.locator('#uxNav-session').click()
  def expose(id):
   # The original workflow auto-collapses the observer accordion after a successful load.
   # Reopen through real user-visible summary clicks, not force-visible DOM modifications.
   if v=='ux' and p.evaluate('window.AstroLabUXSession.currentStep')!=0:
    p.locator('#uxStep-0').click()
   el=p.locator('#'+id)
   for details in el.locator('xpath=ancestor::details[not(@open)]').all()[::-1]:
    summary=details.locator(':scope>summary')
    if summary.is_visible():summary.click()
   el.wait_for(state='visible',timeout=12000);return el
  # Feed old coordinates via public Radar selection function (normal card click calls it); no target permission.
  p.evaluate("window.selectRadarOrUrgentTarget('V1309 Sco',260.28333,-30.71667,'X19482A','000-BSK-305','11.2')")
  assert p.evaluate("()=>window.getAstroLabVerifiedTarget()===null&&document.querySelector('#chart').value===''&&document.querySelector('#kname').value===''&&document.querySelector('#kmag').value===''"), 'old radar identity promoted'
  assert p.locator('#btnConvert').is_disabled()
  # Manual coordinates cannot create verification.
  p.locator('#ra').evaluate("e=>{e.value='260.28333';e.dispatchEvent(new Event('input',{bubbles:true}))}");p.locator('#dec').evaluate("e=>{e.value='-30.71667';e.dispatchEvent(new Event('input',{bubbles:true}))}")
  assert p.evaluate('window.getAstroLabVerifiedTarget()===null')
  # Native mocked official lookup only, not fake GUI state. VSP response independent and optional.
  p.evaluate(r"""()=>{window.__lookupCount=0;window.__offline=false;window.pywebview={api:{backend_query_aavso_star:async({star,scopeModel})=>{window.__lookupCount++;if(window.__offline)return {ok:false};let n=star.toLowerCase(),a=n==='000-bbp-815'?['AA Cnc',129.34521,26.20656,'000-BBP-815']:n==='w uma'?['W UMa',145.93946,55.95253,'000-BBQ-676']:['V1309 Sco',269.38725,-30.71944,'000-BFT-812'];return {ok:true,main_id:a[0],ra:a[1],dec:a[2],auid:a[3],source:'AAVSO VSX api.object',identity_retrieved_at:Date.now()/1000}},save_store_item:async()=>true,backend_fetch_aavso_light_curve:async()=>({ok:true,hasAavsoData:false,otherObserversPoints:[],userAavsoPoints:[]})}}}""")
  expose('btnFetchAll').click();p.wait_for_function("window.getAstroLabVerifiedTarget()?.id==='V1309 Sco'",timeout=30000)
  verified=p.evaluate('window.getAstroLabVerifiedTarget()');print(v,'verified',verified,flush=True)
  assert verified['ra_deg']==269.38725 and verified['source']=='AAVSO VSX api.object' and verified['auid']=='000-BFT-812'
  p.locator('#ra').evaluate("e=>{e.value='260.28333';e.dispatchEvent(new Event('input',{bubbles:true}))}");assert p.evaluate('window.getAstroLabVerifiedTarget()===null')
  # A previous successful retrieval remains truthful, but current edited fields are not verified.
  assert p.evaluate("document.querySelector('#serverErrorBanner').dataset.identity==='live' && document.querySelector('#serverErrorBanner').dataset.identityVerification==='unverified'")
  notices=[]
  for loc_lang in ('en','ru','es','de','fr','zh','cs','ber'):
   p.evaluate("lang=>{const el=document.querySelector('#langSelect');el.value=lang;el.dispatchEvent(new Event('change',{bubbles:true}));window.AstroLabCatalogStatus.render()}",loc_lang)
   notices.append(p.locator('#catalogueCurrentIdentityNotice').text_content())
  assert len(set(notices))==8 and all(n and 'SIMBAD + VSP' in n for n in notices),notices
  p.evaluate("()=>{const el=document.querySelector('#langSelect');el.value='ru';el.dispatchEvent(new Event('change',{bubbles:true}));window.AstroLabCatalogStatus.render()}")
  # Offline after previously verified catalogue result: exact cached proof, not seed.
  p.evaluate('window.__offline=true');expose('btnFetchAll').click();p.wait_for_function("window.getAstroLabVerifiedTarget()?.id==='V1309 Sco'",timeout=30000)
  assert p.evaluate('window.getAstroLabVerifiedTarget().ra_deg===269.38725')
  assert p.evaluate("document.querySelector('#serverErrorBanner').dataset.identityVerification==='verified' && !document.querySelector('#catalogueCurrentIdentityNotice')")
  p.evaluate('window.__offline=false');expose('starid').fill('000-BBP-815');expose('btnFetchAll').click();p.wait_for_function("window.getAstroLabVerifiedTarget()?.id==='AA Cnc'",timeout=30000)
  assert p.evaluate("window.getAstroLabVerifiedTarget().auid==='000-BBP-815'")
  expose('starid').fill('W UMa');assert p.evaluate('window.getAstroLabVerifiedTarget()===null');expose('btnFetchAll').click();p.wait_for_function("window.getAstroLabVerifiedTarget()?.id==='W UMa'",timeout=30000)
  assert p.evaluate("window.getAstroLabVerifiedTarget().auid==='000-BBQ-676'")
  print(v,'PASS official lookup, cache, alias, manual edit, Radar fallback',errors,flush=True)
  c.close()
 b.close()
