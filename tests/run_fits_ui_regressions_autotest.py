"""Regression: FITS provenance, zero-measurement preview and actual stabilized playback."""
import json
import re
from pathlib import Path
from run_localization_autotest import eval_in_browser

base = Path(__file__).resolve().parents[1] / "Source_and_Build/pwa_mobile_and_electron"
html = (base / "index.html").read_text(encoding="utf-8")
for filename in ("astrolab_styles.css", "astrolab_view_template.js", "astrolab_engine_bridge.js"):
    data = (base / filename).read_text(encoding="utf-8")
    if filename.endswith(".css"):
        html = re.sub(r'<link[^>]+astrolab_styles\.css[^>]*>', lambda _: f"<style>{data}</style>", html)
    else:
        html = re.sub(r'<script[^>]+%s[^>]*></script>' % re.escape(filename), lambda _: f"<script>{data}</script>", html)

js = r"""
(async()=>{
 const $=id=>document.getElementById(id);
 const sleep=ms=>new Promise(r=>setTimeout(r,ms));
 $('splashModal')?.remove();$('btnModeProFits').click();
 document.documentElement.lang="en";
 $('obscode').value="TEST"; $('starid').value="W UMa";
 $('ra').value="145.939";$('dec').value="55.953";
 Object.assign(window.STATE,{catalogStarName:"W UMa",catalogRa:145.939,catalogDec:55.953,simbadCatalogLoaded:true});
 const header="Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Source,JD Mid";
 const row="W Ursae Majoris [LAB/unverified],Non-reference star,145.939,55.953,3,/,8.0370,0.0040,100,100,20s,2026.11.16 00:31:50,2461360.522044,,2026.11.16 00:32:10,2461360.522276,,true,300,FITS_VSP,2461360.522160";
 const csv=header+"\n"+row;
 const frame={index:0,saturated_refs_rejected:0,overlay_stars:[{role:"target",label:"T?",nx:.4,ny:.5}],r_ap_norm:.02,identity_verified:false};
 const frames=[frame,{...frame,index:1,saturated_refs_rejected:3,identity_verified:true,overlay_stars:[{role:"target",label:"W UMa",nx:.5,ny:.5}],registration:{matrix:[1,0,0,1,.1,0]}},{...frame,index:2,saturated_refs_rejected:5,registration:{matrix:[1,0,0,1,.2,0]}}];
 const app=window.AstroLabProFits;
 const res={ok:true,meta:{object:"W Ursae Majoris"},frames_read:3,frames_measured:1,exportable_count:0,aavso_eligible:false,frames,csv_text:csv,export_csv_text:"",median_ellipticity:.123456,avg_sat_refs_rejected:2.345678,median_ck_rms_mag:.0123456,median_merr:.0345678,median_fwhm_arcsec:3.45678,ms_per_frame:321.12345};
 app.renderResult(res);
 const state=app._getState(),hud=$("proFitsHudOverlay"),stab=$("chkProStabilizeAnim"),play=$("btnProAnimPlayPause");
 const out={};
 out.vGuardShared=typeof window.isAstroLabFitsVBlocked==="function"&&!window.isAstroLabFitsVBlocked(res)&&window.isAstroLabFitsVBlocked({frames:[{filter:"V",transformed:true}]});
 const cell=$("previewStarIdCheckCell");
 out.internalName=!window.STATE.isConversionBlockedByMismatch&&cell.textContent.includes("not verified")&&!cell.parentElement.textContent.includes("[LAB/unverified]")&&$("btnProDirectConvertAavso").disabled&&window._exposedCurrentCsvText===csv;
 // Other genuinely different names are not accepted merely because marked laboratory-only.
 app.renderResult({...res,csv_text:csv.replace("W Ursae Majoris","SZ Lyncis")});
 out.realMismatch=window.STATE.isConversionBlockedByMismatch;
 // A raw import is not trusted: the same characters do not grant an internal provenance exception.
 window.clearAstroLabScientificDataset();
 window.previewCsvText(csv,{triggerModal:false});
 out.rawTagMismatch=window.STATE.isConversionBlockedByMismatch;
 app.renderResult({...res,frames_read:113,frames_measured:0,frames:[frame],csv_text:header});
 out.noMeasurements=!window.STATE.isConversionBlockedByMismatch&&$("previewStatus").textContent.includes("113")&&$("previewStatus").textContent.includes("no brightness measurements")&&window.STATE.catalogStarName==="W UMa"&&$("btnProDirectConvertAavso").disabled&&$("criticalMismatchModal").style.display!=="flex";
 app.renderResult(res);
 // A fractional legacy series average is NOT a count of stars on a specific frame.
 const kpi=$("proKpiAdu");
 out.rounded=$("proKpiPrecision").textContent.includes("0.012")&&$("proKpiPrecision").textContent.includes("0.035")&&res.median_merr===.0345678;
 // Stabilization is enabled by default; fixture frame 0 has no registration.
 // Verify the actual initially displayed registered frame before inspecting raw frame 0.
 out.saturatedInitialStabilized=stab.checked&&state.frameIdx===1&&$("proFitsFrameSlider").value==="1"&&kpi.textContent.includes("Saturated comparisons on this frame: 3")&&hud.textContent.includes("Saturated comparisons on this frame: 3")&&kpi.textContent.includes("Comparison count per frame (series): 0–5");
 app.drawFrame(0);
 out.saturatedFirst=state.frameIdx===0&&$("proFitsFrameSlider").value==="0"&&kpi.textContent.includes("Saturated comparisons on this frame: 0")&&hud.textContent.includes("Saturated comparisons on this frame: 0")&&kpi.textContent.includes("Comparison count per frame (series): 0–5")&&!kpi.textContent.includes("2.3")&&res.avg_sat_refs_rejected===2.345678;
 // A new unstabilized result must start at the actual first frame, still with count 0.
 stab.checked=false;stab.dispatchEvent(new Event("change",{bubbles:true}));
 app.renderResult(res);
 out.saturatedInitialUnstabilized=state.frameIdx===0&&$("proFitsFrameSlider").value==="0"&&kpi.textContent.includes("Saturated comparisons on this frame: 0")&&hud.textContent.includes("Saturated comparisons on this frame: 0")&&kpi.textContent.includes("Comparison count per frame (series): 0–5");
 stab.checked=true;stab.dispatchEvent(new Event("change",{bubbles:true}));
 app.drawFrame(1);
 out.saturatedNext=kpi.textContent.includes("Saturated comparisons on this frame: 3")&&hud.textContent.includes("Saturated comparisons on this frame: 3");
 app.openLightbox();
 app.drawFrame(2);
 out.saturatedFull=$("proFitsLightboxHud").textContent.includes("Saturated comparisons on this frame: 5")&&kpi.textContent.includes("Saturated comparisons on this frame: 5");
 app.closeLightbox();
 // Unavailable/legacy counts must show 'unknown', never a false zero or fabricated range.
 app.renderResult({...res,frames:[{...frame,saturated_refs_rejected:null}]});
 out.saturatedUnknown=kpi.textContent.includes("Saturated comparisons on this frame: —")&&kpi.textContent.includes("Comparison count per frame (series): —");
 app.renderResult({...res,frames:[{...frame,saturated_refs_rejected:13},{...frame,index:1,saturated_refs_rejected:13}]});
 out.saturatedSame=kpi.textContent.includes("Saturated comparisons on this frame: 13")&&kpi.textContent.includes("Comparison count per frame (series): 13")&&!kpi.textContent.includes("13–13");
 app.renderResult(res);
 app.drawFrame(0);
 const captions=new Set();
 const langSelect=$("langSelect");
 for(const lang of Array.from(langSelect.options)){
   langSelect.value=lang.value;langSelect.dispatchEvent(new Event("change",{bubbles:true}));await sleep(50);
   captions.add(kpi.textContent);
 }
 langSelect.value="en";langSelect.dispatchEvent(new Event("change",{bubbles:true}));await sleep(50);
 // Check the frame count and series range separately: the range alone also contains ": 0".
 out.saturatedLocalized=captions.size>=8&&state.frameIdx===0&&[...captions].every(s=>{const [current,series]=s.split(" • ");return current?.endsWith(": 0")&&series?.endsWith(": 0–5");});
 // A changed threshold means the prior result remains a previous-analysis count, not a recalculation.
 $("proFitsAduCeiling").dispatchEvent(new Event("change",{bubbles:true}));
 out.saturatedStale=kpi.textContent.includes("Previous analysis")&&$("btnProDirectConvertAavso").disabled;
 app.renderResult(res);
 stab.checked=true;
 app.drawFrame(0);
 out.rawManual=hud.textContent.includes("Raw frame")&&hud.textContent.includes("W Ursae Majoris")&&hud.textContent.includes("not verified");
 app.drawFrame(1);
 out.verified=hud.textContent.includes("W Ursae Majoris")&&hud.textContent.includes("Target position verified");
 app.drawFrame(0);
 play.click();
 let played=[];
 for(let i=0;i<15;i++){await sleep(70);played.push(state.frameIdx);}
 out.stabilized=played.every(x=>x===1||x===2)&&new Set(played).size===2;
 stab.checked=false;stab.dispatchEvent(new Event("change",{bubbles:true}));
 played=[];
 for(let i=0;i<15;i++){await sleep(70);played.push(state.frameIdx);}
 out.unstabilized=played.includes(0);
 play.click();
 app.renderResult({...res,frames:[frame,{...frame,index:1,registration:{matrix:[0,0,0,0,1,1]}}]});
 stab.checked=true;
 play.click();
 out.allUnregistered=!state.playing;
 // Temporarily suspended TG→V. Existing educational text/fields are retained,
 // but must be disabled and never relabel a stale V result as ordinary TG.
 const vFields=["proFitsColorCoeff","proFitsTargetBv","chkProColorValidated"];
 out.vInputsDisabled=vFields.every(id=>$(id)?.disabled===true);
 const note=$("proFitsVTransformRestriction"), reset=$("btnProResetToTG"), languages=$("langSelect");
 out.vExplainVisible=Boolean(note?.textContent&&reset?.textContent);
 const oldLang=languages.value, notes=new Set(), resetLabels=new Set();
 for(const opt of Array.from(languages.options)){
    languages.value=opt.value;languages.dispatchEvent(new Event("change",{bubbles:true}));await sleep(50);
    notes.add(note.textContent);resetLabels.add(reset.textContent);
 }
 languages.value=oldLang;languages.dispatchEvent(new Event("change",{bubbles:true}));await sleep(50);
 out.vLocalized=notes.size>=8&&resetLabels.size>=8&&[...notes].every(t=>t.includes("TG")&&t.includes("V"));
 const staleV={...res,frames:[{...frame,filter:"V",transformed:true}],observation_metadata:[{filter:"V",transformed:true}],export_csv_text:csv,aavso_eligible:true,exportable_count:1};
 app.renderResult(staleV);
 out.staleVNotRelabelled=state.result?.errorCode==="V_TRANSFORM_TEMPORARILY_DISABLED"&&window._exposedCurrentCsvText===""&&$("btnProDirectConvertAavso").disabled&&$("btnConvert").disabled;
 window.registerAstroLabFitsDataset(staleV);
 out.vDatasetRejected=window._exposedCurrentCsvText===""&&$("btnConvert").disabled;
 $("proFitsColorCoeff").value=".2";$("proFitsTargetBv").value=".8";$("chkProColorValidated").checked=true;
 reset.click();
 out.resetToTG=Number($("proFitsColorCoeff").value)===0&&$("proFitsTargetBv").value===""&&!$("chkProColorValidated").checked&&$("btnConvert").disabled&&window._exposedCurrentCsvText==="";
 app.renderResult(res);
 out.tgPreviewPreserved=window._exposedCurrentCsvText===csv;
 return JSON.stringify(out);
})()
"""
result = json.loads(eval_in_browser(html, js, port=9299, await_promise=True, wait_ms=1200))
assert all(result.values()), result
print("FITS_UI_REGRESSIONS_PASS", result)
