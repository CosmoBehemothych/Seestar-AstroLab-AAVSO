# 🔭 Seestar AstroLab AAVSO — v1.6.2 guide

**Variable-star photometry with ZWO Seestar: from target selection to a scientifically reviewed AAVSO Extended report.**

An independent project, not affiliated with ZWO or AAVSO. Observations are processed locally; AstroLab does not submit them on your behalf.

Windows 10/11 x64 · English / [Русский](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/blob/main/README_RU.md)

**[⬇️ Previous installer v1.6.1](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/download/v1.6.1/Seestar_AstroLab_Setup_v1.6.1.exe)** · [All releases](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases) · [🎬 Demo](#demo) · [🔐 SHA-256](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/download/v1.6.1/SHA256SUMS.txt) · [🐞 Report a bug](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/issues/new?template=bug_report.md) · [Changelog](CHANGELOG.md)

**Security update:** v1.6.2 is being prepared. Until the verified updated installer is published, the previous release remains linked for reference. Avoid authenticated API requests in v1.6.1 and upgrade when v1.6.2 becomes available.

## What it is and what it does

AstroLab is a desktop workspace for variable-star observers using **Seestar S30, S30PRO, S50 and S50PRO** telescopes.

1. **Plan:** choose targets using AAVSO VSX, observing campaigns and visibility from your site.
2. **Measure:** perform aperture photometry on individual raw FITS frames or process Seestar per-frame CSV measurements.
3. **Review:** inspect frames, comparison and check stars, uncertainty and light curves.
4. **Prepare a report:** export eligible measurements in [AAVSO Extended](https://www.aavso.org/aavso-extended-file-format) format for manual submission through WebObs.

Modules: Target Radar, New Observation, PRO FITS, Light Curve Lab, My Observations, Help and Learning, Settings. The five observation-step screenshots were captured in v1.6.1; the v1.6.2 dependency-only patch retains that workflow. Other versions remain available under Releases.

<a id="system-requirements"></a>

## System requirements

| Item | Requirement |
|---|---|
| OS and architecture | Windows 10 / Windows 11, x64 |
| Runtime | Microsoft Edge [WebView2 Evergreen Runtime](https://developer.microsoft.com/microsoft-edge/webview2/); no separate Python or Node.js installation for the standalone installer. |
| Disk space | The setup wizard displays the required installation space. Allow additional space for raw FITS, temporary files and observation history. |
| Permissions | Per-user installation by default, without administrator privileges; installing in a system directory may require elevation. |
| Network | Internet for catalogues, weather and updates; local network for Seestar Wi-Fi access. |
| GPU | No dedicated GPU required; memory and processing time depend on the frames. |

<a id="installation"></a>

## Installation and verification

1. The previous [Windows installer v1.6.1](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/download/v1.6.1/Seestar_AstroLab_Setup_v1.6.1.exe) and its [SHA-256](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/download/v1.6.1/SHA256SUMS.txt) are available for reference. Wait for the verified v1.6.2 release before using API credentials; other versions are available under [all releases](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases).
2. In PowerShell, opened in your downloads folder, run the following command. Substitute the actual installer filename if you selected a different version:

   ```powershell
   Get-FileHash .\Seestar_AstroLab_Setup_v1.6.1.exe -Algorithm SHA256
   ```

   Compare the entire hash with the value in the release. If it differs, do not run the file.
3. Run the verified installer from the official repository. Windows SmartScreen may warn about reputation or signing: the installer is not commercially code-signed. A matching checksum establishes file integrity, not safety or publisher identity. Do not disable Windows protection; proceed only if you trust the source and file.
4. Choose the language and complete setup. Home displays observing conditions at launch.
5. **Upgrade:** close AstroLab, copy the profile folder `%APPDATA%\Seestar_AstroLab` (default path) to a separate backup folder outside the installation directory, and back up exported reports and original frames separately. Install over the existing installation. The profile and local history are stored outside the program directory.

**Rollback:** close AstroLab, back up the current profile, uninstall through Windows Settings → Apps, then install the previous version from [Releases](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases). Restore the backup made for that version if needed. Never overwrite your only data copy.

<a id="quick-start"></a>

## Quick start: five observation steps

1. **Target:** open New Observation, select **PRO: FITS Photometry** for raw FITS frames or **CSV photometry** for original Seestar per-frame CSV measurements, set the star and OBSCODE, and verify catalogue identity. Clear the current session here before analysing another target.
2. **Source files:** select a FITS or per-frame CSV folder (for example, the observation folder in `MyWorks/<star>_sub`). While the Windows folder dialog is open, its waiting status is displayed; close or cancel that dialog before retrying.
3. **Quality review:** inspect saturation, star identification, uncertainty and frame rejection reasons.
4. **Light curves:** compare current, archived and available AAVSO observations; check passband and time scale.
5. **Export:** if the scientific checks pass, save the AAVSO Extended report and submit it yourself through [WebObs](https://www.aavso.org/webobs).

## Supported input data

| Input | Supported | Limitations |
|---|---|---|
| FITS | Individual raw Seestar frames, `.fit` / `.fits`. | Stacks and nonlinear images are not validated photometry; other instruments have not been validated. |
| CSV | Original Seestar per-frame tables (`Magnitude_…csv`) with reference star/non-reference star rows and fields for star name, type, magnitude, uncertainty and exposure start JD; additional metadata supports validation. | Summary CSV is Lab-only; generic CSV and manually assembled tables are not scientific export sources. |
| Catalogues and reference data | AAVSO VSX, VSP, AID, Target Tool (with authorization where required), SIMBAD, VizieR. | Availability depends on network, service and permissions; catalogue values do not replace measurements. |

Formats and firmware behaviour may vary across models and versions. If a format fails, attach a de-identified sample to a [bug report](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/issues). Remove personal data and credentials.

## Connect Seestar over Wi-Fi

1. Connect the telescope and PC to the same local network. Find the telescope IP in the Seestar app (Wi-Fi / Station Mode).
2. Save the IP in AstroLab: Settings → Seestar · Wi-Fi connection.
3. On the source-files step, Seestar folder via Wi-Fi becomes available once the `MyWorks` share is verified. Choose the observation folder.
4. If the share is unavailable, copy files via USB-C or select a local folder. AstroLab reads files; it does not control the telescope.

<a id="scientific-methodology"></a>

## For scientific users

### Scientific principles

- **Uncertainty:** unsupported uncertainty is not reliable; calibration, identity and frame quality matter.
- **Saturation:** true brightness cannot be recovered from a saturated star in that frame; unsuitable measurements are excluded from scientific export.
- **Robust statistics:** `σ = 1.4826 × MAD` is useful for dispersion in appropriate cases, not a universal uncertainty formula or proof that an outlier is wrong.
- **Data compatibility:** untransformed TG is not V; an upper limit is not an exact magnitude; a period candidate is not a confirmed period.
- **AAVSO acceptance:** a saved report does not prove acceptance. WebObs makes that decision; observations already accepted do not need to be submitted again.

### Mapping Seestar data to AAVSO Extended

- Time: exposure midpoint differs from start and end; geocentric JD differs from HJD. Use compatible time scales and verify the telescope clock.
- Untransformed green channel: `FILT=TG`, `TRANS=NO`, not Johnson V. A colour transformation needs verified coefficients.
- `CNAME=ENSEMBLE` describes a real ensemble solution; comparison stars (`C`) and check stars (`K`) require verified provenance. Catalogue magnitudes do not populate instrumental measurement fields.
- Calibration, confirmed target identity, comparison and check stars, actual frame quality and uncertainty determine scientific export eligibility.

### Limitations

- Nonlinear stacks, unsupported filters and summary CSV are not scientific export sources.
- The exposure-scaled bright-star risk estimate `base_10s(model) + 2.5·log10(EXP / 10)` is a screening indicator, not a measured saturation threshold or guaranteed sensor limit.
- Lomb–Scargle suggests period candidates; a single-dip diagnostic is not periodic BLS transit detection. A clean-looking plot does not establish scientific validity.
- For independent checks, consider [AstroImageJ (AIJ)](https://www.astro.louisville.edu/software/astroimagej/) and [AAVSO VPhot](https://www.aavso.org/vphot).

<a id="demo"></a>

## Demo

The 26-second v1.6.1 interface demonstration shows a real W UMa FITS frame with a saturation warning and light curve, followed by a demonstration data workflow. It illustrates data review, not AAVSO eligibility; no observations were submitted.

![AstroLab interface demo with updated 1.6.1 observation steps](screenshots/v161_demo_en_real_graph.gif)

<a id="gallery"></a>

## Screenshots

Real stellar frame and associated chart in PRO FITS; the other screens show a demonstration session. Unchanged views retain their v1.6.0 captures; the five observation steps show v1.6.1. These screenshots illustrate the same workflow retained in the v1.6.2 security patch; they are not new v1.6.2 captures.

![Home: review weather, Moon and session counters before choosing a task.](screenshots/v160_home.png)

**Home: review weather, Moon and session counters before choosing a task.**

![Target Radar: filter catalogue targets and examine observing conditions.](screenshots/v160_radar.png)

**Target Radar: filter catalogue targets and examine observing conditions.**

![Step 1: choose PRO: FITS Photometry or CSV photometry, verify target identity and reset the session when changing stars.](screenshots/v161_target_en.png)

**Step 1: choose PRO: FITS Photometry or CSV photometry, verify target identity and reset the session when changing stars.**

![Step 2: choose the FITS or CSV folder; the Wi-Fi option is available when the telescope is configured and reachable.](screenshots/v161_source_en.png)

**Step 2: choose the FITS or CSV folder; the Wi-Fi option is available when the telescope is configured and reachable.**

![Step 3: inspect quality warnings and reasons why a frame cannot be exported.](screenshots/v161_quality_en.png)

**Step 3: inspect quality warnings and reasons why a frame cannot be exported.**

![Step 4: inspect the light curve and choose compatible series and passbands.](screenshots/v161_curves_en.png)

**Step 4: inspect the light curve and choose compatible series and passbands.**

![Lab: inspect phase and time plots and assess period candidates.](screenshots/v160_lab.png)

**Lab: inspect phase and time plots and assess period candidates.**

![PRO FITS: real W UMa frame and light curve; inspect the saturation warning before using measurements.](screenshots/v160_fits_real_graph_en.png)

**PRO FITS: real W UMa frame and light curve; inspect the saturation warning before using measurements.**

![Step 5: review scientific export criteria; prepare a report only when eligible.](screenshots/v161_export_en.png)

**Step 5: review scientific export criteria; prepare a report only when eligible.**

![Learning: follow illustrated instructions about measurements and graphs.](screenshots/v160_guide.png)

**Learning: follow illustrated instructions about measurements and graphs.**

![Course catalogue: choose a learning track and review progress.](screenshots/v160_learning.png)

**Course catalogue: choose a learning track and review progress.**

<a id="learning"></a>

## In-app learning

Help and Learning includes 21 illustrated Getting Started lessons, 8 lessons on reading light curves, and a nine-step interactive interface tour.

## FAQ

**What should I do if Windows warns about the installer?** Check SHA-256 and provenance first; see [installation](#installation). Do not disable Windows protection.

**What should I check if FITS files fail to open or the frame is empty?** Check that it is an individual raw `.fit`/`.fits` file, the selected telescope model and frame quality. Attach a de-identified sample to an issue if the problem persists.

**Why is Seestar folder via Wi-Fi disabled?** Check the IP, shared local network and availability of `MyWorks` in File Explorer. Use USB-C if the network is unavailable.

**What should I check if CSV conversion fails?** Check the Seestar per-frame schema, target and OBSCODE. Review the validation report; a summary table is not eligible for scientific export.

**Why are stars missing or comparison stars scarce?** Check the catalogue, target identity, field, exposure and saturation; select another frame or acquire a series with suitable exposures.

**Why TG rather than V?** Green-channel data are not Johnson V without verified colour transformation; `TG` and `TRANS=NO` are used. See [methodology](#scientific-methodology).

**Where are profile and history stored?** By default, the profile is stored in `%APPDATA%\Seestar_AstroLab`, with history in `Converted_Photometry_Storage`. In custom launches, the paths can be overridden by the `ASTROLAB_PROFILE_DIR` and `ASTROLAB_STORAGE_DIR` environment variables, respectively. Back up original frames and exported reports separately.

**How do I upgrade or roll back?** See [Installation and verification](#installation).

<a id="languages"></a>

## Feedback, licence and security

Observations are processed locally. Network access is used for catalogues, reference data, weather, update checks and the selected local Seestar share. Eight languages: English, Russian, Spanish, German, French, Chinese, Czech and Tamazight (some strings use English fallback). The source is open under [MIT](LICENSE). The project is independent.

**Bug reports:** [open the template](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/issues/new?template=bug_report.md). Include AstroLab version, operating system (OS) version, telescope model and firmware, reproduction steps, expected and actual behaviour, and a de-identified log/screenshot/sample. Do not attach API keys, account settings or personal data.

A GitHub star, feedback, a bug report or telling other observers about AstroLab will **greatly help** the project develop.

[Email the author](mailto:CosmoBehemothych@gmail.com) · [Issues and ideas](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/issues) · [AAVSO](https://www.aavso.org/) · [Seestar](https://www.seestar.com/) · [Security](SECURITY.md)

## What changed in v1.6.2

- Updated the bundled TLS certificate authority store to certifi 2026.11.20, addressing [CVE-2026-144304](https://github.com/advisories/GHSA-6q48-6c7w-9gw2). This addresses a certificate-trust risk; there is no evidence here of a compromise or credential leak. Keep Windows and its trusted root certificate store up to date; some verified HTTPS paths also use the system trust store.
- Updated the image-processing library to [Pillow 13.0.0](https://pypi.org/project/pillow/13.0.0/), including security fixes. This does not claim that every Pillow advisory is resolved.
- No changes to the photometric formulas, quality criteria or observation workflow are intended in this dependency-only patch.

### v1.6.1

- At the Target step, PRO: FITS Photometry is listed first; the CSV photometry mode is listed second. Report export remains the fifth step.
- Actual file/byte progress for Wi-Fi imports and attempted/total FITS frames.
- Folder selection shows the Windows waiting state, prevents overlapping operations and ignores stale selections.

### v1.6.0

- Redesigned interface with unified navigation and five observation steps.
- PRO FITS tools available without a separate toggle; FITS and CSV folder selection, and target-step session reset.
- Direct HTTPS catalogue requests, separate source statuses and labelled partial/cached results.
- Read, measured, rejected and eligible frame review; graph-linked exact-frame selection, improved stabilization and check-star chart.
- Local Seestar Wi-Fi folder access, observing conditions, updated lessons and seasonal artwork.

[Changelog](CHANGELOG.md).

## Sources, DOI and audio

### Algorithms & Astronomical Methods
* **Periodogram & False Alarm Probability:** Lomb, N. R. (1976), *Ap&SS*, 39, 447; Scargle, J. D. (1982), *ApJ*, 263, 835; Baluev, R. V. (2008), *MNRAS*, 385, 1279; VanderPlas, J. T. (2018), *ApJS*, 236, 16 ([arXiv:1703.09824](https://arxiv.org/abs/1703.09824)).
* **Airmass Calculation (`AMASS`):** Pickering, K. A. (2002), *DIO*, 12, 20; Kasten, F. & Young, A. T. (1989), *Applied Optics*, 28, 4735.
* **Astronomical Ephemeris & Coordinates:** Meeus, J. (1998), *Astronomical Algorithms* (2nd ed., Willmann-Bell).
* **Robust Outlier Statistics (`3σ MAD`):** Leys, C. et al. (2013), *Journal of Experimental Social Psychology*, 49, 764 (`σ = 1.4826 × MAD`).

### Data Sources & Services (Acknowledgements)
* **AAVSO (American Association of Variable Star Observers):** Variable Star Index ([VSX](https://www.aavso.org/vsx/)), Variable Star Plotter ([VSP](https://apps.aavso.org/vsp/)), AAVSO International Database ([AID](https://www.aavso.org/aavso-international-database-aid)), and AAVSO Target Tool API.
* **CDS, Strasbourg, France:** This application makes use of the [SIMBAD](https://simbad.idia.ac.za/simbad/) database and [VizieR](https://vizier.cds.unistra.fr/) catalog access tool, operated at CDS, Strasbourg.
* **Weather & Lunar Ephemeris:** [Open-Meteo](https://open-meteo.com/) Forecast & Geocoding API; [USNO Astronomical Applications](https://aa.usno.navy.mil/) API.

Academic citation: [Zenodo DOI 10.5281/zenodo.24402803](https://doi.org/10.5281/zenodo.24402803). Check the archived version in the DOI metadata.

### Audio Asset License (`jackpot_track.mp3`)

As stated by the original repository author, `Source_and_Build/pwa_mobile_and_electron/assets/jackpot_track.mp3` is author-created AI-generated audio distributed under the repository MIT License. The GIF above is silent.
