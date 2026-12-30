"""QA-only route adapter for legacy actual-index journeys in alpha.7.

It exposes an original control through trusted Locator clicks on a real wizard
step/category/disclosure. No forced clicks, DOM changes, scientific state or
assertion rewrites. Classic and standalone engine tests remain unchanged.
"""
from functools import wraps
from playwright.sync_api import Locator
from ux_secondary_navigation import show_settings_control

STAGE_ANCESTORS={
    'astrolabModeSwitch':0,'accObserverStar':0,
    'accFileSelect':1,'btnProSelectFitsFolder':1,'btnProReanalyzeFits':1,
    'uxSessionFitsParams':1,'proFitsProToolsDetails':1,
    'previewCard':2,'proFitsStatusBanner':2,'proFitsKpiStrip':2,
    'hotfix7ExportQualityBox':2,'calibrationGuardInlineBanner':2,'convertLockReasonBanner':2,
    'merrQualityWarningBanner':2,'lowAltWarningBanner':2,'duplicateFilterWarningBanner':2,
    'csvSiteCoordsDetectBanner':2,'sessionConditionsBanner':2,'btnEmptyStateSelectCsv':2,'previewEmptyState':2,
    'btnProSendToLabAndAavso':2,
    'proFitsPlayerBox':2,'proFitsCkBox':2,'proFitsLinearityBox':2,
    'lightCurveCard':3,'starImageBox':3,
    'btnConvert':4,'btnAnalyzeInLabOnly':4,'btnClearAll':4,
    'btnOpenAavsoCard':4,'btnProDirectConvertAavso':4,
    'accConvertSection':4,'accDiffLogSection':4,
}
ALIASES={
    'btnOpenUrgentModal':('radar','btnExpandUrgentModalFromDock'),
    'btnOpenObsTracker':('observations',None),
    'btnOpenBeginnerGuideTop':('learn','uxGuideStart'),
    'btnOpenGraphGuideTop':('learn','uxGuideGraphs'),
    'btnLogoHome':(None,'uxBrand'),
}
def real_route(page,route):
    if page.evaluate('window.AstroLabUXShell.currentRoute')!=route:
        if route=='fits':
            assert page.locator('#uxNav-fits').is_visible()
        page.locator('#uxNav-'+route).click()
        page.wait_for_function('(r)=>window.AstroLabUXShell.currentRoute===r',arg=route)
def real_step(page,step):
    if page.evaluate('window.AstroLabUXSession.currentStep')!=step:
        page.locator('#uxStep-'+str(step)).click()
        page.wait_for_function('(s)=>window.AstroLabUXSession.currentStep===s',arg=step)
def real_disclosures(target):
    # Re-query after each genuine click: closed ancestor locators become stale.
    for _ in range(8):
        found=False
        for d in target.locator('xpath=ancestor::details[not(@open)]').all()[::-1]:
            summary=d.locator(':scope > summary')
            if summary.is_visible():
                summary.click();found=True;break
        if not found:break

def expose(target,action):
    page=target.page
    if not page.locator('#uxSessionWorkspace').count() or target.count()!=1:return target
    meta=target.evaluate("""e=>({id:e.id,managed:[e,...function*(){for(let n=e.parentElement;n;n=n.parentElement)yield n}()].filter(x=>x.classList.contains('uxsw-managed')).map(x=>x.id),parked:!!e.closest('[inert],.uxsw-parked,.ux-parked'),category:e.closest('[data-settings-category]')?.dataset.settingsCategory||null})""")
    id=meta['id']
    # Direct summary clicks are the requested action, never auto-open their
    # own parent first; a dynamic closed-ancestor locator would become stale.
    if target.evaluate('e=>e.tagName')=='SUMMARY':return target
    if action=='click' and id in ALIASES and not target.is_visible():
        route,button=ALIASES[id]
        if route:real_route(page,route)
        # Opening inline observation register is the navigation action itself.
        if not button:
            if not page.locator('#obsTrackerModal').is_visible():
                page.locator('#uxObsOpen').click()
            assert page.locator('#obsTrackerModal').is_visible()
            return None
        return page.locator('#'+button)
    if id in ('btnOpenDonateModal','btnOpenAavsoDonateHeader') and action=='click':
        real_route(page,'settings')
        if page.locator('#uxPartnerDetails').get_attribute('open') is None:
            page.locator('#uxPartnerDetails > summary').click()
    if meta['category']:
        real_route(page,'settings');show_settings_control(page,id)
    if page.evaluate('window.AstroLabUXShell.currentRoute')=='session' and meta['parked']:
        step=next((STAGE_ANCESTORS[x] for x in [id,*meta['managed']] if x in STAGE_ANCESTORS),None)
        if step is not None:real_step(page,step)
    # PRO is permanently enabled; allow asynchronous route/step mounting to
    # settle and still require the real control to become visible. No forced
    # click, synthetic change, or bypass of the scientific mode assertion.
    if id=='btnModeProFits':
        target.wait_for(state='visible',timeout=12000)
    if id in ('btnThemeLight','btnThemeDark','btnHeaderSkyClarity','headerScopeSelect','obscode') and not target.is_visible() and page.locator('#uxContextSummary').is_visible():
        if page.locator('#uxContextDetails').get_attribute('open') is None:page.locator('#uxContextSummary').click()
    real_disclosures(target)
    return target

def install_navigation():
    if getattr(Locator,'_alpha7_qa_nav',False):return
    Locator._alpha7_qa_nav=True
    active=False
    def wrap(action,original):
        @wraps(original)
        def run(self,*args,**kwargs):
            nonlocal active
            if active:return original(self,*args,**kwargs)
            active=True
            try:new=expose(self,action)
            finally:active=False
            if new is None:return
            return original(new,*args,**kwargs)
        return run
    for action in ('click','fill','check','uncheck','select_option','press','focus','hover','set_input_files'):
        setattr(Locator,action,wrap(action,getattr(Locator,action)))
