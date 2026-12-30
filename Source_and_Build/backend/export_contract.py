"""Pure checks for measurement provenance and AAVSO Extended export.

The UI is not a scientific authority. Desktop/RPC adapters call a single
backend entrypoint; a FITS row must retain its per-observation metadata.
"""
from __future__ import annotations

import csv
import math
import re
from typing import Any


def finite_number(value: Any) -> float:
    if isinstance(value, bool):
        raise ValueError("boolean is not a measurement")
    n = float(value)
    if not math.isfinite(n):
        raise ValueError("non-finite measurement")
    return n


def angular_separation_deg(ra1: Any, dec1: Any, ra2: Any, dec2: Any) -> float:
    """Stable great-circle distance (degrees), including RA wrap and poles."""
    r1, d1, r2, d2 = map(finite_number, (ra1, dec1, ra2, dec2))
    if not (0 <= r1 <= 360 and 0 <= r2 <= 360 and abs(d1) <= 90 and abs(d2) <= 90):
        raise ValueError("coordinates out of range (degrees required)")
    p1, p2 = math.radians(d1), math.radians(d2)
    dr = math.radians((r2 - r1 + 180) % 360 - 180)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dr / 2) ** 2
    return math.degrees(2 * math.asin(math.sqrt(max(0.0, min(1.0, h)))))


def safe_field(value: Any, *, allow_na: bool = True, max_length: int = 150) -> str:
    s = str(value if value is not None else "").strip()
    if not s or len(s) > max_length or any(c in s for c in (",", "\r", "\n", '"', "\x00")) or s.startswith("#"):
        raise ValueError("invalid AAVSO field")
    if not allow_na and s.lower() == "na":
        raise ValueError("missing required field")
    return s


# Reserved marker for the closed author's preview. Even if renamed, a marked
# file is not a scientific export or a valid converted-history observation.
WEBOBS_PREVIEW_MARKER = "WEBOBS_PREVIEW_ONLY"
PRIVATE_DIAGNOSTIC_MARKER = "TEST_NOT_FOR_AAVSO"


def is_private_webobs_preview(content: Any = "", filename: Any = "") -> bool:
    """Refuse both legacy closed-test formats, even after a file rename."""
    return any(isinstance(v, str) and any(m in v.upper() for m in (WEBOBS_PREVIEW_MARKER, PRIVATE_DIAGNOSTIC_MARKER)) for v in (content, filename))


# Separate from structural verification of previously prepared/third-party
# Extended files: this guard applies when AstroLab creates a new science file.
V_TRANSFORM_TEMPORARILY_DISABLED = "V_TRANSFORM_TEMPORARILY_DISABLED"


def contains_transformed_v_export(content: Any) -> bool:
    """Identify V/TRANS=YES in Extended rows before a new native science save."""
    if not isinstance(content, str):
        return False
    for line in content.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        try:
            cols = next(csv.reader([line], strict=True))
            if len(cols) >= 6 and cols[4].strip().upper() == "V" and cols[5].strip().upper() == "YES":
                return True
        except (csv.Error, StopIteration):
            continue  # the structural verifier separately rejects malformed files
    return False


FITS_EXPORT_SOURCES = {"FITS_PAIRED", "FITS_VSP", "FITS_CUSTOM"}
PROTECTED_SOURCES = {"fits_pro", "seestar_per_frame"}


def check_fits_metadata(meta: dict, same_star, catalog_star: str, catalog_ra: float,
                        catalog_dec: float, magnitude: float, uncertainty: float,
                        jd_mid: float, jd_start: float, jd_end: float,
                        coord_tol: float, csv_source: str = "") -> tuple[str, str, str, str, str, str, str, str]:
    """Validate provenance before producing the output columns for one row.

    Return FILT,TRANS,MTYPE,CNAME,CMAG,KNAME,KMAG,CHART. The caller has
    separately checked source selection, catalog verification and the CSV row.
    Important: this is an integrity check for a local pipeline, not proof
    of authenticity of arbitrary data supplied by a hostile local process.
    """
    if not isinstance(meta, dict):
        raise ValueError("missing FITS observation metadata")
    source = str(meta.get("source", "")).upper()
    if source not in FITS_EXPORT_SOURCES or (csv_source and csv_source.upper() != source):
        raise ValueError("FITS source does not identify a calibrated dataset")
    if not all(meta.get(flag) is True for flag in ("identity_verified", "calibrated", "aavso_eligible")):
        raise ValueError("FITS identity, calibration or eligibility not verified")
    if meta.get("target_saturated") is not False or meta.get("reject_reasons"):
        raise ValueError("saturated or rejected FITS measurement")
    if not same_star(meta.get("target_id"), catalog_star):
        raise ValueError("FITS identity differs from verified catalog")
    if angular_separation_deg(meta.get("target_ra_deg"), meta.get("target_dec_deg"),
                              catalog_ra, catalog_dec) > coord_tol:
        raise ValueError("FITS target coordinates differ from verified catalog")
    if str(meta.get("time_scale", "")).replace("-", "_").upper() not in {"UTC", "JD_UTC", "UTC_JD"}:
        raise ValueError("FITS time scale is not explicitly JD UTC")
    if abs(finite_number(meta.get("jd_mid")) - jd_mid) > 1e-6:
        raise ValueError("FITS time differs from CSV midpoint")
    if abs(finite_number(meta.get("jd_start")) - jd_start) > 1e-6 or abs(finite_number(meta.get("jd_end")) - jd_end) > 1e-6:
        raise ValueError("FITS exposure interval differs from CSV")
    if abs(finite_number(meta.get("mag")) - magnitude) > 0.00006 or abs(finite_number(meta.get("merr")) - uncertainty) > 0.00006:
        raise ValueError("FITS magnitude/error differ from CSV")
    if "zero_point" in meta:
        finite_number(meta["zero_point"])
    valid_refs = finite_number(meta.get("valid_refs"))
    if valid_refs < 1 or not valid_refs.is_integer():
        raise ValueError("FITS reference ensemble too small")
    comparisons = meta.get("comparisons")
    if not isinstance(comparisons, list) or len(comparisons) != valid_refs:
        raise ValueError("FITS comparison provenance incomplete")
    ids = set()
    inst_mags = {}
    for comp in comparisons:
        if not isinstance(comp, dict):
            raise ValueError("invalid FITS comparison")
        cid = safe_field(comp.get("id") or comp.get("auid"), allow_na=False)
        if cid in ids or same_star(cid, catalog_star):
            raise ValueError("duplicate comparison / target used as comparison")
        ids.add(cid)
        finite_number(comp.get("catalog_mag"))
        if comp.get("saturated", False) is not False:
            raise ValueError("saturated comparison")
        inst_mags[cid] = finite_number(comp.get("inst_mag"))
    band = str(meta.get("filter", "")).upper()
    transformed = meta.get("transformed")
    if transformed is True or band == "V":
        raise ValueError(V_TRANSFORM_TEMPORARILY_DISABLED)
    if not isinstance(transformed, bool) or (transformed and band != "V") or (not transformed and band != "TG"):
        raise ValueError("unsupported or inconsistent FITS filter/transform")
    if meta.get("mtype") != "STD":
        raise ValueError("uncalibrated differential magnitudes are lab-only")
    cname = safe_field(meta.get("cname"), allow_na=False)
    cmag = safe_field(meta.get("cmag", "na"))
    if cname.upper() == "ENSEMBLE":
        if cmag.lower() != "na" or len(ids) < 2 or finite_number(meta.get("valid_refs")) < 2:
            raise ValueError("ensemble requires >=2 comparisons and CMAG=na")
    elif cname not in ids or len(ids) != 1 or abs(finite_number(cmag) - inst_mags[cname]) > 0.0001:
        raise ValueError("comparison name/magnitude not supported by provenance")
    check = meta.get("check")
    kname, kmag = safe_field(meta.get("kname", "na")), safe_field(meta.get("kmag", "na"))
    if kname.lower() != "na" or kmag.lower() != "na":
        if not isinstance(check, dict) or kname.lower() == "na" or kmag.lower() == "na":
            raise ValueError("incomplete check-star measurement")
        if kname != (check.get("id") or check.get("auid")) or kname in ids or same_star(kname, catalog_star):
            raise ValueError("check star not independent")
        if check.get("saturated", False) is not False:
            raise ValueError("saturated check star")
        finite_number(check.get("inst_mag"))
        finite_number(check.get("catalog_mag"))
        measured = check.get("calculated_mag") if cname.upper() == "ENSEMBLE" else check.get("inst_mag")
        if abs(finite_number(kmag) - finite_number(measured)) > 0.0001:
            raise ValueError("KMAG must match instrumental K (single C) or calibrated K (ensemble)")
    chart = safe_field(meta.get("chartid") or "na")
    if source == "FITS_VSP" and chart.lower() == "na":
        raise ValueError("VSP comparison chart provenance missing")
    return band, "YES" if transformed else "NO", "STD", cname, cmag, kname, kmag, chart
