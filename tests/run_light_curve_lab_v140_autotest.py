#!/usr/bin/env python3
"""
Mandatory v1.4.0 Autotest (Zero-JS-Error Real-Click E2E + Backend API v2/delim + Scientific Light Curve Lab):
  1. Backend AAVSO AID Light Curve:
     - Verifies Channel 1 (AAVSO API v2) does NOT pass invalid fromjd/tojd params & paginates via `next`
     - Verifies Channel 2 fallback (api.delim) keeps NEWEST 3,000 tail from 3,500 rows & preserves 2-pt sparse curves
  2. Frontend Real-Click E2E (strictly ZERO uncaught JS errors / ReferenceErrors):
     - Radar exact filtered counter (> 60) + #btnRadarFetchTargetToolApi disabled/enabled state
     - Real DOM click on #btnRunLightCurveAnalysis (zero custom args!) reading window._STATE_CURVES
     - Real DOM click on #btnFpTogglePhaseMode verifying canvas.toDataURL() ACTUALLY CHANGES
     - Real change events on #fpBandFilterSelect, #fpBinningSelect, #chkFpSigmaClip
  3. Scientific Classifier Accuracy:
     - Pulsating (P=0.1205d), Eclipsing Binary (EA), Nova Outburst (2.8 mag), Exoplanet Transit (0.025 mag)
"""

import json
import os
import re
import sys
from unittest.mock import patch

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(REPO_ROOT, "Source_and_Build", "backend"))
sys.path.insert(0, os.path.dirname(__file__))

import astrolab_backend_core as core
import run_localization_autotest as loc

Svc = core.AavsoNativeAndStorageService


class _FakeResp:
    def __init__(self, text: str):
        self._b = text.encode("utf-8")

    def read(self, size=-1):
        assert 0 < size <= 16 * 1024 * 1024 + 1, "Unbounded response read"
        return self._b[:size]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_backend_aavso_aid_api_v2_and_delim_tail():
    print("[1/3] Backend AAVSO AID: bounded API, token isolation, metadata, newest-tail...")
    import time
    import urllib.error
    import urllib.request
    now_jd = time.time() / 86400.0 + 2440587.5
    token = "fixture-test-token"
    seen_urls = []

    # Public data needs no credential and must retain unknown measurement metadata.
    wo_csv = ("JD,Magnitude,Uncertainty,Band,Observer Code,MTYPE,TRANS\n"
              f"{now_jd-2:.6f},9.142,0.014,TG,TEST,STD,NO\n"
              f"{now_jd-1:.6f},9.085,,V,HMB,,\n")
    with patch("urllib.request.urlopen", return_value=_FakeResp(wo_csv)) as public, \
         patch("urllib.request.build_opener") as private:
        res_wo = Svc.fetch_aavso_light_curve("SZ Lyn", days_back=3650)
        private.assert_not_called()
        assert all(not call.args[0].has_header("Authorization") for call in public.call_args_list)
    assert res_wo["ok"] and res_wo["totalAavsoPoints"] == 2, res_wo
    first, second = res_wo["otherObserversPoints"]
    assert (first["band"], first["mtype"], first["transformed"], first["time_scale"]) == ("TG", "STD", "NO", "JD_UTC")
    assert (second["band"], second["mtype"], second["merr"]) == ("V", "UNKNOWN", None)
    lower_header = f" jd ,magnitude,uncertainty,BAND,observer code,measurement_type,transformed\n{now_jd-1:.6f},9.1,0.02,TG,OBS1,STD,NO\n"
    with patch("urllib.request.urlopen", return_value=_FakeResp(lower_header)):
        lower = Svc.fetch_aavso_light_curve("SZ Lyn")
    assert lower["totalAavsoPoints"] == 1 and lower["otherObserversPoints"][0]["mtype"] == "STD"
    unknown_csv = f"JD,Magnitude,Uncertainty,Band\n{now_jd-1:.6f},9.1,,\n"
    with patch("urllib.request.urlopen", return_value=_FakeResp(unknown_csv)), \
         patch("urllib.request.build_opener") as private:
        unknown = Svc.fetch_aavso_light_curve("SZ Lyn")
        private.assert_not_called()
    assert unknown["otherObserversPoints"][0]["band"] == "UNKNOWN"
    assert unknown["otherObserversPoints"][0]["merr"] is None

    def _fake_api_v2(req, timeout=8.0):
        u = req.full_url
        seen_urls.append(u)
        assert req.get_header("Authorization") == "Token " + token
        assert "fromjd=" not in u and "tojd=" not in u
        offset = 1.0 if "page=2" in u else 2.0
        results = [{"jd_dbl": now_jd - offset + i * 0.01, "magnitude": "9.10",
                    "uncertainty": 0.015, "band": "22", "measurement_type": "STD",
                    "transformed": False, "obscode": "OBS1", "fainterthan": False} for i in range(60)]
        results[1].pop("uncertainty")
        results[1].pop("band")
        results[1].pop("measurement_type")
        next_url = None if "page=2" in u else "https://apps.aavso.org/v2/api/observations/photometry/?target=SZ+Lyn&page_size=200&page=2"
        return _FakeResp(json.dumps({"results": results, "next": next_url}))

    with patch("urllib.request.urlopen", return_value=_FakeResp("<html></html>")), \
         patch("urllib.request.build_opener") as build:
        build.return_value.open.side_effect = _fake_api_v2
        # Public endpoint alone has no data and cannot silently attempt private API.
        missing = Svc.fetch_aavso_light_curve("SZ Lyn", days_back=180)
        assert not missing["hasAavsoData"]
        build.assert_not_called()
        res_v2 = Svc.fetch_aavso_light_curve("SZ Lyn", days_back=180, max_points=3000, api_token=token)
        redirect_handler = build.call_args.args[1]
    assert res_v2["ok"] and res_v2["totalAavsoPoints"] == 120, res_v2
    assert len(seen_urls) == 2, seen_urls
    assert res_v2["otherObserversPoints"][1]["merr"] is None
    assert res_v2["otherObserversPoints"][1]["band"] == "UNKNOWN"
    assert res_v2["otherObserversPoints"][1]["mtype"] == "UNKNOWN"

    # Validate actual redirect handler before any foreign request can be created.
    req = urllib.request.Request(seen_urls[0], headers={"Authorization": "Token " + token})
    from email.message import Message
    for target in ("https://evil.example/steal", "http://apps.aavso.org/steal",
                   "https://apps.aavso.org:8443/steal", "https://name@apps.aavso.org/steal"):
        try:
            redirect_handler.redirect_request(req, None, 302, "Found", Message(), target)
        except urllib.error.HTTPError as ex:
            assert ex.code == 403
        else:
            raise AssertionError("Unsafe credential redirect accepted: " + target)
    safe = redirect_handler.redirect_request(req, None, 302, "Found", Message(), seen_urls[-1])
    assert safe.full_url == seen_urls[-1] and safe.get_header("Authorization") == "Token " + token

    # Pagination must not forward credentials to an untrusted next URL.
    with patch("urllib.request.urlopen", return_value=_FakeResp("<html></html>")), \
         patch("urllib.request.build_opener") as build:
        build.return_value.open.return_value = _FakeResp(json.dumps({"results": [], "next": "https://evil.example/steal"}))
        bad_next = Svc.fetch_aavso_light_curve("SZ Lyn", api_token=token)
        assert build.return_value.open.call_count == 1
        assert bad_next["networkStatus"] == "error" and "untrusted" in str(bad_next["networkErrors"])

    # 3,500 chronological public observations -> keep latest 3,000 tail.
    base = now_jd - 4.0
    rows = ["JD,Magnitude,Uncertainty,Band,Observer Code"]
    rows += [f"{base + i * .0001:.6f},9.123,0.015,TG,OBS1" for i in range(1,3501)]
    with patch("urllib.request.urlopen", return_value=_FakeResp("\n".join(rows))):
        res = Svc.fetch_aavso_light_curve("SZ Lyn", days_back=180, max_points=3000)
    assert res["ok"] and res["hasAavsoData"] and res["totalAavsoPoints"] == 3000, res
    assert abs(res["otherObserversPoints"][0]["jd"] - (base + .0501)) < 1e-4
    assert abs(res["otherObserversPoints"][-1]["jd"] - (base + .35)) < 1e-4

    # Preserve a sparse two-point curve instead of inventing or padding.
    small_csv = ("JD,Magnitude,Uncertainty,Band,Observer Code\n"
                 f"{now_jd-2:.6f},11.2,0.02,V,ABC\n{now_jd-1:.6f},11.4,0.02,V,DEF\n")
    with patch("urllib.request.urlopen", return_value=_FakeResp(small_csv)):
        res2 = Svc.fetch_aavso_light_curve("V999 Cas", days_back=180)
    assert res2["hasAavsoData"] and res2["totalAavsoPoints"] == 2

    # Failed connection is not an authoritative no-data response.
    with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("fixture offline")), \
         patch("urllib.request.build_opener") as private:
        err = Svc.fetch_aavso_light_curve("SZ Lyn")
        private.assert_not_called()
    assert err["networkStatus"] == "error" and not err["hasAavsoData"]
    with patch("urllib.request.urlopen", return_value=_FakeResp("<html>login required</html>")):
        html_err=Svc.fetch_aavso_light_curve("W UMa")
    assert html_err["networkStatus"]=="error"
    with patch("urllib.request.urlopen", return_value=_FakeResp("JD,Magnitude,Uncertainty,Band,Observer Code\n")):
        true_empty=Svc.fetch_aavso_light_curve("W UMa")
    assert true_empty["networkStatus"]=="no_data"
    with patch("urllib.request.urlopen", side_effect=[urllib.error.URLError("fixture 504"), _FakeResp(wo_csv)]) as retry:
        recovered=Svc.fetch_aavso_light_curve("W UMa")
    assert retry.call_count==2 and recovered["totalAavsoPoints"]==2
    print("  PASS: 120 paginated points, token isolation, redirect rejection, unknown metadata, newest tail and sparse curve")


def test_frontend_real_clicks_zero_errors_and_scientific_lab():
    print("[2/3] Frontend Real-Click E2E (zero JS errors) + Radar API Button + Scientific Lab...")
    pwa = os.path.join(REPO_ROOT, "Source_and_Build", "pwa_mobile_and_electron")
    html = open(os.path.join(pwa, "index.html"), encoding="utf-8").read()
    css = open(os.path.join(pwa, "astrolab_styles.css"), encoding="utf-8").read()
    tpl = open(os.path.join(pwa, "astrolab_view_template.js"), encoding="utf-8").read()
    eng = open(os.path.join(pwa, "astrolab_engine_bridge.js"), encoding="utf-8").read()
    bundled = re.sub(r'<link[^>]+astrolab_styles\.css[^>]*>', lambda m: f'<style>{css}</style>', html)
    bundled = re.sub(r'<script[^>]+astrolab_view_template\.js[^>]*></script>', lambda m: f'<script>{tpl}</script>', bundled)
    bundled = re.sub(r'<script[^>]+astrolab_engine_bridge\.js[^>]*></script>', lambda m: f'<script>{eng}</script>', bundled)

    js = r"""
    (async () => {
      const jsErrors = [];
      window.addEventListener("error", (e) => jsErrors.push(String(e.message || e)));
      window.addEventListener("unhandledrejection", (e) => jsErrors.push(String(e.reason || e)));

      const sp = document.getElementById("splashModal");
      if (sp) sp.remove();

      // 1. Radar API button disabled/enabled toggle
      window._syncRadarApiFetchButton(false);
      const apiBtn = document.getElementById("btnRadarFetchTargetToolApi");
      const disabledNoKey = Boolean(apiBtn && apiBtn.disabled === true);
      window._syncRadarApiFetchButton(true);
      const enabledWithKey = Boolean(apiBtn && apiBtn.disabled === false);
      window._syncRadarApiFetchButton(false);
      const disabledAfterClear = Boolean(apiBtn && apiBtn.disabled === true);

      // 2. Radar exact filtered counter (> 60) under 60-card windowing
      const extra = [];
      for (let i = 1; i <= 400; i++) {
        extra.push({ star: `V7${String(i).padStart(3, "0")} Cyg`, con: "Cyg", ra: 300 + (i % 20) * 0.1, dec: 45 + (i % 15) * 0.1, type: "CV", magRange: "11-13 mag", isLiveTargetTool: true });
      }
      window.mergeLiveAavsoTargetsIntoCatalog(extra, "target_tool");
      window.renderV6RadarDock();
      const cntTxt = (document.getElementById("v6RadarCountText")?.textContent || "").trim();
      const domCards = document.querySelectorAll("#v6RadarListContainer .v6-target-card").length;
      window.resetLiveAavsoTargetsToBaseline();

      // 2b. DIRECT E2E TEST of fetchAavsoCurveSeriesForStar() with mocked pywebview backend (prevents silent empty return!)
      const mockBackendPts = [];
      for (let i = 0; i < 150; i++) {
        mockBackendPts.push({ jd: 2461350.0 + i * 0.01, mag: 9.1 + 0.3 * Math.sin(i * 0.2), merr: 0.015, band: "TG", obscode: "OTHER1" });
      }
      window.pywebview = {
        api: {
          backend_fetch_aavso_light_curve: async () => ({
            ok: true,
            hasAavsoData: true,
            otherObserversPoints: mockBackendPts,
            userAavsoPoints: []
          })
        }
      };
      const fetchBridgeRes = await window.fetchAavsoCurveSeriesForStar("SZ Lyn", "TEST");

      // 3. REAL-USER CLICK TEST inside #fullPageLightCurveModal (ZERO custom args!)
      const jd0 = 2461360.0;
      const trueP = 0.1205;
      const pulsPts = [];
      for (let i = 0; i < 90; i++) {
        const t = jd0 + i * 0.0072;
        const mag = 9.0 + 0.40 * Math.sin(2 * Math.PI * (t - jd0) / trueP);
        pulsPts.push({ jd: t, mag, merr: 0.012, band: "TG", mtype:"STD", time_scale:"JD_UTC", source: "AAVSO_AID_DELIM", obscode: "OBS1" });
      }
      const starInp = document.getElementById("starid"); if (starInp) starInp.value = "SZ Lyn";
      window._STATE_CURVES.star = "SZ Lyn";
      window._STATE_CURVES.aavsoLoadedForStar = "";
      window.pywebview.api.backend_fetch_aavso_light_curve=async () => ({ok:true,hasAavsoData:true,otherObserversPoints:pulsPts,userAavsoPoints:[],networkStatus:"ok"});
      window._STATE_CURVES.fullPageMode = "aavso_combined";
      window._STATE_CURVES.aavsoOtherPoints = pulsPts;
      window._STATE_CURVES.aavsoHasEnoughData = true;

      const fpModal = document.getElementById("fullPageLightCurveModal");
      fpModal.classList.add("open");
      await window.renderAavsoAndContributionWidget("SZ Lyn",true);
      if (typeof window.renderFullPageScrollableChart === "function") window.renderFullPageScrollableChart();
      await new Promise(resolve=>setTimeout(resolve,100));

      const fpCanvas = document.getElementById("fullPageLightCurveCanvas");
      const beforeUrl = fpCanvas.toDataURL();

      // Real DOM click on "Analyze Curve & Auto-Triggers" (NO custom args!)
      document.getElementById("btnRunLightCurveAnalysis").click();
      const panelEl = document.getElementById("lcAnalysisResultPanel");
      // The click schedules rendering in requestAnimationFrame. Wait for the
      // resulting metrics rather than sampling after an arbitrary 100 ms.
      const analysisDeadline = performance.now() + 5000;
      while (panelEl && !panelEl.querySelector(".lc-metric-pill") &&
             performance.now() < analysisDeadline) {
        await new Promise(resolve => setTimeout(resolve, 25));
      }
      const panelVisible = Boolean(panelEl && panelEl.style.display !== "none" && panelEl.textContent.length > 60);
      const panelHasPeriod = Boolean(panelEl && (panelEl.textContent.includes("2.8") || panelEl.textContent.includes("2.9") || panelEl.textContent.includes("0.12")));

      // Real DOM click on "Phase Plot" button -> verify canvas pixels ACTUALLY CHANGE!
      const btnPhase = document.getElementById("btnFpTogglePhaseMode");
      const phaseLabelBefore = btnPhase.textContent;
      btnPhase.click();
      const phaseActiveAfterClick = Boolean(window._fpPhaseModeActive);
      const phaseLabelAfter = btnPhase.textContent;
      const afterPhaseUrl = fpCanvas.toDataURL();
      const canvasChangedOnPhase = (afterPhaseUrl !== beforeUrl);

      // Toggle back from a valid phase and verify the actual chart pixels restore.
      btnPhase.click();
      await new Promise(resolve=>setTimeout(resolve,100));
      const backToTimeMode=(window._fpPhaseModeActive===false && btnPhase.textContent===phaseLabelBefore && document.getElementById("fullPageStickyYCol").style.display==="block");
      // Real change events on Band, Binning, and 3σ Clip
      const bandSel = document.getElementById("fpBandFilterSelect");
      bandSel.value = "TG";
      bandSel.dispatchEvent(new Event("change", { bubbles: true }));
      const binSel = document.getElementById("fpBinningSelect");
      binSel.value = "30";
      binSel.dispatchEvent(new Event("change", { bubbles: true }));
      const clipChk = document.getElementById("chkFpSigmaClip");
      clipChk.checked = true;
      clipChk.dispatchEvent(new Event("change", { bubbles: true }));

      // Verify filtered Time Series visually changes canvas.
      await new Promise(resolve=>setTimeout(resolve,100));
      const afterFilteredTimeUrl = fpCanvas.toDataURL();
      const timeSeriesChangedOnFilter = (afterFilteredTimeUrl !== beforeUrl);

      // Incompatible photometry must never silently fold, and label must remain time mode.
      const mixedPts=[...pulsPts,...pulsPts.map(p=>({...p,mtype:"DIF"}))];
      window._STATE_CURVES.aavsoOtherPoints=mixedPts;
      binSel.value="0";clipChk.checked=false;
      const rawMixed=window.AstroLabLightCurveLab.analyze(mixedPts,{band:"TG",requireCompatibleInput:true});
      const visibleReport=window.runFullPageLightCurveAnalysis();
      const separated=rawMixed.triggers[0].code==="MIXED_SERIES"&&visibleReport.selection.magnitudeScale==="STD"&&visibleReport.selection.rawCount===pulsPts.length&&visibleReport.selection.hiddenScaleCount===pulsPts.length;
      // The guard remains active on a single displayed type with incompatible time standards.
      window._STATE_CURVES.aavsoOtherPoints=[...pulsPts,...pulsPts.map(p=>({...p,time_scale:"HJD_UTC"}))];
      const mixedReport=window.runFullPageLightCurveAnalysis();
      btnPhase.click();
      const mixedBlocked=separated&&!window._fpPhaseModeActive && btnPhase.textContent===phaseLabelBefore &&
        document.getElementById("fpPhaseStatus")?.hidden===false && mixedReport.triggers[0].code==="MIXED_SERIES";
      const expandedDiagnostics=getComputedStyle(panelEl).maxHeight==="none" && getComputedStyle(panelEl).overflowY==="visible";
      const langSelect=document.getElementById("langSelect"), originalLang=langSelect.value;
      const translatedMixed={};
      for(const lng of ["en","ru","es","de","fr","zh","cs","ber"]){
        langSelect.value=lng; langSelect.dispatchEvent(new Event("change",{bubbles:true}));
        translatedMixed[lng]=LabOrWindow().analyze(mixedPts).triggers[0].title;
      }
      function LabOrWindow(){return window.AstroLabLightCurveLab;}
      langSelect.value=originalLang;langSelect.dispatchEvent(new Event("change",{bubbles:true}));
      // A server failure must be described as unavailable, not no observations.
      window.pywebview.api.backend_fetch_aavso_light_curve=async()=>({ok:false,otherObserversPoints:[],userAavsoPoints:[],networkStatus:"error"});
      window._STATE_CURVES.aavsoLoadedForStar="";
      await window.renderAavsoAndContributionWidget("SZ Lyn",true);
      const networkStatusVisible=window._STATE_CURVES.aavsoNetworkStatus==="error" &&
        document.getElementById("fpAavsoStatus")?.textContent.includes(window.t("aidNetworkError")) &&
        Boolean(document.getElementById("btnFpRetryAid"));
      // Click Pro Help button -> verify #lcProHelpPanel opens with guide text
      document.getElementById("btnOpenLcHelpModal").click();
      const helpModal = document.getElementById("lcLabHelpModal");
      const helpBody = document.getElementById("lcLabHelpModalBody");
      const helpVisible = Boolean(helpModal && helpModal.classList.contains("open") && helpBody && helpBody.textContent.length > 100);
      fpModal.classList.remove("open");

      // 4. Verify all 4 scientific triggers
      const Lab = window.AstroLabLightCurveLab;
      const resPuls = Lab.analyze(pulsPts);
      const ebPts = [];
      for (let i = 0; i < 60; i++) {
        const dist = Math.abs(i - 30);
        ebPts.push({ jd: jd0 + i * 0.004, mag: 10.0 + (dist < 6 ? 1.2 * (1 - dist / 6) : 0), merr: 0.015, band: "V", source: "AAVSO_AID_DELIM" });
      }
      const resEb = Lab.analyze(ebPts);
      const novaPts = [];
      for (let i = 0; i < 40; i++) {
        novaPts.push({ jd: jd0 + i * 0.5, mag: (i >= 34) ? (11.2 + (i - 34) * 0.15) : (14.0 + ((i % 3) - 1) * 0.04), merr: 0.03, band: "V", source: "AAVSO_AID_DELIM" });
      }
      const resNova = Lab.analyze(novaPts);
      const epPts = [];
      for (let i = 0; i < 60; i++) {
        epPts.push({ jd: jd0 + i * 0.003, mag: 11.0 + ((i >= 24 && i <= 34) ? 0.025 : 0) + ((i % 2 === 0) ? 0.001 : -0.001), merr: 0.003, band: "TG", source: "LOCAL" });
      }
      const resEp = Lab.analyze(epPts);

      return JSON.stringify({
        jsErrors,
        fetchBridgeOk: Boolean(fetchBridgeRes && fetchBridgeRes.ok && fetchBridgeRes.hasEnoughData),
        fetchBridgeCount: (fetchBridgeRes && Array.isArray(fetchBridgeRes.points)) ? fetchBridgeRes.points.length : 0,
        disabledNoKey,
        enabledWithKey,
        disabledAfterClear,
        cntTxt,
        domCards,
        panelVisible,
        panelHasPeriod,
        phaseActiveAfterClick,
        phaseLabelChanged: phaseLabelBefore !== phaseLabelAfter,
        canvasChangedOnPhase,
        backToTimeMode,
        timeSeriesChangedOnFilter,
        helpVisible,mixedBlocked,expandedDiagnostics,translatedMixed,networkStatusVisible,
        pulsPeriod: resPuls.ls.bestPeriodDays,
        pulsCodes: resPuls.triggers.map(t => t.code),
        ebCodes: resEb.triggers.map(t => t.code),
        novaCodes: resNova.triggers.map(t => t.code),
        epCodes: resEp.triggers.map(t => t.code)
      });
    })()
    """
    raw = loc.eval_in_browser(bundled, js, port=9295, await_promise=True, wait_ms=1400)
    res = json.loads(raw)
    print(f"  ZERO JS ERRORS: {res['jsErrors']}")
    print(f"  REAL CLICKS: panelVisible={res['panelVisible']}, panelHasPeriod={res['panelHasPeriod']}, phaseActive={res['phaseActiveAfterClick']}, canvasChanged={res['canvasChangedOnPhase']}, backToTime={res['backToTimeMode']}")
    print(f"  SCIENTIFIC TRIGGERS: Pulsating P={res['pulsPeriod']:.5f}d {res['pulsCodes']}, EB={res['ebCodes']}, Nova={res['novaCodes']}, Transit={res['epCodes']}")

    assert len(res["jsErrors"]) == 0, f"UNCAUGHT JS ERRORS DETECTED: {res['jsErrors']}"
    assert res["fetchBridgeOk"] is True and res["fetchBridgeCount"] == 150, f"fetchAavsoCurveSeriesForStar dropped points: {res}"
    assert res["disabledNoKey"] is True and res["enabledWithKey"] is True and res["disabledAfterClear"] is True
    assert res["domCards"] <= 60 and "(60↓)" in res["cntTxt"]
    nums = [int(x) for x in re.findall(r"\d+", res["cntTxt"])]
    assert nums and nums[0] > 60, f"Radar counter capped at 60: {res['cntTxt']}"

    assert res["panelVisible"] is True and res["panelHasPeriod"] is True, f"Real Analyze button click failed: {res}"
    assert res["phaseActiveAfterClick"] is True and res["phaseLabelChanged"] is True and res["canvasChangedOnPhase"] is True, f"Real Phase Plot button click did not update canvas: {res}"
    assert res["backToTimeMode"] is True and res["timeSeriesChangedOnFilter"] is True, f"Time Series filter did not visually update canvas: {res}"
    assert res["helpVisible"] is True, "Pro Help guide panel did not open"
    assert res["mixedBlocked"] and res["expandedDiagnostics"] and res["networkStatusVisible"], res
    assert len(set(res["translatedMixed"].values()))==8, res["translatedMixed"]

    assert abs(res["pulsPeriod"] - 0.1205) / 0.1205 < 0.03
    assert "PERIOD_CANDIDATE" in res["pulsCodes"]
    assert "SINGLE_DIP" in res["ebCodes"] and "ECLIPSING_BINARY" not in res["ebCodes"]
    assert "BRIGHTENING_CANDIDATE" in res["novaCodes"]
    assert "SINGLE_DIP" in res["epCodes"] and "EXOPLANET_TRANSIT" not in res["epCodes"], "single dip must not be classified as exoplanet transit"
    print("[3/3] ALL v1.4.0 ZERO-ERROR REAL-CLICK E2E & SCIENTIFIC LAB CHECKS PASSED!")




def test_v140_stable_regressions():
    """Verify 6 mandatory v1.4.0 E2E regressions:
    1. No duplicate fullscreen buttons; both mini-charts have Variant 2 Lab CTA pills.
    2. #fpBandFilterSelect defaults to TG; preprocessPoints preserves layer/label/utc/idx/isUser.
    3. 1200px height Y-axis sticky column syncs translateY with #fullPageLcScrollContainer.scrollTop.
    4. Light theme .lc-metric-pill uses proper light-theme contrast (not black).
    5. #obsTrackerModal 2 tabs (Sessions + By Star) aggregate per star and open Lab on click.
    6. Closing #fullPageLightCurveModal clears html.modal-open / body.modal-open scroll lock.
    """
    print("[4/4] Running v1.4.0 Stable 6-point E2E regression suite...")
    pwa = os.path.join(REPO_ROOT, "Source_and_Build", "pwa_mobile_and_electron")
    html = open(os.path.join(pwa, "index.html"), encoding="utf-8").read()
    css = open(os.path.join(pwa, "astrolab_styles.css"), encoding="utf-8").read()
    tpl = open(os.path.join(pwa, "astrolab_view_template.js"), encoding="utf-8").read()
    eng = open(os.path.join(pwa, "astrolab_engine_bridge.js"), encoding="utf-8").read()
    bundled = re.sub(r'<link[^>]+astrolab_styles\.css[^>]*>', lambda m: f'<style>{css}</style>', html)
    bundled = re.sub(r'<script[^>]+astrolab_view_template\.js[^>]*></script>', lambda m: f'<script>{tpl}</script>', bundled)
    bundled = re.sub(r'<script[^>]+astrolab_engine_bridge\.js[^>]*></script>', lambda m: f'<script>{eng}</script>', bundled)

    js = r"""
    (async () => {
      const jsErrs = []; window.addEventListener("error", e => jsErrs.push(e.message));
      const noDupUserBtn = !document.getElementById("btnExpandLcFullPage");
      const noDupAavsoBtn = !document.getElementById("btnExpandAavsoCurveFullPage");
      const hasUserCta = Boolean(document.getElementById("btnLabCtaPillUserChart"));
      const hasAavsoCta = Boolean(document.getElementById("btnLabCtaPillMiniChart"));
      const defaultBand = document.getElementById("fpBandFilterSelect")?.value || "";

      // Check preprocessPoints preserves layer, label, utc, idx, isUser
      const samplePts = [
        { jd: 2461000.1, mag: 11.2, merr: 0.01, filt: "TG", layer: "current", label: "★ 2026-11-22", utc: "2026-11-22 10:00", idx: 1, isUser: true },
        { jd: 2461000.11, mag: 11.22, merr: 0.01, band: "TG", layer: "current", label: "★ 2026-11-22", utc: "2026-11-22 10:15", idx: 2, isUser: true },
        { jd: 2461000.12, mag: 11.21, merr: 0.01, band: "TG", layer: "current", label: "★ 2026-11-22", utc: "2026-11-22 10:30", idx: 3, isUser: true },
        { jd: 2461000.13, mag: 11.23, merr: 0.01, band: "TG", layer: "current", label: "★ 2026-11-22", utc: "2026-11-22 10:45", idx: 4, isUser: true }
      ];
      const prepTg = window.AstroLabLightCurveLab.preprocessPoints(samplePts, { band: "TG", binMinutes: 30, sigmaClip: true });
      const layerPreserved = prepTg.length > 0 && prepTg[0].layer === "current" && prepTg[0].isUser === true && prepTg[0].label === "★ 2026-11-22";

      // Light theme metric pill color check
      document.getElementById("btnCloseSplash")?.click();
      await new Promise(r => setTimeout(r, 80));
      document.body.setAttribute("data-theme", "light");
      const starInp = document.getElementById("starid"); if (starInp) starInp.value = "SZ Lyn";
      if (window._STATE_CURVES) {
        window._STATE_CURVES.star = "SZ Lyn";
        window._STATE_CURVES.aavsoLoadedForStar = "";
      window.pywebview={api:{backend_fetch_aavso_light_curve:async () => ({ok:true,hasAavsoData:true,otherObserversPoints:samplePts,userAavsoPoints:[],networkStatus:"ok"})}};
        window._STATE_CURVES.aavsoOtherPoints = samplePts;
        window._STATE_CURVES.aavsoHasEnoughData = true;
      }
      document.getElementById("btnLabCtaPillMiniChart")?.click();
      await new Promise(r => setTimeout(r, 80));
      if (typeof window.renderFullPageScrollableChart === "function") window.renderFullPageScrollableChart();
      await new Promise(r => setTimeout(r, 150));
      // Drag canvas with LMB first (at auto height) and verify X-axis strip pixels move!
      const hSel = document.getElementById("fullPageHeightSelect");
      await new Promise(r => setTimeout(r, 100));
      const cv = document.getElementById("fullPageLightCurveCanvas");
      let xAxisMovedOnDrag = false, dragDebug = {};
      if (cv) {
        const ctx = cv.getContext("2d");
        const stripH = Math.min(90, cv.height);
        const offBefore = window._CHART_ZOOM_STATE?.fullPageLightCurveCanvas?.offsetX;
        const pt0Before = (window._lastFullPageScreenPts && window._lastFullPageScreenPts[0]) ? window._lastFullPageScreenPts[0].x : null;
        const urlBefore = cv.toDataURL();
        const beforeData = ctx.getImageData(0, Math.max(0, cv.height - stripH), cv.width, stripH).data;
        cv.dispatchEvent(new MouseEvent("mousedown", { button: 0, clientX: 300, clientY: 200, bubbles: true }));
        window.dispatchEvent(new MouseEvent("mousemove", { clientX: 420, clientY: 200, bubbles: true }));
        window.dispatchEvent(new MouseEvent("mouseup", { button: 0, clientX: 420, clientY: 200, bubbles: true }));
        await new Promise(r => setTimeout(r, 80));
        dragDebug.offRightAfterUp = window._CHART_ZOOM_STATE?.fullPageLightCurveCanvas?.offsetX;
        const offAfter = window._CHART_ZOOM_STATE?.fullPageLightCurveCanvas?.offsetX;
        dragDebug = { offBefore, offAfter, w: cv.width, h: cv.height, ptsLen: (window._lastFullPageScreenPts || []).length, phase: Boolean(window._fpPhaseModeActive) };
        const urlAfter = cv.toDataURL();
        const pt0After = (window._lastFullPageScreenPts && window._lastFullPageScreenPts[0]) ? window._lastFullPageScreenPts[0].x : null;
        dragDebug.urlChanged = (urlBefore !== urlAfter); dragDebug.pt0Before = pt0Before; dragDebug.pt0After = pt0After; dragDebug.fpMode = window._STATE_CURVES?.fullPageMode; window.renderFullPageScrollableChart(); dragDebug.pt0AfterManual = window._lastFullPageScreenPts?.[0]?.x; dragDebug.loadedFor = window._STATE_CURVES?.aavsoLoadedForStar; dragDebug.offAfterManual = window._CHART_ZOOM_STATE?.fullPageLightCurveCanvas?.offsetX;
        const afterData = ctx.getImageData(0, Math.max(0, cv.height - stripH), cv.width, stripH).data;
        for (let i = 0; i < beforeData.length; i += 4) {
          if (beforeData[i] !== afterData[i] || beforeData[i+1] !== afterData[i+1] || beforeData[i+2] !== afterData[i+2]) {
            xAxisMovedOnDrag = true;
            break;
          }
        }
      }

      window.runFullPageLightCurveAnalysis(samplePts);
      await new Promise(r => setTimeout(r, 100));
      const pill = document.querySelector("#lcAnalysisResultPanel .lc-metric-pill");
      const pillColor = pill ? getComputedStyle(pill).color : "";

      // 1200px height Y-axis scroll sync check
      if (hSel) {
        hSel.value = "1200";
        hSel.dispatchEvent(new Event("change", { bubbles: true }));
      }
      await new Promise(r => setTimeout(r, 120));
      const sc = document.getElementById("fullPageLcScrollContainer");
      if (sc) {
        sc.scrollTop = 320;
        sc.dispatchEvent(new Event("scroll"));
      }
      await new Promise(r => setTimeout(r, 80));
      const stickyTransform = document.getElementById("fullPageStickyYAxis")?.style.transform || "";

      // Close modal & verify scroll lock cleared
      document.getElementById("btnCloseFullPageLc")?.click();
      await new Promise(r => setTimeout(r, 80));
      const modalClosedClean = !document.documentElement.classList.contains("modal-open") && !document.body.classList.contains("modal-open");

      // Check ObsTracker 2 tabs & By Star aggregation
      window.getObsTrackerRecords().push(
        { id: "r1", star: "SZ Lyn", date: "2026-11-20", durationMin: 45, frames: 90, filter: "TG", scope: "S50" },
        { id: "r2", star: "SZ Lyn", date: "2026-11-22", durationMin: 60, frames: 120, filter: "TG", scope: "S50" }
      );
      document.getElementById("btnOpenObsTracker")?.click();
      await new Promise(r => setTimeout(r, 120));
      document.getElementById("btnObsTabByStar")?.click();
      await new Promise(r => setTimeout(r, 100));
      const byStarRows = document.querySelectorAll("#obsByStarTableBody tr[data-star-name]").length;
      document.getElementById("btnObsTabSessions")?.click();
      await new Promise(r => setTimeout(r, 120));
      const obsCv = document.getElementById("obsActivityChartCanvas");
      const obsDpr = Math.max(2, window.devicePixelRatio || 2);
      const obsChartNotStretched = Boolean(obsCv && obsCv.clientWidth > 0 && Math.abs(obsCv.width - Math.round(obsCv.clientWidth * obsDpr)) <= 2);
      const byStarBtn = document.querySelector("#obsByStarTableBody .btn-obs-open-chart");
      if (byStarBtn) byStarBtn.click();
      await new Promise(r => setTimeout(r, 150));
      const labOpenedFromByStar = document.getElementById("fullPageLightCurveModal")?.classList.contains("open");

      return JSON.stringify({
        noDupUserBtn, noDupAavsoBtn, hasUserCta, hasAavsoCta, defaultBand,
        layerPreserved, pillColor, stickyTransform, xAxisMovedOnDrag, dragDebug, jsErrs, modalClosedClean,
        byStarRows, obsChartNotStretched, labOpenedFromByStar
      });
    })()
    """
    raw = loc.eval_in_browser(bundled, js, port=9296, await_promise=True, wait_ms=1200)
    res = json.loads(raw)
    print(f"  v1.4.0 Regression Results: {res}")
    assert res["noDupUserBtn"] and res["noDupAavsoBtn"], f"Duplicate fullscreen buttons remain: {res}"
    assert res["hasUserCta"] and res["hasAavsoCta"], f"Missing Variant 2 Lab CTA pills: {res}"
    assert res["defaultBand"] == "TG", f"Expected default band TG, got {res['defaultBand']}"
    assert res["layerPreserved"] is True, f"preprocessPoints dropped layer/isUser/label: {res}"
    assert res["pillColor"] == "rgb(12, 74, 110)", f"Light theme pill color mismatch: {res['pillColor']}"
    assert "translateY(-" in res["stickyTransform"] and res["stickyTransform"] != "translateY(-0px)", f"Sticky Y-axis did not sync scrollTop: {res['stickyTransform']}"
    assert res["xAxisMovedOnDrag"] is True, "X-axis ticks/labels did not move on LMB drag"
    assert res["modalClosedClean"] is True, f"Scroll lock stuck after closing modal: {res}"
    assert res["obsChartNotStretched"] is True, f"ObsTracker activity chart stretched after tab switch: {res}"
    assert res["byStarRows"] == 1 and res["labOpenedFromByStar"] is True, f"ObsTracker By Star tab failed: {res}"
    print("[4/4] ALL 6 v1.4.0 STABLE REGRESSION CHECKS PASSED!")



def test_v150_alpha_features():
    from pathlib import Path
    ROOT = Path(__file__).resolve().parent.parent
    print("[5/5] Running v1.6.0-alpha math, exposure grid, mode switch, x2 P & Quality Gate checks...")
    bridge = (ROOT / "Source_and_Build/pwa_mobile_and_electron/astrolab_engine_bridge.js").read_text(encoding="utf-8")
    tpl = (ROOT / "Source_and_Build/pwa_mobile_and_electron/astrolab_view_template.js").read_text(encoding="utf-8")
    assert "modeExportAavso" in bridge and "modeLabOnly" in bridge
    assert "btnFpDoublePeriod" in tpl and "labUnsubmittedReminderBar" in tpl
    assert "computeBaluevFap" in bridge and "evaluateSessionAavsoEligibility" in bridge
    assert "getMoonIlluminationApprox" in bridge and "evaluateCompStarColor" in bridge

    js_check = r'''
      const v1 = window.isRemoteVersionNewer("1.6.0", "1.6.0-alpha");
      const v2 = window.isRemoteVersionNewer("1.4.0", "1.6.0-alpha");
      const s50Bright = window.AstroLabCore.evaluateScopeSuitability({ kmag: "4.5", magRange: "4.5m - 5.5m" }, "S50");
      const wumaS30p = window.AstroLabCore.evaluateScopeSuitability({ kmag: "10.4", magRange: "7.75m → 8.48m", varType: "EW" }, "S30PRO");
      if (!String(wumaS30p.expRec).startsWith("10 s")) throw new Error("W UMa on S30PRO must recommend 10 s, got: " + wumaS30p.expRec);
      const s50Faint = window.AstroLabCore.evaluateScopeSuitability({ kmag: "13.8", magRange: "13.6m - 14.0m" }, "S50");
      const s30FaintFast = window.AstroLabCore.evaluateScopeSuitability({ kmag: "12.9", magRange: "12.8m - 13.2m", periodDays: 0.12, varType: "HADS" }, "S30");
      const qgBad = window.AstroLabLightCurveLab.evaluateSessionAavsoEligibility([{ jd: 2461000.1, mag: 10.0, merr: 0.02 }]);
      const qgRaw = window.AstroLabLightCurveLab.evaluateSessionAavsoEligibility(Array.from({length:12},(_,i)=>({jd:2461000.1+i*.005,mag:10,merr:.02})));
      const qgGood = window.AstroLabLightCurveLab.evaluateSessionAavsoEligibility(Array.from({length:12},(_,i)=>({jd:2461000.1+i*.005,mag:10,merr:.02,aavso_eligible:true,identity_verified:true,calibrated:true,target_saturated:false,mtype:"STD"})));
      window.setAstrolabWorkflowMode("lab");
      const labModeOn = document.body.classList.contains("astrolab-lab-only");
      window.setAstrolabWorkflowMode("aavso");
      const labModeOff = !document.body.classList.contains("astrolab-lab-only");
      return JSON.stringify({ v1, v2, s50BrightExp: s50Bright.expRec, s50FaintExp: s50Faint.expRec, s30FaintFastExp: s30FaintFast.expRec, qgBadElig: qgBad.eligible, qgRawElig:qgRaw.eligible,qgGoodElig: qgGood.eligible, labModeOn, labModeOff });
    '''
    # Execute js_check in headless Chromium via eval_in_browser (no longer a no-op!)
    import run_localization_autotest as _loc
    _pwa = ROOT / "Source_and_Build/pwa_mobile_and_electron"
    _html = (_pwa / "index.html").read_text(encoding="utf-8")
    _css = (_pwa / "astrolab_styles.css").read_text(encoding="utf-8")
    _bundled = re.sub(r"<link[^>]+astrolab_styles\.css[^>]*>", lambda m: f"<style>{_css}</style>", _html)
    _bundled = re.sub(r"<script[^>]+astrolab_view_template\.js[^>]*></script>", lambda m: f"<script>{tpl}</script>", _bundled)
    _bundled = re.sub(r"<script[^>]+astrolab_engine_bridge\.js[^>]*></script>", lambda m: f"<script>{bridge}</script>", _bundled)
    _res_raw = _loc.eval_in_browser(_bundled, "(function(){" + js_check + "})()", port=9298, await_promise=False, wait_ms=1200)
    _parsed = json.loads(_res_raw)
    assert _parsed.get("qgBadElig") is False and _parsed.get("qgRawElig") is False and _parsed.get("qgGoodElig") is True, f"Quality Gate failed: {_parsed}"
    assert _parsed.get("labModeOn") is True and _parsed.get("labModeOff") is True, f"Mode switch failed: {_parsed}"
    print("  PASS: v1.6.0-alpha live JS math, exposure grid, mode switch & Quality Gate executed:", _parsed)

if __name__ == "__main__":
    test_backend_aavso_aid_api_v2_and_delim_tail()
    test_frontend_real_clicks_zero_errors_and_scientific_lab()
    test_v140_stable_regressions()
    test_v150_alpha_features()
