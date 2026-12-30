#!/usr/bin/env python3
"""Real packaged frontend, actual click paths, no internet or user data.
Visual captures are real application screens from an isolated profile.
"""
from pathlib import Path
import os, json, tempfile, traceback
from playwright.sync_api import sync_playwright

ROOT=Path(os.environ.get('ASTROLAB_CHECKOUT',str(Path(__file__).resolve().parents[1])))
INDEX=ROOT/'Source_and_Build/pwa_mobile_and_electron/index.html'
OUT=Path(os.environ['ASTROLAB_SECONDARY_QA_OUT']) if os.environ.get('ASTROLAB_SECONDARY_QA_OUT') else Path(tempfile.mkdtemp(prefix='astrolab-secondary-qa-'));OUT.mkdir(parents=True,exist_ok=True)
LANGS=('en','ru','es','de','fr','zh','cs','ber')
SETTINGS={'profile':['langSelect','headerObscodeQuick','headerScopeSelect','btnThemeDark','chkGlobalToastsEnabled'],'site':['headerCountrySelect','headerCitySelect','btnOpenSiteProfilesFromSettings','btnHeaderSkyClarity'],'api':['settingsAavsoApiKeyInput','lblAidTokenTitle','btnOpenApiKeyGuideModal'],'system':['settingsTechCollapsible','chkEnableDiagnosticLogging','btnChooseDiagLogDir','btnExportDiagnosticLog','btnClearDiagnosticLog']}
ROUTES=('radar','lab','observations','learn','settings')

with sync_playwright() as pw:
    opts=dict(headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--mute-audio'])
    if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
    b=pw.chromium.launch(**opts); ctx=b.new_context(viewport={'width':1366,'height':768},device_scale_factor=1)
    for pattern in ['http://**/*','https://**/*']:ctx.route(pattern,lambda r:r.abort())
    p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda err:errors.append(str(err)))
    results=[]
    def run(name,fn):
        try:fn();results.append({'test':name,'status':'PASS'});print('SECONDARY PASS',name,flush=True)
        except Exception as exc:
            results.append({'test':name,'status':'FAIL','error':traceback.format_exc()[-2400:]});print('SECONDARY FAIL',name,str(exc)[:300],flush=True)
            p.screenshot(path=str(OUT/('FAIL-'+name.replace(' ','-').replace('/','-')+'.png')),animations='disabled')
    def click(id):p.locator('#'+id).click()
    def route(r):
        click('uxNav-'+r);p.wait_for_function('(x)=>window.AstroLabUXShell.currentRoute===x',arg=r)
        p.evaluate('window.scrollTo(0,0)')
    def category(s):
        click('uxsSettingsTab-'+s);p.wait_for_function('(x)=>window.AstroLabUXSecondary.activeSettingsCategory===x',arg=s)
        assert p.locator('#uxsSettingsTab-'+s).get_attribute('aria-selected')=='true'
    def screenshot(name):
        p.evaluate('window.scrollTo(0,0)');p.wait_for_timeout(160)
        for close in p.locator('#toastContainer .ios-toast-close').all():
            if close.is_visible():close.click()
        p.screenshot(path=str(OUT/(name+'.png')),animations='disabled')
        if p.viewport_size['width']<701:
            p.locator('#uxRouteTitle').evaluate('e=>e.scrollIntoView({block:"start"})');p.screenshot(path=str(OUT/(name+'-page.png')),animations='disabled')
    def init():
        p.goto(INDEX.as_uri(),wait_until='domcontentloaded');p.wait_for_function('!!window.AstroLabUXSecondary')
        if p.locator('#btnCloseSplash').is_visible():click('btnCloseSplash')
        if p.locator('#uxgTourSkip').is_visible():click('uxgTourSkip')
        route('settings');category('profile');p.locator('#langSelect').select_option('ru');p.wait_for_timeout(300)
        assert p.locator('#uxsSettingsTab-profile').is_visible()
    init()
    def radar():
        route('radar');p.locator('#uxsRadarFilters').wait_for(state='visible')
        for id in ['uxsRadarFilters','uxsRadarConditions','uxsRadarResults','v6RadarSearch','v6ScopeSelectorBox','v6ObservabilityBox','v6RadarListContainer']:p.locator('#'+id).wait_for(state='visible')
        for scope in ('S30','S30PRO','S50','S50PRO'):
            p.locator('[data-scope-tab="'+scope+'"]').click();p.wait_for_function("s=>document.querySelector('#headerScopeSelect').value===s",arg=scope)
        p.locator('#v6RadarLimitSelect').select_option('15');p.locator('#v6RadarSearch').fill('SZ Lyn')
        p.wait_for_function("document.querySelector('#v6RadarListContainer').textContent.includes('SZ Lyn')")
        assert p.locator('#v6RadarListContainer .v6-target-card').count()>0
        p.locator('#v6RadarSearch').fill('');p.locator('#v6RadarLimitSelect').select_option('15')
        assert p.locator('#btnV6VisibleTonight').evaluate("e=>getComputedStyle(e).borderRadius==='8px' && getComputedStyle(e).backgroundColor!=='rgb(239, 239, 239)'"), 'night control must not use default browser chrome'
        click('btnCollapseRadarDock');p.locator('#uxsRadarFilters').wait_for(state='hidden');assert p.locator('#btnCollapseRadarDock').get_attribute('aria-expanded')=='false';click('btnCollapseRadarDock');p.locator('#uxsRadarFilters').wait_for(state='visible');assert p.locator('#btnCollapseRadarDock').get_attribute('aria-expanded')=='true'
    run('radar real filters and collapse',radar)
    def lab():
        route('lab');assert p.locator('#uxsCombinedCurve #starImageBox').count()==1
        assert p.locator('#uxLabExpand').is_visible() and not p.locator('#btnLabCtaPillMiniChart').is_visible(), 'duplicate chart overlay must not obscure the dedicated lab graph'
        assert p.locator('#uxsCombinedCurve #btnReloadAavsoCurve').is_visible();click('uxLabExpand');p.locator('#fullPageLightCurveModal.open').wait_for(state='visible');assert p.locator('#fpBandFilterSelect').is_visible();click('btnCloseFullPageLc')
        route('home');assert p.locator('#previewCard #starImageBox').count()==1;assert p.locator('#uxsCombinedCurve').count()==0
        route('lab');assert p.locator('#uxsCombinedCurve #starImageBox').count()==1
        assert p.locator('#uxLabExpand').is_visible() and not p.locator('#btnLabCtaPillMiniChart').is_visible(), 'duplicate chart overlay must not obscure the dedicated lab graph'
    run('lab mount and restore full chart',lab)
    def observations():
        route('observations');assert p.locator('#uxsObsStorage').is_visible() and p.locator('#uxsObsRegister').is_visible()
        d=p.locator('#obsFilterDate').bounding_box();c=p.locator('#obsDatePickerIcon').bounding_box();assert d and c and 0<=c['x']-(d['x']+d['width'])<=12 and abs((d['y']+d['height']/2)-(c['y']+c['height']/2))<=3,(d,c)
        assert p.locator('#obsFilterStar').evaluate("e=>{const x=document.createElement('span');x.style.background='var(--ux-base)';e.parentElement.append(x);const ok=getComputedStyle(e).backgroundColor===getComputedStyle(x).backgroundColor;x.remove();return ok}"), 'history search must follow the app theme'
        click('btnObsTabByStar');assert p.locator('#obsTabByStarPane').is_visible();click('btnObsTabConversions');assert p.locator('#obsTabConversionsPane').is_visible();click('btnObsTabSessions');assert p.locator('#obsTabSessionsPane').is_visible()
        with p.expect_file_chooser(timeout=5000) as fc:click('uxsObsRegister')
        fc.value.set_files([])
    run('history three real tabs and old file picker',observations)
    def learn():
        route('learn')
        for opener,modal,total,next_id,close in [('uxGuideStart','beginnerGuidePresentationModal',21,'btnBeginnerNextSlide','btnCloseBeginnerGuideModal'),('uxGuideGraphs','graphGuideModal',8,'btnGraphGuideNext','btnCloseGraphGuide')]:
            click(opener);m=p.locator('#'+modal);assert m.is_visible();tabs=m.locator('.beginner-slide-tab');assert tabs.count()==total
            tabs.first.click();tabs.nth(total-1).click();assert 'active' in tabs.nth(total-1).get_attribute('class')
            tabs.first.click();click(next_id);assert 'active' in tabs.nth(1).get_attribute('class')
            screenshot('learn-'+modal+'-1366');click(close)
    run('learning original 21 plus 8 lessons',learn)
    def settings():
        route('settings')
        assert not p.locator('#btnSettingsGear').is_visible();p.locator('#uxRouteTitle').click();assert p.locator('#settingsPopoverMenu.open').is_visible()
        for s,ids in SETTINGS.items():
            category(s)
            for id in ids:assert p.locator('#'+id).is_visible(),(s,id)
            assert p.locator('#uxsSettingsPanel-'+s).is_visible()
            assert sum(p.locator('#uxsSettingsPanel-'+x).is_visible() for x in SETTINGS)==1
        category('site');click('btnOpenSiteProfilesFromSettings');p.locator('#shootingSiteModal.open').wait_for(state='visible')
        p.locator('#btnCloseShootingSiteModal').click() if p.locator('#btnCloseShootingSiteModal').is_visible() else p.keyboard.press('Escape')
        # Scope of the test is original secret controls presence and true
        # password visibility, never writing a real credential.
        category('api');assert p.locator('#settingsAavsoApiKeyInput').get_attribute('type')=='password';click('btnToggleApiKeyVis');assert p.locator('#settingsAavsoApiKeyInput').get_attribute('type')=='text';click('btnToggleApiKeyVis')
        click('lblAidTokenTitle');assert p.locator('#settingsAavsoAidToken').is_visible()
        category('system');p.locator('#settingsTechCollapsible summary').click();assert p.locator('#btnDiagnose').is_visible()
        # Keyboard tab list behavior.
        p.locator('#uxsSettingsTab-system').focus();p.keyboard.press('Home');assert p.locator('#uxsSettingsTab-profile').get_attribute('aria-selected')=='true'
        p.keyboard.press('ArrowRight');assert p.locator('#uxsSettingsTab-site').get_attribute('aria-selected')=='true'
        route('home');assert p.locator('#uiThemeToggleBar').count()==1 and p.locator('#uiThemeToggleBar').evaluate("e=>!!e.closest('#uxQuickObserverPanel,#stickyHeaderContainer')");assert p.locator('#uiThemeToggleBar .ui-theme-toggle-group').count()==1;assert p.locator('#uiThemeToggleBar #headerSkyMoonExpandedRow').count()==1
        assert p.locator('#settingsPopoverMenu #settingsAavsoApiKeyWrap #btnExportDiagnosticLog').count()==1
        route('settings');assert p.locator('#uxsSettingsTabs').count()==1;category('api');assert p.locator('#settingsAavsoApiKeyInput').count()==1
    run('settings four pages and original mount restoration',settings)
    def locales():
        route('settings')
        for lang in LANGS:
            category('profile');p.locator('#langSelect').select_option(lang);p.wait_for_timeout(150)
            assert p.locator('html').get_attribute('lang')==lang,lang
            assert p.locator('#uxsSettingsTab-profile').text_content().strip()
            assert p.locator('#uxsSettingsTabs').get_attribute('aria-label')
            for r in ['radar','lab','observations','learn']:
                route(r);panel={'radar':'#uxsRadarFilters','lab':'#uxsCombinedCurve','observations':'#obsTrackerModal','learn':'#uxGuideChoices'}[r];p.locator(panel).wait_for(state='visible')
            route('settings')
        category('profile');p.locator('#langSelect').select_option('ru')
    run('eight locale route navigation',locales)
    def geometry(width,height,theme):
        p.set_viewport_size({'width':width,'height':height});route('settings');category('profile');click('btnThemeLight' if theme=='light' else 'btnThemeDark')
        for r in ROUTES:
            route(r)
            if r=='learn':
                click('uxGuideStart');p.wait_for_timeout(120)
            if r=='settings':
                for cat in SETTINGS:
                    category(cat);screenshot(f'{width}-{height}-{theme}-settings-{cat}')
                category('profile')
            else:screenshot(f'{width}-{height}-{theme}-{r}')
            # Document may use local scroll tables, never horizontal root scroll.
            dims=p.evaluate('''()=>({scroll:document.documentElement.scrollWidth,client:document.documentElement.clientWidth,body:document.body.scrollWidth})''')
            assert dims['scroll']<=dims['client']+3,(r,width,theme,dims)
        p.evaluate('window.scrollTo(0,0)')
    for width,height,theme in [(1920,1080,'dark'),(1366,768,'dark'),(1366,768,'light'),(390,844,'dark')]:
        run(f'geometry {width} {height} {theme}',lambda w=width,h=height,t=theme:geometry(w,h,t))
    def loaded_views():
        p.set_viewport_size({'width':1920,'height':1080});route('settings');category('profile');p.locator('#langSelect').select_option('ru');click('btnThemeDark')
        route('lab')
        p.evaluate('''async()=>{const jd0=2461360.0,period=.1205;const pts=Array.from({length:90},(_,i)=>{const t=jd0+i*.0072;return {jd:t,mag:9+.4*Math.sin(2*Math.PI*(t-jd0)/period),merr:.012,band:'TG',mtype:'STD',time_scale:'JD_UTC',source:'AAVSO_AID_DELIM',obscode:'QA_SYNTHETIC'}});document.querySelector('#starid').value='SZ Lyn';window._STATE_CURVES.star='SZ Lyn';window._STATE_CURVES.aavsoLoadedForStar='';window.pywebview={api:{...window.pywebview?.api,backend_fetch_aavso_light_curve:async()=>({ok:true,hasAavsoData:true,otherObserversPoints:pts,userAavsoPoints:[],networkStatus:'ok'})}};window._STATE_CURVES.aavsoOtherPoints=pts;window._STATE_CURVES.aavsoHasEnoughData=true;await window.renderAavsoAndContributionWidget('SZ Lyn',true)}''')
        p.wait_for_function("(window._lastAavsoWidgetScreenPts||[]).length>10");screenshot('1920-dark-lab-synthetic-data')
        route('observations');p.evaluate("window.addObsTrackerRecord('W UMa','2026-11-16',30,30,'S50');window.addObsTrackerRecord('SZ Lyn','2026-11-25',10,10,'S30');window.renderObsTrackerModal()")
        p.wait_for_function("document.querySelectorAll('#obsTrackerTableBody tr[data-obs-id]').length>=2");screenshot('1920-dark-observations-synthetic-data')
    run('populated visual examples synthetic isolated data',loaded_views)
    def integrity():
        assert p.evaluate('''()=>{const ids=[...document.querySelectorAll('[id]')].map(e=>e.id);return ids.length===new Set(ids).size}''')
        assert not errors,errors
    run('no duplicate IDs or JS errors',integrity)
    (OUT/'results.json').write_text(json.dumps(results,indent=2,ensure_ascii=False))
    b.close()
    if any(x['status']=='FAIL' for x in results):raise SystemExit(1)
