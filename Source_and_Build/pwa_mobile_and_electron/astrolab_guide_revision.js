/* Approved alpha.12 educational revision: full 21+8 lessons, verified official sources,
 * owner-approved Seestar automation clarification (5/12/14), plus consistency on 7/8.
 * Seven complete locale bodies; current English technical fallback explicitly labeled in Tamazight.
 * All images other than the original cover are labelled teaching schematics, not UI screenshots or data.
 * Presentation only: no scientific engine, data, permission or validation state is modified.
 */
(function(){
'use strict';
const data = {
  "beginner": {
    "ru": [
      [
        "ВВЕДЕНИЕ",
        "От света звезды до научного наблюдения",
        "Фотометрия помогает изучать звёзды по изменениям их блеска. Этот курс объясняет, как выполнить измерение и понять, можно ли передать его учёным.",
        "Что вы узнаете: Как выбрать переменную звезду, подобрать выдержку и снять серию.",
        "Что понадобится: Seestar, исходные кадры или покадровые таблицы и AstroLab. Код AAVSO нужен для отправки.",
        "Что получится: Проверенное измерение с временем, полосой и оценкой погрешности. Отправка вручную, если данные пригодны."
      ],
      [
        "ЗАЧЕМ ЭТО НАУКЕ",
        "Зачем наблюдать переменные звёзды?",
        "Переменная звезда меняет видимый блеск со временем. По этим изменениям учёные узнают, что происходит внутри звезды или рядом с ней.",
        "Понять, как устроена звезда: Повторяющиеся изменения помогают исследовать пульсации, затмения в двойной системе и другие процессы.",
        "Не пропустить редкое событие: Внезапная вспышка может длиться недолго. Наблюдения помогают заметить её и вовремя направить другие телескопы.",
        "Заполнить пробелы в наблюдениях: Один телескоп не видит звезду постоянно. Из разных мест складывается длинный ряд, который может использоваться в научных статьях."
      ],
      [
        "ОСНОВЫ ФОТОМЕТРИИ",
        "Что измеряет фотометрия?",
        "Фотометрия измеряет видимый поток света от звезды в выбранной фотометрической полосе (цветовом диапазоне). Из него вычисляют её звёздную величину.",
        "MAG — видимый блеск: Чем меньше число MAG, тем ярче звезда. Разница в 1 звёздную величину соответствует примерно 2,512 раза по потоку света.",
        "MERR — погрешность измерения: Запись 8,00 ± 0,03m сообщает оценку блеска и её неопределённость. Малое число MERR само по себе не доказывает правильность.",
        "Фотометрическая полоса: Звезда излучает свет разных цветов. Фотометрия измеряет её блеск в определённом диапазоне света. Одна и та же звезда может иметь разные звёздные величины в разных полосах. Поэтому вместе с величиной записывают полосу и время наблюдения."
      ],
      [
        "AAVSO И КОД НАБЛЮДАТЕЛЯ",
        "Зачем нужна AAVSO и что такое OBSCODE?",
        "AAVSO — международная организация наблюдателей переменных звёзд, основана в 1911 году. Её архив AID хранит наблюдения для исследований.",
        "Ваш вклад в общий архив: Отдельные проверенные измерения из разных стран могут дополнять друг друга в научном архиве.",
        "OBSCODE — код автора наблюдений: Создайте учётную запись AAVSO и запросите код наблюдателя. Он связывает данные с вашим профилем.",
        "Где ввести код: В AstroLab откройте «Настройки» → профиль наблюдателя или шаг «Цель». Введите присвоенный код."
      ],
      [
        "ПОДГОТОВКА SEESTAR",
        "Что нужно сделать перед съёмкой?",
        "Seestar сам выполняет наведение и автоматическую фокусировку по команде. Вам не нужно вручную управлять этими процедурами.",
        "Выберите цель: В AstroLab подберите звезду, место наблюдения и ориентир выдержки.",
        "Начните наблюдение: Откройте цель в Seestar и режим Photometry. Телескоп выполнит автоматическое наведение; при необходимости запустите автофокус AF.",
        "Выберите звезду: После анализа поля укажите нужную звезду и включите запись измерений (Start Logging)."
      ],
      [
        "ВЫБОР ЦЕЛИ",
        "Как выбрать звезду в Радаре AstroLab?",
        "Радар помогает подобрать возможные цели для вашего телескопа и площадки. Это планирование, а не подтверждение идентичности звезды.",
        "Сначала телескоп: Выберите модель и место; проверьте условия неба.",
        "Два фильтра видимости: «Видимые в моём городе» — цели, достигающие высоты 20° и выше для площадки. «Над горизонтом сейчас» — высота от 15° в данный момент.",
        "Что искать в карточке: RA/Dec J2000, блеск, выдержку и риск пересвета. Фильтры не учитывают стены и облака; сверяйте координаты и имя с официальным каталогом."
      ],
      [
        "СЪЁМКА",
        "Как снять серию наблюдений?",
        "Кривая блеска состоит из последовательных измерений одной звезды. Важно получить достаточно измерений с правильным временем.",
        "Выберите цель: Перейдите к звезде в Seestar, включите Photometry и укажите нужную звезду после анализа поля.",
        "Начните запись: Нажмите Start Logging. Seestar будет автоматически измерять и сохранять результаты. Используйте подходящую выдержку; 10 секунд не подходят автоматически каждой звезде.",
        "Дождитесь серии: Продолжительность и частота наблюдения зависят от типа звезды и кампании. После съёмки проверьте качество в AstroLab."
      ],
      [
        "ЭКСПОРТ ИСХОДНИКОВ",
        "Где найти файлы звезды на Seestar?",
        "Для научной проверки AstroLab нужны исходные данные измерений. Seestar автоматически создаёт папку объекта; вручную создавать её не нужно.",
        "Подключите телескоп по USB-C или Wi-Fi: для Wi-Fi введите IP Seestar в настройках AstroLab. На шаге 2, если устройство доступно, нажмите «Папка Seestar по Wi-Fi».",
        "Найдите готовую папку: MyWorks/<Звезда>_sub. В ней ищите покадровые CSV и исходные FITS, если включено их сохранение.",
        "Не отправляйте сырой CSV: Покадровый CSV Seestar и AAVSO Extended имеют разные поля. После съёмки выберите существующую папку в AstroLab."
      ],
      [
        "НОВОЕ НАБЛЮДЕНИЕ",
        "Как пройти пять шагов AstroLab?",
        "Начните с подтверждения цели, затем загрузите исходники. Программа проверяет измерения, а не просто переименовывает CSV.",
        "1–2. Цель и файлы: Введите код наблюдателя и звезду, загрузите каталог. Выберите папку с исходниками в подходящем режиме.",
        "3–4. Качество и графики: Проверьте измерения, MERR, полосу, соответствие цели и причины отказа. Изучите сравнение графиков.",
        "5. Экспорт: Подготовьте AAVSO Extended только при допустимых данных. Лаборатория даёт исследовать неподтверждённые точки отдельно."
      ],
      [
        "WEBObs",
        "Как отправить наблюдения в AAVSO?",
        "Сохранённый файл ещё не передан в AAVSO. Отправка выполняется отдельно, в браузере, самим наблюдателем.",
        "Подготовьте файл: На шаге «Экспорт» создайте допустимый AAVSO Extended. Сохраните его на компьютере.",
        "Откройте WebObs 2.0: Войдите в AAVSO, выберите файл, проверьте результат первичной проверки и только затем подтвердите отправку достоверных данных.",
        "Отметьте фактический статус: В локальном журнале укажите, отправляли ли вы файл. Подтверждение приёма проверяется в AAVSO; локальная отметка не заменяет его."
      ],
      [
        "ТИПИЧНЫЕ ОШИБКИ",
        "Какие ошибки делают измерения ненадёжными?",
        "Если важное условие не выполнено, измерение лучше оставить для изучения или переснять. Никакой один показатель сам по себе не доказывает научную пригодность.",
        "Цель и формат: Неверное имя или координаты, ошибочный OBSCODE и сырой CSV приводят к неправильной атрибуции или отклонению файла.",
        "Пересвет и калибровка: Переполненный пиксель теряет информацию. Без подтверждённых сравнений нельзя надёжно определить абсолютный блеск.",
        "Погрешность и дубли: Отсутствующую погрешность нельзя придумывать. Не отправляйте те же данные дважды и не подгоняйте кривую под ожидаемую."
      ],
      [
        "ПЕРВОЕ НАБЛЮДЕНИЕ",
        "Практическое задание: одна звезда, одна серия",
        "Начните с хорошо изученной звезды, подходящей для вашего Seestar. Цель — понять результат, а не любой ценой получить файл.",
        "Выберите звезду: В AstroLab подберите цель и ориентир выдержки. Уточните требования подходящей кампании.",
        "Запустите наблюдение: В Seestar включите Photometry, выберите звезду и начните запись измерений. Seestar сам создаст и заполнит папку MyWorks/<Звезда>_sub; при съёмке выбирать или создавать папку не нужно.",
        "Откройте результат: После съёмки выберите готовую папку в AstroLab и проверьте измерения. Подготовьте файл лишь при подтверждённом качестве."
      ],
      [
        "ДО СЪЁМКИ • ВЫДЕРЖКА",
        "Как оценить подходящую выдержку?",
        "Слишком короткая выдержка может дать слабый сигнал. Слишком длинная может пересветить звезду. Радар помогает выбрать начальный диапазон, но решает пробный кадр.",
        "Укажите реальные условия: Модель Seestar, засветка Bortle (например, B2 — очень тёмно, B5 — пригород, B8 — яркий город), высота цели и FWHM (ширина изображения звезды).",
        "Читайте рекомендацию: SNR показывает отношение полезного сигнала к шуму. Выдержка и SNR в радаре — расчёт, не измерение этой ночи.",
        "Подтвердите кадром: Если сигнал мал — рассмотрите большую выдержку. При пересвете сократите её. Проверяйте и цель, и пригодные сравнения."
      ],
      [
        "НАСТРОЙКИ ТЕЛЕСКОПА",
        "Что Seestar делает автоматически?",
        "Seestar автоматически выполняет наведение, фокусировку по команде и запись данных. AstroLab проверяет пригодность полученных измерений.",
        "Запустите фотометрию: Выберите нужную звезду и начните запись. Не нужно вручную создавать папку или выставлять параметры автоматического наведения.",
        "Исходники для PRO: Если нужны покадровые FITS, проверьте, включено ли сохранение отдельных кадров (Save Each Frame). Seestar запишет их сам.",
        "Проверка в AstroLab: Проверьте пересвет и полосу. Зелёный канал под IRCUT — TG без подтверждённой трансформации; автоматически считать его V нельзя."
      ],
      [
        "ВЫБОР РЕЖИМА",
        "Какой режим выбрать для исходных данных?",
        "Режим зависит от того, какие исходники вы сохранили и что хотите получить. Переключение режима не превращает сомнительное измерение в надёжное.",
        "Экспорт в AAVSO: Выберите папку покадровых CSV, если используете родную фотометрию Seestar. AstroLab проверит каждую строку.",
        "PRO: FITS-фотометрия: Измеряйте исходные FITS. Если CSV нет, используйте «Без CSV (только FITS)»; проверьте каталожную идентификацию и качество.",
        "Только лаборатория: Изучайте итоговый CSV или данные, не удовлетворяющие условиям научной выгрузки. Это не готовый отчёт AAVSO."
      ],
      [
        "ПОЧЕМУ НУЖНА ПАПКА _SUB",
        "Что даёт анализ отдельных кадров?",
        "В сводном CSV часть информации уже потеряна. Покадровые данные позволяют проверить, какой кадр и какие звёзды повлияли на результат.",
        "Реальный исторический пример: W UMa, Seestar S30 Pro, 16.11.2026: пересчёт покадровых сравнений изменил оценку примерно на 0,39 mag. Это не доказательство истинного блеска.",
        "Почему FITS важны: По CSV можно заметить подозрительные остатки. По исходному FITS можно проверить пик ADU и насыщение матрицы.",
        "Пересвет не исправляется: В той серии 113 кадрам был назначен риск/признак пересвета цели; 77 оценок доступны для Лаборатории, 0 для научного экспорта."
      ],
      [
        "ПРОВЕРКА КАЧЕСТВА",
        "Что делать, если программа предупреждает?",
        "Предупреждение объясняет, почему одно или несколько измерений требуют проверки. Посмотрите причины, чтобы понять, что можно исправить, а что уже потеряно при съёмке.",
        "Прочитано / измерено / допустимо: Это три разные цифры. Например, 113 прочитано, 77 измерено, 0 допустимо — не значит 77 научных замеров.",
        "Сравнения C и контроль K: PRO подбирает подходящие каталожные звёзды и показывает причины отказа. Проверьте кандидатов; не требуется самостоятельно измерять настройки сенсора.",
        "Не скрывайте физику: При пересвете снимите с меньшей выдержкой в следующий раз. Не исключайте необычную точку без проверки кадра; непроверенное оставьте в Лаборатории."
      ],
      [
        "ЛАБОРАТОРИЯ",
        "Как читать кривую блеска AstroLab?",
        "Кривая показывает изменение блеска по времени. Смотрите сначала на оси и легенду, затем на фильтры и отдельные измерения.",
        "Вертикаль и горизонталь: Меньший MAG выше и ярче. Внизу время JD или часы, либо фаза, если включён период.",
        "Три источника: Оранжевый — текущая серия, зелёный — локальные прошлые данные, синий — другие наблюдатели AAVSO. Проверяйте легенду конкретного графика.",
        "Сопоставляйте подходящие данные: Выберите нужную полосу. Совпадение графиков помогает ориентироваться, но не гарантирует научную точность."
      ],
      [
        "ИНСТРУМЕНТЫ ГРАФИКА",
        "Что делают масштаб, фильтры и усреднение?",
        "Масштаб меняет вид графика, фильтры — выбранные точки анализа. Усреднение и 3σ помогают исследовать график. Исходные кадры остаются прежними.",
        "Масштаб и период AAVSO: Масштаб X / высота Y меняют отображение; период AAVSO выбирает окно архива; ось X — формат времени.",
        "Полоса: TG только TG, V только V, B только B. «Все» — визуальный обзор; не смешивайте разные полосы в один научный ряд.",
        "Усреднение и 3σ: 3σ и усреднение могут скрыть короткое событие. Если предложен фильтр TG + 3σ, он включает 3σ и выбирает TG из «Все», когда доступно. Сравните с исходными точками."
      ],
      [
        "АНАЛИЗ И ФАЗА",
        "Как найти повторяющийся ритм звезды?",
        "Период — предполагаемый интервал повторения изменений блеска. Для надёжного вывода нужны совместимые измерения и достаточное покрытие циклов.",
        "Автоанализ: Анализируются выбранные видимые ряды, только совместимые измерения. Предельный блеск не является точным измерением.",
        "Фаза и ×2 P: Фаза складывает наблюдения по периоду; ×2 P проверяет альтернативу, например при двух затмениях. Это не доказательство правильного периода.",
        "Расчёт и справка: В «Расчёте» смотрите число точек и период; сверьте с VSX и другими ночами. «Справка» — курс графиков, «Мои наблюдения» — архив."
      ],
      [
        "МАТЕМАТИКА ПРОСТЫМИ СЛОВАМИ",
        "Какие четыре идеи лежат в основе расчётов?",
        "Формулы помогают оценивать свет, шум и повторение изменений. Они работают с подходящими входными данными и имеют ограничения.",
        "SNR — сигнал и шум: При SNR=100 фотонная оценка случайной ошибки σ≈1,0857/100≈0,011 mag. Ошибки калибровки этим не исчезают.",
        "Шкала Погсона: Δm=−2,5·log10(F₁/F₂). На 1 mag свет отличается в 2,512 раза; на 5 mag — в 100 раз.",
        "Фаза и MAD: Фаза φ=((JD−T₀)/P) mod 1 складывает циклы. MAD описывает разброс; алгоритм 3σ может отметить необычное, но не знает его физической причины."
      ]
    ],
    "en": [
      [
        "INTRODUCTION",
        "From starlight to a scientific observation",
        "Photometry helps us study stars through changes in their brightness. This course explains how to measure a star and assess whether the result is suitable for research.",
        "What you will learn: Choose a variable star, select an exposure and record a series.",
        "What you need: Seestar, original frames or per-frame tables, and AstroLab. An AAVSO observer code is needed to submit.",
        "What you will obtain: A checked measurement with time, band and estimated uncertainty. Submit suitable data manually."
      ],
      [
        "WHY OBSERVE?",
        "Why observe variable stars?",
        "A variable star changes apparent brightness over time. These changes tell researchers what happens inside or near the star.",
        "Understand the star: Repeating changes reveal pulsations, binary eclipses and other processes.",
        "Catch rare events: A sudden outburst may be brief. Observations help detect it and alert other telescopes.",
        "Fill gaps: No telescope sees a star continuously. Observations from many places form long records that can support research."
      ],
      [
        "PHOTOMETRY BASICS",
        "What does photometry measure?",
        "Photometry measures apparent light flux in a selected photometric band (wavelength range), from which stellar magnitude is calculated.",
        "MAG — apparent brightness: A smaller magnitude means a brighter star. One magnitude corresponds to a flux ratio of about 2.512.",
        "MERR — uncertainty: 8.00 ± 0.03 mag gives a magnitude and estimated uncertainty. A small uncertainty alone does not establish accuracy.",
        "Photometric passband: A star emits light of different colours. Photometry measures its brightness over a particular range of light. The same star may have different magnitudes in different passbands. Therefore the passband and observation time are recorded with the magnitude."
      ],
      [
        "AAVSO AND OBSERVER CODE",
        "Why AAVSO and what is OBSCODE?",
        "AAVSO is an international variable-star observing organization founded in 1911. Its AID archive stores observations for research.",
        "Contribute to the archive: Checked measurements from different countries can complement each other.",
        "OBSCODE — observer ID: Create an AAVSO account and request an observer code linking observations to your profile.",
        "Where to enter it: Open Settings → observer profile or the Target step in AstroLab, then enter the assigned code."
      ],
      [
        "PREPARING SEESTAR",
        "What do I need to do before observing?",
        "Seestar performs pointing and autofocus when commanded. You do not need to control these procedures manually.",
        "Choose a target: In AstroLab select the star, observing site and suggested starting exposure.",
        "Start observing: Open the target in Seestar and select Photometry. The telescope points automatically; if needed, start autofocus (AF).",
        "Select the star: After the field has been analyzed, select the desired star and enable measurement recording (Start Logging)."
      ],
      [
        "CHOOSING A TARGET",
        "How do I choose a star in AstroLab Radar?",
        "Radar suggests possible targets for your telescope and site. This is planning, not confirmation of the star’s identity.",
        "Telescope first: Select model and site, and check sky conditions.",
        "Two visibility filters: Visible in my city means targets reaching 20° or more at the site; Above horizon now means altitude of at least 15° now.",
        "Read the target card: RA/Dec J2000, brightness, exposure and saturation risk. Filters cannot account for walls or clouds; check coordinates and name in the official catalogue."
      ],
      [
        "OBSERVING",
        "How do I record an observing series?",
        "A light curve consists of consecutive measurements of one star. Obtain enough measurements with the correct times.",
        "Select the target: Go to the star in Seestar, enable Photometry and select the desired star after field analysis.",
        "Start recording: Press Start Logging. Seestar measures and saves results automatically. Use a suitable exposure; 10 seconds is not suitable for every star.",
        "Wait for the series: Duration and cadence depend on the star type and campaign. After observing, check quality in AstroLab."
      ],
      [
        "ORIGINAL FILES",
        "Where are the star’s Seestar files?",
        "AstroLab needs original measurement data for scientific checks. Seestar automatically creates the object folder; no manual creation is needed.",
        "Connect via USB-C or Wi-Fi: for Wi-Fi, enter the Seestar IP address in AstroLab Settings. In Step 2, if the telescope is available, click “Seestar folder via Wi-Fi”.",
        "Find the existing folder: MyWorks/<Star>_sub. Look for per-frame CSVs and raw FITS if their saving is enabled.",
        "Do not submit raw CSV: Seestar per-frame CSV and AAVSO Extended have different fields. After observing, select the existing folder in AstroLab."
      ],
      [
        "NEW OBSERVATION",
        "How do I complete AstroLab’s five steps?",
        "Start by confirming the target, then load the original files. The program checks measurements rather than simply renaming CSV files.",
        "1–2. Target and files: Enter observer code and star, load the catalogue, and select the original folder in the appropriate mode.",
        "3–4. Quality and curves: Check measurements, MERR, band, identity and rejection reasons. Examine the plotted curves.",
        "5. Export: Prepare AAVSO Extended only for eligible data. The laboratory lets you investigate unconfirmed points separately."
      ],
      [
        "WEBOBS",
        "How do I submit observations to AAVSO?",
        "A saved file has not yet been submitted. The observer submits it separately in a browser.",
        "Prepare the file: At Export, create an eligible AAVSO Extended file and save it to your computer.",
        "Open WebObs 2.0: Sign in, choose the file, check initial validation, and only then confirm submission of reliable data.",
        "Record the actual status: Mark whether you submitted in the local journal. AAVSO acceptance is verified in AAVSO; a local mark does not replace it."
      ],
      [
        "COMMON MISTAKES",
        "Which mistakes make measurements unreliable?",
        "When an essential condition is unmet, keep measurements for investigation or repeat the observation. No single indicator proves scientific suitability.",
        "Target and format: Wrong name or coordinates, incorrect OBSCODE and raw CSV can cause misattribution or file rejection.",
        "Saturation and calibration: An overloaded pixel loses information. Without verified comparisons, absolute brightness cannot be reliably determined.",
        "Uncertainty and duplicates: Never invent missing uncertainties. Do not submit the same data twice or adjust the curve to match expectations."
      ],
      [
        "FIRST OBSERVATION",
        "Practice: one star, one series",
        "Start with a well-studied star suited to your Seestar. The objective is to understand the result, not obtain an export at any cost.",
        "Choose a star: In AstroLab select a target and suggested exposure. Check the requirements of a suitable campaign.",
        "Start observing: In Seestar enable Photometry, select the star and start recording. Seestar automatically creates and fills MyWorks/<Star>_sub; you do not need to select or create a folder during observing.",
        "Open the result: After observing, select the existing folder in AstroLab and check the measurements. Prepare a file only if quality is confirmed."
      ],
      [
        "BEFORE OBSERVING • EXPOSURE",
        "How do I estimate a suitable exposure?",
        "Too short an exposure can give weak signal; too long can saturate the star. Radar suggests a starting range, but a trial frame is decisive.",
        "Enter real conditions: Model, Bortle light pollution (B2 dark, B5 suburban, B8 bright urban), target altitude and FWHM (star-image width).",
        "Read the recommendation: SNR is signal-to-noise ratio. Radar’s exposure and SNR are estimates, not measurements of this night.",
        "Verify with a frame: If signal is low, consider longer exposure. If saturated, shorten it. Check target and suitable comparisons."
      ],
      [
        "TELESCOPE SETTINGS",
        "What does Seestar do automatically?",
        "Seestar automatically points, focuses when commanded and records data. AstroLab checks the suitability of the resulting measurements.",
        "Start photometry: Select the desired star and start recording. You do not need to manually create a folder or configure the automatic pointing parameters.",
        "Original files for PRO: If you need per-frame FITS, check whether Save Each Frame is enabled. Seestar writes them automatically.",
        "Check in AstroLab: Check saturation and band. Green channel with IRCUT is TG without a verified transformation; it cannot automatically be treated as V."
      ],
      [
        "CHOOSING A MODE",
        "Which mode is appropriate for the original data?",
        "Choose a mode according to saved files and your goal. Switching mode does not turn questionable measurements into reliable data.",
        "Export to AAVSO: Select per-frame CSV folder when using Seestar native photometry. AstroLab checks every row.",
        "PRO FITS photometry: Measure raw FITS. With no CSV, use Without CSV (FITS only); check catalogue identity and quality.",
        "Laboratory only: Explore summary CSV or data that do not meet scientific export conditions. It is not a ready AAVSO report."
      ],
      [
        "WHY THE _SUB FOLDER?",
        "What does analyzing individual frames reveal?",
        "Summary CSV has already lost some information. Per-frame data reveal which frames and stars influenced a result.",
        "Historical example: W UMa, Seestar S30 Pro, 16 Nov 2026: recalculating frame comparisons changed the estimate by about 0.39 mag. This is not proof of true brightness.",
        "Why FITS matters: CSV can reveal suspicious residuals; original FITS lets you check peak ADU and sensor saturation.",
        "Saturation cannot be corrected: In that series 113 target frames were marked with saturation risk/evidence; 77 estimates were available for the Lab, zero for scientific export."
      ],
      [
        "QUALITY CHECK",
        "What should I do when a warning appears?",
        "Warnings explain why measurements require checking. Read the reasons to learn what can be fixed and what was already lost during acquisition.",
        "Read / measured / eligible: These are different counts. For example, 113 read, 77 measured, zero eligible does not mean 77 scientific observations.",
        "Comparisons C and check K: PRO selects suitable catalogue stars and explains rejections. Review candidates; you do not need to measure the sensor settings yourself.",
        "Respect the physics: If saturated, use less exposure next time. Do not discard unusual points without checking frames; leave unverified results in the Lab."
      ],
      [
        "LABORATORY",
        "How do I read an AstroLab light curve?",
        "A light curve shows brightness over time. Read the axes and legend first, then filters and individual measurements.",
        "Vertical and horizontal axes: Smaller MAG is higher and brighter. The horizontal axis is JD/time, or phase if enabled.",
        "Three sources: Orange is current series, green is local history, blue is other AAVSO observers. Check the actual legend.",
        "Compare suitable data: Select the appropriate band. Similar curves provide context, not a guarantee of scientific accuracy."
      ],
      [
        "CHART TOOLS",
        "What do zoom, filters and averaging do?",
        "Zoom changes the view; filters change selected analysis points. Averaging and 3σ help investigate curves. Original frames remain unchanged.",
        "Zoom and AAVSO interval: X scale/Y height change display; AAVSO interval selects archive window; X axis chooses time format.",
        "Band: TG only TG, V only V, B only B. All is a visual overview; do not combine different bands into one scientific series.",
        "Averaging and 3σ: Both can obscure short events. If offered, TG + 3σ activates 3σ and selects TG from All when available. Compare with original points."
      ],
      [
        "ANALYSIS AND PHASE",
        "How do I find a star’s repeating pattern?",
        "Period is a proposed interval between repeating brightness changes. Reliable conclusions require compatible data and sufficient cycle coverage.",
        "Autoanalysis: Analyze selected visible compatible measurements only. Limiting magnitude is not an exact measurement.",
        "Phase and ×2 P: Phase folds data using a period; ×2 P tests an alternative such as two eclipses. This does not prove the period.",
        "Calculation and help: Check point count and period in Calculation; compare with VSX and other nights. Help opens the chart course; My observations contains history."
      ],
      [
        "MATHEMATICS IN PLAIN LANGUAGE",
        "Which four ideas underpin the calculations?",
        "Formulas help estimate light, noise and repeating changes. They require appropriate input and have limits.",
        "SNR — signal and noise: At SNR=100, random photon uncertainty is σ≈1.0857/100≈0.011 mag. Calibration errors do not disappear.",
        "Pogson scale: Δm=−2.5·log10(F₁/F₂). One magnitude means a factor of 2.512 in flux; five means 100.",
        "Phase and MAD: Phase φ=((JD−T₀)/P) mod 1 folds cycles. MAD describes spread; 3σ can flag an unusual value without knowing its physical cause."
      ]
    ],
    "es": [
      [
        "INTRODUCCIÓN",
        "De la luz estelar a una observación científica",
        "La fotometría permite estudiar las estrellas mediante sus cambios de brillo. Este curso explica cómo medir y evaluar si el resultado sirve para la investigación.",
        "Qué aprenderá: Elegir una estrella variable, ajustar la exposición y registrar una serie.",
        "Qué necesita: Seestar, imágenes originales o tablas por fotograma y AstroLab. Para enviar datos necesita un código de observador AAVSO.",
        "Qué obtendrá: Una medición comprobada con hora, banda e incertidumbre estimada. Envíe manualmente los datos aptos."
      ],
      [
        "¿POR QUÉ OBSERVAR?",
        "¿Por qué observar estrellas variables?",
        "Una estrella variable cambia su brillo aparente con el tiempo. Estos cambios revelan procesos dentro de la estrella o en sus proximidades.",
        "Comprender la estrella: Los cambios repetidos permiten estudiar pulsaciones, eclipses binarios y otros procesos.",
        "Detectar sucesos raros: Un estallido puede durar poco. Las observaciones ayudan a detectarlo y avisar a otros telescopios.",
        "Completar las lagunas: Ningún telescopio observa una estrella continuamente. Las mediciones de distintos lugares forman series útiles para la investigación."
      ],
      [
        "FUNDAMENTOS DE FOTOMETRÍA",
        "¿Qué mide la fotometría?",
        "La fotometría mide el flujo luminoso aparente en una banda fotométrica (intervalo de longitudes de onda); de él se calcula la magnitud estelar.",
        "MAG — brillo aparente: Una magnitud menor significa una estrella más brillante. Una magnitud equivale a una razón de flujo de aproximadamente 2,512.",
        "MERR — incertidumbre: 8,00 ± 0,03 mag expresa magnitud e incertidumbre estimada. Una incertidumbre pequeña no garantiza exactitud.",
        "Banda fotométrica: Una estrella emite luz de distintos colores. La fotometría mide su brillo en un intervalo de luz determinado. La misma estrella puede tener magnitudes diferentes en distintas bandas. Por eso se registran la banda y el momento de la observación junto con la magnitud."
      ],
      [
        "AAVSO Y CÓDIGO DE OBSERVADOR",
        "¿Para qué sirve AAVSO y qué es OBSCODE?",
        "AAVSO es una organización internacional de observadores de estrellas variables fundada en 1911. Su archivo AID guarda observaciones para la investigación.",
        "Contribuir al archivo: Mediciones verificadas de diferentes países pueden complementarse.",
        "OBSCODE — identificador del observador: Cree una cuenta AAVSO y solicite un código que vincule los datos a su perfil.",
        "Dónde introducirlo: Abra Ajustes → perfil del observador o el paso Objetivo en AstroLab; introduzca el código asignado."
      ],
      [
        "PREPARACIÓN DE SEESTAR",
        "¿Qué necesito hacer antes de observar?",
        "Seestar realiza el apuntado y el autoenfoque cuando se le da la orden. No necesita controlar estos procedimientos manualmente.",
        "Elija un objetivo: En AstroLab seleccione estrella, lugar de observación y exposición inicial orientativa.",
        "Inicie la observación: Abra el objetivo en Seestar y el modo Photometry. El telescopio apunta automáticamente; si hace falta, inicie el autoenfoque AF.",
        "Seleccione la estrella: Tras analizar el campo, seleccione la estrella deseada y active el registro de mediciones (Start Logging)."
      ],
      [
        "ELEGIR OBJETIVO",
        "¿Cómo elijo una estrella en el radar de AstroLab?",
        "El radar propone objetivos para su telescopio y ubicación. Sirve para planificar, no confirma por sí solo la identidad de la estrella.",
        "Primero el telescopio: Seleccione modelo y lugar; compruebe el cielo.",
        "Dos filtros de visibilidad: Visibles en mi ciudad son objetivos que alcanzan 20° o más en ese lugar; Sobre el horizonte ahora significa una altura actual de al menos 15°.",
        "Leer la ficha: RA/Dec J2000, brillo, exposición y riesgo de saturación. Los filtros no contemplan muros o nubes; compruebe coordenadas y nombre en el catálogo oficial."
      ],
      [
        "OBSERVACIÓN",
        "¿Cómo registro una serie de observación?",
        "Una curva de luz consta de mediciones consecutivas de una estrella. Obtenga suficientes mediciones con las horas correctas.",
        "Seleccione el objetivo: Vaya a la estrella en Seestar, active Photometry y seleccione la estrella deseada tras analizar el campo.",
        "Inicie el registro: Pulse Start Logging. Seestar mide y guarda resultados automáticamente. Use una exposición adecuada; diez segundos no sirven para todas las estrellas.",
        "Espere la serie: La duración y cadencia dependen del tipo de estrella y campaña. Después de observar, revise la calidad en AstroLab."
      ],
      [
        "ARCHIVOS ORIGINALES",
        "¿Dónde están los archivos de la estrella en Seestar?",
        "AstroLab necesita datos originales para comprobar la calidad científica. Seestar crea automáticamente la carpeta del objeto; no hay que crearla manualmente.",
        "Conecte el telescopio por USB-C o Wi-Fi: para Wi-Fi, introduzca la IP de Seestar en Ajustes de AstroLab. En el paso 2, si está disponible, pulse «Carpeta Seestar por Wi-Fi».",
        "Localice la carpeta existente: MyWorks/<Estrella>_sub. Busque CSV por fotograma y FITS originales si se habilitó su guardado.",
        "No envíe CSV bruto: El CSV por fotograma de Seestar y AAVSO Extended tienen campos distintos. Tras observar, seleccione la carpeta existente en AstroLab."
      ],
      [
        "NUEVA OBSERVACIÓN",
        "¿Cómo completo los cinco pasos de AstroLab?",
        "Confirme primero el objetivo y luego cargue los originales. El programa comprueba mediciones, no se limita a renombrar CSV.",
        "1–2. Objetivo y archivos: Introduzca código y estrella, cargue el catálogo y seleccione la carpeta original en el modo adecuado.",
        "3–4. Calidad y curvas: Compruebe mediciones, MERR, banda, identidad y motivos de rechazo. Examine las curvas.",
        "5. Exportación: Prepare AAVSO Extended solo con datos aptos. El laboratorio permite investigar aparte los puntos sin confirmar."
      ],
      [
        "WEBOBS",
        "¿Cómo envío observaciones a AAVSO?",
        "Guardar un archivo no equivale a enviarlo. El propio observador lo envía por separado en un navegador.",
        "Prepare el archivo: En Exportación, cree un AAVSO Extended apto y guárdelo.",
        "Abra WebObs 2.0: Inicie sesión, seleccione el archivo, revise la validación inicial y solo después confirme el envío de datos fiables.",
        "Registre el estado real: Marque si lo envió en el diario local. La aceptación se comprueba en AAVSO; una marca local no la sustituye."
      ],
      [
        "ERRORES FRECUENTES",
        "¿Qué errores hacen poco fiables las mediciones?",
        "Si una condición esencial no se cumple, conserve las mediciones para investigar o repita la observación. Ningún indicador aislado prueba la validez científica.",
        "Objetivo y formato: Nombre o coordenadas erróneos, OBSCODE incorrecto y CSV bruto pueden provocar atribuciones erróneas o rechazo.",
        "Saturación y calibración: Un píxel saturado pierde información. Sin comparaciones verificadas no se determina con fiabilidad el brillo absoluto.",
        "Incertidumbre y duplicados: No invente incertidumbres. No envíe los mismos datos dos veces ni ajuste la curva a lo esperado."
      ],
      [
        "PRIMERA OBSERVACIÓN",
        "Práctica: una estrella, una serie",
        "Comience con una estrella bien estudiada y adecuada para Seestar. El objetivo es entender el resultado, no obtener un archivo a cualquier precio.",
        "Elija una estrella: En AstroLab seleccione objetivo y exposición orientativa. Consulte los requisitos de una campaña adecuada.",
        "Inicie la observación: En Seestar active Photometry, elija la estrella e inicie el registro. Seestar crea y llena automáticamente MyWorks/<Estrella>_sub; no hay que seleccionar ni crear una carpeta durante la observación.",
        "Abra el resultado: Tras observar, seleccione la carpeta existente en AstroLab y compruebe mediciones. Prepare un archivo solo si confirma la calidad."
      ],
      [
        "ANTES DE OBSERVAR • EXPOSICIÓN",
        "¿Cómo estimo una exposición adecuada?",
        "Una exposición corta puede dar señal débil; una larga puede saturar. El radar propone un intervalo inicial, pero la imagen de prueba es decisiva.",
        "Introduzca condiciones reales: Modelo, contaminación lumínica Bortle (B2 oscuro, B5 suburbano, B8 ciudad brillante), altura y FWHM (anchura de la imagen estelar).",
        "Lea la recomendación: SNR es la relación señal/ruido. Exposición y SNR del radar son estimaciones, no mediciones de esa noche.",
        "Compruebe con una imagen: Si falta señal, considere una exposición mayor; si hay saturación, redúzcala. Compruebe objetivo y comparaciones aptas."
      ],
      [
        "AJUSTES DEL TELESCOPIO",
        "¿Qué hace Seestar automáticamente?",
        "Seestar apunta automáticamente, enfoca cuando recibe la orden y registra datos. AstroLab comprueba si las mediciones son aptas.",
        "Inicie la fotometría: Seleccione la estrella deseada y empiece a registrar. No necesita crear una carpeta manualmente ni configurar los parámetros de apuntado automático.",
        "Originales para PRO: Si necesita FITS por fotograma, compruebe si está habilitado Save Each Frame. Seestar los registra automáticamente.",
        "Compruebe en AstroLab: Revise saturación y banda. El canal verde con IRCUT es TG sin transformación verificada; no puede considerarse V automáticamente."
      ],
      [
        "ELEGIR MODO",
        "¿Qué modo corresponde a los datos originales?",
        "El modo depende de los archivos guardados y de su objetivo. Cambiarlo no convierte una medición dudosa en fiable.",
        "Exportación a AAVSO: Seleccione la carpeta CSV por fotograma para fotometría nativa de Seestar. AstroLab comprueba cada fila.",
        "Fotometría FITS PRO: Mida FITS originales. Sin CSV, use Sin CSV (solo FITS); revise identidad y calidad.",
        "Solo laboratorio: Explore CSV resumido o datos que no reúnen condiciones de exportación. No es un informe AAVSO listo."
      ],
      [
        "¿POR QUÉ LA CARPETA _SUB?",
        "¿Qué revela analizar fotogramas individuales?",
        "Un CSV resumido ya perdió parte de la información. Los datos por fotograma permiten identificar qué imágenes y estrellas influyeron.",
        "Ejemplo histórico: W UMa, Seestar S30 Pro, 16/11/2026: recalcular comparaciones por fotograma cambió la estimación unos 0,39 mag. No prueba el brillo verdadero.",
        "Por qué FITS importa: El CSV revela residuos sospechosos; el FITS original permite comprobar pico ADU y saturación del sensor.",
        "La saturación no se corrige: En esa serie se marcaron 113 fotogramas del objetivo con riesgo/evidencia de saturación; 77 estimaciones para laboratorio y cero para exportación científica."
      ],
      [
        "CONTROL DE CALIDAD",
        "¿Qué hago si aparece un aviso?",
        "Los avisos explican por qué algunas mediciones requieren revisión. Lea las causas para saber qué puede corregir y qué se perdió durante la captura.",
        "Leídos / medidos / aptos: Son tres cifras distintas. 113 leídos, 77 medidos y cero aptos no significa 77 observaciones científicas.",
        "Comparaciones C y comprobación K: PRO selecciona estrellas de catálogo adecuadas y explica rechazos. Revise candidatos; no necesita medir usted mismo parámetros del sensor.",
        "Respete la física: Si hay saturación, reduzca exposición la próxima vez. No descarte puntos anómalos sin revisar imágenes; deje resultados sin verificar en laboratorio."
      ],
      [
        "LABORATORIO",
        "¿Cómo leo una curva de luz de AstroLab?",
        "Una curva muestra la evolución del brillo. Lea primero ejes y leyenda, luego filtros y mediciones individuales.",
        "Ejes vertical y horizontal: MAG menor está arriba y es más brillante. Abajo está JD/hora o fase si se activa.",
        "Tres fuentes: Naranja es serie actual, verde historial local y azul otros observadores AAVSO. Revise la leyenda concreta.",
        "Compare datos aptos: Seleccione la banda apropiada. La semejanza de curvas orienta, pero no garantiza exactitud científica."
      ],
      [
        "HERRAMIENTAS DE GRÁFICO",
        "¿Qué hacen zoom, filtros y promediado?",
        "El zoom cambia la vista y los filtros seleccionan puntos para analizar. Promediado y 3σ permiten investigar. Los originales no cambian.",
        "Zoom e intervalo AAVSO: Escala X/altura Y modifican vista; intervalo AAVSO selecciona archivo; eje X elige formato temporal.",
        "Banda: TG solo TG, V solo V, B solo B. Todas es vista general; no mezcle bandas en una serie científica.",
        "Promediado y 3σ: Pueden ocultar eventos cortos. Si se propone TG + 3σ, activa 3σ y elige TG de Todas cuando existe. Compare puntos originales."
      ],
      [
        "ANÁLISIS Y FASE",
        "¿Cómo encuentro el ritmo repetido de una estrella?",
        "El período es el intervalo supuesto de cambios repetidos. Una conclusión fiable requiere datos compatibles y cobertura suficiente de ciclos.",
        "Análisis automático: Analiza mediciones visibles seleccionadas y compatibles. La magnitud límite no es una medición exacta.",
        "Fase y ×2 P: La fase pliega observaciones según un período; ×2 P prueba otra opción, por ejemplo dos eclipses. No demuestra el período correcto.",
        "Cálculo y ayuda: Revise número de puntos y período en Cálculo; contraste con VSX y otras noches. Ayuda abre el curso de gráficos; Mis observaciones, el archivo."
      ],
      [
        "MATEMÁTICAS EN LENGUAJE SENCILLO",
        "¿Cuáles son las cuatro ideas de los cálculos?",
        "Las fórmulas estiman luz, ruido y cambios repetidos. Necesitan datos apropiados y tienen límites.",
        "SNR — señal y ruido: Con SNR=100, incertidumbre fotónica aleatoria σ≈1,0857/100≈0,011 mag. No elimina errores de calibración.",
        "Escala de Pogson: Δm=−2,5·log10(F₁/F₂). Una magnitud equivale a 2,512 veces el flujo; cinco, a 100.",
        "Fase y MAD: Fase φ=((JD−T₀)/P) mod 1 pliega ciclos. MAD describe dispersión; 3σ puede señalar un valor inusual sin conocer su causa física."
      ]
    ],
    "de": [
      [
        "EINFÜHRUNG",
        "Vom Sternlicht zur wissenschaftlichen Beobachtung",
        "Photometrie hilft, Sterne anhand ihrer Helligkeitsänderungen zu erforschen. Dieser Kurs erklärt, wie eine Messung entsteht und ob sie für die Wissenschaft geeignet ist.",
        "Was Sie lernen: Einen veränderlichen Stern auswählen, die Belichtungszeit abschätzen und eine Bildserie aufnehmen.",
        "Was Sie benötigen: Seestar, Rohbilder oder Einzelbildtabellen und AstroLab. Für die Übermittlung benötigen Sie einen AAVSO-Beobachtercode.",
        "Das Ergebnis: Eine geprüfte Messung mit Zeitpunkt, Band und geschätzter Unsicherheit. Geeignete Daten werden manuell übermittelt."
      ],
      [
        "WARUM DAS FÜR DIE WISSENSCHAFT WICHTIG IST",
        "Warum veränderliche Sterne beobachten?",
        "Ein veränderlicher Stern ändert seine scheinbare Helligkeit mit der Zeit. Daraus erfahren Forschende, was im Stern oder in seiner Umgebung geschieht.",
        "Sternaufbau verstehen: Wiederkehrende Änderungen helfen, Pulsationen, Bedeckungen in Doppelsternsystemen und weitere Vorgänge zu untersuchen.",
        "Seltene Ereignisse entdecken: Ein plötzlicher Ausbruch kann kurz dauern. Beobachtungen helfen, ihn rechtzeitig zu erkennen und andere Teleskope darauf auszurichten.",
        "Beobachtungslücken schließen: Ein Teleskop kann den Stern nicht ständig sehen. Messungen aus verschiedenen Orten ergeben eine lange Zeitreihe, die in wissenschaftlichen Publikationen genutzt werden kann."
      ],
      [
        "GRUNDLAGEN DER PHOTOMETRIE",
        "Was misst Photometrie?",
        "Photometrie misst den sichtbaren Lichtfluss eines Sterns in einem bestimmten photometrischen Band (Farbbereich). Daraus wird seine scheinbare Magnitude berechnet.",
        "MAG – scheinbare Helligkeit: Je kleiner MAG, desto heller der Stern. Eine Magnitude entspricht etwa dem Faktor 2,512 im Lichtfluss.",
        "MERR – Messunsicherheit: 8,00 ± 0,03 mag nennt die geschätzte Helligkeit und ihre Unsicherheit. Ein kleiner MERR-Wert allein beweist keine richtige Messung.",
        "Fotometrisches Band: Ein Stern sendet Licht verschiedener Farben aus. Die Fotometrie misst seine Helligkeit in einem bestimmten Wellenlängenbereich. Derselbe Stern kann in verschiedenen Bändern unterschiedliche Magnituden haben. Deshalb werden Band und Beobachtungszeit zusammen mit der Magnitude erfasst."
      ],
      [
        "AAVSO UND BEOBACHTERCODE",
        "Wozu dient AAVSO und was ist OBSCODE?",
        "AAVSO ist eine internationale Organisation für Beobachtungen veränderlicher Sterne, gegründet 1911. Ihr AID-Archiv speichert Beobachtungen für die Forschung.",
        "Ihr Beitrag zum Archiv: Einzelne geprüfte Messungen aus vielen Ländern können sich im wissenschaftlichen Archiv ergänzen.",
        "OBSCODE – Beobachtercode: Legen Sie ein AAVSO-Konto an und beantragen Sie einen Beobachtercode. Er ordnet die Daten Ihrem Profil zu.",
        "Wo wird der Code eingegeben? Öffnen Sie in AstroLab „Einstellungen“ → Beobachterprofil oder den Schritt „Ziel“. Geben Sie Ihren zugewiesenen Code ein."
      ],
      [
        "SEESTAR VORBEREITEN",
        "Was ist vor der Aufnahme zu tun?",
        "Seestar führt Zielanfahrt und Autofokus auf Befehl automatisch aus. Diese Abläufe müssen nicht manuell gesteuert werden.",
        "Ziel wählen: Wählen Sie in AstroLab Stern, Beobachtungsort und eine ungefähre Belichtungszeit.",
        "Beobachtung starten: Öffnen Sie das Ziel und Photometry in Seestar. Das Teleskop fährt automatisch hin; starten Sie bei Bedarf den Autofokus AF.",
        "Stern auswählen: Nach der Feldanalyse wählen Sie den gewünschten Stern und starten die Messaufzeichnung (Start Logging)."
      ],
      [
        "ZIELAUSWAHL",
        "Wie wählt man einen Stern im AstroLab-Radar?",
        "Der Radar hilft, mögliche Ziele für Ihr Teleskop und Ihren Standort zu finden. Das ist Planung, kein Identitätsnachweis für den Stern.",
        "Zuerst das Teleskop: Wählen Sie Modell und Ort; prüfen Sie die Himmelsbedingungen.",
        "Zwei Sichtbarkeitsfilter: „In meiner Stadt sichtbar“ bedeutet Ziele, die am Standort mindestens 20° Höhe erreichen. „Jetzt über dem Horizont“ bedeutet momentan mindestens 15° Höhe.",
        "Worauf achten? RA/Dec J2000, Helligkeit, Belichtungszeit und Sättigungsrisiko. Mauern und Wolken werden nicht berücksichtigt; prüfen Sie Koordinaten und Namen im offiziellen Katalog."
      ],
      [
        "AUFNAHME",
        "Wie nimmt man eine Beobachtungsserie auf?",
        "Eine Lichtkurve besteht aus aufeinanderfolgenden Messungen desselben Sterns. Wichtig sind genügend Messungen mit korrekten Zeitangaben.",
        "Ziel wählen: Öffnen Sie den Stern in Seestar, aktivieren Sie Photometry und wählen Sie den Stern nach der Feldanalyse.",
        "Aufzeichnung starten: Tippen Sie auf Start Logging. Seestar misst und speichert automatisch. Wählen Sie eine geeignete Belichtung; 10 Sekunden passen nicht automatisch zu jedem Stern.",
        "Serie abwarten: Dauer und Aufnahmeabstand hängen vom Sterntyp und der Kampagne ab. Prüfen Sie nach der Aufnahme die Qualität in AstroLab."
      ],
      [
        "ROHDATEN EXPORTIEREN",
        "Wo findet man die Stern-Dateien auf Seestar?",
        "AstroLab benötigt die ursprünglichen Messdaten zur wissenschaftlichen Prüfung. Seestar erzeugt den Objektordner automatisch; Sie müssen ihn nicht manuell erstellen.",
        "Verbinden Sie das Teleskop per USB-C oder WLAN: Geben Sie für WLAN die Seestar-IP in den AstroLab-Einstellungen ein. Wenn das Gerät erreichbar ist, klicken Sie in Schritt 2 auf „Seestar-Ordner per WLAN“.",
        "Vorhandenen Ordner finden: MyWorks/<Stern>_sub. Dort liegen Einzelbild-CSV und FITS-Rohbilder, sofern deren Speicherung aktiviert war.",
        "Keine Roh-CSV einsenden: Seestar-Einzelbild-CSV und AAVSO Extended haben verschiedene Felder. Wählen Sie nach der Aufnahme den vorhandenen Ordner in AstroLab."
      ],
      [
        "NEUE BEOBACHTUNG",
        "Wie durchläuft man die fünf AstroLab-Schritte?",
        "Bestätigen Sie zunächst das Ziel und laden Sie dann die Rohdaten. Die Software prüft Messungen, statt CSV-Dateien nur umzubenennen.",
        "1–2. Ziel und Dateien: Geben Sie Beobachtercode und Stern ein, laden Sie den Katalog und wählen Sie den Rohdatenordner im passenden Modus.",
        "3–4. Qualität und Kurven: Prüfen Sie Messungen, MERR, Band, Zielzuordnung und Ablehnungsgründe. Sehen Sie sich den Kurvenvergleich an.",
        "5. Export: Erstellen Sie AAVSO Extended nur aus geeigneten Daten. Im Labor lassen sich unbestätigte Punkte getrennt untersuchen."
      ],
      [
        "WEBOBS",
        "Wie übermittelt man Beobachtungen an AAVSO?",
        "Eine gespeicherte Datei wurde noch nicht an AAVSO übermittelt. Der Beobachter führt die Übermittlung separat im Browser durch.",
        "Datei vorbereiten: Erstellen Sie im Schritt „Export“ eine zulässige AAVSO Extended-Datei und speichern Sie sie auf dem Computer.",
        "WebObs 2.0 öffnen: Melden Sie sich bei AAVSO an, wählen Sie die Datei, prüfen Sie die erste Validierung und bestätigen Sie erst dann die Übermittlung verlässlicher Daten.",
        "Tatsächlichen Status angeben: Markieren Sie im lokalen Journal, ob Sie die Datei gesendet haben. Die Annahme wird bei AAVSO geprüft; eine lokale Markierung ersetzt das nicht."
      ],
      [
        "TYPISCHE FEHLER",
        "Welche Fehler machen Messungen unzuverlässig?",
        "Ist eine wichtige Voraussetzung nicht erfüllt, behalten Sie die Messung besser zum Lernen oder nehmen sie neu auf. Kein einzelner Kennwert beweist wissenschaftliche Eignung.",
        "Ziel und Format: Falscher Name oder falsche Koordinaten, fehlerhafter OBSCODE und Roh-CSV führen zu falscher Zuordnung oder Dateiablehnung.",
        "Sättigung und Kalibrierung: Ein gesättigtes Pixel verliert Information. Ohne bestätigte Vergleiche lässt sich die absolute Helligkeit nicht zuverlässig bestimmen.",
        "Unsicherheit und Duplikate: Erfinden Sie keine fehlende Unsicherheit. Senden Sie dieselben Daten nicht zweimal und passen Sie die Kurve nicht an erwartete Werte an."
      ],
      [
        "ERSTE BEOBACHTUNG",
        "Praxisaufgabe: ein Stern, eine Serie",
        "Beginnen Sie mit einem gut untersuchten Stern, der für Ihr Seestar geeignet ist. Ziel ist das Verständnis des Ergebnisses, nicht eine Datei um jeden Preis.",
        "Stern wählen: Wählen Sie in AstroLab Ziel und ungefähre Belichtungszeit. Prüfen Sie die Anforderungen der passenden Kampagne.",
        "Beobachtung starten: Aktivieren Sie Photometry in Seestar, wählen Sie den Stern und starten die Messaufzeichnung. Seestar erstellt und befüllt MyWorks/<Stern>_sub automatisch; bei der Aufnahme müssen Sie keinen Ordner wählen oder erstellen.",
        "Ergebnis öffnen: Wählen Sie nach der Aufnahme den vorhandenen Ordner in AstroLab und prüfen Sie die Messungen. Bereiten Sie nur bei bestätigter Qualität eine Datei vor."
      ],
      [
        "VOR DER AUFNAHME • BELICHTUNG",
        "Wie schätzt man eine passende Belichtungszeit ab?",
        "Zu kurze Belichtung kann ein schwaches Signal liefern. Zu lange Belichtung kann den Stern sättigen. Der Radar gibt einen Startbereich an; entscheidend ist das Probebild.",
        "Tatsächliche Bedingungen angeben: Seestar-Modell, Bortle-Himmelshelligkeit (z. B. B2 sehr dunkel, B5 Vorort, B8 helle Stadt), Zielhöhe und FWHM (Breite des Sternbildes).",
        "Empfehlung lesen: SNR bezeichnet das Verhältnis von Nutzsignal zu Rauschen. Belichtungszeit und SNR im Radar sind Berechnungen, keine Messungen dieser Nacht.",
        "Am Bild bestätigen: Bei schwachem Signal längere Belichtung erwägen; bei Sättigung verkürzen. Prüfen Sie sowohl das Ziel als auch geeignete Vergleichssterne."
      ],
      [
        "TELESKOPEINSTELLUNGEN",
        "Was macht Seestar automatisch?",
        "Seestar führt Zielanfahrt, Autofokus auf Befehl und Datenspeicherung automatisch aus. AstroLab prüft die Eignung der Messungen.",
        "Photometrie starten: Wählen Sie den Stern und starten Sie die Aufzeichnung. Sie müssen weder einen Ordner manuell erstellen noch die automatische Zielanfahrt einstellen.",
        "Rohdaten für PRO: Wenn Einzelbild-FITS benötigt werden, prüfen Sie, ob Save Each Frame aktiviert ist. Seestar speichert sie selbst.",
        "Prüfung in AstroLab: Prüfen Sie Sättigung und Band. Der Grünkanal mit IRCUT ist ohne bestätigte Transformation TG; er darf nicht automatisch als V gelten."
      ],
      [
        "MODUSAUSWAHL",
        "Welcher Modus passt zu meinen Rohdaten?",
        "Der Modus hängt von den gespeicherten Rohdaten und dem gewünschten Ergebnis ab. Ein Moduswechsel macht eine zweifelhafte Messung nicht zuverlässig.",
        "Export zu AAVSO: Wählen Sie für die Seestar-eigene Photometrie den Ordner mit Einzelbild-CSV. AstroLab prüft jede Zeile.",
        "PRO: FITS-Photometrie: Messen Sie FITS-Rohbilder. Fehlen CSV, wählen Sie „Ohne CSV (nur FITS)“; prüfen Sie Katalogidentität und Qualität.",
        "Nur Labor: Untersuchen Sie eine Gesamt-CSV oder Daten, die den wissenschaftlichen Exportbedingungen nicht genügen. Das ist kein fertiger AAVSO-Bericht."
      ],
      [
        "WARUM DER _SUB-ORDNER WICHTIG IST",
        "Was bringt die Einzelbildanalyse?",
        "In einer zusammengefassten CSV sind bereits Informationen verloren. Einzelbilddaten zeigen, welches Bild und welche Sterne das Ergebnis beeinflusst haben.",
        "Reales historisches Beispiel: W UMa, Seestar S30 Pro, 16.11.2026: Die Neuberechnung der Einzelbildvergleiche änderte die Schätzung um etwa 0,39 mag. Das beweist nicht die wahre Helligkeit.",
        "Warum FITS wichtig sind: CSV kann auffällige Residuen zeigen. Im FITS-Rohbild lassen sich ADU-Spitze und Sensorsättigung prüfen.",
        "Sättigung ist nicht reparierbar: In dieser Serie wurden 113 Bilder mit Sättigungsrisiko/-hinweis des Ziels markiert; 77 Schätzungen stehen im Labor zur Verfügung, 0 für den wissenschaftlichen Export."
      ],
      [
        "QUALITÄTSPRÜFUNG",
        "Was tun, wenn das Programm warnt?",
        "Eine Warnung erklärt, warum eine oder mehrere Messungen geprüft werden müssen. Die Gründe zeigen, was noch korrigiert werden kann und was bei der Aufnahme bereits verloren ging.",
        "Gelesen / gemessen / zulässig: Das sind drei unterschiedliche Zahlen. 113 gelesen, 77 gemessen, 0 zulässig bedeutet nicht 77 wissenschaftliche Messungen.",
        "Vergleiche C und Kontrolle K: PRO wählt geeignete Katalogsterne und zeigt Ablehnungsgründe. Prüfen Sie die Kandidaten; Sensoreinstellungen müssen Sie nicht selbst messen.",
        "Physik nicht ausblenden: Bei Sättigung nächstes Mal kürzer belichten. Ungewöhnliche Punkte nicht ohne Bildprüfung ausschließen; unbestätigte Daten im Labor behalten."
      ],
      [
        "LABOR",
        "Wie liest man die AstroLab-Lichtkurve?",
        "Die Kurve zeigt die Helligkeitsänderung über die Zeit. Lesen Sie zuerst Achsen und Legende, dann Filter und einzelne Messungen.",
        "Vertikal und horizontal: Kleinerer MAG liegt höher und bedeutet heller. Unten steht JD-Zeit, Uhrzeit oder bei aktiviertem Periodenmodus die Phase.",
        "Drei Quellen: Orange = aktuelle Serie, Grün = frühere lokale Daten, Blau = andere AAVSO-Beobachter. Prüfen Sie die Legende des jeweiligen Diagramms.",
        "Passende Daten vergleichen: Wählen Sie das gewünschte Band. Übereinstimmende Kurven helfen bei der Orientierung, garantieren aber keine wissenschaftliche Genauigkeit."
      ],
      [
        "DIAGRAMMWERKZEUGE",
        "Was machen Skalierung, Filter und Mittelung?",
        "Skalierung verändert die Darstellung, Filter wählen die Analysepunkte. Mittelung und 3σ helfen bei der Untersuchung. Die Rohbilder bleiben unverändert.",
        "Skalierung und AAVSO-Zeitraum: X-Skalierung und Y-Höhe ändern die Anzeige; der AAVSO-Zeitraum wählt das Archivfenster; die X-Achse bestimmt das Zeitformat.",
        "Band: TG nur TG, V nur V, B nur B. „Alle“ dient dem visuellen Überblick; mischen Sie verschiedene Bänder nicht in eine wissenschaftliche Zeitreihe.",
        "Mittelung und 3σ: Beide können ein kurzes Ereignis verbergen. Falls TG + 3σ angeboten wird, aktiviert es 3σ und wählt TG aus „Alle“, sofern vorhanden. Vergleichen Sie mit Originalpunkten."
      ],
      [
        "ANALYSE UND PHASE",
        "Wie findet man den wiederkehrenden Rhythmus eines Sterns?",
        "Die Periode ist das vermutete Wiederholungsintervall der Helligkeitsänderung. Verlässliche Schlüsse brauchen kompatible Messungen und ausreichende Zyklusabdeckung.",
        "Automatische Analyse: Analysiert werden die ausgewählten sichtbaren Reihen, nur kompatible Messungen. Grenzhelligkeit ist keine exakte Messung.",
        "Phase und ×2 P: Die Phase faltet Beobachtungen nach der Periode; ×2 P prüft eine Alternative, etwa bei zwei Bedeckungen. Das beweist nicht die richtige Periode.",
        "Berechnung und Hilfe: In „Berechnung“ finden Sie Punktzahl und Periode; prüfen Sie sie gegen VSX und weitere Nächte. „Hilfe“ öffnet den Kurvenkurs, „Meine Beobachtungen“ das Archiv."
      ],
      [
        "MATHEMATIK EINFACH ERKLÄRT",
        "Welche vier Ideen liegen den Berechnungen zugrunde?",
        "Formeln helfen, Licht, Rauschen und wiederkehrende Änderungen abzuschätzen. Sie benötigen geeignete Eingangsdaten und haben Grenzen.",
        "SNR – Signal und Rauschen: Bei SNR=100 beträgt die photonische Zufallsunsicherheit näherungsweise σ≈1,0857/100≈0,011 mag. Kalibrierfehler verschwinden dadurch nicht.",
        "Pogson-Skala: Δm=−2,5·log10(F₁/F₂). 1 mag entspricht dem Faktor 2,512 im Lichtfluss; 5 mag dem Faktor 100.",
        "Phase und MAD: Die Phase φ=((JD−T₀)/P) mod 1 faltet Zyklen. MAD beschreibt die Streuung; 3σ kann Auffälliges markieren, kennt aber nicht dessen physikalische Ursache."
      ]
    ],
    "fr": [
      [
        "INTRODUCTION",
        "De la lumière stellaire à une observation scientifique",
        "La photométrie étudie les étoiles à partir de leurs variations d'éclat. Ce cours explique comment effectuer une mesure et déterminer si elle peut être transmise aux chercheurs.",
        "Vous apprendrez : choisir une étoile variable, estimer la durée de pose et enregistrer une série.",
        "Matériel : Seestar, images originales ou tableaux par image et AstroLab. Le code AAVSO sert à transmettre les données.",
        "Résultat : mesure vérifiée avec heure, bande et incertitude. La transmission est manuelle si les données sont admissibles."
      ],
      [
        "POURQUOI OBSERVER",
        "Pourquoi observer les étoiles variables ?",
        "Une étoile variable change d'éclat apparent avec le temps. Ces variations renseignent sur ce qui se passe dans l'étoile ou autour d'elle.",
        "Comprendre l'étoile : les variations répétées révèlent pulsations, éclipses dans un système binaire et autres phénomènes.",
        "Ne pas manquer un événement rare : une éruption peut être brève. Les observations aident à la repérer et à orienter d'autres télescopes à temps.",
        "Combler les lacunes : un télescope ne voit pas toujours l'étoile. Des sites différents construisent une longue série utilisable dans des publications scientifiques."
      ],
      [
        "PHOTOMÉTRIE",
        "Que mesure la photométrie ?",
        "La photométrie mesure le flux lumineux apparent d'une étoile dans une bande photométrique choisie. On en déduit sa magnitude.",
        "MAG — éclat apparent : plus MAG est faible, plus l'étoile est brillante. Un écart d'une magnitude correspond à un rapport de flux d'environ 2,512.",
        "MERR — incertitude : 8,00 ± 0,03m indique une estimation de l'éclat et son incertitude. Une petite MERR seule ne prouve pas l'exactitude.",
        "Bande photométrique : une étoile émet de la lumière de différentes couleurs. La photométrie mesure son éclat dans une plage de lumière donnée. Une même étoile peut avoir des magnitudes différentes selon la bande. On enregistre donc la bande et l’heure de l’observation avec la magnitude."
      ],
      [
        "AAVSO ET CODE OBSERVATEUR",
        "À quoi sert l'AAVSO et qu'est-ce qu'OBSCODE ?",
        "L'AAVSO, fondée en 1911, est une organisation internationale d'observateurs d'étoiles variables. Son archive AID conserve les observations pour la recherche.",
        "Votre contribution : les mesures vérifiées de plusieurs pays peuvent se compléter dans l'archive scientifique.",
        "OBSCODE — code de l'auteur : créez un compte AAVSO et demandez un code observateur. Il relie les données à votre profil.",
        "Où saisir le code : dans AstroLab, ouvrez Réglages, profil observateur, ou l'étape Cible. Saisissez le code attribué."
      ],
      [
        "PRÉPARER SEESTAR",
        "Que faire avant la prise de vue ?",
        "Seestar effectue automatiquement le pointage et la mise au point automatique sur commande. Pas besoin de les gérer à la main.",
        "Choisissez la cible : dans AstroLab, sélectionnez une étoile, le site et une durée de pose indicative.",
        "Lancez l'observation : ouvrez la cible dans Seestar et le mode Photometry. Le télescope pointe automatiquement ; lancez l'autofocus AF si nécessaire.",
        "Sélectionnez l'étoile : après analyse du champ, indiquez l'étoile souhaitée et activez l'enregistrement des mesures (Start Logging)."
      ],
      [
        "CHOIX DE LA CIBLE",
        "Comment choisir une étoile dans le Radar AstroLab ?",
        "Le radar propose des cibles possibles pour le télescope et le site. Il sert à planifier, pas à confirmer l'identité de l'étoile.",
        "D'abord le télescope : choisissez le modèle, le site et vérifiez les conditions du ciel.",
        "Deux filtres de visibilité : les cibles visibles depuis le site culminent à 20° ou plus ; celles au-dessus de l'horizon maintenant sont à 15° ou plus actuellement.",
        "Dans la fiche : RA/Dec J2000, éclat, pose et risque de saturation. Les filtres ne tiennent pas compte des murs ni des nuages. Vérifiez nom et coordonnées dans le catalogue officiel."
      ],
      [
        "PRISE DE VUE",
        "Comment enregistrer une série ?",
        "Une courbe de lumière rassemble des mesures successives de la même étoile. Il faut suffisamment de mesures correctement horodatées.",
        "Choisissez la cible : ouvrez l'étoile dans Seestar, activez Photometry et indiquez l'étoile après analyse du champ.",
        "Lancez Start Logging : Seestar mesure et enregistre automatiquement. Utilisez une pose adaptée ; 10 secondes ne conviennent pas à toutes les étoiles.",
        "Attendez la série : durée et cadence dépendent du type d'étoile et de la campagne. Après capture, vérifiez la qualité dans AstroLab."
      ],
      [
        "EXPORT DES ORIGINAUX",
        "Où trouver les fichiers de l'étoile dans Seestar ?",
        "AstroLab a besoin des données originales pour la vérification scientifique. Seestar crée automatiquement le dossier de l'objet ; inutile de le créer à la main.",
        "Connectez le télescope par USB-C ou Wi-Fi : pour le Wi-Fi, saisissez son IP dans les réglages AstroLab. À l’étape 2, si le télescope est accessible, cliquez sur « Dossier Seestar par Wi-Fi ».",
        "Repérez le dossier existant : MyWorks/<Étoile>_sub. Cherchez les CSV par image et les FITS originaux si leur sauvegarde était activée.",
        "N'envoyez pas le CSV brut : le CSV par image Seestar et AAVSO Extended ont des champs différents. Après capture, choisissez le dossier existant dans AstroLab."
      ],
      [
        "NOUVELLE OBSERVATION",
        "Comment suivre les cinq étapes AstroLab ?",
        "Vérifiez d'abord la cible, puis chargez les originaux. Le programme contrôle les mesures, il ne renomme pas simplement un CSV.",
        "1–2. Cible et fichiers : saisissez le code et l'étoile, chargez le catalogue. Sélectionnez le dossier source dans le mode adapté.",
        "3–4. Qualité et courbes : vérifiez mesures, MERR, bande, identité et motifs de refus. Examinez la comparaison des courbes.",
        "5. Export : créez un fichier AAVSO Extended uniquement avec des données admissibles. Le laboratoire permet d'étudier séparément les points non confirmés."
      ],
      [
        "WEBObs",
        "Comment transmettre des observations à l'AAVSO ?",
        "Un fichier sauvegardé n'a pas encore été envoyé à l'AAVSO. L'observateur effectue lui-même cette action dans son navigateur.",
        "Préparez le fichier : dans Export, créez un fichier AAVSO Extended admissible et sauvegardez-le.",
        "Ouvrez WebObs 2.0 : connectez-vous, sélectionnez le fichier, examinez le contrôle initial puis confirmez uniquement les données fiables.",
        "Indiquez le statut réel : notez dans le journal local si vous avez transmis le fichier. Vérifiez son acceptation auprès de l'AAVSO ; la note locale ne la remplace pas."
      ],
      [
        "ERREURS COURANTES",
        "Quelles erreurs rendent les mesures peu fiables ?",
        "Si une condition importante manque, mieux vaut étudier la mesure ou reprendre les images. Aucun indicateur isolé ne prouve l'admissibilité scientifique.",
        "Cible et format : nom, coordonnées ou OBSCODE erronés et CSV brut peuvent causer une attribution incorrecte ou un refus.",
        "Saturation et étalonnage : un pixel saturé perd l'information. Sans comparaisons confirmées, l'éclat absolu n'est pas fiable.",
        "Incertitude et doublons : n'inventez pas l'incertitude manquante. Ne transmettez pas deux fois les mêmes données et n'ajustez pas la courbe au résultat attendu."
      ],
      [
        "PREMIÈRE OBSERVATION",
        "Exercice : une étoile, une série",
        "Commencez par une étoile bien étudiée, adaptée au Seestar. Le but est de comprendre le résultat, pas de produire un fichier à tout prix.",
        "Choisissez l'étoile : dans AstroLab, sélectionnez la cible et une pose indicative. Consultez les exigences de la campagne.",
        "Lancez l'observation : dans Seestar, activez Photometry, choisissez l'étoile et démarrez l'enregistrement. Seestar crée et remplit MyWorks/<Étoile>_sub ; ne choisissez ni ne créez de dossier pendant la capture.",
        "Ouvrez le résultat : après capture, sélectionnez le dossier existant dans AstroLab et vérifiez les mesures. Préparez le fichier seulement si la qualité est confirmée."
      ],
      [
        "AVANT LA CAPTURE : POSE",
        "Comment estimer une durée de pose adaptée ?",
        "Une pose trop courte peut donner un signal faible ; trop longue, elle peut saturer l'étoile. Le radar guide le choix initial, mais l'image test décide.",
        "Conditions réelles : modèle Seestar, échelle de Bortle (B2 très sombre, B5 périurbain, B8 ville lumineuse), hauteur et FWHM (largeur de l'image stellaire).",
        "Lisez la recommandation : SNR exprime le rapport signal/bruit. Pose et SNR affichés sont calculés, pas mesurés cette nuit.",
        "Confirmez sur une image : si le signal est faible, envisagez une pose plus longue ; en cas de saturation, raccourcissez-la. Contrôlez cible et comparaisons."
      ],
      [
        "RÉGLAGES DU TÉLESCOPE",
        "Que fait Seestar automatiquement ?",
        "Seestar effectue automatiquement le pointage, la mise au point sur commande et l'enregistrement. AstroLab vérifie l'admissibilité des mesures.",
        "Lancez la photométrie : choisissez l'étoile et démarrez l'enregistrement. Pas besoin de créer un dossier ni de régler le pointage automatique à la main.",
        "Originaux pour PRO : si vous souhaitez les FITS par image, vérifiez que Save Each Frame est activé. Seestar les enregistre lui-même.",
        "Contrôle AstroLab : vérifiez saturation et bande. Le canal vert sous IRCUT est TG sans transformation confirmée ; il ne devient pas automatiquement V."
      ],
      [
        "CHOIX DU MODE",
        "Quel mode choisir pour les données originales ?",
        "Le mode dépend des originaux disponibles et du résultat souhaité. Changer de mode ne rend pas une mesure douteuse fiable.",
        "Export AAVSO : choisissez le dossier de CSV par image si vous utilisez la photométrie Seestar ; chaque ligne sera contrôlée.",
        "PRO FITS : mesurez les FITS originaux. Sans CSV, utilisez le mode FITS uniquement ; vérifiez l'identification du catalogue et la qualité.",
        "Laboratoire uniquement : étudiez le CSV récapitulatif ou les données non admissibles à l'export scientifique. Ce n'est pas un rapport AAVSO prêt à transmettre."
      ],
      [
        "DOSSIER _SUB",
        "Que permet l'analyse des images individuelles ?",
        "Dans le CSV récapitulatif, une partie de l'information est perdue. Les données par image montrent quels cadres et étoiles influencent le résultat.",
        "Exemple historique réel : W UMa, Seestar S30 Pro, 16/11/2026. Le recalcul des comparaisons change l'estimation d'environ 0,39 mag ; cela ne prouve pas l'éclat réel.",
        "Pourquoi les FITS comptent : le CSV révèle des résidus suspects ; le FITS original permet de contrôler le pic ADU et la saturation du capteur.",
        "La saturation est irréversible : dans cette série, 113 images comportaient un risque/indice de saturation de la cible ; 77 estimations étaient accessibles au laboratoire, 0 à l'export scientifique."
      ],
      [
        "CONTRÔLE QUALITÉ",
        "Que faire si le programme avertit ?",
        "Les avertissements expliquent pourquoi une ou plusieurs mesures demandent un contrôle. Examinez les motifs pour distinguer ce qui est corrigeable de ce qui a été perdu à la capture.",
        "Lues / mesurées / admissibles : trois nombres différents. 113 lues, 77 mesurées, 0 admissible ne signifie pas 77 mesures scientifiques.",
        "Comparaisons C et contrôle K : PRO choisit des étoiles du catalogue appropriées et indique les refus. Examinez les candidates ; nul besoin de mesurer vous-même les paramètres du capteur.",
        "Respectez la physique : si saturation, réduisez la pose la prochaine fois. Ne supprimez pas un point inhabituel sans vérifier l'image ; gardez les données non vérifiées au laboratoire."
      ],
      [
        "LABORATOIRE",
        "Comment lire la courbe de lumière AstroLab ?",
        "La courbe montre l'évolution de l'éclat dans le temps. Lisez d'abord les axes et la légende, puis les filtres et les mesures.",
        "Axes : une MAG plus faible apparaît en haut et correspond à davantage de lumière. L'axe horizontal représente JD, les heures ou la phase.",
        "Trois sources : orange, série actuelle ; vert, anciennes données locales ; bleu, autres observateurs AAVSO. Vérifiez la légende du graphique.",
        "Comparez des données adaptées : choisissez la bande. La concordance des courbes aide à s'orienter, mais ne garantit pas l'exactitude scientifique."
      ],
      [
        "OUTILS GRAPHIQUES",
        "Que font le zoom, les filtres et le regroupement ?",
        "Le zoom modifie l'affichage, les filtres sélectionnent les points de l'analyse. Le regroupement et 3σ aident à explorer le graphique. Les originaux ne changent pas.",
        "Échelle et période AAVSO : zoom X / hauteur Y changent l'affichage ; période AAVSO choisit la fenêtre d'archive ; axe X choisit le format temporel.",
        "Bande : TG seulement TG, V seulement V, B seulement B. Toutes est une vue d'ensemble : ne fusionnez pas les bandes en un seul jeu scientifique.",
        "Regroupement et 3σ : peuvent masquer un événement bref. Si proposé, TG + 3σ active 3σ et sélectionne TG depuis Toutes lorsqu'elle est disponible. Comparez aux points originaux."
      ],
      [
        "ANALYSE ET PHASE",
        "Comment trouver le rythme répétitif de l'étoile ?",
        "La période est l'intervalle supposé de répétition des variations. Il faut des mesures compatibles et une couverture suffisante des cycles.",
        "Analyse automatique : seuls les jeux visibles sélectionnés, compatibles, sont analysés. Une limite d'éclat n'est pas une mesure exacte.",
        "Phase et ×2 P : la phase superpose les observations selon la période ; ×2 P vérifie une autre hypothèse, par exemple deux éclipses. Cela ne prouve pas la bonne période.",
        "Calcul et aide : consultez le nombre de points et la période dans Calcul ; vérifiez avec VSX et d'autres nuits. Aide ouvre le cours, Mes observations ouvre l'archive."
      ],
      [
        "MATHÉMATIQUES SIMPLES",
        "Quelles quatre idées fondent les calculs ?",
        "Les formules estiment la lumière, le bruit et la répétition des variations. Elles exigent des données adaptées et ont des limites.",
        "SNR — signal et bruit : à SNR=100, l'estimation photonique de l'erreur aléatoire σ≈1,0857/100≈0,011 mag. Elle n'élimine pas les erreurs d'étalonnage.",
        "Échelle de Pogson : Δm=−2,5·log10(F₁/F₂). Une magnitude correspond à un rapport 2,512 ; cinq magnitudes à 100.",
        "Phase et MAD : φ=((JD−T₀)/P) mod 1 superpose les cycles. MAD décrit la dispersion ; 3σ peut marquer un point inhabituel sans connaître sa cause physique."
      ]
    ],
    "zh": [
      [
        "入门",
        "从星光到科学观测",
        "测光通过恒星亮度的变化帮助研究恒星。本课程介绍如何测量，以及如何判断结果能否提交给研究人员。",
        "学习内容：选择变星、确定曝光时间并拍摄序列。",
        "所需工具：Seestar、原始图像或逐帧表格，以及 AstroLab；提交需要 AAVSO 观测者代码。",
        "学习成果：经检查的测量值，以及观测时间、波段和不确定度估计。数据合格时手动提交。"
      ],
      [
        "科学价值",
        "为什么观测变星？",
        "变星的视亮度随时间变化。研究人员据此了解恒星内部或其附近发生的过程。",
        "了解恒星：重复变化有助于研究脉动、双星食及其他过程。",
        "捕捉罕见事件：突发增亮可能很短暂；观测能帮助发现事件并及时通知其他望远镜。",
        "填补观测空白：一台望远镜不能持续观测同一恒星。来自各地的测量可组成用于科学研究的长期序列。"
      ],
      [
        "测光基础",
        "测光测量的是什么？",
        "测光是在选定的测光波段内测量恒星的视光通量，并据此计算星等。",
        "MAG — 视星等：数值越小，恒星越亮。相差 1 等对应约 2.512 倍的光通量。",
        "MERR — 测量不确定度：8.00 ± 0.03m 表示星等估计及其不确定度；MERR 较小并不单独证明准确。",
        "测光波段：恒星发出不同颜色的光。测光测量恒星在特定波长范围内的亮度。同一颗恒星在不同波段的星等可能不同。因此，记录星等时还要记录波段和观测时间。"
      ],
      [
        "AAVSO 与观测者代码",
        "AAVSO 有何用途？OBSCODE 是什么？",
        "AAVSO 是创立于 1911 年的国际变星观测组织，其 AID 档案保存用于科学研究的观测数据。",
        "贡献公共档案：各国经检查的单次测量可以在科学档案中互相补充。",
        "OBSCODE — 观测者代码：创建 AAVSO 账户并申请代码，以将数据关联至您的个人资料。",
        "输入位置：在 AstroLab 的“设置”→观测者资料，或“目标”步骤输入您的代码。"
      ],
      [
        "准备 Seestar",
        "拍摄前需要做什么？",
        "Seestar 根据指令自动指向及对焦，无需手动控制这些过程。",
        "选择目标：在 AstroLab 选择恒星、观测地点和曝光建议。",
        "开始观测：在 Seestar 中打开目标并进入 Photometry。望远镜将自动指向，必要时启动自动对焦 AF。",
        "选择恒星：星场分析后选中目标恒星，启动测量记录（Start Logging）。"
      ],
      [
        "选择目标",
        "如何在 AstroLab 雷达中选择恒星？",
        "雷达为您的望远镜和地点提供候选目标；这是观测规划，并不确认恒星身份。",
        "先选望远镜：选择型号、地点，并检查天空条件。",
        "两个可见性筛选：“在我的城市可见”保留最大高度至少 20° 的目标；“目前在地平线以上”保留当前高度至少 15° 的目标。",
        "查看目标卡：J2000 的 RA/Dec、星等、曝光建议及饱和风险。筛选不考虑墙壁和云层，须与官方星表核对名称和坐标。"
      ],
      [
        "拍摄",
        "如何拍摄一组观测？",
        "光变曲线由同一恒星的连续测量构成。应获得足够数量且时间正确的测量。",
        "选择目标：在 Seestar 转到目标恒星，开启 Photometry，并在星场分析后选择所需恒星。",
        "开始记录：点击 Start Logging。Seestar 自动测量并保存结果；使用适合的曝光时间，10 秒并非对每颗恒星都合适。",
        "完成序列：观测持续时间和频率取决于变星类型及观测活动；拍摄后在 AstroLab 中检查质量。"
      ],
      [
        "导出原始文件",
        "在哪里找到 Seestar 的目标文件？",
        "AstroLab 的科学检查需要原始测量数据。Seestar 自动建立目标文件夹，无需手动创建。",
        "通过 USB-C 或 Wi-Fi 连接望远镜：使用 Wi-Fi 时，在 AstroLab 设置中填写 Seestar 的 IP 地址。第 2 步中，若设备可用，点击“通过 Wi-Fi 选择 Seestar 文件夹”。",
        "查找已有的文件夹：MyWorks/<恒星>_sub；如果启用了对应保存功能，其中包含逐帧 CSV 和原始 FITS。",
        "不要提交原始 CSV：Seestar 逐帧 CSV 和 AAVSO Extended 的字段不同。拍摄后在 AstroLab 中选择已存在的文件夹。"
      ],
      [
        "新建观测",
        "如何完成 AstroLab 的五个步骤？",
        "先确认目标，再加载原始文件。程序检查测量，而不仅仅是更改 CSV 格式。",
        "第 1–2 步：目标及文件。输入观测者代码和恒星名称，加载星表，按合适模式选择原始文件夹。",
        "第 3–4 步：质量与图表。检查测量值、MERR、波段、目标匹配及拒绝原因，并对比光变曲线。",
        "第 5 步：导出。只有数据合格时准备 AAVSO Extended；实验室可单独分析未经确认的数据点。"
      ],
      [
        "WebObs",
        "如何向 AAVSO 提交观测？",
        "保存文件不等于已提交 AAVSO。观测者需另行在浏览器中手动提交。",
        "准备文件：在“导出”步骤创建合格的 AAVSO Extended，保存到电脑。",
        "打开 WebObs 2.0：登录 AAVSO，选择文件，检查初步验证结果，然后仅确认提交可靠数据。",
        "标记实际状态：在本地日志注明是否提交；是否被接受须在 AAVSO 确认，本地标记不能替代其确认。"
      ],
      [
        "常见错误",
        "哪些错误会使测量不可靠？",
        "不满足重要条件时，最好将测量仅用于研究或重新拍摄。单个指标无法单独证明科学有效性。",
        "目标及格式：错误名称、坐标、OBSCODE 和原始 CSV 会导致错误归属或文件被拒绝。",
        "饱和与校准：像素饱和会丢失信息；没有经确认的比较星，无法可靠确定绝对星等。",
        "不确定度与重复：不要编造缺失的不确定度、重复提交同一数据，或修改光变曲线以符合预期。"
      ],
      [
        "首次观测",
        "实践任务：一颗恒星，一个拍摄序列",
        "选择适合您 Seestar、已有充分研究的恒星。目标是理解结果，而非不惜代价获取文件。",
        "选择恒星：在 AstroLab 选取目标及曝光建议，并确认适用的观测活动要求。",
        "开始观测：在 Seestar 开启 Photometry，选择恒星并开始记录测量。Seestar 自动创建和填充 MyWorks/<恒星>_sub，拍摄时无需选择或创建文件夹。",
        "打开结果：拍摄后在 AstroLab 中选择已有文件夹并检查测量。仅在质量得以确认时准备文件。"
      ],
      [
        "曝光时间",
        "如何估计合适的曝光时间？",
        "曝光过短可能导致信号较弱，过长可能使恒星饱和。雷达提供初始范围，最终应通过试拍确定。",
        "输入实际条件：Seestar 型号、Bortle 光污染等级（如 B2 很暗、B5 郊区、B8 明亮城市）、目标高度和 FWHM（星像宽度）。",
        "阅读建议：SNR 为有用信号与噪声之比；雷达中的曝光和 SNR 是估计值，不是该夜实测值。",
        "通过图像确认：信号弱可考虑增加曝光；饱和则减少曝光。目标和合格比较星均须检查。"
      ],
      [
        "望远镜设置",
        "Seestar 自动执行哪些操作？",
        "Seestar 自动指向、按指令对焦并记录数据；AstroLab 检查所得测量是否适用。",
        "开始测光：选择所需恒星并开始记录；无需手动创建文件夹或设置自动指向参数。",
        "PRO 的原始文件：如果需要逐帧 FITS，请确认已开启单帧保存（Save Each Frame），Seestar 将自行记录。",
        "在 AstroLab 中检查：检查饱和和波段。IRCUT 下的绿通道为 TG，没有验证的色彩变换便不能自动认作 V。"
      ],
      [
        "选择模式",
        "应为原始数据选择哪种模式？",
        "模式取决于已有的原始文件和目标结果。切换模式并不能使可疑测量变得可靠。",
        "导出至 AAVSO：如果使用 Seestar 自带测光，选择逐帧 CSV 文件夹；AstroLab 检查每一行。",
        "PRO：FITS 测光：直接测量原始 FITS；没有 CSV 时选择“无 CSV（仅 FITS）”，并检查星表身份和质量。",
        "仅实验室：研究汇总 CSV 或不符合科学导出条件的数据。这不是可提交的 AAVSO 报告。"
      ],
      [
        "为什么使用 _sub",
        "逐帧分析有什么好处？",
        "汇总 CSV 已丢失一部分信息。逐帧数据有助于检查哪些图像和恒星影响了结果。",
        "实际历史示例：W UMa，Seestar S30 Pro，2026-11-16；重新计算逐帧比较星后，估计值改变约 0.39 mag。这不证明真实星等。",
        "FITS 的重要性：CSV 可发现可疑残差；原始 FITS 可检查峰值 ADU 和传感器饱和。",
        "饱和无法修复：该序列 113 帧被标记目标饱和风险或迹象；77 个测量可用于实验室，0 个可科学导出。"
      ],
      [
        "质量检查",
        "程序发出警告时怎么办？",
        "警告说明一个或多个测量需要检查的原因。查看原因，了解哪些问题可以修正，哪些信息在拍摄时已丢失。",
        "已读取 / 已测量 / 合格：三者不同。例如 113 帧读取，77 帧测量，0 帧合格，并不意味着有 77 个科学测量。",
        "比较星 C 和校验星 K：PRO 选取适合的星表恒星并显示拒绝原因。检查候选星；无需自行测量传感器参数。",
        "不掩盖物理问题：饱和时下次缩短曝光。未检查原始图像前不要排除异常点；未经确认的数据留在实验室。"
      ],
      [
        "实验室",
        "如何阅读 AstroLab 的光变曲线？",
        "曲线显示星等随时间的变化。先看坐标轴和图例，再看筛选和各测量点。",
        "纵轴和横轴：MAG 越小、位置越高，恒星越亮；横轴为 JD、时刻或启用周期后的相位。",
        "三种来源：橙色为当前序列、绿色为本地历史、蓝色为 AAVSO 其他观测者。以具体图例为准。",
        "比较适合的数据：选择正确的波段。曲线吻合有参考价值，但不能保证科学精度。"
      ],
      [
        "图表工具",
        "缩放、筛选和平均有什么用途？",
        "缩放改变图表显示；筛选改变参与分析的数据点。平均和 3σ 用于探索曲线；原始图像不变。",
        "缩放和 AAVSO 时段：X 缩放/Y 高度改变视图，AAVSO 时段选择档案时间范围，X 轴选择时间格式。",
        "波段：TG 只对应 TG，V 只对应 V，B 只对应 B。“全部”用于视觉概览，不要把不同波段合并为单一科学序列。",
        "平均与 3σ：可能掩盖短时事件。如果提供 TG + 3σ，它启用 3σ，并在 TG 可用时从“全部”切换至 TG。应与原始点比较。"
      ],
      [
        "分析与相位",
        "如何找到恒星重复变化的节奏？",
        "周期是亮度变化重复的候选间隔。可靠结论需要兼容测量和充分覆盖多个周期。",
        "自动分析：分析所选可见序列中的兼容测量；极限星等不是精确测量。",
        "相位与 ×2 P：按周期叠加观测；×2 P 检查替代周期，例如存在两次食时。这并不证明周期正确。",
        "计算与帮助：在“计算”查看点数和周期，并与 VSX 及其他夜晚比较。“帮助”是图表课程，“我的观测”是档案。"
      ],
      [
        "简明数学",
        "计算基于哪四个概念？",
        "公式用于估计光、噪声和变化的重复性。必须使用合适的输入数据，并了解限制。",
        "SNR — 信号与噪声：SNR=100 时，光子随机误差估计 σ≈1.0857/100≈0.011 mag；校准误差不会因此消失。",
        "Pogson 星等关系：Δm=−2.5·log10(F₁/F₂)，相差 1 mag 对应约 2.512 倍光通量，5 mag 为 100 倍。",
        "相位和 MAD：φ=((JD−T₀)/P) mod 1 将周期叠加。MAD 描述离散程度；3σ 可标记异常，但不知道其物理原因。"
      ]
    ],
    "cs": [
      [
        "ÚVOD",
        "Od světla hvězdy k vědeckému pozorování",
        "Fotometrie pomáhá studovat hvězdy prostřednictvím změn jejich jasnosti. Tento kurz ukazuje, jak měření provést a poznat, zda je vhodné k předání vědcům.",
        "Co se naučíte: Vybrat proměnnou hvězdu, navrhnout expozici a pořídit sérii snímků.",
        "Co budete potřebovat: Seestar, původní snímky nebo tabulky po jednotlivých snímcích a AstroLab. Pro odeslání potřebujete kód AAVSO.",
        "Výsledek: Ověřené měření s časem, fotometrickým pásmem a odhadem nejistoty. Vhodná data se odesílají ručně."
      ],
      [
        "PŘÍNOS PRO VĚDU",
        "Proč pozorovat proměnné hvězdy?",
        "Proměnná hvězda mění svou zdánlivou jasnost v čase. Vědci z těchto změn zjišťují, co se děje uvnitř hvězdy nebo v jejím okolí.",
        "Poznat hvězdu: Opakované změny pomáhají zkoumat pulzace, zákryty v dvojhvězdách a jiné procesy.",
        "Nepropásnout vzácnou událost: Náhlé zjasnění může trvat krátce. Pozorování umožní událost zachytit a včas nasměrovat další dalekohledy.",
        "Vyplnit mezery: Jeden dalekohled hvězdu nevidí nepřetržitě. Měření z různých míst vytvářejí dlouhou řadu využitelnou ve vědeckých studiích."
      ],
      [
        "ZÁKLADY FOTOMETRIE",
        "Co měří fotometrie?",
        "Fotometrie měří zdánlivý tok světla hvězdy ve vybraném fotometrickém pásmu a z něj určuje hvězdnou velikost.",
        "MAG — zdánlivá hvězdná velikost: Čím menší hodnota, tím jasnější hvězda. Rozdíl 1 mag odpovídá přibližně 2,512násobnému toku světla.",
        "MERR — nejistota měření: Zápis 8,00 ± 0,03m vyjadřuje odhad jasnosti a jeho nejistotu. Malé MERR samo nedokazuje správnost.",
        "Fotometrické pásmo: Hvězda vyzařuje světlo různých barev. Fotometrie měří její jas v určitém rozsahu vlnových délek. Tatáž hvězda může mít v různých pásmech různé hvězdné velikosti. Proto se spolu s hvězdnou velikostí zapisuje pásmo a čas pozorování."
      ],
      [
        "AAVSO A KÓD POZOROVATELE",
        "K čemu slouží AAVSO a co je OBSCODE?",
        "AAVSO je mezinárodní organizace pozorovatelů proměnných hvězd založená roku 1911. Její archiv AID uchovává pozorování pro výzkum.",
        "Váš příspěvek: Jednotlivá ověřená měření z různých zemí se mohou ve vědeckém archivu doplňovat.",
        "OBSCODE — kód pozorovatele: Založte účet AAVSO a požádejte o kód. Ten propojí data s vaším profilem.",
        "Kam kód zadat: V AstroLab otevřete Nastavení → profil pozorovatele nebo krok Cíl a zadejte přidělený kód."
      ],
      [
        "PŘÍPRAVA SEESTAR",
        "Co udělat před snímáním?",
        "Seestar podle příkazu sám provede zaměření a automatické ostření. Tyto postupy nemusíte ručně ovládat.",
        "Vyberte cíl: V AstroLab zvolte hvězdu, místo pozorování a orientační expozici.",
        "Zahajte pozorování: Otevřete cíl v Seestar a režim Photometry. Dalekohled se automaticky zaměří; podle potřeby spusťte automatické ostření AF.",
        "Vyberte hvězdu: Po analýze pole označte požadovanou hvězdu a zapněte záznam měření (Start Logging)."
      ],
      [
        "VÝBĚR CÍLE",
        "Jak vybrat hvězdu v Radaru AstroLab?",
        "Radar doporučuje možné cíle pro váš dalekohled a místo. Jde o plánování, nikoli potvrzení totožnosti hvězdy.",
        "Nejprve dalekohled: Vyberte model a pozorovací místo; zkontrolujte podmínky oblohy.",
        "Dva filtry viditelnosti: „Viditelné v mém městě“ vybírá cíle s maximální výškou alespoň 20°. „Právě nad horizontem“ vybírá cíle s aktuální výškou od 15°.",
        "Co hledat na kartě: RA/Dec J2000, jasnost, expozici a riziko saturace. Filtry nezohledňují stěny ani mraky; ověřte jméno a souřadnice v oficiálním katalogu."
      ],
      [
        "SNÍMÁNÍ",
        "Jak pořídit sérii pozorování?",
        "Světelná křivka se skládá z postupných měření jedné hvězdy. Je důležité získat dostatek měření se správným časem.",
        "Vyberte cíl: Přejděte na hvězdu v Seestar, zapněte Photometry a po analýze pole označte požadovanou hvězdu.",
        "Spusťte záznam: Stiskněte Start Logging. Seestar automaticky měří a ukládá výsledky. Použijte vhodnou expozici; deset sekund nevyhovuje automaticky každé hvězdě.",
        "Vyčkejte na sérii: Trvání a četnost pozorování závisejí na typu hvězdy a kampani. Po snímání zkontrolujte kvalitu v AstroLab."
      ],
      [
        "EXPORT PŮVODNÍCH SOUBORŮ",
        "Kde najdu soubory hvězdy na Seestar?",
        "Pro vědeckou kontrolu AstroLab potřebuje původní data měření. Seestar vytváří složku objektu automaticky; nemusíte ji vytvářet ručně.",
        "Připojte dalekohled přes USB-C nebo Wi-Fi: pro Wi-Fi zadejte IP adresu Seestar v nastavení AstroLab. Pokud je přístroj dostupný, v kroku 2 klikněte na „Složka Seestar přes Wi-Fi“.",
        "Najděte stávající složku: MyWorks/<Hvězda>_sub. Hledejte CSV po snímcích a původní FITS, pokud je jejich ukládání aktivní.",
        "Neodesílejte původní CSV: Seestar CSV po snímcích a AAVSO Extended mají různá pole. Po snímání zvolte existující složku v AstroLab."
      ],
      [
        "NOVÉ POZOROVÁNÍ",
        "Jak projít pěti kroky AstroLab?",
        "Nejprve potvrďte cíl a načtěte zdrojová data. Program měření ověřuje, nikoli pouze přejmenovává soubory CSV.",
        "1–2. Cíl a soubory: Zadejte kód pozorovatele a hvězdu, načtěte katalog a vyberte zdrojovou složku ve vhodném režimu.",
        "3–4. Kvalita a grafy: Zkontrolujte měření, MERR, pásmo, shodu cíle a důvody odmítnutí. Porovnejte světelné křivky.",
        "5. Export: AAVSO Extended připravte pouze pro přípustná data. Laboratoř umožňuje zvlášť zkoumat nepotvrzené body."
      ],
      [
        "WEBObs",
        "Jak odeslat pozorování do AAVSO?",
        "Uložený soubor ještě nebyl předán AAVSO. Pozorovatel jej musí odeslat ručně v prohlížeči.",
        "Připravte soubor: V kroku Export vytvořte přípustný AAVSO Extended a uložte ho v počítači.",
        "Otevřete WebObs 2.0: Přihlaste se do AAVSO, zvolte soubor a zkontrolujte výsledek prvotního ověření. Poté potvrďte odeslání pouze spolehlivých dat.",
        "Zaznamenejte skutečný stav: V místním deníku uveďte, zda jste soubor odeslali. Přijetí ověřte v samotné AAVSO; místní značka potvrzení nenahrazuje."
      ],
      [
        "ČASTÉ CHYBY",
        "Které chyby dělají měření nespolehlivá?",
        "Pokud není splněna důležitá podmínka, ponechte měření ke studiu nebo snímání zopakujte. Žádný jediný ukazatel sám nedokazuje vědeckou použitelnost.",
        "Cíl a formát: Nesprávné jméno, souřadnice, OBSCODE nebo původní CSV mohou způsobit chybné přiřazení či odmítnutí souboru.",
        "Saturace a kalibrace: Přeplněný pixel ztrácí informaci. Bez potvrzených srovnávacích hvězd nelze spolehlivě určit absolutní jasnost.",
        "Nejistota a duplicity: Chybějící nejistotu nevymýšlejte. Neodesílejte stejná data dvakrát a neupravujte křivku podle očekávání."
      ],
      [
        "PRVNÍ POZOROVÁNÍ",
        "Praktický úkol: jedna hvězda, jedna série",
        "Začněte dobře prozkoumanou hvězdou vhodnou pro váš Seestar. Cílem je pochopit výsledek, nikoli za každou cenu získat soubor.",
        "Vyberte hvězdu: V AstroLab zvolte cíl a orientační expozici. Upřesněte požadavky vhodné kampaně.",
        "Zahajte pozorování: V Seestar zapněte Photometry, vyberte hvězdu a spusťte záznam měření. Seestar sám vytvoří a naplní MyWorks/<Hvězda>_sub; při snímání složku nemusíte vybírat ani vytvářet.",
        "Otevřete výsledek: Po snímání zvolte existující složku v AstroLab a zkontrolujte měření. Soubor vytvořte jen při potvrzené kvalitě."
      ],
      [
        "PŘED SNÍMÁNÍM — EXPOZICE",
        "Jak odhadnout vhodnou expozici?",
        "Příliš krátká expozice může dát slabý signál, příliš dlouhá může hvězdu saturovat. Radar navrhne počáteční rozsah, rozhoduje však zkušební snímek.",
        "Zadejte skutečné podmínky: Model Seestar, světelné znečištění podle Bortlea (např. B2 velmi tmavá obloha, B5 předměstí, B8 jasné město), výšku cíle a FWHM (šířku obrazu hvězdy).",
        "Přečtěte doporučení: SNR je poměr užitečného signálu k šumu. Expozice a SNR v Radaru jsou odhady, nikoli měření této noci.",
        "Ověřte snímkem: Je-li signál slabý, zvažte delší expozici; při saturaci ji zkraťte. Kontrolujte cíl i vhodné srovnávací hvězdy."
      ],
      [
        "NASTAVENÍ DALEKOHLEDU",
        "Co Seestar dělá automaticky?",
        "Seestar automaticky provádí zaměření, ostření na příkaz a záznam dat. AstroLab kontroluje použitelnost získaných měření.",
        "Spusťte fotometrii: Vyberte požadovanou hvězdu a zahajte záznam. Nemusíte ručně vytvářet složku ani nastavovat parametry automatického zaměření.",
        "Původní data pro PRO: Pokud potřebujete FITS po jednotlivých snímcích, ověřte, že je zapnuto ukládání jednotlivých snímků (Save Each Frame). Seestar je uloží sám.",
        "Kontrola v AstroLab: Zkontrolujte saturaci a pásmo. Zelený kanál pod IRCUT je TG bez potvrzené transformace; nelze jej automaticky považovat za V."
      ],
      [
        "VÝBĚR REŽIMU",
        "Jaký režim vybrat pro zdrojová data?",
        "Režim závisí na uložených původních souborech a požadovaném výsledku. Změna režimu nezmění pochybné měření na spolehlivé.",
        "Export do AAVSO: Pro vestavěnou fotometrii Seestar vyberte složku CSV po snímcích. AstroLab ověří každý řádek.",
        "PRO: FITS fotometrie: Měřte původní FITS. Pokud CSV chybí, použijte „Bez CSV (pouze FITS)“ a ověřte katalogovou identitu a kvalitu.",
        "Pouze laboratoř: Zkoumejte souhrnný CSV nebo data nesplňující podmínky vědeckého exportu. Nejde o hotový report AAVSO."
      ],
      [
        "PROČ SLOŽKA _SUB",
        "Co přináší analýza jednotlivých snímků?",
        "V souhrnném CSV se část informací již ztratila. Data po snímcích umožňují zjistit, který snímek a které hvězdy ovlivnily výsledek.",
        "Skutečný historický příklad: W UMa, Seestar S30 Pro, 16. 11. 2026. Přepočet srovnávacích hvězd po snímcích změnil odhad asi o 0,39 mag. Nejde o důkaz skutečné jasnosti.",
        "Proč je FITS důležitý: Z CSV lze postřehnout podezřelá rezidua. Z původního FITS lze zkontrolovat maximum ADU a saturaci snímače.",
        "Saturaci nelze opravit: V uvedené sérii bylo 113 snímků označeno rizikem či příznakem saturace cíle. Laboratoř měla 77 odhadů, vědecký export 0."
      ],
      [
        "KONTROLA KVALITY",
        "Co dělat při varování programu?",
        "Varování vysvětluje, proč je jedno nebo více měření třeba zkontrolovat. Pochopte příčiny a rozlište, co lze opravit a co se již při snímání ztratilo.",
        "Přečteno / změřeno / přípustné: Tři různé hodnoty. Například 113 přečteno, 77 změřeno a 0 přípustných neznamená 77 vědeckých měření.",
        "Srovnání C a kontrola K: PRO vybírá vhodné katalogové hvězdy a ukazuje důvody odmítnutí. Ověřte kandidáty; uživatel nemusí sám měřit parametry snímače.",
        "Nezakrývejte fyziku: Při saturaci příště zkraťte expozici. Nevyřazujte neobvyklý bod bez kontroly snímku; nepotvrzená data ponechte v Laboratoři."
      ],
      [
        "LABORATOŘ",
        "Jak číst světelnou křivku AstroLab?",
        "Křivka zobrazuje změnu jasnosti v čase. Nejprve sledujte osy a legendu, poté filtry a jednotlivá měření.",
        "Svislá a vodorovná osa: Menší MAG je nahoře a znamená jasnější hvězdu. Dole je JD, čas nebo fáze při použití periody.",
        "Tři zdroje: Oranžová je aktuální série, zelená místní historie, modrá další pozorovatelé AAVSO. Sledujte legendu konkrétního grafu.",
        "Porovnejte vhodná data: Zvolte správné pásmo. Podobnost křivek pomáhá orientaci, nezaručuje však vědeckou přesnost."
      ],
      [
        "NÁSTROJE GRAFU",
        "Co dělá měřítko, filtry a průměrování?",
        "Měřítko mění zobrazení, filtry vybrané body analýzy. Průměrování a 3σ pomáhají graf zkoumat. Původní snímky se nemění.",
        "Měřítko a období AAVSO: Měřítko X/výška Y mění vzhled grafu, období AAVSO vymezuje okno archivu a osa X formát času.",
        "Pásmo: TG jen TG, V jen V, B jen B. „Vše“ je vizuální přehled; nemíchejte různé pásmo do jedné vědecké řady.",
        "Průměrování a 3σ: Mohou skrýt krátkou událost. Je-li nabídnut TG + 3σ, zapne 3σ a z „Vše“ vybere TG, pokud je dostupné. Porovnejte s původními body."
      ],
      [
        "ANALÝZA A FÁZE",
        "Jak najít opakující se rytmus hvězdy?",
        "Perioda je předpokládaný interval opakování změn jasnosti. Spolehlivý závěr vyžaduje kompatibilní měření a dostatečné pokrytí cyklů.",
        "Automatická analýza: Analyzuje jen vybrané viditelné a kompatibilní řady. Mezní hvězdná velikost není přesné měření.",
        "Fáze a ×2 P: Fáze skládá pozorování podle periody; ×2 P zkouší alternativu, např. při dvou zákrytech. Nejde o důkaz správné periody.",
        "Výpočet a nápověda: V části Výpočet kontrolujte počet bodů a periodu, porovnejte s VSX a dalšími nocemi. Nápověda obsahuje kurz grafů, Moje pozorování archiv."
      ],
      [
        "MATEMATIKA JEDNODUŠE",
        "Které čtyři myšlenky tvoří základ výpočtů?",
        "Vzorce pomáhají odhadnout světlo, šum a opakování změn. Potřebují vhodná vstupní data a mají omezení.",
        "SNR — signál a šum: Při SNR=100 je fotonový odhad náhodné chyby σ≈1,0857/100≈0,011 mag. Kalibrační chyby tím nezmizí.",
        "Pogsonova stupnice: Δm=−2,5·log10(F₁/F₂). Rozdíl 1 mag odpovídá 2,512násobnému toku, 5 mag stonásobnému.",
        "Fáze a MAD: φ=((JD−T₀)/P) mod 1 skládá cykly. MAD popisuje rozptyl; 3σ algoritmus může označit neobvyklý bod, ale nezná jeho fyzikální příčinu."
      ]
    ]
  },
  "graph": {
    "ru": [
      [
        "ОСИ И ВРЕМЯ",
        "Почему яркость на графике направлена вверх?",
        "Звёздная величина MAG устроена наоборот: меньшее число означает более яркую звезду. Ось времени показывает, когда измерен этот свет.",
        "Прочитайте шкалу: Звезда 9,0m ярче, чем 9,5m, примерно в 1,58 раза. 5 mag соответствуют 100-кратной разнице потока.",
        "JD Mid: Юлианская дата — непрерывный счёт суток. Для кадра используется середина экспозиции: (JD начала + JD конца)/2, с корректным стандартом времени.",
        "Масштаб меняет картинку: Один и тот же разброс выглядит крупнее на увеличенной оси. Смотрите значения делений, а не только высоту кривой."
      ],
      [
        "ФОТОМЕТРИЧЕСКИЕ ПОЛОСЫ",
        "Почему TG и V нельзя считать одним измерением?",
        "Разные фильтры и каналы чувствительны к разным участкам спектра. Поэтому одна и та же звезда может иметь разные численные величины в разных полосах.",
        "TG — зелёный канал: При исходной зелёной фотометрии Seestar в IRCUT указывают TG, без цветового преобразования. Johnson V — отдельная стандартная полоса.",
        "Цвет звезды имеет значение: Разница TG и V зависит от цвета, камеры и атмосферы; неизменного универсального смещения нет.",
        "Выбор в AstroLab: Для своей TG-серии выберите TG. «Все» показывают разные полосы раздельно. V допустим только после подтверждённой трансформации; сейчас она отложена. В файле: FILT=TG, TRANS=NO; TRANS=YES допустим только после подтверждённой трансформации."
      ],
      [
        "ПОГРЕШНОСТЬ",
        "Почему малые усы не гарантируют точность?",
        "MERR оценивает неопределённость отдельного измерения. Повторяемость и правильность — не одно и то же: весы могут каждый раз одинаково ошибаться.",
        "Случайный разброс: Длинные усы: оценка менее определённая. Короткие усы: меньшая оцененная неопределённость при выполненных условиях.",
        "Общий систематический сдвиг: Все точки могут сместиться из-за калибровки или неправильной звезды. Сравнения C и независимая K помогают проверить шкалу.",
        "Если MERR неизвестна: Не подставляйте вымышленное число. В архиве показывается «неизвестно»; анализ не должен завышать статистический вес таких точек."
      ],
      [
        "ПУЛЬСИРУЮЩИЕ ЗВЁЗДЫ",
        "Как выглядят пульсации звезды?",
        "Некоторые звёзды периодически изменяют размер и температуру, поэтому меняется их блеск. В разных типах это занимает часы, дни или месяцы.",
        "Быстрые: RR Лиры часто показывают резкий подъём и более медленный спад; HADS, например SZ Lyn, могут изменяться за часы.",
        "Медленные: Цефеиды, например δ Cep, меняются за дни; мириды, например o Cet, — за месяцы.",
        "Что даёт наблюдение: Последовательные измерения помогают найти период и время максимума. Одна форма графика не определяет класс звезды сама по себе."
      ],
      [
        "ЗАТМЕНИЯ И ТРАНЗИТЫ",
        "Как выглядит затмение или транзит?",
        "Когда один объект закрывает часть света другого, наблюдаемый поток уменьшается. Провал блеска может быть глубоким или очень небольшим.",
        "EA — Алголь: Обычно заметные минимумы и сравнительно ровный участок вне затмений.",
        "EW — W UMa: Для контактных двойных систем типичны непрерывные изменения и два минимума за орбитальный период.",
        "Транзит планеты: Часто небольшой сигнал. Нужна стабильная серия до, во время и после события; усреднение может смазать короткий провал."
      ],
      [
        "ВСПЫШКИ И ПРЕДЕЛЫ",
        "Как отличить вспышку от недетекции и ошибки?",
        "Достоверное изменение света требует проверки. Если звезда не обнаружена до известного предела, это полезная информация, но её точный блеск неизвестен.",
        "Вспышка: Может быть краткой и реальной. Проверьте исходные кадры и независимые наблюдения, следуйте требованиям кампании.",
        "Предельный блеск: «Слабее 14,5m» означает: объект не обнаружен до этого предела. Он может быть гораздо слабее. Не принимайте 14,5 за MAG.",
        "Одна необычная точка: Может быть помехой, а может быть событием. Проверьте кадр и повторную серию; не удаляйте автоматически только из-за формы кривой."
      ],
      [
        "СРАВНЕНИЕ И ПЕРЕСВЕТ",
        "Для чего нужны C, K и контроль ADU?",
        "Звёзды сравнения задают шкалу блеска, контрольная звезда проверяет эту шкалу независимо. Если свет насыщает пиксель, часть информации потеряна.",
        "C — сравнения: Как известные гири на весах: по их измеренному сигналу калибруют цель.",
        "K — независимая проверка: Ещё одна звезда не входит в ансамбль C. PRO подбирает её автоматически, если хватает пригодных данных. Каталожный блеск не равен измерению.",
        "Пересвет: Максимум 16 бит 65 535 ADU не является универсальной границей линейности. При насыщении уменьшите выдержку; точный блеск пересвеченной звезды не вернуть."
      ],
      [
        "КАЧЕСТВО НАБЛЮДЕНИЯ",
        "Как понять, можно ли доверять кривой?",
        "Атмосфера, облака, неправильная калибровка и пересвет влияют на измерения. Лучше проверить исходные кадры, чем полагаться только на красивый график.",
        "Высота и облака: Чем ниже звезда, тем длиннее путь света в атмосфере: на высоте около 20° воздушная масса приблизительно 2,9. Это оценка, не универсальная граница.",
        "Проверки AstroLab: Сверьте цель, полосу, время, калибровку, сравнение и K, пересвет, MERR и дубли. При неизвестной площадке AMASS не выдумывается.",
        "Результат и отправка: Сравнивайте с AAVSO в совместимой полосе. Подготовка файла, ручная отправка и принятие — разные состояния; не отправляйте тестовые данные."
      ]
    ],
    "en": [
      [
        "AXES AND TIME",
        "Why does brightness increase upward?",
        "Magnitude works in reverse: a smaller number means a brighter star. The time axis tells when this light was measured.",
        "Read the scale: 9.0 mag is about 1.58 times brighter than 9.5 mag; five magnitudes represent a hundredfold flux ratio.",
        "JD Mid: Julian Date is a continuous count of days. For a frame use the midpoint (start JD + end JD)/2 with a correct time standard.",
        "Zoom changes the view: The same spread looks larger on a magnified axis. Read tick values, not just curve height."
      ],
      [
        "PHOTOMETRIC BANDS",
        "Why are TG and V not the same measurement?",
        "Different filters and sensor channels respond to different wavelengths. A star can therefore have different magnitudes in different bands.",
        "TG — green channel: Raw Seestar green photometry with IRCUT is TG without color transformation. Johnson V is a separate standard band.",
        "Star color matters: TG−V depends on color, camera and atmosphere. There is no universal fixed offset.",
        "Choose in AstroLab: Use TG for your TG series. All displays different bands separately. V requires a verified transformation, currently deferred. In the file: FILT=TG, TRANS=NO; TRANS=YES only after a validated transformation."
      ],
      [
        "UNCERTAINTY",
        "Why do small error bars not guarantee accuracy?",
        "MERR estimates uncertainty of an individual measurement. Repeatability differs from correctness: a scale can be consistently wrong.",
        "Random scatter: Longer bars mean less certainty; shorter bars mean lower estimated uncertainty under the stated conditions.",
        "Systematic shift: Calibration or a wrong star can shift every point. C and an independent K help check the scale.",
        "Unknown MERR: Never invent a number. The archive indicates unknown; analysis must not give such points unjustified statistical weight."
      ],
      [
        "PULSATING STARS",
        "What does stellar pulsation look like?",
        "Some stars change size and temperature periodically, changing brightness over hours, days or months depending on type.",
        "Fast: RR Lyrae often rise sharply and decline more slowly; HADS stars such as SZ Lyn may vary over hours.",
        "Slow: Cepheids such as δ Cep vary over days; Miras such as o Cet over months.",
        "Why observe: Consecutive measurements help determine period and maximum. Curve shape alone does not establish class."
      ],
      [
        "ECLIPSES AND TRANSITS",
        "What does an eclipse or transit look like?",
        "When one object blocks part of another’s light, observed flux decreases. A dip can be deep or very small.",
        "EA — Algol: Usually distinct minima and relatively flat outside eclipses.",
        "EW — W UMa: Contact binaries typically exhibit continuous variation and two minima per orbital period.",
        "Planetary transit: Often a small signal. Record a stable series before, during and after; averaging can smear a short dip."
      ],
      [
        "OUTBURSTS AND LIMITS",
        "How do I distinguish an outburst from a nondetection or error?",
        "A real brightness change requires verification. A star not detected down to a known limit still supplies useful information, but its exact magnitude is unknown.",
        "Outburst: It may be brief and real. Check original frames and independent observations; follow campaign requirements.",
        "Limiting magnitude: Fainter than 14.5 mag means not detected down to that limit; it may be much fainter. Do not treat 14.5 as MAG.",
        "One unusual point: It may be interference or an event. Check the frame and another series; do not delete solely for curve shape."
      ],
      [
        "COMPARISON AND SATURATION",
        "Why use C, K and ADU checks?",
        "Comparison stars set the brightness scale; a check star tests it independently. When a pixel saturates, information is lost.",
        "C — comparisons: Like known weights on a scale, their measured signals calibrate the target.",
        "K — independent check: Another star not in the C ensemble. PRO selects one automatically if enough suitable data exist. Catalogue magnitude is not a measurement.",
        "Saturation: A 16-bit maximum of 65,535 ADU is not a universal linearity limit. Reduce exposure when saturated; exact brightness cannot be recovered."
      ],
      [
        "OBSERVATION QUALITY",
        "How can I tell whether to trust a light curve?",
        "Atmosphere, clouds, calibration errors and saturation affect measurements. Check original frames rather than trusting a beautiful curve alone.",
        "Altitude and clouds: Lower stars travel through more atmosphere; at 20° altitude, airmass is approximately 2.9. This is an estimate, not a universal limit.",
        "AstroLab checks: Verify target, band, time, calibration, C and K, saturation, MERR and duplicates. AMASS is not invented for unknown sites.",
        "Result and submission: Compare with AAVSO in a compatible band. Preparation, manual submission and acceptance are separate; never submit test data."
      ]
    ],
    "es": [
      [
        "EJES Y TIEMPO",
        "¿Por qué el brillo aumenta hacia arriba?",
        "MAG funciona al revés: número menor significa estrella más brillante. El eje temporal indica cuándo se midió esa luz.",
        "Lea la escala: 9,0 mag es unas 1,58 veces más brillante que 9,5 mag; cinco magnitudes corresponden a cien veces el flujo.",
        "JD Mid: La fecha juliana cuenta días continuamente. Para una imagen se usa el punto medio (JD inicial + JD final)/2, con estándar temporal correcto.",
        "Zoom cambia la vista: La misma dispersión parece mayor con un eje ampliado. Lea valores de las divisiones, no solo altura de curva."
      ],
      [
        "BANDAS FOTOMÉTRICAS",
        "¿Por qué TG y V no son la misma medición?",
        "Filtros y canales responden a regiones espectrales distintas. Una misma estrella puede tener magnitudes diferentes en diversas bandas.",
        "TG — canal verde: Fotometría verde original de Seestar con IRCUT es TG sin transformación de color. Johnson V es otra banda estándar.",
        "Importa el color estelar: TG−V depende del color, cámara y atmósfera; no hay desplazamiento fijo universal.",
        "Elija en AstroLab: Para su serie TG seleccione TG. Todas muestra bandas distintas por separado. V exige transformación validada, actualmente aplazada. En el archivo: FILT=TG, TRANS=NO; TRANS=YES solo tras una transformación validada."
      ],
      [
        "INCERTIDUMBRE",
        "¿Por qué barras pequeñas no garantizan exactitud?",
        "MERR estima incertidumbre de una medición. Repetibilidad y corrección son distintas: una balanza puede equivocarse siempre igual.",
        "Dispersión aleatoria: Barras largas indican menor certeza; cortas, menor incertidumbre estimada bajo las condiciones válidas.",
        "Desplazamiento sistemático: Una calibración incorrecta o estrella equivocada puede desplazar todos los puntos. C y K independiente ayudan a verificar la escala.",
        "MERR desconocido: No invente un número. El archivo indica desconocido; el análisis no debe asignar peso estadístico injustificado."
      ],
      [
        "ESTRELLAS PULSANTES",
        "¿Cómo se ven las pulsaciones estelares?",
        "Algunas estrellas cambian tamaño y temperatura periódicamente; su brillo varía en horas, días o meses según el tipo.",
        "Rápidas: RR Lyrae suelen subir con rapidez y bajar más lentamente; HADS como SZ Lyn pueden variar en horas.",
        "Lentas: Cefeidas como δ Cep cambian en días; Miras como o Cet, en meses.",
        "Qué aporta observar: Mediciones sucesivas ayudan a determinar período y máximo. La forma de curva sola no define la clase."
      ],
      [
        "ECLIPSES Y TRÁNSITOS",
        "¿Cómo se ve un eclipse o tránsito?",
        "Cuando un objeto tapa parte de la luz de otro, el flujo observado disminuye. El mínimo puede ser profundo o muy pequeño.",
        "EA — Algol: Mínimos normalmente definidos y tramo relativamente plano fuera de eclipses.",
        "EW — W UMa: Binarias de contacto suelen variar continuamente y presentan dos mínimos por período orbital.",
        "Tránsito planetario: Suele ser señal pequeña. Hace falta serie estable antes, durante y después; promediar puede difuminar un mínimo corto."
      ],
      [
        "ESTALLIDOS Y LÍMITES",
        "¿Cómo distingo un estallido de una no detección o error?",
        "Un cambio real necesita verificación. Si no se detecta la estrella hasta un límite conocido, aporta información útil pero no su magnitud exacta.",
        "Estallido: Puede ser breve y real. Revise originales y observaciones independientes; siga requisitos de campaña.",
        "Magnitud límite: Más débil que 14,5 mag significa que no se detectó hasta ese límite. Puede ser mucho más débil; no use 14,5 como MAG.",
        "Un punto extraño: Puede ser interferencia o fenómeno. Revise imagen y otra serie; no lo elimine automáticamente por la forma de curva."
      ],
      [
        "COMPARACIÓN Y SATURACIÓN",
        "¿Para qué sirven C, K y el control ADU?",
        "Las comparaciones fijan la escala de brillo y una estrella de comprobación la verifica independientemente. Saturar un píxel pierde información.",
        "C — comparaciones: Como pesas conocidas de una balanza; sus señales medidas calibran el objetivo.",
        "K — comprobación independiente: Otra estrella que no pertenece al conjunto C. PRO la selecciona automáticamente si hay datos aptos suficientes. Magnitud de catálogo no es medición.",
        "Saturación: El máximo de 16 bits, 65 535 ADU, no es límite universal de linealidad. Reduzca exposición si hay saturación; no recupera brillo exacto."
      ],
      [
        "CALIDAD DE OBSERVACIÓN",
        "¿Cómo sé si puedo confiar en una curva?",
        "Atmósfera, nubes, calibración errónea y saturación afectan mediciones. Revise originales en lugar de confiar solo en una curva bonita.",
        "Altura y nubes: A menor altura, más atmósfera atraviesa la luz; a 20° la masa de aire es aproximadamente 2,9. Estimación, no límite universal.",
        "Controles AstroLab: Revise objetivo, banda, hora, calibración, C y K, saturación, MERR y duplicados. No se inventa AMASS si se desconoce el lugar.",
        "Resultado y envío: Compare con AAVSO en banda compatible. Preparación, envío manual y aceptación son estados distintos; no envíe datos de prueba."
      ]
    ],
    "de": [
      [
        "ACHSEN UND ZEIT",
        "Warum liegt größere Helligkeit im Diagramm oben?",
        "Die Magnitudenskala MAG ist umgekehrt: Eine kleinere Zahl bezeichnet einen helleren Stern. Die Zeitachse zeigt, wann sein Licht gemessen wurde.",
        "Skala lesen: Ein Stern mit 9,0 mag ist etwa 1,58-mal heller als einer mit 9,5 mag. 5 mag entsprechen dem Faktor 100 im Lichtfluss.",
        "JD Mid: Das Julianische Datum ist eine fortlaufende Tageszählung. Für ein Bild gilt die Belichtungsmitte: (JD Beginn + JD Ende)/2 mit korrektem Zeitstandard.",
        "Skalierung ändert das Bild: Dieselbe Streuung wirkt auf einer vergrößerten Achse größer. Achten Sie auf die Skalenwerte, nicht nur auf die Kurvenhöhe."
      ],
      [
        "PHOTOMETRISCHE BÄNDER",
        "Warum sind TG und V keine identische Messung?",
        "Filter und Kanäle sind für unterschiedliche Spektralbereiche empfindlich. Derselbe Stern kann daher in verschiedenen Bändern unterschiedliche Magnituden haben.",
        "TG – Grünkanal: Untransformierte Seestar-Grünkanal-Photometrie mit IRCUT wird als TG angegeben. Johnson V ist ein eigenes Standardband.",
        "Sternfarbe zählt: Der Unterschied zwischen TG und V hängt von Farbe, Kamera und Atmosphäre ab; es gibt keinen konstanten universellen Offset.",
        "Auswahl in AstroLab: Wählen Sie TG für Ihre TG-Serie. „Alle“ zeigt Bänder getrennt. V ist nur nach bestätigter Transformation zulässig; diese ist derzeit zurückgestellt. In der Datei: FILT=TG, TRANS=NO; TRANS=YES nur nach bestätigter Transformation."
      ],
      [
        "MESSUNSICHERHEIT",
        "Warum garantieren kleine Fehlerbalken keine Genauigkeit?",
        "MERR schätzt die Unsicherheit einer Einzelmessung. Wiederholbarkeit und Richtigkeit sind unterschiedlich: Eine Waage kann jedes Mal denselben Fehler machen.",
        "Zufällige Streuung: Lange Fehlerbalken bedeuten eine weniger bestimmte Schätzung. Kurze Balken bedeuten bei erfüllten Bedingungen eine kleinere geschätzte Unsicherheit.",
        "Systematischer Offset: Alle Punkte können durch Kalibrierung oder einen falschen Stern verschoben sein. Vergleiche C und unabhängige Kontrolle K helfen bei der Prüfung der Skala.",
        "MERR unbekannt: Erfinden Sie keinen Wert. Im Archiv steht „unbekannt“; die Analyse darf solchen Punkten kein überhöhtes statistisches Gewicht geben."
      ],
      [
        "PULSIERENDE STERNE",
        "Wie sehen Sternpulsationen aus?",
        "Manche Sterne ändern periodisch Größe und Temperatur und damit ihre Helligkeit. Je nach Typ dauert das Stunden, Tage oder Monate.",
        "Schnelle: RR-Lyrae-Sterne zeigen oft einen steilen Anstieg und langsameren Abfall; HADS wie SZ Lyn können sich binnen Stunden ändern.",
        "Langsame: Cepheiden wie δ Cep ändern sich über Tage; Mira-Sterne wie o Cet über Monate.",
        "Nutzen der Beobachtung: Aufeinanderfolgende Messungen helfen, Periode und Maximumzeit zu bestimmen. Die Kurvenform allein bestimmt nicht die Sternklasse."
      ],
      [
        "BEDECKUNGEN UND TRANSITE",
        "Wie sieht eine Bedeckung oder ein Transit aus?",
        "Wenn ein Objekt einen Teil des Lichts eines anderen verdeckt, sinkt der beobachtete Lichtfluss. Der Helligkeitseinbruch kann tief oder sehr klein sein.",
        "EA – Algol: Typisch sind deutliche Minima und vergleichsweise ebene Abschnitte außerhalb der Bedeckungen.",
        "EW – W UMa: Kontakt-Doppelsterne zeigen typischerweise kontinuierliche Änderungen und zwei Minima je Umlaufperiode.",
        "Planetentransit: Oft ein kleines Signal. Eine stabile Serie vor, während und nach dem Ereignis ist nötig; Mittelung kann einen kurzen Einbruch verwischen."
      ],
      [
        "AUSBRÜCHE UND GRENZEN",
        "Wie unterscheidet man Ausbruch, Nichtnachweis und Fehler?",
        "Eine echte Helligkeitsänderung muss geprüft werden. Wird ein Stern bis zu einer bekannten Grenzhelligkeit nicht nachgewiesen, ist das nützlich, aber sein genauer Wert bleibt unbekannt.",
        "Ausbruch: Kann kurz und real sein. Prüfen Sie Rohbilder und unabhängige Beobachtungen und folgen Sie den Kampagnenanforderungen.",
        "Grenzhelligkeit: „Schwächer als 14,5 mag“ bedeutet Nichtnachweis bis zu diesem Grenzwert. Das Objekt kann viel schwächer sein. Verwenden Sie 14,5 nicht als MAG.",
        "Ein auffälliger Punkt: Kann Störung oder Ereignis sein. Prüfen Sie Bild und weitere Serie; entfernen Sie ihn nicht automatisch allein aufgrund der Kurvenform."
      ],
      [
        "VERGLEICHE UND SÄTTIGUNG",
        "Wozu dienen C, K und die ADU-Kontrolle?",
        "Vergleichssterne definieren die Helligkeitsskala, ein Kontrollstern prüft sie unabhängig. Sättigt das Licht ein Pixel, geht Information verloren.",
        "C – Vergleichssterne: Wie bekannte Gewichte auf einer Waage: Ihr gemessenes Signal dient zur Kalibrierung des Ziels.",
        "K – unabhängige Prüfung: Ein weiterer Stern gehört nicht zum C-Ensemble. PRO wählt ihn automatisch, wenn genügend geeignete Daten vorliegen. Kataloghelligkeit ist keine Messung.",
        "Sättigung: Das 16-Bit-Maximum von 65.535 ADU ist keine allgemeingültige Linearitätsgrenze. Bei Sättigung kürzer belichten; die exakte Helligkeit lässt sich nicht wiederherstellen."
      ],
      [
        "BEOBACHTUNGSQUALITÄT",
        "Wie erkennt man, ob einer Kurve zu trauen ist?",
        "Atmosphäre, Wolken, falsche Kalibrierung und Sättigung beeinflussen Messungen. Prüfen Sie Rohbilder statt sich nur auf eine schöne Kurve zu verlassen.",
        "Höhe und Wolken: Je niedriger der Stern, desto länger der Lichtweg durch die Atmosphäre: bei etwa 20° Höhe beträgt die Luftmasse ungefähr 2,9. Das ist eine Schätzung, keine universelle Grenze.",
        "AstroLab-Prüfungen: Prüfen Sie Ziel, Band, Zeit, Kalibrierung, Vergleich und K, Sättigung, MERR und Duplikate. Bei unbekanntem Standort wird AMASS nicht erfunden.",
        "Ergebnis und Übermittlung: Vergleichen Sie mit AAVSO im kompatiblen Band. Dateierstellung, manuelle Übermittlung und Annahme sind unterschiedliche Zustände; Testdaten nicht einsenden."
      ]
    ],
    "fr": [
      [
        "AXES ET TEMPS",
        "Pourquoi le graphique indique-t-il l'éclat vers le haut ?",
        "L'échelle de magnitude MAG est inversée : plus le nombre est petit, plus l'étoile est brillante. Le temps indique quand la lumière est mesurée.",
        "Lisez l'échelle : une étoile 9,0m est environ 1,58 fois plus brillante qu'une étoile 9,5m. 5 mag correspondent à un rapport de flux 100.",
        "JD Mid : date julienne, compte continu des jours. Pour une image, utilisez le milieu de l'exposition (JD début + JD fin)/2 avec une échelle temporelle correcte.",
        "Le zoom change l'image : la même dispersion paraît plus grande avec un axe agrandi. Lisez les graduations."
      ],
      [
        "BANDES PHOTOMÉTRIQUES",
        "Pourquoi TG et V ne sont-elles pas la même mesure ?",
        "Les filtres et canaux répondent à différentes régions du spectre. Une même étoile peut donc avoir des magnitudes différentes selon la bande.",
        "TG, canal vert : avec photométrie verte Seestar et IRCUT, sans transformation, indiquez TG. Johnson V est une bande standard distincte.",
        "La couleur importe : l'écart TG–V dépend de la couleur, de la caméra et de l'atmosphère ; pas de décalage universel.",
        "Dans AstroLab : choisissez TG pour une série TG. Toutes affiche les bandes séparément. V exige une transformation validée ; elle est actuellement différée. Dans le fichier : FILT=TG, TRANS=NO ; TRANS=YES seulement après une transformation validée."
      ],
      [
        "INCERTITUDE",
        "Pourquoi de petites barres ne garantissent-elles pas l'exactitude ?",
        "MERR estime l'incertitude d'une mesure. Répétabilité et justesse diffèrent : une balance peut reproduire la même erreur.",
        "Dispersion aléatoire : grandes barres, estimation moins déterminée ; petites barres, incertitude estimée moindre si les conditions sont remplies.",
        "Biais systématique : toutes les mesures peuvent être décalées par l'étalonnage ou une étoile erronée. Les comparaisons C et K indépendant contrôlent l'échelle.",
        "MERR inconnue : n'inventez pas de nombre. L'archive indique inconnue ; l'analyse ne doit pas surpondérer ces points."
      ],
      [
        "PULSATIONS",
        "À quoi ressemblent les pulsations stellaires ?",
        "Certaines étoiles changent périodiquement de taille et de température, donc d'éclat. Selon le type, les variations prennent des heures, jours ou mois.",
        "Rapides : les RR Lyrae présentent souvent une montée rapide et un déclin plus lent ; les HADS, comme SZ Lyn, peuvent varier en quelques heures.",
        "Lentes : les céphéides comme δ Cep varient en jours ; les Miras comme o Cet en mois.",
        "Intérêt des observations : les mesures successives aident à trouver la période et le maximum. La forme seule ne détermine pas le type."
      ],
      [
        "ÉCLIPSES ET TRANSITS",
        "À quoi ressemble une éclipse ou un transit ?",
        "Quand un objet masque une partie de la lumière d'un autre, le flux diminue. La baisse peut être profonde ou très faible.",
        "EA — Algol : minima souvent marqués et portion relativement stable hors éclipse.",
        "EW — W UMa : les binaires de contact changent continuellement d'éclat, avec deux minima par période orbitale.",
        "Transit planétaire : souvent faible. Il faut une série stable avant, pendant et après l'événement ; le regroupement peut l'atténuer."
      ],
      [
        "ÉRUPTIONS ET LIMITES",
        "Comment distinguer une éruption, une non-détection et une erreur ?",
        "Une variation réelle doit être vérifiée. Si l'étoile n'est pas détectée jusqu'à une limite connue, l'information est utile mais son éclat exact reste inconnu.",
        "Éruption : peut être brève et réelle. Vérifiez les images originales et des observations indépendantes ; respectez la campagne.",
        "Limite : plus faible que 14,5m signifie non détectée jusqu'à cette limite. L'étoile peut être bien plus faible ; ne prenez pas 14,5 pour MAG.",
        "Point inhabituel : interférence ou événement réel. Vérifiez l'image et répétez la série ; ne le supprimez pas automatiquement pour sa forme."
      ],
      [
        "COMPARAISON ET SATURATION",
        "À quoi servent C, K et le contrôle ADU ?",
        "Les comparaisons fixent l'échelle d'éclat, une étoile de contrôle la vérifie indépendamment. Si le pixel sature, une partie de l'information est perdue.",
        "C — comparaisons : comme des poids connus sur une balance ; leur signal mesuré étalonne la cible.",
        "K — contrôle indépendant : cette étoile ne fait pas partie de l'ensemble C. PRO la choisit automatiquement si les données le permettent. L'éclat catalogue n'est pas une mesure.",
        "Saturation : maximum 16 bits 65 535 ADU n'est pas une limite universelle de linéarité. Réduisez la pose ; l'éclat exact saturé ne peut être récupéré."
      ],
      [
        "QUALITÉ DES OBSERVATIONS",
        "Comment savoir si une courbe est fiable ?",
        "Atmosphère, nuages, mauvais étalonnage et saturation influencent les mesures. Mieux vaut examiner les originaux que se fier à une belle courbe.",
        "Hauteur et nuages : une étoile basse traverse davantage d'atmosphère ; vers 20°, la masse d'air est environ 2,9. Estimation, pas une limite universelle.",
        "Contrôles AstroLab : cible, bande, heure, étalonnage, C et K, saturation, MERR et doublons. AMASS n'est pas inventée si le site est inconnu.",
        "Résultat et transmission : comparez avec AAVSO dans une bande compatible. Préparation, transmission manuelle et acceptation diffèrent ; n'envoyez pas les données de test."
      ]
    ],
    "zh": [
      [
        "坐标轴与时间",
        "为什么更亮的恒星在图表上更高？",
        "星等 MAG 使用反向尺度：数值越小，恒星越亮。时间轴表明星光的测量时间。",
        "读数：9.0m 恒星比 9.5m 约亮 1.58 倍；相差 5 mag 对应 100 倍通量。",
        "JD Mid：儒略日是连续的日数计数；单帧使用曝光中点（JD 开始 + JD 结束）/2，并采用正确的时间标准。",
        "缩放只改变显示：同一离散程度在放大的轴上看起来更大。看刻度数值，而不只看曲线高度。"
      ],
      [
        "测光波段",
        "为什么 TG 和 V 不能视为同一种测量？",
        "不同滤镜和通道对光谱不同区域敏感，同一恒星在不同波段的星等可能不同。",
        "TG — 绿通道：IRCUT 下 Seestar 的原始绿色测光标为 TG，未作色彩变换。Johnson V 是另一标准波段。",
        "恒星颜色很重要：TG 与 V 的差异取决于颜色、相机和大气，没有通用固定偏移。",
        "AstroLab 中的选择：TG 序列选择 TG；“全部”分开显示不同波段。只有经验证的变换才能使用 V；目前该变换暂缓。 文件中：FILT=TG、TRANS=NO；只有经过确认的变换才使用 TRANS=YES。"
      ],
      [
        "测量不确定度",
        "为什么短误差棒不保证准确？",
        "MERR 估计单次测量的不确定度。重复性不等于正确性：秤可能每次都出现相同误差。",
        "随机离散：较长误差棒表示不确定度较大；较短误差棒表示在满足条件时估计的不确定度较小。",
        "系统性偏移：校准或目标错误可能使所有点偏移；比较星 C 与独立校验星 K 有助于检查尺度。",
        "未知 MERR：不要填入编造的数值。档案显示“未知”，分析不应为这些点过度分配统计权重。"
      ],
      [
        "脉动变星",
        "恒星脉动看起来如何？",
        "有些恒星周期性改变大小和温度，造成亮度变化；不同类型的时间尺度为数小时、数天或数月。",
        "快速：RR Lyrae 常表现为快速上升和较慢下降；高振幅 δ Scuti（HADS），如 SZ Lyn，可在几小时内变化。",
        "缓慢：造父变星如 δ Cep 变化数天；米拉变星如 o Cet 变化数月。",
        "观测作用：连续测量有助于确定周期和极大时刻；单凭曲线形状不能确定恒星类别。"
      ],
      [
        "食与凌星",
        "食或凌星是什么样？",
        "当一个天体遮挡另一个天体的一部分光时，视光通量下降。亮度下降可能很深，也可能很小。",
        "EA — Algol型：通常有明显极小值，食外亮度相对平稳。",
        "EW — W UMa型：接触双星通常连续变化，每个轨道周期出现两个极小值。",
        "行星凌星：信号常较小；需要事件前、期间、之后的稳定序列。平均可能掩盖短时下降。"
      ],
      [
        "爆发与极限",
        "如何区分爆发、未检出和误差？",
        "可靠的亮度变化需要检查。如果在已知极限以内未检出恒星，这仍是有用信息，但精确星等未知。",
        "爆发：可能很短暂且真实。检查原始图像和独立观测，并遵循观测活动要求。",
        "极限星等：“暗于 14.5m”表示达到该极限仍未检出目标；目标可能暗得多。不要将 14.5 当作 MAG。",
        "单个异常点：可能是干扰，也可能是事件。检查原始图像和重复序列，不要仅根据曲线形状自动删除。"
      ],
      [
        "比较星与饱和",
        "为什么需要 C、K 和 ADU 检查？",
        "比较星确定星等尺度，校验星独立检查该尺度。光使像素饱和时，部分信息已丢失。",
        "C — 比较星：就像秤上已知的砝码，用测得的比较星信号校准目标。",
        "K — 独立校验星：不属于 C 的组合；有足够合格数据时，PRO 自动选取。星表星等不等于测量星等。",
        "饱和：16 位上限 65,535 ADU 并不是通用线性边界。发生饱和时缩短曝光；无法恢复饱和恒星的精确星等。"
      ],
      [
        "观测质量",
        "如何判断曲线是否可信？",
        "大气、云层、错误校准及饱和都会影响测量。检查原始图像比仅依赖漂亮曲线更重要。",
        "高度与云层：恒星越低，光穿过的大气路径越长；高度约 20° 时，大气质量约为 2.9，仅是估计而非通用边界。",
        "AstroLab 检查：核对目标、波段、时间、校准、比较星和 K、饱和、MERR 及重复项。观测地点未知时不要编造 AMASS。",
        "结果和提交：在兼容波段与 AAVSO 对比。文件准备、手动提交及接受是不同状态；不要提交测试数据。"
      ]
    ],
    "cs": [
      [
        "OSY A ČAS",
        "Proč je jasnější hvězda na grafu výše?",
        "Hvězdná velikost MAG má obrácenou stupnici: menší číslo znamená jasnější hvězdu. Časová osa ukazuje, kdy bylo světlo změřeno.",
        "Přečtěte stupnici: Hvězda 9,0m je asi 1,58krát jasnější než 9,5m. Pět magnitud odpovídá stonásobnému rozdílu toku.",
        "JD Mid: Juliánské datum je průběžný počet dní. Pro snímek se používá střed expozice: (JD začátku + JD konce)/2 se správným časovým standardem.",
        "Měřítko mění obrázek: Stejný rozptyl vypadá na zvětšené ose větší. Sledujte hodnoty dílků, ne pouze výšku křivky."
      ],
      [
        "FOTOMETRICKÁ PÁSMA",
        "Proč TG a V nejsou stejné měření?",
        "Různé filtry a kanály jsou citlivé na různé části spektra. Stejná hvězda může mít v různých pásmech odlišnou hvězdnou velikost.",
        "TG — zelený kanál: Původní zelená fotometrie Seestar s IRCUT se označuje TG, bez barevné transformace. Johnson V je samostatné standardní pásmo.",
        "Záleží na barvě hvězdy: Rozdíl TG–V závisí na barvě, kameře a atmosféře. Univerzální konstantní posun neexistuje.",
        "Výběr v AstroLab: Pro TG sérii zvolte TG. „Vše“ zobrazuje jednotlivá pásma odděleně. V je přípustné až po ověřené transformaci; ta je nyní odložena. V souboru: FILT=TG, TRANS=NO; TRANS=YES pouze po ověřené transformaci."
      ],
      [
        "NEJISTOTA",
        "Proč krátké chybové úsečky nezaručují přesnost?",
        "MERR odhaduje nejistotu jednotlivého měření. Opakovatelnost a správnost nejsou totéž: váha se může vždy mýlit stejně.",
        "Náhodný rozptyl: Dlouhé úsečky znamenají méně určitý odhad; krátké menší odhadovanou nejistotu při splnění podmínek.",
        "Systematický posun: Chybná kalibrace nebo nesprávná hvězda mohou posunout všechny body. Srovnávací C a nezávislá K pomáhají stupnici ověřit.",
        "Je-li MERR neznámé: Nevymýšlejte hodnotu. Archiv zobrazuje „neznámé“; analýza nemá těmto bodům přidělovat nepřiměřeně vysokou statistickou váhu."
      ],
      [
        "PULZUJÍCÍ HVĚZDY",
        "Jak vypadají pulzace hvězdy?",
        "Některé hvězdy periodicky mění velikost a teplotu, a tím svou jasnost. Podle typu to trvá hodiny, dny nebo měsíce.",
        "Rychlé: RR Lyrae často prudce zjasní a pomaleji slábnou; HADS, např. SZ Lyn, se mohou měnit v řádu hodin.",
        "Pomalé: Cefeidy, např. δ Cep, se mění ve dnech; miridy, např. o Cet, v měsících.",
        "Přínos pozorování: Postupná měření pomáhají najít periodu a čas maxima. Tvar jedné křivky sám neurčuje třídu hvězdy."
      ],
      [
        "ZÁKRYTY A TRANZITY",
        "Jak vypadá zákryt nebo tranzit?",
        "Když jeden objekt zakryje část světla druhého, pozorovaný tok klesne. Pokles jasnosti může být hluboký nebo velmi malý.",
        "EA — typ Algol: Obvykle nápadná minima a poměrně stálá jasnost mimo zákryty.",
        "EW — typ W UMa: Pro kontaktní dvojhvězdy jsou typické plynulé změny a dvě minima během oběžné periody.",
        "Tranzit planety: Často slabý signál. Potřebujete stabilní sérii před, během a po události. Průměrování může krátký pokles rozmazat."
      ],
      [
        "ZJASNĚNÍ A LIMITY",
        "Jak odlišit zjasnění od nezachycení či chyby?",
        "Důvěryhodná změna světla vyžaduje kontrolu. Pokud hvězdu nezachytíte do známé mezní velikosti, je to užitečná informace, ale přesná jasnost není známa.",
        "Zjasnění: Může být krátké a skutečné. Ověřte původní snímky a nezávislá pozorování, dodržujte požadavky kampaně.",
        "Mezní hvězdná velikost: „Slabší než 14,5m“ znamená, že objekt nebyl do této meze detekován; může být mnohem slabší. Nezaměňujte 14,5 za MAG.",
        "Jeden neobvyklý bod: Může jít o rušení i událost. Zkontrolujte snímek a opakovanou sérii; neodstraňujte jej automaticky jen podle tvaru křivky."
      ],
      [
        "SROVNÁNÍ A SATURACE",
        "K čemu slouží C, K a kontrola ADU?",
        "Srovnávací hvězdy určují stupnici jasnosti, kontrolní hvězda ji nezávisle ověřuje. Při saturaci pixelů se část informace ztrácí.",
        "C — srovnávací hvězdy: Jako známá závaží na váze, podle jejich změřeného signálu kalibrujeme cíl.",
        "K — nezávislá kontrola: Další hvězda nepatří do souboru C. PRO ji vybere automaticky, je-li dostatek vhodných dat. Katalogová jasnost není měření.",
        "Saturace: Maximum 16 bitů, 65 535 ADU, není univerzální hranice linearity. Při saturaci zkraťte expozici; přesnou jasnost saturované hvězdy již nezískáte."
      ],
      [
        "KVALITA POZOROVÁNÍ",
        "Jak poznat, zda křivce můžeme věřit?",
        "Atmosféra, mraky, chybná kalibrace a saturace ovlivňují měření. Lepší je zkontrolovat původní snímky, než důvěřovat pouze pěknému grafu.",
        "Výška a mraky: Čím níže je hvězda, tím delší cestu světlo atmosférou prochází. Při přibližně 20° je vzdušná hmota asi 2,9; odhad, nikoli univerzální hranice.",
        "Kontroly AstroLab: Ověřte cíl, pásmo, čas, kalibraci, C a K, saturaci, MERR a duplicity. Při neznámém místě se AMASS nevymýšlí.",
        "Výsledek a odeslání: Porovnávejte s AAVSO v kompatibilním pásmu. Příprava souboru, ruční odeslání a přijetí jsou různé stavy; testovací data neodesílejte."
      ]
    ]
  },
  "classic": {
    "ru": {
      "steps": [
        "Введите полученный код в Разделе 1 программы или в настройках наблюдателя.",
        "Выберите папку в Разделе 2, не отправляйте сырой CSV в WebObs.",
        "Раздел 1 — наблюдатель и звезда; Раздел 2 — исходные файлы и качество; Раздел 3 — конвертация. Сверка кривых справа.",
        "Если научный экспорт доступен, создайте файл в Разделе 3, затем вручную выберите его в WebObs и проверьте сообщения проверки.",
        "В Разделе 2 и на панели сверки изучите причину предупреждения. Не исключайте возможную вспышку без проверки.",
        "Нажмите «Открыть лабораторию» на графике в правой части Classic. Легенда объясняет источники."
      ]
    },
    "en": {
      "steps": [
        "Enter the assigned code in Section 1 or observer settings.",
        "Choose the folder in Section 2; do not upload raw CSV to WebObs.",
        "Section 1: observer and target; Section 2: source files and quality; Section 3: conversion. Inspect plots on the right.",
        "When eligible, prepare a file in Section 3, then select it manually in WebObs and review validation.",
        "In Section 2 and the comparison panel, investigate any warning; verify a possible flare before excluding it.",
        "Open the laboratory from the chart on the right in Classic. The legend explains each source."
      ]
    },
    "es": {
      "steps": [
        "Introduce el código asignado en la Sección 1 o ajustes del observador.",
        "Selecciona la carpeta en la Sección 2; no subas el CSV crudo a WebObs.",
        "Sección 1: observador y objetivo; Sección 2: archivos y calidad; Sección 3: conversión. Revisa las curvas a la derecha.",
        "Prepara el archivo apto en la Sección 3; selecciónalo manualmente en WebObs y revisa la validación.",
        "Revisa advertencias en la Sección 2 y el panel de comparación; verifica posibles fulguraciones.",
        "Abre el laboratorio desde la curva a la derecha del diseño clásico. Consulta la leyenda."
      ]
    },
    "de": {
      "steps": [
        "Zugewiesenen Code in Abschnitt 1 oder Beobachtereinstellungen eingeben.",
        "Ordner in Abschnitt 2 wählen; Roh-CSV nicht in WebObs hochladen.",
        "Abschnitt 1: Beobachter/Ziel; Abschnitt 2: Quelldateien/Qualität; Abschnitt 3: Konvertieren. Kurven rechts prüfen.",
        "Geeignete Datei in Abschnitt 3 erstellen, manuell in WebObs wählen, Validierung beachten.",
        "Warnungen in Abschnitt 2 und Vergleich prüfen; mögliche Flares verifizieren.",
        "Labor über die rechte Kurve im klassischen Design öffnen; Legende beachten."
      ]
    },
    "fr": {
      "steps": [
        "Saisissez le code attribué dans la section 1 ou les réglages observateur.",
        "Sélectionnez le dossier dans la section 2; ne déposez pas le CSV brut dans WebObs.",
        "Section 1: observateur/cible; section 2: fichiers/qualité; section 3: conversion. Courbes à droite.",
        "Préparez le fichier admissible en section 3, sélectionnez-le manuellement dans WebObs et vérifiez la validation.",
        "Examinez les avertissements en section 2 et dans la comparaison; vérifiez les éruptions possibles.",
        "Ouvrez le laboratoire depuis la courbe à droite dans le design classique; consultez la légende."
      ]
    },
    "zh": {
      "steps": [
        "在第 1 部分或观测者设置中输入分配的代码。",
        "在第 2 部分选择文件夹，不直接上传原始 CSV 至 WebObs。",
        "第 1 部分：观测者和目标；第 2 部分：源文件和质量；第 3 部分：转换。右侧检查曲线。",
        "数据合格时在第 3 部分准备文件，在 WebObs 手动选择并查看验证结果。",
        "在第 2 部分和对照面板检查警告原因，复核可能的耀发。",
        "在经典界面右侧曲线打开实验室，查看来源图例。"
      ]
    },
    "cs": {
      "steps": [
        "Přidělený kód zadejte v oddílu 1 nebo nastavení pozorovatele.",
        "Složku vyberte v oddílu 2; původní CSV neodesílejte do WebObs.",
        "Oddíl 1: pozorovatel a cíl; oddíl 2: soubory a kvalita; oddíl 3: konverze. Křivky vpravo.",
        "Vhodný soubor vytvořte v oddílu 3, ručně vyberte ve WebObs a zkontrolujte validaci.",
        "Varování prověřte v oddílu 2 a porovnání; ověřte možné vzplanutí.",
        "Otevřete laboratoř z křivky vpravo v klasickém rozhraní; sledujte legendu."
      ]
    }
  },
  "captions": {
    "ru": [
      "Учебная схема, не реальные измерения.",
      "Исторические числа W UMa, не текущая сессия.",
      "Оригинальная фотография обложки.",
      "Источник"
    ],
    "en": [
      "Teaching schematic, not real measurements.",
      "Historical W UMa numbers, not the current session.",
      "Original cover photograph.",
      "Source"
    ],
    "es": [
      "Esquema didáctico, no mediciones reales.",
      "Cifras históricas de W UMa, no la sesión actual.",
      "Fotografía original de portada.",
      "Fuente"
    ],
    "de": [
      "Lehrschema, keine realen Messdaten.",
      "Historische W UMa-Zahlen, nicht die aktuelle Sitzung.",
      "Ursprüngliches Titelfoto.",
      "Quelle"
    ],
    "fr": [
      "Schéma pédagogique, pas de mesures réelles.",
      "Chiffres historiques de W UMa, pas la session actuelle.",
      "Photographie originale de couverture.",
      "Source"
    ],
    "zh": [
      "教学示意图，并非实际观测数据。",
      "W UMa 历史数据，并非当前观测。",
      "原始封面照片。",
      "来源"
    ],
    "cs": [
      "Výukové schéma, nikoli skutečná měření.",
      "Historické údaje W UMa, nikoli aktuální relace.",
      "Původní fotografie obálky.",
      "Zdroj"
    ]
  }
};
const refs = {"beginner": {"0": ["https://aavso.org/getting-started/"], "1": ["https://archive.aavso.org/variables-what-are-they-why-observe-them/"], "2": ["https://aavso.org/stellar-photometry/"], "3": ["https://aavso.org/register-as-an-observer/", "https://aavso.org/search-and-download-data/"], "4": ["https://us.seestar.com/blogs/tutorial/how-to-use-seestars-photometry-feature"], "5": ["https://vsx.aavso.org/", "https://apps.aavso.org/vsp/"], "6": ["https://us.seestar.com/blogs/tutorial/how-to-use-seestars-photometry-feature", "https://archive.aavso.org/suggested-observing-cadences-variable-star-types/"], "7": ["https://us.seestar.com/blogs/tutorial/simulated-stargazing", "https://mintaka.aavso.org/aavso-extended-file-format"], "9": ["https://apps.aavso.org/v2/data/submit/photometry/"], "10": ["https://mintaka.aavso.org/aavso-extended-file-format"], "11": ["https://aavso.org/contributing-data/"], "12": ["https://mintaka.aavso.org/dslr-camera-photometry-guide"], "13": ["https://us.seestar.com/blogs/tutorial/simulated-stargazing", "https://mintaka.aavso.org/dslr-camera-photometry-guide"], "17": ["https://aavso.org/stellar-photometry/"], "19": ["https://archive.aavso.org/vstar/", "https://vsx.aavso.org/"], "20": ["https://mintaka.aavso.org/dslr-camera-photometry-guide"]}, "graph": {"0": ["https://aavso.org/stellar-photometry/"], "1": ["https://mintaka.aavso.org/dslr-camera-photometry-guide", "https://mintaka.aavso.org/aavso-extended-file-format"], "2": ["https://mintaka.aavso.org/dslr-camera-photometry-guide"], "3": ["https://archive.aavso.org/types-of-variables-guide-for-beginners/"], "4": ["https://vsx.aavso.org/index.php?view=about.vartypes"], "5": ["https://mintaka.aavso.org/aavso-extended-file-format"], "6": ["https://mintaka.aavso.org/dslr-camera-photometry-guide"], "7": ["https://mintaka.aavso.org/aavso-extended-file-format"]}};
const ux = !!document.querySelector('link[href*="astrolab_ux_shell.css"]');
const edition = ux ? 'ux' : 'classic';
const esc = s => String(s).replace(/[&<>"]/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[ch]));
const locales=['ru','en','es','de','fr','zh','cs','ber'];
function checkedRows(kind,l){return (data[kind][l]||data[kind].en).map(row=>row.slice());}
function classicize(rows,l){
  if(ux)return;
  // Classic uses original sections; do not promise the UX five-step wizard there.
  const a=(data.classic[l]||data.classic.en).steps;
  const title={ru:'Как обработать наблюдение в AstroLab?',en:'How do you process an observation in AstroLab?',es:'¿Cómo se procesa una observación en AstroLab?',de:'Wie verarbeitet man eine Beobachtung in AstroLab?',fr:'Comment traiter une observation dans AstroLab ?',zh:'如何在 AstroLab 处理观测？',cs:'Jak zpracovat pozorování v AstroLab?'};
  rows[3][5]=a[0]; rows[7][5]+=' '+a[1]; rows[8][1]=title[l]||title.en;
  rows[8][3]=a[2]; rows[8][4]=a[4]; rows[8][5]=a[3]; rows[9][3]=a[3];
  rows[16][3]+=' '+a[4]; rows[17][4]+=' '+a[5];
}
function labels(l){return data.captions[l]||data.captions.en;}
function banner(l,text){return l==='ber' ? 'English (Taglizit) • '+text : text;}
const academyCaptions = {
  "ru": {
    "b01": "Оригинальная фотография обложки.",
    "b02": "Пример: наблюдатели дополняют друг друга во времени.",
    "b03": "Разница в 1 звёздную величину соответствует отношению потоков 2,512.",
    "b04": "Условный пример: код связывает наблюдение с его автором.",
    "b05": "Наведение, фокусировка, выбор цели и начало записи.",
    "b06": "Карточка цели в интерфейсе Радара.",
    "b07": "Учебный пример: четыре кадра, четыре измерения блеска.",
    "b08": "Структура папки объекта и альтернативный доступ по Wi-Fi.",
    "b09": "Первый шаг: выберите звезду и подтвердите цель в каталогах.",
    "b10": "Подготовленный файл передаётся вручную; экспорт не равен отправке.",
    "b11": "Четыре распространённые ошибки и способы их избежать.",
    "b12": "Последовательность практического задания: планирование, съёмка, результат.",
    "b13": "Выдержка: оценка до съёмки и проверка пробного кадра.",
    "b14": "Сохранение отдельных FITS и различие TG и Johnson V.",
    "b15": "Режим зависит от исходных данных и результата проверки.",
    "b16": "Исторический пример W UMa: разница оценок не доказывает истинный блеск.",
    "b17": "Исторические числа W UMa: прочитано 113, измерено 77, допустимо 0.",
    "b18": "Пример кривой блеска; меньшая MAG означает более яркую звезду.",
    "b19": "Фильтрация меняет выбранные точки анализа, но не исходные данные.",
    "b20": "Пример сложения измерений по фазе для проверяемого периода.",
    "b21": "Примеры расчётов; оценки не гарантируют научную пригодность."
  },
  "en": {
    "b01": "Original cover photograph.",
    "b02": "Example: observers complement one another over time.",
    "b03": "One magnitude corresponds to a flux ratio of 2.512.",
    "b04": "Illustration: the code links an observation to its author.",
    "b05": "Pointing, focus, target selection and logging.",
    "b06": "Target card in the Radar interface.",
    "b07": "Illustration: four frames and four brightness measurements.",
    "b08": "Object folder structure and alternative Wi-Fi access.",
    "b09": "Step 1: select the star and verify the target in the catalogues.",
    "b10": "The prepared file is submitted manually; export is not submission.",
    "b11": "Four common mistakes and how to avoid them.",
    "b12": "Practice sequence: planning, capture and result.",
    "b13": "Exposure: estimate beforehand and check a trial frame.",
    "b14": "Saving individual FITS and distinguishing TG from Johnson V.",
    "b15": "Mode depends on source data and validation.",
    "b16": "Historical W UMa example: the difference does not establish true brightness.",
    "b17": "Historical W UMa counts: 113 read, 77 measured, 0 eligible.",
    "b18": "Example light curve: smaller MAG means a brighter star.",
    "b19": "Filtering selects points for analysis without changing source data.",
    "b20": "Example of folding measurements for a period under review.",
    "b21": "Calculation examples; estimates do not guarantee scientific suitability."
  },
  "es": {
    "b01": "Fotografía original de portada.",
    "b02": "Ejemplo: los observadores se complementan en el tiempo.",
    "b03": "Una magnitud equivale a una razón de flujo de 2,512.",
    "b04": "Ejemplo: el código vincula una observación con su autor.",
    "b05": "Apuntamiento, enfoque, selección del objetivo e inicio del registro.",
    "b06": "Ficha del objetivo en la interfaz del Radar.",
    "b07": "Ejemplo didáctico: cuatro fotogramas y cuatro medidas de brillo.",
    "b08": "Estructura de la carpeta del objeto y acceso alternativo por Wi-Fi.",
    "b09": "Paso 1: elija la estrella y confirme el objetivo en los catálogos.",
    "b10": "El archivo preparado se envía manualmente; exportar no es enviar.",
    "b11": "Cuatro errores frecuentes y cómo evitarlos.",
    "b12": "Secuencia de práctica: planificar, capturar y obtener el resultado.",
    "b13": "Exposición: estimar antes y comprobar un fotograma de prueba.",
    "b14": "Guardar FITS individuales y distinguir TG de Johnson V.",
    "b15": "El modo depende de los datos de origen y su validación.",
    "b16": "Ejemplo histórico W UMa: la diferencia no prueba el brillo real.",
    "b17": "W UMa histórico: 113 leídos, 77 medidos, 0 admisibles.",
    "b18": "Ejemplo de curva: una MAG menor indica mayor brillo.",
    "b19": "El filtrado selecciona puntos sin cambiar los datos originales.",
    "b20": "Ejemplo de plegado en fase para un período en evaluación.",
    "b21": "Ejemplos de cálculo; las estimaciones no garantizan la validez científica."
  },
  "de": {
    "b01": "Originales Titelbild.",
    "b02": "Beispiel: Beobachter ergänzen sich zeitlich.",
    "b03": "Eine Magnitude entspricht einem Flussverhältnis von 2,512.",
    "b04": "Beispiel: Der Code verknüpft die Beobachtung mit ihrem Urheber.",
    "b05": "Ausrichten, fokussieren, Ziel wählen und aufzeichnen.",
    "b06": "Zielkarte in der Radar-Oberfläche.",
    "b07": "Lehrbeispiel: vier Bilder und vier Helligkeitsmessungen.",
    "b08": "Objektordner und alternativer WLAN-Zugriff.",
    "b09": "Schritt 1: Stern wählen und das Ziel in den Katalogen überprüfen.",
    "b10": "Die vorbereitete Datei wird manuell gesendet; Export ist keine Übermittlung.",
    "b11": "Vier häufige Fehler und wie man sie vermeidet.",
    "b12": "Übungsablauf: Planung, Aufnahme und Ergebnis.",
    "b13": "Belichtung vorher schätzen und Testaufnahme prüfen.",
    "b14": "Einzelne FITS speichern und TG von Johnson V unterscheiden.",
    "b15": "Der Modus hängt von Quelldaten und Prüfung ab.",
    "b16": "Historisches W-UMa-Beispiel: Die Differenz beweist nicht die wahre Helligkeit.",
    "b17": "Historische W-UMa-Zahlen: 113 gelesen, 77 gemessen, 0 zulässig.",
    "b18": "Beispiel einer Lichtkurve: kleinere MAG bedeutet heller.",
    "b19": "Filter wählen Analysepunkte aus, ohne Quelldaten zu ändern.",
    "b20": "Beispiel einer Phasenfaltung für eine zu prüfende Periode.",
    "b21": "Rechenbeispiele; Schätzungen garantieren keine wissenschaftliche Eignung."
  },
  "fr": {
    "b01": "Photographie de couverture originale.",
    "b02": "Exemple : les observateurs se complètent dans le temps.",
    "b03": "Une magnitude correspond à un rapport de flux de 2,512.",
    "b04": "Exemple : le code relie une observation à son auteur.",
    "b05": "Pointage, mise au point, choix de la cible et enregistrement.",
    "b06": "Fiche de la cible dans l’interface du Radar.",
    "b07": "Exemple : quatre images et quatre mesures de l’éclat.",
    "b08": "Structure du dossier de l’objet et autre accès par Wi-Fi.",
    "b09": "Étape 1 : choisir l’étoile et vérifier la cible dans les catalogues.",
    "b10": "Le fichier préparé est envoyé manuellement ; exporter n’est pas soumettre.",
    "b11": "Quatre erreurs fréquentes et comment les éviter.",
    "b12": "Séquence pratique : planification, acquisition et résultat.",
    "b13": "Exposition : estimer avant, puis vérifier une image test.",
    "b14": "Enregistrement de FITS individuels et distinction entre TG et Johnson V.",
    "b15": "Le mode dépend des données sources et de leur validation.",
    "b16": "Exemple historique W UMa : l’écart ne prouve pas l’éclat réel.",
    "b17": "W UMa historique : 113 lues, 77 mesurées, 0 admissible.",
    "b18": "Exemple de courbe : une MAG plus faible indique un astre plus brillant.",
    "b19": "Le filtrage sélectionne des points sans modifier les données sources.",
    "b20": "Exemple de repliement en phase pour une période à vérifier.",
    "b21": "Exemples de calcul ; les estimations ne garantissent pas la validité scientifique."
  },
  "zh": {
    "b01": "原创封面照片。",
    "b02": "示例：不同观测者在时间上相互补充。",
    "b03": "相差一个星等对应约 2.512 倍的光通量比。",
    "b04": "示意：代码将观测记录与观测者关联起来。",
    "b05": "指向、对焦、选择目标并开始记录。",
    "b06": "雷达界面的目标卡片。",
    "b07": "教学示例：四张图像帧和四次亮度测量。",
    "b08": "天体文件夹结构与通过 Wi-Fi 访问的另一种方式。",
    "b09": "第 1 步：选择恒星并在星表中核对目标。",
    "b10": "准备好的文件需手动提交；导出不等于提交。",
    "b11": "四种常见错误及其避免方法。",
    "b12": "练习流程：规划、拍摄与结果。",
    "b13": "曝光：先估算，再检查测试图像。",
    "b14": "保存独立 FITS，并区分 TG 和 Johnson V。",
    "b15": "模式取决于原始数据及验证结果。",
    "b16": "W UMa 历史示例：差异不能证明真实亮度。",
    "b17": "W UMa 历史数据：已读取 113，已测量 77，可导出 0。",
    "b18": "光变曲线示例：MAG 越小，星越亮。",
    "b19": "筛选只选择分析点，不改变原始数据。",
    "b20": "按待验证周期进行相位折叠的示例。",
    "b21": "计算示例；估算不能保证科学适用性。"
  },
  "cs": {
    "b01": "Původní titulní fotografie.",
    "b02": "Příklad: pozorovatelé se v čase doplňují.",
    "b03": "Rozdíl jedné magnitudy odpovídá poměru toku 2,512.",
    "b04": "Příklad: kód spojuje pozorování s jeho autorem.",
    "b05": "Zaměření, zaostření, výběr cíle a spuštění záznamu.",
    "b06": "Karta cíle v rozhraní Radaru.",
    "b07": "Výukový příklad: čtyři snímky a čtyři měření jasnosti.",
    "b08": "Struktura složky objektu a alternativní přístup přes Wi-Fi.",
    "b09": "Krok 1: Vyberte hvězdu a ověřte cíl v katalozích.",
    "b10": "Připravený soubor se odesílá ručně; export není odeslání.",
    "b11": "Čtyři časté chyby a jak jim předejít.",
    "b12": "Praktický postup: plán, snímání a výsledek.",
    "b13": "Expozice: předem odhadnout a ověřit zkušebním snímkem.",
    "b14": "Uložení jednotlivých FITS a rozdíl mezi TG a Johnson V.",
    "b15": "Režim závisí na zdrojových datech a výsledku ověření.",
    "b16": "Historický příklad W UMa: rozdíl nedokazuje skutečnou jasnost.",
    "b17": "Historické počty W UMa: 113 načteno, 77 změřeno, 0 přípustných.",
    "b18": "Příklad světelné křivky: menší MAG znamená jasnější hvězdu.",
    "b19": "Filtr vybírá body k analýze, nemění zdrojová data.",
    "b20": "Příklad fázového složení měření pro ověřovanou periodu.",
    "b21": "Příklady výpočtů; odhady nezaručují vědeckou použitelnost."
  }
};
function asset(kind,i,l){const a=l==='ber'?'en':l;return 'assets/academy_review/'+a+'/'+(kind==='beginner'?'guide_b'+String(i+1).padStart(2,'0')+'.jpg':'graph_slide_'+(i+1)+'.png');}
function htmlRefs(kind,i,l){
  const u=refs[kind][i]||[];
  return u.map((href,j)=>'<a href="'+esc(href)+'" target="_blank" rel="noopener noreferrer">'+esc(labels(l)[3]+' '+(j+1)+' ↗')+'</a>').join(' · ');
}
function apply(packs,kind){
 for(const l of locales){
  const p=packs[l]; if(!p)continue;
  const rows=checkedRows(kind,l), oldTabs=p.tabs.slice(), cap=labels(l);
  if(kind==='beginner')classicize(rows,l);
  p.tabs=rows.map((r,i)=>l==='ber'?(oldTabs[i]||((i+1)+'. '+r[0])):((i+1)+'. '+r[0]));
  p.slides=rows.map((r,i)=>{
   const s={type:kind==='beginner'&&i===0?'hero':'lesson',kicker:esc(banner(l,r[0])),headline:esc(r[1]),callout:esc(r[2]),steps:r.slice(3).map(esc),img:asset(kind,i,l),caption:kind==='beginner'?esc(academyCaptions[l==='ber'?'en':l]['b'+String(i+1).padStart(2,'0')]):''};
   // Owner-approved: do not render bibliographic links in either course; refs remain in source.
   return s;
  });
 }
}
window.AstroLabGuideRevision=Object.freeze({beginner:p=>apply(p,'beginner'),graph:p=>apply(p,'graph'),edition});
})();
