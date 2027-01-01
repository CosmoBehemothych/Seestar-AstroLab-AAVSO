"""Actual app UX with Playwright's injected local clock. No live catalogues, files,
photometry or uploads; seasonal UI must not mutate the existing scientific state."""
import argparse, datetime as dt, json, os, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from capture_home_states import verify_reviewed_asset_files, verify_original_brand_and_photo, assert_r8_poster, assert_season_off_home
TZ='Europe/Moscow'; Z=dt.timezone(dt.timedelta(hours=3))  # Fixed Moscow offset for these 2026/2027 fixtures, no Windows tzdata dependency
ROOT=Path(__file__).resolve().parents[1]
SEASONAL_MODE='astrolab_seasonal_mode_v1'; YEAR='astrolab_seasonal_newyear_year_v1'

def local(y,m,d,h=12,mi=0,s=0,ms=0):return dt.datetime(y,m,d,h,mi,s,ms*1000,tzinfo=Z)
# Chromium sometimes serializes equivalent opaque computed colors as RGB or
# RGBA with alpha 1 (e.g. after a transition completes). Canonicalize only
# numeric CSS RGB(A) tokens. No rounding/tolerance; preserve real alpha and all
# non-color text, geometry, gradients, shadows, borders, and state attributes.
_RGB_COLOR=re.compile(r'\brgba?\(\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)(?:\s*,\s*([0-9.]+))?\s*\)')
def canonical_computed_color(value):
    from decimal import Decimal
    def norm(m):
        nums=[Decimal(x) for x in m.groups()[:3]]+[Decimal(m.group(4) or '1')]
        return 'rgba('+','.join(format(x.normalize(),'f') for x in nums)+')'
    return _RGB_COLOR.sub(norm,value)
assert canonical_computed_color('rgb(1,2,3)')==canonical_computed_color('rgba(1, 2, 3, 1)')
assert canonical_computed_color('rgba(1,2,3,.99999)')!=canonical_computed_color('rgb(1,2,3)')
assert canonical_computed_color('rgb(1,2,4)')!=canonical_computed_color('rgb(1,2,3)')
# CI saw legitimate intermediate alpha 0.996 and 0.004 while the ordinary
# 160ms button transitions were running. Those are NOT equivalent endpoint
# colors. Keep exact numeric comparisons; measure only after the actual route,
# current step, DOM aria-current selection, and browser CSS transitions settle.
assert canonical_computed_color('rgba(1,2,3,0.996)')!=canonical_computed_color('rgb(1,2,3)')
assert canonical_computed_color('rgba(1,2,3,0.004)')!=canonical_computed_color('rgba(1,2,3,0)')
RAIL_SNAPSHOT=r"""expectedStep=>{
    const r=document.getElementById('uxSessionSteps');
    if(!r)return {ready:false,reason:'missing rail'};
    const buttons=[...r.querySelectorAll('button')];
    const sig=e=>{const s=getComputedStyle(e),b=e.getBoundingClientRect();
      return [b.width,b.height,s.padding,s.gap,s.background,s.border,s.color,s.boxShadow,s.borderRadius]};
    // Read all styles/layout first, explicitly flushing newly applied classes
    // and responsive CSS before querying the browser's real transition state.
    const rail=sig(r),buttonSigs=buttons.map(sig);
    const logical=window.AstroLabUXSession.currentStep,route=window.AstroLabUXShell.currentRoute;
    const active=buttons.filter(b=>b.getAttribute('aria-current')==='step').map(b=>Number(b.dataset.uxStep));
    const activeTransitions=r.getAnimations({subtree:true})
      .filter(a=>typeof a.transitionProperty==='string'&&(a.pending||!['idle','finished'].includes(a.playState)))
      .map(a=>({property:a.transitionProperty,state:a.playState,pending:a.pending,target:a.effect?.target?.id||'',time:a.currentTime}));
    return {ready:route==='session'&&logical===expectedStep&&active.length===1&&active[0]===expectedStep&&buttons.length===5&&rail[0]>0&&rail[1]>0,
      logical,route,active,activeTransitions,rail,buttons:buttonSigs};
}"""
def run(site,shots):
    verify_reviewed_asset_files(site)
    errors=[]; outcomes=[]
    with sync_playwright() as pw:
        opts={'args':['--no-sandbox','--disable-dev-shm-usage']}
        if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts)
        def make(time,reduce=False,legacy=None,last_year=None):
            # Browser-native offline avoids queued route.abort callbacks during Windows startup; local file:// remains readable.
            c=b.new_context(viewport={'width':1366,'height':768},timezone_id=TZ,locale='ru-RU',reduced_motion='reduce' if reduce else 'no-preference',offline=True,service_workers='block')
            if legacy is not None:c.add_init_script(f"localStorage.setItem('{SEASONAL_MODE}',{json.dumps(legacy)});")
            if last_year is not None:c.add_init_script(f"localStorage.setItem('{YEAR}',{json.dumps(str(last_year))});")
            p=c.new_page();p.set_default_timeout(12000);p.on('pageerror',lambda e:errors.append(str(e)));p.clock.install(time=time);p.goto((site/'index.html').resolve().as_uri(),wait_until='domcontentloaded',timeout=60000);
            if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
            if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
            p.wait_for_function('!!window.AstroLabUXShell && !!window.AstroLabUXSession')
            p.evaluate("()=>{const s=document.querySelector('#langSelect');s.value='ru';s.dispatchEvent(new Event('change',{bubbles:true}));}")
            return c,p
        def dismiss_intro(p):
            if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
            if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
        def nav(p,route):p.locator('#uxNav-'+route).click();p.wait_for_function('(r)=>window.AstroLabUXShell.currentRoute===r',arg=route)
        def step(p,n):p.locator('#uxStep-'+str(n)).click();p.wait_for_function('(s)=>window.AstroLabUXSession.currentStep===s',arg=n)
        def plain_rail(p):
            rail=p.locator('#uxSessionSteps')
            assert rail.get_attribute('data-seasonal') is None
            assert rail.get_attribute('data-season') is None
            assert p.locator('#uxSeasonalStepArt,.ux-seasonal-step-art,.ux-seasonal-step-petals,.ux-seasonal-step-ground,.ux-spring-edge').count()==0
            assert rail.locator('button').count()==5
        def rail_signature(p,expected_step=0):
            plain_rail(p)
            # Browser polling, not a sleep in the fake calendar clock. If a
            # wrong step or a stuck CSS transition never settles, fail and print
            # the full observed state. Do not retry until it matches a baseline.
            try:
                p.wait_for_function(
                    '(s)=>{const a=('+RAIL_SNAPSHOT+')(s);return a.ready&&a.activeTransitions.length===0}',
                    arg=expected_step,polling=50,timeout=5000)
            except PlaywrightTimeoutError as exc:
                raise AssertionError(('rail did not settle',expected_step,p.evaluate(RAIL_SNAPSHOT,expected_step))) from exc
            raw=p.evaluate(RAIL_SNAPSHOT,expected_step)
            assert raw['ready'] and not raw['activeTransitions'],('rail changed after settle',expected_step,raw)
            plain_rail(p)
            def canon(x):return [canonical_computed_color(v) if isinstance(v,str) else v for v in x]
            return {'logical':raw['logical'],'route':raw['route'],'active':raw['active'],'rail':canon(raw['rail']),'buttons':[canon(x) for x in raw['buttons']]}
        def state(p):return p.evaluate('''()=>({science:window.getAstroLabScientificDatasetState(),star:document.getElementById('starid').value,obs:document.getElementById('obscode').value,mode:document.body.classList.contains('astrolab-pro-fits')?'PRO':document.body.classList.contains('astrolab-lab-only')?'LAB':'CSV',exportDisabled:document.getElementById('btnConvert').disabled})''')
        def hit(p,sel):
            box=p.locator(sel).bounding_box();assert box,sel
            return box
        def within(a,bb):return a['x']>=bb['x']-1 and a['y']>=bb['y']-1 and a['x']+a['width']<=bb['x']+bb['width']+1 and a['y']+a['height']<=bb['y']+bb['height']+1
        def shot(p,name):
            if shots:p.screenshot(path=str(shots/(name+'.png')))
        c,p=make(local(2026,12,15),legacy='off');assert p.locator('#uxSeasonalPromo').is_visible();p.wait_for_function("document.querySelector('#uxSeasonalCozyArt img')?.naturalWidth>0");assert p.locator('#uxSessionStatus').is_hidden() and p.locator('#uxHomeSessionDetails').is_hidden();assert p.locator('#uxHome-pro').count()==0;before=state(p)
        assert p.locator('#uxSeasonalGreeting').count()==0
        for w,h in [(1920,1080),(1366,768),(1024,768),(390,844)]:
            p.set_viewport_size({'width':w,'height':h});p.clock.run_for(420);hb=hit(p,'#uxCurrentSession');art=hit(p,'#uxSeasonalCozyArt')
            assert within(hit(p,'#uxSeasonalPromo'),hb) and within(art,hb),(w,hb,art)
            assert art['width']>=hb['width']*.60 if w>700 else art['width']>=hb['width']*.98
            assert p.locator('#uxSeasonalCozyArt').get_attribute('aria-hidden')=='true'
            assert p.evaluate("getComputedStyle(document.querySelector('#uxSeasonalCozyArt img')).objectFit==='cover'&&getComputedStyle(document.querySelector('#uxSeasonalCozyArt video')).objectFit==='cover'")
            assert p.locator('#uxSessionStatus').is_hidden() and p.locator('#uxReviewSession').is_hidden()
            shot(p,f'seasonal-home-{w}x{h}')
            p.locator('#uxThemeToggle').click();shot(p,f'seasonal-home-light-{w}x{h}');p.locator('#uxThemeToggle').click()
        p.set_viewport_size({'width':1366,'height':768})
        assert p.locator('#uxSeasonalCozyArt video').count()==1
        assert p.evaluate("getComputedStyle(document.querySelector('#uxSeasonalCozyArt')).pointerEvents==='none'")
        nav(p,'session');plain_rail(p)
        for n in range(5):
            step(p,n);plain_rail(p)
            assert all(p.locator('#uxStep-'+str(i)).is_visible() for i in range(5))
            assert state(p)==before,(n,state(p),before)
        for w,h in [(1920,1080),(1366,768),(1024,768),(390,844)]:
            p.set_viewport_size({'width':w,'height':h});step(p,0);p.clock.run_for(420)
            bounds=p.evaluate('''()=>{const box=e=>{let b=e.getBoundingClientRect();return {x:b.x,y:b.y,width:b.width,height:b.height}};const rail=document.getElementById('uxSessionSteps');return {rail:box(rail),buttons:[...rail.querySelectorAll('button')].map(box),width:innerWidth}}''')
            p.evaluate('window.scrollTo(0,0)');shot(p,f'seasonal-steps-{w}x{h}');assert all(within(bb,bounds['rail']) for bb in bounds['buttons']),(w,bounds);assert bounds['rail']['x']+bounds['rail']['width']<=w+1,(w,bounds)
            plain_rail(p)
        outcomes.append('winter-home-only-and-ordinary-five-steps-responsive-science-unchanged')
        # No seasonal settings or legacy mode controls; the calendar is automatic.
        removed='#uxSeasonalSettings,#chkSeasonalDecor,#chkSeasonalStatic,#uxSeasonalSettingStatus'
        nav(p,'settings');assert not p.locator(removed).count()
        labels=set();opts=p.evaluate("Array.from(document.querySelector('#langSelect').options).map(o=>o.value)")
        for l in opts:
            p.evaluate("l=>{const s=document.querySelector('#langSelect');s.value=l;s.dispatchEvent(new Event('change',{bubbles:true}));}",l);p.wait_for_timeout(70)
            assert not p.locator(removed).count(),l
            labels.add(p.locator('#uxSeasonalPromo .ux-seasonal-season').text_content())
        assert len(opts)==8 and len(labels)==8,labels; assert any('English' in x for x in labels)
        # Ignore old disabled/static values, whether restored by native storage or sent by a storage event.
        p.evaluate(f"window.safeSetStorage('{SEASONAL_MODE}','static');window.dispatchEvent(new Event('pywebviewready'))")
        p.evaluate(f"window.safeSetStorage('{SEASONAL_MODE}','off');window.dispatchEvent(new StorageEvent('storage',{{key:'{SEASONAL_MODE}',newValue:'off'}}))")
        nav(p,'home');p.wait_for_function("document.querySelector('#uxSeasonalCozyArt')?.dataset.running==='true'")
        assert p.locator('#uxSeasonalCozyArt').get_attribute('data-running')=='true';assert state(p)==before
        p.reload(wait_until='domcontentloaded');dismiss_intro(p);p.wait_for_function("document.querySelector('#uxSeasonalCozyArt')?.dataset.running==='true'")
        assert p.locator('#uxSeasonalPromo').is_visible();nav(p,'settings');assert not p.locator(removed).count()
        # Only the OS reduced-motion preference can pause decoration, including later changes.
        p.emulate_media(reduced_motion='reduce');nav(p,'home');p.wait_for_function("document.querySelector('#uxSeasonalCozyArt')?.dataset.running==='false'");assert p.locator('#uxSeasonalPromo').is_visible()
        nav(p,'session');plain_rail(p);nav(p,'lab');plain_rail(p);assert p.locator('#uxSeasonalCozyArt').get_attribute('data-running')=='false'
        p.emulate_media(reduced_motion='no-preference');nav(p,'session');plain_rail(p);nav(p,'lab');plain_rail(p);assert p.locator('#uxSeasonalCozyArt').get_attribute('data-running')=='false'
        assert state(p)==before;c.close();outcomes.append('eight-locales-no-settings-legacy-off-static-ignored-reload-system-motion-and-inactive-route')
        c,p=make(local(2027,1,16));assert p.locator('#uxSeasonalPromo').is_visible();nav(p,'session');plain_rail(p);c.close();outcomes.append('jan16-remains-winter-home-only')
        c,p=make(local(2027,1,1,0,0,10));assert p.locator('#uxSeasonalGreeting').count()==0;c.close();outcomes.append('late-new-year-launch-no-catchup')
        def cross(p,year=2027):
            target=int(local(year,1,1,0,0,0,250).timestamp()*1000);t=p.evaluate('Date.now()');assert t<target,(t,target);p.clock.run_for(target-t)
        c,p=make(local(2026,12,31,23,59,15));nav(p,'session');step(p,3);before=state(p);cross(p);p.locator('#uxSeasonalGreeting').wait_for(state='visible');assert '2027' in p.locator('#uxSeasonalGreeting').inner_text();assert p.locator('#uxSeasonalGreeting').get_attribute('data-motion')=='play';assert p.locator('#uxSeasonalGreetingSnow .ux-seasonal-greetingflake').count()==26;assert p.evaluate("getComputedStyle(document.querySelector('#uxSeasonalGreetingSnow .ux-seasonal-greetingflake')).animationPlayState==='running'");p.evaluate("document.getElementById('uxSeasonalGreeting').dataset.qaIdentity='one-greeting'")
        assert p.locator('#uxSeasonalGreeting').locator('xpath=..').get_attribute('id')=='uxSessionWorkspace'
        assert p.evaluate(f"window.safeGetStorage('{YEAR}',null)")=='2027';assert p.locator('#uxSeasonalGreeting [role=dialog],#uxSeasonalGreeting audio').count()==0
        for n in (0,1,2,3,4):
            step(p,n);plain_rail(p);assert p.locator('#uxSeasonalGreeting').is_visible();assert p.locator('#uxSeasonalGreeting').get_attribute('data-qa-identity')=='one-greeting';assert p.locator('#uxSeasonalGreeting').count()==1;assert state(p)==before
        for w,h in [(1920,1080),(1366,768),(1024,768)]:
            p.set_viewport_size({'width':w,'height':h});step(p,0);p.clock.run_for(420)
            bounds=p.evaluate('''()=>{const box=e=>{let b=e.getBoundingClientRect();return {x:b.x,y:b.y,width:b.width,height:b.height}};return {greeting:box(document.getElementById('uxSeasonalGreeting')),dismiss:box(document.getElementById('uxSeasonalDismiss')),rail:box(document.getElementById('uxSessionSteps'))}}''')
            p.evaluate('window.scrollTo(0,0)');shot(p,f'newyear-steps-{w}x{h}');gb=bounds['greeting'];assert within(bounds['dismiss'],gb),(w,bounds);assert gb['x']+gb['width']<=w+1 and abs(gb['width']-bounds['rail']['width'])<=3,(w,bounds)
        nav(p,'home');assert p.locator('#uxSeasonalGreeting').get_attribute('data-qa-identity')=='one-greeting';assert p.locator('#uxSeasonalGreeting').get_attribute('data-motion')=='static';shot(p,'newyear-home');p.locator('#uxSeasonalDismiss').click();assert p.locator('#uxSeasonalGreeting').count()==0;nav(p,'session');assert p.locator('#uxSeasonalGreeting').count()==0;p.reload(wait_until='domcontentloaded');assert p.locator('#uxSeasonalGreeting').count()==0;c.close();outcomes.append('live-midnight-every-step-single-notification-dismiss-persisted')
        c,p=make(local(2026,12,31,23,59,15),True);cross(p);p.locator('#uxSeasonalGreeting').wait_for(state='visible');assert p.locator('#uxSeasonalGreeting').get_attribute('data-motion')=='static';assert p.evaluate("getComputedStyle(document.querySelector('#uxSeasonalGreetingSnow .ux-seasonal-greetingflake')).animationName==='none'");assert p.locator('#uxSeasonalGreeting').locator('xpath=..').get_attribute('id')=='uxRoute-home';shot(p,'newyear-home-static');c.close();outcomes.append('midnight-home-reduced-motion-static')
        c,p=make(local(2026,12,31,23,59,15));nav(p,'session');step(p,2)
        p.evaluate("()=>{window.qaSeasonHidden=true;Object.defineProperty(document,'hidden',{configurable:true,get:()=>window.qaSeasonHidden});document.dispatchEvent(new Event('visibilitychange'));}")
        plain_rail(p);cross(p)
        assert p.locator('#uxSeasonalGreeting').count()==1 and p.locator('#uxSeasonalGreeting').get_attribute('data-motion')=='static'
        p.evaluate("()=>{window.qaSeasonHidden=false;document.dispatchEvent(new Event('visibilitychange'));}")
        assert p.locator('#uxSeasonalGreeting').is_visible() and p.locator('#uxSeasonalGreeting').get_attribute('data-motion')=='static';assert p.evaluate(f"window.safeGetStorage('{YEAR}',null)")=='2027';c.close();outcomes.append('continuous-minimized-clock-observation-static-no-delayed-animation')
        c,p=make(local(2026,12,31,23,59,40));p.clock.fast_forward(90000);assert p.locator('#uxSeasonalGreeting').count()==0;c.close();outcomes.append('sleep-skip-catchup')
        c,p=make(local(2026,12,31,23,59,20));p.clock.set_system_time(local(2027,1,1,0,0,0,100));p.clock.run_for(60000);assert p.locator('#uxSeasonalGreeting').count()==0;c.close();outcomes.append('clock-jump-skip-catchup')
        c,p=make(local(2027,11,30,23,59,15),legacy='off');assert p.locator('#uxCurrentSession').get_attribute('data-season')=='autumn'
        target=int(local(2027,12,1,0,0,0,300).timestamp()*1000);p.clock.run_for(target-p.evaluate('Date.now()'));p.locator('#uxSeasonalPromo').wait_for(state='visible');assert '2027–2028' in p.locator('#uxSeasonalPromo').inner_text();plain_rail(p);c.close();outcomes.append('future-dec1-automatically-starts-with-legacy-off')
        c,p=make(local(2027,12,31,23,59,15),legacy='static',last_year=2027);cross(p,2028);p.locator('#uxSeasonalGreeting').wait_for(state='visible');assert '2028' in p.locator('#uxSeasonalGreeting').inner_text();assert p.locator('#uxSeasonalGreeting').get_attribute('data-motion')=='play';assert p.evaluate(f"window.safeGetStorage('{YEAR}',null)")=='2028';p.locator('#uxSeasonalDismiss').click();assert p.locator('#uxSeasonalGreeting').count()==0;c.close();outcomes.append('future-new-year-is-automatic-and-new-year-dismissal-remains')
        c,p=make(local(2028,1,15,23,59,15),legacy='off');assert p.locator('#uxSeasonalPromo').is_visible();target=int(local(2028,1,16,0,0,0,300).timestamp()*1000);p.clock.run_for(target-p.evaluate('Date.now()'));assert p.locator('#uxSeasonalPromo').is_visible();plain_rail(p);c.close();outcomes.append('future-jan16-remains-winter-live')
        # Spring acceptance: live boundary with the real entrypoint, no user
        # switch, no stale winter/NY art, and a single inert decoration layer.
        c,p=make(local(2027,2,28,23,59,15),legacy='off')
        assert p.locator('#uxCurrentSession').get_attribute('data-season')=='winter'
        nav(p,'session');step(p,3);plain_rail(p);before=state(p)
        target=int(local(2027,3,1,0,0,0,300).timestamp()*1000)
        p.clock.run_for(target-p.evaluate('Date.now()'))
        plain_rail(p)
        assert p.locator('#uxCurrentSession').get_attribute('data-season')=='spring'
        assert p.locator('#uxSeasonalPromoSnow,#uxSeasonalCozyArt,#uxSeasonalGreeting').count()==0
        assert state(p)==before
        for n in (3,1,4,0,2,4,0):
            step(p,n);plain_rail(p);assert state(p)==before
        nav(p,'lab');plain_rail(p);assert p.locator('#uxSeasonalSpringArt').get_attribute('data-running')=='false'
        nav(p,'home');p.wait_for_function("document.querySelector('#uxSeasonalSpringArt img')?.naturalWidth>0")
        p.locator('#uxSeasonalPromo').wait_for(state='visible')
        assert p.locator('#uxCurrentSession').get_attribute('data-season')=='spring'
        assert 'Весенняя обсерватория · 2027'==p.locator('#uxSeasonalPromo .ux-seasonal-season').text_content()
        assert 'Новый сезон'==p.locator('#uxSeasonalPromo .ux-seasonal-title-a').text_content()
        assert p.locator('#uxSeasonalSpringArt video').count()==1
        assert p.evaluate("document.querySelector('#uxSeasonalSpringArt img').naturalWidth===1040&&document.querySelector('#uxSeasonalSpringArt img').naturalHeight===370")
        assert p.locator('#uxSessionStatus').is_hidden() and p.locator('#uxHomeSessionDetails').is_hidden()
        for w,h in [(1920,1080),(1366,768),(1024,768),(390,844)]:
            p.set_viewport_size({'width':w,'height':h});p.clock.run_for(420);hb=hit(p,'#uxCurrentSession')
            assert within(hit(p,'#uxSeasonalPromo'),hb) and within(hit(p,'#uxSeasonalSpringArt'),hb)
            assert p.evaluate("getComputedStyle(document.querySelector('#uxSeasonalSpringArt img')).objectFit==='cover'")
            assert p.evaluate("getComputedStyle(document.querySelector('#uxSeasonalSpringArt')).pointerEvents==='none'")
            shot(p,f'spring-home-{w}x{h}')
            p.locator('#uxThemeToggle').click();shot(p,f'spring-home-light-{w}x{h}');p.locator('#uxThemeToggle').click()
        nav(p,'session')
        for w,h in [(1920,1080),(1366,768),(1024,768),(390,844)]:
            p.set_viewport_size({'width':w,'height':h});step(p,0)
            for n in (3,4,1,2,0):step(p,n);assert state(p)==before
            bounds=p.evaluate('''()=>{const box=e=>{let b=e.getBoundingClientRect();return {x:b.x,y:b.y,width:b.width,height:b.height}};const rail=document.getElementById('uxSessionSteps');return {rail:box(rail),buttons:[...rail.querySelectorAll('button')].map(box),width:innerWidth}}''')
            assert all(within(bb,bounds['rail']) for bb in bounds['buttons']),(w,bounds)
            assert bounds['rail']['x']+bounds['rail']['width']<=w+1,(w,bounds)
            assert p.evaluate("Array.from(document.querySelectorAll('#uxSessionSteps>button')).every(b=>{let r=b.getBoundingClientRect();let e=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return b.contains(e)})")
            plain_rail(p)
            p.evaluate('window.scrollTo(0,0)');shot(p,f'spring-steps-{w}x{h}')
        p.set_viewport_size({'width':1366,'height':768})
        nav(p,'settings');assert not p.locator(removed).count()
        spring_labels=set()
        for l in opts:
            p.evaluate("l=>{const s=document.querySelector('#langSelect');s.value=l;s.dispatchEvent(new Event('change',{bubbles:true}));}",l);p.wait_for_timeout(70)
            assert not p.locator(removed).count(),l
            label=p.locator('#uxSeasonalPromo .ux-seasonal-season').text_content()
            assert label and '2027' in label
            spring_labels.add(label)
        assert len(spring_labels)==8 and sum('English' in x for x in spring_labels)==1,spring_labels
        p.emulate_media(reduced_motion='reduce');nav(p,'session')
        plain_rail(p);assert p.locator('#uxSeasonalSpringArt').get_attribute('data-running')=='false'
        nav(p,'home');assert p.locator('#uxSeasonalSpringArt').get_attribute('data-running')=='false'
        assert p.locator('#uxSeasonalPromo').is_visible()
        p.emulate_media(reduced_motion='no-preference')
        p.wait_for_function("document.querySelector('#uxSeasonalSpringArt')?.dataset.running==='true'")
        p.evaluate("()=>{window.qaSeasonHidden=true;Object.defineProperty(document,'hidden',{configurable:true,get:()=>window.qaSeasonHidden});document.dispatchEvent(new Event('visibilitychange'));}")
        assert p.locator('#uxSeasonalSpringArt').get_attribute('data-running')=='false'
        p.evaluate("()=>{window.qaSeasonHidden=false;document.dispatchEvent(new Event('visibilitychange'));}")
        p.wait_for_function("document.querySelector('#uxSeasonalSpringArt')?.dataset.running==='true'")
        assert state(p)==before
        c.close();outcomes.append('spring-live-march1-home-only-five-steps-four-sizes-eight-locales-motion-science-unchanged')
        c,p=make(local(2027,5,31,23,59,15));nav(p,'session');step(p,2);before=state(p)
        assert p.locator('#uxCurrentSession').get_attribute('data-season')=='spring';plain_rail(p)
        target=int(local(2027,6,1,0,0,0,300).timestamp()*1000)
        p.clock.run_for(target-p.evaluate('Date.now()'))
        assert p.locator('#uxSeasonalStepArt,#uxSeasonalSpringArt,#uxSeasonalSpringPetals').count()==0
        assert p.locator('#uxSeasonalSummerArt').count()==1 and p.locator('#uxCurrentSession').get_attribute('data-season')=='summer'
        assert p.locator('#uxSessionSteps').get_attribute('data-seasonal') is None
        assert p.locator('#uxSessionSteps button').count()==5 and state(p)==before
        for n in range(5):step(p,n);assert state(p)==before
        c.close();outcomes.append('spring-live-june1-summer-decoration-replaces-spring')
        c,p=make(local(2028,3,1),legacy='static')
        assert p.locator('#uxCurrentSession').get_attribute('data-season')=='spring'
        assert '2028' in p.locator('#uxSeasonalPromo').inner_text()
        # A local-clock jump is reconciled on resume, without leaking art
        # across seasonal boundaries or replaying a New Year event.
        p.clock.set_system_time(local(2028,12,15))
        p.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        assert p.locator('#uxCurrentSession').get_attribute('data-season')=='winter'
        assert p.locator('#uxSeasonalSpringArt,#uxSeasonalSpringPetals').count()==0
        assert p.locator('#uxSeasonalCozyArt').count()==1
        plain_rail(p)
        p.clock.set_system_time(local(2029,3,15))
        p.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        assert p.locator('#uxCurrentSession').get_attribute('data-season')=='spring'
        assert p.locator('#uxSeasonalCozyArt,#uxSeasonalPromoSnow,#uxSeasonalGreeting').count()==0
        plain_rail(p)
        c.close();outcomes.append('spring-annual-repeat-clock-switch-winter-spring-cleanup')
        c,p=make(local(2028,2,29,23,59,15));nav(p,'session');step(p,0);before=state(p)
        assert p.locator('#uxCurrentSession').get_attribute('data-season')=='winter'
        leap_rail=rail_signature(p)
        target=int(local(2028,3,1,0,0,0,300).timestamp()*1000);p.clock.run_for(target-p.evaluate('Date.now()'))
        assert p.locator('#uxCurrentSession').get_attribute('data-season')=='spring'
        assert rail_signature(p)==leap_rail and state(p)==before
        # Same exact computed ordinary rail across all calendar periods and four sizes.
        for w,h in [(1920,1080),(1366,768),(1024,768),(390,844)]:
            p.set_viewport_size({'width':w,'height':h});p.clock.run_for(420);step(p,0)
            p.clock.set_system_time(local(2028,9,15));p.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            assert p.locator('#uxCurrentSession').get_attribute('data-season')=='autumn'
            ordinary=rail_signature(p)
            for time,season in [(local(2028,2,29),'winter'),(local(2028,3,1),'spring'),(local(2028,5,31),'spring'),(local(2028,6,1),'summer'),(local(2028,8,31),'summer'),(local(2028,9,1),'autumn'),(local(2028,12,1),'winter')]:
                p.clock.set_system_time(time);p.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
                assert p.locator('#uxCurrentSession').get_attribute('data-season')==season
                settled=rail_signature(p)
                assert settled==ordinary,(w,season,settled,ordinary)
                for n in (3,1,4,0,2,0):step(p,n);plain_rail(p);assert state(p)==before
        c.close();outcomes.append('leap-feb29-march1-and-ordinary-rail-identical-all-calendar-periods-four-sizes')
        # Real local CSV import path, synthetic fixture strictly for testing.
        # Do not publish or screenshot these fixture scientific observations.
        from capture_a9_guide_screens import csv_fixture, close_warnings
        c,p=make(local(2027,2,28,23,59,15),True)
        nav(p,'session');step(p,0)
        p.locator('#btnModeExportAavso').click()
        p.locator('#starid').fill('W UMa')
        if p.locator('#obscode').is_visible():p.locator('#obscode').fill('DEMO')
        step(p,1)
        p.locator('#csvFile').set_input_files({'name':'test_only_frame.csv','mimeType':'text/csv','buffer':csv_fixture(1).encode()})
        p.wait_for_function("window.getAstroLabScientificDatasetState()?.csvReview?.measured===1")
        p.clock.run_for(700);close_warnings(p)
        step(p,2);close_warnings(p)
        def loaded_snapshot(p):
            return p.evaluate("()=>({state:window.getAstroLabScientificDatasetState(),csv:window._exposedCurrentCsvText,points:window.parseCurrentCsvPoints(),convertDisabled:document.getElementById('btnConvert').disabled})")
        loaded=loaded_snapshot(p)
        assert loaded['csv'] and loaded['points'] and loaded['state']['csvReview']['measured']==1
        assert loaded['convertDisabled']
        target=int(local(2027,3,1,0,0,0,300).timestamp()*1000)
        p.clock.run_for(target-p.evaluate('Date.now()'))
        assert p.locator('#uxCurrentSession').get_attribute('data-season')=='spring';plain_rail(p)
        assert loaded_snapshot(p)==loaded
        for n in (4,1,3,2,0,2):
            close_warnings(p);step(p,n);assert loaded_snapshot(p)==loaded
        nav(p,'home');assert p.locator('#uxHomeSessionDetails').is_visible()
        assert loaded_snapshot(p)==loaded
        nav(p,'session');step(p,2)
        assert loaded_snapshot(p)==loaded
        c.close();outcomes.append('spring-local-csv-import-nonempty-quality-points-export-gate-unchanged')
        # Four-season art playback and real local assets. Keep the approved panel
        # geometry, actual text DOM, all 8 locales and arbitrary wizard routes.
        season_ids={"winter":"uxSeasonalCozyArt","spring":"uxSeasonalSpringArt","summer":"uxSeasonalSummerArt","autumn":"uxSeasonalAutumnArt"}
        c,p=make(local(2028,2,29),True,legacy='off');baseline_state=state(p);verify_original_brand_and_photo(p)
        measurements={}
        for date,season in [(local(2028,2,29),'winter'),(local(2028,3,1),'spring'),(local(2028,6,1),'summer'),(local(2028,9,1),'autumn')]:
            p.clock.set_system_time(date);p.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            sid=season_ids[season];sel='#'+sid;scene=p.locator(sel);video=p.locator(sel+' video');poster=p.locator(sel+' img')
            assert p.locator('#uxCurrentSession').get_attribute('data-season')==season
            assert p.locator('#uxCurrentSession > .ux-seasonal-scene').count()==1
            assert scene.get_attribute('aria-hidden')=='true' and scene.get_attribute('inert')==''
            p.wait_for_function("(id)=>document.querySelector('#'+id+' img')?.naturalWidth===1040&&document.querySelector('#'+id+' img')?.naturalHeight===370",arg=sid)
            assert_r8_poster(p,season)
            assert video.get_attribute('src') is None  # reduced motion never loads a new clip
            assert scene.get_attribute('data-running')=='false'
            assert p.evaluate("(id)=>{const a=document.getElementById(id);return getComputedStyle(a).pointerEvents==='none'&&a.querySelector('video').muted&&a.querySelector('video').loop&&a.querySelector('video').playsInline}",sid)
            labels4=set()
            for l in opts:
                p.evaluate("l=>{const s=document.querySelector('#langSelect');s.value=l;s.dispatchEvent(new Event('change',{bubbles:true}));}",l);p.wait_for_timeout(70)
                labels4.add(p.locator('#uxSeasonalPromo .ux-seasonal-season').text_content())
                assert state(p)==baseline_state
            assert len(labels4)==8 and sum('English' in x for x in labels4)==1
            p.evaluate("()=>{const s=document.querySelector('#langSelect');s.value='ru';s.dispatchEvent(new Event('change',{bubbles:true}));}")
            for w,h in [(1920,1080),(1366,768),(1024,768),(390,844)]:
                p.set_viewport_size({'width':w,'height':h});p.clock.run_for(420);hb=hit(p,'#uxCurrentSession')
                assert within(hit(p,sel),hb) and within(hit(p,'#uxSeasonalPromo'),hb)
                assert p.evaluate("(id)=>getComputedStyle(document.getElementById(id).querySelector('video')).objectFit==='cover'",sid)
                measurements[(season,w)]=(hb['width'],hb['height'])
                shot(p,f'r8-{season}-static-{w}x{h}')
                p.locator('#uxThemeToggle').click();shot(p,f'r8-{season}-static-light-{w}x{h}');p.locator('#uxThemeToggle').click()
            p.set_viewport_size({'width':1366,'height':768});p.emulate_media(reduced_motion='no-preference');
            def wait_playing():
                p.wait_for_function("(id)=>{const e=document.getElementById(id),v=e?.querySelector('video');return e?.dataset.running==='true'&&e?.dataset.playing==='true'&&v?.readyState>=2&&!v.paused&&v.videoWidth===1040&&v.videoHeight===370}",arg=sid,polling=50,timeout=14000)
            wait_playing()
            assert video.get_attribute('src') in ('assets/seasonal_scene_'+season+'_r8.mp4','assets/seasonal_scene_'+season+'_r8.webm')
            assert video.evaluate('(v)=>v.currentSrc')==p.evaluate('r=>new URL(r,document.baseURI).href',video.get_attribute('src'))
            t=video.evaluate('(v)=>v.currentTime')
            # Media progresses on the browser wall clock, not the mocked date.
            p.wait_for_function("([id,t])=>{const v=document.getElementById(id)?.querySelector('video');return v&&!v.paused&&v.currentTime!==t}",arg=[sid,t],polling=50,timeout=5000)
            assert video.evaluate('(v)=>v.currentTime')!=t,'media not advancing'
            shot(p,f'r8-{season}-playing')
            for route in ['session','lab','settings','home','radar','home']:
                nav(p,route);plain_rail(p);assert state(p)==baseline_state
                # Entering Home mounts visibility synchronously, but an
                # IntersectionObserver notification and playing event are async.
                # Require the actual clip to resume; off-Home pause stays immediate.
                if route=='home':wait_playing()
                assert scene.get_attribute('data-running')==str(route=='home').lower()
                if route!='home':assert video.evaluate('(v)=>v.paused');assert_season_off_home(p)
                if route=='session':
                    for n in (3,1,4,0,2,4,0):step(p,n);assert state(p)==baseline_state;plain_rail(p)
            p.evaluate("()=>{window.qaSeasonHidden=true;Object.defineProperty(document,'hidden',{configurable:true,get:()=>window.qaSeasonHidden});document.dispatchEvent(new Event('visibilitychange'));}")
            assert video.evaluate('(v)=>v.paused') and scene.get_attribute('data-running')=='false'
            p.evaluate("()=>{window.qaSeasonHidden=false;document.dispatchEvent(new Event('visibilitychange'));}")
            wait_playing()
            p.emulate_media(reduced_motion='reduce');p.wait_for_function("(id)=>document.getElementById(id)?.dataset.running==='false'",arg=sid);assert video.evaluate('(v)=>v.paused')
        # Equal approved desktop Home heights and widths across all four palettes;
        # narrow displays retain existing intrinsic text flow (no hard clipping).
        for w in (1920,1366,1024):
            original=measurements[('winter',w)]
            for season in season_ids:
                assert all(abs(a-b)<=1 for a,b in zip(original,measurements[(season,w)])),(season,w,measurements)
        p.clock.set_system_time(local(2028,8,31,23,59,15));p.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        old_video=p.locator('#uxSeasonalSummerArt video').element_handle();nav(p,'session');step(p,3)
        target=int(local(2028,9,1,0,0,0,300).timestamp()*1000);p.clock.run_for(target-p.evaluate('Date.now()'))
        assert p.locator('#uxSeasonalAutumnArt').count()==1 and p.locator('#uxSeasonalSummerArt').count()==0
        assert old_video.evaluate('(v)=>v.paused&&!v.hasAttribute("src")');assert state(p)==baseline_state;plain_rail(p)
        nav(p,'home');p.reload(wait_until='domcontentloaded');dismiss_intro(p);p.wait_for_function("document.querySelector('#uxCurrentSession')?.dataset.season==='autumn'")
        assert p.locator('#uxCurrentSession > .ux-seasonal-scene').count()==1;plain_rail(p);c.close()
        outcomes.append('r8-four-seasons-actual-media-and-poster-all-locales-responsive-themes-routes-visibility-reopen')
        assert not errors,errors;b.close()
    print(json.dumps({'result':'PASS','cases':outcomes,'locales':len(labels),'screenshots':sorted(str(x.name) for x in shots.glob('*.png')) if shots else [],'errors':errors},ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--site',type=Path,default=ROOT/'Source_and_Build/pwa_mobile_and_electron');p.add_argument('--screenshots',type=Path);a=p.parse_args();
 if a.screenshots:a.screenshots.mkdir(parents=True,exist_ok=True)
 run(a.site,a.screenshots)
