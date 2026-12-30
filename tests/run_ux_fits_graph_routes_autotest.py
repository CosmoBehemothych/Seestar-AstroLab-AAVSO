"""Route-aware independent repeat of original exact fixture with real redesigned index: exact FITS-to-chart navigation, toolbar and mini graph, no science/filter changes."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step
from ux_secondary_navigation import show_settings_control
install_navigation()

ROOT=Path(__file__).resolve().parents[1]
def main():
    with sync_playwright() as pw:
        exe=os.getenv("ASTROLAB_CHROMIUM_EXECUTABLE") or None
        browser=pw.chromium.launch(executable_path=exe,args=["--no-sandbox","--disable-dev-shm-usage"])
        context=browser.new_context(viewport={"width":1600,"height":1000})
        context.route("https://**/*",lambda route:route.abort())
        context.route("http://**/*",lambda route:route.abort())
        page=context.new_page()
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto((ROOT/"Source_and_Build/pwa_mobile_and_electron/index.html").as_uri(),wait_until="domcontentloaded")
        page.wait_for_function("!!window.AstroLabUXShell")
        if page.locator("#btnCloseSplash").is_visible():page.locator("#btnCloseSplash").click()
        if page.locator("#uxgTourSkip").is_visible():page.locator("#uxgTourSkip").click()
        assert page.locator('#uxNav-fits').is_visible()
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
        def frame():
            return page.evaluate("window.AstroLabProFits._getState().frameIdx")
        def set_frame(i):
            page.locator("#proFitsFrameSlider").fill(str(i))
        def plot_click(canvas_id,screen_expression):
            xy=page.evaluate(f"""() => {{
              const c=document.getElementById('{canvas_id}'),p={screen_expression},r=c.getBoundingClientRect();
              // Original canvases use logical width/height given by backing buffer / DPR.
              const dpr=Math.max(2,window.devicePixelRatio||2);
              return [p.x*r.width/(c.width/dpr),p.y*r.height/(c.height/dpr)];
            }}""")
            page.locator("#"+canvas_id).click(position={"x":xy[0],"y":xy[1]})
        assert frame()==0
        page.locator('#btnProNextFrame').click();assert frame()==1
        page.locator('#btnProPrevFrame').click();assert frame()==0
        page.locator('#proFitsAnimFps').select_option('8')
        page.locator('#btnProAnimPlayPause').click();page.wait_for_function('window.AstroLabProFits._getState().playing===true && window.AstroLabProFits._getState().frameIdx!==0')
        page.locator('#btnProAnimPlayPause').click();assert not page.evaluate('window.AstroLabProFits._getState().playing')
        held=frame();page.wait_for_timeout(300);assert frame()==held,'Pause must hold the actual frame'
        # Real wizard step 4 and sidebar lab navigation pause playback, not merely
        # hide its player. Back to step 3 requires a deliberate Play click.
        real_route(page,"session");real_step(page,2)
        page.locator("#btnProAnimPlayPause").click()
        page.wait_for_function("window.AstroLabProFits._getState().playing")
        real_step(page,3)
        page.wait_for_function("!window.AstroLabProFits._getState().playing && window.AstroLabProFits._getState().timerId===null")
        held=frame();page.wait_for_timeout(350);assert frame()==held
        real_step(page,2);assert not page.evaluate("window.AstroLabProFits._getState().playing")
        page.locator("#btnProAnimPlayPause").click()
        page.wait_for_function("window.AstroLabProFits._getState().playing")
        real_route(page,"lab")
        page.wait_for_function("!window.AstroLabProFits._getState().playing && window.AstroLabProFits._getState().timerId===null")
        held=frame();page.wait_for_timeout(350);assert frame()==held
        real_route(page,"fits");assert not page.evaluate("window.AstroLabProFits._getState().playing")
        set_frame(2); assert frame()==2
        page.wait_for_function("document.querySelector('#aavsoPlotArea .fits-frame-plot-cursor:not([hidden])')")
        set_frame(3);assert not page.locator("#aavsoPlotArea .fits-frame-plot-cursor").is_visible()
        plot_click("dssFallbackCanvas","window._lastAavsoWidgetScreenPts.find(p=>p.fitsFrameLink&&Math.abs(p.jd-2461360.503)<.000001)")
        assert frame()==1
        # Foreign V point does not move frames.
        plot_click("dssFallbackCanvas","window._lastAavsoWidgetScreenPts.find(p=>!p.fitsFrameLink)")
        assert frame()==1
        # A foreign point exactly over a FITS point is ambiguous and must not navigate.
        plot_click("dssFallbackCanvas","window._lastAavsoWidgetScreenPts.find(p=>p.fitsFrameLink&&p.jd===2461360.493)")
        assert frame()==1
        def assert_paused():
            page.wait_for_function("!window.AstroLabProFits._getState().playing && window.AstroLabProFits._getState().timerId===null")
            held=frame();page.wait_for_timeout(350);assert frame()==held,"Hidden frame must stay paused"
        page.locator("#proFitsAnimFps").select_option("8")
        page.locator("#btnProAnimPlayPause").click()
        page.wait_for_function("window.AstroLabProFits._getState().playing")
        page.locator("#btnLabCtaPillMiniChart").click()
        page.wait_for_function("window._lastFullPageScreenPts?.some(p=>p.fitsFrameLink)")
        assert_paused()
        assert page.locator("#fpBandFilterSelect").input_value()=="TG"
        assert not page.evaluate("window._lastFullPageScreenPts?.some(p=>p.label.startsWith('AAVSO ('))")
        page.locator("#fpBandFilterSelect").select_option("ALL")
        page.wait_for_function("window._lastFullPageScreenPts?.some(p=>p.label.startsWith('AAVSO ('))")
        page.locator("#fpBandFilterSelect").select_option("TG")
        page.wait_for_function("window._lastFullPageScreenPts?.some(p=>p.fitsFrameLink)")
        plot_click("fullPageLightCurveCanvas","window._lastFullPageScreenPts.find(p=>p.fitsFrameLink&&p.jd===2461360.513)")
        assert frame()==2
        assert not page.locator("#btnCloseFullPageLc").is_visible()
        # Real large viewer controls share underlying selection state.
        assert_paused()
        page.locator("#btnProFullscreenViewer").click()
        assert page.locator("#proFitsLightboxSelectionBar").is_visible()
        page.locator("#btnProLbPlayPause").click()
        page.wait_for_function("window.AstroLabProFits._getState().playing")
        page.locator("#btnCloseProLightbox").click()
        assert_paused()
        page.locator("#btnProFullscreenViewer").click()
        assert not page.evaluate("window.AstroLabProFits._getState().playing"),"Reopening viewer must not resume automatically"
        assert page.locator("#fitsFrameChartWidget").is_visible()
        assert page.locator("#fitsFrameWidgetCanvas").is_visible()
        page.locator('#btnProLbZoomIn').click();assert page.evaluate('window.AstroLabProFits._getState().lbZoom')>1
        page.locator('#btnProLbZoomOut').click();page.locator('#btnProLbZoomReset').click();assert page.locator('#lblProLbZoomVal').inner_text()=='100%'
        page.locator('#chkProLbInvert').check();assert page.locator('#chkProMiniInvert').is_checked();page.locator('#chkProLbInvert').uncheck();assert not page.locator('#chkProMiniInvert').is_checked()
        page.locator('#chkProLbTrail').check();assert page.locator('#chkProMiniTrail').is_checked();page.locator('#chkProLbTrail').uncheck();assert not page.locator('#chkProMiniTrail').is_checked()
        page.locator('#btnProLbCometTrack').click();assert page.evaluate('window.AstroLabProFits._getState().lbCometMode===true');page.locator('#btnProLbCometTrack').click();assert not page.evaluate('window.AstroLabProFits._getState().lbCometMode')
        plot_click("fitsFrameWidgetCanvas","window._lastAavsoWidgetScreenPts.find(p=>p.fitsFrameLink&&p.jd===2461360.533)")
        assert frame()==4
        assert float(page.locator("#fitsFrameChartWidget").evaluate("e=>getComputedStyle(e).opacity"))<1
        page.locator("#chkFitsFrameWidgetOpaque").check()
        assert page.locator("#fitsFrameChartWidget").evaluate("e=>getComputedStyle(e).opacity")=="1"
        handle=page.locator("#fitsFrameWidgetDrag").bounding_box()
        old=page.locator("#fitsFrameChartWidget").bounding_box()
        page.mouse.move(handle["x"]+10,handle["y"]+6);page.mouse.down()
        page.mouse.move(handle["x"]-90,handle["y"]-84,steps=6);page.mouse.up()
        new=page.locator("#fitsFrameChartWidget").bounding_box()
        assert abs(new["x"]-old["x"])>40 and abs(new["y"]-old["y"])>40
        page.locator("#chkProLbShowApertures").uncheck()
        assert not page.locator("#chkProShowApertures").is_checked()
        page.locator("#chkProLbStabilizeAnim").uncheck()
        assert not page.locator("#chkProStabilizeAnim").is_checked()
        page.locator("#proFitsLbAnimFps").select_option("8")
        assert page.locator("#proFitsAnimFps").input_value()=="8"
        page.locator("#proFitsLbClickRole").select_option("target")
        assert page.locator("#proFitsClickRole").input_value()=="target"
        # Move the widget away before selecting an actual star pixel.
        def click_star():
            box=page.locator("#proFitsLightboxCanvas").bounding_box()
            scale=min(box["width"]/400,box["height"]/600)
            x=(box["width"]-400*scale)/2+.2*400*scale;y=(box["height"]-600*scale)/2+.3*600*scale
            page.locator("#proFitsLightboxCanvas").click(position={"x":x,"y":y})
        page.locator("#chkProLbShowApertures").check()
        click_star()
        page.wait_for_function("window.AstroLabProFits._getState().customStars?.target")
        page.locator("#btnProLbRemoveStar").click()
        assert page.locator("#proFitsLbClickRole").input_value()=="remove"
        click_star()
        assert page.evaluate("window.AstroLabProFits._getState().customStars.target===null")
        assert not page.evaluate("window.AstroLabFrameLink.resolve(window._lastAavsoWidgetScreenPts.find(p=>p.fitsFrameLink)?.fitsFrameLink)")
        page.locator("#btnCloseProLightbox").click()
        # Aggregated or coincident times must not be assigned to any specific FITS frame.
        page.evaluate("""() => {
          const r=window.testFitsResult;
          window.registerAstroLabFitsDataset({...r,bin_minutes:1});
          if(window.parseCurrentCsvPoints().some(p=>p.fitsFrameLink))throw Error('binned linked');
          window.registerAstroLabFitsDataset({...r,frames:[...r.frames,{...r.frames[0],filename:'duplicate.fit'}]});
          const linked=window.parseCurrentCsvPoints().filter(p=>p.fitsFrameLink);
          if(linked.some(p=>p.jd===2461360.493))throw Error('coincident linked');
          if(linked.length!==3)throw Error('other points not linked');
        }""")
        assert not errors,errors
        print("FITS_GRAPH_ROUTES_UI_PASS: mini/full band semantics, bidirectional exact link, widget drag/opacity, synchronized full-screen controls, star selection/removal, stale/binned/coincident safeguards")
        browser.close()

if __name__=="__main__":main()
