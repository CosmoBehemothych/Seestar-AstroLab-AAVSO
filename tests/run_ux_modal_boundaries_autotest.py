#!/usr/bin/env python3
"""Shared real settings/modal boundaries and safe mocked diagnostics.
All HTTP(S) intercepted; synthetic credential only; no external payment or service calls.
"""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step, expose as prepare_control
from ux_secondary_navigation import show_settings_control
install_navigation()
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'
AAVSO_DONATE='https://aavso.org/donate-now/'
AAVSO_SITE='https://www.aavso.org/'
BOOSTY='https://boosty.to/cosmobehemothych'
BRIDGE=r'''window.modalQA={aid:'missing',sets:[],storage:0};
const q=window.modalQA;
window.pywebview={api:{
 get_all_store:async()=>({}),save_store_item:async()=>true,
 backend_get_credential_status:async()=>({ok:true,target_tool:false,aid:q.aid==='saved',persistentAvailable:true,states:{target_tool:'missing',aid:q.aid}}),
 backend_set_credential:async p=>{q.sets.push({kind:p.kind,clear:!!p.clear,provided:p.value==='qa-synthetic-not-a-token'});if(p.kind==='aid'){q.aid=p.clear?'missing':'saved';return {ok:true,configured:!p.clear,state:q.aid,persisted:!p.clear,cleared:!!p.clear}}return {ok:false}},
 backend_open_converted_storage_folder:async()=>{q.storage++;return {ok:true}}
}};'''
def main():
 with sync_playwright() as pw:
    opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
    if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
    b=pw.chromium.launch(**opts);ctx=b.new_context(viewport={'width':1500,'height':1000});ctx.add_init_script(BRIDGE);attempted=[];held=[]
    def route(r):
        u=r.request.url
        if u in (AAVSO_DONATE,AAVSO_SITE,BOOSTY):
            attempted.append(u);r.fulfill(status=200,content_type='text/html',body='<p>Isolated QA destination, no network.</p>')
        elif 'vsx.aavso.org/index.php?' in u and 'view=query.votable' in u and 'ident=W+UMa' in u:
            # Intentionally hold request so the actual Stop action can abort it.
            held.append(r)
        else:r.abort()
    ctx.route('http://**/*',route);ctx.route('https://**/*',route)
    p=ctx.new_page();p.set_default_timeout(12000);p.goto(INDEX.as_uri(),wait_until='domcontentloaded');ux=p.evaluate('!!window.AstroLabUXShell')
    p.evaluate("""()=>{window.modalQA.linkClicks=[];document.addEventListener('click',e=>{const a=e.target.closest('a');if(a&&['btnAavsoDonatePrimaryCta','btnVisitAavsoPortalLink','linkBoostyDirect','btnDonateGoBoosty'].includes(a.id)){e.preventDefault();window.modalQA.linkClicks.push(a.getAttribute('href'))}},true)}""")
    def expose(id):
        q=p.locator('#'+id)
        if ux:
            if id in ('btnOpenDonateModal','btnOpenAavsoDonateHeader'):
                real_route(p,'settings')
                if p.locator('#uxPartnerDetails').get_attribute('open') is None:p.locator('#uxPartnerDetails > summary').click()
            show_settings_control(p,id)
            q=prepare_control(q,'click');q.wait_for(state='visible');return q
        for d in q.locator('xpath=ancestor::details[not(@open)]').all()[::-1]:
            s=d.locator(':scope > summary')
            if s.is_visible():s.click()
        q.wait_for(state='visible');return q
    def click(id):expose(id).click()
    def close(id,modal):
        click(id);p.locator('#'+modal).wait_for(state='hidden')
    def visit(id,url):
        q=expose(id);assert q.get_attribute('href')==url
        q.click();assert p.evaluate('window.modalQA.linkClicks.at(-1)')==url
        assert not attempted,'donation destination must not be contacted'
    # Real startup language changes synchronize main settings; hidden checkbox is state, not independent action.
    p.locator('#splashModal').wait_for(state='visible');p.locator('#splashLangSelect').select_option('de')
    assert p.locator('#langSelect').input_value()=='de';p.locator('#splashLangSelect').select_option('en')
    assert p.locator('#langSelect').input_value()=='en' and not p.locator('#splashToggle').is_checked()
    click('btnOpenAavsoDonateSplash');p.locator('#aavsoDonateModal').wait_for(state='visible')
    visit('btnAavsoDonatePrimaryCta',AAVSO_DONATE);visit('btnVisitAavsoPortalLink',AAVSO_SITE);close('btnCloseAavsoDonateModal','aavsoDonateModal')
    close('btnCloseSplash','splashModal');p.wait_for_function("document.querySelector('#splashToggle').checked===true")
    if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
    if ux:real_route(p,'settings')  # donor controls are in the real Project and partners settings disclosure
    click('btnOpenDonateModal');p.locator('#donateModal').wait_for(state='visible')
    visit('linkBoostyDirect',BOOSTY);visit('btnDonateGoBoosty',BOOSTY);close('btnCloseDonateModal','donateModal')
    # Classic popup semantics retained; redesigned Settings is a persistent page.
    if ux:
        real_route(p,'settings')
        assert p.locator('#settingsPopoverMenu.open').is_visible()
        assert not p.locator('#btnSettingsGear').is_visible()
        p.locator('#uxRouteTitle').click()
        assert p.locator('#settingsPopoverMenu.open').is_visible()
        p.keyboard.press('Escape')
        assert p.locator('#settingsPopoverMenu.open').is_visible()
    else:
        if p.locator('#btnSettingsGear').get_attribute('aria-expanded')!='true':click('btnSettingsGear')
        p.wait_for_function("document.querySelector('#btnSettingsGear').getAttribute('aria-expanded')==='true'");click('btnSettingsGear')
        p.wait_for_function("document.querySelector('#btnSettingsGear').getAttribute('aria-expanded')==='false'");click('btnSettingsGear')
        p.wait_for_function("document.querySelector('#btnSettingsGear').getAttribute('aria-expanded')==='true'")
    p.locator('#langSelect').wait_for(state='visible')
    click('btnOpenApiKeyGuideModal');p.locator('#aavsoApiKeyGuideModal').wait_for(state='visible');close('btnCloseApiKeyGuideModal','aavsoApiKeyGuideModal')
    # Closing the help may leave the original settings popup closed. Reopen
    # only if needed. Click the real summary itself; expose() would open its
    # parent details first and then click the same summary closed again.
    if ux:show_settings_control(p,'settingsAavsoAidToken')
    else:
        if p.locator('#btnSettingsGear').get_attribute('aria-expanded')!='true':click('btnSettingsGear')
        p.wait_for_function("document.querySelector('#btnSettingsGear').getAttribute('aria-expanded')==='true'")
    if not p.locator('#settingsAavsoAidToken').is_visible():
        summary=p.locator('#lblAidTokenTitle');summary.wait_for(state='visible');summary.click()
    token=p.locator('#settingsAavsoAidToken');token.wait_for(state='visible');assert token.get_attribute('type')=='password';token.fill('qa-synthetic-not-a-token')
    click('btnAidTokenSave');p.wait_for_function("document.querySelector('#aidTokenStatus').dataset.state==='saved' && !document.querySelector('#btnAidTokenSave').disabled")
    assert token.input_value()=='' and p.evaluate("window.modalQA.sets.length===1 && window.modalQA.sets[0].kind==='aid' && window.modalQA.sets[0].provided===true")
    assert not p.evaluate("Object.values(localStorage).some(v=>String(v).includes('qa-synthetic-not-a-token'))")
    p.once('dialog',lambda d:d.dismiss());click('btnAidTokenClear');assert p.locator('#aidTokenStatus').get_attribute('data-state')=='saved'
    p.once('dialog',lambda d:d.accept());click('btnAidTokenClear');p.wait_for_function("document.querySelector('#aidTokenStatus').dataset.state==='missing'")
    assert p.evaluate("window.modalQA.sets.length===2 && window.modalQA.sets.at(-1).clear===true")
    # Actual network diagnostic and Stop: no real request leaves isolated browser.
    click('btnDiagnose')
    p.wait_for_function("document.querySelector('#btnDiagnose').disabled && !document.querySelector('#btnStop').disabled")
    if ux:p.locator('#uxNav-session').click()
    click('btnStop');p.wait_for_function("!document.querySelector('#btnDiagnose').disabled && document.querySelector('#btnStop').disabled")
    assert held,'real diagnostic entered controlled network route'
    # Storage action must use the native bridge exactly once, not open a real file path.
    if ux:real_route(p,'observations');click('uxsObsStorage')
    else:click('btnOpenStorageFolderTop')
    p.wait_for_function('window.modalQA.storage===1')
    # Alternate close actions from original graph guide and observation tracker.
    if ux:p.locator('#uxNav-learn').click();click('uxGuideGraphs')
    else:click('btnOpenGraphGuideTop')
    p.locator('#graphGuideModal').wait_for(state='visible');close('btnCloseGraphGuide','graphGuideModal')
    if ux:p.locator('#uxNav-observations').click()
    else:click('btnOpenObsTracker')
    p.locator('#obsTrackerModal').wait_for(state='visible');close('btnCloseObsTracker','obsTrackerModal')
    assert p.locator('#btnConvert').is_disabled()
    print('UX_MODAL_BOUNDARIES_PASS real splash language, isolated donation links, gear/menu, AID masked entry/save/cancel/clear, diagnostic stop, native storage, alternate help/observation closes')
    b.close()
if __name__=='__main__':main()
