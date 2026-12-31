#!/usr/bin/env python3
"""
Seestar AstroLab AAVSO v1.6.2 — Original Pure-NumPy PRO FITS Aperture Photometry Engine.

Zero external astronomy library dependencies (no astropy/scipy required):
- Native FITS reader supporting 16-bit signed + BZERO/BSCALE and 32-bit float frames.
- Optional Master Dark & Master Flat calibration (single master FITS or folder median stack).
- Strict stretched-stack rejection (accepts only raw single linear subframes).
- No-demosaic Bayer green-channel extraction (GRBG/RGGB/GBRG/BGGR) preserving linearity.
- Real G-channel peak ADU saturation guard (default 45,000 ADU for Seestar ~49-51k G ceiling).
- Bivariate/elliptical 2nd-moment PSF/FWHM + ellipticity + robust sigma-clipped sky annulus.
- Three star-matching modes:
    1) Paired Seestar per-frame CSV coordinates (when present and not ignored),
    2) Pure-FITS + Built-in WCS/TAN-Projection AAVSO VSP Astrometric Matcher (zero CSV needed!),
    3) Interactive Click-to-Select stars (custom T / C1..Cn / K / Excluded) or pure-FITS ensemble.
- Automatic bad-frame quality rejection (FWHM defocus, wind ellipticity, cloud ΔZP, target SAT).
- Independent Check Star (C−K) time-series stability & optional B−V color transformation (TG → V).
- Standard 19-column Seestar CSV output for seamless SIMBAD comparison, Lab & AAVSO Extended export.
"""
from __future__ import annotations

import base64
import csv
import io
import json
import math
import pathlib
import re
import time
import urllib.parse
import ssl
from collections import Counter
import urllib.request
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
try:
    from . import plate_astrometry as pa
except ImportError:
    import plate_astrometry as pa
try:
    from .csv_schema import finite_number, angular_distance_arcsec, same_star_id, select_target_candidate, canonical_star_key
except ImportError:
    from csv_schema import finite_number, angular_distance_arcsec, same_star_id, select_target_candidate, canonical_star_key

try:
    from PIL import Image
    HAS_PIL = True
except Exception:
    HAS_PIL = False


DEFAULT_ADU_CEILING = 45000.0  # Safe linear ceiling below Seestar's ~49,000-51,900 ADU G-channel cap
_VSP_CACHE: Dict[str, Dict[str, Any]] = {}
_SIMBAD_COORD_CACHE: Dict[str, str] = {}



def _urlopen_safe(req: urllib.request.Request, timeout: float = 5.5):
    """Catalog identities are trustworthy only over verified TLS (no insecure fallback)."""
    ctx = ssl.create_default_context()
    try:
        import certifi
        ctx.load_verify_locations(certifi.where())
    except (ImportError, OSError):
        pass
    return urllib.request.urlopen(req, timeout=timeout, context=ctx)


def precess_jnow_to_j2000(ra_deg: float, dec_deg: float, jd: float) -> Tuple[float, float]:
    """
    Exact IAU 1976 / Meeus reverse equatorial precession from epoch-of-date (JNow) back to J2000.0.
    ZWO Seestar writes apparent/JNow RA/DEC into FITS headers without EQUINOX; converting back
    to J2000.0 eliminates the ~0.47 deg offset against SIMBAD and AAVSO VSP.
    """
    t = (jd - 2451545.0) / 36525.0  # Julian centuries since J2000.0
    if abs(t) < 1e-4:
        return ra_deg, dec_deg
    # IAU 1976 Lieske precession angles (arcseconds -> radians) from J2000 to date, then inverted
    zeta = math.radians((2306.2181 * t + 0.30188 * t * t + 0.017998 * t * t * t) / 3600.0)
    z = math.radians((2306.2181 * t + 1.09468 * t * t + 0.018203 * t * t * t) / 3600.0)
    theta = math.radians((2004.3109 * t - 0.42665 * t * t - 0.041833 * t * t * t) / 3600.0)

    # Reverse rotation: R_z(zeta) * R_y(-theta) * R_z(z) applied to JNow unit vector
    ra_r = math.radians(ra_deg)
    dec_r = math.radians(dec_deg)
    x = math.cos(dec_r) * math.cos(ra_r)
    y = math.cos(dec_r) * math.sin(ra_r)
    z0 = math.sin(dec_r)

    # Step 1: rotate by +z around Z (inverse of -z)
    cz, sz = math.cos(z), math.sin(z)
    x1 = cz * x + sz * y
    y1 = -sz * x + cz * y
    z1 = z0

    # Step 2: rotate by -theta around Y (inverse of +theta)
    ct, st = math.cos(theta), math.sin(theta)
    x2 = ct * x1 + st * z1
    y2 = y1
    z2 = -st * x1 + ct * z1

    # Step 3: rotate by +zeta around Z (inverse of -zeta)
    ce, se = math.cos(zeta), math.sin(zeta)
    x3 = ce * x2 + se * y2
    y3 = -se * x2 + ce * y2
    z3 = z2

    ra2000 = math.degrees(math.atan2(y3, x3)) % 360.0
    dec2000 = math.degrees(math.asin(max(-1.0, min(1.0, z3))))
    return ra2000, dec2000


def _iso_to_jd(date_str: str) -> Optional[float]:
    s = str(date_str or "").strip()
    if not s:
        return None
    s = s.replace(" ", "T")
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    elif "+" not in s[10:] and "-" not in s[10:]:
        s = s + "+00:00"
    try:
        dt = datetime.fromisoformat(s).astimezone(timezone.utc)
        return dt.timestamp() / 86400.0 + 2440587.5
    except Exception:
        return None


def _fits_time(header: Dict[str, str], iso_keys, numeric_keys):
    """Resolve explicit absolute FITS dates, JD or MJD. Do not treat mission offsets as JD."""
    for key in iso_keys:
        if key in header:
            jd = _iso_to_jd(header[key])
            if jd is not None:
                return jd
    for key in numeric_keys:
        if key not in header:
            continue
        v = finite_number(header[key])
        if v is not None:
            if key.startswith("MJD") and 0 < v < 100000:
                return v + 2400000.5
            if 2400000 < v < 2600000:
                return v
            if key in ("EXPSTART", "EXPEND") and 30000 < v < 100000:
                return v + 2400000.5
    return None


def _tangent_projection(ra, dec, ra0, dec0, scale):
    """IAU FITS WCS TAN/gnomonic: Calabretta & Greisen (2002), A&A 395, 1077."""
    a, d, a0, d0 = map(math.radians, (ra, dec, ra0, dec0))
    da = a-a0
    den = math.sin(d0)*math.sin(d) + math.cos(d0)*math.cos(d)*math.cos(da)
    if den <= 0 or scale <= 0:
        return None
    xi = math.cos(d)*math.sin(da)/den
    eta = (math.cos(d0)*math.sin(d)-math.sin(d0)*math.cos(d)*math.cos(da))/den
    return math.degrees(xi)*3600/scale, math.degrees(eta)*3600/scale


def _known_catalog_target(target_catalog):
    if not isinstance(target_catalog, dict):
        return None
    name = str(target_catalog.get("name") or target_catalog.get("id") or target_catalog.get("auid") or "").strip()
    ra = finite_number(target_catalog.get("ra_deg", target_catalog.get("ra")))
    dec = finite_number(target_catalog.get("dec_deg", target_catalog.get("dec")))
    if not name or ra is None or dec is None or abs(dec)>90 or target_catalog.get("verified", target_catalog.get("identity_verified")) is not True:
        return None
    return {"name": name, "id": str(target_catalog.get("id") or name), "auid": target_catalog.get("auid"), "ra": ra%360., "dec": dec}


def _identified_star_id(star):
    identifier = str(star.get("auid") or star.get("id") or star.get("name") or "").strip()
    if not identifier or re.fullmatch(r"(?:C|K|T|REF|TARGET|CHECK|SAT|UNKNOWN|NONE|NA)\s*\d*", identifier, re.I):
        return None
    return identifier


def _jd_to_iso(jd: Optional[float]) -> str:
    if jd is None or not math.isfinite(jd):
        return ""
    try:
        ts = (jd - 2440587.5) * 86400.0
        dt = datetime.fromtimestamp(ts, tz=timezone.utc)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return ""


def _parse_ra_dec_from_filename(name: str) -> Tuple[Optional[float], Optional[float]]:
    """Parses RA/DEC from Seestar filenames like 'Magnitude_09h 42m 39s +56° 06′ 03″_20.0s_...'."""
    m = re.search(
        r"(\d{1,2})h\s*(\d{1,2})m\s*(\d{1,2}(?:\.\d+)?)s\s*([+\-])(\d{1,2})[°d]\s*(\d{1,2})[′'m]\s*(\d{1,2}(?:\.\d+)?)",
        str(name or ""),
    )
    if not m:
        return None, None
    try:
        ra = (float(m.group(1)) + float(m.group(2)) / 60.0 + float(m.group(3)) / 3600.0) * 15.0
        sign = -1.0 if m.group(4) == "-" else 1.0
        dec = sign * (float(m.group(5)) + float(m.group(6)) / 60.0 + float(m.group(7)) / 3600.0)
        return ra, dec
    except Exception:
        return None, None


def _read_raw_fits_2d(path: pathlib.Path | str) -> Tuple[Dict[str, str], Optional[np.ndarray], str]:
    """Low-level pure-NumPy 2D FITS reader returning (header, float32_img, error_str)."""
    p = pathlib.Path(path)
    header: Dict[str, str] = {}
    try:
        with open(p, "rb") as f:
            end_found = False
            while True:
                block = f.read(2880)
                if not block:
                    break
                end_found = False
                for i in range(0, 2880, 80):
                    card = block[i:i + 80].decode("ascii", errors="ignore")
                    key = card[:8].strip()
                    if key == "END":
                        end_found = True
                        break
                    if "=" in card[8:10]:
                        raw_val = card[10:].strip()
                        if raw_val.startswith("'"):
                            m = re.match(r"'((?:[^']|'')*)'", raw_val)
                            raw_val = m.group(1).replace("''", "'").strip() if m else ""
                        else:
                            raw_val = raw_val.split("/",1)[0].strip()
                        header[key] = raw_val
                if end_found:
                    break
            if not end_found:
                return header, None, "Missing FITS END header card"

            naxis = int(float(header.get("NAXIS", "0") or 0))
            naxis1 = int(float(header.get("NAXIS1", "0") or 0))
            naxis2 = int(float(header.get("NAXIS2", "0") or 0))
            bitpix = int(float(header.get("BITPIX", "16") or 16))
            bzero = float(header.get("BZERO", "0") or 0.0)
            bscale = float(header.get("BSCALE", "1") or 1.0)
            if naxis != 2 or naxis1 <= 0 or naxis2 <= 0:
                return header, None, f"NAXIS={naxis} ({naxis1}x{naxis2})"
            npix = naxis1 * naxis2
            if bitpix == 16:
                raw = np.fromfile(f, dtype=">i2", count=npix).reshape((naxis2, naxis1))
                img = raw.astype(np.float32) * np.float32(bscale) + np.float32(bzero)
            elif bitpix == -32:
                img = np.fromfile(f, dtype=">f4", count=npix).reshape((naxis2, naxis1)).astype(np.float32) * np.float32(bscale) + np.float32(bzero)
            elif bitpix == 8:
                raw = np.fromfile(f, dtype=np.uint8, count=npix).reshape((naxis2, naxis1))
                img = raw.astype(np.float32) * np.float32(bscale) + np.float32(bzero)
            else:
                return header, None, f"Unsupported BITPIX={bitpix}"
            return header, img, ""
    except Exception as e:
        return header, None, str(e)


def load_calibration_master(path_str: str, mode: str = "dark", max_frames: int = 25) -> Tuple[Optional[np.ndarray], int, str]:
    """
    Loads a Master Dark or Master Flat from either a single .fit/.fits file or a folder of frames.
    Computes median combination in pure NumPy. Normalizes flat by median (safe floor 0.15).
    """
    s = str(path_str or "").strip()
    if not s:
        return None, 0, ""
    p = pathlib.Path(s)
    if not p.exists():
        return None, 0, f"Calibration path not found: {s}"
    files: List[pathlib.Path] = []
    if p.is_file() and p.suffix.lower() in (".fit", ".fits"):
        files = [p]
    elif p.is_dir():
        files = sorted(
            [f for f in p.iterdir() if f.is_file() and f.suffix.lower() in (".fit", ".fits")],
            key=lambda x: x.name.lower(),
        )[:max_frames]
    if not files:
        return None, 0, f"No .fit/.fits files found in {s}"

    arrays: List[np.ndarray] = []
    ref_profile = None
    ref_shape: Optional[Tuple[int, int]] = None
    for fp in files:
        h, arr, _ = _read_raw_fits_2d(fp)
        if arr is None or not np.isfinite(arr).all():
            continue
        profile = tuple(h.get(k) for k in ("TELESCOP", "INSTRUME", "GAIN", "EXPTIME", "BAYERPAT", "ROWORDER", "FILTER"))
        if ref_shape is None:
            ref_shape, ref_profile = arr.shape, profile
        if arr.shape != ref_shape or profile != ref_profile:
            return None, 0, "Calibration frames differ in shape/instrument/gain/exposure/Bayer/filter"
        arrays.append(arr)
    if not arrays:
        return None, 0, f"Could not read valid 2D FITS from {s}"

    master = arrays[0].copy() if len(arrays) == 1 else np.median(np.stack(arrays, axis=0), axis=0).astype(np.float32)
    if mode == "flat":
        # Normalize each 2x2 Bayer sub-lattice (R, G1, G2, B) independently by its own median
        norm = np.ones_like(master, dtype=np.float32)
        h2, w2 = (master.shape[0] // 2) * 2, (master.shape[1] // 2) * 2
        any_ok = False
        for dy in (0, 1):
            for dx in (0, 1):
                sub = master[dy:h2:2, dx:w2:2]
                med = float(np.median(sub))
                if med > 1.0:
                    any_ok = True
                    ch = sub / np.float32(med)
                    norm[dy:h2:2, dx:w2:2] = np.where(ch < 0.15, np.float32(np.nan), ch).astype(np.float32)
                else:
                    return None, 0, "Flat channel median too low"
        if not any_ok:
            return None, 0, "Flat frame median too low"
        master = norm
    return master, len(arrays), ""


def resolve_star_name_by_coords(ra_deg: float, dec_deg: float, radius_arcsec: float = 120.0) -> Optional[str]:
    """Queries SIMBAD TAP cone search around FITS RA/DEC when OBJECT header is missing or generic."""
    key = f"{ra_deg:.3f},{dec_deg:.3f}"
    if key in _SIMBAD_COORD_CACHE:
        return _SIMBAD_COORD_CACHE[key] or None
    try:
        r_deg = max(0.01, radius_arcsec / 3600.0)
        adql = (
            f"SELECT TOP 5 main_id, otype_txt, DISTANCE(POINT('ICRS', ra, dec), "
            f"POINT('ICRS', {ra_deg:.6f}, {dec_deg:.6f})) AS dist "
            f"FROM basic WHERE CONTAINS(POINT('ICRS', ra, dec), "
            f"CIRCLE('ICRS', {ra_deg:.6f}, {dec_deg:.6f}, {r_deg:.5f})) = 1 "
            f"ORDER BY dist ASC"
        )
        url = "https://simbad.cds.unistra.fr/simbad/sim-tap/sync?request=doQuery&lang=adql&format=json&query=" + urllib.parse.quote(adql)
        req = urllib.request.Request(url, headers={"User-Agent": "Seestar-AstroLab-AAVSO/1.6.2"})
        with _urlopen_safe(req, timeout=4.5) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        rows = data.get("data") or []
        if rows:
            # Prefer variable star (V*, EB*, RR*, etc.) if present, otherwise closest object
            best = rows[0][0]
            for row in rows:
                ot = str(row[1] or "")
                if "*" in ot and any(k in ot for k in ("V*", "EB", "RR", "Cep", "LP", "CV", "Mir")):
                    best = row[0]
                    break
            clean = re.sub(r"^V\*\s+", "", str(best or "").strip())
            clean = re.sub(r"\s+", " ", clean)
            _SIMBAD_COORD_CACHE[key] = clean
            return clean
    except Exception:
        pass
    _SIMBAD_COORD_CACHE[key] = ""
    return None


def fetch_aavso_vsp_stars(
    ra_deg: float,
    dec_deg: float,
    fov_arcmin: float = 65.0,
    mag_limit: float = 14.5,
) -> Optional[Dict[str, Any]]:
    """
    Fetches official AAVSO VSP photometric comparison star sequence around (RA, DEC).
    Returns {'chartid': ..., 'stars': [{'auid', 'ra', 'dec', 'vmag', 'bv', 'label'}]}.
    """
    key = f"{ra_deg:.3f},{dec_deg:.3f},{fov_arcmin:.0f},{mag_limit:.1f}"
    if key in _VSP_CACHE:
        return _VSP_CACHE[key]
    try:
        url = (
            f"https://app.aavso.org/vsp/api/chart/?format=json"
            f"&ra={ra_deg:.6f}&dec={dec_deg:.6f}&fov={fov_arcmin:.1f}&maglimit={mag_limit:.1f}"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "Seestar-AstroLab-AAVSO/1.6.2"})
        with _urlopen_safe(req, timeout=5.5) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        phot = data.get("photometry") or []
        stars = []
        for s in phot:
            ra_s = s.get("ra")
            dec_s = s.get("dec")
            if ra_s is None or dec_s is None:
                continue
            # VSP returns RA/DEC as sexagesimal strings or floats
            ra_v = _parse_sexagesimal(ra_s, is_ra=True)
            dec_v = _parse_sexagesimal(dec_s, is_ra=False)
            if ra_v is None or dec_v is None:
                continue
            vmag = None
            vmag_error = None
            bmag = None
            for b in (s.get("bands") or []):
                bn = str(b.get("band", "")).upper()
                if bn == "V" and b.get("mag") is not None:
                    vmag = float(b["mag"])
                    vmag_error = finite_number(b.get("error"))
                elif bn == "B" and b.get("mag") is not None:
                    bmag = float(b["mag"])
            if vmag is None:
                continue
            bv = round(bmag - vmag, 3) if (bmag is not None) else None
            stars.append({
                "auid": str(s.get("auid") or ""),
                "label": str(s.get("label") or f"{vmag:.1f}"),
                "ra": ra_v,
                "dec": dec_v,
                "vmag": vmag,
                "vmag_error": vmag_error,
                "bv": bv,
            })
        out = {"chartid": str(data.get("chartid") or ""), "stars": stars}
        _VSP_CACHE[key] = out
        return out
    except Exception:
        return None


def _parse_sexagesimal(val: Any, is_ra: bool = False) -> Optional[float]:
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val or "").strip()
    if not s:
        return None
    try:
        return float(s)
    except Exception:
        pass
    parts = re.split(r"[:\s]+", s)
    if len(parts) < 2:
        return None
    try:
        sign = -1.0 if parts[0].startswith("-") else 1.0
        d = abs(float(parts[0]))
        m = float(parts[1])
        sec = float(parts[2]) if len(parts) >= 3 else 0.0
        deg = sign * (d + m / 60.0 + sec / 3600.0)
        return deg * 15.0 if is_ra else deg
    except Exception:
        return None


def match_vsp_stars_wcs(
    detected_stars: List[Dict[str, Any]],
    vsp_stars: List[Dict[str, Any]],
    ra0_deg: float,
    dec0_deg: float,
    gw: int,
    gh: int,
    g_scale_arcsec: float,
) -> Dict[str, Any]:
    """
    Lightweight pure-NumPy TAN-projection WCS astrometric matcher against AAVSO VSP stars.
    Solves camera rotation PA + parity + (dx, dy) offset around FITS (RA, DEC) without external binaries.
    """
    if len(detected_stars) < 3 or len(vsp_stars) < 3 or g_scale_arcsec <= 0:
        return {"solved": False, "matches": [], "n_matched": 0}

    # True TAN projection, including the RA=0/360 wrap.
    vsp_xy = []
    for vs in vsp_stars:
        xy = _tangent_projection(vs["ra"], vs["dec"], ra0_deg, dec0_deg, g_scale_arcsec)
        if xy is None:
            continue
        xi, eta = xy
        if abs(xi) <= gw * 0.75 and abs(eta) <= gh * 0.75:
            vsp_xy.append((xi, eta, vs))
    if len(vsp_xy) < 3:
        return {"solved": False, "matches": [], "n_matched": 0}

    det_pts = np.array([[s["x"] - gw / 2.0, s["y"] - gh / 2.0] for s in detected_stars[:30]], dtype=np.float64)
    vsp_pts = np.array([[p[0], p[1]] for p in vsp_xy], dtype=np.float64)

    best_score = -1
    best_params = None
    tol_px = max(7.0, min(14.0, 25.0 / max(g_scale_arcsec, 1.0)))

    # Coarse search: 72 angles (5 deg step) x 2 parities
    for parity in (-1.0, 1.0):
        vp = vsp_pts.copy()
        vp[:, 0] *= parity
        for deg in range(0, 360, 5):
            rad = math.radians(deg)
            c, s = math.cos(rad), math.sin(rad)
            rot = np.column_stack([vp[:, 0] * c - vp[:, 1] * s, vp[:, 0] * s + vp[:, 1] * c])
            # Nearest-neighbor vote assuming center offset within ~80 px
            diff_x = det_pts[:, 0:1] - rot[None, :, 0]
            diff_y = det_pts[:, 1:2] - rot[None, :, 1]
            dist2 = diff_x * diff_x + diff_y * diff_y
            # Quick check with zero shift + median shift of closest pairs
            min_idx = np.argmin(dist2, axis=1)
            min_d = np.sqrt(dist2[np.arange(len(det_pts)), min_idx])
            near = min_d < 85.0
            if int(np.count_nonzero(near)) < 3:
                continue
            dx_med = float(np.median(diff_x[near, min_idx[near]]))
            dy_med = float(np.median(diff_y[near, min_idx[near]]))
            d2_shifted = (diff_x - dx_med) ** 2 + (diff_y - dy_med) ** 2
            hits = int(np.count_nonzero(np.min(d2_shifted, axis=0) <= tol_px * tol_px))
            if hits > best_score:
                best_score = hits
                best_params = (parity, float(deg), dx_med, dy_med)

    if best_params is None or best_score < 3:
        return {"solved": False, "matches": [], "n_matched": 0}

    # Fine refinement around best angle (+/- 5 deg, 0.25 deg step)
    parity, base_deg, best_dx, best_dy = best_params
    vp = vsp_pts.copy()
    vp[:, 0] *= parity
    best_rms = 1e9
    best_matches: List[Tuple[int, int, float]] = []
    best_pa = base_deg
    fine_tol = max(4.5, tol_px * 0.7)

    for step_i in range(-20, 21):
        deg = base_deg + step_i * 0.25
        rad = math.radians(deg)
        c, s = math.cos(rad), math.sin(rad)
        rot = np.column_stack([vp[:, 0] * c - vp[:, 1] * s, vp[:, 0] * s + vp[:, 1] * c])
        diff_x = det_pts[:, 0:1] - rot[None, :, 0]
        diff_y = det_pts[:, 1:2] - rot[None, :, 1]
        d2 = (diff_x - best_dx) ** 2 + (diff_y - best_dy) ** 2
        # Refine translation using matches within 15px
        m_det = np.argmin(d2, axis=0)
        m_dist = np.sqrt(d2[m_det, np.arange(len(rot))])
        ok_mask = m_dist <= 15.0
        if int(np.count_nonzero(ok_mask)) < 3:
            continue
        dx_ref = float(np.median(diff_x[m_det[ok_mask], ok_mask]))
        dy_ref = float(np.median(diff_y[m_det[ok_mask], ok_mask]))
        d2_ref = (diff_x - dx_ref) ** 2 + (diff_y - dy_ref) ** 2
        m_det2 = np.argmin(d2_ref, axis=0)
        m_dist2 = np.sqrt(d2_ref[m_det2, np.arange(len(rot))])
        pairs = []
        used_det = set()
        for vi in np.argsort(m_dist2):
            if m_dist2[vi] <= fine_tol and int(m_det2[vi]) not in used_det:
                used_det.add(int(m_det2[vi]))
                pairs.append((int(m_det2[vi]), int(vi), float(m_dist2[vi])))
        if len(pairs) >= 3:
            rms = math.sqrt(sum(p[2] * p[2] for p in pairs) / len(pairs))
            if len(pairs) > len(best_matches) or (len(pairs) == len(best_matches) and rms < best_rms):
                best_matches = pairs
                best_rms = rms
                best_pa = deg % 360.0
                best_dx, best_dy = dx_ref, dy_ref

    if len(best_matches) < 4 or best_rms > 2.0:
        return {"solved": False, "matches": [], "n_matched": len(best_matches), "reason": "insufficient/poor fit"}

    matched_list = []
    for det_i, vsp_i, err_px in best_matches:
        vs = vsp_xy[vsp_i][2]
        st = detected_stars[det_i]
        matched_list.append({
            "det_idx": det_i,
            "x": st["x"],
            "y": st["y"],
            "auid": vs.get("auid"),
            "label": vs.get("label"),
            "ra": vs["ra"], "dec": vs["dec"],
            "cat_mag": vs["vmag"],
            "catalog_error": vs.get("vmag_error"),
            "bv": vs["bv"],
            "err_px": round(err_px, 2),
        })
    return {
        "solved": True,
        "matches": matched_list,
        "n_matched": len(matched_list),
        "pa_deg": round(best_pa, 2),
        "rms_px": round(best_rms, 2),
        "rms_arcsec": round(best_rms * g_scale_arcsec, 2),
        "parity": parity, "dx": best_dx, "dy": best_dy,
    }


def read_seestar_fits(
    path: pathlib.Path | str,
    master_dark: Optional[np.ndarray] = None,
    master_flat: Optional[np.ndarray] = None,
    calibration_headers: Optional[Dict[str, Dict[str,str]]] = None,
) -> Dict[str, Any]:
    """
    Fast pure-NumPy FITS reader for raw Seestar subframes with optional Master Dark/Flat calibration.
    """
    p = pathlib.Path(path)
    header, img, err = _read_raw_fits_2d(p)
    naxis = int(float(header.get("NAXIS", "0") or 0))
    naxis1 = int(float(header.get("NAXIS1", "0") or 0))
    naxis2 = int(float(header.get("NAXIS2", "0") or 0))
    exptime = float(header.get("EXPTIME", header.get("EXPOSURE", "0")) or 0.0)
    totalexp = float(header.get("TOTALEXP", "0") or 0.0)
    stackcnt = int(float(header.get("STACKCNT", header.get("NCOMBINE", header.get("NIMAGES", "1"))) or 1))
    bayer = str(header.get("BAYERPAT", "")).strip().upper()

    # Strict stretched/stacked FITS guard (Cloudy Nights / AAVSO linearity requirement)
    is_stack = False
    reject_reason = ""
    if naxis != 2:
        is_stack = True
        reject_reason = f"NAXIS={naxis} (debayered RGB stack — only raw 2D Bayer subframes allowed)"
    elif stackcnt > 1:
        is_stack = True
        reject_reason = f"STACKCNT={stackcnt} (stacked/stretched FITS rejected for linear photometry)"
    elif exptime > 0 and totalexp > exptime * 1.5:
        is_stack = True
        reject_reason = f"TOTALEXP={totalexp:.1f}s > EXPTIME={exptime:.1f}s (stacked FITS rejected)"

    if is_stack:
        return {
            "ok": False,
            "rejected_stack": True,
            "reason": reject_reason,
            "filename": p.name,
            "header": header,
        }
    if img is None:
        return {"ok": False, "rejected_stack": False, "reason": err or "Invalid FITS", "filename": p.name, "header": header}

    # Capture raw pre-calibration pixels for true sensor ADU saturation check
    raw_img = img
    cal_errors = []
    dark_applied = flat_applied = False
    for mode, master in (("dark", master_dark), ("flat", master_flat)):
        if master is None:
            continue
        if master.shape != img.shape:
            cal_errors.append(mode + " shape mismatch")
            continue
        mh = (calibration_headers or {}).get(mode, {})
        fields = ("TELESCOP", "INSTRUME", "GAIN", "BAYERPAT", "ROWORDER") + (("EXPTIME",) if mode == "dark" else ("FILTER",))
        if mh and any(mh.get(k) != header.get(k) for k in fields):
            cal_errors.append(mode + " camera/gain/exposure/Bayer/filter mismatch")
            continue
        if mode == "dark":
            mt, st = finite_number(mh.get("CCD-TEMP")), finite_number(header.get("CCD-TEMP"))
            if mt is not None and st is not None and abs(mt-st)>5:
                cal_errors.append("dark temperature mismatch (>5 C)")
                continue
            img = (img-master).astype(np.float32); dark_applied = True
        else:
            img = (img/master).astype(np.float32); flat_applied = True

    # Check FITS ROWORDER (BOTTOM-UP flips vertical Bayer parity)
    roworder = str(header.get("ROWORDER", "")).strip().upper()
    eff_bayer = bayer
    if roworder == "BOTTOM-UP" and bayer in ("RGGB", "BGGR", "GRBG", "GBRG"):
        flip_map = {"RGGB": "GBRG", "GBRG": "RGGB", "GRBG": "BGGR", "BGGR": "GRBG"}
        eff_bayer = flip_map.get(bayer, bayer)

    # No-demosaic Bayer green-channel extraction (raw_g_max tracks true pre-calibration ADU peak)
    h2 = (naxis2 // 2) * 2
    w2 = (naxis1 // 2) * 2
    if eff_bayer in ("RGGB", "BGGR"):
        g1 = img[0:h2:2, 1:w2:2]
        g2 = img[1:h2:2, 0:w2:2]
        g_img = 0.5 * (g1 + g2)
        g_max = np.maximum(raw_img[0:h2:2, 1:w2:2], raw_img[1:h2:2, 0:w2:2])
        is_bayer_half = True
    elif eff_bayer in ("GRBG", "GBRG"):
        g1 = img[0:h2:2, 0:w2:2]
        g2 = img[1:h2:2, 1:w2:2]
        g_img = 0.5 * (g1 + g2)
        g_max = np.maximum(raw_img[0:h2:2, 0:w2:2], raw_img[1:h2:2, 1:w2:2])
        is_bayer_half = True
    else:
        g_img = img
        g_max = raw_img
        is_bayer_half = False

    # Compute exact pixel scale
    xpix_um = float(header.get("XPIXSZ", "2.9") or 2.9)
    focal_mm = float(header.get("FOCALLEN", "250.0") or 250.0)
    full_scale_arcsec = (206.265 * xpix_um / focal_mm) if focal_mm > 0 else 2.39
    g_scale_arcsec = full_scale_arcsec * (2.0 if is_bayer_half else 1.0)

    # Explicit absolute timing. FITS Rots et al. (2015), UTC only for AAVSO export.
    jd_start = _fits_time(header, ("DATE-OBS", "DATE-BEG", "EXPSTART"), ("JD-OBS", "MJD-OBS", "MJD-BEG", "EXPSTART"))
    jd_end = _fits_time(header, ("DATE-EXP", "DATE-END", "EXPEND"), ("JD-END", "MJD-END", "EXPEND"))
    time_scale = str(header.get("TIMESYS", "UTC")).strip().upper()
    time_error = None
    if time_scale != "UTC":
        time_error = "unsupported non-UTC FITS time scale"
    jd_mid = None
    if jd_start is not None and jd_end is not None:
        if jd_end > jd_start:
            jd_mid = jd_start + (jd_end-jd_start)/2
            if exptime > 0 and abs((jd_end-jd_start)*86400-exptime) > max(5., .5*exptime):
                time_error = time_error or "exposure interval mismatch"
        else:
            time_error = time_error or "invalid exposure interval"
    elif jd_start is not None and exptime > 0:
        jd_end = jd_start + exptime/86400
        jd_mid = jd_start + exptime/172800
    else:
        mid = _fits_time(header, ("DATE-AVG",), ("JD-AVG", "MJD-AVG"))
        if mid is not None and exptime > 0:
            jd_mid, jd_start, jd_end = mid, mid-exptime/172800., mid+exptime/172800.
        else:
            time_error = time_error or "missing exposure midpoint"

    ra_deg = None
    dec_deg = None
    if "RA" in header:
        _ra_raw = str(header["RA"]).strip()
        ra_deg = _parse_sexagesimal(_ra_raw, is_ra=(":" in _ra_raw or " " in _ra_raw))
    elif "CRVAL1" in header:
        _ra_raw = str(header["CRVAL1"]).strip()
        ra_deg = _parse_sexagesimal(_ra_raw, is_ra=(":" in _ra_raw or " " in _ra_raw))
    if "DEC" in header:
        dec_deg = _parse_sexagesimal(header["DEC"], is_ra=False)
    elif "CRVAL2" in header:
        dec_deg = _parse_sexagesimal(header["CRVAL2"], is_ra=False)
    if ra_deg is None or dec_deg is None:
        fn_ra, fn_dec = _parse_ra_dec_from_filename(p.name)
        ra_deg = ra_deg if ra_deg is not None else fn_ra
        dec_deg = dec_deg if dec_deg is not None else fn_dec

    # RAW pointing and WCS CRVAL are distinct from the measured target. Only apply the
    # verified Seestar missing-EQUINOX JNow rule to identifiable Seestar data; FK5 explicit
    # equinox need not be J2000. Other coordinate systems must not be silently re-labelled.
    coord_system = str(header.get("RADESYS", header.get("RADECSYS", ""))).strip().upper()
    eq = finite_number(header.get("EQUINOX", header.get("EPOCH")))
    sensor = " ".join(str(header.get(k,"")) for k in ("TELESCOP","INSTRUME","CREATOR","PRODUCER"))
    if coord_system in ("FK4", "FK4-NO-E"):
        # No FK4/B1950 conversion is implemented; do not advertise J2000 pointing.
        ra_deg,dec_deg=None,None
    if ra_deg is not None and dec_deg is not None and coord_system not in ("ICRS", "FK4", "FK4-NO-E"):
        if eq is not None and eq != 2000 and coord_system in ("FK5", ""):
            ra_deg, dec_deg = precess_jnow_to_j2000(ra_deg, dec_deg, 2451545.0 + (eq-2000.0)*365.25)
        elif eq is None and not coord_system and jd_mid is not None and "seestar" in sensor.lower() and "RA" in header:
            ra_deg, dec_deg = precess_jnow_to_j2000(ra_deg, dec_deg, jd_mid)

    return {
        "ok": True,
        "rejected_stack": False,
        "filename": p.name,
        "path": str(p),
        "header": header,
        "g_img": g_img,
        "g_max": g_max,
        "is_bayer_half": is_bayer_half,
        "full_shape": (naxis2, naxis1),
        "g_shape": g_img.shape,
        "full_scale_arcsec": full_scale_arcsec,
        "g_scale_arcsec": g_scale_arcsec,
        "exptime": exptime,
        "gain": float(header.get("GAIN", "0") or 0.0),
        "ccd_temp": float(header.get("CCD-TEMP", "0") or 0.0) if "CCD-TEMP" in header else None,
        "bayer": bayer or "UNKNOWN",
        "filter": str(header.get("FILTER", "")).strip().upper(),
        "time_scale": time_scale, "time_error": time_error,
        "dark_applied": dark_applied, "flat_applied": flat_applied, "calibration_errors": cal_errors,
        "pixel_scale_estimated": "XPIXSZ" not in header or "FOCALLEN" not in header,
        "raw_adu_verified": finite_number(header.get("BITPIX"))==16 and (finite_number(header.get("BSCALE")) if "BSCALE" in header else 1.)==1.,
        "e_per_adu": finite_number(header.get("E_PER_ADU")),
        "object": header.get("OBJECT", "").strip(),
        "telescope": header.get("TELESCOP", header.get("CREATOR", "")).strip(),
        "ra_deg": ra_deg,
        "dec_deg": dec_deg,
        "site_lat": float(header["SITELAT"]) if "SITELAT" in header else None,
        "site_lon": float(header["SITELONG"]) if "SITELONG" in header else None,
        "date_obs": header.get("DATE-OBS", ""),
        "date_exp": header.get("DATE-EXP", ""),
        "jd_start": jd_start,
        "jd_end": jd_end,
        "jd_mid": jd_mid,
    }


def _robust_sky(vals: np.ndarray) -> Tuple[float, float]:
    """Sigma-clipped median and robust std (MAD * 1.4826) of sky annulus pixels."""
    if vals.size == 0:
        return 0.0, 1.0
    med = float(np.median(vals))
    mad = float(np.median(np.abs(vals - med)))
    sigma = max(1.4826 * mad, 1.0)
    clipped = vals[np.abs(vals - med) <= 2.8 * sigma]
    if clipped.size < 5:
        return med, sigma
    med2 = float(np.median(clipped))
    mad2 = float(np.median(np.abs(clipped - med2)))
    return med2, max(1.4826 * mad2, 1.0)


def measure_star_aperture_and_psf(
    g_img: np.ndarray,
    g_max: np.ndarray,
    cx: float,
    cy: float,
    r_ap: float = 3.5,
    r_in: float = 6.0,
    r_out: float = 10.0,
    adu_ceiling: float = DEFAULT_ADU_CEILING,
    g_scale_arcsec: float = 4.78,
    search_radius: int = 5,
    gain_e_per_adu: Optional[float] = None,
    green_samples: int = 2,
) -> Optional[Dict[str, Any]]:
    """
    Refines star centroid in a local box, measures elliptical (bivariate) 2nd-moment FWHM,
    estimates sigma-clipped sky background in [r_in, r_out], and computes net aperture flux,
    peak G-channel ADU, saturation flag, SNR, and photometric error (MERR).
    """
    h, w = g_img.shape
    pad = int(math.ceil(r_out)) + search_radius + 2
    ix0, iy0 = int(round(cx)), int(round(cy))
    if ix0 < pad or ix0 >= w - pad or iy0 < pad or iy0 >= h - pad:
        return None

    sb = g_img[iy0 - search_radius:iy0 + search_radius + 1, ix0 - search_radius:ix0 + search_radius + 1]
    if not np.isfinite(sb).all():
        return None
    loc_y, loc_x = np.unravel_index(int(np.argmax(sb)), sb.shape)
    px = ix0 - search_radius + loc_x
    py = iy0 - search_radius + loc_y

    ro = int(math.ceil(r_out)) + 1
    if px < ro or px >= w - ro or py < ro or py >= h - ro:
        return None
    cut = g_img[py - ro:py + ro + 1, px - ro:px + ro + 1]
    cut_max = g_max[py - ro:py + ro + 1, px - ro:px + ro + 1]
    if not np.isfinite(cut).all() or not np.isfinite(cut_max).all():
        return None
    yy, xx = np.mgrid[-ro:ro + 1, -ro:ro + 1]
    rr2 = xx * xx + yy * yy

    ann_mask = (rr2 >= r_in * r_in) & (rr2 <= r_out * r_out)
    sky_med, sky_std = _robust_sky(cut[ann_mask])
    n_sky = int(np.count_nonzero(ann_mask))

    ap_mask = rr2 <= r_ap * r_ap
    net_cut = cut - sky_med
    w_mask = ap_mask & (net_cut > max(2.0 * sky_std, 1.0))
    if int(np.count_nonzero(w_mask)) < 2:
        w_mask = ap_mask

    weights = np.maximum(net_cut[w_mask], 0.0)
    w_sum = float(np.sum(weights))
    if w_sum <= 0:
        return None

    dx = float(np.sum(xx[w_mask] * weights) / w_sum)
    dy = float(np.sum(yy[w_mask] * weights) / w_sum)
    dx = max(-2.0, min(2.0, dx))
    dy = max(-2.0, min(2.0, dy))
    final_x = px + dx
    final_y = py + dy

    # 5x5 sub-pixel oversampled aperture weights (eliminates binary pixel-jump noise on undersampled PSF)
    sub_offs = np.array([-0.4, -0.2, 0.0, 0.2, 0.4], dtype=np.float32)
    r2_lim = r_ap * r_ap
    rr2_c = (xx - dx) ** 2 + (yy - dy) ** 2
    ap_mask_c = rr2_c <= (r_ap + 0.75) ** 2
    frac_w = np.zeros_like(cut, dtype=np.float32)
    # Fast exact check: fully inside -> 1.0, boundary ring -> 5x5 sub-pixel integration
    inside_full = rr2_c <= max(0.0, r_ap - 0.75) ** 2
    frac_w[inside_full] = 1.0
    border = ap_mask_c & (~inside_full)
    if np.any(border):
        bx = (xx[border] - dx)[:, None, None] + sub_offs[None, :, None]
        by = (yy[border] - dy)[:, None, None] + sub_offs[None, None, :]
        frac_w[border] = np.mean((bx * bx + by * by) <= r2_lim, axis=(1, 2)).astype(np.float32)
    n_ap = float(np.sum(frac_w))
    flux = float(np.sum(net_cut * frac_w))
    if flux <= 0 or n_ap <= 0:
        return None

    peak_adu = float(np.max(cut_max[ap_mask_c]))
    saturated = bool(peak_adu >= adu_ceiling)

    peak_net = float(np.max(net_cut[ap_mask_c]))
    core_mask = ap_mask_c & (net_cut >= max(0.25 * peak_net, 3.0 * sky_std))
    if int(np.count_nonzero(core_mask)) < 3:
        core_mask = w_mask
    c_weights = np.maximum(net_cut[core_mask], 0.0)
    c_sum = float(np.sum(c_weights))
    xm = xx[core_mask] - dx
    ym = yy[core_mask] - dy
    mxx = float(np.sum(c_weights * xm * xm) / max(c_sum, 1e-6))
    myy = float(np.sum(c_weights * ym * ym) / max(c_sum, 1e-6))
    mxy = float(np.sum(c_weights * xm * ym) / max(c_sum, 1e-6))
    tr = mxx + myy
    disc = math.sqrt(max(0.0, (mxx - myy) ** 2 + 4.0 * mxy * mxy))
    lam1 = max(0.08, 0.5 * (tr + disc))
    lam2 = max(0.08, 0.5 * (tr - disc))
    sigma_maj = math.sqrt(lam1)
    sigma_min = math.sqrt(lam2)
    fwhm_px = 2.35482 * 1.24 * math.sqrt(0.5 * (lam1 + lam2))
    fwhm_arcsec = fwhm_px * g_scale_arcsec
    ellipticity = max(0.0, min(0.95, 1.0 - (sigma_min / sigma_maj)))

    # Variance in the same ADU units as averaged G1/G2. Weights enter as w^2;
    # median sky-estimation variance APPROX pi/2 times mean-estimator variance.
    # GAIN is usually a camera setting, not measured electrons per ADU. If no
    # explicit gain calibration is available, this is a background-noise lower bound,
    # not a full shot-noise or total SNR estimate. See Howell (1989), PASP 101, 616.
    ap2 = float(np.sum(frac_w**2))
    var_bg = (sky_std**2) * (ap2 + math.pi/2.0*n_ap**2/max(n_sky, 1))
    gain = finite_number(gain_e_per_adu)
    noise_complete = gain is not None and gain > 0
    var_source = float(np.sum(np.maximum(net_cut,0.) * frac_w**2))/(max(1,green_samples)*gain) if noise_complete else 0.
    snr = flux / math.sqrt(max(var_bg+var_source, 1e-20))
    merr = 1.085736/snr if snr > 0 else math.inf
    inst_mag = -2.5 * math.log10(flux)

    return {
        "x": round(final_x, 2),
        "y": round(final_y, 2),
        "flux": round(flux, 1),
        "inst_mag": round(inst_mag, 5),
        "peak_adu": round(peak_adu, 1),
        "saturated": saturated,
        "sky_adu": round(sky_med, 1),
        "sky_std": round(sky_std, 2),
        "snr": round(snr, 1),
        "merr": round(min(merr, 9.999), 6),
        "noise_model": "SOURCE_AND_BACKGROUND" if noise_complete else "BACKGROUND_ONLY_LOWER_LIMIT",
        "fwhm_px": round(fwhm_px, 2),
        "fwhm_arcsec": round(fwhm_arcsec, 2),
        "ellipticity": round(ellipticity, 3),
    }


def detect_stars_in_green(
    g_img: np.ndarray,
    g_max: np.ndarray,
    adu_ceiling: float = DEFAULT_ADU_CEILING,
    g_scale_arcsec: float = 4.78,
    max_stars: int = 35,
    r_ap: float = 3.5,
) -> List[Dict[str, Any]]:
    """Fast vectorized NumPy star detector (no SciPy needed)."""
    h, w = g_img.shape
    sample = g_img[::4, ::4]
    bg_med, bg_std = _robust_sky(sample.ravel())
    thresh = bg_med + max(8.0 * bg_std, 40.0)

    core = g_img[1:-1, 1:-1]
    is_max = (
        (core > thresh)
        & (core >= g_img[0:-2, 0:-2]) & (core >= g_img[0:-2, 1:-1]) & (core >= g_img[0:-2, 2:])
        & (core >= g_img[1:-1, 0:-2]) & (core > g_img[1:-1, 2:])
        & (core >= g_img[2:, 0:-2]) & (core >= g_img[2:, 1:-1]) & (core >= g_img[2:, 2:])
    )
    ys, xs = np.nonzero(is_max)
    if ys.size == 0:
        return []
    ys = ys + 1
    xs = xs + 1
    peaks = g_img[ys, xs]
    order = np.argsort(peaks)[::-1]

    stars: List[Dict[str, Any]] = []
    min_sep2 = (r_ap * 3.0) ** 2
    for idx in order[:max_stars * 4]:
        x, y = float(xs[idx]), float(ys[idx])
        if x < 16 or x >= w - 16 or y < 16 or y >= h - 16:
            continue
        if any((x - s["x"]) ** 2 + (y - s["y"]) ** 2 < min_sep2 for s in stars):
            continue
        m = measure_star_aperture_and_psf(
            g_img, g_max, x, y, r_ap=r_ap, r_in=r_ap + 2.5, r_out=r_ap + 6.5,
            adu_ceiling=adu_ceiling, g_scale_arcsec=g_scale_arcsec, search_radius=3
        )
        if m and m["snr"] >= 8.0:
            stars.append(m)
            if len(stars) >= max_stars:
                break
    return stars


def render_preview_jpeg_b64(g_img: np.ndarray, max_dim: int = 840, quality: int = 76) -> str:
    """Renders a natural un-darkened astronomical preview (no background black-crushing, max-pooled stars)."""
    if not HAS_PIL:
        return ""
    h, w = g_img.shape
    step = max(1, int(max(h, w) / max_dim))
    if step > 1:
        hh = (h // step) * step
        ww = (w // step) * step
        small = g_img[:hh, :ww].reshape(hh // step, step, ww // step, step).max(axis=(1, 3))
    else:
        small = g_img

    med = float(np.median(small))
    mad = float(np.median(np.abs(small - med)))
    sigma = max(1.4826 * mad, 4.0)
    # Natural black point below sky median (zero artificial frame darkening/crushing)
    bp = max(0.0, med - 1.5 * sigma)
    wp = max(med + 35.0 * sigma, float(np.percentile(small, 99.95)))
    if wp <= bp + 20.0:
        wp = bp + 200.0
    norm = np.clip((small - bp) / (wp - bp), 0.0, 1.0)
    stretched = np.arcsinh(norm * 6.0) / math.asinh(6.0)
    u8 = np.clip(stretched * 255.0, 0, 255).astype(np.uint8)
    im = Image.fromarray(u8, mode="L").convert("RGB")
    if max(im.size) > max_dim:
        im.thumbnail((max_dim, max_dim), Image.Resampling.BILINEAR)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=quality, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _parse_paired_seestar_csv(csv_path: pathlib.Path, object_hint: str = "", target_ra=None, target_dec=None) -> Optional[Dict[str, Any]]:
    """Strictly select a named/coordinate-matched target and carry reference provenance."""
    if not csv_path.exists():
        return None
    try:
        text = csv_path.read_text(encoding="utf-8-sig", errors="replace")
        lines = text.splitlines()
        rows = list(csv.DictReader(lines, delimiter=";" if lines[0].count(";") > lines[0].count(",") else ","))
    except (OSError, ValueError, IndexError, csv.Error):
        return None
    targets, refs = [], []
    for r in rows:
        row = {str(k).strip().lower(): v for k,v in r.items() if k}
        rtype = str(row.get("type", "")).strip().lower()
        x,y = finite_number(row.get("x axis")),finite_number(row.get("y axis"))
        if x is None or y is None:
            continue
        star = {"name": str(row.get("name") or "").strip(), "id": str(row.get("auid") or row.get("name") or "").strip(),
                "ra": finite_number(row.get("ra")), "dec": finite_number(row.get("dec")), "x_full":x,"y_full": y,
                "seestar_mag": finite_number(row.get("mag(obs)")), "seestar_merr": finite_number(row.get("mag(err)")),
                "seestar_snr": finite_number(row.get("snr")), "cat_mag": finite_number(row.get("reference magnitude")),
                "csv_jd_start":finite_number(row.get("exp start(jd)")),"csv_jd_end":finite_number(row.get("exp end(jd)"))}
        if rtype == "non-reference star": targets.append(star)
        elif rtype == "reference star" and star["cat_mag"] is not None:
            refs.append(star)
    target = select_target_candidate(targets, object_hint, target_ra, target_dec)
    if target is None and not refs:
        return None
    return {"target": target, "refs": refs, "candidates": targets}


def _reference_identity(star, vsp_stars):
    # Firmware reference labels are often blanks. Only identify when actual coordinates
    # and magnitude agree with a single official VSP sequence star.
    candidates = [(angular_distance_arcsec(star.get("ra"),star.get("dec"),c.get("ra"),c.get("dec")),c)
                  for c in vsp_stars if finite_number(c.get("vmag")) is not None and
                  abs(float(c["vmag"])-float(star["cat_mag"])) <= .10]
    candidates.sort(key=lambda t:t[0])
    if not candidates or candidates[0][0] > 8. or (len(candidates)>1 and candidates[1][0]-candidates[0][0]<3.):
        return dict(star, id=None, identity_verified=False)
    m=candidates[0][1]
    return dict(star, id=m.get("auid") or None, auid=m.get("auid") or None, identity_verified=bool(m.get("auid")), bv=m.get("bv"), chartid=m.get("chartid"), catalog_mag=m.get("vmag"), catalog_error=m.get("vmag_error"))


def _measurement_record(star, measured, zero_point=None):
    cat = finite_number(star.get("catalog_mag",star.get("cat_mag")))
    return {
        "id":_identified_star_id(star) if star.get("identity_verified") is True else None,
        "catalog_mag":cat,"inst_mag":measured["inst_mag"],
        "calculated_mag": measured["inst_mag"]+zero_point if zero_point is not None else None,
        "catalog_error":finite_number(star.get("catalog_error")),"bv":finite_number(star.get("bv")),
        "ra_deg":finite_number(star.get("ra_deg",star.get("ra"))),"dec_deg":finite_number(star.get("dec_deg",star.get("dec"))),
        "x":float(measured["x"]),"y":float(measured["y"]),"merr":measured["merr"],
        "saturated":measured["saturated"], "noise_model":measured["noise_model"],
    }


def apply_time_binning(frames: List[Dict[str, Any]], bin_minutes: float) -> List[Dict[str, Any]]:
    """Display-only time bins. Never average distinct provenance/targets/passbands.
    Effective epoch uses the same inverse variance weights as flux. Original exposure
    extents are retained; they are not substituted for the effective time. Raw eligible
    observations are exported unbinned to avoid ambiguous C/K/uncertainty semantics.
    """
    if bin_minutes <= 0 or len(frames) < 2:
        return frames
    valid=[f for f in frames if finite_number(f.get("jd_mid")) is not None and finite_number(f.get("mag")) is not None and not f.get("rejected")]
    if not valid: return []
    valid.sort(key=lambda f:f["jd_mid"]); t0=valid[0]["jd_mid"]; buckets={}
    for f in valid:
        key=(math.floor((f["jd_mid"]-t0)/(bin_minutes/1440.)),f.get("target_id"),f.get("source",f.get("mode")),f.get("filter"),f.get("transformed"),f.get("calibrated"))
        buckets.setdefault(key,[]).append(f)
    out=[]
    for grp in buckets.values():
        if len(grp)==1: out.append(dict(grp[0],n_binned=1));continue
        sig=np.array([finite_number(f.get("merr")) or math.inf for f in grp]); w=np.where((sig>0)&np.isfinite(sig),1/np.maximum(sig,1e-6)**2,0.)
        if not w.sum(): w=np.ones(len(grp));
        w=w/w.sum(); mag=np.array([f["mag"] for f in grp]); flux=10**(-.4*(mag-mag[0])); meanflux=float(np.dot(w,flux));
        # Propagate flux-space errors using the same weights and preserve an empirical
        # scatter floor; correlations are unknown, so no claimed total-error reduction.
        ferr=.4*math.log(10)*flux*sig
        propagated=math.sqrt(float(np.dot(w*w,ferr*ferr)))/(0.4*math.log(10)*meanflux) if np.isfinite(ferr).all() else None
        err=max(propagated or 0.,float(np.std(mag,ddof=1)),float(np.median(sig))) if np.isfinite(sig).all() else None
        jd=float(t0+np.dot(w,[f["jd_mid"]-t0 for f in grp])); result=dict(grp[0],jd_mid=round(jd,9),mag=round(float(mag[0]-2.5*math.log10(meanflux)),6),merr=err,
            jd_start=min(f.get("jd_start") or f["jd_mid"] for f in grp),jd_end=max(f.get("jd_end") or f["jd_mid"] for f in grp),n_binned=len(grp),aavso_eligible=False,eligible=False)
        result["reject_reasons"]=["Binned display only; export uses original unbinned observations"]
        out.append(result)
    return sorted(out,key=lambda f:f["jd_mid"])


def _profile_header(path_str):
    p=pathlib.Path(path_str) if path_str else None
    if not p or not p.exists(): return {}
    f=p if p.is_file() else next(iter(sorted(q for q in p.iterdir() if q.suffix.lower() in (".fit",".fits"))),None)
    return _read_raw_fits_2d(f)[0] if f else {}


def _position_in_solved_frame(catalog, fr, solution):
    xy=_tangent_projection(catalog["ra"],catalog["dec"],fr["ra_deg"],fr["dec_deg"],fr["g_scale_arcsec"])
    if xy is None:return None
    x,y=xy; x*=solution["parity"]; a=math.radians(solution["pa_deg"]); gh,gw=fr["g_shape"]
    return x*math.cos(a)-y*math.sin(a)+solution["dx"]+gw/2, x*math.sin(a)+y*math.cos(a)+solution["dy"]+gh/2


def _csv_observations(rows):
    out=io.StringIO(); w=csv.writer(out,lineterminator="\n")
    w.writerow(["Name","Type","RA","DEC","Valid Reference Stars","Reference magnitude","Mag(obs)","Mag(err)","X Axis","Y Axis","EXP","EXP start","EXP start(JD)","EXP start(MJD)","EXP end","EXP end(JD)","EXP end(MJD)","Is Variable","SNR","Source","JD Mid","Band","MTYPE","TRANS","Export Eligible"])
    fmt=lambda x,n=6:f"{x:.{n}f}" if finite_number(x) is not None else ""
    for r in rows:
        jd,mag=finite_number(r.get("jd_mid")),finite_number(r.get("mag"))
        if jd is None or mag is None:continue
        js,je=finite_number(r.get("jd_start")),finite_number(r.get("jd_end")); exposure=finite_number(r.get("exptime"))
        w.writerow([r.get("display_name") or r.get("target_id") or "UNIDENTIFIED_LAB_ONLY","Non-reference star",fmt(r.get("target_ra_deg")),fmt(r.get("target_dec_deg")),r.get("valid_refs",0),"/",fmt(mag),fmt(r.get("merr")),fmt(r.get("target_x_full"),2),fmt(r.get("target_y_full"),2),fmt(exposure,3)+"s" if exposure else "",
                    r.get("date_obs") or _jd_to_iso(js),fmt(js),fmt(js-2400000.5) if js is not None else "",r.get("date_exp") or _jd_to_iso(je),fmt(je),fmt(je-2400000.5) if je is not None else "","1",fmt(r.get("snr"),1),r.get("source","FITS_RELATIVE"),fmt(jd),r.get("filter") or "UNKNOWN",r.get("mtype") or "DIF","YES" if r.get("transformed") else "NO","YES" if r.get("aavso_eligible") else "NO"])
    return out.getvalue()


def register_star_field(reference, current, width, height):
    """Robust rigid reference-to-current mapping from independent stellar centroids.

    Matching equal-distance pairs proposes rotation and translation; score against the
    whole star field, with unique matches, then refine by least squares. No target
    photometry is involved, so a saturated or absent target cannot disable alignment.
    Return None on sparse/ambiguous frames rather than attach a ring to a different star.
    """
    def points(stars):
        return np.asarray([[q["x"], q["y"]] for q in stars if q.get("snr", 0) >= 8 and not q.get("saturated")], dtype=float).reshape(-1, 2)
    ref, cur = points(reference), points(current)
    if min(len(ref), len(cur)) < 4:
        return None
    r1, r2 = np.triu_indices(min(len(ref), 14), 1)
    c1, c2 = np.triu_indices(len(cur), 1)
    rv = ref[r2] - ref[r1]
    cv = cur[c2] - cur[c1]
    rd, cd = np.linalg.norm(rv, axis=1), np.linalg.norm(cv, axis=1)
    ri, ci = np.where((rd[:, None] > 18.) & (np.abs(rd[:, None] - cd[None, :]) <= 2.5))
    if not len(ri):
        return None
    def score(a, b, tx, ty):
        mapped = np.stack((a[:, None]*ref[None, :, 0]-b[:, None]*ref[None, :, 1]+tx[:, None],
                           b[:, None]*ref[None, :, 0]+a[:, None]*ref[None, :, 1]+ty[:, None]), axis=-1)
        d2 = np.sum((mapped[:, :, None, :] - cur[None, None, :, :])**2, axis=-1)
        nearest = np.argmin(d2, axis=-1)
        distances = np.min(d2, axis=-1)
        return nearest, distances
    best = None
    candidates = []
    # Both orientations of a pair are necessary for field rotation (including 180°).
    for sign in (1, -1):
        angle = np.arctan2(sign*cv[ci, 1], sign*cv[ci, 0])-np.arctan2(rv[ri, 1], rv[ri, 0])
        aa, bb = np.cos(angle), np.sin(angle)
        r0, c0 = ref[r1[ri]], cur[(c1 if sign == 1 else c2)[ci]]
        tx, ty = c0[:, 0]-aa*r0[:, 0]+bb*r0[:, 1], c0[:, 1]-bb*r0[:, 0]-aa*r0[:, 1]
        for j in range(0, len(aa), 128):
            a, b, x, y = (v[j:j+128] for v in (aa, bb, tx, ty))
            nearest, distances = score(a,b,x,y)
            for k, (ns, ds) in enumerate(zip(nearest, distances)):
                inds=np.flatnonzero(ds<=2.5**2)
                if len(inds)<4 or len(set(ns[inds]))!=len(inds):
                    continue
                rank=(len(inds),-float(np.mean(ds[inds])))
                if best is None or rank>best[0]:
                    best=(rank, inds, ns[inds], (float(a[k]),float(b[k]),float(x[k]),float(y[k])))
                candidates.append((rank,(float(a[k]),float(b[k]),float(x[k]),float(y[k]))))
    if best is None or best[0][0] < max(4, math.ceil(.35*min(len(ref),len(cur)))):
        return None
    _, inds, ns, (a,b,tx,ty) = best
    # Reject geometrically distinct equally good solutions (repeated/symmetric fields).
    center=np.array([width/2,height/2])
    for rank,(ca,cb,cx,cy) in candidates:
        if rank[0]!=best[0][0] or -rank[1] > -best[0][1]+.5:
            continue
        if abs(a-ca)*max(width,height)+abs(b-cb)*max(width,height)>8 or math.hypot((a-ca)*center[0]-(b-cb)*center[1]+tx-cx,(b-cb)*center[0]+(a-ca)*center[1]+ty-cy)>5:
            return None
    src, dst = ref[inds], cur[ns]
    source_center, target_center = src.mean(axis=0), dst.mean(axis=0)
    u, v = src-source_center, dst-target_center
    angle=math.atan2(float(np.sum(u[:,0]*v[:,1]-u[:,1]*v[:,0])),float(np.sum(u*v)))
    a,b=math.cos(angle),math.sin(angle)
    tx,ty=target_center-np.array([[a,-b],[b,a]])@source_center
    mapped=src@np.array([[a,b],[-b,a]])+np.array([tx,ty])
    rms=float(np.sqrt(np.mean(np.sum((mapped-dst)**2,axis=1))))
    if rms>1.5:
        return None
    # Matrix maps normalized (reference x,y) to normalized current x,y, with original
    # pixel aspect ratio retained. Canvas and backend use the same mapping.
    return {"matrix":[a, b*width/height, -b*height/width, a, float(tx/width),float(ty/height)],
            "matched":len(inds),"rms_px":round(rms,3)}


def map_registered_xy(matrix, x, y):
    a,b,c,d,e,f=matrix
    return a*x+c*y+e, b*x+d*y+f


# Automatic selection never compares the Seestar Reference magnitude (which can
# be Gaia G) with the VSP Johnson V magnitude. It uses independently solved
# image geometry and the official VSP sequence only. A fixed ensemble is chosen
# on physical quality and jointly usable frames, before inspecting any C/K
# residuals. The thresholds are policy, not fitted to the target light curve.
_AUTO_COVERAGE = .80
_AUTO_MAX_COMPARISONS = 5
_AUTO_CAL_BLOCKERS = {"NO_CATALOG_ZERO_POINT", "UNVERIFIED_COMPARISON_IDENTITY", "NO_INDEPENDENT_VERIFIED_CHECK_STAR", "INVALID_MAG_OR_UNCERTAINTY", "CHECK_STAR_ZERO_POINT_RESIDUAL"}


def _auto_catalogue_matches(project, vsp_stars, geometry, detections, xy, r_ap, shape):
    """Unique association, reject aperture neighbours and duplicate catalogue IDs.

    Return official candidate descriptors and optional *measured* position priors.
    Predicted-only pixels are deliberately not exposed to the UI as measurements.
    """
    h,w=shape
    qs=[]
    for q in vsp_stars:
        ra,dec,v=map(finite_number,(q.get("ra"),q.get("dec"),q.get("vmag")))
        ident=str(q.get("auid") or "").strip()
        if not ident or ra is None or dec is None or v is None or not 0<=ra<=360 or not -90<=dec<=90:continue
        qs.append(dict(q,id=ident,identity_verified=True,catalog_mag=v,cat_mag=v,catalog_error=finite_number(q.get("vmag_error")),label=str(q.get("label") or ident)))
    if not qs:return []
    ids=Counter(q["id"] for q in qs)
    preds=project(pa._xy(qs)); gp=project(pa._xy(geometry)) if geometry else np.empty((0,2))
    ds=np.asarray([[q["x"],q["y"]] for q in detections],dtype=float).reshape(-1,2)
    out=[]
    for i,(q,p) in enumerate(zip(qs,preds)):
        reason="NONE"; at=None
        if ids[q["id"]]!=1:reason="DUPLICATE_CATALOGUE_ID"
        elif not np.all(np.isfinite(p)) or not (0<=p[0]<w and 0<=p[1]<h):reason="OUTSIDE_FIELD"
        elif math.hypot(*(p-xy))<=2*r_ap:reason="NEAR_TARGET"
        else:
            # Two catalogue positions in the same aperture cannot independently
            # identify two stars even when a single observed centroid is present.
            vd=np.linalg.norm(preds-p,axis=1);vd[i]=np.inf
            gd=np.linalg.norm(gp-p,axis=1) if len(gp) else np.empty(0)
            if np.any(vd<=2*r_ap) or np.count_nonzero(gd<=2*r_ap)>1:
                reason="BLENDED_CATALOGUE_POSITION"
            else:
                at=pa.associated(project,(q["ra"],q["dec"]),detections)
                if at is None:reason="AMBIGUOUS_IMAGE_ASSOCIATION"
                elif np.count_nonzero(np.linalg.norm(ds-np.array([at["x"],at["y"]]),axis=1)<=2*r_ap)>1:
                    reason="BLENDED_IMAGE_POSITION";at=None
        out.append((q,dict(q,x=at["x"],y=at["y"]) if at is not None else None,reason))
    return out


def _select_auto_series(frames, requested_check_id=None):
    """Choose one fixed C set and one K based only on physical coverage and quality.

    A check star is never selected by its closeness to the calibrated curve or
    catalogue residual; that test happens independently after selection. The
    same comparison set is required on every exportable frame.
    """
    total=len(frames); required=max(1,int(math.ceil(total*_AUTO_COVERAGE)))
    records={}; hits={}; snrs={}
    for fi,f in enumerate(frames):
        for ident,item in f.get("_auto_candidates",{}).items():
            q=item["q"];m=item.get("m");reason=item["reason"]
            rec=records.setdefault(ident,{"id":ident,"label":q["label"],"ra_deg":float(q["ra"]),"dec_deg":float(q["dec"]),"catalog_mag":float(q["vmag"]),"catalog_band":"V","catalog_error":finite_number(q.get("vmag_error")),"quality_frames":0,"seen_frames":0,"saturated_frames":0,"_reasons":Counter()})
            if m is not None:
                rec["seen_frames"]+=1
                if m["saturated"]:rec["saturated_frames"]+=1
            rec["_reasons"][reason]+=1
            if reason=="NONE":
                rec["quality_frames"]+=1;hits.setdefault(ident,set()).add(fi);snrs.setdefault(ident,[]).append(float(m["snr"]))
    for ident,rec in records.items():
        rec["median_snr"]=float(np.median(snrs[ident])) if ident in snrs else None
        reason_counts=rec.pop("_reasons")
        rec["status"]="eligible" if rec["quality_frames"]>=required else "rejected"
        rec["reason"]="NONE" if rec["status"]=="eligible" else ("LOW_SERIES_COVERAGE" if rec["quality_frames"] else sorted(reason_counts,key=lambda r:(-reason_counts[r],r))[0])
    def rank(ident):
        r=records[ident];e=r["catalog_error"]
        return (-r["quality_frames"],-(r["median_snr"] or 0.),e if e is not None else math.inf,ident)
    usable=sorted((i for i,r in records.items() if r["status"]=="eligible"),key=rank)
    best=None
    # Evaluate K candidates by *joint physical coverage* and deterministic quality,
    # never by residuals. Prefer >=2 comparisons when possible.
    for kid in ([requested_check_id] if requested_check_id is not None else usable):
        if kid not in usable:continue
        cids=[];joint=set(hits[kid]);choices=[x for x in usable if x!=kid]
        while choices and len(cids)<_AUTO_MAX_COMPARISONS:
            choices.sort(key=lambda i:(-len(joint & hits[i]),rank(i)))
            cid=choices.pop(0);both=joint & hits[cid]
            if len(both)<required:break
            cids.append(cid);joint=both
        if not cids:continue
        score=(int(len(cids)<2),-len(joint),-len(cids),rank(kid),tuple(cids))
        if best is None or score<best[0]:best=(score,cids,kid,len(joint))
    cids,kid,full=(best[1],best[2],best[3]) if best else ([],None,0)
    for ident in cids:records[ident].update(status="comparison",reason="NONE")
    if kid:records[kid].update(status="check",reason="NONE")
    status="selected" if best else ("override_rejected" if requested_check_id is not None else "insufficient_candidates" if any(f.get("_auto_geometry") for f in frames) else "no_verified_geometry")
    return {"enabled":True,"method":"VSP_WCS_SERIES","status":status,"comparison_ids":cids,"check_id":kid,"requested_check_id":requested_check_id,"frames_considered":total,"frames_with_full_set":full,"coverage_required":_AUTO_COVERAGE,"minimum_coverage_frames":required,"candidates":[records[i] for i in sorted(records,key=rank)]}


def _apply_auto_frame(f, selection):
    """Recalculate photometric outputs using exactly the fixed series C/K roles."""
    candidates=f.pop("_auto_candidates",{});tm=f.pop("_auto_target_measure",None);geometry=f.pop("_auto_geometry",False)
    cids=selection["comparison_ids"];kid=selection["check_id"]
    if not geometry:
        # Paired file can still show relative diagnostic flux, but it does not
        # supply an independent sky association or VSP standard magnitudes.
        f["catalogue_candidates"]=[]
        if "AUTO_CATALOGUE_GEOMETRY_REQUIRED" not in f["export_blockers"]:f["export_blockers"].append("AUTO_CATALOGUE_GEOMETRY_REQUIRED")
        if selection["status"]=="override_rejected":f["export_blockers"].append("AUTO_CHECK_OVERRIDE_REJECTED")
        return
    f["export_blockers"]=[b for b in f["export_blockers"] if b not in _AUTO_CAL_BLOCKERS]
    if selection["status"]=="override_rejected":f["export_blockers"].append("AUTO_CHECK_OVERRIDE_REJECTED")
    if f.get("chartid") in (None,"","na"):f["export_blockers"].append("NO_CATALOGUE_CHART_ID")
    comp=[candidates[i] for i in cids if i in candidates and candidates[i]["reason"]=="NONE"]
    complete=bool(cids) and len(comp)==len(cids)
    if not complete:f["export_blockers"].append("FIXED_COMPARISON_SET_INCOMPLETE")
    ckitem=candidates.get(kid) if kid else None
    if not ckitem or ckitem["reason"]!="NONE":
        ckitem=None;f["export_blockers"].append("NO_INDEPENDENT_VERIFIED_CHECK_STAR")
    zp=None;crecs=[];ck=None;merr=None;mag=None
    if complete:
        zps=[float(v["q"]["catalog_mag"])-v["m"]["inst_mag"] for v in comp]
        zp=float(np.median(zps));crecs=[_measurement_record(v["q"],v["m"],zp) for v in comp]
        # Preserve the fixed set. Reject an inconsistent frame instead of
        # silently removing a comparison and changing the ensemble zero point.
        if len(zps)>=3:
            residual=np.abs(np.array(zps)-zp);limit=max(.08,3.*1.4826*float(np.median(residual)))
            if np.any(residual>limit):f["export_blockers"].append("FIXED_COMPARISON_INCONSISTENT")
        if ckitem:ck=_measurement_record(ckitem["q"],ckitem["m"],zp)
        if tm is not None:
            mag=tm["inst_mag"]+zp
            scatter=1.4826*float(np.median(np.abs(np.array(zps)-zp))) if len(zps)>1 else 0.
            n=len(crecs);comp_var=sum(c["merr"]**2+(c.get("catalog_error") or 0.)**2 for c in crecs)/max(1,n)**2
            if n>1:comp_var*=math.pi/2
            merr=math.sqrt(tm["merr"]**2+comp_var+scatter**2/max(1,n))
    else:
        f["export_blockers"].append("NO_CATALOG_ZERO_POINT")
    if mag is None or merr is None or not 0<merr<1:f["export_blockers"].append("INVALID_MAG_OR_UNCERTAINTY")
    n=len(crecs);cname="ENSEMBLE" if n>=2 else crecs[0]["id"] if n==1 else None
    cmag=crecs[0]["inst_mag"] if n==1 else "na"
    kname=ck["id"] if ck else None;kmag=ck.get("inst_mag" if n==1 else "calculated_mag") if ck else None
    ckobs=ck["calculated_mag"] if ck else None;ckcat=ck["catalog_mag"] if ck else None
    ckres=ckobs-ckcat if ckobs is not None and ckcat is not None else None
    if ckres is not None and abs(ckres)>max(.1,3.*(merr or 0.)):f["export_blockers"].append("CHECK_STAR_ZERO_POINT_RESIDUAL")
    noise_complete=bool(tm and tm.get("noise_model")=="SOURCE_AND_BACKGROUND" and complete and all(c["noise_model"]=="SOURCE_AND_BACKGROUND" for c in crecs))
    f.update(calibrated=bool(complete),mtype="STD" if complete else "DIF",comparisons=crecs,check=ck,cname=cname,cmag=cmag,kname=kname,kmag=kmag,comparison_name=cname,comparison_mag=cmag,check_name=kname,check_mag=kmag,zero_point=zp,zp_mag=zp,valid_refs=n,mag=round(mag,6) if mag is not None else None,merr=round(merr,6) if merr is not None else None,ck_mag_obs=ckobs,ck_mag_ref=ckcat,ck_rms_mag=abs(ckres) if ckres is not None else None,noise_model="SOURCE_AND_BACKGROUND" if noise_complete else "BACKGROUND_ONLY_LOWER_LIMIT")
    # Display all real VSP candidates; only a measured association has an x/y.
    byid={r["id"]:r for r in selection["candidates"]}
    h,w=f["frame_shape"];public=[];over=[r for r in f["overlay_stars"] if r["role"]=="target"]
    for ident,item in sorted(candidates.items()):
        q=item["q"];m=item.get("m");reason=item["reason"];role="rejected" if reason!="NONE" else byid.get(ident,{}).get("status","eligible")
        if role=="rejected" and reason=="NONE":reason=byid.get(ident,{}).get("reason","LOW_SERIES_COVERAGE")
        row={"id":ident,"label":q["label"],"ra_deg":q["ra"],"dec_deg":q["dec"],"catalog_mag":q["catalog_mag"],"catalog_band":"V","status":role,"reason":reason,"nx":m["x"]/w if m else None,"ny":m["y"]/h if m else None,"peak_adu":m["peak_adu"] if m else None,"snr":m["snr"] if m else None,"saturated":bool(m and m["saturated"])}
        public.append(row)
        if m:
            marker_role="saturated" if m["saturated"] else "ref" if role=="comparison" else "check" if role=="check" else "candidate" if role=="eligible" else "excluded"
            label=(f"C{cids.index(ident)+1}" if role=="comparison" else "K" if role=="check" else q["label"])+f" · {q['catalog_mag']:.2f} V"
            over.append(dict(row,role=marker_role,label=label,auid=ident,identity_verified=True,cat_mag=q["catalog_mag"],catalog_error=q.get("catalog_error"),bv=q.get("bv"),chartid=q.get("chartid")))
    # Roles and reasons for absent stars remain in the series summary. Frame
    # payloads retain only bounded actual image associations (no projected-only
    # coordinates); avoid repeating the whole wide-field catalogue for every frame.
    f["catalogue_candidates"]=[r for r in public if r["nx"] is not None or r["id"] in cids or r["id"]==kid]
    # Put selected T/C/K first even if the VSP catalogue lists many rejected stars.
    over.sort(key=lambda r:({"target":0,"ref":1,"check":2,"saturated":3,"candidate":4,"excluded":5}.get(r["role"],6),str(r.get("id") or "")))
    f["overlay_stars"]=over[:50]
    f["saturated_refs_rejected"]=sum(1 for x in candidates.values() if x.get("m") and x["m"]["saturated"])

def analyze_fits_folder(
    folder_path: str | pathlib.Path,
    adu_ceiling: float = DEFAULT_ADU_CEILING,
    aperture_mult: float = 1.6,
    max_preview_frames: int = 250,
    bin_minutes: float = 0.0,
    generate_previews: bool = True,
    ignore_csv: bool = False,
    dark_path: str = "",
    flat_path: str = "",
    use_vsp_wcs: bool = True,
    star_name_hint: str = "",
    target_mag_hint: Optional[float] = None,
    custom_stars: Optional[Dict[str, Any]] = None,
    reject_cfg: Optional[Dict[str, Any]] = None,
    color_coeff_tg: float = 0.0,
    target_bv: Optional[float] = None,
    target_catalog: Optional[Dict[str, Any]] = None,
    gain_e_per_adu: Optional[float] = None,
    color_calibration_verified: bool = False,
    progress=None,
) -> Dict[str, Any]:
    """PRO aperture photometry. A measured frame and an AAVSO-exportable observation
    are different concepts: scientific provenance is checked independently on every row.
    No uncalibrated or unidentified frame can acquire STD merely by changing UI mode.
    """
    # Owner-approved temporary moratorium: the existing TG→V calculation is
    # not scientifically cleared. Reject a transformation request; do not
    # silently recalculate/rename formerly transformed values as TG.
    if finite_number(color_coeff_tg) not in (0., None) or color_calibration_verified is True:
        return {"ok":False,"error":"V_TRANSFORM_TEMPORARILY_DISABLED","errorCode":"V_TRANSFORM_TEMPORARILY_DISABLED"}
    def report(stage, **counts):
        # Callback failure must never affect the scientific calculation.
        if progress is not None:
            try: progress(stage, **counts)
            except Exception: pass
    report("prepare")
    t0=time.perf_counter(); folder=pathlib.Path(folder_path)
    if not folder.is_dir():return {"ok":False,"error":f"Folder not found: {folder_path}"}
    files=sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in (".fit",".fits"))
    if not files:return {"ok":False,"error":"No .fit / .fits files found in selected folder"}
    # Never infer linearity from a user-raised threshold alone: this conservative profile
    # remains a risk guard until instrument-specific measured calibration is available.
    adjusted=finite_number(adu_ceiling)
    adu_ceiling=min(DEFAULT_ADU_CEILING,max(1.,adjusted if adjusted and adjusted>0 else DEFAULT_ADU_CEILING))
    aperture_mult=min(5.,max(.5,finite_number(aperture_mult) or 1.6))
    custom=custom_stars if isinstance(custom_stars,dict) else None
    requested_check_id=None
    if custom is not None and "auto_check_id" in custom:
        # The UI sends only an official ID. Coordinates/magnitudes supplied by
        # the caller are not a proof of identity or quality for an auto override.
        if set(custom)!={"auto_check_id"} or not isinstance(custom["auto_check_id"],str) or not custom["auto_check_id"].strip() or len(custom["auto_check_id"])>80:
            return {"ok":False,"error":"AUTO_CHECK_OVERRIDE_REJECTED","errorCode":"AUTO_CHECK_OVERRIDE_REJECTED"}
        requested_check_id=custom["auto_check_id"].strip()
        custom=None
    if custom is not None and not isinstance(custom.get("target"),dict):
        return {"ok":False,"error":"CUSTOM_TARGET_REQUIRED"}
    # Manual image clicks are positions, not independently verified catalogue authority.
    cat=_known_catalog_target(target_catalog)
    auto_requested=bool(cat and use_vsp_wcs and custom is None)
    if requested_check_id is not None and not auto_requested:
        return {"ok":False,"error":"AUTO_CHECK_OVERRIDE_REJECTED","errorCode":"AUTO_CHECK_OVERRIDE_REJECTED"}
    target_name=cat["name"] if cat else str(star_name_hint or "").strip()
    known_pos=(cat["ra"],cat["dec"]) if cat else (None,None)
    # Read a real header object only for a provisional display/paired-name match;
    # it does NOT establish the measured target's sky coordinates.
    generic={"","target","light","unknown","none","null","n/a"}
    if target_name.lower() in generic:
        for f in files:
            h,_,_= _read_raw_fits_2d(f)
            n=str(h.get("OBJECT") or "").strip()
            if n.lower() not in generic:target_name=n;break
    if target_name.lower() in generic:target_name=""
    # The named CSV rows provide a local positional prior for Lab-only pairing of
    # unnamed rows (real W UMa sessions contain both). Never call this catalogue verification.
    paired_hints={}
    if not ignore_csv and not custom and target_name and not cat:
        positions=[]
        for f in files:
            paired=_parse_paired_seestar_csv(f.with_suffix(".csv"),target_name)
            if paired and paired.get("target"):
                c=paired["target"]
                if c.get("ra") is not None and c.get("dec") is not None:
                    positions.append((c["ra"],c["dec"]))
        if positions:
            a=[math.radians(v[0]) for v in positions];ra=math.degrees(math.atan2(sum(math.sin(v) for v in a),sum(math.cos(v) for v in a)))%360
            dec=float(np.median([v[1] for v in positions]));
            if sum(angular_distance_arcsec(x,y,ra,dec)<=30 for x,y in positions) >= max(1,math.ceil(.8*len(positions))):known_pos=(ra,dec)
    md, nd, dark_err=load_calibration_master(dark_path,"dark") if dark_path else (None,0,"")
    mf, nf, flat_err=load_calibration_master(flat_path,"flat") if flat_path else (None,0,"")
    cal_headers={"dark":_profile_header(dark_path),"flat":_profile_header(flat_path)}
    # VSP sequence fetched once, only for a genuinely selected catalogue target. If unavailable,
    # paired/custom data stay analysable; unidentified comparison stars never receive invented IDs.
    chartid=""; vsp_stars=[]; gaia_stars=None; gaia_attempted=False; catalogue_loaded=False; astap_attempted=False
    plate_ref=None; plate_ref_stars=None; plate_attempts=0; vsp_available=False
    n_total=len(files); limit=max(1,int(max_preview_frames or 1)); prev_idx=set()
    if generate_previews:
        prev_idx=set(range(n_total)) if n_total<=limit else ({0} if limit==1 else set(round(i*(n_total-1)/(limit-1)) for i in range(limit)))
    frames_out=[];stacks=[];invalid_frames=[];seen=set();skipped_duplicates=0;linearity=[];detected=[];meta={};wcs_info={"solved":False,"n_matched":0,"chartid":chartid};tracks={}; preferred_check=None
    registration_stars=None; registration_shape=None; registration_reference=None
    rcfg=reject_cfg or {}; reject_sat=bool(rcfg.get("rejectSatTarget",False)); q_fwhm=finite_number(rcfg.get("maxFwhmMult")) or 0.;q_ellip=finite_number(rcfg.get("maxEllipticity")) or 0.;q_dzp=finite_number(rcfg.get("maxDzpMag")) or 0.
    for idx,fpath in enumerate(files):
        # idx counts completed attempts, including bad/duplicate/stacked frames.
        report("measure", attempts=idx, total=n_total)
        started=time.perf_counter()
        try:fr=read_seestar_fits(fpath,md,mf,calibration_headers=cal_headers)
        except (ValueError,TypeError,OverflowError,OSError) as exc:
            invalid_frames.append({"filename":fpath.name,"reason":str(exc)});continue
        if not fr.get("ok"):
            (stacks if fr.get("rejected_stack") else invalid_frames).append({"filename":fpath.name,"reason":fr.get("reason","invalid FITS")});continue
        jd=fr.get("jd_mid"); key=(round(jd,6),fr.get("telescope"),fr.get("filter")) if jd is not None else None
        if key is not None and key in seen:skipped_duplicates+=1;continue
        if key is not None:seen.add(key)
        img,raw=fr["g_img"],fr["g_max"]; gh,gw=img.shape;div=2 if fr["is_bayer_half"] else 1
        g_scale=fr["g_scale_arcsec"];gain=finite_number(gain_e_per_adu) or fr.get("e_per_adu")
        if not meta:
            meta={"telescope":fr["telescope"],"object":target_name or "UNIDENTIFIED", "star_id_method":"Verified catalogue target" if cat else ("Provisional FITS/CSV name" if target_name else "No target identity"),
                  "bayer":fr["bayer"],"exptime":fr["exptime"],"gain":fr["gain"],"ccd_temp":fr["ccd_temp"],"full_shape":list(fr["full_shape"]),"g_shape":list(img.shape),"pixel_scale_arcsec":round(fr["full_scale_arcsec"],3),"site_lat":fr["site_lat"],"site_lon":fr["site_lon"],"ra_deg":known_pos[0] if cat else None,"dec_deg":known_pos[1] if cat else None,"pointing_ra_deg":fr.get("ra_deg"),"pointing_dec_deg":fr.get("dec_deg")}
        if use_vsp_wcs and cat and not catalogue_loaded:
            catalogue_loaded=True
            # The diagonal, not an arbitrary fixed 105 arcmin, covers all orientations.
            diameter=math.hypot(gw,gh)*g_scale/60
            fov=max(30.,diameter*1.25)
            vsp=fetch_aavso_vsp_stars(cat["ra"],cat["dec"],fov_arcmin=fov,mag_limit=12. if fov>180 else 14.5)
            if vsp is not None:
                vsp_available=True
                chartid=str(vsp.get("chartid") or "");vsp_stars=[dict(v,chartid=chartid) for v in vsp.get("stars",[])]
                wcs_info["chartid"]=chartid
        stars=detect_stars_in_green(img,raw,adu_ceiling=adu_ceiling,g_scale_arcsec=g_scale,max_stars=100 if use_vsp_wcs and cat and not custom else 30,r_ap=3.5)
        if registration_stars is None:
            # A cloud-covered or nearly empty first image must not make all later
            # clear images unusable. Pick the first field with enough independent
            # nonsaturated landmarks; an isolated frame needs no alignment.
            n_landmarks=sum(not q.get("saturated") and q.get("snr",0)>=8 for q in stars)
            if n_landmarks>=4 or n_total==1:
                registration_stars=stars[:30]; registration_shape=(gh,gw); registration_reference=fpath.name
                registration={"matrix":[1.,0.,0.,1.,0.,0.],"matched":n_landmarks,"rms_px":0.}
            else:
                registration=None
        else:
            registration=register_star_field(registration_stars,stars[:30],gw,gh) if registration_shape==(gh,gw) else None
        registered_custom=bool(custom and custom.get("reference_frame"))
        manual_mapping_ok=not registered_custom or bool(registration and custom.get("reference_frame")==registration_reference)
        excluded=[]
        good=[a for a in stars if not a["saturated"]]; med_fwhm=float(np.median([a["fwhm_px"] for a in good])) if good else 1.8;med_ellip=float(np.median([a["ellipticity"] for a in good])) if good else None
        r_ap=max(2.5,min(9.,med_fwhm*aperture_mult));r_in=r_ap+2.5;r_out=r_ap+6.5
        overlay=[]; comp_records=[]; all_comp_meas=[]; sat_refs=0; reasons=[]; blockers=[];target=None;refs=[];check=None; identity=False; mode="pure_fits"; used_chart="";paired_target=None; target_location={"state":"not_found","reason":"NO_CATALOGUE_TARGET" if not cat else "NO_VALIDATED_SOLUTION"}; target_astrometric=False
        paired=None if ignore_csv or custom else _parse_paired_seestar_csv(fpath.with_suffix(".csv"),target_name,*known_pos)
        auto_geometry=False; auto_matches=[]; auto_candidates={}
        # Explicitly disabling Auto-WCS keeps the old paired diagnostic mode.
        # In automatic mode the official VSP/validated geometry takes precedence
        # rather than comparing Seestar's potentially Gaia G magnitudes to V.
        if paired and paired.get("target") and not auto_requested:
            mode="paired_catalog";paired_target=paired["target"];target=dict(paired_target,x=paired_target["x_full"]/div,y=paired_target["y_full"]/div)
            identity=bool(cat and angular_distance_arcsec(paired_target.get("ra"),paired_target.get("dec"),cat["ra"],cat["dec"])<=30.)
            refs=[dict(_reference_identity(q,vsp_stars),x=q["x_full"]/div,y=q["y_full"]/div) for q in paired["refs"]]
            # Fixed check identity across frames. For unidentified refs the diagnostic K is
            # fixed by coordinates, but it does not qualify as verified AAVSO check data.
            if preferred_check is None and len(refs)>=2:
                named=[q for q in refs if q.get("identity_verified")]
                cand=(named or refs)[-1];preferred_check=(cand.get("id"),cand.get("ra"),cand.get("dec"),cand.get("cat_mag"))
            if preferred_check:
                i,r,d,m=preferred_check
                choices=[q for q in refs if (i and q.get("id")==i) or (not i and angular_distance_arcsec(q.get("ra"),q.get("dec"),r,d)<=5.)]
                # Legacy unnamed synthetic/reference lists may not have stable sky IDs. Use
                # final ref as Lab check only if no known identity; never invent C/K ID.
                if len(choices)==1:check=choices[0]
                elif not i and not choices and r is None and len(refs)>=2:check=refs[-1]
                if check in refs:refs.remove(check)
            used_chart=chartid if chartid and any(q.get("chartid")==chartid for q in refs) else ""
        elif custom:
            mode="custom_stars"
            def custom_pos(q):
                if not isinstance(q,dict):return None
                x,y=finite_number(q.get("nx")),finite_number(q.get("ny"))
                if x is None or y is None:return None
                if not manual_mapping_ok:return None
                if registered_custom:x,y=map_registered_xy(registration["matrix"],x,y)
                if not 0<=x<=1 or not 0<=y<=1:return None
                q=dict(q,x=x*gw,y=y*gh,cat_mag=finite_number(q.get("cat_mag",q.get("catalog_mag"))))
                # Explicit user-confirmed catalog ID or a unique real VSP match, not C1/K labels.
                if vsp_stars and q["cat_mag"] is not None and (q.get("ra") is not None or q.get("ra_deg") is not None):
                    q=_reference_identity(dict(q,ra=q.get("ra",q.get("ra_deg")),dec=q.get("dec",q.get("dec_deg"))),vsp_stars)
                q["identity_verified"]=bool(q.get("identity_verified",q.get("verified")) is True and _identified_star_id(q))
                ident=_identified_star_id(q) or str(q.get("label") or (x,y));
                if not registered_custom and ident in tracks:q["x"],q["y"]=tracks[ident]
                if not registered_custom:q["track_key"]=ident
                return q
            target=custom_pos(custom["target"]);refs=[q for r in custom.get("comps",[]) if (q:=custom_pos(r)) is not None];check=custom_pos(custom.get("check"));excluded=[q for e in custom.get("excluded",[]) if (q:=custom_pos(e)) is not None];
            # Explicit selected target must correspond to catalogue identity AND verified coordinates.
            if cat and target:
                tn=str(target.get("name") or target.get("id") or target.get("auid") or "")
                id_ok=same_star_id(tn,cat["name"]) or (cat.get("auid") and tn==cat.get("auid")) or tn==cat.get("id")
                pos_ok=angular_distance_arcsec(target.get("ra_deg",target.get("ra")),target.get("dec_deg",target.get("dec")),cat["ra"],cat["dec"])<=30.
                identity=bool(target.get("identity_verified") and id_ok and pos_ok)
            used_chart=chartid if chartid and refs and all(q.get("chartid")==chartid for q in refs) else ""
            if not used_chart and refs:
                charts={str(q.get("chartid") or "") for q in refs+([check] if check else [])}
                if len(charts)==1 and "" not in charts and all(q.get("identity_verified") for q in refs+([check] if check else [])):
                    used_chart=next(iter(charts))
        elif cat and use_vsp_wcs:
            if not gaia_attempted:
                gaia_attempted=True
                radius=min(4.,math.hypot(gw,gh)*g_scale/7200*1.25)
                gaia_stars=pa.catalogue(cat["ra"],cat["dec"],radius)
                if gaia_stars is None:gaia_stars=pa.catalogue(cat["ra"],cat["dec"],radius)
            # Gaia supplies geometry only; VSP supplies independent photometric identities.
            geometry=gaia_stars or vsp_stars
            sky=pa._xy(geometry); det=pa._det(stars); sol=None
            candidate=pa.header_projection(fr["header"],g_scale,fr["is_bayer_half"],(gh,gw))
            if candidate:
                sol=pa.validate(candidate,sky,det,(gh,gw))
                if sol:sol["method"]="FITS_WCS"
            if not sol and plate_ref and plate_ref_stars:
                relative=register_star_field(plate_ref_stars,stars[:30],gw,gh)
                if relative:
                    prior=plate_ref["project"]; a,b,c,d,e,f=relative["matrix"]
                    def mapped(p,prior=prior,matrix=np.array([[a,b],[c,d]]),offset=np.array([e*gw,f*gh])):
                        q=prior(p);return (q/np.array([gw,gh])@matrix)*np.array([gw,gh])+offset
                    sol=pa.validate(mapped,sky,det,(gh,gw))
                    if sol:sol["method"]="REGISTERED_"+plate_ref["method"]
            if not sol and plate_attempts<3 and len(det)>=8 and len(geometry)>=8:
                plate_attempts+=1
                ra0=fr.get("ra_deg") if fr.get("ra_deg") is not None else cat["ra"]
                de0=fr.get("dec_deg") if fr.get("dec_deg") is not None else cat["dec"]
                sol=pa.solve_pattern(stars,geometry,ra0,de0,g_scale,(gh,gw))
                if sol and not gaia_stars:sol["method"]="VSP_PATTERN"
                if not sol and not astap_attempted:
                    astap_attempted=True
                    header=pa.astap_header(fpath,fr,lambda p:_read_raw_fits_2d(p)[0])
                    candidate=pa.header_projection(header or {},g_scale,fr["is_bayer_half"],(gh,gw))
                    sol=pa.validate(candidate,sky,det,(gh,gw))
                    if sol:sol["method"]="ASTAP_WCS"
            if sol:
                auto_geometry=True
                if not plate_ref or not sol["method"].startswith("REGISTERED_"):
                    plate_ref=sol;plate_ref_stars=stars[:30]
                project=sol["project"]; xy=project(np.array([[cat["ra"],cat["dec"]]]))[0]
                wcs_info={"solved":True,"n_matched":sol["n_matched"],"method":sol["method"],"rms_arcsec":sol["rms_px"]*g_scale,"chartid":chartid}
                mode="pure_fits_vsp_wcs"
                target_location={"state":"not_found","reason":"TARGET_OUTSIDE_FIELD","method":sol["method"],"n_matched":sol["n_matched"],"rms_arcsec":sol["rms_px"]*g_scale}
                if np.all(np.isfinite(xy)) and 0<=xy[0]<gw and 0<=xy[1]<gh:
                    target_location.update(state="position_only",reason="NO_UNAMBIGUOUS_TARGET_DETECTION",nx=float(xy[0]/gw),ny=float(xy[1]/gh))
                    q=pa.associated(project,(cat["ra"],cat["dec"]),stars)
                    if q is not None:
                        target=dict(q,name=cat["name"],label="T "+cat["name"]);target_astrometric=True
                    # Official VSP and independently validated image geometry are
                    # the only authority for an automatic standard comparison.
                    auto_matches=_auto_catalogue_matches(project,vsp_stars,geometry,stars,xy,r_ap,(gh,gw))
                    refs=[at for q,at,reason in auto_matches if at is not None and reason=="NONE"]
                    used_chart=chartid if refs else ""
                if not vsp_available:target_location["catalogue_warning"]="VSP_UNAVAILABLE"
            else:
                target_location["reason"]="CATALOGUE_UNAVAILABLE" if not geometry else ("INSUFFICIENT_STARS" if len(det)<8 or len(geometry)<8 else "PLATE_SOLVE_FAILED")
                # Preserve a paired *relative* diagnostic when independent sky
                # association failed. Do not copy unknown-band catalogue mags,
                # call this target verified, or allow it into scientific export.
                if paired and paired.get("target"):
                    mode="paired_catalog";paired_target=paired["target"]
                    target=dict(paired_target,x=paired_target["x_full"]/div,y=paired_target["y_full"]/div)
                    refs=[dict(q,x=q["x_full"]/div,y=q["y_full"]/div,id=None,identity_verified=False,cat_mag=None,catalog_mag=None) for q in paired["refs"]]
        # No astrometric validation or paired/manual position means no inferred centre star.
        def measure(q,search=4):
            if not q:return None
            # Registered manual selections must stay on the physical selected star.
            # A broad search box may jump to a nearby brighter star when the selected
            # one disappears, so use a tighter radius and reject ambiguous measurements.
            if registered_custom or target_astrometric:search=min(search,2)
            m=measure_star_aperture_and_psf(img,raw,q["x"],q["y"],r_ap,r_in,r_out,adu_ceiling,g_scale,search,gain,2 if fr["is_bayer_half"] else 1)
            if m and math.hypot(m["x"]-q["x"],m["y"]-q["y"])>(2.5 if registered_custom or target_astrometric else max(2.5,r_ap*.7)):return None
            if m and q.get("track_key") is not None:tracks[q["track_key"]]=(m["x"],m["y"])
            return m
        def over(q,m,role):
            verified = bool(q.get("identity_verified") is True and _identified_star_id(q))
            ident = _identified_star_id(q) if verified else None
            record = {"role":("saturated" if m["saturated"] and role=="ref" else role),
                      "label":str(q.get("label") or q.get("name") or q.get("id") or role),
                      "nx":float(m["x"]/gw),"ny":float(m["y"]/gh),"peak_adu":m["peak_adu"],"saturated":m["saturated"],
                      "id":ident,"auid":q.get("auid") if verified else None,"identity_verified":verified,
                      "ra_deg":finite_number(q.get("ra_deg",q.get("ra"))),"dec_deg":finite_number(q.get("dec_deg",q.get("dec"))),
                      "chartid":q.get("chartid") if verified else None,"catalog_error":finite_number(q.get("catalog_error")),
                      "cat_mag":finite_number(q.get("catalog_mag",q.get("cat_mag"))),"bv":finite_number(q.get("bv"))}
            if role=="target" and identity and cat:
                record.update(id=cat["id"],auid=cat.get("auid"),name=cat["name"],identity_verified=True,ra_deg=cat["ra"],dec_deg=cat["dec"],chartid=used_chart or None)
            overlay.append(record)
        tm=measure(target,6) if target else None
        if target_astrometric:
            identity=bool(tm and math.hypot(tm["x"]-target["x"],tm["y"]-target["y"])<=2.3)
            if identity:target_location.update(state="saturated" if tm["saturated"] else "found",reason="SAT_TARGET" if tm["saturated"] else "TARGET_FOUND",nx=float(tm["x"]/gw),ny=float(tm["y"]/gh))
        elif tm:
            target_location={"state":("saturated" if tm["saturated"] else "found") if identity else "manual_unverified","reason":"TARGET_FOUND" if identity else "IDENTITY_UNVERIFIED","nx":float(tm["x"]/gw),"ny":float(tm["y"]/gh),"method":mode}
        if tm:over(target,tm,"target")
        # Original Seestar photometric fields are useful side-by-side diagnostics
        # only when source time and physical target association are independently
        # confirmed. Their band is unspecified; they never calibrate the new TG.
        paired_diag=None
        if auto_requested and auto_geometry and identity and tm is not None and paired and paired.get("target"):
            pt=paired["target"];cs,ce=pt.get("csv_jd_start"),pt.get("csv_jd_end")
            fs,fe=fr.get("jd_start"),fr.get("jd_end")
            if (None not in (cs,ce,fs,fe) and abs(cs-fs)*86400<=1. and abs(ce-fe)*86400<=1.
                    and angular_distance_arcsec(pt.get("ra"),pt.get("dec"),cat["ra"],cat["dec"])<=30.
                    and math.hypot(pt["x_full"]/div-tm["x"],pt["y_full"]/div-tm["y"])<=2.3):
                paired_diag={"match":"VALIDATED_TARGET_PIXEL_AND_JD","band":"UNKNOWN","mag":pt.get("seestar_mag"),"merr":pt.get("seestar_merr")}
        if auto_requested and auto_geometry:
            # Measure every associated candidate once; retain only small numeric
            # records, not frame arrays. Series selection happens after all frames.
            for q,at,reason in auto_matches:
                ident=q["id"]
                if ident in auto_candidates:continue
                m=measure(at,2) if at is not None and reason=="NONE" else None
                if reason=="NONE":
                    if m is None:reason="MISSING_MEASUREMENT"
                    elif m["saturated"]:reason="SATURATED"
                    elif m["snr"]<15:reason="LOW_SNR"
                    elif tm and math.hypot(m["x"]-tm["x"],m["y"]-tm["y"])<=2*r_ap:reason="NEAR_TARGET"
                    elif not fr.get("raw_adu_verified"):reason="RAW_ADU_SCALE_UNVERIFIED"
                    elif q_ellip and med_ellip is not None and med_ellip>q_ellip:reason="FRAME_QUALITY_REJECTED"
                auto_candidates[ident]={"q":q,"m":m,"reason":reason}
            # A measurement centroid can shift within its bounded association
            # radius. Reject both if the measured apertures now overlap.
            measured=[v for v in auto_candidates.values() if v["reason"]=="NONE"]
            for i,a in enumerate(measured):
                for b in measured[i+1:]:
                    if math.hypot(a["m"]["x"]-b["m"]["x"],a["m"]["y"]-b["m"]["y"])<2*r_ap:
                        a["reason"]=b["reason"]="BLENDED_IMAGE_POSITION"
            refs=[v["q"] for v in auto_candidates.values() if v["reason"]=="NONE"]
        # Never use target, duplicate pixels or check star in ensemble; independent C/K.
        for q in refs:
            m=auto_candidates[q["id"]]["m"] if auto_requested and auto_geometry else measure(q,6)
            if not m:continue
            catmag=finite_number(q.get("catalog_mag",q.get("cat_mag")))
            if not frames_out and catmag is not None:linearity.append(dict(cat_mag=catmag,inst_mag=m["inst_mag"],flux=m["flux"],peak_adu=m["peak_adu"],saturated=m["saturated"]))
            over(q,m,"ref")
            if m["saturated"]:sat_refs+=1;continue
            if any(math.hypot(m["x"]-e["x"],m["y"]-e["y"])<2*r_ap for e in excluded):continue
            if m["snr"]<15 or (tm and math.hypot(m["x"]-tm["x"],m["y"]-tm["y"])<2*r_ap) or (check and math.hypot(m["x"]-check["x"],m["y"]-check["y"])<2*r_ap):continue
            if any(math.hypot(m["x"]-mm["x"],m["y"]-mm["y"])<2*r_ap for _,mm in all_comp_meas):continue
            all_comp_meas.append((q,m))
        calibrated_pairs=[(q,m) for q,m in all_comp_meas if finite_number(q.get("catalog_mag",q.get("cat_mag"))) is not None]
        if calibrated_pairs:
            verified_pairs=[(q,m) for q,m in calibrated_pairs if q.get("identity_verified") and _identified_star_id(q)]
            # Prefer verified refs; never mix arbitrary uncalibrated stars with a catalogue ZP.
            use_pairs=verified_pairs or calibrated_pairs; calibrated=True
            zps=[float(q.get("catalog_mag",q.get("cat_mag")))-m["inst_mag"] for q,m in use_pairs]
        else:
            use_pairs=all_comp_meas; calibrated=False;zps=[-m["inst_mag"] for q,m in use_pairs]
        zp=float(np.median(zps)) if zps else None
        # Robust symmetric residual filter with at least two observations when starting with >=3
        # (single explicitly identified comparison remains possible).
        if len(zps)>=3:
            residual=np.abs(np.array(zps)-zp);limit=max(.08,3.*1.4826*float(np.median(residual)));keep=[i for i,v in enumerate(residual) if v<=limit]
            if keep:
                use_pairs=[use_pairs[i] for i in keep];zps=[zps[i] for i in keep];zp=float(np.median(zps))
        comp_records=[_measurement_record(q,m,zp) for q,m in use_pairs];nref=len(comp_records)
        for q in excluded:
            m=measure(q,3)
            if m:over(q,m,"excluded")
        km=measure(check,6) if check else None
        if km:
            over(check,km,"check")
            if km["saturated"] or km["snr"]<15 or (tm and math.hypot(km["x"]-tm["x"],km["y"]-tm["y"])<2*r_ap) or any(math.hypot(km["x"]-c["x"],km["y"]-c["y"])<2*r_ap for c in comp_records) or any(math.hypot(km["x"]-e["x"],km["y"]-e["y"])<2*r_ap for e in excluded):km=None
        ck=_measurement_record(check,km,zp) if km else None
        if ck and ck.get("id") and any(c.get("id")==ck["id"] for c in comp_records):ck=None
        # A purely relative curve uses an instrumental difference; there is no invented 10m anchor.
        mag=(tm["inst_mag"]+zp) if tm and zp is not None else None
        # Optional colour transform only with measured/verified coefficients and all colours;
        # raw TG remains untouched when provenance is missing instead of using B-V=0.65.
        all_bv=bool(comp_records) and all(c["bv"] is not None for c in comp_records)
        tbv=finite_number(target_bv);coeff=finite_number(color_coeff_tg) or 0.;shift=0.;colour=False
        if coeff and calibrated and mag is not None and tbv is not None and all_bv and color_calibration_verified is True and (ck is None or ck.get("bv") is not None):
            bvc=float(np.median([q["bv"] for q in comp_records]));shift=coeff*(tbv-bvc);mag+=shift;colour=True
            if ck and ck.get("calculated_mag") is not None:ck["calculated_mag"]+=coeff*(ck["bv"]-bvc)
        elif coeff: blockers.append("Colour transformation requested without verified coefficients/colours")
        merr=None
        if tm and zp is not None:
            # Median ensemble error (approx); keep each comparison measurement contribution,
            # observed residual scatter and optional known catalogue errors. No fictional gain.
            scatter=1.4826*float(np.median(np.abs(np.array(zps)-zp))) if len(zps)>1 else 0.
            comp_var=sum(c["merr"]**2+(c.get("catalog_error") or 0.)**2 for c in comp_records)/max(1,nref)**2
            if nref>1:comp_var*=math.pi/2
            merr=math.sqrt(tm["merr"]**2+comp_var+scatter**2/max(1,nref))
            if paired_target and paired_target.get("seestar_merr") is not None and paired_target["seestar_merr"]>0: merr=max(merr,paired_target["seestar_merr"])
        # Quality and scientific provenance are independent of visual filter settings.
        if registered_custom and not manual_mapping_ok:reasons.append("FIELD_REGISTRATION_FAILED")
        if not tm:reasons.append("NO_TARGET_FLUX")
        if tm and any(math.hypot(tm["x"]-e["x"],tm["y"]-e["y"])<2*r_ap for e in excluded):blockers.append("TARGET_NEAR_EXCLUDED_STAR")
        if tm and tm["saturated"]:blockers.append("SAT_TARGET");
        if tm and tm["snr"]<5.:blockers.append("LOW_TARGET_SNR")
        if not fr.get("raw_adu_verified"):blockers.append("RAW_ADU_SCALE_UNVERIFIED")
        if tm and tm["saturated"] and reject_sat:reasons.append("SAT_TARGET")
        if not identity: blockers.append("UNVERIFIED_TARGET_IDENTITY")
        if not calibrated or not nref or zp is None: blockers.append("NO_CATALOG_ZERO_POINT")
        if calibrated and (not nref or not all(c.get("id") for c in comp_records) or len({c.get("id") for c in comp_records})!=nref):blockers.append("UNVERIFIED_COMPARISON_IDENTITY")
        if nref>=2 and not (ck and ck.get("id") and ck.get("catalog_mag") is not None):blockers.append("NO_INDEPENDENT_VERIFIED_CHECK_STAR")
        if mag is None or finite_number(mag) is None or merr is None or not 0<merr<1: blockers.append("INVALID_MAG_OR_UNCERTAINTY")
        if fr.get("time_error") or jd is None or fr.get("time_scale")!="UTC":blockers.append(fr.get("time_error") or "INVALID_TIME")
        if fr.get("bayer") not in ("RGGB","BGGR","GRBG","GBRG"):blockers.append("UNKNOWN_BAYER_PATTERN")
        passband=fr.get("filter","").replace("-","").replace(" ","").upper()
        filter_code=("V" if colour else "TG") if passband in ("IRCUT","UVIRCUT") else None
        if filter_code is None:blockers.append("FILTER_UNKNOWN_OR_NOT_IRCUT")
        if dark_err or flat_err or fr.get("calibration_errors"):blockers.append("INVALID_CALIBRATION_MASTER")
        # An exposure-matched dark for lights is NOT a dark-flat. Uncorrected flats
        # are useful diagnostics but cannot silently establish standard photometry.
        if mf is not None and not any(k in str(cal_headers["flat"].get("CALSTAT", "")).upper() for k in ("D","B")):
            blockers.append("FLAT_OFFSET_CALIBRATION_UNVERIFIED")
        if meta.get("telescope")!=fr.get("telescope"):blockers.append("MIXED_INSTRUMENT")
        if gain_e_per_adu is not None and meta.get("gain")!=fr.get("gain"):blockers.append("MIXED_GAIN_SETTING")
        if fr.get("object","").lower() not in generic and target_name and not same_star_id(fr["object"],target_name):blockers.append("OBJECT_HEADER_CONFLICT")
        if q_ellip and med_ellip is not None and med_ellip>q_ellip:reasons.append("WIND")
        # With no calibrated detector gain, retain conservative empirical repeatability from
        # the same independent K over at least three eligible frames in the post-pass.
        noise_complete=bool(tm and tm.get("noise_model")=="SOURCE_AND_BACKGROUND" and all(c["noise_model"]=="SOURCE_AND_BACKGROUND" for c in comp_records))
        source={"paired_catalog":"FITS_PAIRED","custom_stars":"FITS_CUSTOM","pure_fits_vsp_wcs":"FITS_VSP","pure_fits":"FITS_RELATIVE"}[mode]
        cname="ENSEMBLE" if nref>=2 and calibrated else (comp_records[0].get("id") if nref==1 and calibrated else None)
        cmag=(comp_records[0].get("inst_mag") if nref==1 and cname else "na")
        kname=ck.get("id") if ck else None; kmag=ck.get("inst_mag" if nref==1 else "calculated_mag") if ck and kname else None
        ckobs=ck.get("calculated_mag") if ck else None;ckcat=ck.get("catalog_mag") if ck else None
        ckres=(ckobs-ckcat) if ckobs is not None and ckcat is not None else None
        if ck and ckres is not None and abs(ckres)>max(.1,3.*(merr or 0.)):blockers.append("CHECK_STAR_ZERO_POINT_RESIDUAL")
        r={"index":len(frames_out),"filename":fpath.name,"display_name":target_name if identity else (target_name+" [LAB/unverified]" if target_name else "UNIDENTIFIED_LAB_ONLY"),"target_id":cat["name"] if identity else None,
           "target_ra_deg":cat["ra"] if identity else None,"target_dec_deg":cat["dec"] if identity else None,"pointing_ra_deg":fr.get("ra_deg"),"pointing_dec_deg":fr.get("dec_deg"),
           "identity_verified":identity,"star_id_verified":identity,"calibrated":calibrated,"source":source,"mode":mode,"filter":filter_code,"transformed":colour,"mtype":"STD" if calibrated else "DIF","chartid":used_chart or "na","chart":used_chart or "na",
           "comparisons":comp_records,"check":ck,"cname":cname,"cmag":cmag,"kname":kname,"kmag":kmag,"comparison_name":cname,"comparison_mag":cmag,"check_name":kname,"check_mag":kmag,
           "zero_point":zp,"zp_mag":zp,"valid_refs":nref,"saturated_refs_rejected":sat_refs,"date_obs":fr.get("date_obs"),"date_exp":fr.get("date_exp"),"exptime":fr.get("exptime"),"time_scale":fr.get("time_scale"),"jd_start":fr.get("jd_start"),"jd_end":fr.get("jd_end"),"jd_mid":jd,
           "mag":round(mag,6) if mag is not None else None,"merr":round(merr,6) if merr is not None else None,"snr":tm.get("snr") if tm else None,"noise_model":"SOURCE_AND_BACKGROUND" if noise_complete else "BACKGROUND_ONLY_LOWER_LIMIT","target_saturated":tm.get("saturated") if tm else None,
           "peak_adu":tm.get("peak_adu") if tm else None,"instrument_gain_setting":fr.get("gain"),"target_nx":float(tm["x"]/gw) if tm else .5,"target_ny":float(tm["y"]/gh) if tm else .5,"target_x_full":float(tm["x"]*div) if tm else None,"target_y_full":float(tm["y"]*div) if tm else None,
           "sky_adu":tm.get("sky_adu") if tm else None,"fwhm_arcsec":round(med_fwhm*g_scale,2),"ellipticity":med_ellip,"ck_mag_obs":ckobs,"ck_mag_ref":ckcat,"ck_rms_mag":abs(ckres) if ckres is not None else None,"color_shift_mag":shift,"seestar_csv_mag":paired_target.get("seestar_mag") if paired_target else None,
           "target_location":target_location,"r_ap_px":round(r_ap,2),"r_ap_norm":round(r_ap/gw,4),"overlay_stars":overlay[:50],"preview_jpeg":render_preview_jpeg_b64(np.nan_to_num(img)) if idx in prev_idx else "","rejected":bool(reasons),"reject_reasons":reasons,"export_blockers":blockers,"aavso_eligible":False,"eligible":False,"n_binned":1,"dark_applied":fr.get("dark_applied"),"flat_applied":fr.get("flat_applied"),"proc_ms":round((time.perf_counter()-started)*1000,1)}
        if idx in prev_idx:
            r["detected_stars"]=[dict(nx=float(a["x"]/gw),ny=float(a["y"]/gh),peak_adu=a["peak_adu"],saturated=a["saturated"],snr=a["snr"],fwhm_arcsec=a["fwhm_arcsec"]) for a in stars[:30]]
            if not detected:detected=r["detected_stars"]
        r["registration"]=registration
        r["registration_reference"]=registration_reference
        r["frame_shape"]=[gh,gw]
        if auto_requested:
            r["_auto_candidates"]=auto_candidates;r["_auto_target_measure"]=tm;r["_auto_geometry"]=auto_geometry
            r["paired_csv_provenance"]=paired_diag
            if paired_diag:r["seestar_csv_mag"]=paired_diag["mag"];r["seestar_csv_merr"]=paired_diag["merr"]
        frames_out.append(r)
    report("finalize", attempts=n_total, total=n_total)
    if not frames_out:return {"ok":False,"error":"No valid raw FITS frames processed","rejected_stacks":stacks,"invalid_frames":invalid_frames[:20]}
    frames_out.sort(key=lambda f:f["jd_mid"] if f["jd_mid"] is not None else math.inf)
    auto_selection={"enabled":False,"method":None,"status":"disabled","comparison_ids":[],"check_id":None,"requested_check_id":None,"frames_considered":len(frames_out),"frames_with_full_set":0,"candidates":[]}
    if auto_requested:
        auto_selection=_select_auto_series(frames_out,requested_check_id)
        for f in frames_out:_apply_auto_frame(f,auto_selection)
    fwhms=[f["fwhm_arcsec"] for f in frames_out if not f["rejected"]]; median_fwhm=float(np.median(fwhms)) if fwhms else None
    # Zero-point drift is meaningful only within same instrument/ensemble/filter/exposure.
    groups={}; ck_groups={}
    for f in frames_out:
        k=(f["source"],f["filter"],f["exptime"],f["instrument_gain_setting"],tuple(sorted(str(q.get("id") or (q.get("ra_deg"),q.get("dec_deg"))) for q in f["comparisons"])),f["kname"]);f["_group"]=k
        if f["zp_mag"] is not None and not f["rejected"]:groups.setdefault(k,[]).append(f["zp_mag"])
        # Automatic K is independent: include *all* physically usable check
        # measurements, even those which fail the K zero-point residual gate.
        # Otherwise a variable K could appear stable by trimming its outliers.
        ck_other_blockers=set(f["export_blockers"])-({"CHECK_STAR_ZERO_POINT_RESIDUAL"} if auto_requested else set())
        ck_usable=not f["rejected"] and not ck_other_blockers
        if auto_requested and q_fwhm and median_fwhm and f.get("fwhm_arcsec") and f["fwhm_arcsec"]>q_fwhm*median_fwhm:ck_usable=False
        if f["kname"] and f["ck_mag_obs"] is not None and f["ck_mag_ref"] is not None and ck_usable:ck_groups.setdefault(k,[]).append(f["ck_mag_obs"]-f["ck_mag_ref"])
    # Same-session empirical K scatter supplements (not magically certifies) incomplete
    # shot-noise uncertainty. If no calibrated gain and no observed repeatability, Lab only.
    for i,f in enumerate(frames_out):
        f["index"]=i;k=f.pop("_group")
        if q_fwhm and median_fwhm and f["fwhm_arcsec"]>q_fwhm*median_fwhm:f["reject_reasons"].append("DEFOCUS")
        if q_dzp and len(groups.get(k,[]))>=3 and f["zp_mag"] is not None and abs(f["zp_mag"]-float(np.median(groups[k])))>q_dzp:f["reject_reasons"].append("ZERO_POINT_DRIFT")
        f["rejected"]=bool(f["reject_reasons"])
        d=ck_groups.get(k,[])
        if auto_requested:
            f["check_repeatability_frames"]=len(d)
            f["check_repeatability_status"]="insufficient" if len(d)<3 else "validated" if float(np.sqrt(np.mean(np.array(d)**2)))<=.15 else "unstable"
            # Even calibrated detector gain cannot substantiate the stability of
            # an automatically selected independent K on a single frame.
            if len(d)<3:f["export_blockers"].append("AUTO_CHECK_REPEATABILITY_UNCONFIRMED")
        if len(d)>=3 and f["merr"] is not None:
            emp=float(np.sqrt(np.mean(np.array(d)**2)))
            f["empirical_check_rms"]=emp
            f["merr"]=round(max(f["merr"],emp),6)
            if emp>.15:f["export_blockers"].append("CHECK_STAR_UNSTABLE")
            if f["noise_model"]=="BACKGROUND_ONLY_LOWER_LIMIT":f["noise_model"]="EMPIRICAL_CHECK_FLOOR_GAIN_UNKNOWN"
        elif f["noise_model"]=="BACKGROUND_ONLY_LOWER_LIMIT":f["export_blockers"].append("UNCERTAINTY_UNVERIFIED_GAIN_AND_CHECK_REPEATABILITY")
        if f["merr"] is None or not 0<f["merr"]<1:f["export_blockers"].append("INVALID_MERR")
        f["aavso_eligible"]=f["eligible"]=not bool(f["export_blockers"] or f["reject_reasons"])
        # Distinguish Lab quality-reasons and export blockers while exposing reason codes.
        f["export_reasons"]=list(dict.fromkeys(f["reject_reasons"]+f["export_blockers"]))
    if auto_requested:
        auto_selection["check_repeatability_frames"]=max([len(d) for d in ck_groups.values()] or [0])
        auto_selection["check_repeatability_status"]="unstable" if any(f.get("check_repeatability_status")=="unstable" for f in frames_out) else "validated" if any(f.get("check_repeatability_status")=="validated" for f in frames_out) else "insufficient"
    good=[f for f in frames_out if not f["rejected"] and f["mag"] is not None and f["jd_mid"] is not None]
    export=[f for f in frames_out if f["aavso_eligible"]]
    # No mixed-mode/ensemble chart assumption. Each eligible row carries actual IDs and
    # magnitudes; CSV intended for AAVSO export is separate from analysis rows.
    metadata_keys=("jd_mid","jd_start","jd_end","target_id","target_ra_deg","target_dec_deg","pointing_ra_deg","pointing_dec_deg","source","identity_verified","star_id_verified","calibrated","aavso_eligible","eligible","filter","transformed","mtype","chartid","chart","comparisons","check","cname","cmag","kname","kmag","comparison_name","comparison_mag","check_name","check_mag","mag","merr","target_saturated","valid_refs","time_scale","n_binned","zero_point","noise_model","export_reasons")
    def metadata(f):
        row={k:f.get(k) for k in metadata_keys};row["reject_reasons"]=f["export_reasons"]
        if f["aavso_eligible"] and not row.get("kname"):
            row["check"]=None
        for k in ("jd_start","jd_end","jd_mid"):
            if row[k] is not None:row[k]=round(row[k],6)
        return row
    allmeta=[metadata(f) for f in frames_out];exports=[metadata(f) for f in export]
    mode_set={f["mode"] for f in frames_out};mode_first=next(iter(mode_set)) if len(mode_set)==1 else "mixed"
    med=lambda k:float(np.median([f[k] for f in good if f.get(k) is not None])) if any(f.get(k) is not None for f in good) else None
    ck_series=[{"index":f["index"],"jd_mid":f["jd_mid"],"date_obs":f["date_obs"],"ck_obs":f["ck_mag_obs"],"ck_diff":f["ck_mag_obs"]-f["ck_mag_ref"],"rejected":f["rejected"],"check_id":f["kname"]} for f in frames_out if f["ck_mag_obs"] is not None and f["ck_mag_ref"] is not None]
    ckd=[c["ck_diff"] for c in ck_series if not c["rejected"]]; ck_rms=float(np.sqrt(np.mean(np.array(ckd)**2))) if ckd else None
    total=(time.perf_counter()-t0)*1000
    filters={f["filter"] for f in export};transforms={f["transformed"] for f in export}
    return {"ok":True,"meta":meta,"mode_used":mode_first,"auto_selection":auto_selection,"aavso_eligible":bool(export),"uncalibrated_differential":any(not f["calibrated"] for f in frames_out),
            "aavso_export_meta":{"filter":next(iter(filters)) if len(filters)==1 else None,"transformed":next(iter(transforms)) if len(transforms)==1 else None,"mtype":"STD" if export else "DIF","aavso_eligible":bool(export),"uncalibrated_differential":not bool(export),"rows":exports},
            "observations":allmeta,"observation_metadata":exports,"export_csv_text":_csv_observations(export),"exportable_count":len(export),"rejection_summary":dict(Counter(reason for f in frames_out for reason in f["export_reasons"])),
            "ignore_csv":bool(ignore_csv),"target_search":dict(Counter(f["target_location"]["state"] for f in frames_out)),"wcs_info":wcs_info,"calibration_applied":{"dark":all(f["dark_applied"] for f in frames_out),"flat":all(f["flat_applied"] for f in frames_out),"dark_frames":nd,"flat_frames":nf,"dark_error":dark_err,"flat_error":flat_err},
            "color_transform":{"coeff_tg":color_coeff_tg,"target_bv":target_bv,"applied":any(f["transformed"] for f in frames_out),"verified":bool(color_calibration_verified)},"frames_processed":len(frames_out),"frames_read":len(frames_out),"frames_measured":len(good),"frames_accepted":len(good),"registration_reference":registration_reference,"rejected_quality_count":sum(f["rejected"] for f in frames_out),"rejected_stacks_count":len(stacks),"rejected_stacks":stacks[:20],"invalid_frames_count":len(invalid_frames),"invalid_frames":invalid_frames[:20],"skipped_duplicates":skipped_duplicates,
            "median_mag":med("mag"),"median_merr":med("merr"),"median_fwhm_arcsec":med("fwhm_arcsec"),"median_ellipticity":med("ellipticity"),"median_sky_adu":med("sky_adu"),"zp_range_mag":max([max(v)-min(v) for v in groups.values()] or [0.]),"median_ck_rms_mag":ck_rms,"ck_series":ck_series,"avg_sat_refs_rejected":float(np.mean([f["saturated_refs_rejected"] for f in frames_out])),"total_ms":round(total,1),"ms_per_frame":round(total/len(frames_out),1),"adu_ceiling":adu_ceiling,"bin_minutes":bin_minutes,"detected_stars":detected,"linearity_points":sorted(linearity,key=lambda p:p["cat_mag"]),"frames":frames_out,"csv_text":_csv_observations(apply_time_binning(good,bin_minutes) if bin_minutes>0 else good)}
