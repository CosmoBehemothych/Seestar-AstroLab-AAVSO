#!/usr/bin/env python3
"""Independent alpha.7 acceptance against the owner-approved visual prototype.
The actual app entrypoint is opened in real Chromium; deterministic fixture only
for external providers/native bridge. Baseline mode proves the rejected alpha.6
is red, rather than treating an old green button suite as design acceptance.
No production DOM modifications, no AAVSO upload, no external communications.
"""
from pathlib import Path
import argparse,base64,hashlib,json,os,re,tempfile,shutil
from urllib.parse import urlparse,unquote
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
PWA=ROOT/'Source_and_Build/pwa_mobile_and_electron'
INDEX=PWA/'index.html'
RUNTIME_PWA=PWA
PROTOTYPE_SHA='8b6681080db87ae81d8301de99bc75d2285daf67170f2f1185037f8f50e5cbc4'
LOGO_SHA='8d0ec37f998cd5a0cf50fc5a16aa0def30a8dbf54d6d06ef4554e4c8fa0d728c'
HERO_SHA='081c7354589d5f11255538be8e5c3be19609d7e9b0a28294a9ff00b96a7c6189'
LANGS=('ru','en','es','de','fr','zh','cs','ber')
VIEWPORTS=((1920,1080),(1366,768))
BRIDGE=r'''window.alpha7QA={catalog:'partial',aid:'live',calls:[]};
const qa=window.alpha7QA,chart={chartid:'QA-VSP-LIVE',auid:'000-BBP-158',star:'SZ Lyn',ra:'08:09:35.75',dec:'+44:28:17.62',photometry:[{auid:'000-QAA-002',ra:'08:10:01.00',dec:'+44:28:30.00',label:'97',bands:[{band:'V',mag:9.7,error:.02},{band:'B',mag:10.1,error:.03}]}]};
qa.chart=chart;
window.pywebview={api:{
get_all_store:async()=>qaNativeGet(),save_store_item:async(k,v)=>qaNativeSave(k,v),delete_store_item:async k=>qaNativeDelete(k),
backend_get_credential_status:async()=>({ok:true,target_tool:false,aid:false,persistentAvailable:true,states:{target_tool:'missing',aid:'missing'}}),
backend_get_converted_history:async()=>({ok:true,hasData:false,points:[],sessions:[]}),
backend_fetch_live_aavso_campaign_targets:async()=>({ok:true,targets:[]}),
backend_fetch_aavso_target_tool_targets:async()=>({ok:true,targets:[]}),
backend_check_github_latest_release:async()=>({ok:true,latestVersion:'1.0.0',releaseUrl:'https://example.invalid/never-open'}),
backend_query_aavso_star:async p=>{qa.calls.push(['catalog',p.star]);if(qa.catalog==='offline')return {ok:false,error:'QA isolated offline'};
 const id={ok:true,star:'SZ Lyn',main_id:'SZ Lyn',auid:'000-BBP-158',ra:122.39896,dec:44.47156,otype_txt:'DSCT',magRange:'9.0 - 9.7',source:'AAVSO VSX api.object',identity_retrieved_at:Date.now()/1000,identity_provenance:'official_catalog_v1',requested_identifier:p.star};
 if(qa.catalog==='live')Object.assign(id,{vsp_chart:chart,vsp_requested_fov_arcmin:88,vsp_requested_mag_limit:14.5,vsp_retrieved_at:Math.floor(Date.now()/1000),vsp_source:'AAVSO VSP HTTPS'});
 return id;},
backend_fetch_aavso_light_curve:async p=>{qa.calls.push(['aid',p.star]);if(qa.aid==='offline')return {ok:false,networkStatus:'error',otherObserversPoints:[],userAavsoPoints:[]};return {ok:true,networkStatus:'ok',hasAavsoData:true,sourceUsed:'AID QA',otherObserversPoints:Array.from({length:12},(_,i)=>({jd:2461360+i*.02,mag:9.2+.04*Math.sin(i),merr:.03,band:'TG',time_scale:'JD_UTC',mtype:'STD',source:'AAVSO_AID_DELIM',obscode:'QA'})),userAavsoPoints:[]};}
}};'''
def q(p,id):return p.locator('#'+id)
def visible(p,id):return q(p,id).count()==1 and q(p,id).is_visible()
def click(p,id):
    x=q(p,id);assert x.count()==1,f'missing/duplicate {id}'
    x.click()
def go(p,route):
    if route=='fits':assert visible(p,'uxNav-fits') and p.locator('#uxgPro,#uxgBasic,#uxgMode').count()==0
    if route=='fits' and not p.evaluate("document.body.classList.contains('astrolab-pro-fits')"):p.once('dialog',lambda d:d.accept())
    click(p,'uxNav-'+route);p.wait_for_function('(r)=>window.AstroLabUXShell.currentRoute===r',arg=route)
def close_splash(p):
    splash=q(p,'splashModal')
    if splash.count() and splash.is_visible():
        if 'closing' not in (splash.get_attribute('class') or '') and visible(p,'btnCloseSplash'):
            click(p,'btnCloseSplash')
        splash.wait_for(state='hidden')
def close_startup(p):
    close_splash(p)
    if visible(p,'uxgTourSkip'):click(p,'uxgTourSkip')
def local_asset_hash(ref):
    if ref.startswith('data:'):data=base64.b64decode(ref.split(',',1)[1])
    else:
        uri=urlparse(ref)
        if uri.scheme not in ('','file'):return None
        path=(Path(unquote(uri.path)) if uri.scheme=='file' else RUNTIME_PWA/unquote(uri.path)).resolve()
        if not path.is_relative_to(RUNTIME_PWA.resolve()):return None
        if not path.is_file():return None
        data=path.read_bytes()
    return hashlib.sha256(data).hexdigest()
def asset_hashes(p,selector,custom=''):
    refs=p.locator(selector).evaluate("""(el,custom)=>{const a=[];for(const x of [el,...el.querySelectorAll('img')]){if(x.src)a.push(x.src);for(const pseudo of [null,'::after','::before']){const cs=getComputedStyle(x,pseudo);a.push(cs.backgroundImage);if(custom)a.push(cs.getPropertyValue(custom))}}return a}""",custom)
    urls=[]
    for ref in refs:
        if ref.startswith(('data:','file:')):urls.append(ref)
        else:urls.extend(m.group(1).strip('"\'') for m in re.finditer(r'url\(([^)]+)\)',ref))
    return {h for h in (local_asset_hash(x) for x in urls) if h}
def source_state(p):
    return p.evaluate("""()=>({dataset:window.getAstroLabScientificDatasetState?.(),star:document.querySelector('#starid').value,actualMode:['astrolab-lab-only','astrolab-pro-fits'].filter(c=>document.body.classList.contains(c)),exportDisabled:document.querySelector('#btnConvert').disabled})""")
def real_page(b,w,h,lang):
    c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,locale=lang,reduced_motion='reduce')
    # Reproduce the actual launcher mirror in the disposable exact app copy.
    store={k:lang for k in ('lang','seestar_lang','seestar_user_lang')}
    store.update(seestar_donate_launch_count='1',seestar_host_counted_this_launch='1')
    mirror=RUNTIME_PWA/'user_persistent_store.js'
    def persist():
        mirror.write_text('window.__SEESTAR_DISK_STORE__ = '+json.dumps(store,ensure_ascii=False)+';\n',encoding='utf-8')
    def save(k,v):
        store[k]=str(v)
        if k in ('lang','seestar_lang','seestar_user_lang'):
            for key in ('lang','seestar_lang','seestar_user_lang'):store[key]=str(v)
        persist();return True
    def delete(k):
        store.pop(k,None);persist();return True
    def launch():
        store['seestar_donate_launch_count']=str(int(store.get('seestar_donate_launch_count','0'))+1)
        store['seestar_host_counted_this_launch']='1';persist();return dict(store)
    persist();c.expose_function('qaNativeGet',lambda:dict(store));c.expose_function('qaNativeSave',save);c.expose_function('qaNativeDelete',delete);c.expose_function('qaNativeLaunch',launch)
    c.add_init_script(BRIDGE)
    def net(r):
        u=r.request.url
        # The real integration receives controlled responses, never a live request.
        if 'api.open-meteo.com/v1/forecast?' in u:
            r.fulfill(json={'current':{'cloud_cover':30,'relative_humidity_2m':45,'temperature_2m':12}},headers={'Access-Control-Allow-Origin':'*'})
        elif 'sim-tap/sync' in u:
            r.fulfill(status=503,json={'error':'QA offline direct route'},headers={'Access-Control-Allow-Origin':'*'})
        else:r.abort()
    c.route('http://**/*',net);c.route('https://**/*',net)
    p=c.new_page();p.set_default_timeout(10000);p.goto(INDEX.as_uri(),wait_until='domcontentloaded');p.wait_for_function('!!window.AstroLabUXShell')
    if visible(p,'splashLangSelect'):q(p,'splashLangSelect').select_option(lang)
    return c,p
def main():
    global INDEX,RUNTIME_PWA
    runtime=tempfile.TemporaryDirectory(prefix='astrolab-alpha7-native-qa-')
    RUNTIME_PWA=Path(runtime.name)/'pwa'
    shutil.copytree(PWA,RUNTIME_PWA)
    INDEX=RUNTIME_PWA/'index.html'
    a=argparse.ArgumentParser();a.add_argument('--baseline',action='store_true');a.add_argument('--output',type=Path,default=Path(tempfile.gettempdir())/'alpha7-acceptance-results');args=a.parse_args();out=args.output;out.mkdir(parents=True,exist_ok=True)
    records=[]
    def record(name,p,fn,snap=None):
        try:
            detail=fn();records.append({'check':name,'status':'PASS','detail':detail})
        except Exception as e:
            records.append({'check':name,'status':'FAIL','detail':str(e)[:1500]})
        if snap:
            try:p.screenshot(path=str(out/(snap+'.png')),animations='disabled')
            except Exception as e:records.append({'check':name+' screenshot','status':'FAIL','detail':str(e)[:300]})
    with sync_playwright() as pw:
        opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage','--mute-audio']}
        if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts)
        for w,h in VIEWPORTS:
            tag=f'{w}x{h}';ctx,p=real_page(b,w,h,'ru')
            close_splash(p)
            def first_run():
                assert visible(p,'uxgWelcome') and visible(p,'uxgTourStart'),'No deliberate welcome and explicit Start'
                assert q(p,'uxgBasic').count()==0 and visible(p,'uxNav-fits'),'Advanced mode must always be enabled'
                click(p,'uxgTourStart');q(p,'uxgTour').wait_for(state='visible');p.wait_for_function('window.AstroLabUXGuidance.tourStep===0');assert visible(p,'uxgTour')
                anc=p.locator('[data-uxg-tour-anchor=true]');anc.wait_for(state='visible');assert anc.count()==1 and anc.is_visible(),'No actual anchored tutorial element'
                route=p.evaluate('window.AstroLabUXShell.currentRoute');anchor=anc.evaluate('e=>e.id||e.getAttribute("data-ux-route-target")||e.className')
                step=q(p,'uxgTourStep').inner_text();click(p,'uxgTourNext');p.wait_for_function('window.AstroLabUXGuidance.tourStep===1')
                p.wait_for_function("document.querySelector('[data-uxg-tour-anchor=true]')?.getClientRects().length>0")
                assert q(p,'uxgTourStep').inner_text()!=step,'Next did not advance actual tutorial'
                moved=p.locator('[data-uxg-tour-anchor=true]').evaluate('e=>e.id||e.getAttribute("data-ux-route-target")||e.className')
                assert p.evaluate('window.AstroLabUXShell.currentRoute')!=route or moved!=anchor,'Next did not move to next actual target'
                click(p,'uxgTourBack');p.wait_for_function('window.AstroLabUXGuidance.tourStep===0');p.locator('[data-uxg-tour-anchor=true]').wait_for(state='visible');assert p.locator('[data-uxg-tour-anchor=true]').count()==1,'Back did not restore actual tutorial anchor'
                click(p,'uxgTourSkip');q(p,'uxgTour').wait_for(state='hidden');assert not visible(p,'uxgTour'),'Skip did not close tutorial'
                # Simulate the native host's next launch counter before real page reload.
                profile=p.evaluate('async()=>await qaNativeLaunch()')
                assert profile['seestar_donate_launch_count']=='2'
                p.reload(wait_until='domcontentloaded');p.wait_for_function('!!window.AstroLabUXShell')
                close_splash(p)
                assert not visible(p,'uxgWelcome') and not visible(p,'uxgTour'),'Completed tour unexpectedly repeated'
                assert q(p,'langSelect').input_value()=='ru' and p.evaluate('window.AstroLabUX.lang()')=='ru','Russian choice was lost after reload of native-style profile'
                assert q(p,'uxgBasic').count()==0 and visible(p,'uxNav-fits'),'Advanced mode must persist'
                click(p,'uxgTourReplay');p.wait_for_function('window.AstroLabUXGuidance.tourStep===0');assert visible(p,'uxgTour') or visible(p,'uxgWelcome'),'Replay did not open tutorial'
                p.keyboard.press('Escape');q(p,'uxgTour').wait_for(state='hidden');assert not visible(p,'uxgTour') and not visible(p,'uxgWelcome'),'Escape did not close tutorial'
            record('welcome_contextual_'+tag,p,first_run,'01_onboarding_'+tag)
            close_startup(p);go(p,'home')
            def logo():
                got=asset_hashes(p,'#uxBrand .ux-logo');assert LOGO_SHA in got,{'found':sorted(got),'expected':LOGO_SHA}
                return sorted(got)
            def hero():
                got=asset_hashes(p,'#uxCurrentSession','--ux-hero-photo');assert HERO_SHA in got,{'found':sorted(got),'expected':HERO_SHA}
                return sorted(got)
            def stats():
                ids=['uxStatSessions','uxStatStars','uxStatRadar','uxStatNight']
                assert visible(p,'uxHomeStats') and all(visible(p,id) for id in ids),'Missing four actual dashboard metrics'
                assert not visible(p,'uxHomeSessionDetails') and not visible(p,'uxSessionStatus') and p.locator('#uxHome-pro').count()==0, 'No false current session or removed PRO shortcut'
                assert visible(p,'uxgTourReplay') and visible(p,'uxNewSession'),'Missing prototype CTA pair'
                values={id:q(p,id).inner_text().strip() for id in ids};assert all(values.values()),values
                # A fresh isolation profile must not claim fabricated demo history.
                hist=p.evaluate('window.getObsTrackerRecords().length')
                assert hist==0,hist
                assert re.search(r'(?<!\d)0(?!\d)',values['uxStatSessions']),values
                assert re.search(r'(?<!\d)0(?!\d)',values['uxStatStars']),values
                assert not visible(p,'githubUpdateBanner'),'False update on mocked older available version'
                return values
            record('exact_logo_'+tag,p,logo);record('exact_photo_hero_'+tag,p,hero);record('live_dashboard_'+tag,p,stats,'02_home_empty_'+tag)
            def populated():
                # Isolated fixture uses the original history API, not injected markup.
                # Two records for alias-equivalent W UMa must count as 2 sessions, 1 star.
                p.evaluate("window.addObsTrackerRecord('W UMa','2026-11-25',10,10,'S30');window.addObsTrackerRecord('W Ursae Majoris','2026-11-26',10,10,'S30')")
                assert p.evaluate('window.getObsTrackerRecords().length')==2
                go(p,'session')
                if visible(p,'uxStep-0'):click(p,'uxStep-0')
                click(p,'btnModeLabOnly');q(p,'starid').fill('W UMa')
                if visible(p,'uxStep-1'):click(p,'uxStep-1')
                sample='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR\nW Ursae Majoris,Non-reference star,145.939,55.953,12,/,8.2,0.03,800,900,20.0s,2026.11.16 02:56:21,2461360.497465,61359.997465,2026.11.16 02:56:41,2461360.497697,61359.997697,true,22.0\n'
                with p.expect_file_chooser() as fc:click(p,'btnSelectCsvFile')
                fc.value.set_files({'name':'QA-summary-only.csv','mimeType':'text/csv','buffer':sample.encode()})
                p.wait_for_function('window.parseCurrentCsvPoints().length===1')
                for _ in range(3):
                    top=p.evaluate("""()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal']].filter(([id])=>{const e=document.getElementById(id);return e?.classList.contains('open')&&e.getClientRects().length}).sort((a,b)=>(parseInt(getComputedStyle(document.getElementById(b[0])).zIndex)||0)-(parseInt(getComputedStyle(document.getElementById(a[0])).zIndex)||0))[0]||null""")
                    if not top:break
                    click(p,top[1]);q(p,top[0]).wait_for(state='hidden')
                assert q(p,'btnConvert').is_disabled()
                go(p,'home')
                assert visible(p,'uxStatSessions') and visible(p,'uxStatStars') and visible(p,'uxStatRadar')
                def num(id):
                    t=q(p,id).inner_text();m=re.search(r'(?<!\d)(\d+)(?!\d)',t.replace('\u202f','').replace('\xa0',''));assert m,(id,t);return int(m.group(1))
                assert num('uxStatSessions')==2 and num('uxStatStars')==1,{'sessions':q(p,'uxStatSessions').inner_text(),'stars':q(p,'uxStatStars').inner_text()}
                catalogue=p.evaluate("window.AAVSO_URGENT_CATALOGUE.length")
                assert catalogue==num('uxStatRadar'),(catalogue,q(p,'uxStatRadar').inner_text())
                assert visible(p,'uxHomeSessionDetails') and visible(p,'uxSessionStatus') and 'W UMa' in q(p,'uxActiveStar').inner_text()
                assert p.evaluate("window.getAstroLabScientificDatasetState().source==='summary'") and q(p,'btnConvert').is_disabled()
                return {'sessions':2,'canonical_stars':1,'radar_count':catalogue,'scientific_source':'summary','export_enabled':False}
            record('dashboard_real_updates_'+tag,p,populated,'02b_home_with_data_'+tag)

            # Original quick controls must be reachable, without revealing the old entire header.
            def compact():
                go(p,'session')
                if visible(p,'uxContextSummary') and q(p,'uxContextDetails').get_attribute('open') is None:click(p,'uxContextSummary')
                old=['btnLogoHome','btnOpenDonateModal','btnOpenUrgentModal','btnOpenGraphGuideTop','btnOpenBeginnerGuideTop','btnOpenObsTracker']
                duplicates=[id for id in old if visible(p,id)]
                assert not duplicates,{'nested_old_controls_visible':duplicates}
                assert q(p,'obscode').count()==1 and q(p,'starid').count()==1,'Duplicate scientific fields'
                return {'old_controls_hidden':old}
            record('no_nested_classic_'+tag,p,compact,'03_session_context_'+tag)
            if visible(p,'uxContextSummary') and q(p,'uxContextDetails').get_attribute('open') is not None:click(p,'uxContextSummary')
            def focus():
                go(p,'radar');go(p,'session')
                style=q(p,'uxRouteTitle').evaluate("e=>({style:getComputedStyle(e).outlineStyle,width:getComputedStyle(e).outlineWidth,focus:e.matches(':focus-visible')})")
                assert style['style']=='none' or style['width']=='0px' or not style['focus'],style
                return style
            record('mouse_focus_'+tag,p,focus)
            def presentation():
                go(p,'radar');before=source_state(p)
                assert visible(p,'v6CollapsibleTypes'),'Missing actual radar advanced filter group'
                pro=q(p,'v6CollapsibleTypes').get_attribute('open') is not None
                assert pro and visible(p,'uxNav-fits') and q(p,'uxgBasic').count()==0
                assert source_state(p)==before,'Presentation changed source/target/scientific mode/gate'
                go(p,'fits');assert visible(p,'btnProSelectFitsFolder') and q(p,'uxFitsActivate').count()==0,'Advanced tools route inaccessible'
                after=source_state(p);assert after['dataset']==before['dataset'] and after['star']==before['star'] and after['exportDisabled']==before['exportDisabled']
                go(p,'radar');assert source_state(p)==after
                return {'radar_advanced_open_pro':pro}
            record('real_basic_pro_'+tag,p,presentation,'04_ordinary_pro_'+tag)
            # Record actual screenshots of every route, not a fictional prototype render.
            for route in ['home','radar','session','lab','fits','observations','learn','settings']:
                def route_check(route=route):
                    go(p,route);assert p.evaluate('document.documentElement.scrollWidth<=document.documentElement.clientWidth+2'),'Page horizontal overflow'
                    return {'route':route,'viewport':[w,h]}
                record('route_'+route+'_'+tag,p,route_check,'route_'+route+'_'+tag)
            ctx.close()
        # Eight independent localized startup/navigation captures, not translated mockups.
        title_pairs=[]
        for lang in LANGS:
            ctx,p=real_page(b,1366,768,lang)
            close_splash(p)
            def localized(lang=lang):
                assert q(p,'langSelect').input_value()==lang,(lang,q(p,'langSelect').input_value())
                welcome=(q(p,'uxgWelcome').inner_text() if visible(p,'uxgWelcome') else '')
                close_startup(p);go(p,'home');home=q(p,'uxRouteTitle').inner_text().strip()
                go(p,'session');session=q(p,'uxRouteTitle').inner_text().strip()
                assert home and session and home!=session and not re.search(r'\b(?:homeSub|sessionSub|routeTitle|welcomeTitle)\b',home+' '+session+' '+welcome)
                title_pairs.append((home,session))
                p.reload(wait_until='domcontentloaded');p.wait_for_function('!!window.AstroLabUXShell');close_splash(p)
                assert q(p,'langSelect').input_value()==lang and p.evaluate('window.AstroLabUX.lang()')==lang,(lang,q(p,'langSelect').input_value(),'lost after native-style reload')
                go(p,'learn');assert p.evaluate('document.documentElement.scrollWidth<=document.documentElement.clientWidth+2')
                return {'language':lang,'home':home,'session':session,'welcome':welcome[:250]}
            record('localization_'+lang,p,localized,'locale_'+lang+'_learn_1366')
            ctx.close()
        if len(set(title_pairs))!=8:records.append({'check':'localization_distinct_titles','status':'FAIL','detail':title_pairs})
        else:records.append({'check':'localization_distinct_titles','status':'PASS','detail':title_pairs})
        # Catalog partial-success scenario reproduces owner screenshot without external network.
        ctx,p=real_page(b,1920,1080,'ru');close_startup(p);go(p,'session')
        def network():
            if visible(p,'uxStep-0'):click(p,'uxStep-0')
            q(p,'starid').fill('SZ Lyn');click(p,'btnFetchAll')
            p.wait_for_function("window.alpha7QA.calls.some(x=>x[0]==='catalog') && document.querySelector('#btnFetchAll').disabled===false")
            assert p.evaluate("window.STATE.simbadCatalogLoaded"),'Identity fixture did not load'
            banner=q(p,'serverErrorBanner')
            assert p.evaluate("typeof window.AstroLabCatalogStatus?.snapshot==='function'"),{'legacy_banner':banner.inner_text() if banner.is_visible() else '', 'chart':q(p,'chart').input_value(), 'kname':q(p,'kname').input_value()}
            state=p.evaluate('window.AstroLabCatalogStatus.snapshot()')
            assert banner.get_attribute('data-identity')=='live' and banner.get_attribute('data-vsp') in ('cached','local','error','partial'),state
            assert banner.get_attribute('data-identity')!=banner.get_attribute('data-vsp'),state
            assert banner.is_visible(), 'Partial catalogue status must remain visible with VSP details closed'
            assert q(p,'vspTechCollapsibleBlock').get_attribute('open') is None
            assert banner.locator('.catalogue-status-item').count()==3
            assert banner.evaluate("el=>!el.closest('#vspTechCollapsibleBlock')&&el.previousElementSibling?.id==='btnFetchAll'")
            return state
        record('catalog_partial_truthful',p,network,'05_catalog_partial')
        ctx.close();b.close()
    (out/'acceptance_results.json').write_text(json.dumps({'prototype_sha256':PROTOTYPE_SHA,'baseline':args.baseline,'checks':records},ensure_ascii=False,indent=2),encoding='utf-8')
    failures=[r for r in records if r['status']=='FAIL'];print('ALPHA7_ACCEPTANCE',json.dumps({'baseline':args.baseline,'pass':len(records)-len(failures),'fail':len(failures),'failures':failures},ensure_ascii=False))
    if args.baseline:
        names={r['check'] for r in failures}
        for prefix in ('welcome_contextual_','exact_logo_','exact_photo_hero_','live_dashboard_','no_nested_classic_','real_basic_pro_'):
            assert any(n.startswith(prefix) for n in names),f'Baseline expected red criterion not reproduced: {prefix}'
    else:assert not failures,failures
if __name__=='__main__':main()
