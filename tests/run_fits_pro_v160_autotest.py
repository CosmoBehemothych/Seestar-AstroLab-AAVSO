#!/usr/bin/env python3
"""
Mandatory Pre-Build Autotest for v1.6.0-alpha PRO FITS Aperture Photometry Engine & UI:
1. Synthetic 16-bit Bayer GRBG FITS generation + strict stretched-stack rejection.
2. Exact G-channel no-demosaic extraction, 45,000 ADU saturation guard, elliptical FWHM,
   ensemble differential photometry accuracy (< 0.02 mag), and time-binning.
3. Headless Chromium E2E test of 3-mode switcher (#btnModeProFits), PRO FITS Studio KPIs,
   Blink Animator (Play/Pause/Scrubber/Apertures), and 1-click transfer to Lab & AAVSO.
"""
import json
import pathlib
import re
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "Source_and_Build/backend"))
sys.path.insert(0, str(ROOT / "tests"))

import fits_photometry_engine as fpe
import run_localization_autotest as loc
from catalog_identity_fixture import with_catalog_fixture


def _write_synthetic_fits(path: pathlib.Path, img_u16: np.ndarray, extra_cards: dict):
    h, w = img_u16.shape
    cards = [
        ("SIMPLE", "T"),
        ("BITPIX", "16"),
        ("NAXIS", "2"),
        ("NAXIS1", str(w)),
        ("NAXIS2", str(h)),
        ("BZERO", "32768"),
        ("BSCALE", "1"),
        ("BAYERPAT", "'GRBG'"),
        ("EXPTIME", "20.0"),
        ("TOTALEXP", "20.0"),
        ("XPIXSZ", "2.9"),
        ("FOCALLEN", "160.0"),
        ("OBJECT", "'TEST VAR'"),
        ("TELESCOP", "'Seestar S30Pro'"),
    ]
    for k, v in extra_cards.items():
        cards = [(ck, cv) for ck, cv in cards if ck != k]
        cards.append((k, v))

    hdr_bytes = bytearray()
    for k, v in cards:
        line = f"{k:<8}= {v:<70}"[:80]
        hdr_bytes.extend(line.encode("ascii"))
    hdr_bytes.extend(f"{'END':<80}".encode("ascii"))
    pad = (2880 - (len(hdr_bytes) % 2880)) % 2880
    hdr_bytes.extend(b" " * pad)

    signed = (img_u16.astype(np.int32) - 32768).astype(">i2")
    data_bytes = signed.tobytes()
    dpad = (2880 - (len(data_bytes) % 2880)) % 2880
    path.write_bytes(bytes(hdr_bytes) + data_bytes + b"\x00" * dpad)


def _add_gaussian_star(img: np.ndarray, x0: float, y0: float, peak: float, sigma: float = 2.2):
    h, w = img.shape
    yy, xx = np.mgrid[max(0, int(y0) - 18):min(h, int(y0) + 19), max(0, int(x0) - 18):min(w, int(x0) + 19)]
    g = peak * np.exp(-0.5 * (((xx - x0) ** 2 + (yy - y0) ** 2) / (sigma ** 2)))
    img[yy, xx] = np.clip(img[yy, xx] + g, 0, 65535)


def test_backend_fits_engine():
    with tempfile.TemporaryDirectory() as td:
        td_p = pathlib.Path(td)

        # 1. Stacked FITS must be rejected
        base = np.full((240, 240), 1200.0, dtype=np.float32)
        _write_synthetic_fits(td_p / "stacked_bad.fit", base.astype(np.uint16), {"STACKCNT": "25", "TOTALEXP": "500.0"})
        r_stack = fpe.read_seestar_fits(td_p / "stacked_bad.fit")
        assert r_stack["ok"] is False and r_stack["rejected_stack"] is True, r_stack

        # 2. Create 3 valid raw Bayer frames + paired CSVs with 1 saturated ref (>49k ADU) and 2 unsaturated refs
        # True target mag = 10.00, Ref1 (saturated, 6.0m), Ref2 (10.00m, same flux as target), Ref3 (10.75m, half flux)
        for fi in range(3):
            img = np.full((240, 240), 1200.0, dtype=np.float32)
            _add_gaussian_star(img, 120.0, 120.0, 12000.0, sigma=2.4)  # Target (mag 10.00)
            _add_gaussian_star(img, 60.0, 60.0, 52000.0, sigma=2.4)    # Saturated Ref1 (>45k ADU)
            _add_gaussian_star(img, 180.0, 60.0, 12000.0, sigma=2.4)   # Ref2 (mag 10.00)
            _add_gaussian_star(img, 60.0, 180.0, 6000.0, sigma=2.4)    # Ref3 (mag 10.7526)
            fn = f"frame_{fi}.fit"
            _write_synthetic_fits(
                td_p / fn,
                img.astype(np.uint16),
                {"DATE-OBS": f"'2026-11-16T01:0{fi}:00.000'", "DATE-EXP": f"'2026-11-16T01:0{fi}:20.000'"},
            )
            csv_txt = "\n".join([
                "Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis",
                "TEST VAR,Non-reference star,150.0,55.0,3,,9.50,0.18,120.0,120.0",
                ",reference star,150.1,55.1,3,6.000,7.50,0.18,60.0,60.0",
                ",reference star,150.2,55.1,3,10.000,10.00,0.18,180.0,60.0",
                ",reference star,150.1,55.2,3,10.7526,10.75,0.18,60.0,180.0",
            ])
            (td_p / f"frame_{fi}.csv").write_text(csv_txt, encoding="utf-8")

        res = fpe.analyze_fits_folder(td_p, adu_ceiling=45000.0, bin_minutes=0.0, generate_previews=True)
        assert res["ok"] is True, res
        assert res["frames_processed"] == 3, res
        assert res["rejected_stacks_count"] == 1, res
        assert res["avg_sat_refs_rejected"] == 1.0, res
        assert abs(res["median_mag"] - 10.000) < 0.02, f"Expected ~10.000m, got {res['median_mag']}"
        assert res["median_ck_rms_mag"] < 0.02, res
        assert res["frames"][0]["preview_jpeg"].startswith("data:image/jpeg;base64,"), "Missing JPEG preview"

        # 3. Verify time-binning collapses 3 frames within 2 min into 1 high-precision binned point
        binned = fpe.apply_time_binning(res["frames"], bin_minutes=5.0)
        assert len(binned) == 1 and binned[0]["n_binned"] == 3, binned

    print("BACKEND_PRO_FITS_PASS (stack reject + G-channel + ADU guard + <0.02m accuracy + binning)")


def test_frontend_pro_fits_ui():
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

      const btnPro = document.getElementById("btnModeProFits");
      const panel = document.getElementById("proFitsStudioPanel");
      btnPro.click();
      const proActive = document.body.classList.contains("astrolab-pro-fits") && panel.style.display === "flex";

      // Inject mock result & test Blink Animator + KPIs + Transfer
      const mockRes = {
        ok: true,
        meta: { telescope: "S30 Pro", object: "W UMa", bayer: "GRBG", exptime: 20 },
        frames_processed: 2,
        rejected_stacks_count: 1,
        avg_sat_refs_rejected: 12.0,
        median_fwhm_arcsec: 3.4,
        median_ck_rms_mag: 0.0103,
        median_merr: 0.004,
        median_sky_adu: 1480,
        ms_per_frame: 55.0,
        total_ms: 110.0,
        zp_range_mag: 0.05,
        linearity_points: [
          { cat_mag: 6.2, inst_mag: -13.7, peak_adu: 49200, saturated: true },
          { cat_mag: 9.4, inst_mag: -11.1, peak_adu: 18500, saturated: false }
        ],
        frames: [
          { index: 0, registration: {matrix:[1,0,0,1,0,0]}, date_obs: "2026-11-16T00:32:00", mag: 8.037, merr: 0.004, peak_adu: 29000, target_saturated: false, fwhm_arcsec: 3.4, r_ap_norm: 0.02, overlay_stars: [{ role: "target", label: "W UMa", nx: 0.5, ny: 0.5 }] },
          { index: 1, registration: {matrix:[1,0,0,1,0.01,0]}, date_obs: "2026-11-16T00:32:30", mag: 8.041, merr: 0.004, peak_adu: 28800, target_saturated: false, fwhm_arcsec: 3.5, r_ap_norm: 0.02, overlay_stars: [{ role: "target", label: "W UMa", nx: 0.51, ny: 0.5 }] }
        ],
        csv_text: "Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),EXP,EXP mid(JD),Band,Source\nW UMa,Non-reference star,145.939,55.953,3,,8.0370,0.0040,20.0s,2461360.522160,TG,AstroLab-PRO-FITS"
      };

      window.AstroLabProFits.renderResult(mockRes);
      const kpiVisible = document.getElementById("proFitsKpiStrip").style.display === "grid";
      const playerVisible = document.getElementById("proFitsPlayerBox").style.display === "block";
      const linVisible = document.getElementById("proFitsLinearityBox").style.display === "block";
      const hudBefore = document.getElementById("proFitsHudOverlay").textContent;
      document.getElementById("btnProNextFrame").click();
      const hudAfterNext = document.getElementById("proFitsHudOverlay").textContent;

      // Test Play/Pause toggle
      document.getElementById("btnProAnimPlayPause").click();
      const playingText = document.getElementById("btnProAnimPlayPause").textContent;
      document.getElementById("btnProAnimPlayPause").click();

      // Verify Section 1 (#accObserverStar) stays visible in PRO mode (no tab switching!)
      const sec1VisibleInPro = window.getComputedStyle(document.getElementById("accObserverStar")).display !== "none";
      // Verify Fullscreen Lightbox modal opens & closes
      document.getElementById("btnProFullscreenViewer").click();
      const lightboxOpened = document.getElementById("proFitsLightboxModal").classList.contains("open");
      document.getElementById("btnCloseProLightbox").click();
      // Missing validated observation metadata is explicitly Lab-only, not an exportable FITS result.
      const direct = document.getElementById("btnProDirectConvertAavso");
      const relativeBlocked = direct.disabled && window.getAstroLabScientificDatasetState().blockReason === "NO_ELIGIBLE_FITS";
      document.getElementById("btnProSendToLabAndAavso").click();
      const transferredToLab = document.getElementById("starid").value === "W UMa" &&
        document.getElementById("accConvertSection").hasAttribute("open") &&
        window.getAstroLabScientificDatasetState().blockReason === "NO_ELIGIBLE_FITS";
      document.getElementById("btnCloseFullPageLc")?.click();
      // Confirm a correctly shaped validated FITS observation can enter the export preparation workflow.
      const g = id=>document.getElementById(id);
      g("obscode").value="TEST";
      const verifiedTarget=await window.qaVerifyCatalogue("W UMa",145.939,55.953,"000-BBQ-676","TEST-CHART");
      if(!verifiedTarget?.verified || verifiedTarget.chartid!=="TEST-CHART")throw Error("Synthetic official target proof missing");
      const header="Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Source,JD Mid";
      const row="W UMa,Non-reference star,145.939,55.953,3,/,8.0370,0.0040,100,100,20s,2026.11.16 00:31:50,2461360.522044,,2026.11.16 00:32:10,2461360.522276,,true,300,FITS_VSP,2461360.522160";
      const meta={jd_mid:2461360.522160,jd_start:2461360.522044,jd_end:2461360.522276,target_id:"W UMa",target_ra_deg:145.939,target_dec_deg:55.953,source:"FITS_VSP",identity_verified:true,calibrated:true,aavso_eligible:true,reject_reasons:[],filter:"TG",transformed:false,mtype:"STD",chartid:"TEST-CHART",comparisons:[{id:"C1",catalog_mag:9.4,inst_mag:-10},{id:"C2",catalog_mag:10.1,inst_mag:-9.3},{id:"C3",catalog_mag:11.0,inst_mag:-8.4}],check:{id:"K1",catalog_mag:10.0,calculated_mag:10.01,inst_mag:-9.39},cname:"ENSEMBLE",cmag:"na",kname:"K1",kmag:"-9.39",mag:8.037,merr:.004,target_saturated:false,valid_refs:3,time_scale:"JD_UTC"};
      const verified={...mockRes,uncalibrated_differential:false,aavso_eligible:true,exportable_count:1,
        csv_text:header+"\n"+row,export_csv_text:header+"\n"+row,observation_metadata:[meta],observations:[meta]};
      window.AstroLabProFits.renderResult(verified);
      const verifiedCanPrepare = !direct.disabled && window.getAstroLabScientificDatasetState().blockReason === "";
      if(verifiedCanPrepare) direct.click();
      const transferredToAavso = g("starid").value === "W UMa" && g("accConvertSection").hasAttribute("open");
      // Changing a scientific configuration cannot re-register stale eligible FITS data.
      const ignoreCsv=g("chkProIgnoreCsv");ignoreCsv.checked=!ignoreCsv.checked;
      ignoreCsv.dispatchEvent(new Event("change",{bubbles:true}));
      const staleTransferBlocked = direct.disabled && g("btnProSendToLabAndAavso").disabled &&
        window.AstroLabProFits.sendToLabAndAavso() === false &&
        window.getAstroLabScientificDatasetState().blockReason === "NO_VERIFIED_SOURCE";
      const proControlsPresent = Boolean(document.getElementById("chkProIgnoreCsv")) && Boolean(document.getElementById("chkProStabilizeAnim")) && Boolean(document.getElementById("proFitsCkCanvas"));

      return JSON.stringify({
        proActive,
        sec1VisibleInPro,
        kpiVisible,
        playerVisible,
        linVisible,
        lightboxOpened,
        proControlsPresent,
        hudAdvanced: hudBefore.includes("#1/2") && hudAfterNext.includes("#2/2"),
        animToggled: playingText.includes("⏸"),
        relativeBlocked,
        transferredToLab,
        verifiedCanPrepare,
        transferredToAavso,
        staleTransferBlocked,
        driftGuarded: (function() {
          // Verify stabilization clamps normal drift <=10% and rejects huge target jump (0.90 -> 0.05) or missing target (peak_adu=0)
          const st = window.AstroLabProFits._getState();
          st.previewFrames = [
            { target_nx: 0.50, target_ny: 0.90, peak_adu: 25000 },
            { target_nx: 0.52, target_ny: 0.88, peak_adu: 25000 },
            { target_nx: 0.48, target_ny: 0.05, peak_adu: 25000 },
            { target_nx: 0.10, target_ny: 0.10, peak_adu: 0 }
          ];
          const offNormal = window.AstroLabProFits._getStabilizeOffset(st.previewFrames[1], 640, 960);
          const offJump = window.AstroLabProFits._getStabilizeOffset(st.previewFrames[2], 640, 960);
          const offMiss = window.AstroLabProFits._getStabilizeOffset(st.previewFrames[3], 640, 960);
          return Math.abs(offNormal.dx) <= 64 && Math.abs(offNormal.dy) <= 96
            && offJump.dx === 0 && offJump.dy === 0
            && offMiss.dx === 0 && offMiss.dy === 0;
        })()
      });
    })()
    """
    res = json.loads(loc.eval_in_browser(with_catalog_fixture(bundled), test_js, port=9296, await_promise=True, wait_ms=1500))
    print("FRONTEND_PRO_FITS_RESULT:", json.dumps(res))
    for k, v in res.items():
        assert v is True, f"Frontend PRO FITS assertion failed: {k}={v}"
    print("FRONTEND_PRO_FITS_PASS (3-mode switch + KPIs + Blink Animator + 1-click transfer)")


if __name__ == "__main__":
    test_backend_fits_engine()
    test_frontend_pro_fits_ui()
    print("=== V1.6.0-ALPHA PRO FITS AUTOTEST: ALL PASS ===")

