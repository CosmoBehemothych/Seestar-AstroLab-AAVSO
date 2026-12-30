#!/usr/bin/env python3
"""Instrument actual Playwright locator actions without touching app or relaxing tests.
Run from checkout: python tests/run_ux_qa_record.py --output qa-logs --all
Per action records successful dispatch (not alone functional PASS), selectors and suite outcome.
Each suite process fresh. Cases with assertions failed are never recorded as PASS.
"""
import argparse, csv, json, os, pathlib, runpy, subprocess, sys, time, traceback, tempfile
HERE=pathlib.Path(__file__).resolve().parent
SUITES=['run_ux_routes_autotest.py','run_ux_guidance_independent_autotest.py','run_ux_journal_route_autotest.py','run_ux_learn_observation_routes_autotest.py','run_ux_credentials_route_autotest.py','run_ux_fits_graph_routes_autotest.py','run_ux_webobs_route_autotest.py','run_ux_private_preview_route_autotest.py','run_ux_radar_tools_autotest.py','run_ux_lab_route_autotest.py','run_ux_settings_tools_autotest.py','run_ux_fits_settings_autotest.py','run_ux_conversion_tools_autotest.py','run_ux_keyboard_reflow_autotest.py','run_ux_radar_extended_autotest.py','run_ux_observation_calendar_autotest.py','run_ux_fits_player_tools_autotest.py','run_ux_chart_options_autotest.py','run_ux_radar_urgent_tools_autotest.py','run_ux_site_location_tools_autotest.py','run_ux_quality_dialog_actions_autotest.py','run_ux_selected_layer_scope_autotest.py','run_ux_modal_boundaries_autotest.py','run_ux_conditional_decisions_autotest.py']
LEGACY=['run_desktop_user_journeys_autotest.py','run_conversion_journal_autotest.py','run_fits_graph_link_autotest.py','run_ux_accessibility_autotest.py']
ADDITIONAL=['run_ux_guidance_autotest.py','run_ux_integration_routes_autotest.py','run_ux_observation_workflow_autotest.py','run_ux_secondary_pages_autotest.py']
CLASSIC_SHARED=['run_ux_settings_tools_autotest.py','run_ux_fits_settings_autotest.py','run_ux_conversion_tools_autotest.py','run_ux_radar_extended_autotest.py','run_ux_observation_calendar_autotest.py','run_ux_fits_player_tools_autotest.py','run_ux_chart_options_autotest.py','run_ux_radar_urgent_tools_autotest.py','run_ux_site_location_tools_autotest.py','run_ux_quality_dialog_actions_autotest.py','run_ux_selected_layer_scope_autotest.py','run_ux_modal_boundaries_autotest.py','run_ux_conditional_decisions_autotest.py']

def child(suite, output):
    from playwright.sync_api import Locator, Page
    actions=[];events=[]; started=time.time(); status='PASS'; exception=''
    # Stable semantic identities for generated controls. Never log text input values
    # or secret keys. Generic class alone cannot identify a user action.
    sem=r'''e=>{if(e.id)return e.id;if(e.dataset.scopeTab)return e.dataset.scopeTab;if(e.dataset.uxRoute)return e.dataset.uxRoute;
    for(const k of ['btn-obs-prep-aavso','beginner-slide-tab','v6-target-pick-btn','obs-dp-day','btn-obs-del','ios-toast-undo-btn'])if(e.classList.contains(k))return 'dynamic:'+k;
    if(e.hasAttribute('data-city-hit'))return 'dynamic:site-city-hit';if(e.hasAttribute('data-pick-site-idx'))return 'dynamic:site-profile-pick';
    if(e.hasAttribute('data-urgent-sec-chk'))return 'dynamic:urgent-section-'+e.getAttribute('data-urgent-sec-chk');
    if(e.tagName==='TR'&&e.hasAttribute('data-session-id'))return 'dynamic:journal-session-row';
    if(e.tagName==='TD'&&e.closest('tr[data-star-name]'))return 'dynamic:observation-star-cell';
    if(e.tagName==='SUMMARY'&&e.parentElement?.id)return e.parentElement.id+':summary';
    return 'class:'+e.tagName+':'+e.className;}'''
    # Record real dispatched DOM actions from pages, including dynamically generated
    # cards, guide tabs, original controls, keyboard-driven buttons and native proxies.
    old_goto=Page.goto
    def goto(page,*args,**kwargs):
        page.on('console',lambda msg: record_console(msg.text))
        page.add_init_script('''(()=>{const semantic=('''+sem+''');for(const t of ['click','change','input'])document.addEventListener(t,e=>{if(!e.isTrusted)return;const x=e.target.closest('button,input,select,summary,a,[role=button],tr[data-session-id]');if(!x)return;const id=semantic(x);console.debug('ASTROLAB_QA_EVENT:'+JSON.stringify({type:t,id,tag:x.tagName,value:x.tagName==='SELECT'?x.value:undefined}));},true);})();''')
        return old_goto(page,*args,**kwargs)
    def record_console(msg):
        if msg.startswith('ASTROLAB_QA_EVENT:'):
            try:events.append(json.loads(msg.split(':',1)[1]))
            except Exception:pass
    Page.goto=goto
    def wrap(original,name):
        def perform(locator,*args,**kwargs):
            meta={}
            try:meta=locator.evaluate('el=>({id:('+sem+')(el),tag:el.tagName})',timeout=1500)
            except Exception:meta={'id':str(locator),'tag':'unknown'}
            action={'operation':name,**meta,'success':False}; actions.append(action)
            try:
                res=original(locator,*args,**kwargs);action['success']=True;return res
            except Exception as e:
                action['error']=str(e)[:800];raise
        return perform
    for n in ('click','fill','select_option','check','uncheck','hover','press','set_input_files','focus'):
        setattr(Locator,n,wrap(getattr(Locator,n),n))
    try:
        # New standalone workflow accepts arguments; do not expose recorder flags
        # or write screenshots into the source folder. The pinned real public FITS
        # run is a separate direct workflow gate; recorder uses its synthetic CSV path.
        with tempfile.TemporaryDirectory(prefix='astrolab-qa-record-') as td:
            prior_argv=sys.argv[:];prior_secondary=os.environ.get('ASTROLAB_SECONDARY_QA_OUT')
            try:
                sys.argv=[str(HERE/suite)]
                if suite=='run_ux_observation_workflow_autotest.py':sys.argv+=['--screenshots',str(pathlib.Path(td)/'session')]
                if suite=='run_ux_secondary_pages_autotest.py':os.environ['ASTROLAB_SECONDARY_QA_OUT']=str(pathlib.Path(td)/'secondary')
                runpy.run_path(str(HERE/suite),run_name='__main__')
            finally:
                sys.argv=prior_argv
                if prior_secondary is None:os.environ.pop('ASTROLAB_SECONDARY_QA_OUT',None)
                else:os.environ['ASTROLAB_SECONDARY_QA_OUT']=prior_secondary
    except BaseException as e:
        exception=traceback.format_exc();print(exception,file=sys.stderr)
        status='BLOCKED' if 'Failed to launch' in exception or 'Operation not permitted' in exception or 'Executable doesn\'t exist' in exception else 'FAIL'
    output.write_text(json.dumps({'suite':suite,'status':status,'elapsed_s':time.time()-started,'actions':actions,'trusted_events':events,'error':exception},ensure_ascii=False,indent=2),encoding='utf-8')
    return 0 if status=='PASS' else 1

def main():
    p=argparse.ArgumentParser();p.add_argument('--child');p.add_argument('--output',type=pathlib.Path,required=True);p.add_argument('--all',action='store_true');p.add_argument('--legacy',action='store_true',help='Also execute and instrument original actual-index suites, not inlined engine-only tests');p.add_argument('--integrations',action='store_true',help='Also execute and instrument separate guidance/network actual-index suites');p.add_argument('--classic-shared',action='store_true',help='Only select shared action suites that support Classic and UX layouts');p.add_argument('--suite',action='append',default=[]);a=p.parse_args()
    if a.child:return child(a.child,a.output)
    a.output.mkdir(parents=True,exist_ok=True);results=[]
    for suite in list(dict.fromkeys((SUITES if a.all else a.suite)+(LEGACY if a.legacy else [])+(ADDITIONAL if a.integrations else [])+(CLASSIC_SHARED if a.classic_shared else []))):
        if suite not in SUITES+LEGACY+ADDITIONAL:raise ValueError(suite)
        out=a.output/(pathlib.Path(suite).stem+'.json');log=out.with_suffix('.log')
        with log.open('w') as f:subprocess.run([sys.executable,__file__,'--child',suite,'--output',str(out)],stdout=f,stderr=subprocess.STDOUT)
        if out.exists():results.append(json.loads(out.read_text()))
        else:results.append({'suite':suite,'status':'BLOCKED','actions':[],'trusted_events':[],'error':'Process died before record, see log'})
    (a.output/'suite_results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    ledger={}
    for result in results:
        for action in result['actions']:
            id=action.get('id'); entry=ledger.setdefault(id,[]); entry.append({'suite':result['suite'],'suite_status':result['status'],'operation':action['operation'],'action_success':action['success']})
        for event in result['trusted_events']:
            id=event.get('id');ledger.setdefault(id,[]).append({'suite':result['suite'],'suite_status':result['status'],'operation':'trusted_dom_'+event['type'],'action_success':True})
    (a.output/'observed_actions.json').write_text(json.dumps(ledger,ensure_ascii=False,indent=2),encoding='utf-8')
    print('UX_QA_SUITE_RESULTS',json.dumps([{'suite':r['suite'],'status':r['status'],'actions':len(r['actions']),'trusted_events':len(r['trusted_events'])} for r in results],ensure_ascii=False))
    return 0 if results and all(r['status']=='PASS' for r in results) else 1
if __name__=='__main__':sys.exit(main())
