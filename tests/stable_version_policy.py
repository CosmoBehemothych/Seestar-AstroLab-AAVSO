"""Production version invariants. Test exact markers, not alpha comments/history."""
import json,re
from pathlib import Path
STABLE="1.6.0"
WINDOWS_BUILD="1.6.0.12"  # monotonic PE numeric build, greater than alpha.11

def assert_stable_version_markers(root):
    root=Path(root)
    def read(rel):return (root/rel).read_text(encoding="utf-8")
    fields={
      "Source_and_Build/desktop_launcher.py":r'^APP_VERSION\s*=\s*"([^"]+)"',
      "Source_and_Build/backend/astrolab_backend_core.py":r'^APP_VERSION\s*=\s*"([^"]+)"',
      "Source_and_Build/Seestar_AstroLab_Installer.iss":r'^#define MyAppVersion\s+"([^"]+)"',
      "Source_and_Build/version_info.txt":r"StringStruct\(u'ProductVersion',\s*u'([^']+)'\)",
      "Source_and_Build/pwa_mobile_and_electron/astrolab_engine_bridge.js":r'const\s+LOCAL_VER\s*=\s*"([^"]+)"',
      "Source_and_Build/tools/astrolab_error_monitor.py":r'^APP_MONITOR_VERSION\s*=\s*"([^"]+)"',
    }
    for rel,pattern in fields.items():
        matches=re.findall(pattern,read(rel),re.M)
        assert matches==[STABLE],(rel,matches)
    installer=read("Source_and_Build/Seestar_AstroLab_Installer.iss");versioninfo=read("Source_and_Build/version_info.txt")
    assert re.findall(r'^#define MyAppNumericVersion\s+"([^"]+)"',installer,re.M)==[WINDOWS_BUILD]
    assert re.findall(r"StringStruct\(u'FileVersion',\s*u'([^']+)'\)",versioninfo)==[WINDOWS_BUILD]
    assert re.search(r'filevers=\(1,\s*6,\s*0,\s*12\)',versioninfo) and re.search(r'prodvers=\(1,\s*6,\s*0,\s*12\)',versioninfo)
    assert '#define MyAppId "SeestarAstroLab_is1"' in installer
    assert json.loads(read("Source_and_Build/package.json"))["version"]==STABLE
    for rel in ("Converted_Photometry_Storage/user_converted_photometry_db.json","Source_and_Build/Converted_Photometry_Storage/user_converted_photometry_db.json"):
        seed=json.loads(read(rel));assert seed=={"version":STABLE,"sessions":[],"points":[]}
    # README and verification header identify the actual release, not an old
    # historical alpha note somewhere in the document.
    for rel in ("README.md","VERIFY.txt","BUILD.md"):
        heading=read(rel).splitlines()[0]
        assert re.search(r'(?<![\d.])v?1\.6\.0(?![\d.-])',heading),(rel,heading)
    bridge=read("Source_and_Build/pwa_mobile_and_electron/astrolab_engine_bridge.js")
    assert 'application: "Seestar AstroLab AAVSO v1.6.0"' in bridge
    html=read("Source_and_Build/pwa_mobile_and_electron/index.html")
    assert re.search(r'<title[^>]*>[^<]*\bv1\.6\.0</title>',html)
    assert 'astrolab_engine_bridge.js?v=1.6.0"' in html
    assert not re.search(r'\?v=1\.6\.0-alpha',html)
    for rel in ("Build_Local_Windows.ps1",".github/workflows/build.yml","VERIFY.txt"):
        txt=read(rel)
        assert "Seestar_AstroLab_Setup_v1.6.0.exe" in txt and not re.search(r'Seestar_AstroLab_Setup_v1\.6\.0-alpha',txt),rel
    assert "Seestar-AstroLab-AAVSO-1.6.0-UX-V2-Inno-Windows" in read(".github/workflows/build.yml")
