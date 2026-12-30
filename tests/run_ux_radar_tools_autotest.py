#!/usr/bin/env python3
"""Radar action reachability and semantic transfer in redesigned index, offline."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step
from ux_secondary_navigation import show_settings_control
install_navigation()
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'

def main():
    with sync_playwright() as pw:
        opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
        if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts); ctx=b.new_context(viewport={'width':1500,'height':1000})
        ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort());p=ctx.new_page();p.set_default_timeout(10000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(INDEX.as_uri(),wait_until='domcontentloaded');p.wait_for_function('!!window.AstroLabUXShell')
        if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
        if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
        p.locator('#uxNav-radar').click();p.wait_for_function("window.AstroLabUXShell.currentRoute==='radar'")
        def real_click(id):
            target=p.locator('#'+id)
            if not target.is_visible():
                for d in target.locator('xpath=ancestor::details[not(@open)]').all():
                    if d.locator(':scope > summary').is_visible():d.locator(':scope > summary').click()
            target.click()
        p.locator('#v6ChkVisCity').uncheck();p.locator('#v6ChkVisNow').uncheck()
        real_click('btnV6VisibleTonight');assert p.locator('#v6ChkVisCity').is_checked() and p.locator('#urgentChkVisCity').is_checked()
        real_click('btnV6VisibleTonight');assert not p.locator('#v6ChkVisCity').is_checked() and not p.locator('#urgentChkVisCity').is_checked()
        p.locator('#v6RadarSearch').fill('SZ Lyn')
        card=p.locator('#v6RadarListContainer .v6-target-card').filter(has_text='SZ Lyn').first
        card.wait_for();name=card.get_attribute('data-v6-star');assert name
        p.locator('#btnExpandUrgentModalFromDock').click();assert p.locator('#urgentStarsModal').is_visible()
        p.locator('#btnCloseUrgentModal').click();assert not p.locator('#urgentStarsModal').is_visible()
        card.locator('.v6-target-pick-btn').click();p.locator('#starFullDossierModal').wait_for(state='visible')
        assert name in p.locator('#starDossierModalTitle').inner_text()
        href=p.locator('#btnStarDossierOpenVsx').get_attribute('href');assert href and 'aavso.org' in href
        p.locator('#btnStarDossierCancel').click();assert not p.locator('#starFullDossierModal').is_visible()
        original=p.locator('#starid').input_value();card.locator('.v6-target-pick-btn').click();p.locator('#starFullDossierModal').wait_for(state='visible');p.locator('#btnCloseStarDossierModal').click();p.locator('#starFullDossierModal').wait_for(state='hidden');assert p.locator('#starid').input_value()==original
        card.locator('.v6-target-pick-btn').click();p.locator('#btnPullStarToConverterModal').click()
        p.wait_for_function("window.AstroLabUXShell.currentRoute==='session'");assert p.locator('#starid').input_value().lower().replace(' ','')==name.lower().replace(' ','')
        assert p.locator('#btnConvert').is_disabled(),'target selection without file must never permit export'
        p.locator('#uxNav-radar').click();real_click('btnV6EditLocation')
        p.wait_for_function("window.AstroLabUXShell.currentRoute==='settings'");p.locator('#headerCitySelect').wait_for(state='visible')
        assert not errors,errors
        print('UX_RADAR_TOOLS_PASS visible tonight toggle, urgent modal, real dossier cancel/transfer identity, no-data export gate, city route')
        b.close()
if __name__=='__main__':main()
