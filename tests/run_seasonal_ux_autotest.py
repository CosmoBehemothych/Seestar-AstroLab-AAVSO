"""Actual app UX with Playwright's injected local clock. No live catalogues, files,
photometry or uploads; seasonal UI must not mutate the existing scientific state."""
import argparse, datetime as dt, json, os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
TZ='Europe/Moscow'; Z=dt.timezone(dt.timedelta(hours=3))  # Fixed Moscow offset for these 2026/2027 fixtures, no Windows tzdata dependency
ROOT=Path(__file__).resolve().parents[1]
SEASONAL_MODE='astrolab_seasonal_mode_v1'; YEAR='astrolab_seasonal_newyear_year_v1'

def local(y,m,d,h=12,mi=0,s=0,ms=0):return dt.datetime(y,m,d,h,mi,s,ms*1000,tzinfo=Z)
def run(site,shots):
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
            p.set_viewport_size({'width':w,'height':h});hb=hit(p,'#uxCurrentSession');art=hit(p,'#uxSeasonalCozyArt')
            assert within(hit(p,'#uxSeasonalPromo'),hb) and within(art,hb),(w,hb,art)
            assert art['width']>=hb['width']*.60 if w>700 else art['width']>=hb['width']*.98
            assert p.locator('#uxSeasonalPromoSnow').get_attribute('aria-hidden')=='true'
            assert p.evaluate("getComputedStyle(document.querySelector('#uxSeasonalCozyArt img')).objectFit==='cover'&&document.querySelector('#uxSeasonalCozyArt svg').getAttribute('preserveAspectRatio')==='xMaxYMid slice'")
            assert p.locator('#uxSessionStatus').is_hidden() and p.locator('#uxReviewSession').is_hidden()
            shot(p,f'seasonal-home-{w}x{h}')
            p.locator('#uxThemeToggle').click();shot(p,f'seasonal-home-light-{w}x{h}');p.locator('#uxThemeToggle').click()
        p.set_viewport_size({'width':1366,'height':768})
        assert p.locator('#uxSeasonalPromoSnow .ux-seasonal-promoflake').count()==32
        assert p.evaluate("getComputedStyle(document.querySelector('#uxSeasonalPromoSnow')).pointerEvents==='none'")
        nav(p,'session');assert p.locator('#uxSeasonalStepArt').count()==1;p.evaluate("document.getElementById('uxSeasonalStepArt').dataset.qaIdentity='one-layer'")
        for n in range(5):
            step(p,n);assert p.locator('#uxSeasonalStepArt').get_attribute('data-qa-identity')=='one-layer';assert p.locator('#uxSessionSteps button').count()==5
            assert all(p.locator('#uxStep-'+str(i)).is_visible() for i in range(5))
            assert p.evaluate("Array.from(document.querySelectorAll('#uxSessionSteps > button')).every(b=>getComputedStyle(b).backgroundColor.startsWith('rgb(')&&getComputedStyle(b).zIndex==='1')")
            assert state(p)==before,(n,state(p),before)
        for w,h in [(1920,1080),(1366,768),(1024,768),(390,844)]:
            p.set_viewport_size({'width':w,'height':h});step(p,0);p.clock.run_for(420)
            bounds=p.evaluate('''()=>{const box=e=>{let b=e.getBoundingClientRect();return {x:b.x,y:b.y,width:b.width,height:b.height}};const rail=document.getElementById('uxSessionSteps');return {rail:box(rail),buttons:[...rail.querySelectorAll('button')].map(box),ground:box(rail.querySelector('.ux-seasonal-step-ground')),width:innerWidth}}''')
            p.evaluate('window.scrollTo(0,0)');shot(p,f'seasonal-steps-{w}x{h}');assert all(within(bb,bounds['rail']) for bb in bounds['buttons']),(w,bounds);assert bounds['rail']['x']+bounds['rail']['width']<=w+1,(w,bounds)
            ground=bounds['ground'];assert ground['height']<=10.5 and all(bb['y']+bb['height']<=ground['y']+1 for bb in bounds['buttons']),(w,ground,bounds)
            assert p.locator('#uxSeasonalStepArt .ux-seasonal-stepflake').count()==42
            assert p.evaluate("getComputedStyle(document.querySelector('#uxSeasonalStepArt')).pointerEvents==='none'")
        outcomes.append('home-seasonal-art-and-five-steps-responsive-science-unchanged')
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
        assert p.locator('#uxSeasonalPromoSnow').get_attribute('data-running')=='true';assert state(p)==before
        p.reload(wait_until='domcontentloaded');dismiss_intro(p);p.wait_for_function("document.querySelector('#uxSeasonalCozyArt')?.dataset.running==='true'")
        assert p.locator('#uxSeasonalPromo').is_visible();nav(p,'settings');assert not p.locator(removed).count()
        # Only the OS reduced-motion preference can pause decoration, including later changes.
        p.emulate_media(reduced_motion='reduce');nav(p,'home');p.wait_for_function("document.querySelector('#uxSeasonalCozyArt')?.dataset.running==='false'");assert p.locator('#uxSeasonalPromo').is_visible()
        nav(p,'session');assert p.locator('#uxSeasonalStepArt').get_attribute('data-running')=='false';nav(p,'lab');assert p.locator('#uxSeasonalStepArt').get_attribute('data-running')=='false'
        p.emulate_media(reduced_motion='no-preference');nav(p,'session');p.wait_for_function("document.querySelector('#uxSeasonalStepArt')?.dataset.running==='true'");nav(p,'lab');assert p.locator('#uxSeasonalStepArt').get_attribute('data-running')=='false'
        assert state(p)==before;c.close();outcomes.append('eight-locales-no-settings-legacy-off-static-ignored-reload-system-motion-and-inactive-route')
        c,p=make(local(2027,1,16));assert p.locator('#uxSeasonalPromo').count()==0;nav(p,'session');assert p.locator('#uxSeasonalStepArt').count()==0;c.close();outcomes.append('jan16-removes-decoration')
        c,p=make(local(2027,1,1,0,0,10));assert p.locator('#uxSeasonalGreeting').count()==0;c.close();outcomes.append('late-new-year-launch-no-catchup')
        def cross(p,year=2027):
            target=int(local(year,1,1,0,0,0,250).timestamp()*1000);t=p.evaluate('Date.now()');assert t<target,(t,target);p.clock.run_for(target-t)
        c,p=make(local(2026,12,31,23,59,15));nav(p,'session');step(p,3);before=state(p);cross(p);p.locator('#uxSeasonalGreeting').wait_for(state='visible');assert '2027' in p.locator('#uxSeasonalGreeting').inner_text();assert p.locator('#uxSeasonalGreeting').get_attribute('data-motion')=='play';assert p.locator('#uxSeasonalGreetingSnow .ux-seasonal-greetingflake').count()==26;assert p.evaluate("getComputedStyle(document.querySelector('#uxSeasonalGreetingSnow .ux-seasonal-greetingflake')).animationPlayState==='running'");p.evaluate("document.getElementById('uxSeasonalGreeting').dataset.qaIdentity='one-greeting'")
        assert p.locator('#uxSeasonalGreeting').locator('xpath=..').get_attribute('id')=='uxSessionWorkspace'
        assert p.evaluate(f"window.safeGetStorage('{YEAR}',null)")=='2027';assert p.locator('#uxSeasonalGreeting [role=dialog],#uxSeasonalGreeting audio').count()==0
        for n in (0,1,2,3,4):
            step(p,n);assert p.locator('#uxSeasonalGreeting').is_visible();assert p.locator('#uxSeasonalGreeting').get_attribute('data-qa-identity')=='one-greeting';assert p.locator('#uxSeasonalGreeting').count()==1;assert state(p)==before
        for w,h in [(1920,1080),(1366,768),(1024,768)]:
            p.set_viewport_size({'width':w,'height':h});step(p,0);p.clock.run_for(420)
            bounds=p.evaluate('''()=>{const box=e=>{let b=e.getBoundingClientRect();return {x:b.x,y:b.y,width:b.width,height:b.height}};return {greeting:box(document.getElementById('uxSeasonalGreeting')),dismiss:box(document.getElementById('uxSeasonalDismiss')),rail:box(document.getElementById('uxSessionSteps'))}}''')
            p.evaluate('window.scrollTo(0,0)');shot(p,f'newyear-steps-{w}x{h}');gb=bounds['greeting'];assert within(bounds['dismiss'],gb),(w,bounds);assert gb['x']+gb['width']<=w+1 and abs(gb['width']-bounds['rail']['width'])<=3,(w,bounds)
        nav(p,'home');assert p.locator('#uxSeasonalGreeting').get_attribute('data-qa-identity')=='one-greeting';assert p.locator('#uxSeasonalGreeting').get_attribute('data-motion')=='static';shot(p,'newyear-home');p.locator('#uxSeasonalDismiss').click();assert p.locator('#uxSeasonalGreeting').count()==0;nav(p,'session');assert p.locator('#uxSeasonalGreeting').count()==0;p.reload(wait_until='domcontentloaded');assert p.locator('#uxSeasonalGreeting').count()==0;c.close();outcomes.append('live-midnight-every-step-single-notification-dismiss-persisted')
        c,p=make(local(2026,12,31,23,59,15),True);cross(p);p.locator('#uxSeasonalGreeting').wait_for(state='visible');assert p.locator('#uxSeasonalGreeting').get_attribute('data-motion')=='static';assert p.evaluate("getComputedStyle(document.querySelector('#uxSeasonalGreetingSnow .ux-seasonal-greetingflake')).animationName==='none'");assert p.locator('#uxSeasonalGreeting').locator('xpath=..').get_attribute('id')=='uxRoute-home';shot(p,'newyear-home-static');c.close();outcomes.append('midnight-home-reduced-motion-static')
        c,p=make(local(2026,12,31,23,59,15));nav(p,'session');step(p,2)
        p.evaluate("()=>{window.qaSeasonHidden=true;Object.defineProperty(document,'hidden',{configurable:true,get:()=>window.qaSeasonHidden});document.dispatchEvent(new Event('visibilitychange'));}")
        assert p.locator('#uxSeasonalStepArt').get_attribute('data-running')=='false';cross(p)
        assert p.locator('#uxSeasonalGreeting').count()==1 and p.locator('#uxSeasonalGreeting').get_attribute('data-motion')=='static'
        p.evaluate("()=>{window.qaSeasonHidden=false;document.dispatchEvent(new Event('visibilitychange'));}")
        assert p.locator('#uxSeasonalGreeting').is_visible() and p.locator('#uxSeasonalGreeting').get_attribute('data-motion')=='static';assert p.evaluate(f"window.safeGetStorage('{YEAR}',null)")=='2027';c.close();outcomes.append('continuous-minimized-clock-observation-static-no-delayed-animation')
        c,p=make(local(2026,12,31,23,59,40));p.clock.fast_forward(90000);assert p.locator('#uxSeasonalGreeting').count()==0;c.close();outcomes.append('sleep-skip-catchup')
        c,p=make(local(2026,12,31,23,59,20));p.clock.set_system_time(local(2027,1,1,0,0,0,100));p.clock.run_for(60000);assert p.locator('#uxSeasonalGreeting').count()==0;c.close();outcomes.append('clock-jump-skip-catchup')
        c,p=make(local(2027,11,30,23,59,15),legacy='off');assert p.locator('#uxSeasonalPromo').count()==0
        target=int(local(2027,12,1,0,0,0,300).timestamp()*1000);p.clock.run_for(target-p.evaluate('Date.now()'));p.locator('#uxSeasonalPromo').wait_for(state='visible');assert '2027–2028' in p.locator('#uxSeasonalPromo').inner_text();assert p.locator('#uxSeasonalStepArt').count()==1;c.close();outcomes.append('future-dec1-automatically-starts-with-legacy-off')
        c,p=make(local(2027,12,31,23,59,15),legacy='static',last_year=2027);cross(p,2028);p.locator('#uxSeasonalGreeting').wait_for(state='visible');assert '2028' in p.locator('#uxSeasonalGreeting').inner_text();assert p.locator('#uxSeasonalGreeting').get_attribute('data-motion')=='play';assert p.evaluate(f"window.safeGetStorage('{YEAR}',null)")=='2028';p.locator('#uxSeasonalDismiss').click();assert p.locator('#uxSeasonalGreeting').count()==0;c.close();outcomes.append('future-new-year-is-automatic-and-new-year-dismissal-remains')
        c,p=make(local(2028,1,15,23,59,15),legacy='off');assert p.locator('#uxSeasonalPromo').is_visible();target=int(local(2028,1,16,0,0,0,300).timestamp()*1000);p.clock.run_for(target-p.evaluate('Date.now()'));assert p.locator('#uxSeasonalPromo').count()==0 and p.locator('#uxSeasonalStepArt').count()==0;c.close();outcomes.append('future-jan16-removes-decoration-live')
        assert not errors,errors;b.close()
    print(json.dumps({'result':'PASS','cases':outcomes,'locales':len(labels),'screenshots':sorted(str(x.name) for x in shots.glob('*.png')) if shots else [],'errors':errors},ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--site',type=Path,default=ROOT/'Source_and_Build/pwa_mobile_and_electron');p.add_argument('--screenshots',type=Path);a=p.parse_args();
 if a.screenshots:a.screenshots.mkdir(parents=True,exist_ok=True)
 run(a.site,a.screenshots)
