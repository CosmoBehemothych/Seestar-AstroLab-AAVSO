#!/usr/bin/env python3
"""Actual FITS fullscreen viewer graph resize; delayed/mocked catalogue only,
deterministic frames, no AAVSO upload or scientific computation changes."""
import argparse, os
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--screenshots",type=Path);args=parser.parse_args()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv("ASTROLAB_CHROMIUM_EXECUTABLE") or None,args=["--no-sandbox","--disable-dev-shm-usage"])
        context=browser.new_context(viewport={"width":1920,"height":1080},reduced_motion="reduce")
        context.route("https://**/*",lambda route:route.abort())
        context.route("http://**/*",lambda route:route.abort())
        page=context.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto((ROOT/"Source_and_Build/pwa_mobile_and_electron/index.html").as_uri()+"?lang=ru",wait_until="domcontentloaded")
        page.wait_for_function("!!window.AstroLabUXShell")
        if page.locator("#btnCloseSplash").is_visible():page.locator("#btnCloseSplash").click()
        if page.locator("#uxgTourSkip").is_visible():page.locator("#uxgTourSkip").click()
        assert page.locator("#uxNav-fits").is_visible()
        page.locator("#uxNav-fits").click()
        page.wait_for_function("window.AstroLabUXShell.currentRoute==='fits'")
        assert page.locator("#uxFitsActivate").count()==0
        assert page.locator("#btnModeProFits").get_attribute("aria-selected")=="true"
        page.evaluate("""() => {
          const A=window.AstroLabProFits;
          const $=id=>document.getElementById(id);
          const preview=document.createElement('canvas');preview.width=400;preview.height=600;
          const ctx=preview.getContext('2d');ctx.fillStyle='#111';ctx.fillRect(0,0,400,600);ctx.fillStyle='#ddd';
          for(const [x,y] of [[.2,.3],[.6,.7],[.7,.2],[.33,.6]]){ctx.beginPath();ctx.arc(x*400,y*600,3,0,Math.PI*2);ctx.fill();}
          const frames=Array.from({length:5},(_,i)=>({index:i,filename:'f'+i+'.fit',jd_mid:2461360.493+i*.01,mag:7.8+i*.1,merr:.02,filter:'TG',preview_jpeg:preview.toDataURL(),registration_reference:'f0.fit',frame_shape:[600,400],r_ap_px:4,peak_adu:3000,rejected:false,overlay_stars:[],
            detected_stars:[{nx:.2,ny:.3},{nx:.6,ny:.7},{nx:.7,ny:.2},{nx:.33,ny:.6}], registration:{matrix:[1,0,0,1,0,0]}}));
          frames[3].rejected=true;frames[3].mag=null;
          const header='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Source,JD Mid,Band,MTYPE,TRANS,Export Eligible';
          const rows=frames.filter(f=>!f.rejected).map(f=>['W UMa','Non-reference star','145.939','55.953','3','/',f.mag.toFixed(6),'0.02','100','100','20s','2026.11.15 23:50:00',f.jd_mid-.000115741,'','2026.11.15 23:50:20',f.jd_mid+.000115741,'','true','20','FITS_RELATIVE',f.jd_mid.toFixed(6),'TG','STD','NO','NO'].join(','));
          const csv=header+'\\n'+rows.join('\\n')+'\\n';
          const other=[...[[2461360.56,7.9],[2461360.493,7.8]].map(([jd,mag])=>({jd,mag,merr:.02,band:'V',mtype:'STD',time_scale:'JD_UTC',source:'AAVSO_AID_DELIM',obscode:'FIXTURE'}))];
          window.pywebview={api:{backend_fetch_aavso_light_curve:async()=>({ok:true,hasAavsoData:true,otherObserversPoints:other,userAavsoPoints:[],networkStatus:'ok'})}};
          $('starid').value='W UMa';
          Object.assign(window.STATE,{catalogStarName:'W UMa',catalogRa:145.939,catalogDec:55.953,simbadCatalogLoaded:true});
          const res={ok:true,meta:{object:'W UMa'},frames_read:5,frames_measured:4,exportable_count:0,aavso_eligible:false,rejection_summary:{},frames,csv_text:csv,bin_minutes:0};
          window.testFitsResult=res;A.renderResult(res);
          window._STATE_CURVES.aavsoLoadedForStar='';
        }""")
        page.evaluate("window.renderAavsoAndContributionWidget('W UMa',true)")
        page.wait_for_function("window._lastAavsoWidgetScreenPts?.some(p=>p.fitsFrameLink)")
        assert page.locator("#fitsMiniAllBandsNote").is_visible()
        assert page.evaluate("window._lastAavsoWidgetScreenPts.filter(p=>p.fitsFrameLink).length")==4
        # Choose a full-chart filter, then close; the floating widget must not alter it.
        page.locator("#btnLabCtaPillMiniChart").click()
        page.wait_for_function("window._lastFullPageScreenPts?.some(p=>p.fitsFrameLink)")
        page.locator("#fpBandFilterSelect").select_option("ALL")
        page.locator("#btnCloseFullPageLc").click()
        page.locator("#btnProFullscreenViewer").click()
        widget=page.locator("#fitsFrameChartWidget");canvas=page.locator("#fitsFrameWidgetCanvas")
        page.wait_for_function("document.getElementById('fitsFrameWidgetGrow')&&!document.getElementById('fitsFrameWidgetGrow').disabled")
        assert widget.is_visible() and canvas.is_visible()
        def width():return widget.bounding_box()["width"]
        def size():return widget.bounding_box()
        def settle():page.wait_for_timeout(250)
        def wait_width(previous,direction):
            try:page.wait_for_function("a=>{const e=document.getElementById('fitsFrameChartWidget');return (e.getBoundingClientRect().width-a[0])*a[1]>20}",arg=[previous,direction],timeout=5000)
            except Exception:
                print("WIDGET_WIDTH_DIAG",previous,direction,widget.evaluate("e=>({rect:e.getBoundingClientRect().toJSON(),style:e.style.cssText,computed:getComputedStyle(e).width,buttons:[...e.querySelectorAll('button')].map(b=>[b.id,b.disabled])})"))
                raise
        def assert_inside():
            # ResizeObserver and requestAnimationFrame update the widget after
            # layout. Wait for the original geometric requirement, not an
            # arbitrary 250 ms on a heavily loaded test runner.
            try:page.wait_for_function("""()=>{const e=document.getElementById('fitsFrameChartWidget'),r=e.getBoundingClientRect(),s=e.parentElement.getBoundingClientRect();return Math.min(r.left-s.left,r.top-s.top,s.right-r.right,s.bottom-r.bottom)>=-2}""",timeout=5000)
            except Exception:
                print('WIDGET_BOUNDS_DIAG',widget.evaluate("""e=>({rect:e.getBoundingClientRect().toJSON(),stage:e.parentElement.getBoundingClientRect().toJSON(),offset:[e.offsetLeft,e.offsetTop,e.offsetWidth,e.offsetHeight],css:e.style.cssText,canvas:[e.querySelector('canvas').width,e.querySelector('canvas').height]})"""))
                raise
            result=widget.evaluate("""e=>{const r=e.getBoundingClientRect(),s=e.parentElement.getBoundingClientRect();return {left:r.left-s.left,top:r.top-s.top,right:s.right-r.right,bottom:s.bottom-r.bottom}}""")
            assert min(result.values())>=-2,result
        def snapshot():
            return page.evaluate("""()=>JSON.stringify({pts:window._lastAavsoWidgetScreenPts,zoom:window._CHART_ZOOM_STATE,band:document.getElementById('fpBandFilterSelect').value,curve:window._STATE_CURVES.aavsoOtherPoints})""")
        def ratio():
            return canvas.evaluate("e=>{const r=e.getBoundingClientRect();return [r.width/r.height,e.width/e.height]}")
        def shot(name):
            if args.screenshots:args.screenshots.mkdir(parents=True,exist_ok=True);page.screenshot(path=str(args.screenshots/name),animations="disabled")
        initial_box=size();initial=initial_box["width"];assert 240<=initial<=522,initial
        before=snapshot()
        assert_inside();shot("widget-original-1920.png")
        grow=page.locator("#fitsFrameWidgetGrow");shrink=page.locator("#fitsFrameWidgetShrink");reset=page.locator("#fitsFrameWidgetResetSize");grip=page.locator("#fitsFrameWidgetResizeGrip")
        assert grow.get_attribute("aria-label") and shrink.get_attribute("aria-label") and reset.get_attribute("aria-label") and grip.get_attribute("aria-label")
        for _ in range(3):
            previous=width();grow.click();wait_width(previous,1);settle()
        enlarged=size();assert enlarged["width"]>=initial*1.35,enlarged
        assert enlarged["height"]>initial_box["height"]+15
        assert_inside();assert abs(ratio()[0]-ratio()[1])<.05,ratio()
        assert snapshot()==before,"Resize changed graph data, zoom or filter"
        page.locator("#chkFitsFrameWidgetOpaque").check();page.wait_for_function("getComputedStyle(document.getElementById('fitsFrameChartWidget')).opacity==='1'")
        shot("widget-enlarged-1920.png")
        pre_shrink=width();shrink.click();wait_width(pre_shrink,-1);settle();assert width()<enlarged["width"]-20,(width(),enlarged)
        assert page.locator("#chkFitsFrameWidgetOpaque").is_checked()
        reset.click();page.wait_for_function("w=>Math.abs(document.getElementById('fitsFrameChartWidget').getBoundingClientRect().width-w)<=2",arg=initial,timeout=5000);assert abs(width()-initial)<=2,(width(),initial)
        # Drag the original title bar to make room for corner enlargement.
        old=size();handle=page.locator("#fitsFrameWidgetDrag").bounding_box()
        page.mouse.move(handle["x"]+8,handle["y"]+8);page.mouse.down();page.mouse.move(handle["x"]-350,handle["y"]-200,steps=10);page.mouse.up()
        moved=size();assert moved["x"]<old["x"]-100 and moved["y"]<old["y"]-80,(moved,old)
        box=grip.bounding_box();page.mouse.move(box["x"]+box["width"]/2,box["y"]+box["height"]/2);page.mouse.down();page.mouse.move(box["x"]+100,box["y"]+50,steps=8);page.mouse.up();settle()
        assert width()>initial+40,(width(),initial);assert_inside()
        corner_width=width();grip.focus();grip.press("ArrowLeft");wait_width(corner_width,-1);settle()
        keyboard_smaller=width();grip.press("ArrowRight");wait_width(keyboard_smaller,1);settle()
        # Size steps are relative; only the reset control restores an exact prior/default size.
        # The linked FITS frame remains accurate after the canvas changes size.
        xy=page.evaluate("""()=>{const c=document.getElementById('fitsFrameWidgetCanvas'),p=window._lastAavsoWidgetScreenPts.find(p=>p.fitsFrameLink&&p.jd===2461360.533),r=c.getBoundingClientRect(),dpr=Math.max(2,window.devicePixelRatio||2);return [p.x*r.width/(c.width/dpr),p.y*r.height/(c.height/dpr)]}""")
        canvas.click(position={"x":xy[0],"y":xy[1]})
        assert page.evaluate("window.AstroLabProFits._getState().frameIdx")==4
        assert snapshot()==before
        # Reach the large bound; size/position stay contained even after viewport changes.
        for _ in range(12):
            if grow.is_disabled():break
            previous=width()
            try:grow.click(timeout=1500)
            except Exception:
                # The last scheduled layout may disable at the bound while
                # Playwright waits for a stable, enabled click target.
                if grow.is_disabled():break
                raise
            page.wait_for_function("w=>document.getElementById('fitsFrameWidgetGrow').disabled||document.getElementById('fitsFrameChartWidget').getBoundingClientRect().width>w+2",arg=previous,timeout=5000)
            settle()
        assert grow.is_disabled();assert_inside();wide=width()
        page.set_viewport_size({"width":1366,"height":768});settle();assert_inside();assert width()<wide;shot("widget-fit-1366.png")
        page.set_viewport_size({"width":900,"height":660});settle();assert_inside();assert widget.bounding_box()["width"]<=900
        page.set_viewport_size({"width":1920,"height":1080});settle();page.wait_for_function("document.getElementById('fitsFrameChartWidget').getBoundingClientRect().width>850",timeout=5000);assert_inside();assert width()>850
        reset.click();page.wait_for_function("w=>Math.abs(document.getElementById('fitsFrameChartWidget').getBoundingClientRect().width-w)<=2",arg=initial,timeout=5000);assert_inside()
        # Preserve configured widget size/opacity while closing/reopening viewer.
        previous=width();grow.click();wait_width(previous,1);settle();saved=width()
        page.locator("#btnCloseProLightbox").click();page.locator("#btnProFullscreenViewer").click()
        page.wait_for_function("w=>Math.abs(document.getElementById('fitsFrameChartWidget').getBoundingClientRect().width-w)<=2",arg=saved,timeout=5000)
        assert page.locator("#chkFitsFrameWidgetOpaque").is_checked()
        # Clear via the actual session action. The prior plot/link must not survive.
        old_key=page.evaluate("window._lastAavsoWidgetScreenPts.find(p=>p.fitsFrameLink).fitsFrameLink")
        page.locator("#btnCloseProLightbox").click();page.locator("#uxNav-session").click();page.locator("#uxStep-4").click()
        page.locator("#btnClearAll").click()
        page.wait_for_function("!window.AstroLabFrameLink.resolve("+repr(old_key)+")")
        assert not page.evaluate("window.AstroLabFrameLink.resolve("+repr(old_key)+")")
        assert not errors,errors
        print("FITS_WIDGET_METRICS",{"initialPx":initial_box,"enlargedPx":enlarged,"maxWidthPx":wide,"reopenedWidthPx":saved})
        print("FITS_WIDGET_RESIZE_PASS: three desktop sizes, grow/shrink/reset, corner+keyboard, drag, exact frame link, unchanged data/zoom/filter, bounds, reopen/settings")
        context.close();browser.close()
if __name__=="__main__":main()
