#!/usr/bin/env python3
"""Actual Classic + UX radar route, both display windows, deterministic native mocks.
No external requests, no real credential, no profile outside isolated test context."""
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
        if os.environ.get('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts);ctx=b.new_context(viewport={'width':1440,'height':1000})
        ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort())
        # Simulate the real desktop native persistence contract, not browser file:// localStorage
        # (its behavior across navigations is implementation-dependent). Only test-created public
        # radar snapshots and local settings are retained in this isolated fake native profile.
        native_store={}
        startup_network={'mode':'ok'}
        def save_native(_source,key,value):native_store[key]=value;return True
        def remove_native(_source,key):native_store.pop(key,None);return True
        ctx.expose_binding('qaNativeSave',save_native)
        ctx.expose_binding('qaNativeRemove',remove_native)
        ctx.expose_binding('qaNativeRead',lambda _source:dict(native_store))
        ctx.expose_binding('qaStartupNetwork',lambda _source:startup_network['mode'])
        ctx.add_init_script('''(()=>{
            const item=(star,extra={})=>({star,ra:123,dec:45,type:'VAR',brightMag:8,faintMag:10,magRange:'8–10 mag',...extra});
            // The test chooses the startup network response before navigation. Explicit user-test
            // changes still override it; no race in which a fresh successful fixture wipes cache.
            const startupMode=()=>window.qaStartupNetwork();
            window.radarFixture={campaignMode:null,toolMode:null,counts:{campaign:0,tool:0}};
            const campaigns=[item('QA CAMPAIGN CACHE',{isLiveCampaign:true,campaignUrl:'https://apps.aavso.org/v2/campaigns/12/',campaignStart:'2026-10-01',requestedPhotometryFilters:['Johnson V'],campaignEnd:null}),item('QA CAMPAIGN CACHE',{isLiveCampaign:true})];
            const tools=[item('QA TARGET TOOL CACHE',{isLiveTargetTool:true}),item('QA CAMPAIGN CACHE',{isLiveTargetTool:true})];
            const result=(mode,targets)=>mode==='error'?{ok:false,networkStatus:'error',targets:[],error:'offline'}:mode==='empty'?{ok:true,networkStatus:'ok',targets:[],notices:[]}:mode==='partial'?{ok:true,networkStatus:'partial',targets:[item('QA PARTIAL CACHE',{isLiveCampaign:true})],notices:[]}:{ok:true,networkStatus:'ok',targets,notices:[]};
            window.qaStoreRestored=false;
            window.addEventListener('astrolab:store-restored',()=>{window.qaStoreRestored=true;});
            window.pywebview={api:{save_store_item:(k,v)=>window.qaNativeSave(k,v),remove_store_item:k=>window.qaNativeRemove(k),get_all_store:async()=>{await new Promise(r=>setTimeout(r,150));return await window.qaNativeRead();},backend_get_credential_status:async()=>({ok:true,target_tool:true,states:{target_tool:'saved'}}),backend_fetch_live_aavso_campaign_targets:async()=>{window.radarFixture.counts.campaign++;return result(window.radarFixture.campaignMode??await startupMode(),campaigns);},backend_fetch_aavso_target_tool_targets:async()=>{window.radarFixture.counts.tool++;return result(window.radarFixture.toolMode??await startupMode(),tools);}}};
        })()''')
        p=ctx.new_page();p.set_default_timeout(30000)
        def start():
            p.goto(INDEX.as_uri(),wait_until='domcontentloaded');p.wait_for_function('window.AstroLabRadarCache && window._syncLiveAavsoOnlineTargets')
            if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
            p.evaluate("window.dispatchEvent(new Event('pywebviewready'))")
            p.wait_for_function("window.qaStoreRestored && window.AstroLabRadarCache.status().target_tool.phase!=='disabled'")
            p.evaluate("window.AstroLabUXShell?.navigate?.('radar')")
        def phase(source,state):
            try:p.wait_for_function('([source,state])=>window.AstroLabRadarCache.status()[source].phase===state',arg=[source,state])
            except Exception as exc:
                raise AssertionError(f"{source}: expected {state}; actual {p.evaluate('window.AstroLabRadarCache.status()')}; cache keys {list(native_store)}") from exc
        def refresh():p.evaluate('async()=>await window._syncLiveAavsoOnlineTargets()')
        def names():return p.evaluate('window.AAVSO_URGENT_CATALOGUE.map(x=>x.star)')
        def status(source,state):
            for id in ('radarCacheStatusDock','radarCacheStatusModal'):
                row=p.locator(f'#{id} [data-source="{source}"]');assert row.get_attribute('data-state')==state,(id,row.inner_text())
                assert row.locator('a').get_attribute('href').startswith('https://')
        start();base=len(names());assert base>=1000
        p.locator('#btnRefreshRadarDock').click();phase('campaign','fresh');phase('target_tool','fresh');status('campaign','fresh');status('target_tool','fresh')
        assert names().count('QA CAMPAIGN CACHE')==1 and 'QA TARGET TOOL CACHE' in names()
        assert p.evaluate("window.AAVSO_URGENT_CATALOGUE.find(x=>x.star==='QA CAMPAIGN CACHE').requestedPhotometryFilters[0]")=='Johnson V'
        stamp=p.evaluate('window.AstroLabRadarCache.status().campaign.fetchedAt')
        p.evaluate("window.radarFixture.campaignMode='error';window.radarFixture.toolMode='error'")
        refresh();phase('campaign','cached');phase('target_tool','cached');status('campaign','cached');status('target_tool','cached');assert p.evaluate('window.AstroLabRadarCache.status().campaign.fetchedAt')==stamp
        counts=p.evaluate('window.radarFixture.counts');p.evaluate("document.querySelector('#btnOpenUrgentModal').click()")
        p.wait_for_function("document.querySelector('#urgentStarsModal').classList.contains('open')");assert p.locator('#radarCacheStatusModal').is_visible()
        assert p.evaluate('window.radarFixture.counts')==counts,'opening radar triggers unnecessary request'
        p.locator('#btnCloseUrgentModal').click()
        p.evaluate("window.radarFixture.campaignMode='partial'");refresh();phase('campaign','partial');assert 'QA PARTIAL CACHE' in names() and 'QA CAMPAIGN CACHE' in names();assert p.evaluate('window.AstroLabRadarCache.status().campaign.fetchedAt')==stamp
        # Ensure the actual native bridge received all three separate snapshots before reopening.
        p.wait_for_function("async()=>{const disk=await window.qaNativeRead();return ['seestar_radar_campaign_cache_v1','seestar_radar_campaign_partial_cache_v1','seestar_radar_target_tool_cache_v1'].every(k=>!!disk[k])}")
        import json
        partial_snapshot=json.loads(native_store['seestar_radar_campaign_partial_cache_v1']);complete_snapshot=json.loads(native_store['seestar_radar_campaign_cache_v1']);tool_snapshot=json.loads(native_store['seestar_radar_target_tool_cache_v1'])
        assert complete_snapshot['fetchedAt']==stamp and any(x['star']=='QA PARTIAL CACHE' for x in partial_snapshot['targets'])
        # Restart must restore the exact native persisted snapshots, including individual timestamps.
        # Deliberately clear browser storage first: this exercises desktop rehydration, not a localStorage shortcut.
        p.evaluate("try{localStorage.clear()}catch(_){}")
        startup_network['mode']='error'  # before navigation: any startup refresh is genuinely offline.
        start();phase('campaign','partial_cached')
        p.wait_for_function("['saved_pending','cached'].includes(window.AstroLabRadarCache.status().target_tool.phase)")
        assert 'QA PARTIAL CACHE' in names() and 'QA CAMPAIGN CACHE' in names() and 'QA TARGET TOOL CACHE' in names()
        assert p.evaluate('window.AstroLabRadarCache.status().campaign.fetchedAt')==stamp
        assert p.evaluate('window.AstroLabRadarCache.status().campaign.partialAt')==partial_snapshot['fetchedAt']
        assert p.evaluate('window.AstroLabRadarCache.status().target_tool.fetchedAt')==tool_snapshot['fetchedAt']
        # Exercise the offline refresh after restart as well. If a normal startup refresh was
        # already in flight, it is coalesced with this request; both sources must remain cached.
        p.evaluate("window.radarFixture.campaignMode='error';window.radarFixture.toolMode='error'")
        refresh();phase('campaign','partial_cached');phase('target_tool','cached');status('campaign','partial_cached');status('target_tool','cached')
        assert p.evaluate('window.radarFixture.counts.campaign>=1 && window.radarFixture.counts.tool>=1')
        assert p.evaluate('window.AstroLabRadarCache.status().campaign.fetchedAt')==stamp
        assert p.evaluate('window.AstroLabRadarCache.status().campaign.partialAt')==partial_snapshot['fetchedAt']
        assert p.evaluate('window.AstroLabRadarCache.status().target_tool.fetchedAt')==tool_snapshot['fetchedAt']
        assert json.loads(native_store['seestar_radar_campaign_cache_v1'])==complete_snapshot
        assert json.loads(native_store['seestar_radar_campaign_partial_cache_v1'])==partial_snapshot
        assert json.loads(native_store['seestar_radar_target_tool_cache_v1'])==tool_snapshot
        p.evaluate("window.radarFixture.campaignMode='empty';window.radarFixture.toolMode='error'");refresh();phase('campaign','fresh');assert p.evaluate('window.AstroLabRadarCache.status().campaign.targets.length')==0;assert 'QA PARTIAL CACHE' not in names();assert 'QA TARGET TOOL CACHE' in names()
        # Advance the clock by exactly 30 days after the newest saved timestamp.
        p.evaluate("window.qaRealNow=Date.now;const stamp=Math.max(...Object.values(window.AstroLabRadarCache.status()).map(x=>x.fetchedAt||0));Date.now=()=>stamp+30*24*60*60*1000+1;window.AstroLabRadarCache.restore()")
        phase('campaign','expired');phase('target_tool','expired');assert 'QA CAMPAIGN CACHE' not in names() and 'QA TARGET TOOL CACHE' not in names();assert len(names())>=1000
        assert p.evaluate("window.safeGetStorage('seestar_radar_campaign_cache_v1',null)===null && window.safeGetStorage('seestar_radar_target_tool_cache_v1',null)===null")
        p.wait_for_function("async()=>{const disk=await window.qaNativeRead();return !disk.seestar_radar_campaign_cache_v1&&!disk.seestar_radar_target_tool_cache_v1}")
        # Eight localized inline messages, no stale false-live claims or external updates.
        texts=set()
        for lang in ('en','ru','es','de','fr','cs','zh','ber'):
            p.evaluate("l=>{const s=document.querySelector('#langSelect');s.value=l;s.dispatchEvent(new Event('change',{bubbles:true}));window.AstroLabRadarCache.render()}",lang)
            p.wait_for_function('(l)=>window.AstroLabUX.lang()===l',arg=lang);texts.add(p.locator('#radarCacheStatusDock').inner_text())
        assert len(texts)==8
        b.close();print('RADAR_NETWORK_CACHE_BROWSER_PASS (real refresh, both radar views, restart, partial, verified empty, expiry, 8 languages, no unnecessary modal fetch)')

if __name__=='__main__':main()
