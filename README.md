<a id="english"></a>

# 🔭 Seestar AstroLab AAVSO (`v1.6.0`)

[![Build Status](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/actions/workflows/build.yml)
[![GitHub release](https://img.shields.io/github/v/release/CosmoBehemothych/Seestar-AstroLab-AAVSO?color=38bdf8&style=flat-square)](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.24402803-007ec6?style=flat-square)](https://doi.org/10.5281/zenodo.24402803)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6?style=flat-square)](#-getting-started-in-3-simple-steps)
[![Languages](https://img.shields.io/badge/Languages-8-10b981?style=flat-square)](#languages)

**Turn your ZWO Seestar into a stellar photometry lab. Prepare AAVSO Extended reports with confidence.**

AstroLab helps variable-star observers go from selecting a target to reviewing measurements and preparing an AAVSO report on their own computer. It does not submit observations on your behalf.

Windows 10/11 · v1.6.0 · English / [Русский](README_RU.md)

**[⬇️ Download v1.6.0 when published](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v1.6.0)** · **[🎬 Demo (26 sec)](#demo)** · **[🔐 SHA-256 verification](#downloads-and-verification)** · **[🐞 Report an issue](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/issues)**

Until the release build passes verification, the [latest published stable installer](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/latest) remains available.

---

## What is AstroLab?

A desktop application for amateur variable-star photometry with ZWO Seestar S30, S30PRO, S50 and S50PRO telescopes. It brings four essential activities together:

1. **Planning:** discover and verify targets with the AAVSO VSX catalogue, radar and observing conditions.
2. **Measurement:** perform aperture photometry on individual raw FITS frames or process supported per-frame CSV measurements from Seestar.
3. **Review:** inspect individual frames, comparison and check stars, uncertainty and light curves.
4. **Report preparation:** export scientifically eligible observations in [AAVSO Extended](https://www.aavso.org/aavso-extended-file-format) format for manual submission through WebObs.

Observation files are processed locally. Catalogue, reference data, forecast and update requests use the network; AstroLab does not automatically upload your photometry.

<a id="demo"></a>

## 🎬 Quick Demo: Photometry Lab, Target Radar & AAVSO Conversion

**v1.6.0 in action.** A silent, 26-second recording of the actual updated application interface: starting with the full-screen PRO FITS viewer and zoom on an actual W UMa frame, followed by Home, Target Radar, source selection, quality review, light curves and learning. The opening uses the author's original FITS and paired CSV; the subsequent walkthrough uses a demonstration CSV series. The actual frame is saturated and the target identity is not verified, so it is ineligible for AAVSO export. No observations were submitted.

![Seestar AstroLab v1.6.0 — actual guided photometry workflow](screenshots/v160_demo_real_fits_first.gif)

The recording is made from the same v1.6.0 application source used for the Windows candidate, rather than a design mockup. The calendar-dependent winter artwork is shown in this December recording.

## 🚀 Getting Started in 3 Simple Steps

1. **Download and install.** When v1.6.0 is published, download `Seestar_AstroLab_Setup_v1.6.0.exe` and `SHA256SUMS.txt` from its [release page](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v1.6.0). Verify the hash, back up your data and install. No separate Python installation is required.
2. **Choose the target and source files.** Open **New Observation**, set the target and observer profile, and select a folder with supported raw FITS or per-frame CSV. Advanced PRO FITS tools are already visible.
3. **Review and prepare the report.** Follow the five observation steps: Target → Source files → Quality review → Light curves → Export. If the scientific checks permit export, save the AAVSO Extended report and submit it yourself via [WebObs](https://www.aavso.org/webobs).

The Help and Learning area includes 21 illustrated Getting Started lessons and 8 lessons on reading light curves, alongside the interactive nine-step first-run tour.

## ✨ Main features

| Module | What it does |
|---|---|
| Target Radar | Plan observations using catalogue and live campaign data, target visibility, local weather and Moon information. |
| PRO FITS | Raw-frame aperture photometry, catalogue target/comparison/check stars, frame inspection and quality assessment. |
| CSV conversion | Process supported Seestar per-frame photometry and prepare AAVSO Extended reports when requirements are met. |
| Light Curve Lab | Inspect and compare current, archived and available AAVSO observations, with time/phase plots and candidate period analysis. |
| Guided workflow | Five steps from target selection to export, with individual frame review and a locally managed observation journal. |
| Help and Learning | Illustrated instruction, explanations of scientific limits, and contextual guidance. |

### What's new in v1.6.0

- Unified workspace with Home, Target Radar, New Observation, Light Curve Lab, PRO FITS, My Observations, Help and Learning, and Settings.
- PRO tools always visible; choose FITS alongside CSV in the source-files step. Clear the current session from Target after confirmation without resetting the observer profile or saved history.
- Direct desktop HTTPS catalogue requests and separate source availability statuses; partial and cached results are labelled.
- Detailed counts of read, measured, rejected/unmeasured and eligible frames; review the exact frame and its quality reasons.
- Linked FITS viewer and light curve: click or drag to select the corresponding current-series frame. Improved visual stabilization and check-star chart layout do not change photometry or export thresholds.
- Local Seestar Wi-Fi folder access, weather and Moon information on Home, updated lessons and eight interface languages.
- Optional seasonal winter artwork appears automatically between December 1 and January 15, with reduced-motion support.

## 🔬 Scientific principles

- **Uncertainty must be supported by evidence.** Unknown or invalid uncertainty must not be presented as a reliable measurement. Review calibration, target identity, comparison/check stars and frame quality.
- **Saturation matters.** A saturated star cannot yield reliable brightness from that frame; saturated or otherwise unsuitable measurements are excluded by the scientific export gate.
- **Robust statistics have a specific purpose.** MAD-based screening helps identify anomalous frames (a robust dispersion estimate may use `σ = 1.4826 × MAD`). It is not a universal uncertainty formula or proof that an outlier is scientifically invalid.
- **Keep bands and scales separate.** Untransformed green-channel TG is not automatically Johnson V; upper limits are not exact magnitudes. Candidate periods from Lomb–Scargle require confirmation. Single-dip diagnostics are not a periodic BLS transit detector.
- **Local conversion is not submission.** A saved report or journal entry does not prove acceptance by AAVSO. Submit only reviewed eligible data and avoid duplicate observations.

See the [scientific methodology and references](#scientific-methodology) below.

## 📡 Connect Seestar over Wi-Fi (optional)

1. Connect the telescope and Windows computer to the same local network. Find the telescope's local IP in the Seestar app (Wi-Fi / Station Mode), then save it in AstroLab under **Settings → Seestar · Wi-Fi connection**.
2. On the source-files step, **Seestar folder via Wi-Fi** becomes available when the telescope's `MyWorks` network share is verified. Choose the observation folder in the Windows picker.
3. If the share is unavailable, the ordinary local-folder or USB-C workflow still works. AstroLab reads the selected files without controlling the telescope or bypassing scientific checks.

<a id="downloads-and-verification"></a>

## 📦 Downloads and verification

| Version | Availability | Installer |
|---|---|---|
| [v1.6.0](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v1.6.0) | Release page after successful validation | `Seestar_AstroLab_Setup_v1.6.0.exe` |
| [Latest published release](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/latest) | Existing stable version | Matching installer in release assets |

Verify the downloaded installer's SHA-256 against its release's `SHA256SUMS.txt`. The Windows installer is unsigned; a checksum is not a digital signature. You can also review [build evidence](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/actions/workflows/build.yml), [build instructions](BUILD.md), [security](SECURITY.md) and [the Russian changelog](CHANGELOG_RU.md).

<a id="languages"></a>

## 🌐 Languages, security and feedback

English, Russian, Spanish, German, French, Chinese, Czech and Berber (Tamaziɣt; some strings have an explicit English fallback). The application retrieves public catalogue/reference data, optional authorized API data, weather and updates; it reads local telescope folders when requested. Photometry is not automatically sent to AAVSO.

Open source under [MIT](LICENSE); see the separate audio asset attribution below. The project is independent, not affiliated with ZWO or AAVSO.

A star on GitHub, a bug report, honest feedback or telling other observers about AstroLab will greatly help the project develop.

[Email the author](mailto:CosmoBehemothych@gmail.com) · [Report an issue](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/issues) · [AAVSO](https://www.aavso.org/) · [Seestar](https://www.seestar.com/) · [Contributing](CONTRIBUTING.md) · [Code of Conduct](CODE_OF_CONDUCT.md).

Academic citation: [Zenodo DOI 10.5281/zenodo.24402803](https://doi.org/10.5281/zenodo.24402803). Check the archived version in the DOI metadata.

<a id="gallery"></a>

## 📸 Interface Gallery

Actual v1.6.0 screenshots captured in Chromium from the verified application source. Gallery measurements are demonstration data; external services were not contacted during capture. The winter artwork is time-dependent.

| Home & observing conditions | Target Radar |
| :---: | :---: |
| ![Home dashboard with observing conditions](screenshots/v160_home.png) | ![Target radar and observing conditions](screenshots/v160_radar.png) |
| **Source files: CSV, FITS and Wi-Fi** | **Quality review** |
| ![Source folder selector for CSV, FITS and Wi-Fi](screenshots/v160_source.png) | ![Frame and data quality review](screenshots/v160_quality.png) |
| **Light curves** | **Full-size chart / Lab** |
| ![Light curve of the synthetic demo series](screenshots/v160_curves.png) | ![Expanded light curve with phase and period tools](screenshots/v160_lab.png) |
| **PRO FITS inspection (synthetic frame)** | **Academy and illustrated lessons** |
| ![FITS player, annotations and associated light curve](screenshots/v160_fits_review.png) | ![Getting Started lesson in the Academy](screenshots/v160_guide.png) |
| **Export preparation and scientific checks** | **Course catalogue** |
| ![Export review with a blocked scientific export for demo data](screenshots/v160_export.png) | ![Getting Started and Reading Graphs courses](screenshots/v160_learning.png) |

Historical public media are retained as repository assets for earlier releases, not used as illustrations of v1.6.0.

---

The Target step provides a confirmed reset for the current observation.

![Target step with a clear-current-session button](screenshots/v160_target.png)

## 🇷🇺 Русская версия (Russian)

[Открыть полное описание на русском языке](README_RU.md).

---

<a id="scientific-methodology"></a>

## 🔬 Photometric Methodology, Limitations & Audio License

### How Seestar photometry maps to AAVSO Extended

- Use individual raw frames or supported Seestar per-frame photometry. A nonlinear display stack is not a validated photometric measurement. Firmware behavior can differ by model and version.
- Distinguish exposure midpoint from start/end times; distinguish geocentric JD from heliocentric HJD, and use only compatible time systems for calculations. Verify the telescope clock.
- For untransformed green-channel data use `FILT=TG` and `TRANS=NO` rather than implying Johnson V. `CNAME=ENSEMBLE` describes an actual ensemble solution; independent check stars must reflect real measurements. A color transformation must have verified coefficients and evidence. Use the actual reference/check-star provenance; do not put catalogue magnitudes in instrumental fields.
- Robust dispersion may use `σ = 1.4826 × MAD`. An outlier rule is not proof of a bad observation, and neither a clean-looking plot nor user confirmation replaces scientific quality checks.
- The exposure-scaled bright-star risk estimate includes `base_10s(model) + 2.5·log10(EXP / 10)` as a screening indicator, not a measured saturation threshold or guaranteed sensor limit. Avoid photometric use of unsupported filters and nonlinear image products. A measured saturation threshold is not a universal camera sensitivity promise; empirical model estimates require validation.
- For specialized tasks, compare with [AstroImageJ](https://www.astro.louisville.edu/software/astroimagej/) and [AAVSO VPhot](https://www.aavso.org/vphot).

### Audio Asset License (`jackpot_track.mp3`)

As stated by the original repository author, `Source_and_Build/pwa_mobile_and_electron/assets/jackpot_track.mp3` is author-created AI-generated audio distributed under the repository MIT License. The v1.6.0 GIF above is silent.

### Методология, ограничения и лицензия аудио (RU)

- Не следует выдавать зелёный канал TG за V без проверенного цветового преобразования. Нельзя подставлять яркость из каталога вместо измеренных значений.
- Для фазовой кривой и расчёта времени необходимо использовать совместимые шкалы времени; часы телескопа должны быть синхронизированы.
- Пересвет и неподтверждённая погрешность ограничивают пригодность данных независимо от красоты графика. Предел блеска — не точное измерение.
- `jackpot_track.mp3` по заявлению автора исходного репозитория создан им с помощью нейросети и распространяется под MIT. В GIF-демонстрации v1.6.0 звук не используется.

## 📚 Scientific References & Data Credits

### Algorithms & Astronomical Methods
* **Periodogram & False Alarm Probability:** Lomb, N. R. (1976), *Ap&SS*, 39, 447; Scargle, J. D. (1982), *ApJ*, 263, 835; Baluev, R. V. (2008), *MNRAS*, 385, 1279; VanderPlas, J. T. (2018), *ApJS*, 236, 16 ([arXiv:1703.09824](https://arxiv.org/abs/1703.09824)).
* **Airmass Calculation (`AMASS`):** Pickering, K. A. (2002), *DIO*, 12, 20; Kasten, F. & Young, A. T. (1989), *Applied Optics*, 28, 4735.
* **Astronomical Ephemeris & Coordinates:** Meeus, J. (1998), *Astronomical Algorithms* (2nd ed., Willmann-Bell).
* **Robust Outlier Statistics (`3σ MAD`):** Leys, C. et al. (2013), *Journal of Experimental Social Psychology*, 49, 764 (`σ = 1.4826 × MAD`).

### Data Sources & Services (Acknowledgements)
* **AAVSO (American Association of Variable Star Observers):** Variable Star Index ([VSX](https://www.aavso.org/vsx/)), Variable Star Plotter ([VSP](https://apps.aavso.org/vsp/)), AAVSO International Database ([AID](https://www.aavso.org/aavso-international-database-aid)), and AAVSO Target Tool API.
* **CDS, Strasbourg, France:** This application makes use of the [SIMBAD](https://simbad.cds.unistra.fr/simbad/) database and [VizieR](https://vizier.cds.unistra.fr/) catalog access tool, operated at CDS, Strasbourg.
* **Weather & Lunar Ephemeris:** [Open-Meteo](https://open-meteo.com/) Forecast & Geocoding API; [USNO Astronomical Applications](https://aa.usno.navy.mil/) API.

### Научные ссылки и благодарности (RU)
* **Алгоритмы:** периодограмма Ломба–Скаргла (Lomb 1976; Scargle 1982; VanderPlas 2018) и оценка значимости Baluev FAP (Baluev 2008); воздушная масса по Pickering (2002) и Kasten & Young (1989); астрономические эфемериды по Ж. Меёсу (*Astronomical Algorithms*); робастная статистика скользящего `3σ MAD` (`σ = 1.4826 × MAD`).
* **Источники данных:** [AAVSO](https://www.aavso.org/) (`VSX`, `VSP`, `AID`, `Target Tool API`), базы данных [CDS SIMBAD](https://simbad.cds.unistra.fr/simbad/) и [VizieR](https://vizier.cds.unistra.fr/) (Страсбург), погодный и геокодинговый сервис [Open-Meteo](https://open-meteo.com/), а также [USNO Astronomical Applications](https://aa.usno.navy.mil/).
