#!/usr/bin/env python3
"""
Mandatory Pre-Build Autotest for GitHub Release Update Checker:
1. Backend unit test (redirect channel + REST API fallback + semver remote > local).
2. Frontend Headless Chromium test (Playwright on CI / local CDP fallback).
"""
import json, pathlib, re, sys
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "Source_and_Build/backend"))
sys.path.insert(0, str(ROOT / "tests"))

import astrolab_backend_core as core
import run_localization_autotest as loc


class _FakeResp:
    def __init__(self, url="", body=b"{}"):
        self._url = url
        self._body = body
    def geturl(self):
        return self._url
    def read(self):
        return self._body
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False


def test_backend():
    eng_txt = (ROOT / "Source_and_Build/pwa_mobile_and_electron/astrolab_engine_bridge.js").read_text(encoding="utf-8")
    m_ver = re.search(r'const\s+LOCAL_VER\s*=\s*"([^"]+)"', eng_txt)
    assert m_ver, "LOCAL_VER not found in astrolab_engine_bridge.js"
    assert m_ver.group(1) == core.APP_VERSION, (
        f"Version drift! JS LOCAL_VER={m_ver.group(1)!r} != Backend APP_VERSION={core.APP_VERSION!r}"
    )
    with patch("urllib.request.urlopen", return_value=_FakeResp(
        url="https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v1.6.0-alpha"
    )):
        r = core.AavsoNativeAndStorageService.check_github_latest_release("1.3.1")
        assert r["ok"] is True and r["updateAvailable"] is True and r["latestVersion"] == "1.6.0-alpha", r

    with patch("urllib.request.urlopen", return_value=_FakeResp(
        url="https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v1.3.1"
    )):
        r = core.AavsoNativeAndStorageService.check_github_latest_release("1.3.1")
        assert r["ok"] is True and r["updateAvailable"] is False, r

    calls = {"n": 0}
    def fake_open(req, *args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise OSError("redirect blocked")
        return _FakeResp(body=json.dumps({
            "tag_name": "v1.6.0-alpha",
            "html_url": "https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v1.6.0-alpha"
        }).encode("utf-8"))

    with patch("urllib.request.urlopen", side_effect=fake_open):
        r = core.AavsoNativeAndStorageService.check_github_latest_release("1.3.1")
        assert r["ok"] is True and r["updateAvailable"] is True and r["latestVersion"] == "1.6.0-alpha", r

    # Stable currently installed release must not see an alpha as an update;
    # normal previous stable versions still receive the new release.
    cases=[("1.6.0","1.5.0",True),("1.6.0","1.6.0",False),
           ("1.6.0","1.6.0-alpha.11",True),("1.6.0-alpha.11","1.6.0",False),
           ("1.6.0","1.6.0-rc.3",True),("1.6.0-rc.1","1.6.0-beta.9",True),
           ("1.6.0-beta.1","1.6.0-alpha.99",True),("1.6.0-alpha.11","1.6.0-alpha.10",True),
           ("1.6.0-alpha11","1.6.0-alpha.11",False),("1.6.0-rc.2","1.6.0-rc.3",False),
           ("1.5.9","1.6.0-alpha.1",False),("1.6.1-alpha.1","1.6.0",True),("1.6.2","1.6.1",True),("1.6.1","1.6.2",False),("1.6.2","1.6.2",False)]
    for remote,local,expected in cases:
        with patch("urllib.request.urlopen",return_value=_FakeResp(url="https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v"+remote)):
            r=core.AavsoNativeAndStorageService.check_github_latest_release(local)
            assert r["ok"] and r["latestVersion"]==remote and r["updateAvailable"] is expected,r
    print("BACKEND_UPDATE_CHECKER_PASS (redirect + REST fallback + semver + stable same/downgrade)")


def test_frontend():
    html = (ROOT / "Source_and_Build/pwa_mobile_and_electron/index.html").read_text(encoding="utf-8")
    css = (ROOT / "Source_and_Build/pwa_mobile_and_electron/astrolab_styles.css").read_text(encoding="utf-8")
    tpl = (ROOT / "Source_and_Build/pwa_mobile_and_electron/astrolab_view_template.js").read_text(encoding="utf-8")
    eng = (ROOT / "Source_and_Build/pwa_mobile_and_electron/astrolab_engine_bridge.js").read_text(encoding="utf-8")

    bundled = re.sub(r'<link[^>]+astrolab_styles\.css[^>]*>', lambda m: f'<style>{css}</style>', html)
    bundled = re.sub(r'<script[^>]+astrolab_view_template\.js[^>]*></script>', lambda m: f'<script>{tpl}</script>', bundled)
    bundled = re.sub(r'<script[^>]+astrolab_engine_bridge\.js[^>]*></script>', lambda m: f'<script>{eng}</script>', bundled)

    test_js = r"""
    (async () => {
      const sp = document.getElementById("splashModal");
      if (sp) sp.remove();
      try { localStorage.removeItem("seestar_skipped_update_ver"); } catch (_) {}

      const semverOk = (
        window.isRemoteVersionNewer("1.3.1", "1.3.0") === true &&
        window.isRemoteVersionNewer("v1.3.1", "1.3.1") === false &&
        window.isRemoteVersionNewer("1.2.2", "1.3.1") === false &&
        window.isRemoteVersionNewer("2.0.0", "1.3.1") === true &&
        window.isRemoteVersionNewer("1.6.0","1.6.0-alpha.11") === true &&
        window.isRemoteVersionNewer("1.6.0-alpha.11","1.6.0") === false &&
        window.isRemoteVersionNewer("1.6.0","1.6.0") === false &&
        window.isRemoteVersionNewer("1.6.0","1.6.0-rc.3") === true &&
        window.isRemoteVersionNewer("1.6.0-rc.1","1.6.0-beta.9") === true &&
        window.isRemoteVersionNewer("1.6.0-beta.1","1.6.0-alpha.99") === true &&
        window.isRemoteVersionNewer("1.6.0-alpha.11","1.6.0-alpha.10") === true &&
        window.isRemoteVersionNewer("1.6.0-alpha11","1.6.0-alpha.11") === false &&
        window.isRemoteVersionNewer("1.6.0-rc.2","1.6.0-rc.3") === false &&
        window.isRemoteVersionNewer("1.5.9","1.6.0-alpha.1") === false &&
        window.isRemoteVersionNewer("1.6.1-alpha.1","1.6.0") === true &&
        window.isRemoteVersionNewer("1.6.2","1.6.1") === true &&
        window.isRemoteVersionNewer("1.6.1","1.6.2") === false &&
        window.isRemoteVersionNewer("1.6.2","1.6.2") === false
      );

      let fetchCalls = 0;
      window.pywebview = {
        api: {
          backend_check_github_latest_release: async () => ({ ok: false })
        }
      };
      window.fetch = async (url) => {
        fetchCalls++;
        if (String(url).includes("api.github.com")) {
          return {
            ok: true,
            json: async () => ({
              tag_name: "v9.9.9",
              html_url: "https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v9.9.9"
            })
          };
        }
        return { ok: false };
      };

      // First verify the actual installed stable version does NOT show update banner
      let sameVerFetch = window.fetch;
      window.fetch = async (url) => {
        if (String(url).includes("api.github.com")) {
          return {
            ok: true,
            json: async () => ({
              tag_name: "v"+window.AstroLabUpdateStatus.localVersion,
              html_url: "https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v"+window.AstroLabUpdateStatus.localVersion
            })
          };
        }
        return { ok: false };
      };
      window._githubUpdateCheckedThisSession = false;
      await window.checkGithubReleaseOnceOnStartup(false);
      const noFalseBannerOnSameVer = !document.getElementById("githubUpdateBanner");
      window.fetch = sameVerFetch;

      window._githubUpdateCheckedThisSession = false;
      await window.checkGithubReleaseOnceOnStartup(false);

      const banner = document.getElementById("githubUpdateBanner");
      const rect = banner ? banner.getBoundingClientRect() : { height: 0 };
      const bannerText = banner ? banner.innerText : "";
      const bannerHref = banner ? (banner.querySelector("a")?.getAttribute("href") || "") : "";

      const callsBeforeSecond = fetchCalls;
      await window.checkGithubReleaseOnceOnStartup(false);
      const strictlyOnce = (fetchCalls === callsBeforeSecond);

      const skipBtn = document.getElementById("btnSkipGithubUpdate");
      if (skipBtn) skipBtn.click();
      const removedAfterSkip = !document.getElementById("githubUpdateBanner");

      return JSON.stringify({
        semverOk,
        installedVersionExact:window.AstroLabUpdateStatus.localVersion==='1.6.2',
        localizedVersionExact:['en','ru','es','de','fr','zh','cs','ber'].every(l=>String(window.I18N?.[l]?.appVersionLabel||'').includes('1.6.2')&&!String(window.I18N?.[l]?.appVersionLabel||'').includes('alpha')),
        noFalseBannerOnSameVer,
        bannerVisible: Boolean(banner && rect.height >= 30),
        hasVer: bannerText.includes("9.9.9"),
        hasHref: bannerHref.includes("releases/tag/v9.9.9"),
        strictlyOnce,
        removedAfterSkip
      });
    })()
    """
    raw_val = loc.eval_in_browser(bundled, test_js, port=9284, await_promise=True, wait_ms=1500)
    res = json.loads(raw_val)
    print("FRONTEND_UPDATE_CHECKER_RESULT:", json.dumps(res))
    for k, v in res.items():
        assert v is True, f"Frontend update checker assertion failed: {k}={v}"
    print("FRONTEND_UPDATE_CHECKER_PASS (semver + WebView2 fallback + banner + once-per-launch + skip)")


if __name__ == "__main__":
    test_backend()
    test_frontend()
    print("=== UPDATE CHECKER AUTOTEST: ALL PASS ===")
