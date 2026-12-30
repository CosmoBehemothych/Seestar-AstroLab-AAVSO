#!/usr/bin/env python3
"""Verify the original authorship marker, exact SHA, browser and installer metadata.
No network, credentials, actual observer data or AAVSO activity."""
import ast,base64,hashlib,os,pathlib,re
from playwright.sync_api import sync_playwright
from capture_a9_guide_screens import startup,route

ROOT=pathlib.Path(__file__).resolve().parents[1]
UI=ROOT/'Source_and_Build/pwa_mobile_and_electron'
FINGERPRINT='CBH-ASTROLAB-AAVSO-2026-9F8E4A21-7C3D-B601'
SHA='b53bea58d23a07b1b2f1f3cb184915ec0bc2894fddf779c3e9582b5a1fb90dcc'
LANGS=('ru','en','es','de','fr','zh','cs','ber')

def main():
    source=(UI/'astrolab_engine_bridge.js').read_text(encoding='utf-8')
    seal=re.search(r'const _CBH_ENC_SEAL = "([^"]+)"',source).group(1)
    py=ast.parse((ROOT/'Source_and_Build/desktop_launcher.py').read_text(encoding='utf-8'))
    metadata={n.targets[0].id:n.value.value for n in py.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id.startswith('_CBH_') and isinstance(n.value,ast.Constant)}
    assert seal==metadata['_CBH_ENC_SEAL_B64']
    assert metadata['_CBH_AUTHOR_FINGERPRINT']==FINGERPRINT and metadata['_CBH_SEAL_SHA256']==SHA
    raw=bytes(x^90 for x in base64.b64decode(seal,validate=True))
    assert hashlib.sha256(raw).hexdigest()==SHA and FINGERPRINT in raw.decode()
    assert FINGERPRINT in (ROOT/'Source_and_Build/version_info.txt').read_text(encoding='utf-8')
    installer=(ROOT/'Source_and_Build/Seestar_AstroLab_Installer.iss').read_text(encoding='utf-8')
    assert FINGERPRINT in installer and 'VersionInfoCopyright={#MyAppCopyright}' in installer
    errors=[]
    with sync_playwright() as pw:
        opts=dict(headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
        if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts)
        for lang in LANGS:
            c=b.new_context(viewport={'width':1366,'height':900},locale=lang,offline=True,service_workers='block',reduced_motion='reduce')
            c.add_init_script("localStorage.setItem('lang',"+repr(lang)+");localStorage.setItem('seestar_user_obscode','QA123');localStorage.setItem('seestar_saved_obscode','QA123')")
            page=c.new_page();page.on('pageerror',lambda e: errors.append(str(e)))
            page.goto((UI/'index.html').as_uri()+'?lang='+lang,wait_until='domcontentloaded');startup(page,True,lang)
            dialogs=[]
            def on_dialog(d):
                dialogs.append(d.message);d.accept()
            page.on('dialog',on_dialog)
            obj=page.evaluate('window.verifyCosmoBehemothychAuthorship(false)')
            assert obj['fingerprint']==FINGERPRINT and obj['sha256Seal']==SHA and obj['decodedCertificate']==raw.decode()
            assert page.locator('#appShell').get_attribute('data-cbh-fingerprint')==FINGERPRINT
            css=page.evaluate("()=>[getComputedStyle(document.documentElement).getPropertyValue('--cbh-fingerprint'),getComputedStyle(document.documentElement).getPropertyValue('--cbh-sha256-anchor')]")
            assert FINGERPRINT in css[0] and SHA in css[1]
            page.evaluate('window.verifyCosmoBehemothychAuthorship()')
            page.keyboard.press('Control+Alt+Shift+a')
            assert len(dialogs)==2,(lang,len(dialogs))
            route(page,'session')
            def values():
                return page.evaluate("()=>[document.getElementById('obscode').value,document.getElementById('headerObscodeQuick').value,safeGetStorage('seestar_user_obscode'),safeGetStorage('seestar_saved_obscode')]")
            assert values()==['QA123']*4,(lang,values())
            # Paste into main field, including if it is not currently focused.
            page.locator('#obscode').evaluate("el=>{el.value='COSMOPROOF';el.dispatchEvent(new Event('input',{bubbles:true}))}")
            assert values()==['QA123']*4,(lang,values())
            # Exercise each incremental input event on quick field from focus;
            # focus can be synthetic because fields move with the observer settings.
            page.locator('#headerObscodeQuick').evaluate("""el=>{el.dispatchEvent(new FocusEvent('focus'));for(const ch of 'COSMOPROOF'){el.value=el.value==='QA123'?ch:el.value+ch;el.dispatchEvent(new Event('input',{bubbles:true}));}}""")
            assert values()==['QA123']*4,(lang,values())
            assert len(dialogs)==4 and all(FINGERPRINT in d and SHA in d and 'CosmoBehemothych' in d for d in dialogs),(lang,dialogs)
            page.reload(wait_until='domcontentloaded');startup(page,True,lang)
            assert values()==['QA123']*4,(lang,values())
            c.close();print('AUTHORSHIP_PASS',lang,flush=True)
        b.close()
    assert not errors,errors
    print('AUTHORSHIP_ALL_PASS: exact original seal, runtime triggers, preserved OBSCODE, CSS/DOM and executable/installer metadata')
if __name__=='__main__':main()
