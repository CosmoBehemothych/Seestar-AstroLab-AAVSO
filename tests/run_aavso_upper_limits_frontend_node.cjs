/* Dependency-free executable regression of real engine helpers + science + phase rendering. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const src=fs.readFileSync(path.join(__dirname,'..','Source_and_Build','pwa_mobile_and_electron','astrolab_engine_bridge.js'),'utf8');
const chunk=(start,end)=>{let i=src.indexOf(start),j=src.indexOf(end,i);assert(i>=0&&j>i,`${start} / ${end}`);return src.slice(i,j);};
let lang='en';const controls={chkAavsoWidgetOthers:{checked:true},chkAavsoWidgetUser:{checked:true},fpBandFilterSelect:{value:'TG'}},texts=[],strokes=[],window={AstroLabUX:{lang:()=>lang},devicePixelRatio:1,jdToUtcFormatted:()=> '2026-01-01'};
const ctx=new Proxy({fillText:s=>texts.push(String(s)),stroke(){strokes.push(this.strokeStyle);}}, {get(obj,k){return k in obj?obj[k]:()=>{};},set(obj,k,v){obj[k]=v;return true;}});
const document={getElementById:id=>controls[id],body:{getAttribute:()=> 'dark'}};
const c=vm.createContext({window,document,Math,Number,String,Array,Set,Map,Boolean,JSON,console,t:k=>k,lcText:(k,args)=>k+JSON.stringify(args)});
vm.runInContext(chunk('  const UPPER_LIMIT_I18N = {','  function normStarKey')+chunk('  function drawSourceMarker(','  function drawSmoothSessionCurve(')+chunk('  const AstroLabLightCurveLab = (function()','  window.AstroLabLightCurveLab = AstroLabLightCurveLab;')+'window.AstroLabLightCurveLab=AstroLabLightCurveLab;',c);
const lab=window.AstroLabLightCurveLab, lim=window.AstroLabUpperLimits, state=window._STATE_CURVES;
const pts=Array.from({length:64},(_,i)=>({jd:2461000+i*0.041,mag:10+0.3*Math.sin(i*0.041*2*Math.PI/0.32),merr:.02,band:'TG',source:'AAVSO_DELIM',mtype:'STD',time_scale:'JD_UTC'}));
const l1={...pts[2],mag:19.1,upper_limit:true,fainterThan:true,merr:null};const l2={...pts[50],mag:22.3,band:'V',upper_limit:true,merr:null};const all=[pts[0],l1,...pts.slice(1,40),l2,...pts.slice(40)];
const json=x=>JSON.stringify(x);const eq=(a,b)=>assert.equal(json(a),json(b));
for(const opts of [{band:'ALL'},{band:'TG',sigmaClip:true},{band:'TG',binMinutes:60,sigmaClip:true}]){eq(lab.preprocessPoints(all,opts),lab.preprocessPoints(pts,opts));eq(lab.analyze(all,opts),lab.analyze(pts,opts));}
eq(lab.estimateExtremum(all),lab.estimateExtremum(pts));eq(lab.computeLombScargle(all),lab.computeLombScargle(pts));eq(lab.computePhotometryMetrics(all),lab.computePhotometryMetrics(pts));const stats=lab.estimateExtremum(pts);eq(lab.computeSingleDip(all,stats),lab.computeSingleDip(pts,stats));assert.equal(lab.analyze([l1,l2],{}).count,0);
assert.equal(lim.isLimit(l1),true);assert.equal(lim.isLimit(pts[0]),false);assert.equal(lim.isLimit({mag:'<14'}),true);assert.equal(lim.label(19.1).includes('19.100'),true);
const labels=new Set();for(lang of ['en','ru','es','de','fr','cs','zh','ber']){labels.add(lim.label());assert(lim.label(19.1).includes('19.100'));}assert.equal(labels.size,8);lang='en';
state.aavsoOtherUpperLimits=lim.normalize([l1,l2]);state.aavsoUserUpperLimits=lim.normalize([{...l1,mag:18.5}]);assert.equal(lim.visible('dssFallbackCanvas').length,3);assert.equal(lim.visible('fullPageLightCurveCanvas').length,2);controls.fpBandFilterSelect.value='V';assert.equal(lim.visible('fullPageLightCurveCanvas').length,1);controls.chkAavsoWidgetOthers.checked=false;assert.equal(lim.visible('dssFallbackCanvas').length,1);
const canvas={id:'fullPageLightCurveCanvas',getContext:()=>ctx};lab.renderPhasePlotCanvas(canvas,all,.32,pts[0].jd,900,450,[l1,l2]);assert.equal(window._lastFullPageScreenPts.length,2,'only matching TG limit repeated in 2 phase cycles');assert(window._lastFullPageScreenPts.every(p=>p.upper_limit&&p.mag===19.1&&p.merr===null));assert(texts.some(x=>x.includes('Fainter-than limits: 1')));assert(texts.some(x=>x.includes('N = 64')));assert(strokes.includes('#d8b4fe'));
console.log('AAVSO_UPPER_LIMITS_FRONTEND_NODE_PASS (8 locales, detection-only numeric invariance, filters, phase markers, no fabricated error)');
