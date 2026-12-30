#!/usr/bin/env python3
"""Alpha.9 #9: actual own/combined full-screen band filter and source-band provenance.
Native-shaped Seestar CSV uploaded through the real file chooser, synthetic only.
No external requests or AAVSO upload. Archive fixtures use the same local journal adapter.
"""
from pathlib import Path
import math, os
from datetime import datetime, timezone, timedelta
from playwright.sync_api import sync_playwright

INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'
STAR='SZ Lyn'
RAW_HEADER='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR'
T0=2461360.25
def raw_summary():
    rows=[]
    for i in range(136):
        jd=T0+i/1440
        dt=datetime.fromtimestamp((jd-2440587.5)*86400,timezone.utc)
        d2=dt+timedelta(seconds=20)
        rows.append(','.join(map(str,[STAR,'Non-reference star',122.40188,44.47336,12,'/',round(9.2+.22*math.sin(i/15),4),0.03,800,900,'20.0s',dt.strftime('%Y.%m.%d %H:%M:%S'),f'{jd:.8f}',f'{jd-2400000.5:.8f}',d2.strftime('%Y.%m.%d %H:%M:%S'),f'{jd+20/86400:.8f}',f'{jd+20/86400-2400000.5:.8f}','true',36.0])))
    return RAW_HEADER+'\n'+'\n'.join(rows)+'\n'

def main():
 with sync_playwright() as pw:
    opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
    if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
    b=pw.chromium.launch(**opts); ctx=b.new_context(viewport={'width':1500,'height':1000})
    ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort())
    p=ctx.new_page(); p.set_default_timeout(12000); errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
    p.goto(INDEX.as_uri(),wait_until='domcontentloaded')
    ux=p.evaluate('!!window.AstroLabUXShell')
    if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
    if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
    if ux:assert p.locator('#uxNav-fits').is_visible() # expose the actual advanced chart controls
    def route(name):
        if ux and p.evaluate('window.AstroLabUXShell.currentRoute')!=name:
            p.locator('#uxNav-'+name).click();p.wait_for_function('(name)=>window.AstroLabUXShell.currentRoute===name',arg=name)
    def step(n):
        if ux and p.evaluate('window.AstroLabUXSession.currentStep')!=n:
            p.locator('#uxStep-'+str(n)).click();p.wait_for_function('(n)=>window.AstroLabUXSession.currentStep===n',arg=n)
    def click(id):
        el=p.locator('#'+id)
        for _ in range(6):
            opened=False
            for d in el.locator('xpath=ancestor::details[not(@open)]').all()[::-1]:
                summary=d.locator(':scope > summary')
                if summary.is_visible():summary.click();opened=True;break
            if not opened:break
        el.click()
    def ack():
        for _ in range(6):
            top=p.evaluate("""()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal'],['criticalMismatchModal','btnCritModalClose']].filter(([id])=>{const el=document.getElementById(id);return el?.classList.contains('open')&&el.getClientRects().length}).sort((a,b)=>(parseInt(getComputedStyle(document.getElementById(b[0])).zIndex)||0)-(parseInt(getComputedStyle(document.getElementById(a[0])).zIndex)||0))[0]||null""")
            if not top:break
            click(top[1]);p.locator('#'+top[0]).wait_for(state='hidden')
    route('session');step(0);click('btnModeLabOnly')
    # Verified catalogue and AID network fixture; the measurement input itself
    # follows the user's original file-picker path and real parser.
    p.evaluate("""()=>{const $=id=>document.getElementById(id);$('starid').value='SZ Lyn';$('obscode').value='TEST';$('ra').value='122.40188';$('dec').value='44.47336';
      Object.assign(window.STATE,{catalogStarName:'SZ Lyn',catalogRa:122.40188,catalogDec:44.47336,simbadCatalogLoaded:true,isConversionBlockedByMismatch:false});
      const pt=(band,i)=>({jd:2461357.1+i*.012,mag:9.6+i*.012,merr:.025,band,mtype:'STD',time_scale:'JD_UTC',source:'AAVSO_AID_DELIM',obscode:'OTHER'});
      window.bandQaOthers=[pt('TG',0),pt('TG',1),pt('B',2),pt('B',3),pt('B',4),pt('V',5),pt('UNKNOWN',6)];
      window.bandQaUpper=[{...pt('B',7),mag:11,merr:null,upper_limit:true,fainterThan:true}];
    }""")
    # Keep WebView absent for the actual chooser; mock only AID after ingestion.
    step(1)
    with p.expect_file_chooser() as fc:click('btnSelectCsvFile')
    fc.value.set_files({'name':'Magnitude_08h 09m 36s +44° 28′ 24″.csv','mimeType':'text/csv','buffer':raw_summary().encode()})
    p.wait_for_function('window.parseCurrentCsvPoints().length===136');ack()
    assert p.evaluate("window.getAstroLabScientificDatasetState().source==='summary' && window.parseCurrentCsvPoints().every(x=>x.band==='TG')")
    p.evaluate("""()=>{window.pywebview={api:{backend_fetch_aavso_light_curve:async()=>({ok:true,hasAavsoData:true,otherObserversPoints:window.bandQaOthers,userAavsoPoints:[],otherObserversUpperLimits:window.bandQaUpper,userAavsoUpperLimits:[],networkStatus:'ok'}),save_store_item:async()=>true}}}""")
    route('lab')
    p.wait_for_function('window._lastLightCurveScreenPts?.length===136')
    click('btnLabCtaPillUserChart')
    p.locator('#fullPageLightCurveModal').wait_for(state='visible')
    p.wait_for_function("window._STATE_CURVES.fullPageMode==='user_only' && window._lastFullPageScreenPts?.length===136")
    p.locator('#fpBinningSelect').select_option('0');p.locator('#chkFpSigmaClip').uncheck()
    p.locator('#fpBandFilterSelect').select_option('TG')
    assert p.evaluate('window._lastFullPageScreenPts.length')==136
    old=p.locator('#fullPageLightCurveCanvas').evaluate('e=>e.toDataURL()')
    p.locator('#fpBandFilterSelect').select_option('B')
    # Baseline is expected to fail precisely here, not during setup.
    try:
        p.wait_for_function('window._lastFullPageScreenPts?.length===0',timeout=3000)
    except Exception:
        actual=p.evaluate('window._lastFullPageScreenPts?.length')
        assert actual==0, f'BAND_FILTER_REGRESSION expected no own TG measurements on B, actual={actual}'
    assert p.locator('#fullPageLightCurveCanvas').evaluate('e=>e.toDataURL()')!=old, 'stale canvas on empty band'
    p.locator('#fpBandFilterSelect').select_option('V');assert p.evaluate('window._lastFullPageScreenPts.length')==0
    p.locator('#fpBandFilterSelect').select_option('ALL');assert p.evaluate('window._lastFullPageScreenPts.length')==136
    p.locator('#fpBandFilterSelect').select_option('TG');assert p.evaluate('window._lastFullPageScreenPts.length')==136
    print('OWN_CURRENT_NATIVE_TG_136_B0_V0_ALL136_PASS')
    click('btnCloseFullPageLc');p.locator('#fullPageLightCurveModal').wait_for(state='hidden')
    # Real archive data path. Deliberately omit the band on two old fixtures;
    # neither may be presented as a TG measurement after filtering.
    p.evaluate("""()=>{const pt=(band,i)=>({star:'SZ Lyn',jd:2461358.2+i*.0008,mag:9.21+i*.01,merr:.03,mtype:'STD',time_scale:'JD_UTC',obscode:'TEST',...(band===undefined?{}:{band})});
      window.qaArchive=[pt('TG',0),pt('B',1),pt('TG',2),pt('V',3),pt('B',4),pt(undefined,5),pt('N/A',6)];
      if(!window.applyAstroLabJournalDb({version:'1.1.1 beta',sessions:[],points:window.qaArchive}))throw Error('journal fixture not accepted');
      window.renderUserOnlyLightCurveCard();}""")
    p.wait_for_function('window._lastLightCurveScreenPts?.length===136')
    assert p.locator('#lcMagnitudeScaleOwn').input_value()=='UNKNOWN'
    assert p.evaluate("""()=>{const a=window.getPastConvertedPointsExcludingCurrent('SZ Lyn',[]);return a.filter(x=>x.band==='TG').length===2&&a.filter(x=>x.band==='UNKNOWN').length===2&&a.filter(x=>x.band==='B').length===2&&a.filter(x=>x.band==='V').length===1}""")
    click('btnLabCtaPillUserChart')
    p.locator('#fullPageLightCurveModal').wait_for(state='visible')
    def assert_band(band,cur,hist,others=0,limits=0):
        p.locator('#fpBandFilterSelect').select_option(band)
        expected=cur+hist+others+limits
        p.wait_for_function('(n)=>window._lastFullPageScreenPts?.length===n',arg=expected)
        pts=p.evaluate('window._lastFullPageScreenPts')
        # Own renderer includes layer; combined renderer currently uses translated source labels.
        if p.evaluate("window._STATE_CURVES.fullPageMode==='user_only'"):
            assert sum(x.get('layer')=='current' for x in pts)==cur,(band,pts)
            assert sum(x.get('layer')=='history' for x in pts)==hist,(band,pts)
        else:
            assert sum(x.get('label','').startswith('AAVSO (') and not x.get('upper_limit',False) for x in pts)==others
            assert sum(x.get('upper_limit',False) for x in pts)==limits
            # This is checked independently by expected total and the unique local JDs.
            assert sum(x['jd']>=2461360.0 for x in pts)==cur,(band,pts)
            assert sum(2461358.0<=x['jd']<2461359.0 for x in pts)==hist,(band,pts)
        if band!='ALL':
            assert all(x.get('band')==band for x in pts if not x.get('upper_limit')), (band,pts)
        print('BAND_COUNTS', 'UX' if ux else 'classic',p.evaluate('window._STATE_CURVES.fullPageMode'),band,cur,hist,others,limits)
    # The unverified native summary magnitude type stays UNKNOWN; the known STD
    # archive remains visible on its separate scale, including every real band.
    assert_band('TG',136,0);assert_band('ALL',136,0)
    p.locator('#fpMagnitudeScaleSelect').select_option('STD')
    for band,cur,hist in [('TG',0,2),('B',0,2),('V',0,1),('ALL',0,7),('TG',0,2)]:
        assert_band(band,cur,hist)
    # ALL is an overview within a type, but analysis must still reject mixed band/time series.
    assert_band('ALL',0,7)
    click('btnRunLightCurveAnalysis')
    p.wait_for_function("window._lastLcAnalysisAudit?.res?.triggers?.some(x=>x.code==='MIXED_SERIES')")
    assert p.evaluate("window._lastLcAnalysisAudit.res.selection.usedCount===0&&window._lastLcAnalysisAudit.res.stats===null")
    click('btnCloseFullPageLc');p.locator('#fullPageLightCurveModal').wait_for(state='hidden')
    # Source-layer toggles remain effective in own-only and do not touch stored rows.
    p.locator('#chkLayerCurrentSession').uncheck()
    p.wait_for_function("window._lastLightCurveScreenPts?.length===7")
    click('btnLabCtaPillUserChart');p.locator('#fullPageLightCurveModal').wait_for(state='visible')
    assert_band('TG',0,2);assert_band('ALL',0,7)
    click('btnCloseFullPageLc');p.locator('#fullPageLightCurveModal').wait_for(state='hidden')
    p.locator('#chkLayerCurrentSession').check()
    p.locator('#chkLayerLocalHistory').uncheck()
    click('btnLabCtaPillUserChart');p.locator('#fullPageLightCurveModal').wait_for(state='visible')
    assert_band('B',0,0);assert_band('TG',136,0)
    click('btnCloseFullPageLc');p.locator('#fullPageLightCurveModal').wait_for(state='hidden')
    p.locator('#chkLayerLocalHistory').check()
    p.evaluate("""async()=>{window._STATE_CURVES.aavsoLoadedForStar='';window._aavsoCurveMemoryCache?.clear();await window.renderAavsoAndContributionWidget('SZ Lyn',true)}""")
    p.wait_for_function('window._STATE_CURVES.aavsoOtherPoints.length===7')
    # Combined graph still retains ALL overview and AID filtering, including limits.
    click('uxLabExpand' if ux else 'btnLabCtaPillMiniChart')
    p.locator('#fullPageLightCurveModal').wait_for(state='visible')
    p.locator('#fpMagnitudeScaleSelect').select_option('STD')
    for band,cur,hist,other,limits in [('TG',0,2,2,0),('B',0,2,3,1),('V',0,1,1,0),('ALL',0,7,7,1),('TG',0,2,2,0)]:
        assert_band(band,cur,hist,other,limits)
    p.locator('#fpMagnitudeScaleSelect').select_option('UNKNOWN')
    assert_band('TG',136,0,0,0);assert_band('ALL',136,0,0,0)
    p.locator('#fpMagnitudeScaleSelect').select_option('STD');assert_band('TG',0,2,2,0)
    print('OWN_ARCHIVE_AND_AAVSO_BAND_SCOPE_PASS')
    # Time-series axis lifecycle: record actual canvas draw commands from both canvases.
    p.evaluate("""()=>{window.qaAxisLabels={sticky:[],inline:[],phase:[]};
      const proto=CanvasRenderingContext2D.prototype,fill=proto.fillText,rect=proto.fillRect,clear=proto.clearRect;
      proto.fillRect=function(x,y,w,h){if(this.canvas.id==='fullPageStickyYAxis'&&x===0&&y===0)window.qaAxisLabels.sticky=[];
        if(this.canvas.id==='fullPageLightCurveCanvas'&&x===0&&y===0){window.qaAxisLabels.inline=[];window.qaAxisLabels.phase=[]}return rect.apply(this,arguments)};
      proto.clearRect=function(x,y,w,h){if(this.canvas.id==='fullPageLightCurveCanvas'&&x===0&&y===0){window.qaAxisLabels.inline=[];window.qaAxisLabels.phase=[]}return clear.apply(this,arguments)};
      proto.fillText=function(text,x,y,...z){if(this.canvas.id==='fullPageStickyYAxis'&&/^[0-9.]+m$/.test(String(text)))window.qaAxisLabels.sticky.push({mag:parseFloat(text),y:y-3});
        if(this.canvas.id==='fullPageLightCurveCanvas'&&/^[0-9.]+m$/.test(String(text))&&x<60)window.qaAxisLabels.inline.push({mag:parseFloat(text),y});
        if(this.canvas.id==='fullPageLightCurveCanvas'&&/^[0-9.]+$/.test(String(text))&&x===10)window.qaAxisLabels.phase.push({mag:parseFloat(text),y:y-4});
        return fill.call(this,text,x,y,...z)};
      window.renderFullPageScrollableChart()}""")
    def axis_report():
        return p.evaluate("""()=>({labels:window.qaAxisLabels,points:window._lastFullPageScreenPts||[],
          sticky:document.getElementById('fullPageStickyYCol').getClientRects().length>0,
          width:document.getElementById('fullPageLightCurveCanvas').width,height:document.getElementById('fullPageLightCurveCanvas').height})""")
    def assert_axis():
        p.wait_for_function("window.qaAxisLabels.sticky.length>=5&&window._lastFullPageScreenPts?.length>0")
        report=axis_report();labels=report['labels']['sticky'];assert report['sticky'] and not report['labels']['inline'],report
        assert all(b['mag']>=a['mag'] and b['y']>a['y'] for a,b in zip(labels,labels[1:])),labels
        lo,hi=labels[0],labels[-1]
        for point in report['points']:
            predicted=lo['mag']+(point['y']-lo['y'])/(hi['y']-lo['y'])*(hi['mag']-lo['mag'])
            assert abs(predicted-point['mag'])<.012,(predicted,point,labels)
        return labels
    combined_axis=assert_axis()
    click('btnCloseFullPageLc');p.locator('#fullPageLightCurveModal').wait_for(state='hidden')
    click('btnLabCtaPillUserChart');p.locator('#fullPageLightCurveModal').wait_for(state='visible')
    p.locator('#fpMagnitudeScaleSelect').select_option('STD')
    p.wait_for_function("window._STATE_CURVES.fullPageMode==='user_only'&&window._lastFullPageScreenPts?.length===2")
    own_axis=assert_axis();assert own_axis!=combined_axis
    p.locator('#fpBandFilterSelect').select_option('B');p.wait_for_function("window._lastFullPageScreenPts?.length===2");assert_axis()
    p.locator('#fpBandFilterSelect').select_option('V');p.wait_for_function("window._lastFullPageScreenPts?.length===1");assert_axis()
    p.locator('#fpBandFilterSelect').select_option('TG');p.wait_for_function("window._lastFullPageScreenPts?.length===2");assert_axis()
    old_width=axis_report()['width'];p.locator('#fullPageZoomSelect').select_option('2');p.wait_for_function("(w)=>document.getElementById('fullPageLightCurveCanvas').width>w",arg=old_width);assert_axis()
    old_height=axis_report()['height'];p.locator('#fullPageHeightSelect').select_option('1200');p.wait_for_function("(h)=>document.getElementById('fullPageLightCurveCanvas').height>h",arg=old_height);assert_axis()
    p.locator('#fullPageLcScrollContainer').evaluate("e=>e.scrollTop=180")
    p.wait_for_function("document.getElementById('fullPageStickyYAxis').style.transform==='translateY(-180px)'")
    p.locator('#fullPageHeightSelect').select_option('auto');p.locator('#fullPageZoomSelect').select_option('1');assert_axis()
    old_width=axis_report()['width'];p.set_viewport_size({'width':1280,'height':900})
    p.wait_for_function("(w)=>document.getElementById('fullPageLightCurveCanvas').width!==w",arg=old_width);assert_axis()
    click('btnCloseFullPageLc');p.locator('#fullPageLightCurveModal').wait_for(state='hidden')
    # Periodic compatible local archive series: time -> phase (one inline numeric axis) -> time (one sticky axis).
    p.evaluate("""()=>{const q=Array.from({length:80},(_,i)=>{const jd=2460100+i*.031+Math.sin(i)*.005;return {star:'SZ Lyn',jd,mag:10+.6*Math.sin(2*Math.PI*(jd-2460100)/.37),merr:.02,band:'TG',mtype:'STD',time_scale:'JD_UTC',source:'fixture',obscode:'TEST'}});
      window.applyAstroLabJournalDb({version:'1.1.1 beta',sessions:[],points:q});document.getElementById('chkLayerCurrentSession').checked=false;window.renderUserOnlyLightCurveCard()}""")
    click('btnLabCtaPillUserChart');p.locator('#fullPageLightCurveModal').wait_for(state='visible')
    p.wait_for_function("window._lastFullPageScreenPts?.length===80");assert_axis()
    click('btnFpTogglePhaseMode');p.wait_for_function("window._fpPhaseModeActive===true&&window.qaAxisLabels.phase.length===6")
    assert not p.locator('#fullPageStickyYCol').is_visible()
    click('btnFpTogglePhaseMode');p.wait_for_function("!window._fpPhaseModeActive&&window._lastFullPageScreenPts?.length===80");assert_axis()
    p.locator('#fpBandFilterSelect').select_option('B');p.wait_for_function("window._lastFullPageScreenPts?.length===0")
    assert p.locator('#fullPageStickyYAxis').evaluate("""e=>{const data=e.getContext('2d').getImageData(0,0,e.width,e.height).data;return !data.some(v=>v!==0)}""")
    p.locator('#fpBandFilterSelect').select_option('TG');p.wait_for_function("window._lastFullPageScreenPts?.length===80");assert_axis()
    click('btnCloseFullPageLc');p.locator('#fullPageLightCurveModal').wait_for(state='hidden')
    p.evaluate("()=>{document.getElementById('chkLayerCurrentSession').checked=true;window.renderUserOnlyLightCurveCard()}")
    print('ONE_TRUTHFUL_Y_AXIS_OWN_COMBINED_BANDS_PHASE_ZOOM_SCROLL_RESIZE_PASS')
    # Open a different star's actual history handler while SZ Lyn remains loaded.
    p.evaluate("""async()=>{const pt=(star,jd)=>({star,jd,mag:8.1,merr:.04,band:'TG',mtype:'UNKNOWN',time_scale:'JD_UTC',obscode:'TEST'});
      window.applyAstroLabJournalDb({version:'1.1.1 beta',sessions:[],points:[pt('W Ursae Majoris',2461358.4),pt('W UMa',2461358.41),pt('SZ Lyn',2461358.4)]});
      await window.openPastObservationInLightCurveLab({star:'W UMa',date:'2026-11-16',filter:'TG'})}""")
    p.locator('#fullPageLightCurveModal').wait_for(state='visible')
    p.locator('#fpBandFilterSelect').select_option('TG')
    p.evaluate("()=>{document.querySelector('#chkAavsoWidgetOthers').checked=false;window.renderFullPageScrollableChart();}")
    p.wait_for_function("window._STATE_CURVES.star==='W UMa'&&window._lastFullPageScreenPts?.length===2")
    click('btnRunLightCurveAnalysis')
    p.wait_for_function("window._lastLcAnalysisAudit?.res?.selection?.activeStar==='W UMa'")
    report=p.evaluate("""()=>({title:document.querySelector('#fullPageLcTitle').textContent,
      selected:document.querySelector('#starid').value,currentSourceStar:window.parseCurrentCsvPoints()[0]?.star,
      currentForeignMarkers:window._lastFullPageScreenPts.filter(x=>x.jd>=2461360).length,
      analysis:window._lastLcAnalysisAudit.res.selection})""")
    assert report['currentSourceStar']=='SZ Lyn' and report['currentForeignMarkers']==0 and report['analysis']['rawCount']==2 and report['analysis']['foreignCurrentCount']==136,report
    print('HISTORY_STAR_SCOPE_PASS',report)
    click('btnCloseFullPageLc');p.locator('#fullPageLightCurveModal').wait_for(state='hidden')
    p.evaluate("""async()=>{await window.openPastObservationInLightCurveLab({star:'SZ Lyncis',date:'2026-11-16',filter:'TG'});document.querySelector('#chkAavsoWidgetOthers').checked=false;window.renderFullPageScrollableChart()}""")
    p.locator('#fullPageLightCurveModal').wait_for(state='visible')
    p.wait_for_function("window._lastFullPageScreenPts?.length===137")
    click('btnRunLightCurveAnalysis')
    p.wait_for_function("window._lastLcAnalysisAudit?.res?.selection?.rawCount===137")
    assert p.evaluate("window._lastLcAnalysisAudit.res.selection.rawCount===137&&window._lastLcAnalysisAudit.res.selection.foreignCurrentCount===0")
    click('btnCloseFullPageLc');p.locator('#fullPageLightCurveModal').wait_for(state='hidden')
    print('SAFE_ALIAS_RESTORES_SAME_STAR_CURRENT_PASS')
    # Real legacy archive importer: duplicates are star+JD+band, absent/error text never fabricated.
    imported=p.evaluate("""async()=>{const native=window.pywebview;delete window.pywebview;window.applyAstroLabJournalDb({version:'1.1.1 beta',sessions:[],points:[]});
      const header='#TYPE=EXTENDED\\n#OBSCODE=TEST\\n#DELIM=,\\n#DATE=JD\\n#OBSTYPE=CCD\\n';
      const row=(star,band,merr)=>[star,2461350.1,8.2,merr,band,'NO','STD','ENSEMBLE','na','na','na','na','na','na','na'].join(',')+'\\n';
      const raw=header+row('W UMa','TG','0.015')+row('W UMa','B','')+row('W UMa','V','NA')+row('W UMa','','0')+row('SZ Lyn','TG','0.04')+row('W Ursae Majoris','TG','0.015');
      const count=await window.registerSentFileContentToDb(raw,'qa-same-jd.csv'),duplicate=await window.registerSentFileContentToDb(raw,'qa-same-jd.csv');window.pywebview=native;
      return {count,duplicate,stored:window.getAstroLabLocalConvertedHistory().points,view:window.getPastConvertedPointsExcludingCurrent('W UMa',[])} }""")
    assert imported['count']==5 and imported['duplicate']==0,imported
    assert {q['band']:q['merr'] for q in imported['view']}=={'TG':.015,'B':None,'V':None,'UNKNOWN':None},imported
    assert all(q.get('raw_merr') is not None for q in imported['stored']),imported
    print('ARCHIVE_SAME_JD_STAR_BAND_UNKNOWN_AND_REAL_SENTINEL_PASS')
    report=p.evaluate("""()=>{const points=Array.from({length:20},(_,i)=>({star:'QA MERR',jd:2461300+i*.013,mag:10+.15*Math.sin(i),merr:null,band:'TG',mtype:'STD',time_scale:'JD_UTC',obscode:'TEST'}));
      points[1].merr=.015;points[1].fileName='legacy.csv';points[2].merr=.015;points[2].source='fits_pro';points[3].merr=.04;
      window.applyAstroLabJournalDb({version:'1.1.1 beta',sessions:[],points});const before=JSON.stringify(window.getAstroLabLocalConvertedHistory());
      const p=window.getPastConvertedPointsExcludingCurrent('QA MERR',[]),l=window.AstroLabLightCurveLab,
      q=l.preprocessPoints(p,{band:'TG'}),v=l.computeLombScargle(q),m=l.computePhotometryMetrics(q),allKnown=q.map(x=>({...x,merr:.04})),onlyMissing=q.map(x=>({...x,merr:null})),bin=l.preprocessPoints(q,{band:'TG',binMinutes:60});
      return {rawPreserved:before===JSON.stringify(window.getAstroLabLocalConvertedHistory()),errors:q.slice(0,4).map(x=>x.merr),weighted:v.weighted,
      allWeighted:l.computeLombScargle(allKnown).weighted,allMissingSNR:l.computePhotometryMetrics(onlyMissing).medianSnr,medianSnr:m.medianSnr,mixedBinNull:bin.some(x=>x.merr===null)} }""")
    assert report['rawPreserved'] and report['errors']==[None,None,.015,.04] and report['weighted'] is False and report['allWeighted'] is True and report['allMissingSNR'] is None and report['mixedBinNull'],report
    assert abs(report['medianSnr']-((1.085736/.015+1.085736/.04)/2))<1e-8,report
    print('MISSING_ARCHIVE_UNCERTAINTY_EQUAL_WEIGHTS_SNR_AND_RAW_PRESERVATION_PASS',report)
    # Explicit existing-extended provenance: B, V and TG remain distinct, blank stays UNKNOWN.
    provenance=p.evaluate("""()=>{const row=(f,i)=>['SZ Lyn',2461301+i*.01,9.3,.03,f,'NO','STD','ENSEMBLE','na','na','na','na','na','na','na'].join(',');
      return window.parseCurrentCsvPoints(['#TYPE=EXTENDED',row('TG',0),row('B',1),row('V',2),row('',3)]).map(p=>p.band)}""")
    assert provenance==['TG','B','V','UNKNOWN'],provenance
    # In a FITS preview a contradictory explicit band/metadata cannot gain a known band.
    fits_bands=p.evaluate("""()=>{const hdr='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Source,JD Mid,Band,MTYPE,TRANS,Export Eligible';
      const row=(band,i)=>['SZ Lyn','Non-reference star','122.40188','44.47336','3','/',9.2,.03,800,900,'20s','2026.11.16 00:00:00',2461302+i*.01-.000115741,'','2026.11.16 00:00:20',2461302+i*.01+.000115741,'','true','20','FITS_VSP',2461302+i*.01,band,'STD','NO','NO'].join(',');
      const csv=hdr+'\\n'+[row('TG',0),row('B',1),row('',2)].join('\\n')+'\\n';
      window.registerAstroLabFitsDataset({ok:true,csv_text:csv,observations:[{jd_mid:2461302,filter:'TG'},{jd_mid:2461302.01,filter:'TG'}],observation_metadata:[]});
      return window.parseCurrentCsvPoints().map(p=>p.band)
    }""")
    assert fits_bands==['TG','UNKNOWN','UNKNOWN'],fits_bands
    print('EXPLICIT_EXTENDED_B_V_TG_AND_UNKNOWN_FITS_CONFLICT_PASS')
    assert not errors,errors
    b.close()
    print('ALPHA9_GRAPH_BAND_REGRESSION_PASS')
if __name__=='__main__':main()
