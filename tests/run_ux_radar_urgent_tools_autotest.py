#!/usr/bin/env python3
"""Shared actual urgent/radar filters, section controls, mock refresh, local Target Tool CSV import.
Isolated profile and blocked real external requests; synthetic catalogue names never leave test."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step
from ux_secondary_navigation import show_settings_control
install_navigation()
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'
CSV='Name,RA,Dec,Constellation,Type,Max,Min\nQA IMPORT Cyg,120.5,35.5,Cyg,EA,8.0,9.0\nQA IMPORT Cyg,120.5,35.5,Cyg,EA,8.0,9.0\n'

def main():
 with sync_playwright() as pw:
    opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
    if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
    b=pw.chromium.launch(**opts);ctx=b.new_context(viewport={'width':1500,'height':1000})
    queries=[]
    def net(r):
        if 'sim-tap/sync' in r.request.url:
            queries.append(r.request.url);r.fulfill(json={'metadata':[{'name':'id'},{'name':'ra'},{'name':'dec'}],'data':[]},headers={'Access-Control-Allow-Origin':'*'})
        else:r.abort()
    ctx.route('http://**/*',net);ctx.route('https://**/*',net);p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
    p.goto(INDEX.as_uri(),wait_until='domcontentloaded');ux=p.evaluate('!!window.AstroLabUXShell')
    if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
    if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
    if ux:p.locator('#uxNav-radar').click()
    def reveal(id):
        t=p.locator('#'+id)
        if ux:return t  # the actual clicked control reveals closed details once
        if not t.is_visible():
            for d in t.locator('xpath=ancestor::details[not(@open)]').all():
                if d.locator(':scope > summary').is_visible():d.locator(':scope > summary').click()
        return t
    p.locator('#v6ChkVisCity').uncheck();p.locator('#v6ChkVisNow').uncheck()
    # Shared file picker imported by two real buttons; duplicate names must not append twice.
    with p.expect_file_chooser() as fc:reveal('btnImportTargetToolCsvDock').click()
    fc.value.set_files({'name':'QA-targets.csv','mimeType':'text/csv','buffer':CSV.encode()})
    p.wait_for_function("window.AAVSO_URGENT_CATALOGUE.filter(x=>x.star==='QA IMPORT Cyg').length===1")
    p.locator('#v6RadarSearch').fill('QA IMPORT Cyg');p.wait_for_function("document.querySelector('#v6RadarListContainer').textContent.includes('QA IMPORT Cyg')")
    p.locator('#v6RadarSearch').fill('');reveal('btnExpandUrgentModalFromDock').click();p.locator('#urgentStarsModal').wait_for(state='visible')
    with p.expect_file_chooser() as fc:reveal('btnImportTargetToolCsvModal').click()
    fc.value.set_files({'name':'QA-duplicates.csv','mimeType':'text/csv','buffer':CSV.encode()});p.wait_for_timeout(200)
    assert p.evaluate("window.AAVSO_URGENT_CATALOGUE.filter(x=>x.star==='QA IMPORT Cyg').length===1")
    p.locator('#urgentSearchField').fill('QA IMPORT Cyg');p.wait_for_function("document.querySelectorAll('.urgent-star-card').length===1")
    assert p.locator('.urgent-star-card').get_attribute('data-urgent-star')=='QA IMPORT Cyg'
    p.locator('#urgentSearchField').fill('');assert p.locator('#v6RadarSearch').input_value()==''
    p.locator('#urgentFilterRaInput').fill('08h');assert p.locator('#v6FilterRaInput').input_value()=='08h';p.locator('#urgentFilterRaInput').fill('')
    p.locator('#urgentFilterDecInput').fill('+35');assert p.locator('#v6FilterDecInput').input_value()=='+35';p.locator('#urgentFilterDecInput').fill('')
    p.locator('#urgentHemiOnlySelect').select_option('north');assert p.locator('#v6HemiOnlySelect').input_value()=='north';p.locator('#urgentHemiOnlySelect').select_option('all')
    p.locator('#urgentHemisphereSelect').select_option('east');assert p.locator('#v6HemisphereSelect').input_value()=='east';p.locator('#urgentHemisphereSelect').select_option('all')
    p.locator('#btnUrgentVisibleTonight').click();assert p.locator('#v6ChkVisCity').is_checked();p.locator('#btnUrgentVisibleTonight').click();assert not p.locator('#v6ChkVisCity').is_checked()
    p.locator('#urgentChkVisCity').check();assert p.locator('#v6ChkVisCity').is_checked();p.locator('#urgentChkVisCity').uncheck();assert not p.locator('#v6ChkVisCity').is_checked()
    p.locator('#urgentChkVisNow').check();assert p.locator('#v6ChkVisNow').is_checked();p.locator('#urgentChkVisNow').uncheck();assert not p.locator('#v6ChkVisNow').is_checked()
    p.locator('#urgentSortSelect').select_option('name');assert p.locator('#urgentSortSelect').input_value()=='name'
    p.wait_for_function("document.querySelectorAll('.urgent-star-card').length>=60")
    before=p.locator('.urgent-star-card').count();p.locator('#btnUrgentLoadMore').click();p.wait_for_function('(n)=>document.querySelectorAll(".urgent-star-card").length>n',arg=before)
    p.locator('[data-urgent-sec-chk="eb"]').check();p.locator('#btnApplyUrgentSections').click();assert p.locator('#radarFilterAllBtn').evaluate("el=>!el.classList.contains('active')")
    p.locator('[data-urgent-sec-chk="all"]').check();p.locator('#btnApplyUrgentSections').click();assert p.locator('#radarFilterAllBtn').evaluate("el=>el.classList.contains('active')")
    p.locator('#chkUrgentNotifs').uncheck();assert p.evaluate("window.safeGetStorage('astrolab_urgent_notifications')==='false'");p.locator('#chkUrgentNotifs').check();assert p.evaluate("window.safeGetStorage('astrolab_urgent_notifications')==='true'")
    before=len(queries);p.locator('#btnRefreshUrgentStars').click();p.locator('#btnRefreshUrgentStars').wait_for(state='visible');p.wait_for_function("!document.querySelector('#btnRefreshUrgentStars').disabled && !document.querySelector('#btnRefreshRadarDock').disabled")
    assert len(queries)>before,'real refresh must use controlled SIMBAD route'
    p.locator('#btnAckUrgentModal').click();p.locator('#urgentStarsModal').wait_for(state='hidden')
    before=len(queries);p.locator('#btnRefreshRadarDock').click();p.wait_for_function("!document.querySelector('#btnRefreshRadarDock').disabled");assert len(queries)>before
    assert p.evaluate("window.AAVSO_URGENT_CATALOGUE.some(x=>x.star==='QA IMPORT Cyg')"),'local import must survive refresh'
    assert not errors,errors
    print('UX_RADAR_URGENT_TOOLS_PASS both actual CSV pickers/dedup, modal filters/search/section/pagination/notification, both refresh buttons and preserved local records')
    b.close()
if __name__=='__main__':main()
