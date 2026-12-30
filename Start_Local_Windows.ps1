# Local-only test launch. Nothing is published or submitted. The source runs with a separate test profile.
param([string]$Python="py")
$ErrorActionPreference='Stop'
$Root=$PSScriptRoot
Push-Location $Root
try {
    & $Python -3.11 -c "import sys,struct; assert sys.platform=='win32' and struct.calcsize('P')==8, 'Windows x64 Python 3.11 required'"
    if($LASTEXITCODE -ne 0){throw 'Install official Python 3.11 (64-bit) first, with the Python Launcher.'}
    & $Python -3.11 'Source_and_Build/tools/verify_source_tree.py'
    if($LASTEXITCODE -ne 0){throw 'Source files changed or package is incomplete. Extract the original ZIP again.'}
    if(-not (Test-Path '.venv-local/Scripts/python.exe')){
        & $Python -3.11 -m venv '.venv-local'
        if($LASTEXITCODE -ne 0){throw 'Failed creating local test environment'}
    }
    $Py=Join-Path $Root '.venv-local/Scripts/python.exe'
    & $Py -m pip install -r 'Source_and_Build/requirements-runtime-windows.txt'
    if($LASTEXITCODE -ne 0){throw 'Runtime dependency install failed'}
    $env:PYTHONUTF8='1'
    $env:ASTROLAB_PROFILE_DIR=Join-Path $Root '.local-test-profile/appdata'
    $env:ASTROLAB_STORAGE_DIR=Join-Path $Root '.local-test-profile/observations'
    $env:ASTROLAB_LOG_DIR=Join-Path $Root '.local-test-profile/logs'
    $env:ASTROLAB_ENABLE_LOOPBACK_RPC='0'
    & $Py 'Source_and_Build/desktop_launcher.py'
    if($LASTEXITCODE -ne 0){throw 'AstroLab exited with an error; see the console and diagnostic report'}
} finally {Pop-Location}
