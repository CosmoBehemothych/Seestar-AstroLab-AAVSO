#!/usr/bin/env python3
"""Regression of production historical weather parsing. Node only; network fully mocked.
A real zero is a reading; null/missing/invalid values must not become zero.
"""
import os
from pathlib import Path
import subprocess

ROOT=Path(os.environ.get('ASTROLAB_CHECKOUT',str(Path(__file__).resolve().parents[1])))
ENGINE=ROOT/'Source_and_Build/pwa_mobile_and_electron/astrolab_engine_bridge.js'


def main():
    source=ENGINE.read_text(encoding='utf-8')
    begin=source.index('    async function fetchHistoricalWeatherForSession(site, meta)')
    end=source.index('    function hide()',begin)
    actual_function=source[begin:end]
    script=r'''
const assert = require('node:assert/strict');
const _weatherCache = {};
const _isoDate = d => d.toISOString().slice(0,10);
let hourly, responseMode='ok', urlLog=[];
global.fetch=async (url)=>{
  urlLog.push(url);
  if(responseMode==='network') throw new Error('test network outage');
  if(responseMode==='http') return {ok:false,status:503};
  return {ok:true,json:async()=>responseMode==='malformed'?{}:{hourly}};
};
'''+actual_function+r'''
(async()=>{
  const time=['2024-01-02T03:00','2024-01-02T04:00','2024-01-02T05:00','2024-01-02T06:00'];
  const meta={startDate:new Date('2024-01-02T03:00Z'),endDate:new Date('2024-01-02T06:00Z'),ageHours:240};
  let index=0;
  const at=(data,mode='ok',age=240)=>{
    hourly=data; responseMode=mode;
    return fetchHistoricalWeatherForSession({lat:51+(++index)/10,lon:0},{...meta,ageHours:age});
  };
  const unknown=await at({time,cloud_cover:[null,null,null,null],cloud_cover_high:null,relative_humidity_2m:[],wind_speed_10m:[undefined,null],wind_gusts_10m:[null]});
  assert.deepEqual(unknown,{cloudCover:null,cloudHigh:null,humidity:null,windKmh:null,windGustsKmh:null,source:'Open-Meteo Archive (ERA5)'});
  console.log('HISTORICAL_ALL_UNKNOWN_PASS');
  const mixed=await at({time,cloud_cover:[null,50,100,null],cloud_cover_high:[10,null,20,30],relative_humidity_2m:[null,50,null,70],wind_speed_10m:[null,20,0,null],wind_gusts_10m:[40,null,20,null]});
  assert.equal(mixed.cloudCover,75);assert.equal(mixed.cloudHigh,20);assert.equal(mixed.humidity,60);assert.equal(mixed.windKmh,10);assert.equal(mixed.windGustsKmh,30);
  console.log('HISTORICAL_MIXED_VALID_PASS');
  const zero=await at({time,cloud_cover:[0,null,0,null],cloud_cover_high:[0],relative_humidity_2m:[0,0],wind_speed_10m:[0],wind_gusts_10m:[0,0,0,0]});
  assert.deepEqual(zero,{cloudCover:0,cloudHigh:0,humidity:0,windKmh:0,windGustsKmh:0,source:'Open-Meteo Archive (ERA5)'});
  console.log('HISTORICAL_REAL_ZERO_PASS');
  const invalid=await at({time,cloud_cover:['',false,'25',{}],cloud_cover_high:[NaN,Infinity,-Infinity,null],relative_humidity_2m:'50',wind_speed_10m:{0:7,1:11}});
  assert.deepEqual(invalid,unknown);
  console.log('HISTORICAL_MISSING_INVALID_PASS');
  const forecast=await at({time,cloud_cover:[null,80,0,null],wind_speed_10m:[null,10,20,null]},'ok',24);
  assert.equal(forecast.source,'Open-Meteo Forecast (past_days)');assert.equal(forecast.cloudCover,40);assert.equal(forecast.windKmh,15);assert.equal(forecast.humidity,null);
  assert.ok(urlLog.at(-1).startsWith('https://api.open-meteo.com/v1/forecast?'));
  console.log('HISTORICAL_FORECAST_SAME_NULL_RULE_PASS');
  assert.equal(await at({time:['2024-02-01T00:00'],cloud_cover:[0]}),null);
  assert.equal(await at({time:[]}),null);
  assert.equal(await at({time,cloud_cover:[20]},'malformed'),null);
  assert.equal(await at({time,cloud_cover:[20]},'http'),null);
  assert.equal(await at({time,cloud_cover:[20]},'network'),null);
  console.log('HISTORICAL_MISSING_INTERVAL_AND_OUTAGE_PASS');
  console.log('HISTORICAL_WEATHER_ALL_PASS');
})().catch(err=>{console.error(err);process.exitCode=1;});
'''
    result=subprocess.run(['node','-e',script],capture_output=True,text=True)
    print(result.stdout,end='')
    if result.returncode:
        print(result.stderr,end='')
        raise SystemExit(result.returncode)


if __name__=='__main__':
    main()
