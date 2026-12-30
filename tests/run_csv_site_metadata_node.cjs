/* Dependency-free execution of the actual CSV metadata parser and all 8 locale packs. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const engine=process.argv[2]||path.join(__dirname,'..','Source_and_Build','pwa_mobile_and_electron','astrolab_engine_bridge.js');
const src=fs.readFileSync(engine,'utf8'),i=src.indexOf('  const CSV_SITE_I18N = {'),j=src.indexOf('  const SITE_PROFILES_KEY =',i);assert(i>=0&&j>i);
let lang='en';const c=vm.createContext({window:{AstroLabUX:{lang:()=>lang}}});vm.runInContext(src.slice(i,j)+'window.parse=parseCsvSiteCoordinates;window.batch=parseCsvSiteMetadata;window.text=csvSiteText;',c);
const parse=c.window.parse;
for(const [raw,lat,lon] of [
 ['SITELAT=0\nSITELONG=0',0,0],['#OBS_LAT: -90\n#OBS_LON: 180',-90,180],['LATITUDE=90; LONGITUDE=-180',90,-180],['SITELAT=56.13,SITELONG=47.25',56.13,47.25],['SITELAT=+.5 SITELON=-.25',.5,-.25],['#SITELAT="12.5"\n#SITELONG=\'-23.4\'',12.5,-23.4],['SITELAT=1e1\nSITELONG=-2.5e1',10,-25],['SITELAT=10\nSITELONG=20\nOBS_LAT=10.0\nOBS_LON=20',10,20]]){
 const x=parse(raw);assert.equal(x.state,'valid',raw);assert.equal(x.lat,lat,raw);assert.equal(x.lon,lon,raw);
}
for(const raw of ['SITELAT=91\nSITELONG=181','SITELAT=90.0001\nSITELONG=0','SITELAT=0\nSITELONG=-180.0001','SITELAT=12.5abc\nSITELONG=25','SITELAT=12.5,6\nSITELONG=25','SITELAT=1e309\nSITELONG=25','SITELAT=0x10\nSITELONG=25','SITELAT=NaN\nSITELONG=25','SITELAT=12\nSITELONG=Infinity','SITELAT=0','SITELONG=0','SITELAT=0\nSITELONG=','SITELAT=\nSITELONG=0','SITELAT 12','SITELAT','SITELAT=10\nSITELONG=20\nOBS_LAT=11','SITELAT=10\nSITELAT=bad\nSITELONG=20','SITELAT=12.3.4\nSITELONG=20','SITELAT=1_2\nSITELONG=20','SITELAT=12SITELONG=20','SITELAT=17°\nSITELONG=20'])assert.equal(parse(raw).state,'invalid',raw);
assert.equal(parse('Name,Type,RA,DEC\nW UMa,Non-reference star,123,45').state,'none');
const batch=c.window.batch;
assert.equal(batch(['SITELAT=0\nSITELONG=0','SITELAT=0\nSITELONG=0','Name,RA']).state,'valid');
assert.equal(batch(['SITELAT=0','SITELONG=0']).state,'invalid','partial pairs from different files must not be joined');
assert.equal(batch(['SITELAT=0\nSITELONG=0','SITELAT=1\nSITELONG=0']).state,'invalid','conflicting frame sites require manual selection');
assert.equal(batch(['Name,RA','Name,DEC']).state,'none');
const found=new Set(),invalid=new Set(),names=new Set(),manual=new Set();for(lang of ['en','ru','es','de','fr','cs','zh','ber']){for(const [set,k] of [[found,'found'],[invalid,'invalid'],[names,'name'],[manual,'manual']]){const value=c.window.text(k);assert(value&&value.length);set.add(value);}assert(c.window.text('found').includes('{lat}')&&c.window.text('found').includes('{lon}'));}assert.equal(found.size,8);assert.equal(invalid.size,8);assert.equal(names.size,8);assert.equal(manual.size,8);
console.log('CSV_SITE_METADATA_NODE_PASS (strict complete pair, bounds, zero, conflict, malformed/partial/nonfinite, 8 localized packs)');
