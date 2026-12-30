#!/usr/bin/env python3
"""Actual localized observation date picker and exact row removal/Undo; synthetic history only."""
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
        b=pw.chromium.launch(**opts);ctx=b.new_context(viewport={'width':1500,'height':1000})
        ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort())
        p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
        p.goto(INDEX.as_uri(),wait_until='domcontentloaded');redesigned=p.evaluate('!!window.AstroLabUXShell')
        if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
        if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
        p.evaluate("window.addObsTrackerRecord('W UMa','2026-11-16',10,10,'S30');window.addObsTrackerRecord('SZ Lyn','2026-11-20',10,10,'S30')")
        if redesigned:p.locator('#uxNav-observations').click()
        else:p.locator('#btnOpenObsTracker').click()
        p.locator('#obsTrackerModal').wait_for(state='visible')
        date=p.locator('#obsFilterDate');date.fill('abc');assert date.input_value()==''
        date.fill('31.02.2026');date.press('Tab');assert date.input_value()==''
        date.fill('16.11.2026');date.press('Tab');p.wait_for_function("document.querySelector('#obsTrackerTableBody').children.length===1")
        assert 'W UMa' in p.locator('#obsTrackerTableBody').inner_text()
        p.locator('#obsDatePickerIcon').click();p.locator('.obs-dp-title').wait_for(state='visible');title=p.locator('.obs-dp-title').inner_text()
        p.locator('#obsDpPrevMonth').click();assert p.locator('.obs-dp-title').inner_text()!=title
        p.locator('#obsDpNextMonth').click();assert p.locator('.obs-dp-title').inner_text()==title
        p.locator('.obs-dp-day[data-iso-date="2026-11-20"]').click();assert date.input_value()=='20.11.2026'
        p.wait_for_function("document.querySelector('#obsTrackerTableBody').textContent.includes('SZ Lyn')")
        p.locator('#obsDatePickerIcon').click();p.locator('#obsDpTodayBtn').click();expected=p.evaluate("(()=>{let d=new Date();return String(d.getDate()).padStart(2,'0')+'.'+String(d.getMonth()+1).padStart(2,'0')+'.'+d.getFullYear()})()")
        assert date.input_value()==expected
        p.locator('#obsDatePickerIcon').click();p.locator('#obsDpClearBtn').click();assert date.input_value()==''
        p.wait_for_function("document.querySelectorAll('#obsTrackerTableBody tr[data-obs-id]').length===2")
        row=p.locator('#obsTrackerTableBody tr[data-obs-id]').filter(has_text='W UMa');id=row.get_attribute('data-obs-id');assert id
        row.locator('.btn-obs-del').click();p.wait_for_function('window.getObsTrackerRecords().length===1')
        assert p.evaluate('(id)=>window.getObsTrackerRecords().every(r=>r.id!==id)',id)
        p.locator('.ios-toast-undo-btn').click();p.wait_for_function('(id)=>window.getObsTrackerRecords().some(r=>r.id===id)',arg=id)
        assert p.evaluate('window.getObsTrackerRecords().length===2')
        assert not errors,errors
        print('UX_OBSERVATION_CALENDAR_PASS invalid date, 2 month actions, actual day selection, Today/Clear, exact individual delete and Undo')
        b.close()
if __name__=='__main__':main()
