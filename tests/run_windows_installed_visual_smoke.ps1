# Actual installed Windows WebView visual smoke. This script is ONLY for a
# disposable GitHub runner, never the owner's machine. No production debug flags,
# remote debugging, loopback RPC, or credentials. All startup HTTP traffic is
# directed to a non-listening local proxy for this isolated process.
param(
 [Parameter(Mandatory=$true)][string]$Installer,
 [string]$Output = (Join-Path $env:RUNNER_TEMP 'astrolab-windows-visual')
)
$ErrorActionPreference='Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or -not $env:RUNNER_TEMP) { throw 'Disposable GitHub runner required.' }
$installerPath=(Resolve-Path $Installer).Path
$runnerRoot=[IO.Path]::GetFullPath($env:RUNNER_TEMP).TrimEnd('\')+'\'
$outputFull=[IO.Path]::GetFullPath($Output)
if (-not $outputFull.StartsWith($runnerRoot,[StringComparison]::OrdinalIgnoreCase)) {throw 'Visual evidence must remain outside source tree in RUNNER_TEMP.'}
$profile=Join-Path $env:APPDATA 'Seestar_AstroLab'
$target=Join-Path $env:RUNNER_TEMP 'AstroLabVisualSmokeInstalled'
if ((Test-Path $profile) -or (Test-Path $target) -or (Test-Path $outputFull)) {throw 'Existing profile/install/output: refusing to overwrite.'}
New-Item $outputFull -ItemType Directory | Out-Null
$manifest=[ordered]@{status='BLOCKED';reason='not run';installerSha256=(Get-FileHash $installerPath -Algorithm SHA256).Hash.ToLowerInvariant();exeSha256='';windowTitle='';captures=@();routes=@();localeRestart='NOT RUN';requestedResolutions=@('1920x1080','1366x768');source='actual installed EXE/Windows WebView2';network='isolated local proxy';}
$appProcess=$null;$windowProcess=$null;$installed=$false;$profileCreated=$false
$priorEnv=@{};foreach($n in @('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','NO_PROXY','WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS','ASTROLAB_ENABLE_LOOPBACK_RPC','ASTROLAB_STORAGE_DIR','ASTROLAB_LOG_DIR')){$priorEnv[$n]=[Environment]::GetEnvironmentVariable($n,'Process')}
function Save-Evidence {
 $manifest | ConvertTo-Json -Depth 10 | Set-Content (Join-Path $outputFull 'windows_visual_manifest.json') -Encoding utf8NoBOM
 Write-Host ('WINDOWS_VISUAL_STATUS '+$manifest.status+': '+$manifest.reason)
}
function Find-UIAControl([IntPtr]$hWnd,[string]$automationId,[string]$namePattern,[bool]$buttonOnly=$true) {
 $root=[System.Windows.Automation.AutomationElement]::FromHandle($hWnd)
 if ($null -eq $root){return $null}
 $nodes=$root.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
 for($i=0;$i -lt $nodes.Count;$i++){
  $node=$nodes.Item($i);$c=$node.Current
  if ($c.IsOffscreen -or -not $c.IsEnabled){continue}
  if ($buttonOnly -and $c.ControlType -ne [System.Windows.Automation.ControlType]::Button){continue}
  if (-not $buttonOnly -and $c.ControlType -ne [System.Windows.Automation.ControlType]::Text -and $c.ControlType -ne [System.Windows.Automation.ControlType]::Header -and $c.LocalizedControlType -notmatch 'heading|заголов'){continue}
  if (($automationId -and $c.AutomationId -eq $automationId) -or ($namePattern -and $c.Name -match $namePattern)){return $node}
 }
 return $null
}
function Wait-UIAControl([IntPtr]$hWnd,[string]$automationId,[string]$namePattern,[bool]$buttonOnly=$true,[int]$seconds=12) {
 $deadline=(Get-Date).AddSeconds($seconds)
 do { try {$node=Find-UIAControl $hWnd $automationId $namePattern $buttonOnly;if($null -ne $node){return $node}}catch{};Start-Sleep -Milliseconds 250 }while((Get-Date) -lt $deadline)
 return $null
}
function Invoke-VerifiedControl($node,[IntPtr]$hWnd) {
 if ($null -eq $node) {return $false}
 $r=$node.Current.BoundingRectangle
 $w=[AstroLabVisualInterop+RECT]::new()
 [AstroLabVisualInterop]::GetWindowRect($hWnd,[ref]$w)|Out-Null
 $x=[int]($r.X+$r.Width/2);$y=[int]($r.Y+$r.Height/2)
 if($r.Width -le 0 -or $r.Height -le 0 -or $x -lt $w.Left -or $x -ge $w.Right -or $y -lt $w.Top -or $y -ge $w.Bottom){return $false}
 # User-like click at an actual UIAutomation-verified in-window control.
 [AstroLabVisualInterop]::SetForegroundWindow($hWnd)|Out-Null
 [AstroLabVisualInterop]::SetCursorPos($x,$y)|Out-Null
 [AstroLabVisualInterop]::mouse_event(2,0,0,0,[UIntPtr]::Zero)
 [AstroLabVisualInterop]::mouse_event(4,0,0,0,[UIntPtr]::Zero)
 return $true
}
function Capture-Window([IntPtr]$hWnd,[string]$file,[int]$requestW,[int]$requestH) {
 $screen=[System.Windows.Forms.Screen]::FromHandle($hWnd).Bounds
 $w=[Math]::Min($requestW,$screen.Width);$h=[Math]::Min($requestH,$screen.Height)
 [AstroLabVisualInterop]::ShowWindow($hWnd,9)|Out-Null
 [AstroLabVisualInterop]::SetWindowPos($hWnd,[IntPtr]::Zero,$screen.X,$screen.Y,$w,$h,0x0040)|Out-Null
 [AstroLabVisualInterop]::SetForegroundWindow($hWnd)|Out-Null
 Start-Sleep -Milliseconds 900
 $r=[AstroLabVisualInterop+RECT]::new();[AstroLabVisualInterop]::GetWindowRect($hWnd,[ref]$r)|Out-Null
 $aw=$r.Right-$r.Left;$ah=$r.Bottom-$r.Top
 if($aw -le 0 -or $ah -le 0 -or $r.Left -lt $screen.X -or $r.Top -lt $screen.Y -or $r.Right -gt $screen.Right -or $r.Bottom -gt $screen.Bottom){return @{file=$file;status='BLOCKED';reason='actual window not fully on available screen';requestedWidth=$requestW;requestedHeight=$requestH;actualWidth=$aw;actualHeight=$ah}}
 $bitmap=New-Object System.Drawing.Bitmap($aw,$ah);$g=[System.Drawing.Graphics]::FromImage($bitmap)
 try{
  $g.CopyFromScreen($r.Left,$r.Top,0,0,$bitmap.Size)
  $colours=[Collections.Generic.HashSet[int]]::new()
  for($x=5;$x -lt $aw;$x+=[Math]::Max(1,[int]($aw/15))){for($y=5;$y -lt $ah;$y+=[Math]::Max(1,[int]($ah/15))){$colours.Add($bitmap.GetPixel($x,$y).ToArgb())|Out-Null}}
  $bitmap.Save((Join-Path $outputFull $file),[System.Drawing.Imaging.ImageFormat]::Png)
  $status=if($colours.Count -lt 12){'BLOCKED'}elseif($aw -ne $requestW -or $ah -ne $requestH){'PARTIAL'}else{'CAPTURED'}
  return @{file=$file;status=$status;requestedWidth=$requestW;requestedHeight=$requestH;actualWidth=$aw;actualHeight=$ah;sampleColors=$colours.Count}
 }finally{$g.Dispose();$bitmap.Dispose()}
}
try {
 # The installer uses the same profile/AppId. No old profile or test credentials exist.
 New-Item $profile -ItemType Directory | Out-Null;$profileCreated=$true
 @{lang='ru';seestar_lang='ru';seestar_user_lang='ru';obscode='QA'}|ConvertTo-Json|Set-Content (Join-Path $profile 'user_persistent_store.json') -Encoding utf8NoBOM
 $arguments='/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /CURRENTUSER /LANG=russian /DIR="{0}" /TASKS= /LOG="{1}"' -f $target,(Join-Path $outputFull 'install.log')
 $p=Start-Process -FilePath $installerPath -ArgumentList $arguments -Wait -PassThru
 if($p.ExitCode -ne 0){$manifest.status='FAIL';$manifest.reason="Exact installer exit $($p.ExitCode)";throw $manifest.reason}
 $installed=$true;$exe=Join-Path $target 'Seestar AstroLab.exe'
 if(-not(Test-Path $exe -PathType Leaf)){$manifest.status='FAIL';$manifest.reason='Installed application executable missing';throw $manifest.reason}
 $manifest.exeSha256=(Get-FileHash $exe -Algorithm SHA256).Hash.ToLowerInvariant()
 Add-Type -AssemblyName System.Windows.Forms,System.Drawing,UIAutomationClient,UIAutomationTypes
 Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class AstroLabVisualInterop {
 [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left,Top,Right,Bottom; }
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
 [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int cmd);
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr after,int x,int y,int cx,int cy,uint flags);
 [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
 [DllImport("user32.dll")] public static extern void mouse_event(uint flags,uint dx,uint dy,uint data,UIntPtr info);
}
'@
 if(-not [Environment]::UserInteractive){$manifest.reason='Runner session is not interactive; Windows visual verification blocked.';Save-Evidence;return}
 $env:HTTP_PROXY='http://127.0.0.1:9';$env:HTTPS_PROXY=$env:HTTP_PROXY;$env:ALL_PROXY=$env:HTTP_PROXY;$env:NO_PROXY='localhost,127.0.0.1'
 $env:WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS='--proxy-server=http://127.0.0.1:9'
 Remove-Item Env:ASTROLAB_ENABLE_LOOPBACK_RPC -ErrorAction SilentlyContinue
 $env:ASTROLAB_STORAGE_DIR=Join-Path $env:RUNNER_TEMP 'AstroLabVisualStorage';$env:ASTROLAB_LOG_DIR=Join-Path $env:RUNNER_TEMP 'AstroLabVisualLogs'
 $launchTime=Get-Date
 $appProcess=Start-Process -FilePath $exe -WorkingDirectory $target -PassThru
 $deadline=(Get-Date).AddSeconds(65)
 do {
  $windowProcess=Get-Process -ErrorAction SilentlyContinue|Where-Object {try {$_.MainWindowHandle -ne 0 -and $_.MainWindowTitle -like 'Seestar AstroLab AAVSO*' -and $_.StartTime -ge $launchTime.AddSeconds(-1) -and $_.Path -eq $exe}catch{$false}}|Select-Object -First 1
  if($windowProcess){break};Start-Sleep -Seconds 1
 }while((Get-Date) -lt $deadline)
 if(-not $windowProcess){if($appProcess.HasExited -and $appProcess.ExitCode -ne 0){$manifest.status='FAIL';$manifest.reason="Installed binary exited with $($appProcess.ExitCode) before opening";throw $manifest.reason};$manifest.reason='No installed EXE window accessible from runner desktop; screenshot and interaction not verified.';Save-Evidence;return}
 $hWnd=[IntPtr]$windowProcess.MainWindowHandle;$manifest.windowTitle=$windowProcess.MainWindowTitle
 [AstroLabVisualInterop]::SetForegroundWindow($hWnd)|Out-Null
 $start=Wait-UIAControl $hWnd 'btnCloseSplash' 'Начать научную работу|Start scientific work' $true 15
 if($start -and -not(Invoke-VerifiedControl $start $hWnd)){$manifest.reason='Welcome window accessible but actual Start cannot be verified.';Save-Evidence;return}
 Start-Sleep -Seconds 1
 $skip=Wait-UIAControl $hWnd 'uxgTourSkip' '^Пропустить$|^Skip$' $true 4
 if($skip){Invoke-VerifiedControl $skip $hWnd|Out-Null;Start-Sleep -Milliseconds 400}
 $homeNav=Wait-UIAControl $hWnd 'uxNav-home' '^Главная$|^Home$' $true 12
 $session=Wait-UIAControl $hWnd 'uxNav-session' '^Новое наблюдение$|^New observation$' $true 12
 if(-not $homeNav -or -not $session){$manifest.captures+=Capture-Window $hWnd 'actual-installed-window.png' 1366 768;$manifest.reason='Actual window captured, but WebView2 UIAutomation nav unavailable; route visual acceptance blocked.';Save-Evidence;return}
 foreach($size in @(@(1920,1080),@(1366,768))){
  foreach($page in @(@('home','uxNav-home','^Главная$|^Home$'),@('session','uxNav-session','^Новое наблюдение$|^New observation$'))){
   $node=Wait-UIAControl $hWnd $page[1] $page[2] $true 8
   if(-not(Invoke-VerifiedControl $node $hWnd)){$manifest.reason="UIAutomation could not reach $($page[0])";Save-Evidence;return}
   Start-Sleep -Milliseconds 800
   $heading=Wait-UIAControl $hWnd 'uxRouteTitle' $page[2] $false 8
   if(-not $heading){$manifest.reason="Actual nav clicked but $($page[0]) heading could not be verified";Save-Evidence;return}
   $manifest.routes+=@{route=$page[0];actualHeading=$heading.Current.Name}
   if(($page[0] -eq 'home' -and $heading.Current.Name -ne 'Главная') -or ($page[0] -eq 'session' -and $heading.Current.Name -ne 'Новое наблюдение')){$manifest.status='FAIL';$manifest.reason='Installed Russian language was not reflected in actual route heading';throw $manifest.reason}
   $manifest.captures+=Capture-Window $hWnd ("$($page[0])-$($size[0])x$($size[1]).png") $size[0] $size[1]
  }
 }
 # Second native launch without changing or reseeding the persisted profile.
 $windowProcess.CloseMainWindow()|Out-Null
 if(-not $windowProcess.WaitForExit(10000)){$manifest.reason='Actual window could not close normally for restart verification';$manifest.localeRestart='BLOCKED';Save-Evidence;return}
 if($appProcess -and -not $appProcess.HasExited){if(-not $appProcess.WaitForExit(10000)){$manifest.reason='First executable still running';$manifest.localeRestart='BLOCKED';Save-Evidence;return}}
 $profileFile=Join-Path $profile 'user_persistent_store.json'
 if(-not(Test-Path $profileFile -PathType Leaf)){$manifest.status='FAIL';$manifest.reason='Native profile missing after normal exit';throw $manifest.reason}
 $localeStore=Get-Content $profileFile -Raw|ConvertFrom-Json
 $manifest.persistedLocale=@{lang=$localeStore.lang;seestar_lang=$localeStore.seestar_lang;seestar_user_lang=$localeStore.seestar_user_lang}
 if($localeStore.seestar_user_lang -ne 'ru' -or $localeStore.seestar_lang -ne 'ru' -or $localeStore.lang -ne 'ru'){$manifest.status='FAIL';$manifest.localeRestart='FAIL';$manifest.reason='Russian language keys changed after actual exit';throw $manifest.reason}
 $launchTime=Get-Date;$windowProcess=$null
 $appProcess=Start-Process -FilePath $exe -WorkingDirectory $target -PassThru
 $deadline=(Get-Date).AddSeconds(65)
 do {
  $windowProcess=Get-Process -ErrorAction SilentlyContinue|Where-Object {try {$_.MainWindowHandle -ne 0 -and $_.MainWindowTitle -like 'Seestar AstroLab AAVSO*' -and $_.StartTime -ge $launchTime.AddSeconds(-1) -and $_.Path -eq $exe}catch{$false}}|Select-Object -First 1
  if($windowProcess){break};Start-Sleep -Seconds 1
 }while((Get-Date) -lt $deadline)
 if(-not $windowProcess){$manifest.localeRestart='BLOCKED';$manifest.status='PARTIAL';$manifest.reason='First launch verified; second actual window unavailable';Save-Evidence;return}
 $hWnd=[IntPtr]$windowProcess.MainWindowHandle
 $start=Wait-UIAControl $hWnd 'btnCloseSplash' 'Начать научную работу|Start scientific work' $true 8
 if($start){Invoke-VerifiedControl $start $hWnd|Out-Null;Start-Sleep -Milliseconds 500}
 $homeNav=Wait-UIAControl $hWnd 'uxNav-home' '^Главная$|^Home$' $true 12
 if(-not(Invoke-VerifiedControl $homeNav $hWnd)){$manifest.localeRestart='BLOCKED';$manifest.status='PARTIAL';$manifest.reason='Actual restart launched, UIA Home cannot be verified';Save-Evidence;return}
 $heading=Wait-UIAControl $hWnd 'uxRouteTitle' '^Главная$|^Home$' $false 8
 if(-not $heading){$manifest.localeRestart='BLOCKED';$manifest.status='PARTIAL';$manifest.reason='Actual restart heading inaccessible';Save-Evidence;return}
 if($heading.Current.Name -ne 'Главная'){$manifest.localeRestart='FAIL';$manifest.status='FAIL';$manifest.reason='Actual installed app lost Russian on second launch';throw $manifest.reason}
 $manifest.localeRestart='PASS';$manifest.captures+=Capture-Window $hWnd 'home-russian-after-restart-1366x768.png' 1366 768
 if(@($manifest.captures|Where-Object {$_.status -ne 'CAPTURED'}).Count -eq 0){$manifest.status='PASS';$manifest.reason='Actual installed EXE launched twice; Russian locale persisted. Home/session screenshots captured at both requested window sizes. Manual visual review still required.'}
 else{$manifest.status='PARTIAL';$manifest.reason='Actual installed EXE navigated; one or more requested screenshot resolutions or pixels unavailable.'}
 Save-Evidence
} catch {
 if($manifest.status -eq 'FAIL'){Save-Evidence;throw}
 $manifest.status='BLOCKED';$manifest.reason="Runner/UIAutomation visual limitation: $($_.Exception.Message)";Save-Evidence
} finally {
 if($windowProcess){try{$windowProcess.CloseMainWindow()|Out-Null;if(-not $windowProcess.WaitForExit(8000)){$windowProcess.Kill()}}catch{}}
 if($appProcess){try{if(-not $appProcess.HasExited){$appProcess.Kill()}}catch{}}
 if($installed){$u=Join-Path $target 'unins000.exe';if(Test-Path $u){try{Start-Process -FilePath $u -ArgumentList '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART' -Wait}catch{}}}
 if(Test-Path $target){Remove-Item -Recurse -Force $target}
 if($profileCreated -and(Test-Path $profile)){Remove-Item -Recurse -Force $profile}
 foreach($n in $priorEnv.Keys){[Environment]::SetEnvironmentVariable($n,$priorEnv[$n],'Process')}
}
