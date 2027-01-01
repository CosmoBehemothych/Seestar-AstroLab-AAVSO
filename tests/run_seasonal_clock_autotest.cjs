'use strict';
const assert=require('node:assert/strict');
const {isSeason,seasonForDate,localSeasonYear,sampleAt,crossingYear,delayFor}=require('../Source_and_Build/pwa_mobile_and_electron/astrolab_ux_seasonal.js');
const d=(y,m,day,h=12,min=0,s=0,ms=0)=>new Date(y,m-1,day,h,min,s,ms);
const at=(y,m,day,h,min,s,ms,mono,visible=true)=>sampleAt(+d(y,m,day,h,min,s,ms),mono,visible);
const a=at(2026,12,31,23,59,59,850,1000), b=at(2027,1,1,0,0,0,30,1180);
const rows=[]; function check(n,fn){fn();rows.push(n);}
check('season-boundaries',()=>{
  for(const [year,month,day,hour,min,sec,ms,expected] of [
    [2026,11,30,23,59,59,999,'autumn'],[2026,12,1,0,0,0,0,'winter'],
    [2026,12,31,23,59,59,999,'winter'],[2027,1,1,0,0,0,0,'winter'],
    [2027,1,15,12,0,0,0,'winter'],[2027,1,16,0,0,0,0,'winter'],
    [2027,2,28,23,59,59,999,'winter'],[2027,3,1,0,0,0,0,'spring'],
    [2027,5,31,23,59,59,999,'spring'],[2027,6,1,0,0,0,0,'summer'],
    [2027,8,31,23,59,59,999,'summer'],[2027,9,1,0,0,0,0,'autumn'],
    [2027,11,30,23,59,59,999,'autumn'],[2027,12,1,0,0,0,0,'winter'],
    [2028,2,28,23,59,59,999,'winter'],[2028,2,29,0,0,0,0,'winter'],
    [2028,2,29,23,59,59,999,'winter'],[2028,3,1,0,0,0,0,'spring'],
    [2028,5,31,23,59,59,999,'spring'],[2028,6,1,0,0,0,0,'summer']
  ]){const date=d(year,month,day,hour,min,sec,ms);assert.equal(seasonForDate(date),expected);assert.equal(isSeason(date),expected==='winter');}
  assert.equal(seasonForDate(new Date(NaN)),null);assert.equal(seasonForDate(null),null);
  assert.equal(isSeason(new Date(NaN)),false);assert.equal(isSeason(null),false);
});
check('boundary-scheduler',()=>{
  assert.equal(delayFor(+d(2027,2,28,23,59,59,750)),275);
  assert.equal(delayFor(+d(2028,2,29,23,59,59,750)),275);
  assert.equal(delayFor(+d(2027,5,31,23,59,59,650)),375);
  assert.equal(delayFor(+d(2027,8,31,23,59,59,650)),375);
  assert.equal(delayFor(+d(2027,11,30,23,59,59,650)),375);
  assert.equal(delayFor(+d(2027,1,15,23,59,59,750)),60000);
  assert.equal(delayFor(+d(2027,3,1,0,0,0,10)),60000);
});
check('year-dynamic',()=>{
  assert.equal(localSeasonYear(d(2026,12,15)),'2026–2027');
  assert.equal(localSeasonYear(d(2027,1,15)),'2026–2027');
  assert.equal(localSeasonYear(d(2027,2,28)),'2026–2027');
  assert.equal(localSeasonYear(d(2028,2,29)),'2027–2028');
  assert.equal(localSeasonYear(d(2030,12,1)),'2030–2031');
});
check('local-continuous-crossing',()=>assert.equal(crossingYear(a,b),2027));
check('legacy-disable-input-ignored',()=>assert.equal(crossingYear(a,b,{enabled:false}),2027));
check('once-per-year',()=>{assert.equal(crossingYear(a,b,{lastYear:2027}),null);assert.equal(crossingYear(a,b,{lastYear:2028}),null);});
check('different-future-year',()=>assert.equal(crossingYear(at(2027,12,31,23,59,59,950,5000),at(2028,1,1,0,0,0,40,5090),{lastYear:2027}),2028));
check('opened-late-or-after-midnight',()=>{assert.equal(crossingYear(null,b),null);assert.equal(crossingYear(b,at(2027,1,1,0,0,0,120,1270)),null);assert.equal(crossingYear(a,at(2027,1,1,0,0,3,200,4350)),null);});
check('sleep-wall-jump',()=>assert.equal(crossingYear(at(2026,12,31,23,0,0,0,1000),b),null));
check('monotonic-sleep',()=>assert.equal(crossingYear(a,{...b,mono:1000+120000}),null));
check('clock-adjustment',()=>{assert.equal(crossingYear(a,{...b,mono:1002}),null);assert.equal(crossingYear(a,{...b,offset:b.offset+60}),null);assert.equal(crossingYear(a,b,{quarantineUntil:b.mono+500}),null);});
check('hidden-and-resume',()=>{assert.equal(crossingYear({...a,visible:false},b),null);assert.equal(crossingYear(a,{...b,visible:false}),null);assert.equal(crossingYear({...a,visible:false},{...b,visible:false}),2027);});
check('normal-midnight-not-new-year',()=>assert.equal(crossingYear(at(2026,12,30,23,59,59,900,20),at(2026,12,31,0,0,0,20,140)),null));
check('polling-cadence',()=>{assert.equal(delayFor(+d(2026,12,31,23,59,59,900)),100);assert.equal(delayFor(+d(2026,12,20)),60000);assert.equal(delayFor(+d(2026,12,31,23,59,59,900),'off'),100);assert.ok(delayFor(+d(2026,12,31,23,59,55,0),'auto',false)>=100);});
console.log(JSON.stringify({tz:Intl.DateTimeFormat().resolvedOptions().timeZone,cases:rows.length,result:'PASS',rows}));

// Additional executable media-lifecycle test in the same mandatory CI step.
require('./run_seasonal_home_only_dom_autotest.cjs');
