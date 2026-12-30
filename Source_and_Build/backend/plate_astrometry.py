"""Conservative local astrometry: catalogue positions, never image uploads.

Gaia DR3 is used only for geometry; its G magnitudes are NOT AAVSO comparison
magnitudes. A proposed solution must independently match distributed detections.
FITS TAN headers are not trusted merely because they contain pointing keywords.
"""
from __future__ import annotations

import csv
import io
import itertools
import math
import os
import pathlib
import shutil
import subprocess
import tempfile
import urllib.parse
import urllib.request

import numpy as np

_CACHE = {}


def tangent(points, ra0, dec0):
    p = np.radians(np.asarray(points, dtype=float))
    a, d = p[:, 0] - math.radians(ra0), p[:, 1]
    d0 = math.radians(dec0)
    den = np.sin(d)*math.sin(d0) + np.cos(d)*math.cos(d0)*np.cos(a)
    with np.errstate(divide="ignore", invalid="ignore"):
        x = np.cos(d)*np.sin(a)/den
        y = (np.sin(d)*math.cos(d0)-np.cos(d)*math.sin(d0)*np.cos(a))/den
    xy = np.degrees(np.column_stack((x, y)))
    xy[den <= 0] = np.nan
    return xy


def catalogue(ra, dec, radius_deg):
    """Bounded public-coordinate query only; no frame bytes or private filename."""
    key = (round(ra, 4), round(dec, 4), round(radius_deg, 3))
    if key in _CACHE:
        return _CACHE[key]
    adql = ("SELECT TOP 700 source_id,ra,dec,phot_g_mean_mag,pmra,pmdec "
            "FROM gaiadr3.gaia_source WHERE 1=CONTAINS(POINT('ICRS',ra,dec),"
            f"CIRCLE('ICRS',{ra:.7f},{dec:.7f},{radius_deg:.5f})) "
            "AND phot_g_mean_mag < 14.8 ORDER BY phot_g_mean_mag ASC")
    url = "https://gea.esac.esa.int/tap-server/tap/sync?" + urllib.parse.urlencode(
        dict(REQUEST="doQuery", LANG="ADQL", FORMAT="csv", QUERY=adql))
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Seestar-AstroLab"})
        with urllib.request.urlopen(req, timeout=9) as r:
            raw = r.read(1000000)
        stars = []
        for s in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
            # Reject high-proper-motion stars rather than incorrectly project epoch 2016.
            if math.hypot(float(s.get("pmra") or 0), float(s.get("pmdec") or 0)) > 80:
                continue
            ra1, de1, mag = map(float, (s["ra"], s["dec"], s["phot_g_mean_mag"]))
            if all(map(math.isfinite, (ra1,de1,mag))):
                stars.append(dict(ra=ra1, dec=de1, mag=mag, id=s["source_id"]))
        _CACHE[key] = stars
        if len(_CACHE) > 16:
            _CACHE.pop(next(iter(_CACHE)))
        return stars
    except (OSError, ValueError, KeyError, csv.Error):
        return None


def header_projection(header, green_scale, bayer_half, shape):
    """Strict 2-D TAN WCS; reject distortions we cannot model rather than ignore."""
    try:
        if [str(header.get(k,"")).strip().upper() for k in ("CTYPE1","CTYPE2")] != ["RA---TAN","DEC--TAN"]:
            return None
        if any(str(header.get(k,"deg")).strip().lower() not in ("deg","degree","degrees") for k in ("CUNIT1","CUNIT2")):
            return None
        if any(k.startswith(("PV1_","PV2_","A_","B_","AP_","BP_","CPDIS","D2IM")) for k in header):
            return None
        if str(header.get("RADESYS",header.get("RADECSYS","ICRS"))).upper() not in ("ICRS","FK5"):
            return None
        if "EQUINOX" in header and abs(float(header["EQUINOX"])-2000)>0.01:
            return None
        ra,dec = float(header["CRVAL1"]),float(header["CRVAL2"])
        if not (0 <= ra <= 360 and -90 <= dec <= 90):
            return None
        crpix = np.array([float(header["CRPIX1"]),float(header["CRPIX2"])])-1
        cdkeys = ("CD1_1","CD1_2","CD2_1","CD2_2")
        if any(k in header for k in cdkeys):
            cd = np.array([float(header[k]) for k in cdkeys]).reshape(2,2)
        else:
            if "CROTA2" in header or "CROTA1" in header:
                return None
            pc = np.array([float(header.get(k,1 if i in (0,3) else 0)) for i,k in enumerate(("PC1_1","PC1_2","PC2_1","PC2_2"))]).reshape(2,2)
            cd = np.diag([float(header["CDELT1"]),float(header["CDELT2"])])@pc
        div = 2 if bayer_half else 1
        scales = np.linalg.svd(cd,compute_uv=False)*3600*div
        if not np.all(np.isfinite(cd)) or not np.all(np.isfinite(crpix)) or np.any(abs(scales/green_scale-1)>.12):
            return None
        matrix = np.linalg.inv(cd).T/div
        offset = (crpix-(.5 if bayer_half else 0))/div
        return lambda p: tangent(p,ra,dec)@matrix+offset
    except (ValueError, KeyError, TypeError, np.linalg.LinAlgError):
        return None


def _xy(stars):
    return np.array([[s["ra"],s["dec"]] for s in stars], dtype=float).reshape(-1,2)


def _det(stars):
    return np.array([[s["x"],s["y"]] for s in stars if not s.get("saturated") and s.get("snr",0)>=8], dtype=float).reshape(-1,2)


def correspond(pred, det, radius):
    if not len(pred) or not len(det):
        return np.empty(0,dtype=int),np.empty(0,dtype=int),np.empty(0)
    d2 = np.sum((pred[:,None,:]-det[None,:,:])**2,axis=2)
    d2[~np.isfinite(d2)] = np.inf
    j = np.argmin(d2,axis=1)
    i = np.arange(len(pred))
    mutual = np.argmin(d2,axis=0)[j] == i
    near = mutual & (d2[i,j] <= radius**2)
    return i[near],j[near],np.sqrt(d2[i[near],j[near]])


def validate(project, sky, det, shape, minimum=8, seed=(), tolerance=2.2):
    if project is None or len(sky)<minimum or len(det)<minimum:
        return None
    pred=project(sky)
    i,j,res=correspond(pred,det,tolerance)
    if len(i)<minimum or len(set(i)-set(seed)) < minimum-3:
        return None
    pts=det[j]
    h,w=shape
    if np.any(np.ptp(pts,axis=0)<np.array([w,h])*.22):
        return None
    # Reject almost collinear patterns, even if they span the field.
    singular=np.linalg.svd(pts-pts.mean(axis=0),compute_uv=False)
    if singular[1]<.14*singular[0]:
        return None
    rms=float(np.sqrt(np.mean(res**2)))
    if rms>1.5:
        return None
    return dict(project=project,n_matched=len(i),rms_px=rms)


def _triangles(points):
    """Sorted-side descriptors, vertices ordered by opposite-side length."""
    p=points[np.array(list(itertools.combinations(range(len(points)),3)),dtype=int)]
    sides=np.linalg.norm(p[:,[1,2,0]]-p[:,[2,0,1]],axis=2)
    order=np.argsort(sides,axis=1)
    idx=np.array(list(itertools.combinations(range(len(points)),3)),dtype=int)
    idx=np.take_along_axis(idx,order,axis=1)
    s=np.take_along_axis(sides,order,axis=1)
    valid=(s[:,2]>35)&(s[:,0]>12)&(s[:,1]-s[:,0]>2.5)&(s[:,2]-s[:,1]>2.5)&(s[:,0]+s[:,1]-s[:,2]>4)
    return s[valid],idx[valid]


def _similarity(src,dst):
    c=src.mean(axis=0); d=dst.mean(axis=0)
    a=src-c;b=dst-d
    u,s,vt=np.linalg.svd(a.T@b)
    scale=s.sum()/np.sum(a*a)
    matrix=u@vt*scale
    return matrix,d-c@matrix,scale


def solve_pattern(stars, references, ra0, dec0, scale, shape):
    """Local robust triangle matching with independent one-to-one verification."""
    sky=_xy(references)
    det=_det(stars)
    seeds=np.array([[s["x"],s["y"]] for s in sorted(stars,key=lambda q:q.get("flux",0),reverse=True) if s.get("snr",0)>=8],dtype=float).reshape(-1,2)
    if len(sky)<8 or len(det)<8:
        return None
    base=tangent(sky,ra0,dec0)*3600/scale
    # Use bright seeds, broad catalogue validation; don't require same brightness ordering.
    ci=np.where(np.all(np.isfinite(base),axis=1))[0][:65]
    di=np.arange(min(30,len(seeds)))
    cs,ct=_triangles(base[ci]); ds,dt=_triangles(seeds[di])
    if not len(cs) or not len(ds):
        return None
    cs_order=np.argsort(cs[:,2]);cs=cs[cs_order];ct=ct[cs_order]
    proposals=[]; attempted=0; best=None; n_found=0
    # Long wide triangles constrain both rotation and plate scale more accurately.
    for k in np.argsort(ds[:,2])[::-1]:
        a=ds[k]
        lo,hi=np.searchsorted(cs[:,2],[a[2]/1.035,a[2]/.965])
        if lo==hi:continue
        matched=np.where(np.max(np.abs(cs[lo:hi,:2]/cs[lo:hi,2,None]-a[:2]/a[2]),axis=1)<.009)[0]+lo
        for m in matched:
            attempted+=1
            if attempted>30000:return best
            indices=ci[ct[m]]
            matrix,off,ratio=_similarity(base[indices],seeds[di[dt[k]]])
            if abs(ratio-1)>.035:continue
            if np.max(np.linalg.norm(base[indices]@matrix+off-seeds[di[dt[k]]],axis=1))>1.5:continue
            # Cheap independent check of 20 bright catalogue stars before full verification.
            pr=base[ci[:35]]@matrix+off
            ii,jj,_=correspond(pr,seeds[:65],3.2)
            if len(ii)<5:continue
            def project(p,matrix=matrix,off=off):
                return tangent(p,ra0,dec0)*3600/scale@matrix+off
            # Refine from all unambiguous detections; then validate independent stars.
            ii,jj,_=correspond(project(sky),det,3.8)
            if len(ii)<8:continue
            matrix,off,ratio=_similarity(base[ii],det[jj])
            if abs(ratio-1)>.035:continue
            def project(p,matrix=matrix,off=off):
                return tangent(p,ra0,dec0)*3600/scale@matrix+off
            solution=validate(project,sky,det,shape,seed=indices)
            if solution:
                solution["method"]="GAIA_PATTERN"
                if best is not None:
                    # Reject competing genuinely different mappings instead of picking an arbitrary tie.
                    delta=np.max(np.linalg.norm(best["project"](sky[ii[:5]])-project(sky[ii[:5]]),axis=1))
                    if delta>4 and abs(best["n_matched"]-solution["n_matched"])<=2:
                        return None
                if best is None or (solution["n_matched"],-solution["rms_px"])>(best["n_matched"],-best["rms_px"]):
                    best=solution
                n_found+=1
                if best["n_matched"]>=18 and n_found>=3:return best
    return best


def astap_header(path, fr, read_header):
    """Optional offline ASTAP. No installation, shell, image upload or modification."""
    candidates=[os.environ.get("ASTROLAB_ASTAP_PATH"),shutil.which("astap_cli"),shutil.which("astap")]
    if os.name=="nt":
        candidates += [str(pathlib.Path(os.environ.get("ProgramFiles","C:/Program Files"))/"astap"/"astap.exe")]
    exe=next((str(pathlib.Path(p).resolve()) for p in candidates if p and pathlib.Path(p).is_file()),None)
    if not exe:return None
    try:
        with tempfile.TemporaryDirectory(prefix="astrolab_astap_") as tmp:
            src=pathlib.Path(tmp)/"frame.fit";shutil.copyfile(path,src)
            args=[exe,"-f",str(src),"-r","10","-fov",str(fr["g_shape"][0]*fr["g_scale_arcsec"]/3600),"-wcs"]
            if fr.get("ra_deg") is not None and fr.get("dec_deg") is not None:
                args += ["-ra",str(fr["ra_deg"]/15),"-spd",str(fr["dec_deg"]+90)]
            subprocess.run(args,cwd=tmp,capture_output=True,timeout=30,check=False)
            wcs=src.with_suffix(".wcs")
            return read_header(wcs) if wcs.exists() else None
    except (OSError,subprocess.TimeoutExpired):
        return None


def associated(project, coords, stars, radius=2.3):
    """Unique detected centroid near a validated sky projection; no nearest-centre guess."""
    p=project(np.asarray([coords]))[0]
    if not np.all(np.isfinite(p)):return None
    ds=[(math.hypot(q["x"]-p[0],q["y"]-p[1]),q) for q in stars]
    close=sorted(((d,q) for d,q in ds if d<=radius),key=lambda p:p[0])
    if len(close)!=1:return None
    return close[0][1]
