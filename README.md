# 🔭 Seestar AstroLab AAVSO (`v1.6.0`)

[![Build Status](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/actions/workflows/build.yml)
[![GitHub release](https://img.shields.io/github/v/release/CosmoBehemothych/Seestar-AstroLab-AAVSO?color=38bdf8&style=flat-square)](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.24402803-007ec6?style=flat-square)](https://doi.org/10.5281/zenodo.24402803)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6?style=flat-square)](#-getting-started-in-3-simple-steps)
[![Languages](https://img.shields.io/badge/Languages-8-10b981?style=flat-square)](#-languages--feedback)

> **Turn your ZWO Seestar into a stellar photometry laboratory.** Plan observations, measure raw FITS or inspect per-frame CSV, compare light curves and prepare scientifically eligible [AAVSO Extended](https://www.aavso.org/aavso-extended-file-format) reports, all in one guided workspace.
>
> **Scientific data first.** AstroLab prepares files locally; you decide whether to upload them through WebObs. Neither a saved file nor a journal entry proves AAVSO acceptance.

**[⬇️ v1.6.0 release and installer](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v1.6.0)** · **[🛡️ Verify SHA-256](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/download/v1.6.0/SHA256SUMS.txt)** · **[🇷🇺 Русская версия ниже](#-русская-версия-russian)**

---

## 🎬 Quick Demo: Photometry Lab, Target Radar & AAVSO Conversion

**v1.6.0 in action.** A silent, 20-second recording of the actual updated application interface: from Home and Target Radar to source selection, quality review, light curves and learning. The walkthrough uses an explicitly synthetic demonstration CSV series; no observations were submitted to AAVSO.

![Seestar AstroLab v1.6.0 — actual guided photometry workflow](screenshots/v160_conversion_demo.gif)

The recording is made from the same v1.6.0 application source used for the Windows candidate, rather than a design mockup. The calendar-dependent winter artwork is shown in this December recording.

## ✨ What's new in v1.6.0

- **One coherent workspace:** Home, Target Radar, a five-step observation flow, Light Curve Lab, My Observations, lessons and Settings.
- **Advanced tools are always available:** the separate interface-detail toggle is gone. Open PRO FITS directly, or select a FITS folder in the source-files step alongside per-frame CSV. The guided workflow still distinguishes Export to AAVSO, Lab-only and FITS photometry; a loaded source is preserved until the user accepts a replacement. The Target step now offers a confirmed clear-current-session action without resetting the observer profile or saved observation history. Scientific export requirements remain unchanged.
- **Seestar folder via Wi-Fi (Windows):** save the telescope’s local IP in Settings. When its `MyWorks` share is reachable, the Wi-Fi source button becomes available alongside the ordinary local-folder selector. Browse and choose the observation directory in the Windows picker; no manual USB-C copy is required. Local files and USB-C remain supported.
- **Catalogue selection:** distinguish the target, comparison (C) and independent check (K) stars. Select a candidate in the catalogue table and inspect it on the actual frame, replace a star and review recalculated results.
- **One measurement review:** a clear summary of frames read, measured, rejected/unmeasured and eligible, followed by individual frame reasons; inspect the precise frame without duplicating summary cards.
- **Scientific safeguards:** verified identity and calibration, separate photometric bands, honest uncertainty, upper limits not treated as exact magnitudes, and safeguards against invalid or saturated measurements.
- **Winter edition:** a restrained seasonal presentation from December 1 through January 15, with snow on all five observation steps and a one-time New Year greeting only when local midnight is actually observed in the running app. The seasonal display is automatic and respects the operating system's reduced-motion preference. No scientific calculation or observation is changed.

- **More reliable catalogue access:** direct desktop HTTPS requests to AAVSO VSX and SIMBAD, independent availability indicators, and honest partial/cached results.
- **FITS viewer and chart refinements:** synchronized image, annotations and frame index; click or drag horizontally on the linked chart to select a frame from the current series; bounded presentation-only stabilization; readable responsive check-star stability graph. Photometric measurements and export thresholds are not changed by display stabilization.
- **Observing conditions at a glance:** weather and lunar information on Home, without digging into Settings. Forecast and catalogue availability are shown separately.

---

## 🔬 Built-In Stellar Photometry Laboratory

| Tool | Purpose |
| :--- | :--- |
| Time and phase curves | Compare current, archived and other observers' points; select the visible sources and photometric series before analysis. Standard, differential and unknown-scale measurements are not silently mixed. |
| Weighted Lomb–Scargle | Estimate candidate periods and evaluate statistical significance when the input supports it; a candidate is not a confirmed period. |
| Phase folding | Examine the selected candidate, catalogue period or double period; keep different bands and incompatible measurement/time series separate. |
| Transit/eclipse diagnostics | Inspect individual dips and their timing, shape and depth; this is not a periodic BLS transit detector. |
| Diagnostics and audit | Review amplitude, dispersion, uncertainty, sample coverage and calculation details. Limits are not exact measurements. |
| PRO FITS | Aperture photometry on raw frames, catalogue star selection, frame view, tracking, and individual measurement quality evidence. |

## 🛡️ Data Quality, Anti-Saturation & Robust Statistics

1. **Identity:** aliases such as `W Ursae Majoris` and `W UMa` identify the same object only when supported by catalogue evidence. A manually selected or unverified object is not automatically a verified catalogue match.
2. **Photometry and calibration:** distinguish native green-channel TG from calibrated V. A catalogue magnitude is a reference, not a measured instrumental value. Comparison and independent check-star provenance must be respected.
3. **Saturation:** saturated frames cannot recover a reliable brightness. The scientific export quality gate excludes saturated or otherwise unsuitable measurements; a plotted point is not necessarily suitable for AAVSO.
4. **Uncertainty:** invalid or unsupported measurement uncertainty is not invented. Instrument gain/check-star evidence, frame quality, calibration and target identification matter.
5. **Robust statistics:** MAD-based screening helps identify anomalous frames. Real flares/eclipses require scientific judgement; a filtered chart is not permission to submit poor-quality observations.
6. **Archive and export:** local conversion and actual WebObs submission are separate events; journal statuses are based on local action/user confirmation. Verify the file before uploading and do not duplicate observations.

## 📡 Live AAVSO Target Radar & Personal Analytics

- Plan targets using observatory location, horizon, direction, telescope and observing conditions. The offline core list keeps planning available without a personal Target Tool API key.
- Public alerts and optional [AAVSO Target Tool API](https://targettool.aavso.org/TargetTool/api) expand the radar where available. Cached observations/campaigns and live responses have distinct statuses. A failed service must not be presented as current data.
- My Observations organizes local history by session and star. The separate submission journal distinguishes prepared files from user-reported transmission.
- The optional AID history token serves a separate observation-history API; it is not the Target Tool key and is not required simply to save a report.

---

## 🚀 Getting Started in 3 Simple Steps

1. When available, download the matching Windows installer and checksum from the [v1.6.0 release](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v1.6.0). Verify SHA-256 and keep a backup of your observations before upgrading. No separate Python installation is required.
2. Install over the familiar AstroLab path, choose your language, and launch the app. Follow the nine-step first-run guide. Advanced PRO FITS tools are already visible; choose the appropriate scientific mode for your observations.
3. Open **New Observation**: choose a star → load files → review quality → examine the curve → prepare export. The **Help and Learning** section contains the updated 21-part Getting Started guide and 8-part How to Read Light Curves guide.

### Connect Seestar over Wi-Fi (optional)

1. Put your Windows computer and telescope on the same local network. In the Seestar app, find the telescope’s local IP under Wi-Fi / Station Mode and save it under **Settings → Seestar · Wi-Fi connection** in AstroLab.
2. In the source-files step, **Seestar folder via Wi-Fi** remains unavailable until the application verifies the telescope’s `MyWorks` network share. Select it to open the Windows folder picker at the verified share; pick the required observation folder for CSV or FITS.
3. AstroLab reads the selected source without editing or controlling the telescope. If the share is unavailable, you can still choose an ordinary local folder or copy files via USB-C. Wi-Fi access does not bypass scientific quality checks or submit data to AAVSO.

## 📦 Versions & Download

| Version | Status | Highlights |
| :--- | :--- | :--- |
| **[v1.6.0](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v1.6.0)** | Stable release target; check release page for availability | Guided workspace, always-visible PRO tools, Wi-Fi source, raw FITS catalogue C/K, frame-level review, improved data validation, seasonal interface. |
| [v1.5.0](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v1.5.0) | Previous stable | Standalone laboratory, radar, CSV workflow and scientific controls. |
| [v1.4.0](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v1.4.0) | Previous public | Light-curve diagnostics and calibration warnings. |
| [v1.3.5](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v1.3.5) | Previous public | Target Tool integration. |
| [v1.3.1](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v1.3.1) | Previous public | Standalone Windows installer and quality checks. |

## 🔐 Security, Verification & Reproducible Builds

- Windows installer: `Seestar_AstroLab_Setup_v1.6.0.exe` · verify its exact checksum in the matching release asset `SHA256SUMS.txt`.
- Build evidence: [public Windows build workflow](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/actions/workflows/build.yml).

- Check source, Windows build results and the matching SHA-256 in the public release before installing. The installer is not commercially code-signed; do not treat the hash alone as a signature.
- [Build instructions](BUILD.md) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Code of Conduct](CODE_OF_CONDUCT.md)
- Academic citation for the existing project: [Zenodo DOI 10.5281/zenodo.24402803](https://doi.org/10.5281/zenodo.24402803). The DOI refers to the established project record; check the metadata for the exact archived version.

## 🌐 Languages & Feedback

English, Russian, Spanish, German, French, Chinese, Czech and Berber (Tamaziɣt; some strings have an explicit English fallback). The PRO interface includes updated multilingual controls; some translations may still use the stated fallback.

A star on GitHub, a bug report, honest feedback or telling other observers about AstroLab will greatly help the project develop.

**[Email the author](mailto:CosmoBehemothych@gmail.com)** · [Report an issue](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/issues) · [AAVSO](https://www.aavso.org/) · [Seestar](https://www.seestar.com/)

## 📸 Interface Gallery

Actual v1.6.0 screenshots captured in Chromium from the verified application source. Demo measurements are synthetic; external services were not contacted. The winter artwork is time-dependent.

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

**Seestar AstroLab AAVSO** помогает любителю астрономии пройти понятный путь от выбора переменной звезды до проверки данных перед отправкой в AAVSO. Программа не отправляет файл сама. Вы получаете локальный отчёт и при необходимости самостоятельно загружаете его через [WebObs](https://www.aavso.org/webobs).

### Что нового в v1.6.0

- Полноценный новый интерфейс: главная, радар, пять шагов нового наблюдения, Лаборатория, архив, обучение, настройки.
- Расширенные инструменты PRO FITS доступны сразу, без переключателя и дополнительной активации. Папку FITS можно выбрать на шаге исходных файлов вместе с покадровыми CSV. Научные режимы различаются, а при отмене выбора новая папка не заменяет загруженные данные. На вкладке «Цель» можно очистить текущую сессию после подтверждения, сохранив профиль и историю.
- Папка Seestar по Wi-Fi в Windows: укажите локальный IP телескопа в настройках. Кнопка выбора сетевой папки становится доступной после проверки `MyWorks`, рядом с обычным выбором папки. Подключать USB-C и вручную переносить файлы не обязательно; оба прежних варианта остаются доступны.
- В PRO можно выбрать опорную и независимую контрольную звезду из каталога, посмотреть её на кадре, заменить и пересчитать данные.
- Единый блок проверки результатов показывает число прочитанных, измеренных, отбракованных / неизмеренных и допущенных кадров, объясняет, почему исключены отдельные кадры и позволяет открыть именно тот кадр.
- Научная защита не заменяет неизвестные величины выдуманными числами. Предельный блеск не считается точным измерением; пересвет и непроверенная калибровка не становятся пригодными для науки по одной галочке.
- С 1 декабря по 15 января действует зимнее оформление. Снег есть на всех пяти шагах наблюдения. Новогоднее поздравление появляется один раз, если приложение действительно наблюдало местную полночь. Оформление включается автоматически, а системная настройка уменьшенной анимации учитывается. Измерения и формулы не изменяются.
- Радар получает данные VSX и SIMBAD по прямым HTTPS-запросам настольного приложения: статусы источников и частичные результаты отображаются отдельно.
- FITS-просмотрщик синхронизирует кадр, подписи и номер; нажатие и перетаскивание по связанному графику переключает реальные кадры текущей серии. Исправлен масштаб графика контрольной звезды. Визуальная стабилизация не меняет научные измерения.
- Погода и Луна доступны на главной странице.
- Обновлены переводы элементов PRO. Для некоторых неполных переводов предусмотрен английский вариант.

### Быстрый старт за 3 шага

1. После публикации скачайте установщик из [релиза v1.6.0](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v1.6.0), сверьте хэш SHA-256 и сохраните резервную копию данных перед обновлением.
2. Установите программу, выберите язык и пройдите знакомство из девяти практических шагов. PRO FITS доступен сразу; для своей задачи выберите подходящий научный режим.
3. Откройте «Новое наблюдение»: цель → файлы → проверка качества → кривая блеска → подготовка выгрузки. В разделе обучения доступны обновлённые 21 урок «С чего начать» и 8 уроков «Как читать графики».

### Как подключить Seestar по Wi-Fi (необязательно)

1. Компьютер с Windows и телескоп должны быть в одной локальной сети. В приложении Seestar найдите IP телескопа в настройках Wi-Fi / Station Mode и сохраните его в AstroLab: «Настройки → Seestar · подключение по Wi-Fi».
2. На шаге выбора файлов кнопка «Папка Seestar по Wi-Fi» остаётся недоступной до успешной проверки сетевой папки `MyWorks`. После проверки нажмите её и выберите нужную папку наблюдения в стандартном окне Windows для CSV или FITS.
3. AstroLab читает выбранные файлы, не изменяя данные и не управляя телескопом. Если папка недоступна, можно как прежде выбрать локальную папку или перенести файлы через USB-C. Подключение Wi-Fi не отменяет научную проверку и не отправляет наблюдения в AAVSO.

### Как мы защищаем научные наблюдения?

- Цветная матрица Seestar не превращает зелёный канал TG автоматически в стандартный V. Преобразование требует подтверждённой калибровки.
- Каталожная яркость — как гиря с известным весом; это опора для измерения, а не само новое измерение.
- Если звезда слабее предела 13m, мы не знаем, равна ли её яркость 13.1, 15 или 18m; точка с пределом не идёт в обычное среднее или поиск периода.
- Лаборатория анализирует выбранные видимые данные с разделением несовместимых полос и типов. Стандартные, дифференциальные измерения и точки с неизвестной шкалой не смешиваются автоматически. Кандидат на период не равен доказанному периоду.
- Файл, созданный локально, не означает, что AAVSO его приняла. История и журнал отправки показывают разные события.

### Безопасность и обратная связь

Установщик не имеет коммерческой цифровой подписи. Проверяйте хэш и происхождение файла. 
Звезда на GitHub, сообщение об ошибке, отзыв или рассказ о программе другим любителям астрономии **очень помогут нам** развивать проект.

[Написать автору](mailto:CosmoBehemothych@gmail.com) · [Сообщить об ошибке](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/issues) · [AAVSO](https://www.aavso.org/) · [Seestar](https://www.seestar.com/)

---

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

