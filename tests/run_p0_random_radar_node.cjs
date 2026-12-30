// Actual function extracted from app, with only catalog/DOM/scope dependencies stubbed.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const src=fs.readFileSync('Source_and_Build/pwa_mobile_and_electron/astrolab_engine_bridge.js','utf8');
const a=src.indexOf('function getShuffledUrgentStarsPool('),b=src.indexOf('function runUniverseLuckGachaSpin()',a);
const legitimate={star:'W UMa',ra:145.93946,dec:55.95253,auid:'000-BBQ-676',chart:'',kname:'',kmag:''};
const fakeCard={getAttribute:key=>key==='data-v6-star'?'ORPHAN NOT IN CATALOGUE':null};
const ctx={window:{AAVSO_URGENT_CATALOGUE:[legitimate]},document:{querySelectorAll:()=>[fakeCard],getElementById:()=>null,querySelector:()=>null},Math};
vm.runInNewContext(src.slice(a,b)+'\nwindow.pick=getShuffledUrgentStarsPool;',ctx);
const pool=ctx.window.pick('S50');assert.equal(pool.length,1);assert.equal(pool[0].star,'W UMa');assert.equal(pool[0].ra,145.93946);
ctx.window.AAVSO_URGENT_CATALOGUE=[];assert.equal(ctx.window.pick('S50').length,0);
console.log('P0_RANDOM_RADAR_ORPHAN_NO_FABRICATED_POSITION_OR_CHART_PASS');
