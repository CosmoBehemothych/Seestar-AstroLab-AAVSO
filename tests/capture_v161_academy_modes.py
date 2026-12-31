#!/usr/bin/env python3
"""Replace only obsolete interface crops. Preserve surrounding educational artwork."""
from pathlib import Path
import os,json,io,hashlib
from PIL import Image,ImageOps
from playwright.sync_api import sync_playwright
from capture_a9_guide_screens import startup,route,stage
UI=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron'
ASSETS=UI/'assets';meta=ASSETS/'academy_review_provenance.json'
records=json.loads(meta.read_text())
langs=['en','ru','es','de','fr','zh','cs']
with sync_playwright() as pw:
 opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
 if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
 b=pw.chromium.launch(**opts)
 for lang in langs:
  c=b.new_context(viewport={'width':1366,'height':900},locale=lang,reduced_motion='reduce')
  c.route('https://**/*',lambda r:r.abort());c.route('http://**/*',lambda r:r.abort())
  c.add_init_script("localStorage.setItem('seestar_donate_last_shown_ts',String(Date.now()));")
  p=c.new_page();p.goto((UI/'index.html').as_uri(),wait_until='domcontentloaded');startup(p,True,lang)
  route(p,'session');stage(p,0)
  p.locator('#starid').fill('SZ Lyn');p.locator('#obscode').fill('DEMO')
  p.wait_for_timeout(500)
  for lesson in ['b09']+(['b15'] if lang in ['en','ru'] else []):
   rec=next(x for x in records['assets'] if x['locale']==lang and x['lesson']==lesson)
   f=ASSETS/rec['asset'];im=Image.open(f).convert('RGB')
   if lesson=='b09':
    # Capture original active stage's heading, wizard steps, mode control and target fields.
    boxes=[p.locator('#uxSessionSteps').bounding_box(),p.locator('#accObserverStar').bounding_box()]
    left=max(0,int(min(x['x'] for x in boxes)));top=max(0,int(boxes[0]['y']));right=min(1366,int(max(x['x']+x['width'] for x in boxes)));bottom=min(900,int(boxes[1]['y']+boxes[1]['height']))
    assert bottom>top+150
    raw=p.screenshot(clip={'x':left,'y':top,'width':right-left,'height':bottom-top},animations='disabled')
    area=(35,100,1165,650)
   else:
    raw=p.locator('#astrolabModeSwitch').screenshot(animations='disabled')
    area=(35,100,1165,215)
   cut=Image.open(io.BytesIO(raw)).convert('RGB')
   fit=ImageOps.contain(cut,(area[2]-area[0],area[3]-area[1]),Image.Resampling.LANCZOS)
   im.paste((15,26,38),area)
   im.paste(fit,(area[0]+(area[2]-area[0]-fit.width)//2,area[1]+(area[3]-area[1]-fit.height)//2))
   im.save(f,'JPEG',quality=95,optimize=True)
   rec['sha256']=hashlib.sha256(f.read_bytes()).hexdigest()
   rec['capture_revision']='v1.6.1 UI; base 76ad4852e1e5e6cd8bb235e99e2099d729740cbb'
   rec['capture_method']='actual localized browser UI crop; no external requests; surrounding existing teaching artwork retained'
   print('CAPTURE',lang,lesson,cut.size,flush=True)
  c.close()
 b.close()
meta.write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
