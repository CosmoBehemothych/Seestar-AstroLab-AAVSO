#!/usr/bin/env python3
"""Join runtime evidence with explicit assertions, not source references.
Inputs: controls inventory CSV, optional observed_actions.json/ suite_results.json.
Only a successful observed real action in its passing assertion suite can become PASS.
Others retain FAIL / BLOCKED / NOT TESTED and reason, never infer from presence.
"""
import argparse,csv,json,pathlib
# Curated controls with expected observable outcome (same script must actually pass).
GROUPS={
 'run_ux_modal_boundaries_autotest.py':[
  ('actual splash language sync, original donation modal alternate close and exact isolated link destinations',['splashLangSelect','btnOpenAavsoDonateSplash','btnCloseAavsoDonateModal','btnAavsoDonatePrimaryCta','btnVisitAavsoPortalLink','linkBoostyDirect','btnDonateGoBoosty']),
  ('actual settings gear state, API help alternate close, masked token real entry/save/cancel/clear',['btnSettingsGear','btnCloseApiKeyGuideModal','settingsAavsoAidToken','btnAidTokenSave','btnAidTokenClear']),
  ('mock network diagnostic and actual Stop unlock actions; native storage-folder call exactly once',['btnDiagnose','btnStop','btnOpenStorageFolderTop']),
  ('actual alternate guide and observation tracker closes',['btnCloseGraphGuide','btnCloseObsTracker']),
 ],
 'run_ux_conditional_decisions_autotest.py':[
  ('real empty-state CSV chooser, critical mismatch returns to source fields while still export-blocked',['btnEmptyStateSelectCsv','btnCritModalOpenInputs']),
  ('actual outlier Keep/Remove choices change opt-in checkbox; reset and help X; summary never exportable',['btnOutlierKeepAll','btnOutlierRemoveExport','chkExportClipOutliers3Sigma','btnCloseExport3SigmaHelp']),
  ('real historical-record register chooser, duplicate record remains one and checkbox filters exact point count',['btnRegisterOldCsvAsSent','chkAutoRemoveConvertedDuplicates']),
 ],
 'run_ux_selected_layer_scope_autotest.py':[
  ('actual layer selection determines measured and audited scope 30/10/20/0; limits not detections, stale scope cleared',['chkAavsoWidgetOthers','chkAavsoWidgetUser','chkLayerCurrentSession','chkLayerLocalHistory']),
  ('actual analysis, filter, phase and AID refresh; incompatible bands/type/time standards never produce mixed statistics; hidden period cannot fold',['fpBandFilterSelect','btnRunLightCurveAnalysis','btnFpTogglePhaseMode','btnReloadAavsoCurve','btnLabCtaPillUserChart']),
 ],
 'run_ux_quality_dialog_actions_autotest.py':[
  ('real guard warning close, details and confirmation sync/revoke; no verified source remains blocked',['btnCloseCalibGuardModal','btnCalibGuardInlineDetails','chkCalibrationGuardModalConfirm','btnAckCalibGuardModal','chkCalibrationGuardInlineConfirm']),
  ('modal and inline Lab actions open original full-page chart without granting export',['btnCalibGuardOpenLabModal','btnCalibGuardInlineOpenLab']),
  ('actual altitude modal checkbox sync and close; noisy MERR warning option toggles',['chkExcludeLowAltFramesModal','btnCloseLowAltModal','chkExcludeNoisyMerrFrames']),
  ('CSV metadata accept zero sets active site, decline leaves active site unchanged',['btnDeclineCsvSiteCoords','btnAcceptCsvSiteCoords']),
 ],
 'run_ux_fits_player_tools_autotest.py':[
  ('four real manual roles and click locations; apply exact analysis payload; remove target, clear all, reset automatic; no export',['proFitsClickRole','proFitsCanvas','btnProApplyCustomStars','btnProRemoveStar','btnProClearSelections','btnProResetCustomStars']),
  ('Mini invert/trail/stabilization/overlay controls synchronize full viewer; two actual track clicks + clear',['chkProMiniInvert','chkProMiniTrail','chkProShowApertures','chkProStabilizeAnim','btnProMiniTrack','btnProMiniTrackClear']),
  ('large viewer slider and exact frame, next/previous, playback advances and pauses, bottom close; non-exportable Lab transfer',['proFitsLbSlider','btnProLbNext','btnProLbPrev','btnProLbPlayPause','btnCloseProLightboxBottom','btnProSendToLabAndAavso']),
 ],
 'run_ux_chart_options_autotest.py':[('actual hover/wheel increases user-curve zoom and real Reset restores scale and offset',['lightCurveCanvas']),
  ('visible layer counts respond to real controls; actual wheel zoom and reset state',['chkLayerCurrentSession','chkLayerLocalHistory','chkAavsoWidgetOthers','chkAavsoWidgetUser','btnResetZoomUserLc','btnResetZoomAavsoLc']),
  ('actual AID period request, axis pixel change, full zoom/height dimensions',['fpDaysBackSelect','fpXAxisUnitSelect','fullPageZoomSelect','fullPageHeightSelect']),
  ('math audit actual protocol copy synthetic clipboard; analysis close; detected period fold; smart filters and no-band recovery',['btnOpenMathAuditInline','btnCopyMathAuditProtocol','btnAckLcMathAuditModal','btnCloseLcAnalysisPanel','btnApplyDetectedPhaseFold','btnApplySmartSciClean','btnSwitchBandToAll']),
 ],
 'run_ux_radar_urgent_tools_autotest.py':[('actual EB and All checkbox selections followed by Apply toggle original radar filter state',['dynamic:urgent-section-all','dynamic:urgent-section-eb']),
  ('both real shared file chooser actions, duplicate synthetic imported target counted once and survives refresh',['btnImportTargetToolCsvDock','btnImportTargetToolCsvModal','btnRefreshRadarDock','btnRefreshUrgentStars']),
  ('urgent actual search, synchronized RA/Dec, hemisphere/azimuth/visibility, sort, more cards and section chips',['urgentSearchField','urgentFilterRaInput','urgentFilterDecInput','urgentHemiOnlySelect','urgentHemisphereSelect','btnUrgentVisibleTonight','urgentChkVisNow','urgentSortSelect','btnUrgentLoadMore','btnApplyUrgentSections']),
  ('urgent notification toggle persistence and real modal acknowledgement',['chkUrgentNotifs','btnAckUrgentModal']),
 ],
 'run_ux_site_location_tools_autotest.py':[
  ('actual country/city selection, mocked custom city and IP/timezone fallback, exact zero longitude',['headerCountrySelect','headerCitySelect','headerCustomCityInput','btnApplyCustomCity','btnAutoDetectCityNow']),
  ('quick observer synchronization, manual fields alone cannot authorize export',['headerObscodeQuick','starid','chart','kname','kmag','ra','dec']),
  ('manual site dialog: invalid values rejected, exact zero saved/applied, close without applying preserves site',['btnOpenShootingSiteModal','siteManualName','siteManualLat','siteManualLon','btnSaveSiteProfile','btnApplyShootingSite','btnCloseShootingSiteModal']),
  ('actual radar heuristic controls yield explicit bounded estimate and synchronized state, not measured sky',['btnAutoDetectBortle','btnAutoDetectFwhm']),
 ],

 'run_ux_observation_calendar_autotest.py':[('invalid input rejected; real previous/next month, selected day, Today/Clear all exact filter state',['obsFilterDate','obsDatePickerIcon','obsDpPrevMonth','obsDpNextMonth','dynamic:obs-dp-day','obsDpTodayBtn','obsDpClearBtn']),('exact synthetic tracker record deleted and Undo restores same ID',['dynamic:btn-obs-del','dynamic:ios-toast-undo-btn'])],

 'run_ux_settings_tools_autotest.py':[
  ('native diagnostic setting, selected folder and cancellation, export snapshot, synthetic clear',['chkEnableDiagnosticLogging','btnChooseDiagLogDir','btnExportDiagnosticLog','btnClearDiagnosticLog']),
  ('real notification toggle, technical status disclosure, credential visibility and help',['chkGlobalToastsEnabled','btnToggleNetLog','btnToggleApiKeyVis','btnOpenApiKeyGuideModal','btnApiKeyModalOk']),
  ('full reset consent cancellation leaves local fixture and no native reset',['btnFullResetUserData']),
  ('original donor modals open/close; href checked, no payment or external visit',['btnOpenDonateModal','btnCloseDonateModal','btnOpenAavsoDonateHeader','btnAckAavsoDonateModal']),
 ],
 'run_ux_fits_settings_autotest.py':[
  ('native FITS folder cancel/error and successful synthetic result, exact request and reanalysis',['btnProSelectFitsFolder','btnProReanalyzeFits']),
  ('Dark/Flat native path and labels; remove clears original analysis state',['btnProPickDark','btnProPickFlat','btnProClearDark','btnProClearFlat']),
  ('exact backend request arguments; optional SAT flag cannot unlock saturated export',['proFitsAduCeiling','proFitsApertureMult','proFitsBinMinutes','chkProIgnoreCsv','chkProUseVspWcs','chkProRejCloud','chkProRejWind','chkProRejFwhm','chkProRejSat','proFitsMeasuredGain']),
 ],
 'run_ux_conversion_tools_autotest.py':[
  ('real user file picker and all rows validated; invalid/preview rejected, no history',['btnVerifyConvertedFile']),
  ('outlier help opens/closes, AMASS visible only while requested',['btnExport3SigmaHelp','btnAckExport3SigmaHelp','chkCalcAirmass']),
  ('actual summary file chooser, Lab-only history and modal, mode switch cannot authorize export, session clear',['btnSelectCsvFile','btnAnalyzeInLabOnly','btnModeLabOnly','btnModeExportAavso','btnCloseFullPageLc','btnClearAll']),
 ],
 'run_ux_keyboard_reflow_autotest.py':[
  ('keyboard route and all visible content at narrow/desktop widths, correct active state',['uxNav-'+r for r in ('home','radar','session','lab','fits','observations','learn','settings')]),
  ('keyboard search and close, complete guided route replay with no science mode change',['uxgSearch','uxgSearchClose','uxgTourReplay','uxgTourGo','uxgTourNext']),
  ('true urgent modal traps keyboard, Escape restores actual opener',['btnExpandUrgentModalFromDock']),
 ],
 'run_ux_radar_extended_autotest.py':[('real wheel click accelerates spin and subsequent accepted target stays local',['luckWheelCanvas']),
  ('real coordinate filters sync to urgent window and clear; pagination expands actual cards',['v6FilterRaInput','v6FilterDecInput','v6RadarLimitSelect','btnV6RadarLoadMore']),
  ('FWHM explanation appears and can be dismissed',['btnFwhmHelpTip']),
  ('random target actual wheel, sound state, reroll, accept routes to populated session but no export',['btnTryUniverseLuck','btnToggleLuckSound','btnSpinUniverseLuckAgain','btnAcceptUniverseLuckTarget']),
 ],
 # Legacy actual-index suites retain original assertions; no blanket PASS from old source references.
 'run_desktop_user_journeys_autotest.py':[
  ('splash genuinely closes before visible workflow; real settings shortcut makes original fields available',['btnCloseSplash','btnSettingsGear']),
  ('three actual mode selections and no-data export gate, themes and synchronized scopes',['btnModeProFits','btnModeLabOnly','btnModeExportAavso','btnThemeLight','btnThemeDark','headerScopeSelect','S30','S30PLUS','S30PRO','S50','S50PRO']),
  ('actual collapse/expand, seeing/Bortle, filter cardinality/search/synchronization',['btnCollapseRadarDock','v6BortleSelect','v6FwhmSelect','v6RadarLimitSelect','v6RadarSortSelect','v6HemiOnlySelect','v6HemisphereSelect','v6ChkVisCity','v6ChkVisNow','v6RadarSearch']),
  ('all 29 guide slides and original openers/closers; old urgent and history shortcuts',['btnOpenBeginnerGuideTop','btnOpenGraphGuideTop','dynamic:beginner-slide-tab','btnBeginnerPrevSlide','btnBeginnerNextSlide','btnCloseBeginnerGuideModal','btnGraphGuidePrev','btnGraphGuideNext','btnAckGraphGuide','btnOpenUrgentModal','btnCloseUrgentModal','btnOpenObsTracker','btnAckObsTracker']),
  ('alias grouping, date/scope/star filters, reset, delete confirmation and history labels',['obsFilterStar','obsFilterDate','obsFilterScope','btnObsResetFilters','btnObsTabByStar','btnObsTabSessions','btnObsDeleteAll']),
  ('language and actual key visibility, help open/close',['langSelect','btnToggleApiKeyVis','btnOpenApiKeyGuideModal','btnApiKeyModalOk']),
 ],
 'run_conversion_journal_autotest.py':[
  ('actual old history, exact statuses, WebObs URL mocked, cancel/delete/undo, filters, tabs, reload and reset',['btnOpenObsTracker','btnObsTabConversions','journalOpenWebObs','journalConfirmLater','journalConfirmNotSent','journalConfirmSent','journalStatusFilter','journalSearch','journalDeleteEntry','journalUndo','btnObsTabSessions','btnObsTabByStar','journalDeleteAll']),
 ],
 'run_fits_graph_link_autotest.py':[('exact foreign/own graph points, matched frame and real star pixel click',['dssFallbackCanvas','fullPageLightCurveCanvas','fitsFrameWidgetCanvas','proFitsLightboxCanvas']),
  ('exact original FITS frame graph link; filters, widget and synchronized shared controls',['btnModeProFits','proFitsFrameSlider','btnLabCtaPillMiniChart','fpBandFilterSelect','btnProFullscreenViewer','chkFitsFrameWidgetOpaque','chkProLbShowApertures','chkProLbStabilizeAnim','proFitsLbAnimFps','proFitsLbClickRole','btnProLbRemoveStar','btnCloseProLightbox']),
 ],
 'run_ux_accessibility_autotest.py':[
  ('real modal focus trap and Escape returns original opener; actual keyboard mode focus; actual offline weather refresh visible and badge exact',['btnOpenUrgentModal','btnModeExportAavso','btnHeaderSkyClarity']),
 ],
 'run_ux_integration_routes_autotest.py':[('actual selected geocoding hit and saved profile choice (exact zero longitude)',['dynamic:site-city-hit','dynamic:site-profile-pick']),
  ('weather actual refresh, successful and cached unavailable response',['btnHeaderSkyClarity']),
  ('site geocoding exact Greenwich zero and active saved profile',['btnOpenSiteProfilesFromSettings','siteCitySearchInput','btnSiteCitySearch','siteManualName','btnSaveSiteProfile']),
  ('actual SIMBAD/VSP catalog target, coordinates, chart and comparison',['starid','btnFetchAll']),
  ('actual AID reload successful and failed mock, radar requests never leak credentials',['btnReloadAavsoCurve','btnRadarFetchTargetToolApi']),
 ],
 'run_ux_guidance_autotest.py':[
  ('all actual tour buttons, each route, replay and skip',['uxgTourGo','uxgTourBack','uxgTourNext','uxgTourReplay','uxgTourSkip']),
  ('eight original search destinations, input/no results, close and keyboard restore',['uxgSearch','uxgSearchInput','uxgSearchClose']+['uxgSearch-'+r for r in ('home','radar','session','lab','fits','observations','learn','settings')]),
  ('author support opens original modal; other intercepted links exact destination; no real contact',['uxgLink-support','uxgLink-donate','uxgLink-vendor','uxgLink-email']),
  ('available/current/offline updates, close/skip and malicious URL rejected',['uxgCheckUpdate','btnCloseGithubUpdate','btnSkipGithubUpdate']),
 ],

 'run_ux_routes_autotest.py': [
 ('route navigation visible active panel, same engine node',['uxNav-'+r for r in ('home','radar','session','lab','fits','observations','learn','settings')]),
 ('home shortcuts exact route, back and context disclosure',['uxPlanTaskButton','uxProcessTaskButton','uxStudyTaskButton','uxArchiveTaskButton','uxLearnTaskButton','uxSettingsTaskButton','uxReviewSession','uxBack','uxContextSummary']),
 ('five session steps reveal original sections and unchanged strict lock',['uxStep-'+str(i) for i in range(5)]),
 ('correct scientific mode selected, PRO route and export gate preserved',['btnModeLabOnly','btnModeExportAavso','btnModeProFits']),
 ('input state survives navigation',['starid','obscode']),
 ('five scopes synchronize the original selector',['S30','S30PLUS','S30PRO','S50','S50PRO']),
 ('radar limit 15, subset search, synchronized filters',['v6RadarLimitSelect','v6RadarSearch','v6HemiOnlySelect','v6HemisphereSelect','v6ChkVisCity','v6ChkVisNow']),
 ('native open, cancel and no browser directory upload fallback',['btnSelectPerFrameFolder']),
 ('exact 8 document locales and dark/light theme',['langSelect','btnThemeLight','btnThemeDark']),
 ],
 'run_ux_guidance_independent_autotest.py':[
 ('tour forward/back changes step; skip persisted',['uxgTourNext','uxgTourBack','uxgTourSkip']),
 ('real search result navigates; Escape; zero matches',['uxgSearch','uxgSearchInput','uxgSearch-radar']),
 ('offline versus synthetic newer release, visible official link and banner, skip',['uxgCheckUpdate','btnSkipGithubUpdate']),
 ],
 'run_ux_journal_route_autotest.py':[('actual row selection applies all status actions to the exact selected session ID',['dynamic:journal-session-row']),
 ('exact journal rows selected; webobs mocked exact URL; explicit submission statuses',['journalOpenWebObs','journalConfirmLater','journalConfirmNotSent','journalConfirmSent']),
 ('filter results, delete cancellation, deletion/undo exact records, no false AAVSO status',['journalStatusFilter','journalSearch','journalDeleteEntry','journalUndo','journalDeleteAll']),
 ('journal, sessions and stars are mutually exclusive tabs',['btnObsTabConversions','btnObsTabSessions','btnObsTabByStar']),
 ],
 'run_ux_learn_observation_routes_autotest.py':[('actual star-table cell hover changes computed background',['dynamic:observation-star-cell']),
 ('eligible synthetic Lab history preparation transfers target without unlocking export',['dynamic:btn-obs-prep-aavso']),
 ('all 21+8 slides active; prev/next and close correct',['dynamic:beginner-slide-tab','uxGuideStart','uxGuideGraphs','btnBeginnerPrevSlide','btnBeginnerNextSlide','btnCloseBeginnerGuideModal','btnGraphGuidePrev','btnGraphGuideNext','btnAckGraphGuide']),
 ('alias/date/scope filters, reset, grouping, and delete confirmation',['obsFilterStar','obsFilterDate','obsFilterScope','btnObsResetFilters','btnObsTabByStar','btnObsTabSessions','btnObsDeleteAll']),
 ],
 'run_ux_credentials_route_autotest.py':[('real AID disclosure reveals independently exercised credential controls',['lblAidTokenTitle']),
 ('migration, failed clear, independent credential clear, no blank key loss, synthetic saved/session status',['btnSaveAavsoApiKey','btnClearAavsoApiKey','btnAidTokenSave','btnAidTokenClear','settingsAavsoApiKeyInput']),
 ],
 'run_ux_fits_graph_routes_autotest.py':[('actual FITS activation and pixel/frame/visual semantics proved in fixture',['uxNav-fits','proFitsAnimFps','dssFallbackCanvas','fullPageLightCurveCanvas','fitsFrameWidgetCanvas','proFitsLightboxCanvas']),
 ('animation actually advances and pauses; prev/next exact frame; zoom, invert/trail synchronized, comet mode toggles',['btnProNextFrame','btnProPrevFrame','btnProAnimPlayPause','btnProLbZoomIn','btnProLbZoomOut','btnProLbZoomReset','chkProLbInvert','chkProLbTrail','btnProLbCometTrack']),
 ('switch TG/all and exact plotted frame, no ambiguous linkage',['btnLabCtaPillMiniChart','fpBandFilterSelect','proFitsFrameSlider']),
 ('shared full-screen viewer, draggable mini graph, opacity mode and synchronized settings',['btnProFullscreenViewer','chkFitsFrameWidgetOpaque','chkProLbShowApertures','chkProLbStabilizeAnim','proFitsLbAnimFps','proFitsLbClickRole','btnProLbRemoveStar','btnCloseProLightbox']),
 ],
 'run_ux_webobs_route_autotest.py':[
 ('real warning closure and existing scientific lock/no calls remains after critical mismatch',['btnAckCalibGuardModal','btnAckLowAltModal','btnCritModalClose']),
 ('normal CSV conversion, native open mocked; cancel/failure/stale/duplicate and research mode no export',['btnConvert','btnSelectPerFrameFolder','btnModeExportAavso','btnModeProFits','btnProDirectConvertAavso','btnModeLabOnly','journalConfirmLater']),
 ],
 'run_ux_lab_route_autotest.py':[('known photometric sine fixture; phase/time pixel changes, period, filter effects, mixed-series gate and help',['uxLabExpand','btnRunLightCurveAnalysis','btnFpTogglePhaseMode','btnFpDoublePeriod','fpBandFilterSelect','fpBinningSelect','chkFpSigmaClip','btnOpenLcHelpModal','btnAckLcLabHelpModal','btnCloseFullPageLc'])],
 'run_ux_radar_tools_autotest.py':[('synchronized city visibility; actual urgent modal open and close; dossier cancel/target transfer; city selector reachable',['dynamic:v6-target-pick-btn','btnV6VisibleTonight','btnExpandUrgentModalFromDock','btnCloseUrgentModal','btnStarDossierCancel','btnPullStarToConverterModal','btnV6EditLocation'])],
 'run_ux_private_preview_route_autotest.py':[
 ('public private-preview control absent; saturated scientific controls remain blocked; no history/upload',['btnProDirectConvertAavso','btnConvert']),
 ]
}
# Alpha.7 actual wizard and secondary screens have their own passing assertion
# suites. New mappings below require observed trusted Locator/action evidence, not
# screen presence. Public raw FITS processing is a separate pinned-data gate.
GROUPS['run_ux_observation_workflow_autotest.py']=[
 ('real rail steps show only appropriate original panels; target, file, quality, curves, gate retained via navigation',
  ['uxStep-0','uxStep-1','uxStep-2','uxStep-3','uxStep-4','uxSessionNext','starid','obscode','btnModeExportAavso','btnSelectPerFrameFolder','uxNav-session','uxNav-radar']),
 ('FITS entry confirmation preserves source/generation and cancel keeps previous mode; opens original tools',
  ['uxNav-fits','uxFitsSession','uxSessionChooseFitsFolder','btnModeProFits','btnModeLabOnly','uxSessionFitsParams:summary']),
 ('eight actual localized headings; original controls survive navigation',['langSelect','uxNav-settings'])
]
GROUPS['run_ux_secondary_pages_autotest.py']=[
 ('real radar scopes synchronize original scope input, search/limit actual card effects and collapse/restore',
  ['uxNav-radar','S30','S30PLUS','S30PRO','S50','S50PRO','v6RadarLimitSelect','v6RadarSearch','btnCollapseRadarDock']),
 ('combined curve original full screen opens/closes',['uxNav-lab','uxLabExpand','btnCloseFullPageLc']),
 ('real archive tabs and actual old file chooser via register action',['uxNav-observations','btnObsTabByStar','btnObsTabConversions','btnObsTabSessions','uxsObsRegister']),
 ('original 21 and 8 guide tab counts plus actual first/last/next and close',['uxNav-learn','uxGuideStart','uxGuideGraphs','dynamic:beginner-slide-tab','btnBeginnerNextSlide','btnGraphGuideNext','btnCloseBeginnerGuideModal','btnAckGraphGuide']),
 ('four actual settings categories, original site modal, masked key and reveal, persisted settings page',
  ['uxNav-settings','uxsSettingsTab-profile','uxsSettingsTab-site','uxsSettingsTab-api','uxsSettingsTab-system','btnOpenSiteProfilesFromSettings','btnCloseShootingSiteModal','btnToggleApiKeyVis','lblAidTokenTitle','settingsTechCollapsible:summary']),
 ('eight actual locale and theme changes, responsive geometry',['langSelect','btnThemeLight','btnThemeDark'])
]
GROUPS['run_ux_lab_route_autotest.py'].append(('permanently available advanced chart controls and alternate help close',['fpXAxisUnitSelect','fpBinningSelect','btnCloseLcLabHelpModal']))
GROUPS['run_ux_chart_options_autotest.py'].append(('actual alternate math audit close after copy and reopening',['btnCloseLcMathAuditModal']))
GROUPS['run_ux_radar_tools_autotest.py'].append(('actual alternate dossier close leaves target unchanged',['btnCloseStarDossierModal']))
GROUPS['run_ux_radar_extended_autotest.py'].append(('actual random target modal close leaves selected target unchanged',['btnCloseUniverseLuckModal']))
GROUPS['run_ux_radar_urgent_tools_autotest.py'].append(('urgent city visibility directly checked/un-checked and synchronized',['urgentChkVisCity']))
GROUPS['run_ux_modal_boundaries_autotest.py'].append(('actual archive storage action invokes original native bridge exactly once',['uxsObsStorage']))

REPLACEMENTS={
 'btnOpenUrgentModal':'uxNav-radar (radar panel) + original #btnExpandUrgentModalFromDock / context shortcut (urgent modal still separate)',
 'btnOpenObsTracker':'uxNav-observations + uxObsOpen (original observation modal)',
 'btnOpenBeginnerGuideTop':'uxNav-learn → uxGuideStart → original guide',
 'btnOpenGraphGuideTop':'uxNav-learn → uxGuideGraphs → original graph guide',
 'btnSettingsGear':'uxNav-settings → persistent settings page with actual category tabs; old gear hidden on page',
 'btnLogoHome':'uxBrand opens original About/welcome splash; Home remains uxNav-home',
 'btnOpenStorageFolderTop':'uxNav-observations → uxsObsStorage actual original action proxy',
 'headerScopeSelect':'context disclosure then original telescope selector; five direct radar tabs also update it',
 'headerObscodeQuick':'context disclosure then original quick observer input or original obscode in session',
 'btnModeProFits':'advanced mode selector retained; guarded PRO FITS route selects scientific FITS mode',
}
def main():
 p=argparse.ArgumentParser();p.add_argument('inventory',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);p.add_argument('--runtime',type=pathlib.Path);p.add_argument('--legacy-evidence',type=pathlib.Path,help='Exact same-commit actual legacy event targets emitted by a passing suite');p.add_argument('--head-sha');p.add_argument('--design',choices=('ux','classic'),default='ux');p.add_argument('--blocked-reason',default='No actual candidate Playwright/Windows run yet');a=p.parse_args()
 with a.inventory.open(encoding='utf-8-sig',newline='') as f:items={r['control_id']:r for r in csv.DictReader(f)}
 intended={};not_applicable=[]
 common_classic={'run_ux_settings_tools_autotest.py','run_ux_fits_settings_autotest.py','run_ux_conversion_tools_autotest.py','run_ux_radar_extended_autotest.py','run_ux_observation_calendar_autotest.py','run_ux_fits_player_tools_autotest.py','run_ux_chart_options_autotest.py','run_ux_radar_urgent_tools_autotest.py','run_ux_site_location_tools_autotest.py','run_desktop_user_journeys_autotest.py','run_conversion_journal_autotest.py','run_fits_graph_link_autotest.py','run_ux_accessibility_autotest.py','run_ux_quality_dialog_actions_autotest.py','run_ux_selected_layer_scope_autotest.py','run_ux_modal_boundaries_autotest.py','run_ux_conditional_decisions_autotest.py'}
 for suite,groups in GROUPS.items():
    if a.design=='classic' and suite not in common_classic:
        for assertion,controls in groups:
            for id in controls:
                if id.startswith('ux') and id not in items:not_applicable.append(id)
        continue
    for assertion,controls in groups:
        for id in controls:
            intended.setdefault(id,[]).append({'suite':suite,'assertion':assertion});items.setdefault(id,{'control_id':id,'kind':'DYNAMIC','source':'explicit test'})
 observed={};statuses={};unidentified_runtime_actions={}
 if a.runtime:
    observed=json.loads((a.runtime/'observed_actions.json').read_text());statuses={r['suite']:r['status'] for r in json.loads((a.runtime/'suite_results.json').read_text())}
    if a.legacy_evidence:
        legacy_list=json.loads(a.legacy_evidence.read_text())
        if isinstance(legacy_list,dict):legacy_list=[legacy_list]
        for legacy in legacy_list:
            if not a.head_sha or legacy.get('head_sha')!=a.head_sha or legacy.get('status')!='PASS':raise ValueError('Legacy evidence must be verified exact same commit and passing suite')
            suite=legacy['suite'];statuses[suite]='PASS'
            kind=legacy.get('evidence_kind','event_target_log')
            for id in legacy['actual_event_targets']:
                # Old desktop suite printed actual event targets but not each event type.
                # Other exact passing suites executed unconditional real Locator actions;
                # keep their provenance distinct from event log and direct engine-only evaluation.
                if id.startswith('beginner-slide-tab'):id='dynamic:beginner-slide-tab'
                observed.setdefault(id,[]).append({'suite':suite,'suite_status':'PASS','operation':'legacy_logged_actual_target' if kind=='event_target_log' else 'legacy_exact_passing_locator_assertion','action_success':True,'evidence_kind':kind,'evidence_origin':f"GitHub run {legacy['run_id']} job {legacy['job_id']} {kind}"})
    # Collapse repeated DOM controls into their verified shared handler role;
    # exact number of observed action records remains in evidence.
    for id,events in list(observed.items()):
        if id and id.startswith('class:'):
            classes=id.split(':',2)[-1].split()
            for cls in ('btn-obs-prep-aavso','beginner-slide-tab','v6-target-pick-btn','obs-dp-day','btn-obs-del','ios-toast-undo-btn'):
                if cls in classes:observed.setdefault('dynamic:'+cls,[]).extend(events)
 for id in observed:
    if not id or id.startswith('<Locator '):
        unidentified_runtime_actions[id or '<missing>']=observed[id]
        continue
    items.setdefault(id,{'control_id':id,'kind':'DYNAMIC','source':'runtime observed'})
 rows=[]
 for id,item in sorted(items.items()):
    cases=intended.get(id,[]);actions=observed.get(id,[])
    expected={c['suite'] for c in cases};passing=[x for x in actions if x['suite'] in expected and x['suite_status']=='PASS' and x['action_success']]
    failing=[x for x in actions if x['suite'] in expected and not x['action_success']]
    if passing:status='PASS';reason='Actual action recorded and same explicit assertion suite completed successfully'
    elif failing:status='FAIL';reason='Real action failed in explicit test; see matching suite log'
    elif cases and not a.runtime:status='BLOCKED';reason=a.blocked_reason
    elif cases and any(statuses.get(x['suite'])=='BLOCKED' for x in cases):status='BLOCKED';reason='Execution environment blocked in matching suite'
    elif cases and any(statuses.get(x['suite'])=='FAIL' for x in cases):status='NOT TESTED';reason='Matching suite failed or stopped: cannot infer assertion result for this control'
    elif cases:status='NOT TESTED';reason='No real logged action from matching explicit assertion suite'
    elif actions:status='NOT TESTED';reason='Real action seen; no independent explicit behavioral assertion mapped'
    else:status='NOT TESTED';reason='No real action and explicit assertion yet; test this control or report limitation'
    rows.append({'control_id':id,'kind':item.get('kind'),'source':item.get('source'),'status':status,'reason':reason,'expected_assertions':cases,'observed_actions':actions,'legacy_route':REPLACEMENTS.get(id,'') if a.design=='ux' else ''})
 a.output.mkdir(parents=True,exist_ok=True);summary={k:sum(r['status']==k for r in rows) for k in ('PASS','FAIL','BLOCKED','NOT TESTED')}
 (a.output/'control_ledger.json').write_text(json.dumps({'design':a.design,'summary':summary,'not_applicable_design_controls':sorted(set(not_applicable)),'unidentified_runtime_actions':unidentified_runtime_actions,'controls':rows},ensure_ascii=False,indent=2),encoding='utf-8')
 with (a.output/'control_ledger.csv').open('w',encoding='utf-8-sig',newline='') as f:
    columns=('control_id','kind','status','reason','legacy_route','expected_assertions','observed_actions');w=csv.DictWriter(f,fieldnames=columns,extrasaction='ignore');w.writeheader();w.writerows(rows)
 with (a.output/'UX_CONTROL_LEDGER_RU.md').open('w',encoding='utf-8') as f:
    f.write('# Реестр независимой проверки действий ('+a.design+')\n\n'+', '.join(f'{k}: {v}' for k,v in summary.items())+'\n\nPASS только при записанном реальном действии в явно сопоставленном сценарии с успешным завершением всех его проверок. Ссылка в коде и скрытый контрол не считаются прохождением.\n\n| Контрол | Статус | Проверка / маршрут / причина |\n|---|---|---|\n')
    for r in rows:f.write(f"| `{r['control_id']}` | {r['status']} | {'; '.join(c['assertion'] for c in r['expected_assertions']) or 'Нет функционального теста'}; {r['legacy_route']}; {r['reason']} |\n")
 print('UX_QA_CONTROL_SUMMARY',summary,'unidentified_runtime_diagnostics',len(unidentified_runtime_actions))
if __name__=='__main__':main()
