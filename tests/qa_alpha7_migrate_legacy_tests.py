#!/usr/bin/env python3
"""Alpha.7 QA migration only. Run after all modules are integrated.
Preserves original assertions, using actual new navigation for old buttons.
No changes to production code or classic checkout.
"""
from pathlib import Path
import ast
ROOT=Path(__file__).resolve().parent
SCRIPTS=('run_desktop_user_journeys_autotest.py','run_ux_accessibility_autotest.py',
'run_ux_chart_options_autotest.py','run_ux_conditional_decisions_autotest.py',
'run_ux_conversion_tools_autotest.py','run_ux_credentials_route_autotest.py',
'run_ux_fits_graph_routes_autotest.py','run_ux_fits_player_tools_autotest.py',
'run_ux_fits_settings_autotest.py','run_ux_integration_routes_autotest.py',
'run_ux_journal_route_autotest.py','run_ux_keyboard_reflow_autotest.py',
'run_ux_lab_route_autotest.py','run_ux_learn_observation_routes_autotest.py',
'run_ux_modal_boundaries_autotest.py','run_ux_observation_calendar_autotest.py',
'run_ux_private_preview_route_autotest.py','run_ux_quality_dialog_actions_autotest.py',
'run_ux_radar_extended_autotest.py','run_ux_radar_tools_autotest.py',
'run_ux_radar_urgent_tools_autotest.py','run_ux_selected_layer_scope_autotest.py',
'run_ux_settings_tools_autotest.py','run_ux_site_location_tools_autotest.py',
'run_ux_webobs_route_autotest.py','run_catalog_status_autotest.py',
'run_fits_graph_link_autotest.py','run_conversion_journal_autotest.py',
'run_aavso_upper_limits_frontend_autotest.py','run_ux_guidance_independent_autotest.py',
'run_api_credentials_autotest.py','run_csv_site_metadata_autotest.py',
'run_radar_network_cache_autotest.py','run_webobs_autotest.py','run_localization_autotest.py')
def one(s,a,b,required=True):
    if a not in s:
        if required: raise AssertionError('Expected test statement missing: '+a[:150])
        return s
    return s.replace(a,b,1)
def migrate(name,s):
    if 'install_navigation()' not in s:
        mark='from playwright.sync_api import sync_playwright'
        if mark not in s:
            print('No ordinary actual-index import; inspect manually',name);return s
        # Some imports include other symbols on the same line.
        lines=s.splitlines(keepends=True)
        i=next(i for i,l in enumerate(lines) if mark in l)
        indent=lines[i][:len(lines[i])-len(lines[i].lstrip())]
        lines[i+1:i+1]=[indent+x+'\n' for x in ('from ux_stage_test_helpers import install_navigation, real_route, real_step','from ux_secondary_navigation import show_settings_control','install_navigation()')]
        s=''.join(lines)
    if name=='run_ux_accessibility_autotest.py':
        s=one(s,'page.locator("#btnOpenUrgentModal").click()','''if page.evaluate('!!window.AstroLabUXSession'):
                real_route(page,'radar'); opener='btnExpandUrgentModalFromDock'
            else:opener='btnOpenUrgentModal'
            page.locator('#'+opener).click()''')
        s=one(s,'page.wait_for_function("document.activeElement.id === \'btnOpenUrgentModal\'")','page.wait_for_function("(id)=>document.activeElement.id===id",arg=opener)')
        s=one(s,"page.locator('#uxNav-session').click()","page.locator('#uxNav-session').click();real_step(page,0)",False)
    if name=='run_ux_guidance_independent_autotest.py':
        s=one(s,"        if p.locator('#uxgTour').is_visible():","""        p.locator('#splashModal').wait_for(state='hidden')
        if p.locator('#uxgWelcome').count():
            assert p.locator('#uxgWelcome').is_visible()
            p.locator('#uxgTourStart').click()
            assert p.locator('[data-uxg-tour-anchor=true]').is_visible()
        if p.locator('#uxgTour').is_visible():""")
        s=one(s,"        assert not p.locator('#uxgTour').is_visible(),'skip must persist in same profile'","""        p.locator('#splashModal').wait_for(state='hidden')
        assert not p.locator('#uxgWelcome').is_visible()
        assert not p.locator('#uxgTour').is_visible(),'skip must persist in same profile'""")
        # Update is an actual System category action; helper exposes its real tab.
    if name=='run_ux_webobs_route_autotest.py':
        s=one(s,"real_click('btnModeProFits');p.wait_for_function(\"window.AstroLabUXShell.currentRoute==='fits'\")","""real_click('btnModeProFits')
        if p.evaluate('!!window.AstroLabUXSession'):real_route(p,'fits')
        p.wait_for_function("window.AstroLabUXShell.currentRoute==='fits'")""")
    if name=='run_ux_chart_options_autotest.py':
        s=one(s,"    try:p.wait_for_function(\"document.querySelector('#starid')===document.activeElement\")","""    if ux:real_step(p,0)
    try:p.wait_for_function("document.querySelector('#starid')===document.activeElement")""")
    if name=='run_ux_site_location_tools_autotest.py':
        s=one(s,"    country=p.locator('#headerCountrySelect');country.wait_for(state='visible');country.select_option('ES')","""    if ux:show_settings_control(p,'headerCountrySelect')
    country=p.locator('#headerCountrySelect');country.wait_for(state='visible');country.select_option('ES')""")
    if name=='run_ux_modal_boundaries_autotest.py':
        s=one(s,"    def expose(id):\n        q=p.locator('#'+id)","""    def expose(id):
        q=p.locator('#'+id)
        if ux:
            if id in ('btnOpenDonateModal','btnOpenAavsoDonateHeader'):
                real_route(p,'settings')
                if p.locator('#uxPartnerDetails').get_attribute('open') is None:p.locator('#uxPartnerDetails > summary').click()
            show_settings_control(p,id)""")
        start=s.index('    # Settings gear opens/closes')
        end=s.index("    p.locator('#langSelect').wait_for",start)
        s=s[:start]+"""    # Classic popup semantics retained; redesigned Settings is a persistent page.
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
"""+s[end:]
        s=one(s,"    if p.locator('#btnSettingsGear').get_attribute('aria-expanded')!='true':click('btnSettingsGear')\n    p.wait_for_function(\"document.querySelector('#btnSettingsGear').getAttribute('aria-expanded')==='true'\")","""    if ux:show_settings_control(p,'settingsAavsoAidToken')
    else:
        if p.locator('#btnSettingsGear').get_attribute('aria-expanded')!='true':click('btnSettingsGear')
        p.wait_for_function("document.querySelector('#btnSettingsGear').getAttribute('aria-expanded')==='true'")""")
    return s
def main():
    for name in SCRIPTS:
        p=ROOT/name
        if not p.exists():continue
        old=p.read_text(encoding='utf-8')
        if 'install_navigation()' in old:continue
        new=migrate(name,old)
        ast.parse(new,filename=name)
        if new!=old:
            p.write_text(new,encoding='utf-8');print('migrated',name)
if __name__=='__main__':main()
