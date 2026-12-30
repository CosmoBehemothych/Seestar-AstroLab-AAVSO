#!/usr/bin/env python3
"""Create/check an exact SHA-256 source manifest; reject stale packages/private seed data."""
from __future__ import annotations
import argparse, hashlib, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "SOURCE_MANIFEST.sha256.json"
IGNORED_DIRS = {".git", "__pycache__", ".venv", ".venv-local", ".local-test-profile", "build", "dist", "dist_installer", "node_modules", ".pytest_cache"}

def selected(p):
    rel = p.relative_to(ROOT)
    return not any(x in IGNORED_DIRS for x in rel.parts) and p != MANIFEST and p.suffix not in {".pyc"}

def collect():
    files = {}
    for p in ROOT.rglob("*"):
        if p.is_file() and selected(p):
            rel=p.relative_to(ROOT).as_posix()
            if p.name in {"private_test_report.flag", "private_test_report.py"}:
                raise ValueError(f"Private test capability must never be in a public release source tree: {rel}")
            if p.suffix.lower() in {".exe", ".bat", ".pfx", ".pem", ".key", ".orig", ".rej"}:
                raise ValueError(f"Forbidden binary/uploader/private key/patch backup in source package: {rel}")
            if "Converted_Photometry_Storage" in p.parts:
                if p.name == "user_converted_photometry_db.json":
                    db=json.loads(p.read_text(encoding="utf-8"))
                    if db.get("points") or db.get("sessions"):
                        raise ValueError(f"Nonempty observation seed: {rel}")
                elif p.name != "README_STORAGE.txt":
                    raise ValueError(f"Unexpected private observation data: {rel}")
            if p.name == "user_persistent_store.js" and p.stat().st_size>200:
                raise ValueError(f"Runtime state mirror is not clean: {rel}")
            files[rel]=hashlib.sha256(p.read_bytes()).hexdigest()
    return files

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--create",action="store_true",help="Generate after completing source changes")
    args=parser.parse_args(); current=collect()
    if args.create:
        MANIFEST.write_text(json.dumps({"algorithm":"sha256","files":current},indent=2,sort_keys=True)+"\n",encoding="utf-8")
    else:
        old=json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]
        if old!=current:
            missing=old.keys()-current.keys(); extra=current.keys()-old.keys(); modified={k for k in old.keys()&current.keys() if old[k]!=current[k]}
            raise ValueError(f"Source manifest failed: missing={sorted(missing)}, extra={sorted(extra)}, modified={sorted(modified)}")
    print(f"SOURCE_MANIFEST_OK {len(current)} files; clean observation seeds and no legacy binaries")

if __name__=="__main__":
    try: main()
    except (OSError,ValueError,KeyError) as exc: print(exc,file=sys.stderr);raise SystemExit(1)
