#!/usr/bin/env python3
'''Independent acceptance for approved post-alpha9 fixes. Synthetic fixtures only.
Uses native disk/query/converter and actual Chromium file-picker/filter/analysis buttons.
No external AAVSO requests, no export file submission, no production mutations.
--baseline records failed acceptance assertions but does not gate; normal run exits nonzero.
'''
import argparse, io, json, os, sys, tempfile, time, traceback, subprocess
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument('--root',default=str(Path(__file__).resolve().parents[1]));p.add_argument('--out',default='a10-independent-results.json');p.add_argument('--baseline',action='store_true');p.add_argument('--group',choices=['all','archive','chart','identity','native','axis','native-import'],default='all');args=p.parse_args();ROOT=Path(args.root).resolve();sys.path.insert(0,str(ROOT/'Source_and_Build'));sys.path.insert(0,str(ROOT/'tests'))
from backend.astrolab_backend_core import AavsoNativeAndStorageService as S, PhotometryBackendEngine as E
from desktop_launcher import AstroLabDiskBridge
from run_export_contract_autotest import valid_payload, csv_row, HEADER as FITS_HEADER
INDEX=ROOT/'Source_and_Build/pwa_mobile_and_electron/index.html';results=[]

def check(name,fn):
    try: result=fn(); status='PASS';evidence=result or 'assertions satisfied'
    except Exception as exc: status='FAIL';evidence=str(exc);traceback.print_exc(limit=1)
    results.append(dict(case=name,status=status,evidence=evidence));print(json.dumps(results[-1],default=str,ensure_ascii=False),flush=True)

def require(c,ev):
    if not c:raise AssertionError(str(ev))

def open_app(b):
    c=b.new_context(viewport={'width':1500,'height':1000},locale='ru-RU',service_workers='block');c.route('http://**/*',lambda r:r.abort());c.route('https://**/*',lambda r:r.abort());pg=c.new_page();pg.set_default_timeout(10000);errors=[];pg.on('pageerror',lambda e: errors.append(str(e)));pg.goto(INDEX.as_uri(),wait_until='domcontentloaded');ux=pg.evaluate('!!window.AstroLabUXShell')
    if pg.locator('#btnCloseSplash').is_visible():pg.locator('#btnCloseSplash').click()
    if pg.locator('#uxgTourSkip').is_visible():pg.locator('#uxgTourSkip').click()
    if ux:assert pg.locator('#uxNav-fits').is_visible()
    return c,pg,ux,errors

def route(pg,ux,name):
    if ux and pg.evaluate('window.AstroLabUXShell.currentRoute')!=name:pg.locator('#uxNav-'+name).click();pg.wait_for_function('(n)=>window.AstroLabUXShell.currentRoute===n',arg=name)

def step(pg,ux,n):
    if ux and pg.evaluate('window.AstroLabUXSession.currentStep')!=n:pg.locator('#uxStep-'+str(n)).click();pg.wait_for_function('(n)=>window.AstroLabUXSession.currentStep===n',arg=n)

def click(pg,id):
    el=pg.locator('#'+id)
    for _ in range(6):
        opened=False
        for d in el.locator('xpath=ancestor::details[not(@open)]').all()[::-1]:
            summary=d.locator(':scope > summary')
            if summary.is_visible():summary.click();opened=True;break
        if not opened:break
    el.click()

def ack(pg):
    for _ in range(6):
        top=pg.evaluate('''()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal'],['criticalMismatchModal','btnCritModalClose']].filter(([id])=>{let e=document.getElementById(id);return e?.classList.contains('open')&&e.getClientRects().length}).sort((a,b)=>(parseInt(getComputedStyle(document.getElementById(b[0])).zIndex)||0)-(parseInt(getComputedStyle(document.getElementById(a[0])).zIndex)||0))[0]||null''')
        if not top:break
        click(pg,top[1]);pg.locator('#'+top[0]).wait_for(state='hidden')

def archive_points():
    return [dict(star='W UMa',jd=2461357.1+i*.012,mag=8+i*.02,band='TG',obscode='TEST',mtype='STD',time_scale='JD_UTC',**({} if err=='missing' else {'merr':err})) for i,err in enumerate(['missing',None,'na',0,-.02,.0325])]+[dict(star='SZ Lyn',jd=2461357.09,mag=14,merr=.04,band='TG',obscode='TEST',mtype='STD',time_scale='JD_UTC')]

def native_archive():
    with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'ASTROLAB_STORAGE_DIR':td}):
        f=Path(S.get_storage_db_path()); pts=archive_points(); data=dict(version='1.1.1 beta',sessions=[],points=pts);f.write_text(json.dumps(data));before=f.read_bytes(); bridge=object.__new__(AstroLabDiskBridge)
        fetched=bridge.backend_get_converted_history('W UMa');rows=fetched['points'];require(len(rows)==6 and rows==pts[:6],fetched);require(before==f.read_bytes(),'native read rewrote legacy archive');return {'rows':len(rows),'exact_source_bytes_unchanged':True,'MERR':[x.get('merr') for x in rows]}

def browser_archive(b):
    c,pg,ux,errors=open_app(b)
    try:
        route(pg,ux,'session');step(pg,ux,0);click(pg,'btnModeLabOnly')
        # Native read->UI journal synchronization is the same adapter used in the desktop app.
        fixture=dict(version='1.1.1 beta',sessions=[],points=archive_points())
        pg.evaluate('x=>window.applyAstroLabJournalDb(x)',fixture)
        check('archive-legacy-MERR-view',lambda:legacy_view(pg,fixture))
        # Real archive input FileReader change: exact JD, different bands, and distinct
        # observer/mtype rows represent different observations; exact repeat dedups.
        raw='#TYPE=EXTENDED\n#OBSCODE=TEST\n#DELIM=,\n#DATE=JD\n#OBSTYPE=CCD\n'+'\n'.join([
           f'W UMa,{jd},{mag},{err},{band},NO,STD,ENSEMBLE,na,na,na,na,na,na,na' for (jd,mag,err,band) in [(2461358.1,8.2,'','TG'),(2461358.1,8.6,'0.0277','B'),(2461358.1,9.0,'0.0','V'),(2461358.2,8.3,'na','TG'),(2461358.3,8.4,'-0.02','TG'),(2461358.4,8.5,'0.035','TG')]])+'\n'
        file={'name':'archive-unknown-multiband.csv','mimeType':'text/csv','buffer':raw.encode()};picker=pg.locator('#registerOldSentCsvInput');picker.set_input_files(file);pg.wait_for_timeout(600)
        rows=pg.evaluate("window.getAstroLabLocalConvertedHistory().points.filter(x=>x.fileName==='archive-unknown-multiband.csv')")
        check('archive-import-same-JD-bands',lambda:require({x['band'] for x in rows if abs(x['jd']-2461358.1)<1e-6}=={'TG','B','V'}, rows))
        def unknown():
            bad=[x for x in rows if x['mag'] in (8.2,9,8.3,8.4)];good=[x for x in rows if x['mag'] in (8.6,8.5)];require(len(bad)>=3 and all(x.get('merr') is None for x in bad),rows);require(any(abs(x.get('merr')-.035)<1e-10 for x in good if isinstance(x.get('merr'),(float,int))),rows);return [(x['mag'],x.get('merr')) for x in rows]
        check('archive-import-MERR-unknown-vs-known',unknown)
        before=pg.evaluate('JSON.stringify(window.getAstroLabLocalConvertedHistory())');picker.set_input_files([]);picker.set_input_files(file);pg.wait_for_timeout(500);after=pg.evaluate('JSON.stringify(window.getAstroLabLocalConvertedHistory())');check('archive-repeat-and-existing-preservation',lambda:require(before==after,'duplicate import changed archive'))
    finally:c.close()

def legacy_view(pg,fixture):
    rows=pg.evaluate("window.getPastConvertedPointsExcludingCurrent('W UMa',[])");require(len(rows)==6,rows);require(all(x.get('merr') is None for x in rows[:5]) and abs(rows[-1]['merr']-.0325)<1e-10,rows);require(pg.evaluate('window.getAstroLabLocalConvertedHistory().points')==fixture['points'],'legacy source rows rewritten');return [x.get('merr') for x in rows]

HEADER='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Band'

def summary():
    rows=[]
    for name,ra,dec,mag,jd,band in [('W UMa',145.939,55.953,8.11,2461359.1,'TG'),('W UMa',145.939,55.953,8.12,2461359.11,'TG'),('SZ Lyn',122.40188,44.47336,12.11,2461359.12,'TG'),('W UMa',145.939,55.953,8.31,2461359.13,'TG'),('W UMa',145.939,55.953,8.71,2461359.13,'B'),('SZ Lyn',122.40188,44.47336,12.12,2461359.14,'TG')]:
        rows.append(','.join(map(str,[name,'Non-reference star',ra,dec,4,'/',mag,.0325,800,900,'20s','2026.11.15 00:00:00',jd,'','2026.11.15 00:00:20',jd+20/86400,'','true',36,band])))
    return HEADER+'\n'+'\n'.join(rows)+'\n'

def browser_chart(b):
    c,pg,ux,errors=open_app(b)
    try:
        route(pg,ux,'session');step(pg,ux,0);click(pg,'btnModeLabOnly')
        pg.evaluate("""()=>{const $=id=>document.getElementById(id);$('starid').value='W UMa';$('obscode').value='TEST';$('ra').value='145.939';$('dec').value='55.953';Object.assign(window.STATE,{catalogStarName:'W UMa',catalogRa:145.939,catalogDec:55.953,simbadCatalogLoaded:true,isConversionBlockedByMismatch:false})}""")
        step(pg,ux,1)
        with pg.expect_file_chooser() as fc:click(pg,'btnSelectCsvFile')
        fc.value.set_files({'name':'Magnitude_09h 43m 45s +55° 57′ 09″.csv','mimeType':'text/csv','buffer':summary().encode()});pg.wait_for_function('window.parseCurrentCsvPoints().length>0');ack(pg);parsed=pg.evaluate('window.parseCurrentCsvPoints()');print('SOURCE_PARSED',[(x.get('star'),x.get('mag'),x.get('band')) for x in parsed],flush=True)
        pg.evaluate('x=>window.applyAstroLabJournalDb(x)',dict(version='1.1.1 beta',sessions=[],points=archive_points()))
        route(pg,ux,'lab');step(pg,ux,3) if ux and pg.evaluate('window.AstroLabUXShell.currentRoute')=='session' else None
        click(pg,'btnLabCtaPillUserChart');pg.locator('#fullPageLightCurveModal').wait_for(state='visible');pg.locator('#fpBinningSelect').select_option('0');pg.locator('#chkFpSigmaClip').uncheck();pg.locator('#fpBandFilterSelect').select_option('ALL');pg.wait_for_timeout(300)
        rows=pg.evaluate('window._lastFullPageScreenPts');check('selected-chart-excludes-other-target',lambda:require(not any(x['mag']>=12 for x in rows) and any(x['mag']==8.11 for x in rows),rows))
        check('current-same-JD-band-retained',lambda:require({x['band'] for x in rows if x['mag'] in (8.31,8.71)}=={'TG','B'},rows))
        pg.locator('#fpBandFilterSelect').select_option('TG');click(pg,'btnRunLightCurveAnalysis');pg.wait_for_function("window._lastLcAnalysisAudit?.res?.selection?.magnitudeScale==='UNKNOWN'");audit=pg.evaluate('window._lastLcAnalysisAudit.res.selection');check('analysis-uses-only-selected-target',lambda:require(audit['rawCount']==sum(x.get('star')=='W UMa' for x in parsed) and audit['filteredCount']==sum(x.get('star')=='W UMa' and x.get('band')=='TG' for x in parsed) and audit['hiddenScaleCount']==6,audit)) # untyped current only, B excluded in TG
        pg.locator('#fpMagnitudeScaleSelect').select_option('STD');pg.wait_for_function("window._lastFullPageScreenPts?.length===6 && window._lastFullPageScreenPts.every(x=>x.seriesKey.split('|')[1]==='STD')");click(pg,'btnRunLightCurveAnalysis');pg.wait_for_function("window._lastLcAnalysisAudit?.res?.selection?.magnitudeScale==='STD'");archiveAudit=pg.evaluate('window._lastLcAnalysisAudit.res.selection')
        check('analysis-uses-only-selected-target-archive-scale',lambda:require(archiveAudit['rawCount']==6 and archiveAudit['filteredCount']==6 and archiveAudit['hiddenScaleCount']==sum(x.get('star')=='W UMa' for x in parsed),archiveAudit))
        click(pg,'btnCloseFullPageLc')
        route(pg,ux,'session');step(pg,ux,0);pg.locator('#starid').fill('SZ Lyn');pg.wait_for_timeout(300);ack(pg);route(pg,ux,'lab');click(pg,'btnLabCtaPillUserChart');pg.locator('#fullPageLightCurveModal').wait_for(state='visible');pg.locator('#fpBandFilterSelect').select_option('TG');pg.wait_for_timeout(300);other=pg.evaluate('window._lastFullPageScreenPts');check('selected-target-switch-does-not-leak-previous-star',lambda:require(other and all(x['mag']>=12 for x in other),other));click(pg,'btnCloseFullPageLc')
    finally:c.close()

def browser_axis(b):
    c,pg,ux,errors=open_app(b)
    try:
        route(pg,ux,'session');step(pg,ux,0);click(pg,'btnModeLabOnly')
        pg.evaluate("""()=>{const $=id=>document.getElementById(id);$('starid').value='W UMa';$('obscode').value='TEST';Object.assign(window.STATE,{catalogStarName:'W UMa',catalogRa:145.939,catalogDec:55.953,simbadCatalogLoaded:true,isConversionBlockedByMismatch:false});
        const h=CanvasRenderingContext2D.prototype;window.qaAxes={};const f=h.fillText,c=h.clearRect,r=h.fillRect;
        h.fillText=function(t,x,y,...a){const id=this.canvas.id;if(['fullPageStickyYAxis','fullPageLightCurveCanvas'].includes(id)){(window.qaAxes[id]??=[]).push({text:String(t),x,y})}return f.call(this,t,x,y,...a)};
        h.clearRect=function(x,y,w,z){if(x===0&&y===0)window.qaAxes[this.canvas.id]=[];return c.call(this,x,y,w,z)};h.fillRect=function(x,y,w,z){if(x===0&&y===0&&w>30&&z>100)window.qaAxes[this.canvas.id]=[];return r.call(this,x,y,w,z)};
        const base=(i,b,offset)=>({jd:2461357.0+i*.031+Math.sin(i)*.005,mag:offset+.34*Math.sin(2*Math.PI*(i*.031+Math.sin(i)*.005)/.37),merr:.02,band:b,mtype:'STD',time_scale:'JD_UTC',obscode:'OTHER',source:'AAVSO_DELIM'});
        window.qaAxisOthers=[...Array.from({length:80},(_,i)=>base(i,'TG',11)),...Array.from({length:80},(_,i)=>base(i,'B',14))];
        window.pywebview={api:{backend_fetch_aavso_light_curve:async()=>({ok:true,hasAavsoData:true,otherObserversPoints:window.qaAxisOthers,userAavsoPoints:[],otherObserversUpperLimits:[],userAavsoUpperLimits:[],networkStatus:'ok'}),save_store_item:async()=>true}};
        window.applyAstroLabJournalDb({version:'1.1.1 beta',sessions:[],points:Array.from({length:10},(_,i)=>({star:'W UMa',...base(i,'TG',8),obscode:'TEST'}))});window.renderUserOnlyLightCurveCard();}""")
        route(pg,ux,'lab');pg.wait_for_function("window._lastLightCurveScreenPts?.length===10");pg.evaluate("async()=>{window._STATE_CURVES.aavsoLoadedForStar='';window._aavsoCurveMemoryCache?.clear();await window.renderAavsoAndContributionWidget('W UMa',true)}");pg.wait_for_function('window._STATE_CURVES.aavsoOtherPoints.length===160');combined='uxLabExpand' if ux else 'btnLabCtaPillMiniChart'
        def axis(phase=False):
            info=pg.evaluate(r"""phase=>{const q=window.qaAxes, c=document.getElementById('fullPageStickyYCol');let sticky=c?.getClientRects().length&&getComputedStyle(c).display!=='none';const tick=(rows,strip)=>[...(rows||[])].filter(x=>/^[-+]?\d+\.\d+m$/.test(x.text)||(phase&&/^[-+]?\d+\.\d+$/.test(x.text)&&x.x<30&&x.y>20&&x.y<document.getElementById('fullPageLightCurveCanvas').clientHeight-30)).map(x=>({...x,v:parseFloat(x.text),y:x.y-(phase?4:3)}));return {sticky:!!sticky,strip:sticky?tick(q.fullPageStickyYAxis,true):[],main:tick(q.fullPageLightCurveCanvas,false),pts:window._lastFullPageScreenPts||[]}}""",phase)
            n=bool(info['strip'])+bool(info['main']);require(n==1,f'expected one visible Y axis: {info["strip"]}, {info["main"]}');ticks=info['strip'] or info['main'];require(len(ticks)>=3,ticks);require(ticks[-1]['v']>ticks[0]['v'] and ticks[-1]['y']>ticks[0]['y'],ticks)
            if not phase:
                lo,hi=ticks[0],ticks[-1];scale=(hi['y']-lo['y'])/(hi['v']-lo['v']);tol=max(4,abs(scale)*.011)
                require(info['pts'] and all(abs(x['y']-(lo['y']+(x['mag']-lo['v'])*scale))<tol for x in info['pts']),{'ticks':ticks,'sample':info['pts'][:3],'tolerance':tol})
            return {'sticky':info['sticky'],'strip_count':len(info['strip']),'main_count':len(info['main']),'min':ticks[0]['v'],'max':ticks[-1]['v']}
        def open_graph(id):
            click(pg,id);pg.locator('#fullPageLightCurveModal').wait_for(state='visible');pg.locator('#fpBinningSelect').select_option('0');pg.locator('#chkFpSigmaClip').uncheck();pg.locator('#fpBandFilterSelect').select_option('TG');pg.wait_for_timeout(350)
        def close_graph():click(pg,'btnCloseFullPageLc');pg.locator('#fullPageLightCurveModal').wait_for(state='hidden')
        open_graph(combined);pg.wait_for_timeout(700)
        check('axis-combined-TG',axis)
        pg.locator('#fpBandFilterSelect').select_option('B');pg.wait_for_timeout(350);check('axis-combined-B',axis)
        pg.locator('#fpBandFilterSelect').select_option('TG');pg.wait_for_timeout(350)
        # Others-only layer supplies deterministic periodic series; phase is a real click.
        close_graph();pg.locator('#chkAavsoWidgetUser').uncheck();open_graph(combined);pg.wait_for_timeout(500)
        click(pg,'btnFpTogglePhaseMode');pg.wait_for_timeout(600);check('axis-phase-single',lambda:(require(pg.evaluate('window._fpPhaseModeActive'),'phase not entered'),axis(True))[1]);click(pg,'btnFpTogglePhaseMode');pg.wait_for_timeout(350);check('axis-phase-to-time',axis)
        close_graph();open_graph('btnLabCtaPillUserChart');check('axis-combined-to-personal',axis)
        z=pg.locator('#fullPageZoomSelect');opts=z.locator('option').evaluate_all('xs=>xs.map(e=>e.value)');value=next((x for x in opts if float(x)>1),None);require(value,opts);z.select_option(value);pg.wait_for_timeout(350);check('axis-personal-zoom',axis)
        pg.set_viewport_size({'width':1024,'height':768});pg.wait_for_timeout(350);check('axis-personal-resize',axis)
        close_graph();open_graph(combined);pg.wait_for_timeout(500);check('axis-personal-back-to-combined',axis)
    finally:c.close()

def native_import_text(jd=2461356.1):
    head='#TYPE=EXTENDED\n#OBSCODE=TEST\n#DELIM=,\n#DATE=JD\n#OBSTYPE=CCD\n'
    rows=[('W UMa',8.2,'','TG'),('W UMa',8.6,'0.0277','B'),('W UMa',8.9,'0','V'),('W UMa',9.0,'na','UNKNOWN'),('SZ Lyn',11.4,'0.034','TG')]
    return head+'\n'.join(f'{star},{jd},{mag},{err},{band},NO,STD,ENSEMBLE,na,na,na,na,na,na,na' for star,mag,err,band in rows)+'\n'

def native_import_test(b=None):
    from backend import astrolab_backend_core as core
    with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'ASTROLAB_STORAGE_DIR':td,'ASTROLAB_LOG_DIR':td}):
        bridge=object.__new__(AstroLabDiskBridge)
        require(callable(getattr(bridge,'backend_import_legacy_archive',None)),'native archive import adapter missing (baseline defect)')
        raw_file=Path(td)/'user-archive.csv';raw_file.write_text(native_import_text());source_bytes=raw_file.read_bytes()
        original=Path(S.get_storage_db_path());original_db=S.load_storage_db();assert not original_db['points']
        payload={'content':raw_file.read_text(),'fileName':raw_file.name}
        res=bridge.backend_import_legacy_archive(payload);require(res.get('ok') and res.get('added')==5,res)
        def persisted():
            restarted=object.__new__(AstroLabDiskBridge);db=S.load_storage_db();own=restarted.backend_get_converted_history('W UMa')['points'];other=restarted.backend_get_converted_history('SZ Lyn')['points']
            require(len(own)==4 and len(other)==1 and {x['band'] for x in own}=={'TG','B','V','UNKNOWN'},db)
            q={x['band']:x for x in own};require(q['TG'].get('merr') is None and q['TG'].get('raw_merr')=='' and q['B'].get('merr')==.0277 and str(q['B'].get('raw_merr'))=='0.0277' and q['V'].get('merr') is None and q['UNKNOWN'].get('merr') is None,q)
            require(all(x.get('status')=='imported_locally' and x.get('submissionStatus')=='unknown' for x in own+other),db)
            require(db['sessions']==original_db['sessions'] and raw_file.read_bytes()==source_bytes,'history or original file unexpectedly overwritten')
            code='import json,sys;sys.path.insert(0,sys.argv[1]);from desktop_launcher import AstroLabDiskBridge as B;b=object.__new__(B);print(json.dumps(b.backend_get_converted_history("W UMa")["points"]))';fresh=json.loads(subprocess.check_output([sys.executable,'-c',code,str(ROOT/'Source_and_Build')],text=True));require(fresh==own,'fresh native process did not read same archive from same profile')
        check('native-manual-import-persisted-reopen',persisted)
        before=original.read_bytes();again=bridge.backend_import_legacy_archive(payload);check('native-manual-import-exact-repeat',lambda:require(again.get('ok') and again.get('added')==0 and original.read_bytes()==before,again))
        with patch.object(core,'atomic_write_json',side_effect=OSError('synthetic disk unavailable')):
            failed=bridge.backend_import_legacy_archive(dict(content=native_import_text(2461356.2),fileName='failed.csv'))
        check('native-manual-import-disk-failure',lambda:require(not failed.get('ok') and failed.get('errorCode') and original.read_bytes()==before,failed))
        if b is None:return
        c,pg,ux,errors=open_app(b);calls=[];fail=[False]
        def native_import(p):
            with patch.object(core,'atomic_write_json',side_effect=OSError('synthetic disk unavailable')) if fail[0] else __import__('contextlib').nullcontext():
                result=bridge.backend_import_legacy_archive(p)
            calls.append(result);return result
        try:
            pg.expose_function('a10LegacyImport',native_import);pg.evaluate("""()=>{window.pywebview={api:{backend_import_legacy_archive:async p=>a10LegacyImport(p),save_store_item:async()=>true}}}""")
            route(pg,ux,'session');step(pg,ux,0);click(pg,'btnModeLabOnly');f=pg.locator('#registerOldSentCsvInput');f.set_input_files({'name':'UI-import.csv','mimeType':'text/csv','buffer':native_import_text(2461356.3).encode()});pg.wait_for_timeout(1000)
            check('native-manual-import-real-picker',lambda:require(len(calls)==1 and calls[0].get('ok') and calls[0].get('added')==5 and len(S.load_storage_db()['points'])==10,{'calls':calls,'db':S.load_storage_db()}))
            def current_display():
                pts=pg.evaluate('window.getAstroLabLocalConvertedHistory().points');require(len(pts)==10 and len([x for x in pts if x.get('jd')==2461356.3])==5,pts)
            check('native-manual-import-authoritative-UI-refresh',current_display)
            fail[0]=True;before=original.read_bytes();f.set_input_files([]);f.set_input_files({'name':'UI-failure.csv','mimeType':'text/csv','buffer':native_import_text(2461356.4).encode()});pg.wait_for_timeout(1200)
            check('native-manual-import-real-picker-failure',lambda:require(len(calls)==2 and not calls[-1].get('ok') and original.read_bytes()==before,{'calls':calls,'db':S.load_storage_db()}))
            toasts=pg.locator('#toastContainer .ios-toast').all_inner_texts();check('native-manual-import-visible-failure',lambda:require(any(any(k in t.lower() for k in ['failed','could not','error','не удалось','ошибка','⚠','🚨']) for t in toasts),toasts))
        finally:c.close()

def native_multiband_journal():
    with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'ASTROLAB_STORAGE_DIR':td,'ASTROLAB_LOG_DIR':td}):
        content='#TYPE=EXTENDED\n#OBSCODE=TEST\n#SOFTWARE=QA synthetic\n#DELIM=,\n#DATE=JD\n#OBSTYPE=CCD\n#STARID,DATE,MAG,MERR,FILT,TRANS,MTYPE,CNAME,CMAG,KNAME,KMAG,AMASS,GROUP,CHART,NOTES\nW UMa,2461358.100000,8.2,0.023,TG,NO,STD,ENSEMBLE,na,na,na,na,na,na,na\nW UMa,2461358.100000,8.6,0.035,B,NO,STD,ENSEMBLE,na,na,na,na,na,na,na\n'
        bridge=object.__new__(AstroLabDiskBridge)
        q=bridge.backend_save_converted_session(dict(star='W UMa',obscode='TEST',scopeModel='S50',fileName='a10-synth.csv',content=content));require(q.get('ok'),q)
        db=S.load_storage_db();require(len(db['points'])==2 and {x['band'] for x in db['points']}=={'TG','B'},db);require({(x['band'],x['merr']) for x in db['points']}=={('TG',.023),('B',.035)},db)
        original=Path(db['sessions'][0]['savedPath']).read_bytes();require(original==content.encode(),'actual local saved file changed');same=bridge.backend_save_converted_session(dict(star='W UMa',obscode='TEST',scopeModel='S50',fileName='a10-synth.csv',content=content));require(same.get('ok') and len(S.load_storage_db()['points'])==2,'identical file duplicated');return 'both bands, same JD, original uncertainties and stored CSV preserved; exact retry not duplicated'

def native_aid():
    with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'ASTROLAB_STORAGE_DIR':td}):
        jd=time.time()/86400+2440587.5-2
        payload='jd^magnitude^uncertainty^band^by^fainterThan^mtype\n'+f'{jd}^8.1^^TG^OTHER^0^STD\n{jd}^8.2^0.035^B^OTHER^0^STD\n{jd}^8.3^0.025^V^OTHER^0^STD\n'
        with patch.object(S,'_urlopen_with_ssl_fallback',side_effect=lambda *a,**k:io.BytesIO(payload.encode())):res=S.fetch_aavso_light_curve('W UMa',user_obscode='TEST',days_back=30)
        pts=res['otherObserversPoints'];require(len(pts)==3 and {x['band'] for x in pts}=={'TG','B','V'},res);require(next(x for x in pts if x['band']=='TG')['merr'] is None and next(x for x in pts if x['band']=='B')['merr']==.035,pts);return pts

# Known misidentification: installed offline seed used 260.28333,-30.71667,
# while the exact official endpoint gives V1309 Sco 269.38725,-30.71944.
BAD=(260.28333,-30.71667);GOOD=(269.38725,-30.71944)

def query_fixture(req,*a,**kw):
    url=req.full_url
    if 'view=api.object' in url and 'V1309' in url:
        return io.BytesIO(b'<VSXObject><Name>V1309 Sco</Name><AUID>000-BFT-812</AUID><RA2000>269.38725</RA2000><Declination2000>-30.71944</Declination2000><VariabilityType>LRN</VariabilityType></VSXObject>')
    raise OSError('synthetic unavailable route')

def identity_payload(coords):
    x=valid_payload();ra,dec=coords;x.update(starid='V1309 Sco',catalogStar='V1309 Sco',catalogRa=ra,catalogDec=dec, catalogIdentity={'id':'V1309 Sco','name':'V1309 Sco','ra_deg':ra,'dec_deg':dec,'source':'AAVSO VSX api.object','verified':True,'retrieved_at':time.time()*1000,'auid':'000-BFT-812'})
    x['observationMetadata'][0].update(target_id='V1309 Sco',target_ra_deg=ra,target_dec_deg=dec);x['csvText']=FITS_HEADER+'\n'+csv_row(name='V1309 Sco',ra=ra,dec=dec);return x

def native_identity():
    with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'ASTROLAB_STORAGE_DIR':td,'ASTROLAB_LOG_DIR':td}):
        bridge=object.__new__(AstroLabDiskBridge);bridge._credentials={}
        with patch.object(S,'_urlopen_with_ssl_fallback',side_effect=OSError('offline')):
            offline=bridge.backend_query_aavso_star({'star':'V1309 Sco','scopeModel':'S50'})
        check('native-offline-resolver-no-verified-identity',lambda:require(not offline.get('ok'),offline))
        bad=bridge.backend_convert_csv(identity_payload(BAD));check('native-offline-forged-seed-export-must-fail',lambda:require(not bad.get('ok') and not bad.get('content'),{'ok':bad.get('ok'),'errorCode':bad.get('errorCode'),'content':bad.get('content','')[:500]}))
        with patch.object(S,'_urlopen_with_ssl_fallback',side_effect=query_fixture):
            good_query=bridge.backend_query_aavso_star({'star':'V1309 Sco','scopeModel':'S50'})
        check('native-official-coordinate-match',lambda:require(good_query.get('ok') and (good_query.get('ra'),good_query.get('dec'))==GOOD and good_query.get('auid')=='000-BFT-812',good_query))
        bad_again=bridge.backend_convert_csv(identity_payload(BAD));check('native-wrong-coordinate-rejected-after-live-query',lambda:require(not bad_again.get('ok') and not bad_again.get('content'),{'ok':bad_again.get('ok'),'errorCode':bad_again.get('errorCode'),'content':bad_again.get('content','')[:500]}))
        good=bridge.backend_convert_csv(identity_payload(GOOD));check('native-live-verified-FITS-eligible-converts',lambda:require(good.get('ok') and E.verify_converted_aavso_file(good['content'])['valid'],good))
        check('native-candidate-export-remains-local',lambda:require(not S.load_storage_db()['points'],'converter unexpectedly changed history'))

def browser_identity(b):
    # Native positive test above populates a legitimate process-local official
    # lookup. Model a fresh offline profile here, not a previously verified
    # target. Preserve cache behavior in production and restore test state.
    with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'ASTROLAB_STORAGE_DIR':td,'ASTROLAB_LOG_DIR':td}),patch.dict(getattr(E,'_catalog_identity_cache',{}),{},clear=True):
        bridge=object.__new__(AstroLabDiskBridge);bridge._credentials={};live=[False];query_calls=[];query_responses=[]
        def native_query(payload):
            query_calls.append(payload)
            with patch.object(S,'_urlopen_with_ssl_fallback',side_effect=query_fixture if live[0] else OSError('offline')):
                result=bridge.backend_query_aavso_star(payload)
            query_responses.append((live[0],bool(result.get('ok')),bool(result.get('_cached'))))
            return result
        c,pg,ux,errors=open_app(b)
        try:
            pg.expose_function('a10NativeQuery',native_query)
            pg.evaluate("""()=>{window.pywebview={api:{backend_query_aavso_star:async p=>a10NativeQuery(p),backend_fetch_aavso_light_curve:async()=>({ok:false,hasAavsoData:false,otherObserversPoints:[],userAavsoPoints:[],networkStatus:'error'}),save_store_item:async()=>true}}}""")
            route(pg,ux,'session');step(pg,ux,0);click(pg,'btnModeExportAavso');pg.locator('#starid').fill('V1309 Sco');pg.locator('#obscode').fill('TEST');click(pg,'btnFetchAll');pg.wait_for_function("!document.getElementById('btnFetchAll').disabled",timeout=30000);pg.wait_for_timeout(3000);ack(pg)
            state=pg.evaluate("""()=>({loaded:window.STATE.simbadCatalogLoaded,name:window.STATE.catalogStarName,ra:window.STATE.catalogRa,dec:window.STATE.catalogDec,verified:window.getAstroLabVerifiedTarget?.()||null,seed:window.AAVSO_URGENT_CATALOGUE?.find(x=>x.star==='V1309 Sco')||null})""")
            check('offline-actual-FetchAll-cannot-verify-seed',lambda:require(not state['loaded'] and not state['verified'] and state['seed'] is not None and query_responses and all(not successful for online,successful,cached in query_responses if not online), {'state':state,'queries':query_responses}))
            # Same app, now official service becomes reachable. No direct writes
            # to scientific STATE or verification cache.
            live[0]=True;route(pg,ux,'session');step(pg,ux,0);pg.wait_for_timeout(1100);click(pg,'btnFetchAll');pg.wait_for_timeout(3000);ack(pg)
            state=pg.evaluate("""()=>({loaded:window.STATE.simbadCatalogLoaded,name:window.STATE.catalogStarName,ra:window.STATE.catalogRa,dec:window.STATE.catalogDec,verified:window.getAstroLabVerifiedTarget?.()||null})""")
            check('live-actual-FetchAll-verifies-correct-target',lambda:require(state['loaded'] and state['name']=='V1309 Sco' and abs(state['ra']-GOOD[0])<1e-5 and abs(state['dec']-GOOD[1])<1e-5 and any(online and successful and not cached for online,successful,cached in query_responses),{'state':state,'queries':query_responses}))
            require(query_calls,'actual native query not called');return {'native_query_calls':len(query_calls),'native_response_modes':query_responses,'runtime_errors':errors}
        finally:c.close()

if args.group in ['all','native']:
    check('native-original-archive-read',native_archive);check('native-AID-same-JD-and-MERR',native_aid);check('native-local-multiband-save',native_multiband_journal)
if args.group in ['all','native','identity']:
    check('native-identity-journey',native_identity)
if args.group=='native':check('native-manual-import-journey',native_import_test)
if args.group in ['all','archive','chart','identity','axis','native-import']:
    with sync_playwright() as pw:
        opts=dict(headless=True,args=['--no-sandbox','--disable-dev-shm-usage']);
        if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts)
        if args.group in ['all','archive']:check('archive-ui-journey',lambda:browser_archive(b))
        if args.group in ['all','chart']:check('chart-ui-journey',lambda:browser_chart(b))
        if args.group in ['all','identity']:check('identity-ui-journey',lambda:browser_identity(b))
        if args.group in ['all','axis']:check('axis-ui-journey',lambda:browser_axis(b))
        if args.group in ['all','native-import']:check('native-manual-import-journey',lambda:native_import_test(b))
        b.close()
Path(args.out).write_text(json.dumps(results,default=str,ensure_ascii=False,indent=2));sys.exit(0 if args.baseline or not any(x['status']=='FAIL' for x in results) else 1)
