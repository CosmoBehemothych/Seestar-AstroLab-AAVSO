#!/usr/bin/env python3
"""Offline exact frontend scientific layer/metadata contract (independent browser journey in QA)."""
from pathlib import Path
import subprocess,sys
p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/astrolab_engine_bridge.js'
node=r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert');const code=fs.readFileSync(process.argv[1],'utf8');
const elements={},element=id=>elements[id]||(elements[id]={value:'',checked:true,style:{display:'none'},dataset:{},hidden:true,textContent:'',innerHTML:'',addEventListener(){},setAttribute(){},querySelectorAll(){return[]},classList:{contains:()=>true,remove(){}}});
const ctx={window:{},document:{querySelector:()=>null,getElementById:id=>['fullPageLightCurveCanvas','fullPageLcScrollContainer','fullPageLcInnerWrap','btnCloseLcAnalysisPanel','btnApplyDetectedPhaseFold'].includes(id)?null:element(id)},currentLang:'en',t:k=>k,lcText:(k)=>k,escapeHtml:s=>String(s),AAVSO_URGENT_CATALOGUE:[],console};
ctx.window.AstroLabUX={lang:()=>ctx.currentLang};ctx.window.renderFullPageScrollableChart=()=>{};
function part(start,end){const a=code.indexOf(start),b=code.indexOf(end,a);assert(a>=0&&b>a);return code.slice(a,b)}
// Load the exact upper-limit helpers, including visible() and actual marker drawing.
vm.runInNewContext(part('function drawSourceMarker(','function drawSmoothSessionCurve(')+part('const UPPER_LIMIT_I18N =','const STATE_CURVES ='),ctx);
ctx.sameStar=(a,b)=>a===b;ctx.normStarKey=a=>String(a||"").toLowerCase();
vm.runInNewContext(part('function chartKnownStar(','  // Полный сброс состояния обоих графиков'),ctx);
vm.runInNewContext(part('function chartBandValue(','function parseCurrentCsvPoints('),ctx);
vm.runInNewContext(part('const AstroLabLightCurveLab = (function()','  document.getElementById("btnRunLightCurveAnalysis")?.addEventListener'),ctx);
const Lab=ctx.window.AstroLabLightCurveLab;const run=()=>ctx.window.runFullPageLightCurveAnalysis();
const raw=(n,base,band='TG',mtype='STD',ts='JD_UTC')=>Array.from({length:n},(_,i)=>({star:'W UMa',jd:base+i*.0173,mag:10+.1*Math.sin(i),merr:.02,band,mtype,time_scale:ts,obscode:'A',source:'fixture'}));
const own=raw(10,2460000),other=raw(20,2460001),history=raw(4,2459999),remote=raw(4,2461000);let cur=own,past=[];const sc=ctx.window._STATE_CURVES={star:'W UMa',fullPageMode:'aavso_combined',aavsoHasEnoughData:true,aavsoOtherPoints:other,aavsoUserPoints:remote,aavsoOtherUpperLimits:[],aavsoUserUpperLimits:[]};ctx.STATE_CURVES=sc;ctx.window.parseCurrentCsvPoints=()=>cur;ctx.window.getPastConvertedPointsExcludingCurrent=()=>past;
element('starid').value='W UMa';element('fpBandFilterSelect').value='TG';element('fpBinningSelect').value='0';element('chkFpSigmaClip').checked=false;
const o=element('chkAavsoWidgetOthers'),u=element('chkAavsoWidgetUser');
for(const [a,b,n] of [[true,true,30],[false,true,10],[true,false,20],[false,false,0]]){o.checked=a;u.checked=b;const r=run();assert.equal(r.count,n);assert.equal(r.selection.rawCount,n);assert.equal(r.selection.filteredCount,n);if(n)assert(r.selection.jdMax<2461000);else assert.equal(r.selection.usedCount,0);assert(element('lcAnalysisResultPanel').innerHTML.includes('lcAnalysisLayerScope'));}
o.checked=true;u.checked=true;sc.aavsoOtherPoints=[...other,{...other[0],mag:42,upper_limit:true}];sc.aavsoOtherUpperLimits=[{...other[0],mag:42,upper_limit:true}];assert.equal(ctx.window.AstroLabUpperLimits.visible('dssFallbackCanvas').length,1);assert.equal(run().count,30);o.checked=false;assert.equal(ctx.window.AstroLabUpperLimits.visible('dssFallbackCanvas').length,0);assert.equal(run().count,10);o.checked=true;sc.aavsoOtherUpperLimits=[];
sc.fullPageMode='user_only';past=history;const c=element('chkLayerCurrentSession'),h=element('chkLayerLocalHistory');
for(const [a,b,n] of [[true,true,14],[true,false,10],[false,true,4],[false,false,0]]){c.checked=a;h.checked=b;assert.equal(run().count,n)}
// Archive getter preserves explicit stored metadata, leaves absent metadata unknown; original stored rows unchanged, dedup still applies.
// The actual renderer helpers are already loaded above, including the stateful magnitude-scale selector.
ctx.sameStar=(a,b)=>a===b;const archived=[{...history[0],mtype:'DIF',time_scale:'HJD_TT'},{...history[1],band:undefined,mtype:undefined,time_scale:undefined},own[0]];const before=JSON.stringify(archived);ctx.readLocalConvertedDbSync=()=>({points:archived});
vm.runInNewContext(part('function getPastConvertedPointsExcludingCurrent(','  // Archive is authoritative')+'\nwindow.archiveGetter=getPastConvertedPointsExcludingCurrent;',ctx);
const loaded=ctx.window.archiveGetter('W UMa',own);assert.equal(loaded.length,2);assert.equal(loaded[0].mtype,'DIF');assert.equal(loaded[0].time_scale,'HJD_TT');assert.equal(loaded[1].band,'UNKNOWN');assert.equal(loaded[1].mtype,'UNKNOWN');assert.equal(loaded[1].time_scale,'UNKNOWN');assert.equal(JSON.stringify(archived),before);
// Compatibility checked before clipping / binning. Deliberately extreme conflicting row cannot disappear first.
sc.fullPageMode='aavso_combined';past=[];o.checked=true;u.checked=true;
for(const changed of [{mtype:'DIF'},{time_scale:'HJD_TT'},{time_scale:'UNKNOWN'},{mtype:'UNKNOWN'},{band:'V'}]){
  const incompatible={...own[4],mag:99,...changed},band=changed.band?'ALL':'TG';
  // The scientific core must reject every incompatible raw input even before clipping/binning.
  const direct=Lab.analyze([...own,...other,incompatible],{band,binMinutes:60,sigmaClip:true,requireCompatibleInput:true});
  assert.equal(direct.triggers[0].code,'MIXED_SERIES');assert.equal(direct.count,31);assert(!direct.ok);
  sc.aavsoOtherPoints=[...other,incompatible];element('fpBandFilterSelect').value=band;
  if(changed.mtype){
    // Approved UI: standard/differential/unknown scales are displayed and analyzed separately.
    element('chkFpSigmaClip').checked=false;element('fpBinningSelect').value='0';
    const r=run();assert.equal(r.selection.magnitudeScale,'STD');assert.equal(r.selection.hiddenScaleCount,1);
    assert.equal(r.count,30);assert.equal(r.selection.rawCount,30);assert(!r.selection.incompatible);
    assert(r.selection.usedCount===30);assert(r.selection.jdMax<2461000);
  } else {
    element('chkFpSigmaClip').checked=true;element('fpBinningSelect').value='60';
    const r=run();assert.equal(r.triggers[0].code,'MIXED_SERIES');assert.equal(r.count,31);
    assert.equal(r.selection.usedCount,0);assert(r.selection.incompatible);
    ctx.window._fpPhaseModeActive=true;ctx.window._fpDetectedPeriodDays=4;ctx.window._renderFpPhaseOrTime();assert(!ctx.window._fpPhaseModeActive);assert.equal(ctx.window._fpDetectedPeriodDays,0);
  }
}
// TG filter may legitimately exclude V layer points; same-source numeric formula untouched.
sc.aavsoOtherPoints=[...other,{...other[0],band:'V'}];element('fpBandFilterSelect').value='TG';element('chkFpSigmaClip').checked=false;element('fpBinningSelect').value='0';assert.equal(run().count,30);assert(!run().selection.incompatible);
const periodic=Array.from({length:80},(_,i)=>{const jd=2460100+i*.031+Math.sin(i)*.005;return {...other[0],jd,mag:10+.6*Math.sin(2*Math.PI*(jd-2460100)/.37)}});sc.aavsoOtherPoints=periodic;cur=own.slice(0,5);o.checked=true;u.checked=false;let r=run();assert(r.ls.significant);assert(r.ls.bestPeriodDays>0);ctx.window._fpPhaseModeActive=true;ctx.window._renderFpPhaseOrTime();assert(ctx.window._fpPhaseModeActive);o.checked=false;u.checked=true;ctx.window.refreshFullPageLayerAnalysis();assert(!ctx.window._fpPhaseModeActive);assert.equal(ctx.window._fpDetectedPeriodDays,0);
const langs=['en','ru','es','de','fr','zh','cs','ber'];const localized=langs.map(lang=>{ctx.currentLang=lang;return run().selection.summary});assert.equal(new Set(localized).size,8);
// The math audit wrapper consumes the same base result, never builds its own hidden set.
assert(code.includes('const selection = res.selection;'));assert(code.includes('activeStar:selection?.activeStar || activeStar, res, rawCount'));assert(code.includes('N_after_filters = ${r.count}'));
ctx.window.resetFullPageLayerAnalysis();assert.equal(ctx.window._lastLcAnalysisAudit,null);assert.equal(element('lcAnalysisResultPanel').style.display,'none');
console.log('SELECTED_LAYER_SCOPE_PASS combined 4 / user 4 / hidden remote / upper limits / archive / core compatibility 5 / UI scale isolation 2 / UI compatibility 3 / period toggle / 8 languages / stale audit');
'''
r=subprocess.run(['node','-e',node,str(p)],text=True,capture_output=True);print(r.stdout,end='');assert r.returncode==0,r.stderr
