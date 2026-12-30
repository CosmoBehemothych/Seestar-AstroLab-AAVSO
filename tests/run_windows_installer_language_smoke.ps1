# Actual Inno Setup language selection smoke test. Use exclusively on a disposable
# GitHub Windows runner. Never run against the author's or a customer's profile.
param([Parameter(Mandatory=$true)][string]$Installer)
$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or -not $env:RUNNER_TEMP) {
  throw 'This destructive installation smoke test is restricted to a disposable GitHub runner.'
}
$installerPath = (Resolve-Path $Installer).Path
$profile = Join-Path $env:APPDATA 'Seestar_AstroLab'
$target = Join-Path $env:RUNNER_TEMP 'SeestarLanguageSmoke'
if (Test-Path $profile) {
  throw 'Unexpected existing profile; refusing to overwrite it.'
}
if (Test-Path $target) {
  throw 'Unexpected existing installation; refusing to overwrite it.'
}
New-Item $profile -ItemType Directory | Out-Null
$store = Join-Path $profile 'user_persistent_store.json'
@{lang='ru';seestar_lang='ru';seestar_user_lang='ru';obscode='TEST';history='KEEP_THIS_HISTORY'} |
  ConvertTo-Json | Set-Content -Path $store -Encoding utf8NoBOM
$languages = [ordered]@{
  english='en'; russian='ru'; spanish='es'; german='de'; french='fr'; chinese='zh'; czech='cs'
}
try {
  & .\.venv\Scripts\python.exe tests/run_api_credentials_autotest.py --seed-profile $profile
  if ($LASTEXITCODE -ne 0) { throw "Seed DPAPI profile failed" }
  foreach ($lang in $languages.Keys) {
    $log = Join-Path $env:RUNNER_TEMP "Inno-$lang.log"
    $arguments = "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /CURRENTUSER /LANG=$lang /DIR=`"$target`" /TASKS= /LOG=`"$log`""
    $p = Start-Process -FilePath $installerPath -ArgumentList $arguments -Wait -PassThru
    if ($p.ExitCode -ne 0) { throw "Inno install failed for $lang (code $($p.ExitCode)); see $log" }
    $code = $languages[$lang]
    $marker = Get-Content -Path (Join-Path $profile 'installer_lang.txt') -Raw
    $appMarker = Get-Content -Path (Join-Path $target 'installer_language.txt') -Raw
    if ($marker -notmatch "^$code\|[0-9]{14}$" -or $appMarker -ne $marker) { throw "Wrong language marker for $lang" }
    $existing = Get-Content $store -Raw | ConvertFrom-Json
    if ($existing.history -ne 'KEEP_THIS_HISTORY' -or $existing.obscode -ne 'TEST') { throw 'Installer overwrote settings/history.' }
    & .\.venv\Scripts\python.exe tests/run_desktop_locale_folder_date_autotest.py --installed-profile $profile $code $target
    if ($LASTEXITCODE -ne 0) { throw "Launcher language smoke failed for $lang" }
    & .\.venv\Scripts\python.exe tests/run_api_credentials_autotest.py --verify-profile $profile
    if ($LASTEXITCODE -ne 0) { throw "DPAPI credential lost during upgrade for $lang" }
    if (-not (Test-Path (Join-Path $target 'Seestar AstroLab.exe'))) { throw 'Application missing after install.' }
  }
  Write-Host 'ACTUAL INNO INSTALL/UPGRADE LANGUAGE SMOKE: ALL SEVEN PASS'
} finally {
  $uninstaller = Join-Path $target 'unins000.exe'
  if (Test-Path $uninstaller) {
    $u = Start-Process -FilePath $uninstaller -ArgumentList '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART' -Wait -PassThru
    if ($u.ExitCode -ne 0) { Write-Warning "Uninstaller code $($u.ExitCode)" }
  }
  if (Test-Path $target) { Remove-Item -Recurse -Force $target }
  if (Test-Path $profile) { Remove-Item -Recurse -Force $profile }
}
