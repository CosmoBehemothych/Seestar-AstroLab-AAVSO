#!/usr/bin/env python3
"""Real index.html observation wizard. No science engine replacement.
Synthetic Seestar-formatted CSV, optional pinned real public S50 RAW FITS.
No private data or actual WebObs submission. Screenshots from live Chromium.
"""
import argparse, datetime, gzip, hashlib, json, os, pathlib, sys, tarfile, tempfile, urllib.request
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
LANGS=("en","ru","es","de","fr","zh","cs","ber")
HEADER="Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR"
def csv_fixture(index):
    jd=2461300.1+index/1440
    end=jd+10/86400
    dt=datetime.datetime.fromtimestamp((jd-2440587.5)*86400,datetime.timezone.utc)
    dt_end=dt+datetime.timedelta(seconds=10)
    fmt=lambda x:x.strftime("%Y.%m.%d %H:%M:%S")
    def row(n,role,ra,dec,ref,m):return ",".join(map(str,[n,role,ra,dec,4,ref,m,.03,100,100,"10s",fmt(dt),f"{jd:.9f}","",fmt(dt_end),f"{end:.9f}","","true",100]))
    return "\n".join([HEADER]+[row("", "reference star",150+i,56,m,m-.02) for i,m in enumerate([10,11,12,13])]+[row("W UMa","Non-reference star",145.939,55.953,"/",8.2+.025*index)])
def real_fits_result(archive_path,root,tmp):
    sha="0c6e38cd5f8c68e6179c5eda4ccecdd5d77df61f89897c67fb573b750cc9c813"
    assert hashlib.sha256(archive_path.read_bytes()).hexdigest()==sha,"Public fixture hash mismatch"
    raw=tmp/"public_s50_raw";raw.mkdir()
    with tarfile.open(archive_path,'r:gz') as archive:
        for i in range(1,6):
            name=f"raw_sub_{i}.fits.gz"
            members=[m for m in archive.getmembers() if pathlib.Path(m.name).name==name and m.isfile()]
            assert len(members)==1
            (raw/name[:-3]).write_bytes(gzip.decompress(archive.extractfile(members[0]).read()))
    sys.path.insert(0,str(root/"Source_and_Build/backend"))
    import fits_photometry_engine as fpe
    result=fpe.analyze_fits_folder(raw,generate_previews=True,use_vsp_wcs=False,star_name_hint="MW Cam")
    assert result["ok"] and result["frames_processed"]==5
    assert result["exportable_count"]==0 and not result["aavso_eligible"]
    return result
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=pathlib.Path,default=ROOT)
    parser.add_argument("--screenshots",type=pathlib.Path,default=None)
    parser.add_argument("--public-archive",type=pathlib.Path,default=os.environ.get("ASTROLAB_PUBLIC_FIXTURE"))
    parser.add_argument("--download-public-fits",action="store_true")
    args=parser.parse_args();root=args.root.resolve()
    index=root/"Source_and_Build/pwa_mobile_and_electron/index.html"
    results=[];errors=[]
    with tempfile.TemporaryDirectory() as t, sync_playwright() as pw:
        tmp=pathlib.Path(t)
        out=args.screenshots.resolve() if args.screenshots else tmp/"ux-session-evidence"
        out.mkdir(parents=True,exist_ok=True)
        archive=args.public_archive
        if args.download_public_fits and not archive:
            archive=tmp/"public.tar.gz"
            url="https://github.com/astronomyk/seestar_photometry/releases/download/example-data-v1/example-data-v1.tar.gz"
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Seestar AstroLab public regression"}),timeout=60) as response,archive.open("wb") as file:
                total=0
                while chunk:=response.read(1<<20):
                    total+=len(chunk);assert total<40*(1<<20);file.write(chunk)
        public=real_fits_result(pathlib.Path(archive),root,tmp) if archive else None
        opts={"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage","--mute-audio"]}
        if os.getenv("ASTROLAB_CHROMIUM_EXECUTABLE"):opts["executable_path"]=os.environ["ASTROLAB_CHROMIUM_EXECUTABLE"]
        browser=pw.chromium.launch(**opts)
        ctx=browser.new_context(viewport={"width":1440,"height":920},locale="ru-RU")
        ctx.route("https://**/*",lambda r:r.abort());ctx.route("http://**/*",lambda r:r.abort())
        p=ctx.new_page();p.set_default_timeout(12000);p.on("pageerror",lambda e:errors.append(str(e)))
        p.goto(index.as_uri()+"?lang=ru",wait_until="domcontentloaded")
        p.wait_for_function("!!window.AstroLabUXSession && !!window.AstroLabUXShell")
        def click(id):
            p.locator("#"+id).click()
        def click_fits_allow_replacement():
            # Some target changes invalidate the old CSV before the next pick;
            # only handle the optional confirmation emitted by this exact click.
            # A dormant once('dialog') must never approve a subsequent action.
            seen=[]
            def reply(d):
                seen.append(d.message)
                if 'Выбрать новую папку FITS?' in d.message:d.accept()
                else:d.dismiss()
            p.on("dialog",reply)
            try:click("btnProSelectFitsFolder")
            finally:p.remove_listener("dialog",reply)
            assert all('Выбрать новую папку FITS?' in m for m in seen),seen
        def vis(id):
            return p.locator("#"+id).is_visible() and p.locator("#"+id).evaluate("(e)=>!e.closest('[inert]')&&getComputedStyle(e).visibility!=='hidden'")
        def stage(n):
            click("uxStep-"+str(n));p.wait_for_function("(n)=>window.AstroLabUXSession.currentStep===n && window.AstroLabUXShell.currentRoute==='session'",arg=n)
            assert p.locator("#uxStep-"+str(n)).get_attribute("aria-current")=="step"
            p.wait_for_timeout(300)
        def snap(name):
            p.screenshot(path=str(out/(name+".png")),animations="disabled",full_page=False)
        def check(name):results.append(name);print("SESSION_FLOW_PASS",name,flush=True)
        if p.locator("#btnCloseSplash").is_visible():click("btnCloseSplash")
        if p.locator("#uxgTourSkip").is_visible():click("uxgTourSkip")
        assert p.locator('#uxgBasic').count()==0
        click("uxNav-session")
        stage(0)
        assert not vis("stickyHeaderContainer"),"Legacy application header is visible on the Session route"
        assert vis("starid") and vis("btnFetchAll") and not vis("btnSelectPerFrameFolder") and not vis("btnConvert")
        assert p.locator("#btnConvert").is_disabled()
        snap("01-target-empty-1440")
        p.locator("#starid").fill("W UMa")
        # Browser fixture simulates a verified catalogue response; original
        # validation, CSV processing and charts are unmodified. NO observation uploads.
        if vis("obscode"):p.locator("#obscode").fill("TEST")
        fixture=[{"name":f"frame_{i}.csv","text":csv_fixture(i)} for i in range(8)]
        p.evaluate("""files=>{window.__sessionFixture={files,calls:0};window.pywebview={api:{...window.pywebview?.api,
            backend_choose_csv_folder:async()=>{window.__sessionFixture.calls++;return {ok:true,files}},
            backend_choose_fits_folder:async()=>({ok:true,folder:'public-S50-RAW'}),
            backend_analyze_fits_folder:async()=>window.__publicFitsResult,
            save_store_item:async()=>true
          }};const $=id=>document.getElementById(id);$('ra').value='145.939';$('dec').value='55.953';
          Object.assign(window.STATE,{catalogStarName:'W UMa',catalogRa:145.939,catalogDec:55.953,simbadCatalogLoaded:true,isConversionBlockedByMismatch:false});
        }""",fixture)
        click("btnModeExportAavso")
        click("uxSessionNext");p.wait_for_function("window.AstroLabUXSession.currentStep===1")
        assert vis("btnSelectPerFrameFolder") and not vis("btnFetchAll")
        snap("02-source-empty-1440")
        click("btnSelectPerFrameFolder")
        p.wait_for_function("window.__sessionFixture.calls===1 && window.getAstroLabScientificDatasetState().source==='seestar_per_frame'")
        for _ in range(3):
            top=p.evaluate("""()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal']].filter(([id])=>document.getElementById(id)?.classList.contains('open')).at(-1)""")
            if not top:break
            click(top[1]);p.locator("#"+top[0]).wait_for(state="hidden")
        assert p.locator("#selectedFileNameText").inner_text().strip()
        stage(1);snap("03-source-loaded-1440")
        stage(2);assert vis("previewCard") and not vis("btnConvert") and not vis("lightCurveCard")
        assert vis("chkCalcAirmass")
        assert p.locator("#previewTable tr").count()>1
        assert p.locator("#previewTable th").first.evaluate("""e=>{const r=document.createRange();r.selectNodeContents(e);return r.getClientRects().length===1&&getComputedStyle(e).whiteSpace==='nowrap'}""")
        assert p.locator("#previewTable tbody td").first.evaluate("e=>getComputedStyle(e).whiteSpace==='nowrap'")
        assert p.locator("#previewCard").evaluate("e=>e.scrollWidth>=e.clientWidth&&['auto','scroll'].includes(getComputedStyle(e).overflowX)")
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+2"),"Comparison table overflow must be local, not horizontal whole-page scroll"
        snap("04-quality-loaded-1440")
        stage(3);assert vis("lightCurveCard") and vis("starImageBox") and not vis("previewTable") and not vis("btnConvert")
        assert p.locator("#lightCurveCanvas").evaluate("(e)=>e.width>0&&e.height>0")
        snap("05-graph-loaded-1440")
        stage(4);assert vis("btnConvert") and vis("accDiffLogSection") and not vis("btnFetchAll")
        gate=p.locator("#btnConvert").is_disabled()
        snap("06-export-loaded-1440")
        stage(0);assert p.locator("#starid").input_value()=="W UMa"
        stage(4);assert p.locator("#btnConvert").is_disabled()==gate
        click("uxNav-radar");click("uxNav-session")
        assert p.locator("#starid").input_value()=="W UMa"
        assert p.locator("#btnConvert").is_disabled()==gate
        check("actual synthetic CSV source→quality→curves→export (no save or WebObs), original gate/state retained")
        # Loaded CSV: only matching source buttons; return to target, change
        # mode explicitly, dismiss replacement, then test sidebar transfer.
        stage(1);before=p.evaluate("window.getAstroLabScientificDatasetState()")
        assert not vis("btnProSelectFitsFolder") and p.locator("#uxSessionChooseFitsFolder").count()==0
        stage(0);click("btnModeProFits");stage(1)
        assert vis("btnProSelectFitsFolder") and not vis("btnSelectPerFrameFolder")
        p.once("dialog",lambda d:d.dismiss());click("btnProSelectFitsFolder")
        assert p.evaluate("window.getAstroLabScientificDatasetState()")==before
        stage(0);click("btnModeExportAavso")
        before=p.evaluate("window.getAstroLabScientificDatasetState()")
        p.once("dialog",lambda d:d.dismiss());click("uxNav-fits")
        assert p.evaluate("window.AstroLabUXShell.currentRoute")== "session"
        assert p.evaluate("window.getAstroLabScientificDatasetState()")==before
        p.once("dialog",lambda d:d.accept());click("uxNav-fits")
        p.wait_for_function("document.body.classList.contains('astrolab-pro-fits')")
        assert p.locator("#uxFitsActivate").count()==0 and vis("btnProSelectFitsFolder")
        snap("07-fits-active-with-csv-state-1440")
        click("uxFitsSession");p.wait_for_function("window.AstroLabUXShell.currentRoute==='session'")
        after=p.evaluate("window.getAstroLabScientificDatasetState()")
        assert after["source"]==before["source"] and after["generation"]==before["generation"]
        assert p.locator("#starid").input_value()=="W UMa"
        check("standalone FITS confirmation preserves mode on cancel, source/generation on accept")
        # Basic/PRO are presentation preferences, not conversion allowances.
        stage(0)
        click("btnModeProFits")
        p.wait_for_function("document.body.classList.contains('astrolab-pro-fits')")
        assert window_route(p)=="session","PRO must remain inside observation workflow"
        # The public archive is MW Cam, not the preceding synthetic W UMa.
        # Enter the matching target through the actual target field without
        # asserting a catalogue verification (all network is blocked).
        if public:
            p.locator("#starid").fill("MW Cam")
            assert p.locator("#starid").input_value()=="MW Cam"
        stage(1);assert vis("btnProSelectFitsFolder")
        assert vis("uxSessionFitsParams") and not p.locator("#uxSessionFitsParams").evaluate("e=>e.open")
        p.locator("#uxSessionFitsParams > summary").click()
        assert vis("proFitsAduCeiling") and vis("proFitsApertureMult")
        snap("07-pro-source-advanced-1440")
        # A previous CSV session still exists here: it is not a genuinely
        # empty source. The separate common Classic/UX regression verifies the
        # real initial chooser, and this cross-mode path must never claim a
        # processed-zero FITS result before any actual FITS analysis.
        stage(2)
        assert not p.locator("#previewEmptyState").get_attribute("data-fits-no-measurements-count")
        assert not p.evaluate("!!window.AstroLabProFits._getState().result?.ok")
        assert not vis("btnProDirectConvertAavso") or p.locator("#btnProDirectConvertAavso").is_disabled()
        stage(1)
        if public:
            p.evaluate("result=>{window.__publicFitsResult=result}",public)
            p.locator("#chkProIgnoreCsv").check()
            p.locator("#chkProUseVspWcs").uncheck()
            click_fits_allow_replacement()
            p.wait_for_function("window.AstroLabProFits?._getState?.()?.previewFrames?.length===5",timeout=30000)
            stage(2);assert vis("proFitsPlayerBox") and vis("btnProReanalyzeFits")
            assert p.locator("#proFitsCanvas").evaluate("(e)=>e.width>0&&e.height>0")
            assert p.locator("#starid").input_value()=="MW Cam"
            assert "MW Cam" in p.locator("#proFitsStatusBanner").inner_text()
            assert p.evaluate("window.AstroLabProFits._getState().result.frames_measured===0")
            p.wait_for_function("document.querySelector('#previewEmptyState').dataset.fitsNoMeasurementsCount==='5'")
            assert vis("previewEmptyTitle") and vis("previewEmptyDesc")
            assert "5" in p.locator("#previewEmptyTitle").inner_text() and "Надёжных измерений нет" in p.locator("#previewEmptyTitle").inner_text()
            assert vis("btnEmptyStateSelectCsv")
            snap("08-pro-quality-real-S50-1440")
            no_measurement_titles=[]
            for lang in LANGS:
                click("uxNav-settings")
                if not vis("langSelect"):click("uxsSettingsTab-profile")
                p.locator("#langSelect").select_option(lang)
                p.wait_for_function("(l)=>document.documentElement.lang===l",arg=lang)
                click("uxNav-session");stage(2)
                assert vis("previewEmptyTitle") and p.locator("#previewEmptyState").get_attribute("data-fits-no-measurements-count")=="5"
                txt=p.locator("#previewEmptyTitle").inner_text()
                assert "5" in txt and "{n}" not in txt
                assert vis("previewEmptyDesc") and vis("btnEmptyStateSelectCsv")
                no_measurement_titles.append(txt)
            assert len(set(no_measurement_titles))==8
            click("uxNav-settings")
            if not vis("langSelect"):click("uxsSettingsTab-profile")
            p.locator("#langSelect").select_option("ru");click("uxNav-session");stage(4)
            assert p.locator("#btnProDirectConvertAavso").is_disabled()
            check("real pinned public S50 FITS: MW Cam selected and status matches, 5 frames, no verified calibration; quality preview and scientific gate preserved")
        else:results.append("NOT_RUN public FITS (no archive supplied)")
        # A separate, explicitly synthetic native bridge result with measured
        # lab points verifies that the 0-measurements notice clears on success.
        # Nothing here is a real observation or a scientifically valid export.
        stage(0);p.locator("#starid").fill("W UMa")
        p.evaluate("""()=>{
          const c=document.createElement('canvas');c.width=128;c.height=128;
          const x=c.getContext('2d');x.fillStyle='#111';x.fillRect(0,0,128,128);x.fillStyle='#fff';x.fillRect(64,64,3,3);
          const frames=Array.from({length:3},(_,i)=>({index:i,filename:'synthetic_'+i+'.fit',jd_mid:2461360.493+i*.01,mag:7.8+i*.1,merr:.02,filter:'TG',preview_jpeg:c.toDataURL(),registration_reference:'synthetic_0.fit',frame_shape:[128,128],r_ap_px:4,peak_adu:3000,rejected:false,overlay_stars:[],detected_stars:[],registration:{matrix:[1,0,0,1,0,0]}}));
          const header='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Source,JD Mid,Band,MTYPE,TRANS,Export Eligible';
          const rows=frames.map(f=>['W UMa','Non-reference star','145.939','55.953','3','/',f.mag.toFixed(6),'0.02','100','100','20s','2026.11.15 23:50:00',f.jd_mid-.000115741,'','2026.11.15 23:50:20',f.jd_mid+.000115741,'','true','20','FITS_RELATIVE',f.jd_mid.toFixed(6),'TG','STD','NO','NO'].join(','));
          window.__publicFitsResult={ok:true,meta:{object:'W UMa'},frames_read:3,frames_measured:3,exportable_count:0,aavso_eligible:false,rejection_summary:{},frames,csv_text:header+'\\n'+rows.join('\\n')+'\\n',bin_minutes:0};
        }""")
        stage(1);click_fits_allow_replacement()
        p.wait_for_function("window.AstroLabProFits._getState().result?.frames_measured===3")
        stage(2);p.wait_for_function("!document.querySelector('#previewEmptyState').dataset.fitsNoMeasurementsCount")
        assert vis("previewTable") and not vis("previewEmptyTitle")
        assert p.locator("#previewTable tbody tr").count()>0
        snap("08b-pro-quality-synthetic-measured-1440")
        stage(4);assert p.locator("#btnProDirectConvertAavso").is_disabled()
        check("separate synthetic 3-measurement lab result clears processed-empty notice; comparison table restored, export remains locked")
        # All original controls remain one DOM node after route exit and back.
        click("uxNav-fits")
        assert p.locator("#proFitsAduCeiling").count()==1
        assert p.locator("#proFitsAduCeiling").evaluate("el=>el.closest('.pro-fits-params-grid').parentElement.id==='proFitsStudioPanel'")
        # Lab-only scenario: a mode transfer requires confirmation while data exist.
        click("btnModeLabOnly")
        p.wait_for_function("document.body.classList.contains('astrolab-lab-only')&&window.AstroLabUXShell.currentRoute==='session'")
        p.once("dialog",lambda d:d.dismiss());click("uxNav-fits")
        assert p.evaluate("document.body.classList.contains('astrolab-lab-only')")
        p.once("dialog",lambda d:d.accept());click("uxNav-fits")
        p.wait_for_function("document.body.classList.contains('astrolab-pro-fits')")
        assert vis("btnProSelectFitsFolder") and p.locator("#uxFitsActivate").count()==0
        check("confirmed standalone FITS entry reveals original tools; cancel retains Lab")
        click("uxNav-settings")
        headings=[]
        for lang in LANGS:
            p.locator("#langSelect").select_option(lang)
            p.wait_for_function("(l)=>document.documentElement.lang===l",arg=lang)
            click("uxNav-session");stage(0)
            headings.append(p.locator("#uxSessionStageHeading").inner_text().strip())
            assert p.locator("#uxSessionStageDescription").inner_text().strip()
            click("uxNav-settings")
        assert len(set(headings))==8
        check("8 live localized headings, original control identity after navigation")
        assert p.evaluate("()=>{const ids=[...document.querySelectorAll('[id]')].map(e=>e.id);return ids.length===new Set(ids).size}")
        click("uxNav-session");stage(0)
        p.set_viewport_size({"width":1366,"height":768});snap("09-target-1366")
        p.set_viewport_size({"width":390,"height":844});snap("10-target-390")
        assert p.locator("#uxSessionWorkspace").evaluate("e=>e.scrollWidth<=e.clientWidth+2")
        assert not errors,errors
        ctx.close();browser.close()
        # Write while the temporary evidence directory still exists. With no
        # explicit --screenshots path, all evidence is removed on context exit.
        (out/"session-workflow-report.json").write_text(json.dumps({"results":results,"page_errors":errors,"external_network":"aborted from browser"},ensure_ascii=False,indent=2))
    print("OBSERVATION_WORKFLOW_PASS",json.dumps(results,ensure_ascii=False))
def window_route(page):return page.evaluate("window.AstroLabUXShell.currentRoute")
if __name__=="__main__":main()
