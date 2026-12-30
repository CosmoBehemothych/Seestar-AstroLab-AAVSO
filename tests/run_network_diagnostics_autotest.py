#!/usr/bin/env python3
"""Actual settings diagnostics button; no external connections, no AAVSO writes."""
import os, pathlib, json, tempfile
from playwright.sync_api import sync_playwright
from capture_a9_guide_screens import startup, click, route, visible
from ux_secondary_navigation import show_settings_control
R=pathlib.Path(__file__).resolve().parents[1]
LOCALES=os.environ.get('ASTROLAB_NETWORK_LANGS','ru,en,es,de,fr,zh,cs,ber').split(',')
REPORT=pathlib.Path(os.environ.get('ASTROLAB_NETWORK_REPORT',tempfile.mkdtemp(prefix='network-qa-')))
REPORT.mkdir(parents=True,exist_ok=True)
NAMES=['AAVSO VSX VOTable','AAVSO VSP HTTPS','AAVSO AID public (api.delim)','VizieR Strasbourg (VSX)','VizieR Harvard (VSX)','CDS Strasbourg','IDIA','CfA Harvard']
SERVICES=['VSX','VSP','AID','VizieR','VizieR','SIMBAD','SIMBAD','SIMBAD']
STATES=[['ok']*8,['ok','http','unexpected','ok','timeout','error','ok','http'],['error']*8]
opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
results=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(**opts)
    for lang in LOCALES:
        ctx=browser.new_context(viewport={'width':1366,'height':768},locale=lang,reduced_motion='reduce',service_workers='block')
        ctx.route('https://**/*',lambda r:r.abort());ctx.route('http://**/*',lambda r:r.abort())
        ctx.add_init_script('''(()=>{window.qa={calls:0,rows:[]};window.pywebview={api:{save_store_item:async()=>true,backend_diagnose_public_catalogues:async()=>{qa.calls++;return {ok:true,rows:qa.rows}}}}})()''')
        page=ctx.new_page();err=[];page.on('pageerror',lambda e:err.append(str(e)));page.goto((R/'Source_and_Build/pwa_mobile_and_electron/index.html').as_uri()+'?lang='+lang,wait_until='domcontentloaded');page.wait_for_timeout(350);startup(page,True,lang)
        assert page.evaluate('qa.calls')==0
        page.evaluate('''()=>{let el=document.getElementById('starid');el.value='W UMa';let c=AstroLabCatalogStatus;c.target('W UMa');c.update('identity',{state:'live',source:'AAVSO VSX Direct',retrievedAt:Date.UTC(2026,11,30,11,0)});c.update('vsp',{state:'cached',source:'AAVSO VSP HTTPS',retrievedAt:Date.UTC(2026,11,30,10,0)});Object.assign(window._STATE_CURVES,{star:'W UMa',aavsoNetworkStatus:'cached_error',aavsoSourceUsed:'AAVSO AID public',aavsoRetrievedAt:Date.UTC(2026,11,30,9,0)});c.render()}''')
        route(page,'settings');show_settings_control(page,'btnDiagnose');click(page,'btnToggleNetLog') if not page.locator('#statusWrapper').is_visible() else None
        snapshot=page.evaluate('AstroLabCatalogStatus.snapshot()')
        assert snapshot['aid']['state']=='cached_error',snapshot
        assert page.locator('#bentoSimbadPill').get_attribute('data-catalogue-state')=='live'
        assert page.locator('#bentoVspApiPill').get_attribute('data-catalogue-state')=='cached'
        assert page.locator('#bentoVizierPill').get_attribute('data-catalogue-state')=='none'
        for scenario,states in enumerate(STATES):
            rows=[dict(service=service,name=name,state=state,**({'http':429} if state=='http' else {})) for service,name,state in zip(SERVICES,NAMES,states)]
            page.evaluate('(rows)=>qa.rows=rows',rows)
            before=page.evaluate('qa.calls');click(page,'btnDiagnose');page.wait_for_function('(n)=>qa.calls===n&&!document.getElementById("btnDiagnose").disabled',arg=before+1)
            log=page.locator('#statusBox').inner_text();assert log.count('✓ ')==states.count('ok') and log.count('⚠ ')==len(states)-states.count('ok'),(lang,scenario,log)
            assert '2026-12-30 11:00 UTC' in log and '2026-12-30 10:00 UTC' in log and '2026-12-30 09:00 UTC' in log and 'W UMa' in log and 'Python' in log,(lang,log)
            assert all(name in log for name in NAMES) and 'corsfix' not in log and '(TAP)' not in page.locator('#bentoSimbadPill').inner_text(),(lang,log)
            assert page.evaluate('AstroLabCatalogStatus.snapshot()')==snapshot
            results.append({'locale':lang,'route':'native','scenario':scenario,'log':log})
            if lang=='ru' and scenario==1:page.locator('#btnDiagnose').scroll_into_view_if_needed();page.screenshot(path=str(REPORT/'network_ru_partial.png'),animations='disabled')
        # Unknown target is not allowed to borrow a previous target's green status.
        page.evaluate('''()=>{let el=document.getElementById('starid');el.value='SS Cyg';el.dispatchEvent(new Event('input',{bubbles:true}));}''')
        assert page.locator('#bentoSimbadPill').get_attribute('data-catalogue-state')=='none'
        assert page.locator('#bentoVspApiPill').get_attribute('data-catalogue-state')=='none'
        assert not err,err
        ctx.close();print('NETWORK_NATIVE_PASS',lang,flush=True)
        # True browser route: no native bridge or loopback service. Route the fixed public
        # probes only, with deterministic results and CORS headers. Never proxy traffic.
        ctx=browser.new_context(viewport={'width':1366,'height':768},locale=lang,reduced_motion='reduce',service_workers='block')
        calls=[];scenario=[0]
        def fixture(r):
            u=r.request.url
            if '127.0.0.1' in u:r.abort();return
            name=None;body='';ctype='application/json'
            if 'view=query.votable' in u and 'W+UMa' in u:name=NAMES[0];body='<VOTABLE><FIELD/><TR><TD>W UMa</TD></TR></VOTABLE>';ctype='application/xml'
            elif '/vsp/api/chart/' in u and 'W+UMa' in u:name=NAMES[1];body='{"chartid":"A-123","photometry":[]}'
            elif 'view=api.delim' in u and 'W+UMa' in u:name=NAMES[2];body='JD^Magnitude^Band\n';ctype='text/plain'
            elif 'SELECT+TOP+1' in u:
                for host,n in [('tapvizier.cds.unistra.fr',NAMES[3]),('tapvizier.cfa.harvard.edu',NAMES[4]),('simbad.cds.unistra.fr',NAMES[5]),('simbad.idia.ac.za',NAMES[6]),('simbad.cfa.harvard.edu',NAMES[7])]:
                    if host in u:name=n;body='{"metadata":[{"name":"Name"}],"data":[["W UMa"]]}';break
            if name is None:r.abort();return
            calls.append(name);state=STATES[scenario[0]][NAMES.index(name)]
            if state=='error' or state=='timeout':r.abort();return
            r.fulfill(status=429 if state=='http' else 200,body='not a catalogue' if state=='unexpected' else body,content_type=ctype,headers={'Access-Control-Allow-Origin':'*'})
        ctx.route('https://**/*',fixture);ctx.route('http://**/*',fixture)
        page=ctx.new_page();err=[];page.on('pageerror',lambda e:err.append(str(e)));page.goto((R/'Source_and_Build/pwa_mobile_and_electron/index.html').as_uri()+'?lang='+lang,wait_until='domcontentloaded');page.wait_for_timeout(350);startup(page,True,lang)
        assert not calls,calls
        route(page,'settings');show_settings_control(page,'btnDiagnose');click(page,'btnToggleNetLog') if not page.locator('#statusWrapper').is_visible() else None
        for i,states in enumerate(STATES):
            scenario[0]=i;before=len(calls);click(page,'btnDiagnose');page.wait_for_function('!document.getElementById("btnDiagnose").disabled',timeout=15000)
            log=page.locator('#statusBox').inner_text();assert len(calls)==before+8,(lang,log,calls)
            assert log.count('✓ ')==states.count('ok') and log.count('⚠ ')==8-states.count('ok'),(lang,i,log)
            assert all(name in log for name in NAMES) and 'corsfix' not in log,(lang,log)
            results.append({'locale':lang,'route':'browser','scenario':i,'log':log})
        assert not err,err
        ctx.close();print('NETWORK_BROWSER_PASS',lang,flush=True)
    browser.close()
(REPORT/'network_ui_qa.json').write_text(json.dumps(results,ensure_ascii=False,indent=2));print('NETWORK_UI_ALL',len(results))
