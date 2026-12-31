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
$manifest=[ordered]@{status='BLOCKED';reason='not run';installerSha256=(Get-FileHash $installerPath -Algorithm SHA256).Hash.ToLowerInvariant();exeSha256='';windowTitle='';captures=@();routes=@();localeRestart='NOT RUN';hotfixJourney=[ordered]@{status='NOT RUN';reason='Native source journey not attempted';steps=@();pickers=@();blankExport='NOT VERIFIED';observerCodePreserved='NOT VERIFIED'};requestedResolutions=@('1920x1080','1366x768');source='actual installed EXE/Windows WebView2';network='isolated local proxy';}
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
# Hotfix acceptance uses the same installed EXE and real Windows picker. No
# debug bridge, test hooks or fixture edit in the application. UIA absence is
# BLOCKED, never PASS. Only an observed behavior can become FAIL.
function Find-HotfixControl([IntPtr]$hWnd,[string]$id,[string]$pattern,[bool]$allowDisabled=$false) {
 $root=[System.Windows.Automation.AutomationElement]::FromHandle($hWnd)
 if($null -eq $root){return $null}
 $fallback=$null
 $nodes=$root.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
 for($i=0;$i -lt $nodes.Count;$i++){
  $node=$nodes.Item($i);$c=$node.Current
  if($c.IsOffscreen -or (-not $allowDisabled -and -not $c.IsEnabled)){continue}
  if($id -and $c.AutomationId -eq $id){return $node}
  if($pattern -and $c.Name -match $pattern -and $null -eq $fallback){
   $type=$c.ControlType
   if($type -eq [System.Windows.Automation.ControlType]::Button -or $type -eq [System.Windows.Automation.ControlType]::TabItem -or $type -eq [System.Windows.Automation.ControlType]::Header -or $type -eq [System.Windows.Automation.ControlType]::Text){$fallback=$node}
  }
 }
 return $fallback
}
function Wait-HotfixControl([IntPtr]$hWnd,[string]$id,[string]$pattern,[bool]$allowDisabled=$false,[int]$seconds=10) {
 $deadline=(Get-Date).AddSeconds($seconds)
 do {try{$node=Find-HotfixControl $hWnd $id $pattern $allowDisabled;if($null -ne $node){return $node}}catch{};Start-Sleep -Milliseconds 250}while((Get-Date) -lt $deadline)
 return $null
}
function Invoke-HotfixControl($node,[IntPtr]$hWnd) {
 if($null -eq $node -or -not $node.Current.IsEnabled -or $node.Current.IsOffscreen){return $false}
 # The old smoke uses actual mouse clicks; for picker testing also verify that
 # the foreground and hit-test belong to the intended window, not the runner UI.
 [AstroLabVisualInterop]::SetForegroundWindow($hWnd)|Out-Null
 Start-Sleep -Milliseconds 150
 if([AstroLabVisualInterop]::GetForegroundWindow() -ne $hWnd){return $false}
 $rect=$node.Current.BoundingRectangle
 if($rect.Width -le 0 -or $rect.Height -le 0){return $false}
 $point=[AstroLabVisualInterop+POINT]::new();$point.X=[int]($rect.X+$rect.Width/2);$point.Y=[int]($rect.Y+$rect.Height/2)
 if([AstroLabVisualInterop]::GetAncestor([AstroLabVisualInterop]::WindowFromPoint($point),2) -ne $hWnd){return $false}
 return (Invoke-VerifiedControl $node $hWnd)
}
function Wait-HotfixDialog([IntPtr]$owner,[int]$seconds=15) {
 $deadline=(Get-Date).AddSeconds($seconds)
 do {
  $dialogs=@([AstroLabVisualInterop]::OwnedCommonDialogs($owner))
  if($dialogs.Count -eq 1){return [IntPtr]$dialogs[0]}
  if($dialogs.Count -gt 1){return [IntPtr](-1)}
  Start-Sleep -Milliseconds 200
 }while((Get-Date) -lt $deadline)
 return [IntPtr]::Zero
}
function Fail-Hotfix([string]$why) {
 $manifest.hotfixJourney.status='FAIL';$manifest.hotfixJourney.reason=$why
 $manifest.status='FAIL';$manifest.reason=$why;throw $why
}
function Block-Hotfix([string]$why) {
 $manifest.hotfixJourney.status='BLOCKED';$manifest.hotfixJourney.reason=$why
}
function Check-HotfixWindow([IntPtr]$hWnd) {
 if(-not [AstroLabVisualInterop]::IsWindow($hWnd)){Fail-Hotfix 'Installed app window disappeared during source selection.'}
 if([AstroLabVisualInterop]::IsHungAppWindow($hWnd)){Fail-Hotfix 'Installed app window became unresponsive after source selection.'}
}
function Check-HotfixStep([IntPtr]$hWnd,[int]$step) {
 $tabLabels=@('Цель','Исходные файлы','Проверка качества','Кривые блеска','Экспорт')
 $headLabels=@('Выберите цель','Выберите исходные файлы','Проверьте качество данных','Изучите кривые блеска','Проверьте и подготовьте экспорт')
 $idx=$step-1
 $node=Wait-HotfixControl $hWnd "uxStep-$idx" ("^\s*$step\s*"+[regex]::Escape($tabLabels[$idx])+"\s*$") $false 8
 if(-not (Invoke-HotfixControl $node $hWnd)){Block-Hotfix "Cannot verify actual Step $step mouse click through WebView2 UIA.";return $false}
 # The heading's ID does not change between steps; require its actual name,
 # not merely existence of that ID. A wrong positive heading is evidence.
 $deadline=(Get-Date).AddSeconds(8);$seen='';$matched=$false
 do {
  try {$n=Find-HotfixControl $hWnd 'uxSessionStageHeading' ('^'+[regex]::Escape($headLabels[$idx])+'$') $true;if($n){$seen=$n.Current.Name;if($seen -eq $headLabels[$idx]){$matched=$true;break}}}catch{}
  Start-Sleep -Milliseconds 200
 }while((Get-Date) -lt $deadline)
 Check-HotfixWindow $hWnd
 if(-not $matched){
  if($seen -in $headLabels){Fail-Hotfix "Actual Step $step click left wrong stage '$seen'."}
  Block-Hotfix "Actual Step $step heading unavailable through UIA.";return $false
 }
 $manifest.hotfixJourney.steps+=@{step=$step;heading=$seen}
 if($step -eq 5){
  # Blank session: prove export remains blocked if control is visible via UIA.
  # Never invoke export. An inaccessible control is explicitly NOT VERIFIED.
  $export=Wait-HotfixControl $hWnd 'btnConvert' 'Сконвертировать данные для загрузки на AAVSO' $true 2
  $fitsExport=Find-HotfixControl $hWnd 'btnProDirectConvertAavso' '' $true
  if(($export -and $export.Current.IsEnabled) -or ($fitsExport -and $fitsExport.Current.IsEnabled)){Fail-Hotfix 'Scientific export control was enabled in an untouched blank session.'}
  $manifest.hotfixJourney.blankExport=if($export -or $fitsExport){'VISIBLE_DISABLED'}else{'NOT_VERIFIED_CONTROL_NOT_EXPOSED'}
 }
 return $true
}
function Close-HotfixDialog([IntPtr]$dialog,[string]$method,$evidence=$null) {
 if(-not [AstroLabVisualInterop]::IsWindow($dialog)){
  if($method -eq 'X' -and $null -ne $evidence){$evidence.captionClose=[ordered]@{clicked=$false;inputEvents=0;reason='Owned dialog HWND no longer exists'}}
  return $false
 }
 [AstroLabVisualInterop]::SetForegroundWindow($dialog)|Out-Null
 Start-Sleep -Milliseconds 150
 if([AstroLabVisualInterop]::GetForegroundWindow() -ne $dialog){
  if($method -eq 'X' -and $null -ne $evidence){$evidence.captionClose=[ordered]@{clicked=$false;inputEvents=0;reason='Could not establish owned dialog as foreground'}}
  return $false
 }
 switch($method){
  'Cancel' {
   # Prefer the visible, enabled native IDCANCEL control; fallback to native
   # UIA Cancel name. Only an actual mouse click counts.
   $hCancel=[AstroLabVisualInterop]::GetDlgItem($dialog,2)
   $cancel=$null
   if($hCancel -ne [IntPtr]::Zero){try{$cancel=[System.Windows.Automation.AutomationElement]::FromHandle($hCancel)}catch{}}
   if(-not $cancel){$cancel=Wait-HotfixControl $dialog '2' '^Cancel$|^Отмена$' $false 3}
   return (Invoke-HotfixControl $cancel $dialog)
  }
  'Esc' {
   # Foreground was confirmed above; issue real press and release of Escape.
   [AstroLabVisualInterop]::keybd_event(0x1B,0,0,[UIntPtr]::Zero)
   [AstroLabVisualInterop]::keybd_event(0x1B,0,2,[UIntPtr]::Zero)
   return $true
  }
  'X' {
   # The common dialog's nonclient X need not be exposed as a UIA descendant.
   # Prove an actual native HTCLOSE point and submit real mouse down/up there.
   $native=[AstroLabVisualInterop]::ClickNativeCaptionClose($dialog)
   if($null -ne $evidence){$evidence.captionClose=[ordered]@{clicked=$native.clicked;reason=$native.reason;state=$native.state;systemMenuState=$native.menuState;pointSource=$native.pointSource;x=$native.x;y=$native.y;hitCode=$native.hitCode;inputEvents=$native.inputEvents;pointerBytes=$native.pointerBytes;inputBytes=$native.inputBytes;mouseBytes=$native.mouseBytes;mouseOffset=$native.mouseOffset}}
   return $native.clicked
  }
 }
 return $false
}
function Test-HotfixJourney([IntPtr]$hWnd) {
 $manifest.hotfixJourney.status='BLOCKED';$manifest.hotfixJourney.reason='Not all native routes were observed.'
 # Exercise exact requested arbitrary order before selecting a mode or file.
 foreach($step in @(3,5,1,4,2)){if(-not (Check-HotfixStep $hWnd $step)){return}}
 foreach($source in @('FITS','CSV')){
  if(-not (Check-HotfixStep $hWnd 1)){return}
  $modeId=if($source -eq 'FITS'){'btnModeProFits'}else{'btnModeExportAavso'}
  $modePattern=if($source -eq 'FITS'){'PRO\s*:\s*FITS-фотометрия'}else{'CSV-фотометрия'}
  $mode=Wait-HotfixControl $hWnd $modeId $modePattern $false 8
  if(-not (Invoke-HotfixControl $mode $hWnd)){Block-Hotfix "Cannot verify actual $source mode mouse click.";return}
  if(-not (Check-HotfixStep $hWnd 2)){return}
  $pickerId=if($source -eq 'FITS'){'btnProSelectFitsFolder'}else{'btnSelectPerFrameFolder'}
  $pickerPattern=if($source -eq 'FITS'){'Выбрать папку с FITS'}else{'Папка покадровых CSV'}
  $oppositeId=if($source -eq 'FITS'){'btnSelectPerFrameFolder'}else{'btnProSelectFitsFolder'}
  $oppositePattern=if($source -eq 'FITS'){'Папка покадровых CSV'}else{'Выбрать папку с FITS'}
  $picker=Wait-HotfixControl $hWnd $pickerId $pickerPattern $false 10
  if($null -eq $picker){Block-Hotfix "The expected $source Step 2 picker is not accessible through UIA.";return}
  if((Find-HotfixControl $hWnd $oppositeId $oppositePattern $true) -or (Find-HotfixControl $hWnd 'uxSessionChooseFitsFolder' 'Выбрать папку FITS' $true)){
   Fail-Hotfix "An incompatible or duplicate source chooser was visible in actual $source Step 2."
  }
  # Last Cancel is a fresh modal opening after X, not just checking button state.
  $attempt=0
  foreach($method in @('Cancel','Esc','X','Cancel')){
   $attempt++
   $picker=Wait-HotfixControl $hWnd $pickerId $pickerPattern $false 10
   if(-not (Invoke-HotfixControl $picker $hWnd)){Block-Hotfix "Cannot verify $source picker click $attempt.";return}
   $dialog=Wait-HotfixDialog $hWnd 15
   Check-HotfixWindow $hWnd
   if($dialog -eq [IntPtr](-1)){Fail-Hotfix "Multiple simultaneously visible owned Windows common dialogs for $source."}
   if($dialog -eq [IntPtr]::Zero){Block-Hotfix "No uniquely owned native Windows common dialog was observed for $source click $attempt.";return}
   $row=[ordered]@{source=$source;attempt=$attempt;dismissal=$method;ownedNativeDialog=$true;closed=$false;pickerEnabledAfter=$false;reopened=($attempt -gt 1);status='NOT_VERIFIED'}
   $manifest.hotfixJourney.pickers+=$row
   $dismissedThroughRequestedMethod=Close-HotfixDialog $dialog $method $row
   if(-not $dismissedThroughRequestedMethod){
    $row.status='BLOCKED';$row.reason="Actual $method input could not be verified."
    # If and only if a verified owned modal still exists, clean it up with
    # Escape. Record cleanup separately and continue the other independent
    # source/method attempts if it recovers; cleanup cannot count as X PASS.
    if(-not [AstroLabVisualInterop]::IsWindowVisible($dialog)){
     Block-Hotfix "Actual $method input and dialog dismissal could not be correlated for $source.";return
    }
    if(-not (Close-HotfixDialog $dialog 'Esc')){Block-Hotfix "$source $method input and owned-dialog cleanup were not verified.";return}
    $row.cleanup='ESC_FOR_CLEANUP_ONLY_NOT_REQUESTED_METHOD'
   }
   $deadline=(Get-Date).AddSeconds(15)
   do {if(-not [AstroLabVisualInterop]::IsWindowVisible($dialog)){break};Start-Sleep -Milliseconds 200}while((Get-Date) -lt $deadline)
   if([AstroLabVisualInterop]::IsWindowVisible($dialog)){
    if(-not $dismissedThroughRequestedMethod){Fail-Hotfix "Owned $source dialog remained visible after actual Escape cleanup; $method was not submitted."}
    Fail-Hotfix "Owned $source native dialog remained visible after actual $method dismissal."
   }
   if($dismissedThroughRequestedMethod){$row.closed=$true}else{$row.cleanupClosed=$true}
   $deadline=(Get-Date).AddSeconds(15)
   do {if([AstroLabVisualInterop]::IsWindowEnabled($hWnd)){break};Start-Sleep -Milliseconds 200}while((Get-Date) -lt $deadline)
   Check-HotfixWindow $hWnd
   if(-not [AstroLabVisualInterop]::IsWindowEnabled($hWnd)){Fail-Hotfix "Main app remained disabled after owned $source dialog closed."}
   $again=Wait-HotfixControl $hWnd $pickerId $pickerPattern $false 12
   if($null -eq $again){
    $disabled=Find-HotfixControl $hWnd $pickerId $pickerPattern $true
    if($disabled -and -not $disabled.Current.IsEnabled){Fail-Hotfix "Visible $source picker stayed disabled after $method and native dialog closed."}
    Block-Hotfix "$source picker not exposed through UIA after $method; re-enabled state unverified.";return
   }
   if($dismissedThroughRequestedMethod){$row.pickerEnabledAfter=$true;$row.status='PASS'}else{$row.cleanupPickerEnabled=$true}
  }
 }
 $blocked=@($manifest.hotfixJourney.pickers|Where-Object {$_.status -ne 'PASS'})
 if($manifest.hotfixJourney.pickers.Count -ne 8 -or $blocked.Count -ne 0){Block-Hotfix 'Some requested dismissal methods were not verified; see per-attempt input and cleanup evidence. Other independent attempts continued only after observed cleanup.';return}
 $manifest.hotfixJourney.status='PASS';$manifest.hotfixJourney.reason='Observed five arbitrary stage transitions and eight owned real Windows folder-dialog openings/dismissals; picker visibly re-enabled after each, no incompatible visible source picker.'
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
using System.Collections.Generic;
using System.Text;
public static class AstroLabVisualInterop {
 [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left,Top,Right,Bottom; }
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
 [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int cmd);
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr after,int x,int y,int cx,int cy,uint flags);
 [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
 [DllImport("user32.dll")] public static extern void mouse_event(uint flags,uint dx,uint dy,uint data,UIntPtr info);
 [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X,Y; }
 [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] public static extern IntPtr WindowFromPoint(POINT p);
 [DllImport("user32.dll")] public static extern IntPtr GetAncestor(IntPtr h,uint flags);
 [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
 [DllImport("user32.dll")] public static extern bool IsWindowEnabled(IntPtr h);
 [DllImport("user32.dll")] public static extern bool IsHungAppWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern IntPtr GetDlgItem(IntPtr h,int id);
 [DllImport("user32.dll")] public static extern void keybd_event(byte key,byte scan,uint flags,UIntPtr extra);
 // Standard nonclient title-bar close, not the UIA tree of the dialog client.
 // Microsoft Win32: TITLEBARINFO[EX] index 5 is Close; WM_NCHITTEST=0x0084,
 // HTCLOSE=20. Real mouse input is submitted only after verified native hit.
 [StructLayout(LayoutKind.Sequential)] private struct TITLEBARINFO {
  public uint cbSize; public RECT rcTitleBar;
  [MarshalAs(UnmanagedType.ByValArray,SizeConst=6)] public uint[] rgstate;
 }
 [StructLayout(LayoutKind.Sequential)] private struct TITLEBARINFOEX {
  public uint cbSize; public RECT rcTitleBar;
  [MarshalAs(UnmanagedType.ByValArray,SizeConst=6)] public uint[] rgstate;
  [MarshalAs(UnmanagedType.ByValArray,SizeConst=6)] public RECT[] rgrect;
 }
 [StructLayout(LayoutKind.Sequential)] private struct MOUSEINPUT {
  public int dx,dy; public uint mouseData,dwFlags,time; public UIntPtr dwExtraInfo;
 }
 [StructLayout(LayoutKind.Sequential)] private struct INPUT {
  public uint type; public MOUSEINPUT mi;
 }
 [DllImport("user32.dll")] private static extern bool GetTitleBarInfo(IntPtr hwnd,ref TITLEBARINFO info);
 [DllImport("user32.dll",EntryPoint="SendMessageTimeoutW")] private static extern IntPtr GetTitleBarInfoExTimeout(IntPtr hwnd,uint msg,UIntPtr wp,[In,Out] ref TITLEBARINFOEX lp,uint flags,uint timeout,out UIntPtr result);
 [DllImport("user32.dll",EntryPoint="SendMessageTimeoutW")] private static extern IntPtr HitTestTimeout(IntPtr hwnd,uint msg,UIntPtr wp,IntPtr lp,uint flags,uint timeout,out UIntPtr result);
 [DllImport("user32.dll")] private static extern IntPtr GetSystemMenu(IntPtr hwnd,bool revert);
 [DllImport("user32.dll")] private static extern uint GetMenuState(IntPtr menu,uint command,uint flags);
 [DllImport("user32.dll")] private static extern bool GetCursorPos(out POINT point);
 [DllImport("user32.dll",SetLastError=true)] private static extern uint SendInput(uint count,[In] INPUT[] input,int size);
 public sealed class CaptionCloseEvidence {
  public bool clicked; public string reason="Not probed",pointSource="";
  public uint state=UInt32.MaxValue,menuState=UInt32.MaxValue,inputEvents;
  public int x,y,hitCode=-1,pointerBytes=IntPtr.Size,inputBytes,mouseBytes,mouseOffset;
 }
 private static bool Inside(RECT r,int x,int y) { return x>=r.Left && x<r.Right && y>=r.Top && y<r.Bottom; }
 private static int NativeHitTest(IntPtr hwnd,int x,int y) {
  if(x<Int16.MinValue || x>Int16.MaxValue || y<Int16.MinValue || y>Int16.MaxValue) return -1;
  int packed=unchecked((int)((uint)(ushort)x | ((uint)(ushort)y<<16)));
  UIntPtr value;
  if(HitTestTimeout(hwnd,0x0084,UIntPtr.Zero,new IntPtr(packed),2,300,out value)==IntPtr.Zero) return -1;
  return unchecked((int)value.ToUInt64());
 }
 private static bool ConfirmXPoint(IntPtr dialog,RECT win,int x,int y,CaptionCloseEvidence e,string source) {
  if(!Inside(win,x,y)) return false;
  var p=new POINT{X=x,Y=y};
  if(GetAncestor(WindowFromPoint(p),2)!=dialog) return false;
  int hit=NativeHitTest(dialog,x,y);
  if(hit!=20) return false;
  e.x=x;e.y=y;e.hitCode=hit;e.pointSource=source;return true;
 }
 private static INPUT Mouse(uint flags) { return new INPUT{type=0,mi=new MOUSEINPUT{dwFlags=flags}}; }
 // INPUT is a DWORD plus an aligned union; MOUSEINPUT is its largest member.
 // Win32 x86: INPUT/MOUSEINPUT/union offset = 28/24/4. Win64 x64: 40/32/8.
 // Refuse to inject if interop layout differs from the native ABI.
 public static int[] NativeLayoutSizes() {
  return new[]{IntPtr.Size,Marshal.SizeOf(typeof(INPUT)),Marshal.SizeOf(typeof(MOUSEINPUT)),Marshal.OffsetOf(typeof(INPUT),"mi").ToInt32(),Marshal.SizeOf(typeof(TITLEBARINFO)),Marshal.SizeOf(typeof(TITLEBARINFOEX))};
 }
 public static CaptionCloseEvidence ClickNativeCaptionClose(IntPtr dialog) {
  var e=new CaptionCloseEvidence();int[] sizes=NativeLayoutSizes();
  e.inputBytes=sizes[1];e.mouseBytes=sizes[2];e.mouseOffset=sizes[3];
  if((sizes[0]==8 && (sizes[1]!=40||sizes[2]!=32||sizes[3]!=8))||(sizes[0]==4 && (sizes[1]!=28||sizes[2]!=24||sizes[3]!=4))||(sizes[0]!=4&&sizes[0]!=8)||sizes[4]!=44||sizes[5]!=140){e.reason="Native Win32 structure layout mismatch";return e;}
  if(!IsWindow(dialog)||!IsWindowVisible(dialog)||!IsWindowEnabled(dialog)||GetForegroundWindow()!=dialog){e.reason="Dialog not visible, enabled and foreground";return e;}
  RECT win;if(!GetWindowRect(dialog,out win)){e.reason="Dialog rectangle unavailable";return e;}
  var info=new TITLEBARINFO{rgstate=new uint[6]};info.cbSize=(uint)Marshal.SizeOf(typeof(TITLEBARINFO));
  bool plain=GetTitleBarInfo(dialog,ref info);
  var ex=new TITLEBARINFOEX{rgstate=new uint[6],rgrect=new RECT[6]};ex.cbSize=(uint)Marshal.SizeOf(typeof(TITLEBARINFOEX));
  UIntPtr unused;bool extended=GetTitleBarInfoExTimeout(dialog,0x033F,UIntPtr.Zero,ref ex,2,500,out unused)!=IntPtr.Zero;
  // Treat an empty returned rectangle as unavailable data, not a proof of an X.
  bool exRect=extended && ex.rgrect[5].Right>ex.rgrect[5].Left && ex.rgrect[5].Bottom>ex.rgrect[5].Top;
  if(plain)e.state=info.rgstate[5];else if(extended)e.state=ex.rgstate[5];
  // STATE_SYSTEM_UNAVAILABLE, INVISIBLE and OFFSCREEN. A disabled/missing X
  // remains unverified, and must not be silently replaced by another dismissal.
  if(e.state!=UInt32.MaxValue && (e.state&0x18001)!=0){e.reason="Native Close state is unavailable/invisible/offscreen";return e;}
  var menu=GetSystemMenu(dialog,false);
  if(menu!=IntPtr.Zero){e.menuState=GetMenuState(menu,0xF060,0);if(e.menuState!=UInt32.MaxValue && (e.menuState&3)!=0){e.reason="SC_CLOSE system menu command is disabled";return e;}}
  bool found=false;
  if(exRect){RECT r=ex.rgrect[5];found=ConfirmXPoint(dialog,win,r.Left+(r.Right-r.Left)/2,r.Top+(r.Bottom-r.Top)/2,e,"TITLEBARINFOEX_CLOSE_RECT");}
  // Some native providers omit the extended rect. Search only the actual
  // title bar for HTCLOSE (right side first, then RTL/other layouts). The
  // point itself is proven by native hit-testing, never guessed/clicked blind.
  RECT title=plain?info.rcTitleBar:ex.rcTitleBar;
  if(!found && (plain||extended) && title.Right>title.Left && title.Bottom>title.Top){
   int l=Math.Max(title.Left,win.Left),r=Math.Min(title.Right,win.Right),t=Math.Max(title.Top,win.Top),b=Math.Min(title.Bottom,win.Bottom);
   int[] ys={t+(b-t)/2,t+(b-t)/4,t+3*(b-t)/4};
   var budget=System.Diagnostics.Stopwatch.StartNew();
   foreach(int y in ys){for(int x=r-3;x>=l && !found && budget.ElapsedMilliseconds<4000;x-=5){found=ConfirmXPoint(dialog,win,x,y,e,"TITLEBAR_NATIVE_SCAN");}if(found||budget.ElapsedMilliseconds>=4000)break;}
  }
  if(!found){e.reason="No same-dialog native HTCLOSE point could be verified";return e;}
  if(!SetCursorPos(e.x,e.y)){e.reason="SetCursorPos failed";return e;}
  POINT actual;
  if(!GetCursorPos(out actual)||actual.X!=e.x||actual.Y!=e.y||GetForegroundWindow()!=dialog||!IsWindowEnabled(dialog)||GetAncestor(WindowFromPoint(actual),2)!=dialog||NativeHitTest(dialog,e.x,e.y)!=20){e.reason="Foreground/cursor/native hit changed before X input";return e;}
  // Count input events accepted by Windows. No WM_CLOSE/SC_CLOSE message,
  // UIA Invoke, Escape or Cancel is used to impersonate clicking the X.
  e.inputEvents=SendInput(2,new[]{Mouse(2),Mouse(4)},Marshal.SizeOf(typeof(INPUT)));
  if(e.inputEvents!=2){if(e.inputEvents==1)SendInput(1,new[]{Mouse(4)},Marshal.SizeOf(typeof(INPUT)));e.reason="Windows did not accept both X mouse events";return e;}
  e.clicked=true;e.reason="Real mouse down/up submitted on verified HTCLOSE";return e;
 }

 [DllImport("user32.dll")] private static extern IntPtr GetWindow(IntPtr h,uint cmd);
 [DllImport("user32.dll")] private static extern uint GetWindowThreadProcessId(IntPtr h,out uint id);
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] private static extern int GetClassName(IntPtr h,StringBuilder name,int max);
 private delegate bool EnumProc(IntPtr h,IntPtr data);
 [DllImport("user32.dll")] private static extern bool EnumWindows(EnumProc fn,IntPtr data);
 public static IntPtr[] OwnedCommonDialogs(IntPtr owner) {
  var result = new List<IntPtr>(); uint expectedPid; GetWindowThreadProcessId(owner,out expectedPid);
  EnumWindows(delegate(IntPtr h,IntPtr ignore) {
   if(h==owner || !IsWindowVisible(h)) return true;
   uint pid; GetWindowThreadProcessId(h,out pid); if(pid!=expectedPid || pid==0) return true;
   var cls = new StringBuilder(128); GetClassName(h,cls,cls.Capacity); if(cls.ToString()!="#32770") return true;
   IntPtr p=GetWindow(h,4); for(int i=0; i<16 && p!=IntPtr.Zero; i++,p=GetWindow(p,4)) {
    if(p==owner) { result.Add(h); break; }
   } return true;
  },IntPtr.Zero);
  return result.ToArray();
 }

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
 if($manifest.windowTitle -notmatch '\(v1\.6\.2\)$'){$manifest.status='FAIL';$manifest.reason='Installed application title does not report v1.6.2';throw $manifest.reason}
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
 # Native hotfix paths run in the real installed app, before restart. A runner/UIA
 # limitation remains separately reported; do not suppress a functional failure.
 Test-HotfixJourney $hWnd
 Write-Host ('WINDOWS_HOTFIX_JOURNEY_STATUS '+$manifest.hotfixJourney.status+': '+$manifest.hotfixJourney.reason)
 # If UIA was blocked while a native dialog remained open, dismiss only confirmed
 # owned dialogs before attempting the original restart coverage.
 foreach($dlg in [AstroLabVisualInterop]::OwnedCommonDialogs($hWnd)){Close-HotfixDialog $dlg 'Esc'|Out-Null}
 # Second native launch without changing or reseeding the persisted profile.
 $windowProcess.CloseMainWindow()|Out-Null
 if(-not $windowProcess.WaitForExit(10000)){$manifest.reason='Actual window could not close normally for restart verification';$manifest.localeRestart='BLOCKED';Save-Evidence;return}
 if($appProcess -and -not $appProcess.HasExited){if(-not $appProcess.WaitForExit(10000)){$manifest.reason='First executable still running';$manifest.localeRestart='BLOCKED';Save-Evidence;return}}
 $profileFile=Join-Path $profile 'user_persistent_store.json'
 if(-not(Test-Path $profileFile -PathType Leaf)){$manifest.status='FAIL';$manifest.reason='Native profile missing after normal exit';throw $manifest.reason}
 $localeStore=Get-Content $profileFile -Raw|ConvertFrom-Json
 $manifest.persistedLocale=@{lang=$localeStore.lang;seestar_lang=$localeStore.seestar_lang;seestar_user_lang=$localeStore.seestar_user_lang}
 if($localeStore.obscode -ne 'QA'){$manifest.hotfixJourney.observerCodePreserved='FAIL';Fail-Hotfix 'Seeded QA observer code was not preserved after dialog cancellation and navigation.'}
 $manifest.hotfixJourney.observerCodePreserved='PASS'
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
 if($manifest.hotfixJourney.status -eq 'PASS' -and @($manifest.captures|Where-Object {$_.status -ne 'CAPTURED'}).Count -eq 0){$manifest.status='PASS';$manifest.reason='Actual installed EXE launched twice; Russian locale persisted. Home/session screenshots captured at both requested window sizes. Manual visual review still required.'}
 else{$manifest.status='PARTIAL';$manifest.reason='Actual installed EXE navigated; one or more requested visual or native hotfix checks were unavailable.'}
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
