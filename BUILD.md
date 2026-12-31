# Build Seestar AstroLab AAVSO from source (1.6.2)

This is the reviewed **source-only** working snapshot. It contains no stale
installer or GitHub updater. Building it never pushes, uploads or creates a
GitHub release.

## Windows prerequisites

- Windows 10/11 x64.
- Python 3.11 x64: [official Windows installer](https://www.python.org/downloads/release/python-3119/).
- Node.js LTS: [official Windows download](https://nodejs.org/en/download).
- Microsoft Edge WebView2 Evergreen Runtime: [official download](https://developer.microsoft.com/microsoft-edge/webview2/).
- Inno Setup 6: [official 6.7.4 release](https://github.com/jrsoftware/issrc/releases/tag/is-6_7_4). The compiler must already be installed.
- Network access to install the pinned direct dependencies in
  `Source_and_Build/requirements-build-windows.txt`, Playwright Chromium and the pinned public Seestar S50 fixture (18.3 MB). For the fixture, a cached verified archive may be supplied in `ASTROLAB_PUBLIC_FIXTURE`; the test still verifies the publisher SHA-256.

## One-click build

Extract the complete ZIP into an ordinary writable local folder (do not run from inside the ZIP). Install any missing prerequisites yourself using the official links above. Double-click **`Build_AstroLab_One_Click.cmd`**. The launcher checks Python 3.11 x64, Node.js, Inno Setup 6 and the WebView2 Runtime, then invokes the local PowerShell build with process-only execution policy. It does not install system prerequisites, request administrator access, change the machine-wide execution policy, install AstroLab or publish anything.

The build validates the exact source manifest before creating a local virtual environment, installs pinned build dependencies and Chromium, runs every mandatory source acceptance suite and checks that tests did not modify packaged source. This includes the actual browser route recorder, content audit, public FITS fixture, native persistence/science tests and Wi-Fi regressions. It stops on the first failed mandatory stage; no test-skipping option is accepted. Test data and logs are isolated in temporary directories, not your personal AstroLab profile.

The console shows progress and the local log path. Logs are written to `%TEMP%\SeestarAstroLabBuild\`; the script prints the separate temporary QA evidence location. The output folder opens only if the build succeeds. A first run can take tens of minutes or longer, depending on PC speed, internet access and the complete test suite. An unsuccessful build must not be used for distribution.

For advanced users, after extracting the archive, the equivalent manual invocation is:

```powershell
$python = py -3.11 -c "import sys; print(sys.executable)"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Build_Local_Windows.ps1 -Python $python
```

The script verifies source hashes, creates an isolated virtual environment,
checks the dependency environment, runs all regression suites (including
browser tests), checks that tests did not modify packaged source, builds the
PyInstaller binary and Inno Setup installer, and records hashes and resolved
dependency versions. No distribution or signing is automatic. Direct dependency
pins and recorded resolved versions improve traceability but are not a fully
hashed transitive lock, nor a guarantee of byte-identical Windows binaries.

The generated installer is unsigned. The one-click builder does not run installation/upgrade smoke checks against your existing Windows profile. Before public distribution, test it separately in a clean Windows
VM: install, open and exit, check WebView2 and language, run local FITS and CSV
tests, verify data persistence on upgrade and uninstall, and compare executable
contents/version against this source. The Windows CI additionally runs seven actual Inno Setup language/upgrade checks using a disposable Windows profile. The native GUI and WebView2 must still be exercised on actual supported Windows hardware; the language tests do not claim interactive desktop coverage.

Output: `Source_and_Build/dist_installer/`, including SHA256SUMS.txt,
SOURCE_MANIFEST.sha256.json and BUILD_DEPENDENCIES.txt.
If source is deliberately changed, review all changes and explicitly regenerate
the manifest with `python Source_and_Build/tools/verify_source_tree.py --create`.
Do not regenerate it merely to suppress a verification failure.

CI runs mandatory scientific and UI acceptance tests independently of packaging. The final delivery gate checks that every prerequisite succeeded and that the Windows artifact checksum and source manifest match the exact checked-out commit. The validation workflow does not publish a release. Publication requires a separate authorized action.

## Public export safeguard

The production source, UI and installer contain no diagnostic generator or preview export bypass. Production builds cannot activate such tools. The packer checks the actual PyInstaller archive for absence of their marker, generator module, and UI controls. Previously generated marked private files are rejected even if renamed. Lab-only inspection of frames and plots remains available; saturated or otherwise invalid measurements cannot be prepared as scientific AAVSO Extended files. The app opens the official WebObs page only after a successful local scientific save; it never submits measurements.

The 1.6.2 security build pins certifi 2026.11.20 and Pillow 13.0.0.
The mandatory dependency regression checks the bundled CA fingerprint, TLS
verification flags, authorized routing and FITS preview/measurement. Keep Windows
and its trust store updated because the existing system-CA fallback is retained.
