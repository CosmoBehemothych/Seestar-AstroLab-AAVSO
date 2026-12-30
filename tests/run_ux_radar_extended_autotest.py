#!/usr/bin/env python3
"""Additional actual Radar filters, pagination, FWHM help and random target route."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step
from ux_secondary_navigation import show_settings_control
install_navigation()
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'

def main():
    with sync_playwright() as pw:
        opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage','--mute-audio']}
        if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts); ctx=b.new_context(viewport={'width':1500,'height':1000})
        ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort());p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
        p.goto(INDEX.as_uri(),wait_until='domcontentloaded');redesigned=p.evaluate('!!window.AstroLabUXShell')
        if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
        if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
        if redesigned:p.locator('#uxNav-radar').click()
        def reveal(id):
            target=p.locator('#'+id)
            # In alpha.7 the shared Locator adapter opens the real ancestor
            # disclosure when the action (fill/click) is performed. Opening
            # it twice here invalidates a closed-details dynamic locator.
            # Classic has no adapter-managed disclosure; keep its route.
            if redesigned:return target
            if not target.is_visible():
                for d in target.locator('xpath=ancestor::details[not(@open)]').all():
                    if d.locator(':scope > summary').is_visible():d.locator(':scope > summary').click()
            return target
        p.locator('#v6ChkVisCity').uncheck();p.locator('#v6ChkVisNow').uncheck()
        reveal('v6FilterRaInput').fill('08h');assert p.locator('#urgentFilterRaInput').input_value()=='08h'
        reveal('v6FilterDecInput').fill('+44');assert p.locator('#urgentFilterDecInput').input_value()=='+44'
        reveal('v6FilterRaInput').fill('');reveal('v6FilterDecInput').fill('')
        p.locator('#v6RadarLimitSelect').select_option('0');p.wait_for_function("document.querySelectorAll('#v6RadarListContainer .v6-target-card').length>=60")
        before=p.locator('#v6RadarListContainer .v6-target-card').count();reveal('btnV6RadarLoadMore').click()
        p.wait_for_function('(n)=>document.querySelectorAll("#v6RadarListContainer .v6-target-card").length>n',arg=before)
        reveal('btnFwhmHelpTip').click();p.locator('#fwhmHelpPopover').wait_for(state='visible');assert 'FWHM' in p.locator('#fwhmHelpPopover').inner_text()
        p.locator('#v6RadarSearch').click();p.locator('#fwhmHelpPopover').wait_for(state='hidden')
        # Random target, real UI spinning; wheel click legitimately fast-forwards.
        reveal('btnTryUniverseLuck').click();p.locator('#universeLuckModal').wait_for(state='visible')
        before=p.locator('#lblLuckSoundState').inner_text();p.locator('#btnToggleLuckSound').click();assert p.locator('#lblLuckSoundState').inner_text()!=before
        skip=p.locator('#btnSkipLuckAnimation');skip.wait_for(state='visible')
        assert skip.evaluate("e=>getComputedStyle(e).fontSize")== '0px', 'Malformed skip label must not be visible'
        label=skip.text_content();assert label and p.get_by_role('button',name=label,exact=True).count()==1, 'Keep a real accessible skip action'
        assert skip.evaluate("""e=>{const r=e.getBoundingClientRect(),w=e.parentElement.getBoundingClientRect();return r.width<=37&&r.height<=37&&r.x>=w.x&&r.right<=w.right&&r.y>=w.y&&r.bottom<=w.bottom&&getComputedStyle(e).position==='absolute'}""")
        skip.click();p.locator('#btnAcceptUniverseLuckTarget').wait_for(state='visible',timeout=20000)
        href=p.locator('#linkLuckStarVsx').get_attribute('href');assert href and 'aavso.org' in href
        original=p.locator('#starid').input_value();p.locator('#btnCloseUniverseLuckModal').click();p.locator('#universeLuckModal').wait_for(state='hidden');assert p.locator('#starid').input_value()==original
        reveal('btnTryUniverseLuck').click();p.locator('#universeLuckModal').wait_for(state='visible');p.locator('#luckWheelCanvas').click();p.locator('#btnAcceptUniverseLuckTarget').wait_for(state='visible',timeout=20000)
        p.locator('#btnSpinUniverseLuckAgain').click();p.locator('#luckWheelCanvas').click();p.locator('#btnAcceptUniverseLuckTarget').wait_for(state='visible',timeout=20000)
        p.locator('#btnAcceptUniverseLuckTarget').click()
        if redesigned:p.wait_for_function("window.AstroLabUXShell.currentRoute==='session'")
        else:assert p.locator('#accObserverStar').get_attribute('open') is not None
        assert p.locator('#starid').input_value().strip() and p.locator('#btnConvert').is_disabled()
        assert not errors,errors
        print('UX_RADAR_EXTENDED_PASS RA/Dec synchronization, load more, FWHM explanation, sound and random target to real session, no-data export gate')
        b.close()
if __name__=='__main__':main()
