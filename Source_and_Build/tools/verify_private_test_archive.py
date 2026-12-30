"""Fail closed if a production PyInstaller one-file payload contains any private-test generator."""
import argparse
from pathlib import Path

FORBIDDEN_UI=(b"backend_private_test_report_enabled",b"backend_save_private_test_report",
              b"backend_save_private_webobs_preview",b"btnProPrivateWebObsPreview",
              b"btnProPrivateTestCsv",b"btnPrivateTestCsv")
def forbidden_name(name):
    norm=name.replace("\\","/").lower()
    return norm.split("/")[-1] in {"private_test_report.flag","private_test_report.py","private_test_report.pyc"} or norm.endswith(".private_test_report") or norm=="private_test_report"

def verify_archive(archive):
    names=list(archive.toc)
    bad=[n for n in names if forbidden_name(n)]
    pyz=[]
    for name in names:
        if archive.toc[name][-1]=='z':
            embedded=archive.open_embedded_archive(name)
            pyz.append(name)
            bad.extend(n for n in embedded.toc if forbidden_name(n))
    if not pyz:
        raise ValueError("No embedded PYZ found; cannot verify frozen modules")
    if bad:
        raise ValueError("Private test capability found in actual executable archive: "+", ".join(bad))
    ui=[n for n in names if n.replace("\\","/").lower().endswith("/astrolab_engine_bridge.js")]
    if len(ui)!=1:
        raise ValueError("Cannot verify exact bundled UI script")
    if any(token in archive.extract(ui[0]) for token in FORBIDDEN_UI):
        raise ValueError("Private test generator controls/API found in actual bundled UI")

def main():
    from PyInstaller.archive.readers import CArchiveReader
    parser=argparse.ArgumentParser()
    parser.add_argument("executable",type=Path)
    args=parser.parse_args()
    try:
        verify_archive(CArchiveReader(str(args.executable)))
    except Exception as exc:
        raise SystemExit("PUBLIC_ARCHIVE_POLICY_FAILED: "+str(exc))
    print("PUBLIC_ARCHIVE_POLICY_PASS: no private test marker, generator module, or generation UI")

if __name__=="__main__":
    main()
