#!/usr/bin/env python3
"""The actual first-run UI opens the original author donation dialog, not a site."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
LANGS=("en","ru","es","de","fr","zh","cs","ber")
LABELS=("Support the author","Поддержать автора","Apoyar al autor","Autor unterstützen","Soutenir l’auteur","支持作者","Podpořit autora","Ɛiwen ameskar")
def main():
 with sync_playwright() as pw:
  opts={"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage","--mute-audio"]}
  if os.getenv("ASTROLAB_CHROMIUM_EXECUTABLE"):opts["executable_path"]=os.environ["ASTROLAB_CHROMIUM_EXECUTABLE"]
  b=pw.chromium.launch(**opts)
  for lang,label in zip(LANGS,LABELS):
   c=b.new_context(viewport={"width":1920,"height":1080},locale=lang,reduced_motion="reduce",offline=True,service_workers="block")
   c.add_init_script("""()=>{try{localStorage.setItem('seestar_donate_launch_count','1')}catch(e){}}""")
   p=c.new_page();errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
   p.goto((ROOT/"Source_and_Build/pwa_mobile_and_electron/index.html").as_uri()+"?lang="+lang,wait_until="domcontentloaded")
   p.locator('#splashLangSelect').select_option(lang)
   p.wait_for_function("(l)=>document.documentElement.lang===l",arg=lang)
   btn=p.locator('#uxgLink-supportSplash');btn.wait_for(state='visible')
   p.wait_for_function("(label)=>document.getElementById('uxgLink-supportSplash')?.textContent.includes(label)",arg=label)
   assert btn.get_attribute("aria-controls")=="donateModal"
   before=p.evaluate("JSON.stringify(window.getAstroLabScientificDatasetState())")
   for w,h in [(1920,1080),(1366,768),(390,844)]:
    p.set_viewport_size({"width":w,"height":h});p.wait_for_timeout(250)
    assert btn.evaluate("""e=>{const a=e.getBoundingClientRect(),b=e.closest('.splash-hero').getBoundingClientRect();return a.width>0&&a.height>0&&a.left>=b.left-.5&&a.right<=b.right+.5&&a.top>=b.top-.5&&a.bottom<=b.bottom+.5}"""),(lang,w,btn.bounding_box())
    btn.click()
    p.locator('#donateModal').wait_for(state='visible')
    assert p.locator('#donateModal').evaluate("e=>e.classList.contains('open')"),(lang,w)
    assert p.locator('#btnDonateGoBoosty').get_attribute('href')=='https://boosty.to/cosmobehemothych'
    assert len(c.pages)==1 and p.locator('#splashModal').is_visible(),(lang,w)
    p.locator('#btnCloseDonateModal').click()
    p.locator('#donateModal').wait_for(state='hidden');p.wait_for_timeout(150)
    assert p.locator('#splashModal').is_visible()
   assert before==p.evaluate("JSON.stringify(window.getAstroLabScientificDatasetState())"),lang
   assert not errors,errors
   c.close();print("SPLASH_BOOSTY_PASS",lang,flush=True)
  b.close()
if __name__=="__main__":main()
