# Local-only Windows source build. No publication, gh CLI, upload, or Git mutation.
param([switch]$SkipBrowserTests, [string]$Python = "python", [string]$InnoSetup = "")
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$Root = $PSScriptRoot
Push-Location $Root
try {
    & $Python -c "import sys,struct; assert sys.platform=='win32' and sys.version_info[:2]==(3,11) and struct.calcsize('P')==8, 'Python 3.11 x64 Windows required'"
    if ($LASTEXITCODE -ne 0) { throw 'Incorrect Python platform/version' }
    & $Python 'Source_and_Build/tools/verify_source_tree.py'
    if ($LASTEXITCODE -ne 0) { throw 'Source manifest does not match; use the delivered unchanged source snapshot' }
    if ($SkipBrowserTests) { throw 'SkipBrowserTests is not accepted; all mandatory tests are required' }
    if (-not (Get-Command node.exe -ErrorAction SilentlyContinue)) { throw 'Node.js is required; install the official Windows LTS release' }
    if (-not $InnoSetup) {
        $InnoSetup = @(${env:ProgramFiles(x86)}, $env:ProgramFiles) | Where-Object { $_ } | ForEach-Object { Join-Path $_ 'Inno Setup 6/ISCC.exe' } | Where-Object { Test-Path $_ -PathType Leaf } | Select-Object -First 1
    }
    if (-not $InnoSetup -or -not (Test-Path $InnoSetup -PathType Leaf)) { throw 'Inno Setup 6 is required; install the official compiler' }
    & $Python -m venv '.venv'
    if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed' }
    $Py = Join-Path $Root '.venv/Scripts/python.exe'
    & $Py -m pip install -r 'Source_and_Build/requirements-build-windows.txt'
    if ($LASTEXITCODE -ne 0) { throw 'Dependency install failed' }
    & $Py -m pip check
    if ($LASTEXITCODE -ne 0) { throw 'Dependency compatibility failed' }
    $env:PYTHONUTF8='1'
    $env:PYTHONUNBUFFERED='1'
    $env:PYTHONFAULTHANDLER='1'
    $env:ASTROLAB_STORAGE_DIR = Join-Path ([System.IO.Path]::GetTempPath()) ('seestar-build-' + [guid]::NewGuid().ToString('N'))
    $env:ASTROLAB_LOG_DIR = Join-Path $env:ASTROLAB_STORAGE_DIR 'logs'
    if ($SkipBrowserTests) { throw 'SkipBrowserTests is not accepted for packaging a Windows installer; run the full suite' }
    $Evidence = Join-Path $env:ASTROLAB_STORAGE_DIR 'qa'
    New-Item -ItemType Directory -Force -Path $Evidence | Out-Null
    $env:ASTROLAB_CATALOG_SCREENSHOT = Join-Path $Evidence 'catalog-status.png'
    $env:ASTROLAB_GUIDANCE_SCREENSHOTS = Join-Path $Evidence 'guidance'
    $env:ASTROLAB_SECONDARY_QA_OUT = Join-Path $Evidence 'secondary'
    $env:ASTROLAB_A9_OBSERVER_QA = Join-Path $Evidence 'observer-feedback'
    $env:ASTROLAB_GUIDE_QA_OUT = Join-Path $Evidence 'a9-guide-qa.json'
    $Node = (Get-Command node.exe -ErrorAction Stop).Source
    function Invoke-Checked {
        param([string]$Executable, [string[]]$Arguments)
        Write-Host ('>> START ' + (Get-Date -Format o) + ' ' + $Executable + ' ' + ($Arguments -join ' '))
        & $Executable @Arguments
        $ExitCode = $LASTEXITCODE
        Write-Host ('>> END ' + (Get-Date -Format o) + ' exit=' + $ExitCode + ' ' + ($Arguments -join ' '))
        if ($ExitCode -ne 0) { throw ('Mandatory regression failed (exit '+$ExitCode+'): '+($Arguments -join ' ')) }
    }
    Invoke-Checked $Py @('-m','playwright','install','chromium')
    # Mandatory original scientific, native and browser regressions (same paths as CI).
    Invoke-Checked $Py @('tests/run_security_dependency_autotest.py')
    Invoke-Checked $Py @('tests/run_converter_edge_cases_autotest.py')
    Invoke-Checked $Py @('tests/run_vsx_schema_autotest.py')
    Invoke-Checked $Py @('tests/run_catalog_provenance_autotest.py')
    Invoke-Checked $Node @('tests/run_seestar_wifi_inline_node.cjs')
    Invoke-Checked $Py @('tests/run_seestar_wifi_native_autotest.py')
    Invoke-Checked $Py @('tests/run_catalog_status_autotest.py')
    Invoke-Checked $Py @('tests/run_active_campaign_schema_autotest.py')
    Invoke-Checked $Py @('tests/run_campaign_cooldown_autotest.py')
    Invoke-Checked $Node @('tests/run_radar_network_cache_node.cjs')
    Invoke-Checked $Py @('tests/run_radar_network_cache_autotest.py')
    Invoke-Checked $Py @('tests/run_historical_weather_autotest.py')
    Invoke-Checked $Py @('tests/run_aid_observer_code_autotest.py')
    Invoke-Checked $Py @('tests/run_aid_upper_limit_autotest.py')
    Invoke-Checked $Node @('tests/run_aavso_upper_limits_frontend_node.cjs')
    Invoke-Checked $Py @('tests/run_aavso_upper_limits_frontend_autotest.py')
    Invoke-Checked $Py @('tests/run_coord_reconciliation_autotest.py')
    Invoke-Checked $Py @('tests/run_desktop_locale_folder_date_autotest.py')
    Invoke-Checked $Py @('tests/run_desktop_user_journeys_autotest.py')
    Invoke-Checked $Py @('tests/run_export_contract_autotest.py')
    Invoke-Checked $Py @('tests/run_exposure_consistency_autotest.py')
    Invoke-Checked $Py @('tests/run_scope_geometry_autotest.py')
    Invoke-Checked $Py @('tests/run_fits_pro_v160_autotest.py')
    Invoke-Checked $Py @('tests/run_light_curve_lab_v140_autotest.py')
    Invoke-Checked $Py @('tests/run_selected_layer_scope_autotest.py')
    Invoke-Checked $Node @('tests/run_csv_site_metadata_node.cjs')
    Invoke-Checked $Py @('tests/run_csv_site_metadata_autotest.py')
    Invoke-Checked $Py @('tests/run_live_radar_v133_autotest.py')
    Invoke-Checked $Py @('tests/run_localization_autotest.py')
    Invoke-Checked $Py @('tests/run_manual_fits_tracking_autotest.py')
    Invoke-Checked $Py @('tests/run_private_test_report_autotest.py')
    Invoke-Checked $Py @('tests/run_private_webobs_preview_autotest.py')
    Invoke-Checked $Py @('tests/run_notification_history_autotest.py')
    Invoke-Checked $Py @('tests/run_conversion_journal_autotest.py')
    Invoke-Checked $Py @('tests/run_fits_graph_link_autotest.py')
    Invoke-Checked $Py @('tests/run_plate_astrometry_autotest.py')
    Invoke-Checked $Py @('tests/run_fits_ui_regressions_autotest.py')
    Invoke-Checked $Py @('tests/run_alpha9_graph_band_autotest.py')
    Invoke-Checked $Py @('tests/run_native_legacy_import_autotest.py')
    Invoke-Checked $Py @('tests/run_fits_empty_preview_autotest.py')
    Invoke-Checked $Py @('tests/run_webobs_autotest.py')
    Invoke-Checked $Py @('tests/run_api_credentials_autotest.py')
    Invoke-Checked $Py @('tests/run_perf_and_e2e_v135_autotest.py')
    Invoke-Checked $Py @('tests/run_public_seestar_fixture_autotest.py')
    Invoke-Checked $Py @('tests/run_science_provenance_autotest.py')
    Invoke-Checked $Py @('tests/run_ui_and_guides_v132_autotest.py')
    Invoke-Checked $Py @('tests/run_update_checker_autotest.py')
    Invoke-Checked $Py @('tests/run_ux_accessibility_autotest.py')
    # Complete integrated UX, independent owner and portable content gates, exact CI flags.
    Invoke-Checked $Py @('tests/run_ux_layer_scope_diagnostic.py')
    Invoke-Checked $Py @('tests/run_ux_site_metadata_diagnostic.py')
    Invoke-Checked $Node @('tests/run_ux_guidance_logic_node.cjs')
    Invoke-Checked $Py @('tests/run_ux_shell_contract_autotest.py')
    Invoke-Checked $Py @('tests/run_ux_guidance_autotest.py')
    Invoke-Checked $Py @('tests/run_a12_owner_onboarding_scroll.py')
    Invoke-Checked $Py @('tests/capture_home_states.py','--source','.','--output',(Join-Path $Evidence 'home'))
    Invoke-Checked $Py @('tests/run_ux_observation_workflow_autotest.py','--download-public-fits','--screenshots',(Join-Path $Evidence 'session'))
    Invoke-Checked $Py @('tests/run_ux_operation_progress_autotest.py','--screenshots',(Join-Path $Evidence 'operation-progress'))
    Invoke-Checked $Py @('tests/run_fits_widget_resize_autotest.py','--screenshots',(Join-Path $Evidence 'fits-widget-resize'))
    Invoke-Checked $Py @('tests/run_magnitude_scale_autotest.py','--screenshots',(Join-Path $Evidence 'magnitude-scale'))
    Invoke-Checked $Py @('tests/run_ux_seestar_wifi_autotest.py','--screenshots',(Join-Path $Evidence 'seestar-wifi'))
    Invoke-Checked $Py @('tests/run_ux_secondary_pages_autotest.py')
    Invoke-Checked $Py @('tests/run_a9_observer_navigation_autotest.py')
    Invoke-Checked $Py @('tests/run_ux_integration_routes_autotest.py')
    Invoke-Checked $Py @('tests/run_ux_visual_inline_autotest.py')
    Invoke-Checked $Py @('tests/run_alpha7_visual_acceptance.py','--output',(Join-Path $Evidence 'acceptance'))
    Invoke-Checked $Py @('tests/run_ux_qa_record.py','--output',(Join-Path $Evidence 'route-ledger'),'--all','--legacy','--integrations')
    Invoke-Checked $Py @('tests/build_control_inventory.py','.',(Join-Path $Evidence 'route-ledger/controls.csv'))
    Invoke-Checked $Py @('tests/merge_ux_qa_ledger.py',(Join-Path $Evidence 'route-ledger/controls.csv'),(Join-Path $Evidence 'route-ledger'),'--runtime',(Join-Path $Evidence 'route-ledger'))
    Invoke-Checked $Py @('tests/ux_content_audit/inventory.py','.','--compare','tests/ux_content_audit/baseline.json','--require-approved-new-locales','--approved-a9-mode-order','--approved-geometry-fixture','tests/ux_content_audit/approved_geometry_inventory.json','--out',(Join-Path $Evidence 'ux-content-inventory.json'))
    Invoke-Checked $Py @('tests/ux_content_audit/runtime_content_audit.py','tests/ux_content_audit/runtime_baseline','.','--frozen-baseline','--require-v-transform-gate','--require-upper-limit-labels','--approved-guide-revision','--out',(Join-Path $Evidence 'ux-content-runtime-report.json'))
    Invoke-Checked $Py @('tests/run_a9_user_feedback_qa.py','--out',(Join-Path $Evidence 'a9-feedback'))
    Invoke-Checked $Py @('tests/run_a9_next_observation_independent.py')
    Invoke-Checked $Py @('tests/run_a9_guide_revision_autotest.py')
    Invoke-Checked $Py @('tests/run_p0_catalog_identity_native.py')
    Invoke-Checked $Py @('tests/run_p0_catalog_identity_browser.py')
    Invoke-Checked $Node @('tests/run_p0_random_radar_node.cjs')
    Invoke-Checked $Py @('tests/run_a10_independent_regression.py','--out',(Join-Path $Evidence 'a10-independent-all.json'))
    Invoke-Checked $Py @('tests/run_a10_independent_regression.py','--group','native','--out',(Join-Path $Evidence 'a10-independent-native.json'))
    Invoke-Checked $Py @('tests/run_auto_ck_selection_autotest.py','--out',(Join-Path $Evidence 'a10-auto-ck.json'))
    Invoke-Checked $Py @('tests/run_a10_ck_engine_independent.py','--engine-dir','Source_and_Build/backend','--out',(Join-Path $Evidence 'a10-ck-engine-independent.json'))
    Invoke-Checked $Py @('tests/run_a10_catalog_selection_autotest.py','--screenshots',(Join-Path $Evidence 'ck-interface'))
    Invoke-Checked $Py @('tests/run_a10_ck_ui_independent.py','--out',(Join-Path $Evidence 'a10-ck-ui-independent.json'))
    Invoke-Checked $Py @('tests/run_a12_pro_review_autotest.py')
    Invoke-Checked $Py @('tests/run_ux_result_review_autotest.py')
    Invoke-Checked $Py @('tests/run_seasonal_ux_autotest.py','--screenshots',(Join-Path $Evidence 'seasonal-ui'))
    Invoke-Checked $Py @('tests/run_pro_two_labels_locale_autotest.py')
    $OriginalTZ = $env:TZ
    try {
        foreach ($Zone in @('Europe/Moscow','America/Los_Angeles','Asia/Tokyo')) {
            $env:TZ = $Zone
            Invoke-Checked $Node @('tests/run_seasonal_clock_autotest.cjs')
        }
    } finally { $env:TZ = $OriginalTZ }
    # Keep every other local autotest, including future additions. Explicit tests above
    # already ran (with mandatory flags where required).
    $AlreadyRun = @('build_control_inventory.py','capture_home_states.py','inventory.py','merge_ux_qa_ledger.py','run_a10_catalog_selection_autotest.py','run_a10_ck_engine_independent.py','run_a10_ck_ui_independent.py','run_a10_independent_regression.py','run_a12_owner_onboarding_scroll.py','run_a12_pro_review_autotest.py','run_a9_guide_revision_autotest.py','run_a9_next_observation_independent.py','run_a9_observer_navigation_autotest.py','run_a9_user_feedback_qa.py','run_aavso_upper_limits_frontend_autotest.py','run_active_campaign_schema_autotest.py','run_aid_observer_code_autotest.py','run_aid_upper_limit_autotest.py','run_alpha7_visual_acceptance.py','run_alpha9_graph_band_autotest.py','run_api_credentials_autotest.py','run_auto_ck_selection_autotest.py','run_campaign_cooldown_autotest.py','run_catalog_provenance_autotest.py','run_catalog_status_autotest.py','run_conversion_journal_autotest.py','run_converter_edge_cases_autotest.py','run_coord_reconciliation_autotest.py','run_csv_site_metadata_autotest.py','run_desktop_locale_folder_date_autotest.py','run_desktop_user_journeys_autotest.py','run_export_contract_autotest.py','run_exposure_consistency_autotest.py','run_fits_empty_preview_autotest.py','run_fits_graph_link_autotest.py','run_fits_pro_v160_autotest.py','run_fits_ui_regressions_autotest.py','run_fits_widget_resize_autotest.py','run_historical_weather_autotest.py','run_light_curve_lab_v140_autotest.py','run_live_radar_v133_autotest.py','run_localization_autotest.py','run_magnitude_scale_autotest.py','run_manual_fits_tracking_autotest.py','run_native_legacy_import_autotest.py','run_notification_history_autotest.py','run_p0_catalog_identity_browser.py','run_p0_catalog_identity_native.py','run_perf_and_e2e_v135_autotest.py','run_plate_astrometry_autotest.py','run_private_test_report_autotest.py','run_private_webobs_preview_autotest.py','run_pro_two_labels_locale_autotest.py','run_public_seestar_fixture_autotest.py','run_radar_network_cache_autotest.py','run_science_provenance_autotest.py','run_scope_geometry_autotest.py','run_seasonal_ux_autotest.py','run_security_dependency_autotest.py','run_seestar_wifi_native_autotest.py','run_selected_layer_scope_autotest.py','run_ui_and_guides_v132_autotest.py','run_update_checker_autotest.py','run_ux_accessibility_autotest.py','run_ux_guidance_autotest.py','run_ux_integration_routes_autotest.py','run_ux_layer_scope_diagnostic.py','run_ux_observation_workflow_autotest.py','run_ux_operation_progress_autotest.py','run_ux_qa_record.py','run_ux_result_review_autotest.py','run_ux_secondary_pages_autotest.py','run_ux_seestar_wifi_autotest.py','run_ux_shell_contract_autotest.py','run_ux_site_metadata_diagnostic.py','run_ux_visual_inline_autotest.py','run_vsx_schema_autotest.py','run_webobs_autotest.py','runtime_content_audit.py')
    Get-ChildItem 'tests/run_*_autotest.py' | Where-Object { $_.Name -notin $AlreadyRun } | Sort-Object Name | ForEach-Object {
        Invoke-Checked $Py @($_.FullName)
    }
    Write-Host "All pre-package tests passed. Evidence: $Evidence"
    & $Py 'Source_and_Build/tools/verify_source_tree.py'
    if ($LASTEXITCODE -ne 0) { throw 'Tests modified source or packaged state' }
    Push-Location (Join-Path $Root 'Source_and_Build')
    try {
        # Add backend and UI once; include dynamic imports, not private storage or legacy Electron.
        $PyArgs=@('--noconfirm','--clean','--onefile','--console','--noupx','--name','Seestar AstroLab','--version-file','version_info.txt','--collect-all','webview','--collect-all','pythonnet','--collect-all','clr_loader','--collect-all','certifi','--hidden-import','webview.platforms.edgechromium','--hidden-import','numpy','--hidden-import','PIL.Image','--hidden-import','backend.fits_photometry_engine','--hidden-import','fits_photometry_engine','--paths','backend','--add-data','pwa_mobile_and_electron;pwa_mobile_and_electron','--add-data','backend;backend','--add-data','assets;assets','--icon','assets/Seestar_AstroLab.ico','desktop_launcher.py')
        & $Py -m PyInstaller @PyArgs
        $packageExit=$LASTEXITCODE

        if ($packageExit -ne 0 -or -not (Test-Path 'dist/Seestar AstroLab.exe')) { throw 'Application packaging failed' }
        $archiveCheckArgs=@('tools/verify_private_test_archive.py','dist/Seestar AstroLab.exe')
        & $Py @archiveCheckArgs
        if ($LASTEXITCODE -ne 0) { throw 'Release forbidden: actual executable contains a private test capability or archive could not be verified' }
        if (-not $InnoSetup) { $InnoSetup=Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6/ISCC.exe' }
        if (-not (Test-Path $InnoSetup)) { throw 'Inno Setup 6 is required; install from its official source' }
        & $InnoSetup 'Seestar_AstroLab_Installer.iss'
        if ($LASTEXITCODE -ne 0) { throw 'Installer build failed' }
        $ExpectedInstaller = 'dist_installer/Seestar_AstroLab_Setup_v1.6.2.exe'
        if (-not (Test-Path $ExpectedInstaller -PathType Leaf)) { throw 'Expected installer is absent' }
        $Setup=Get-Item $ExpectedInstaller
        $Hash=(Get-FileHash $Setup.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        "$Hash  $($Setup.Name)" | Set-Content 'dist_installer/SHA256SUMS.txt' -Encoding ascii
        & $Py -m pip freeze | Set-Content 'dist_installer/BUILD_DEPENDENCIES.txt' -Encoding ascii
        Copy-Item (Join-Path $Root 'SOURCE_MANIFEST.sha256.json') 'dist_installer/SOURCE_MANIFEST.sha256.json' -Force
        Write-Output "Built unsigned local installer: $($Setup.FullName); SHA256 $Hash. Run clean-VM installation smoke checks before distribution."
    } finally { Pop-Location }
} finally { Pop-Location }
