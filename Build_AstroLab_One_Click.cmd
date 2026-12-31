@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || goto :fail
title Seestar AstroLab - local verified build
echo =====================================================
echo   Seestar AstroLab AAVSO 1.6.2 - local source build
echo =====================================================
echo This builds a Windows installer; it does not install AstroLab,
echo publish code, change global execution policy or upload observations.
echo It downloads pinned Python packages, Chromium and a public test fixture.
echo Existing observations/settings are not used by the tests.
echo.
set "ASTROLAB_BUILD_PYTHON="
where py.exe >nul 2>nul
if errorlevel 1 goto :try_python
for /f "usebackq delims=" %%P in (`py -3.11 -c "import sys,struct; assert sys.platform=='win32' and sys.version_info[:2]==(3,11) and struct.calcsize('P')==8; print(sys.executable)" 2^>nul`) do set "ASTROLAB_BUILD_PYTHON=%%P"
:try_python
if defined ASTROLAB_BUILD_PYTHON goto :check_node
where python.exe >nul 2>nul
if errorlevel 1 goto :missing_python
for /f "usebackq delims=" %%P in (`python -c "import sys,struct; assert sys.platform=='win32' and sys.version_info[:2]==(3,11) and struct.calcsize('P')==8; print(sys.executable)" 2^>nul`) do set "ASTROLAB_BUILD_PYTHON=%%P"
if not defined ASTROLAB_BUILD_PYTHON goto :missing_python
:check_node
where node.exe >nul 2>nul
if errorlevel 1 goto :missing_node
node --version
if errorlevel 1 goto :missing_node
set "ASTROLAB_BUILD_INNO="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ASTROLAB_BUILD_INNO=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not defined ASTROLAB_BUILD_INNO if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ASTROLAB_BUILD_INNO=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not defined ASTROLAB_BUILD_INNO if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ASTROLAB_BUILD_INNO=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not defined ASTROLAB_BUILD_INNO goto :missing_inno
where powershell.exe >nul 2>nul
if errorlevel 1 goto :missing_powershell
powershell.exe -NoProfile -Command "$paths=@('HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}','HKCU:\Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'); foreach($p in $paths){try{$v=(Get-ItemProperty -LiteralPath $p -Name pv -ErrorAction Stop).pv;if([version]$v -gt [version]'0.0.0.0'){exit 0}}catch{}};exit 1"
if errorlevel 1 goto :missing_webview
set "ASTROLAB_BUILD_ROOT=%~dp0"
set "ASTROLAB_BUILD_LOGDIR=%TEMP%\SeestarAstroLabBuild"
if not exist "%ASTROLAB_BUILD_LOGDIR%" mkdir "%ASTROLAB_BUILD_LOGDIR%"
if errorlevel 1 goto :fail
set "ASTROLAB_BUILD_LOG=%ASTROLAB_BUILD_LOGDIR%\build-%RANDOM%-%RANDOM%.log"
echo Python: "%ASTROLAB_BUILD_PYTHON%"
echo Inno Setup: "%ASTROLAB_BUILD_INNO%"
echo Log: "%ASTROLAB_BUILD_LOG%"
echo.
echo Starting all mandatory checks and source build...
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop';$code=0;Start-Transcript -LiteralPath $env:ASTROLAB_BUILD_LOG -Force;try { & (Join-Path $env:ASTROLAB_BUILD_ROOT 'Build_Local_Windows.ps1') -Python $env:ASTROLAB_BUILD_PYTHON -InnoSetup $env:ASTROLAB_BUILD_INNO } catch { Write-Host $_ -ForegroundColor Red;$code=1 } finally { Stop-Transcript }; exit $code"
if errorlevel 1 goto :build_failed
if not exist "%ASTROLAB_BUILD_ROOT%Source_and_Build\dist_installer\Seestar_AstroLab_Setup_v1.6.2.exe" goto :build_failed
echo.
echo Build succeeded. The installer is unsigned and needs separate installation testing.
echo Output: "%ASTROLAB_BUILD_ROOT%Source_and_Build\dist_installer"
echo Log: "%ASTROLAB_BUILD_LOG%"
explorer.exe "%ASTROLAB_BUILD_ROOT%Source_and_Build\dist_installer"
pause
exit /b 0
:missing_python
echo Python 3.11 x64 not found. Install the Windows x64 release from:
echo https://www.python.org/downloads/release/python-3119/
goto :fail
:missing_node
echo Node.js not found. Install Windows LTS from:
echo https://nodejs.org/en/download
goto :fail
:missing_inno
echo Inno Setup 6 compiler not found. Install the official 6.7.4 release from:
echo https://github.com/jrsoftware/issrc/releases/tag/is-6_7_4
goto :fail
:missing_webview
echo Microsoft Edge WebView2 Runtime not detected. Install Evergreen Runtime from:
echo https://developer.microsoft.com/microsoft-edge/webview2/
goto :fail
:missing_powershell
echo Windows PowerShell not found. This builder requires Windows 10 or 11.
goto :fail
:build_failed
echo.
echo Build stopped. Do not distribute any old or incomplete installer.
echo Read the log: "%ASTROLAB_BUILD_LOG%"
:fail
echo.
echo No automatic system installations were attempted.
pause
exit /b 1
