#!/usr/bin/env python3
"""Real Seestar S50 FITS regression with public pinned fixture, no private data.

The publisher documents these as 1000x1000 cutouts of MW Cam, preserving native
Bayer samples. CI downloads and verifies SHA256; pass --archive or ASTROLAB_PUBLIC_FIXTURE for a cached copy.
Source: https://seestar-photometry.readthedocs.io/en/latest/example-data.html
Do not treat the selected raw-field target as catalog-confirmed or submit observations.
"""
import argparse
import os
import urllib.request
import datetime as dt
import gzip
import hashlib
from pathlib import Path
import sys
import tarfile
import tempfile
import numpy as np

SOURCE = 'https://github.com/astronomyk/seestar_photometry/releases/download/example-data-v1/example-data-v1.tar.gz'
SHA = '0c6e38cd5f8c68e6179c5eda4ccecdd5d77df61f89897c67fb573b750cc9c813'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT / 'Source_and_Build/backend'))
import fits_photometry_engine as fpe


def independent_fits(path):
    """Independent FITS primary reader for this documented test fixture only."""
    data = path.read_bytes(); hdr={}; offset=0
    while True:
        c=data[offset:offset+80].decode('ascii'); offset+=80
        if c[:8].strip()=='END': break
        if c[8:10]=='= ':
            # slash only starts a comment outside quoted strings
            v=c[10:]; v=(v.split("'",2)[1] if v.lstrip().startswith("'") else v.split('/',1)[0].strip())
            hdr[c[:8].strip()]=v.strip()
    offset=(offset+2879)//2880*2880
    assert hdr['BITPIX']=='16' and hdr['NAXIS']=='2'
    h,w=int(hdr['NAXIS2']),int(hdr['NAXIS1'])
    img=np.frombuffer(data,dtype='>i2',offset=offset,count=h*w).astype(np.int32).reshape(h,w)
    img=img*int(hdr.get('BSCALE','1'))+int(hdr.get('BZERO','0'))
    pat=hdr['BAYERPAT']
    if hdr.get('ROWORDER','').upper()=='BOTTOM-UP': pat=pat[2:]+pat[:2]
    xy=[divmod(i,2) for i,ch in enumerate(pat) if ch=='G']
    x1,x2=[img[y:h:2,x:w:2] for y,x in xy]
    mean=(x1+x2)/2.; mx=np.maximum(x1,x2)
    def stamp(s):return dt.datetime.fromisoformat(s.replace('Z','+00:00')).replace(tzinfo=dt.timezone.utc).timestamp()/86400+2440587.5
    start=stamp(hdr['DATE-OBS']); end=stamp(hdr['DATE-EXP']) if 'DATE-EXP' in hdr else start+float(hdr['EXPTIME'])/86400
    return hdr,mean,mx,(start+end)/2


def check(archive_path):
    digest=hashlib.sha256(archive_path.read_bytes()).hexdigest()
    assert digest==SHA, f'Unexpected fixture SHA-256: {digest}'
    raw_names=[f'raw_sub_{i}.fits.gz' for i in range(1,6)]
    stack_names=['stack_c17_15min.fits.gz','stack_c17_30min.fits.gz','stack_saturated.fits.gz','crowdsky_mef.fits.gz']
    with tempfile.TemporaryDirectory() as td, tarfile.open(archive_path,'r:gz') as archive:
        base=Path(td); raw=base/'raw';stack=base/'stack';raw.mkdir();stack.mkdir()
        for names,directory in ((raw_names,raw),(stack_names,stack)):
            for name in names:
                members=[m for m in archive.getmembers() if Path(m.name).name==name and m.isfile()]
                assert len(members)==1
                dest=directory/name[:-3]
                dest.write_bytes(gzip.decompress(archive.extractfile(members[0]).read()))
        last=0
        for f in sorted(raw.glob('*.fits')):
            hdr,green,max_green,jd=independent_fits(f)
            result=fpe.read_seestar_fits(f)
            assert result['ok'] and result['time_error'] is None
            assert 'S50' in result['telescope'] and result['exptime']==20. and result['bayer']=='GRBG'
            assert result['g_img'].shape==(500,500)
            np.testing.assert_array_equal(result['g_img'],green)
            np.testing.assert_array_equal(result['g_max'],max_green)
            assert abs(result['jd_mid']-jd)*86400<.001, (result['jd_mid'],jd)
            assert result['jd_mid']>last;last=result['jd_mid']
            print(f'{f.name}: 250000 independent green cells equal; exposure midpoint delta={abs(result["jd_mid"]-jd)*86400:.6f}s')
        for f in sorted(stack.glob('*.fits')):
            result=fpe.read_seestar_fits(f)
            assert not result['ok'] and result.get('rejected_stack') is True
            print(f'{f.name}: safely excluded ({result["reason"]})')
        result=fpe.analyze_fits_folder(raw,generate_previews=True,use_vsp_wcs=False,star_name_hint='MW Cam')
        assert result['ok'] and result['frames_processed']==5
        assert result['exportable_count']==0 and not result['aavso_eligible']
        assert all(not f['aavso_eligible'] for f in result['frames'])
        assert all(f.get('preview_jpeg','').startswith('data:image/jpeg;base64,') for f in result['frames'])
        print('PUBLIC_SEESTAR_PASS: 5 raw frames, 4 unsupported products rejected, no unverified scientific export')
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--archive',type=Path,default=os.environ.get('ASTROLAB_PUBLIC_FIXTURE'))
    args=parser.parse_args()
    if args.archive:
        check(Path(args.archive)); return
    # CI runs the same pinned public Seestar fixture on both platforms. A failed
    # transfer or hash mismatch is a failed test, not a silently passing skip.
    with tempfile.TemporaryDirectory() as td:
        archive_path=Path(td)/'seestar-fixture.tar.gz'
        req=urllib.request.Request(SOURCE,headers={'User-Agent':'Seestar-AstroLab-regression/1.6'})
        maximum=40*1024*1024
        with urllib.request.urlopen(req,timeout=60) as response,archive_path.open('wb') as out:
            total=0
            while chunk:=response.read(1024*1024):
                total+=len(chunk)
                if total>maximum: raise ValueError('Public fixture exceeds size limit')
                out.write(chunk)
        check(archive_path)

if __name__=='__main__':main()
