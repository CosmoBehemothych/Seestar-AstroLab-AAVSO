#!/usr/bin/env python3
"""Dependency-security regression for installed direct pins, never uses real credentials.

The vulnerable certifi bundle fingerprint is from GHSA-6q48-6c7w-9gw2.
Some managed interpreters preinstall a root independently of certifi; that is
reported explicitly. Windows system-trust fallback remains, with verified TLS,
so host CA maintenance is not replaced by this check.
"""
import base64
from email.message import Message
import hashlib
from importlib.metadata import version
import io
from pathlib import Path
import re
import ssl
import sys
import urllib.error
import urllib.request
from unittest.mock import patch

import certifi
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Source_and_Build/backend"))
import astrolab_backend_core as core
import fits_photometry_engine as fits

REVOKED_EMSIGN_G3 = "86a1ecba089c4a8d3bbe2734c612ba341d813e043cf9e8a862cd5c57a36bbe6b"

def hashes(ctx):
    return {hashlib.sha256(c).hexdigest() for c in ctx.get_ca_certs(binary_form=True)}

def verify_context(ctx):
    assert isinstance(ctx, ssl.SSLContext)
    assert ctx.check_hostname and ctx.verify_mode == ssl.CERT_REQUIRED

def main():
    assert version("certifi") == "2026.11.20"
    assert version("Pillow") == "13.0.0"
    bundle = Path(certifi.where()).read_text(encoding="ascii")
    bundle_hashes = {hashlib.sha256(ssl.PEM_cert_to_DER_cert(c)).hexdigest()
                     for c in re.findall(r"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", bundle, re.S)}
    assert len(bundle_hashes) > 80 and REVOKED_EMSIGN_G3 not in bundle_hashes
    svc = core.AavsoNativeAndStorageService
    initial = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    actual = svc._build_ssl_context()
    verify_context(actual)
    assert bundle_hashes <= hashes(actual), "Runtime context did not load the approved bundle"
    if REVOKED_EMSIGN_G3 in hashes(initial):
        print("TLS_HOST_PRELOAD_NOTICE: interpreter independently preloads affected CA; bundle itself does not trust it")
    else:
        assert REVOKED_EMSIGN_G3 not in hashes(actual), "certifi-backed context trusts the affected CA"
    system = ssl.create_default_context()
    verify_context(system)
    print("TLS_SYSTEM_CA_DIAGNOSTIC", "affected root present" if REVOKED_EMSIGN_G3 in hashes(system) else "affected root absent")

    # Actual authorization routing: only allow approved HTTPS AAVSO hosts.
    # No real keys or network requests; verify kwargs and handler state.
    synthetic = "Token QA-placeholder-not-real"
    with patch("urllib.request.build_opener") as build, patch("urllib.request.urlopen") as public:
        auth = urllib.request.Request("https://apps.aavso.org/v2/api/observations/photometry/",
                                      headers={"Authorization": synthetic})
        build.return_value.open.return_value = object()
        svc._urlopen_with_ssl_fallback(auth)
        public.assert_not_called()
        handler, redirect = build.call_args.args
        verify_context(handler._context)
        assert build.return_value.open.call_args.args[0].get_header("Authorization") == synthetic
        for url in ("https://example.invalid/", "http://apps.aavso.org/", "https://apps.aavso.org:8443/", "https://name@apps.aavso.org/"):
            try:
                redirect.redirect_request(auth, None, 302, "Found", Message(), url)
            except urllib.error.HTTPError as error:
                assert error.code == 403
            else:
                raise AssertionError("Unsafe credential redirect accepted")
        same = redirect.redirect_request(auth, None, 302, "Found", Message(), "https://apps.aavso.org/v2/api/observations/photometry/?page=2")
        assert same.get_header("Authorization") == synthetic
        for url in ("http://apps.aavso.org/", "https://example.invalid/"):
            try:
                svc._urlopen_with_ssl_fallback(urllib.request.Request(url, headers={"Authorization": synthetic}))
            except ValueError:
                pass
            else:
                raise AssertionError("Unsafe credential origin accepted")
        assert build.call_count == 1
        assert public.call_count == 0
    with patch("urllib.request.urlopen") as public:
        fits._urlopen_safe(urllib.request.Request("https://www.aavso.org/"))
        verify_context(public.call_args.kwargs["context"])
        assert bundle_hashes <= hashes(public.call_args.kwargs["context"])
    print("CERTIFI_BUNDLE_AND_VERIFIED_ROUTING_PASS")

    # Baseline from 1.6.1 (Pillow 11.2.1, NumPy 2.2.6), same array, exact reported measurement values.
    y, x = np.mgrid[:96, :96]
    g = np.rint(1200 + 12000 * np.exp(-0.5 * (((x-42.25)/1.4)**2 + ((y-53.4)/1.6)**2))).astype(np.float32)
    expected = {"ellipticity":0.109,"flux":156329.2,"fwhm_arcsec":15.81,"fwhm_px":3.31,
                "inst_mag":-12.9851,"merr":0.001572,"noise_model":"SOURCE_AND_BACKGROUND",
                "peak_adu":12647.0,"saturated":False,"sky_adu":1200.0,"sky_std":1.0,
                "snr":690.9,"x":42.2,"y":53.3}
    measured = fits.measure_star_aperture_and_psf(g,g,42,53,gain_e_per_adu=1.5)
    assert measured == expected, measured
    encoded = fits.render_preview_jpeg_b64(g)
    assert encoded.startswith("data:image/jpeg;base64,")
    image = Image.open(io.BytesIO(base64.b64decode(encoded.split(",", 1)[1], validate=True)))
    assert image.format == "JPEG" and image.size == (96,96) and image.mode == "RGB"
    pixels = np.asarray(image)
    assert pixels[53,42].min() >= 240 and pixels[0,0].max() <= 15
    print("FITS_MEASUREMENT_BASELINE_EXACT_AND_JPEG_RENDER_PASS")

if __name__ == "__main__":
    main()
