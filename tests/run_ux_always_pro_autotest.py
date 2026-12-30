#!/usr/bin/env python3
"""Owner-approved permanent expert presentation, no top toolbar badge or switch.
Actual DOM and UI clicks in every locale. Legacy storage is seeded locally in each isolated context; no network or data export.
"""
import argparse,json,os,pathlib
from playwright.sync_api import sync_playwright
from capture_a9_guide_screens import startup,click,visible,route
ROOT=pathlib.Path(__file__).resolve().parents[1]
LANGS=('ru','en','es','de','fr','zh','cs','ber')
KEY='seestar_ux_v2_detail'

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--ui-root',type=pathlib.Path,default=ROOT/'Source_and_Build/pwa_mobile_and_electron');p.add_argument('--out',type=pathlib.Path);p.add_argument('--screenshots',type=pathlib.Path);a=p.parse_args()
 evidence=[];errors=[]
 with sync_playwright() as pw:
  options={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
  if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):options['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
  b=pw.chromium.launch(**options)
  for i,lang in enumerate(LANGS):
   legacy=('simple','basic','normal','false')[i%4]
   c=b.new_context(viewport={'width':1366,'height':900},locale=lang,reduced_motion='reduce',offline=True,service_workers='block')
   c.add_init_script('''(()=>{const key='seestar_ux_v2_detail';try{if(!localStorage.getItem(key))localStorage.setItem(key,%s);localStorage.setItem('lang',%s);}catch(e){}})()'''%(json.dumps(legacy),json.dumps(lang)))
   page=c.new_page();page.set_default_timeout(12000);page.on('pageerror',lambda e:errors.append([lang,str(e)]));page.goto((a.ui_root.resolve()/'index.html').as_uri()+'?lang='+lang,wait_until='domcontentloaded');startup(page,True,lang)
   def assert_expert():
    s=page.evaluate('''()=>({expert:AstroLabUXGuidance.expert,tag:document.documentElement.dataset.astrolabUxExpert,modeState:AstroLabUXGuidance.modeState,pref:safeGetStorage('seestar_ux_v2_detail'),toolbar:[...document.querySelector('#uxgToolbar').children].map(x=>x.id)})''')
    assert s['expert'] and s['tag']=='true' and s['modeState']['expert'] and s['modeState']['chartAdvancedVisible'],(lang,s)
    assert s['pref']=='expert',(lang,s)
    assert not page.locator('#uxgPro,#uxgBasic,#uxgMode,.uxg-pro-status,.uxg-mode').count(),lang
    assert visible(page,'uxNav-fits') and visible(page,'uxgSearch'),lang
    assert 'uxgSearch' in s['toolbar'] and all(x in ('uxgSearch','uxgTourReplay') for x in s['toolbar']),(lang,s)
    return s
   initial=assert_expert();
   # Restore a legacy desktop/native preference after startup, with an independent fixture.
   page.evaluate("""()=>{window.__SEESTAR_DISK_STORE__.seestar_ux_v2_detail='simple';window.__SEESTAR_DISK_STORE__.seestar_host_counted_this_launch='1';window.dispatchEvent(new CustomEvent('astrolab:store-restored'));}""")
   restored=assert_expert()
   # Exercise shell's discoverability independently of the already migrated preference.
   page.evaluate("document.documentElement.dataset.astrolabUxExpert='false'");page.wait_for_timeout(100);assert visible(page,'uxNav-fits'),lang
   page.evaluate("window.dispatchEvent(new CustomEvent('astrolab:store-restored'))");assert_expert()
   route(page,'session');modes=[]
   for id,klass in (('btnModeProFits','astrolab-pro-fits'),('btnModeLabOnly','astrolab-lab-only'),('btnModeExportAavso',None)):
    click(page,id);page.wait_for_function("id=>document.getElementById(id)?.getAttribute('aria-selected')==='true'",arg=id)
    mode=page.evaluate("()=>({pro:document.body.classList.contains('astrolab-pro-fits'),lab:document.body.classList.contains('astrolab-lab-only')})")
    assert mode=={'pro':klass=='astrolab-pro-fits','lab':klass=='astrolab-lab-only'},(lang,id,mode)
    assert page.locator('#btnConvert').is_disabled(),(lang,id,'no-data scientific export accidentally enabled')
    assert_expert();modes.append({'id':id,**mode})
   route(page,'fits');assert page.locator('#uxFitsActivate').count()==0 and visible(page,'btnProSelectFitsFolder');page.wait_for_function("document.body.classList.contains('astrolab-pro-fits')");assert_expert()
   route(page,'radar');assert page.locator('#v6CollapsibleTypes').evaluate('el=>el.open');assert_expert()
   # Tool search and replay remain actual independent toolbar controls.
   click(page,'uxgSearch');assert page.locator('#uxgSearchDialog').is_visible();page.locator('#uxgSearchInput').fill('fits');assert visible(page,'uxgSearch-fits');click(page,'uxgSearchClose');assert not page.locator('#uxgSearchDialog').is_visible()
   route(page,'session');assert visible(page,'uxgTourReplay');
   if i==0 and a.screenshots:
    a.screenshots.mkdir(parents=True,exist_ok=True);page.screenshot(path=str(a.screenshots/'ru-always-pro-no-badge-session.png'),animations='disabled')
   page.reload(wait_until='domcontentloaded');startup(page,True,lang);reload=assert_expert()
   evidence.append({'locale':lang,'legacy':legacy,'initial':initial,'nativeRestore':restored,'reload':reload,'scientific_modes':modes});c.close();print('ALWAYS_PRO_PASS',lang,flush=True)
  b.close()
 assert not errors,errors
 if a.out:a.out.write_text(json.dumps({'locales':evidence,'page_errors':errors},ensure_ascii=False,indent=2)+'\n')
 print('PRO_ALWAYS_PASS',len(evidence),'locales; legacy migration, native restoration, reload, permanent FITS navigation, exact three scientific modes, search and replay survive')
if __name__=='__main__':main()
