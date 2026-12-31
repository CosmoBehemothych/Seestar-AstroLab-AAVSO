/* Seestar AstroLab — task-oriented presentation shell.
 * The scientific engine owns all workflow modes, data and export decisions.
 * This module moves existing DOM nodes, never clones inputs or reimplements
 * measurements. Its only state is navigation / presentation state.
 */
(function installAstrolabUxShell() {
  "use strict";
  if (window.AstroLabUXShell) return;
  const $ = id => document.getElementById(id);
  const app = $("appShell"), layout = app?.querySelector(".layout");
  const originalHeader = $("stickyHeaderContainer");
  const radar = $("v6RadarDock"), left = layout?.querySelector(".left-col");
  const right = layout?.querySelector(".right-col");
  if (![app, layout, originalHeader, radar, left, right].every(Boolean)) return;

  // New strings only. Existing i18n tables and original text stay untouched.
  const packs = {
    ru: {
      home:"Главная", radar:"Радар целей", session:"Новое наблюдение", lab:"Кривые блеска", fits:"PRO FITS", observations:"Мои наблюдения", learn:"Справка и обучение", settings:"Настройки",
      plan:"Планировать", measure:"Измерить", analyse:"Анализировать", archive:"Архив", help:"Помощь", profile:"Параметры",
      homeSub:"От выбора цели до проверки пригодности данных для науки.", radarSub:"Найдите подходящую звезду. Проверьте видимость, выдержку и риск пересвета.", sessionSub:"Выберите режим, звезду и исходные файлы. Проверьте качество перед экспортом.", labSub:"Сравните свои измерения с каталогом AAVSO и изучите форму кривой.", fitsSub:"Измеряйте исходные кадры, сверяйте звёзды и научные ограничения.", observationsSub:"История сессий, по звёздам и журнал конвертаций.", learnSub:"Пошаговое обучение и объяснение графиков из AstroLab.", settingsSub:"Язык, телескоп, площадка, каталог, уведомления и диагностика.",
      context:"Параметры наблюдателя и быстрые действия", back:"Назад", nav:"Основная навигация", next:"Открыть", start:"Начать", resume:"Текущая сессия", select:"Планировать наблюдение", selectSub:"Радар, приоритеты, видимость и информация о звёздах.", process:"Обработать данные", processSub:"Покадровый CSV, лаборатория или исходные FITS.", study:"Изучить кривую", studySub:"Графики блеска, фаза и сравнение наблюдений.", support:"Проект и партнёры", about:"О программе и авторе", author:"Поддержать автора", aavso:"Поддержать AAVSO", seestar:"Сайт Seestar",
      more:"Другие инструменты", weather:"Условия наблюдений", weatherHint:"Актуальные сведения из шапки программы. Откройте параметры, чтобы изменить площадку.", weatherOpen:"Параметры и небо", activeMode:"Активный режим", target:"Выбранная звезда", notSelected:"Не выбрано", safety:"Проверка научного качества", safetyHint:"Открытие раздела не меняет режим измерения, данные или разрешение экспорта.", inspect:"Проверить сессию", proHint:"Чтобы измерять FITS, явно выберите существующий режим PRO. Переход между разделами не меняет научный режим.", activatePro:"Включить режим FITS-фотометрии", proShow:"Открыть инструменты FITS", guideStart:"С чего начать", guideStartSub:"21 урок: подготовка, наблюдение, проверка и AAVSO.", guideGraph:"Как читать графики", guideGraphSub:"8 уроков: оси, полосы, погрешность, типы переменных и качество.", obsOpen:"Открыть историю и журнал", settingsOpen:"Открыть параметры", settingsHint:"Настройки ниже — настоящий интерфейс приложения. Они работают как раньше.", labFull:"Открыть лабораторию на весь экран", labHint:"В полноэкранной лаборатории доступны фаза, анализ, фильтры, история других участников и справка.", navHint:"Разделы сохраняют текущую сессию.", original:"Исходные быстрые действия", tools:"Инструменты", showContext:"Показать параметры", hideContext:"Скрыть параметры", warning:"Статус проверки", modeExport:"CSV-фотометрия", modeLab:"Только лаборатория", modePro:"FITS-фотометрия PRO", journal:"Архив данных и статусы отправки"
    },
    en: {
      home:"Home", radar:"Target radar", session:"New observation", lab:"Light curves", fits:"PRO FITS", observations:"My observations", learn:"Help and learning", settings:"Settings",
      plan:"Plan", measure:"Measure", analyse:"Analyse", archive:"Archive", help:"Help", profile:"Preferences",
      homeSub:"From choosing a target to checking scientific data quality.", radarSub:"Find a suitable star. Review visibility, exposure and saturation risk.", sessionSub:"Select the mode, target and source files. Review quality before export.", labSub:"Compare your measurements with AAVSO and study the shape of the curve.", fitsSub:"Measure source frames and check stars and scientific restrictions.", observationsSub:"Session and per-star history, plus the conversion journal.", learnSub:"Step-by-step tutorials and reading curves in AstroLab.", settingsSub:"Language, telescope, site, catalogue, notifications and diagnostics.",
      context:"Observer context and quick actions", back:"Back", nav:"Main navigation", next:"Open", start:"Start", resume:"Current session", select:"Plan an observation", selectSub:"Radar, priorities, visibility and star details.", process:"Process your data", processSub:"Per-frame CSV, research laboratory or source FITS.", study:"Explore a curve", studySub:"Light curves, phase and comparison.", support:"Project and partners", about:"About the app and author", author:"Support the author", aavso:"Support AAVSO", seestar:"Seestar website",
      more:"Other tools", weather:"Observing conditions", weatherHint:"Live information from the app header. Open settings to change your site.", weatherOpen:"Context and sky", activeMode:"Current mode", target:"Selected target", notSelected:"Not selected", safety:"Scientific quality review", safetyHint:"Opening a section does not change the measurement mode, data, or export eligibility.", inspect:"Review session", proHint:"To measure FITS, explicitly select the existing PRO mode. Navigation does not change the scientific mode.", activatePro:"Activate FITS photometry mode", proShow:"Open FITS tools", guideStart:"Getting started", guideStartSub:"21 lessons: preparation, observing, verification and AAVSO.", guideGraph:"Reading graphs", guideGraphSub:"8 lessons: axes, bands, uncertainty, types of variables and quality.", obsOpen:"Open history and journal", settingsOpen:"Open preferences", settingsHint:"The settings below are the application's actual controls and work as before.", labFull:"Open full-screen laboratory", labHint:"The full-screen laboratory includes phase, analysis, filters, other observers' history and help.", navHint:"Sections preserve the current session.", original:"Original quick actions", tools:"Tools", showContext:"Show context", hideContext:"Hide context", warning:"Review status", modeExport:"CSV photometry", modeLab:"Laboratory only", modePro:"PRO FITS photometry", journal:"Data archive and submission status"
    },
    es: {
      home:"Inicio", radar:"Radar de objetivos", session:"Nueva observación", lab:"Curvas de luz", fits:"PRO FITS", observations:"Mis observaciones", learn:"Ayuda y aprendizaje", settings:"Ajustes",
      plan:"Planificar", measure:"Medir", analyse:"Analizar", archive:"Archivo", help:"Ayuda", profile:"Preferencias",
      homeSub:"Desde elegir el objetivo hasta comprobar la calidad científica.", radarSub:"Encuentra una estrella adecuada; revisa visibilidad, exposición y saturación.", sessionSub:"Elige modo, estrella y archivos. Revisa la calidad antes de exportar.", labSub:"Compara las medidas con AAVSO y estudia la forma de la curva.", fitsSub:"Mide imágenes originales y verifica estrellas y restricciones científicas.", observationsSub:"Historial por sesión y estrella, y registro de conversiones.", learnSub:"Guías de AstroLab paso a paso y lectura de gráficos.", settingsSub:"Idioma, telescopio, emplazamiento, catálogo, avisos y diagnóstico.",
      context:"Observador y acciones rápidas", back:"Atrás", nav:"Navegación principal", next:"Abrir", start:"Empezar", resume:"Sesión actual", select:"Planificar observación", selectSub:"Radar, prioridades, visibilidad e información de estrellas.", process:"Procesar datos", processSub:"CSV por fotograma, laboratorio o FITS originales.", study:"Estudiar curva", studySub:"Curvas de luz, fase y comparación.", support:"Proyecto y colaboradores", about:"Sobre la aplicación y el autor", author:"Apoyar al autor", aavso:"Apoyar a AAVSO", seestar:"Sitio Seestar",
      more:"Otras herramientas", weather:"Condiciones de observación", weatherHint:"Datos actuales del encabezado. Abre los ajustes para cambiar el lugar.", weatherOpen:"Contexto y cielo", activeMode:"Modo actual", target:"Objetivo elegido", notSelected:"Sin seleccionar", safety:"Revisión de calidad científica", safetyHint:"Abrir una sección no modifica el modo de medición, los datos ni la autorización de exportación.", inspect:"Revisar sesión", proHint:"Para medir FITS selecciona explícitamente el modo PRO existente. La navegación no cambia el modo científico.", activatePro:"Activar fotometría FITS", proShow:"Abrir herramientas FITS", guideStart:"Primeros pasos", guideStartSub:"21 lecciones: preparación, observación, verificación y AAVSO.", guideGraph:"Leer gráficos", guideGraphSub:"8 lecciones: ejes, bandas, incertidumbre, tipos y calidad.", obsOpen:"Abrir historial y registro", settingsOpen:"Abrir preferencias", settingsHint:"Los controles reales de la aplicación funcionan igual que antes.", labFull:"Abrir laboratorio a pantalla completa", labHint:"Fase, análisis, filtros, historial de otros observadores y ayuda.", navHint:"Las secciones conservan la sesión actual.", original:"Acciones rápidas originales", tools:"Herramientas", showContext:"Mostrar contexto", hideContext:"Ocultar contexto", warning:"Estado de revisión", modeExport:"Fotometría CSV", modeLab:"Solo laboratorio", modePro:"Fotometría FITS PRO", journal:"Archivo y estado de envío"
    },
    de: {
      home:"Startseite", radar:"Zielradar", session:"Neue Beobachtung", lab:"Lichtkurven", fits:"PRO FITS", observations:"Meine Beobachtungen", learn:"Hilfe und Lernen", settings:"Einstellungen",
      plan:"Planen", measure:"Messen", analyse:"Analysieren", archive:"Archiv", help:"Hilfe", profile:"Optionen",
      homeSub:"Von der Zielwahl zur Prüfung wissenschaftlicher Datenqualität.", radarSub:"Wähle einen geeigneten Stern; prüfe Sichtbarkeit, Belichtung und Sättigungsrisiko.", sessionSub:"Modus, Stern und Quelldateien wählen. Qualität vor dem Export prüfen.", labSub:"Vergleiche deine Messungen mit AAVSO und untersuche die Kurvenform.", fitsSub:"Miss Originalbilder und prüfe Sterne und wissenschaftliche Einschränkungen.", observationsSub:"Sitzungs- und Sternverlauf sowie Konvertierungsjournal.", learnSub:"Schritt-für-Schritt-Anleitungen und Lichtkurven in AstroLab.", settingsSub:"Sprache, Teleskop, Standort, Katalog, Hinweise und Diagnose.",
      context:"Beobachterkontext und Schnellaktionen", back:"Zurück", nav:"Hauptnavigation", next:"Öffnen", start:"Starten", resume:"Aktuelle Sitzung", select:"Beobachtung planen", selectSub:"Radar, Prioritäten, Sichtbarkeit und Sterninformationen.", process:"Daten verarbeiten", processSub:"Einzelbild-CSV, Labor oder Original-FITS.", study:"Kurve untersuchen", studySub:"Lichtkurven, Phase und Vergleich.", support:"Projekt und Partner", about:"Über die App und den Autor", author:"Autor unterstützen", aavso:"AAVSO unterstützen", seestar:"Seestar-Website",
      more:"Weitere Werkzeuge", weather:"Beobachtungsbedingungen", weatherHint:"Aktuelle Informationen aus der Kopfzeile. Standort in den Einstellungen ändern.", weatherOpen:"Kontext und Himmel", activeMode:"Aktueller Modus", target:"Ausgewähltes Ziel", notSelected:"Nicht ausgewählt", safety:"Wissenschaftliche Qualitätsprüfung", safetyHint:"Der Wechsel des Bereichs ändert weder Messmodus noch Daten oder Exportfreigabe.", inspect:"Sitzung prüfen", proHint:"Zur FITS-Messung ausdrücklich den vorhandenen PRO-Modus auswählen; Navigation ändert den wissenschaftlichen Modus nicht.", activatePro:"FITS-Photometrie aktivieren", proShow:"FITS-Werkzeuge öffnen", guideStart:"Erste Schritte", guideStartSub:"21 Lektionen: Vorbereitung, Beobachtung, Prüfung und AAVSO.", guideGraph:"Diagramme lesen", guideGraphSub:"8 Lektionen: Achsen, Bänder, Unsicherheit, Typen und Qualität.", obsOpen:"Verlauf und Journal öffnen", settingsOpen:"Optionen öffnen", settingsHint:"Die echten Einstellungen der Anwendung funktionieren wie zuvor.", labFull:"Vollbildlabor öffnen", labHint:"Phase, Analyse, Filter, Beobachtungen anderer und Hilfe.", navHint:"Bereiche behalten die aktuelle Sitzung bei.", original:"Ursprüngliche Schnellaktionen", tools:"Werkzeuge", showContext:"Kontext anzeigen", hideContext:"Kontext ausblenden", warning:"Prüfstatus", modeExport:"CSV-Photometrie", modeLab:"Nur Labor", modePro:"PRO FITS-Photometrie", journal:"Datenarchiv und Übermittlungsstatus"
    },
    fr: {
      home:"Accueil", radar:"Radar de cibles", session:"Nouvelle observation", lab:"Courbes de lumière", fits:"PRO FITS", observations:"Mes observations", learn:"Aide et formation", settings:"Paramètres",
      plan:"Planifier", measure:"Mesurer", analyse:"Analyser", archive:"Archives", help:"Aide", profile:"Préférences",
      homeSub:"Du choix de la cible au contrôle de la qualité scientifique.", radarSub:"Choisissez une étoile adaptée et vérifiez visibilité, exposition et saturation.", sessionSub:"Choisissez le mode, la cible et les fichiers sources. Vérifiez la qualité avant export.", labSub:"Comparez vos mesures avec l'AAVSO et étudiez la forme de la courbe.", fitsSub:"Mesurez les images originales et vérifiez étoiles et restrictions scientifiques.", observationsSub:"Historique des sessions et des étoiles, et journal de conversion.", learnSub:"Tutoriels pas à pas et lecture des courbes dans AstroLab.", settingsSub:"Langue, télescope, site, catalogue, notifications et diagnostic.",
      context:"Contexte d'observation et actions rapides", back:"Retour", nav:"Navigation principale", next:"Ouvrir", start:"Démarrer", resume:"Session actuelle", select:"Planifier une observation", selectSub:"Radar, priorités, visibilité et fiches des étoiles.", process:"Traiter les données", processSub:"CSV image par image, laboratoire ou FITS sources.", study:"Étudier une courbe", studySub:"Courbes de lumière, phase et comparaison.", support:"Projet et partenaires", about:"À propos du projet et de l'auteur", author:"Soutenir l’auteur", aavso:"Soutenir l'AAVSO", seestar:"Site Seestar",
      more:"Autres outils", weather:"Conditions d'observation", weatherHint:"Informations actuelles de l'en-tête. Ouvrez les paramètres pour changer de site.", weatherOpen:"Contexte et ciel", activeMode:"Mode actuel", target:"Cible sélectionnée", notSelected:"Non sélectionnée", safety:"Contrôle de qualité scientifique", safetyHint:"Ouvrir une section ne change ni le mode de mesure, ni les données, ni l'autorisation d'export.", inspect:"Vérifier la session", proHint:"Pour mesurer les FITS, sélectionnez explicitement le mode PRO existant. La navigation ne modifie pas le mode scientifique.", activatePro:"Activer la photométrie FITS", proShow:"Ouvrir les outils FITS", guideStart:"Premiers pas", guideStartSub:"21 leçons : préparation, observation, vérification et AAVSO.", guideGraph:"Lire les graphiques", guideGraphSub:"8 leçons : axes, bandes, incertitude, types et qualité.", obsOpen:"Ouvrir historique et journal", settingsOpen:"Ouvrir les préférences", settingsHint:"Les véritables paramètres de l'application fonctionnent comme avant.", labFull:"Ouvrir le laboratoire en plein écran", labHint:"Phase, analyse, filtres, historique des autres observateurs et aide.", navHint:"Les sections préservent la session actuelle.", original:"Actions rapides d'origine", tools:"Outils", showContext:"Afficher le contexte", hideContext:"Masquer le contexte", warning:"État du contrôle", modeExport:"Photométrie CSV", modeLab:"Laboratoire uniquement", modePro:"Photométrie FITS PRO", journal:"Archives et état de transmission"
    },
    zh: {
      home:"首页", radar:"目标雷达", session:"新建观测", lab:"光变曲线", fits:"PRO FITS", observations:"我的观测", learn:"帮助与学习", settings:"设置",
      plan:"计划", measure:"测量", analyse:"分析", archive:"档案", help:"帮助", profile:"参数",
      homeSub:"从选择目标到检查科学数据质量。", radarSub:"选择合适的恒星，检查可见性、曝光与饱和风险。", sessionSub:"选择模式、目标和源文件，导出前检查质量。", labSub:"将测量值与 AAVSO 对比并研究曲线形状。", fitsSub:"测量原始图像，核对恒星和科学限制。", observationsSub:"观测会话、恒星历史与转换日志。", learnSub:"AstroLab 分步教程与曲线解读。", settingsSub:"语言、望远镜、观测地、星表、通知和诊断。",
      context:"观测环境与快捷操作", back:"返回", nav:"主导航", next:"打开", start:"开始", resume:"当前会话", select:"规划观测", selectSub:"雷达、优先目标、可见性与恒星详情。", process:"处理数据", processSub:"逐帧 CSV、实验室或原始 FITS。", study:"研究曲线", studySub:"光变曲线、相位与对比。", support:"项目与合作伙伴", about:"关于应用及作者", author:"支持作者", aavso:"支持 AAVSO", seestar:"Seestar 官网",
      more:"其他工具", weather:"观测条件", weatherHint:"来自应用顶部的实时信息。打开设置可更改观测地点。", weatherOpen:"环境与天空", activeMode:"当前模式", target:"已选目标", notSelected:"未选择", safety:"科学质量检查", safetyHint:"打开分区不会改变测量模式、数据或导出资格。", inspect:"检查会话", proHint:"测量 FITS 前请明确选择现有 PRO 模式。导航不会改变科学模式。", activatePro:"启用 FITS 测光模式", proShow:"打开 FITS 工具", guideStart:"入门指南", guideStartSub:"21 课：准备、观测、检查与 AAVSO。", guideGraph:"解读图表", guideGraphSub:"8 课：坐标轴、波段、不确定度、类型与质量。", obsOpen:"打开历史与日志", settingsOpen:"打开设置", settingsHint:"以下是真实应用设置，功能保持不变。", labFull:"打开全屏实验室", labHint:"全屏实验室提供相位、分析、筛选、其他观测者历史与帮助。", navHint:"切换分区保留当前会话。", original:"原有快捷操作", tools:"工具", showContext:"显示环境", hideContext:"隐藏环境", warning:"检查状态", modeExport:"CSV 测光", modeLab:"仅实验室", modePro:"PRO FITS 测光", journal:"数据档案与提交状态"
    },
    cs: {
      home:"Domů", radar:"Radar cílů", session:"Nové pozorování", lab:"Světelné křivky", fits:"PRO FITS", observations:"Moje pozorování", learn:"Nápověda a výuka", settings:"Nastavení",
      plan:"Plánovat", measure:"Měřit", analyse:"Analyzovat", archive:"Archiv", help:"Nápověda", profile:"Předvolby",
      homeSub:"Od výběru cíle ke kontrole vědecké kvality dat.", radarSub:"Vyberte vhodnou hvězdu a ověřte viditelnost, expozici a riziko saturace.", sessionSub:"Vyberte režim, hvězdu a zdrojové soubory. Před exportem ověřte kvalitu.", labSub:"Porovnejte měření s AAVSO a prozkoumejte tvar křivky.", fitsSub:"Měřte zdrojové snímky a kontrolujte hvězdy a vědecká omezení.", observationsSub:"Historie relací, hvězd a deník převodů.", learnSub:"Návody AstroLab krok za krokem a čtení křivek.", settingsSub:"Jazyk, dalekohled, místo, katalog, oznámení a diagnostika.",
      context:"Kontext pozorovatele a rychlé akce", back:"Zpět", nav:"Hlavní navigace", next:"Otevřít", start:"Začít", resume:"Aktuální relace", select:"Naplánovat pozorování", selectSub:"Radar, priority, viditelnost a informace o hvězdách.", process:"Zpracovat data", processSub:"CSV po snímcích, laboratoř nebo zdrojový FITS.", study:"Prozkoumat křivku", studySub:"Světelné křivky, fáze a porovnání.", support:"Projekt a partneři", about:"O aplikaci a autorovi", author:"Podpořit autora", aavso:"Podpořit AAVSO", seestar:"Web Seestar",
      more:"Další nástroje", weather:"Podmínky pozorování", weatherHint:"Aktuální údaje ze záhlaví. Místo změňte v nastavení.", weatherOpen:"Kontext a obloha", activeMode:"Aktuální režim", target:"Vybraný cíl", notSelected:"Nevybrán", safety:"Kontrola vědecké kvality", safetyHint:"Otevření sekce nemění režim měření, data ani způsobilost k exportu.", inspect:"Zkontrolovat relaci", proHint:"Pro měření FITS výslovně zvolte existující režim PRO. Navigace nemění vědecký režim.", activatePro:"Aktivovat fotometrii FITS", proShow:"Otevřít nástroje FITS", guideStart:"První kroky", guideStartSub:"21 lekcí: příprava, pozorování, ověření a AAVSO.", guideGraph:"Čtení grafů", guideGraphSub:"8 lekcí: osy, pásma, nejistota, typy a kvalita.", obsOpen:"Otevřít historii a deník", settingsOpen:"Otevřít předvolby", settingsHint:"Skutečné ovládací prvky aplikace fungují jako dříve.", labFull:"Otevřít laboratoř na celou obrazovku", labHint:"Fáze, analýza, filtry, historie jiných pozorovatelů a nápověda.", navHint:"Sekce zachovávají aktuální relaci.", original:"Původní rychlé akce", tools:"Nástroje", showContext:"Zobrazit kontext", hideContext:"Skrýt kontext", warning:"Stav kontroly", modeExport:"CSV fotometrie", modeLab:"Pouze laboratoř", modePro:"PRO FITS fotometrie", journal:"Archiv dat a stav odeslání"
    },
    ber: {
      home:"Agejdan", radar:"Aradar n yiswi", session:"Annay amaynut", lab:"Izirigen n tafat", fits:"PRO FITS", observations:"Annayen-iw", learn:"Tallalt d ulmad", settings:"Iɣewwaṛen",
      plan:"Aheggi", measure:"Aktal", analyse:"Tasleḍt", archive:"Aɣbalu", help:"Tallalt", profile:"Isefranen",
      homeSub:"Seg ufran n yitri ɣer usenqed n tɣara tusnant.", radarSub:"Fren itri ilaqen, senqed tamuɣli, akud d usseɣli n tafat.", sessionSub:"Fren askar, itri d ifuyla n tazwara. Senqed taɣara send abeddel.", labSub:"Serwes iktalen akked AAVSO, ẓer izirig n tafat.", fitsSub:"Ktil tugniwin n tazwara, senqed itran d tilisa tusnanin.", observationsSub:"Amazray n tɣimit, itran d uɣmis n ibeddilen.", learnSub:"Amnir n ulmad s isurifen d tɣuri n izirigen deg AstroLab.", settingsSub:"Tutlayt, atiliskup, adeg, akaram, ilɣa d usenqed.",
      context:"Adeg n unay d tigawin tɣawalin", back:"Ɣer deffir", nav:"Tunigin tagejdant", next:"Ldi", start:"Bdu", resume:"Tɣimit tamirant", select:"Heggi annay", selectSub:"Aradar, iswi, tamuɣli d talɣut n itran.", process:"Sleḍ isefka", processSub:"CSV n yal tugna, asensu neɣ FITS n tazwara.", study:"Ẓer izirig", studySub:"Izirigen n tafat, amḍan n tallit d userwes.", support:"Asenfar d yimdukal", about:"Ɣef usnas d umeskar", author:"Mudd afus i umeskar", aavso:"Mudd afus i AAVSO", seestar:"Asmel Seestar",
      more:"Ifecka-nniḍen", weather:"Tiwtilin n unnay", weatherHint:"Talɣut tamirant deg uqerru. Ldi iɣewwaṛen i ubeddel n wadeg.", weatherOpen:"Adeg d igenni", activeMode:"Askar amiran", target:"Iswi yettwafernen", notSelected:"Ur yettwafren ara", safety:"Asenqed n tɣara tusnant", safetyHint:"Alday n uḥric ur yettbeddil ara askar n uktal, isefka neɣ turagt n tuzna.", inspect:"Senqed tɣimit", proHint:"I uktal FITS, fren s wudem usrid askar PRO. Tunigin ur tettbeddil ara askar ussnan.", activatePro:"Rmed tafutumiṭrit FITS", proShow:"Ldi ifecka FITS", guideStart:"Amek ara tebduḍ", guideStartSub:"21 n temsirin: aheggi, annay, asenqed d AAVSO.", guideGraph:"Ɣer izirigen", guideGraphSub:"8 n temsirin: igellusen, iswiren, tuccḍa, lesnaf d tɣara.", obsOpen:"Ldi amazray d uɣmis", settingsOpen:"Ldi iɣewwaṛen", settingsHint:"Iɣewwaṛen n usnas udmawan xeddmen am zik.", labFull:"Ldi asensu deg ugdil ummid", labHint:"Amḍan n tallit, tasleḍt, imizdigen, amazray n yinayan-nniḍen d tallalt.", navHint:"Iḥricen ḥerzen tɣimit tamirant.", original:"Tigawin tɣawalin n tazwara", tools:"Ifecka", showContext:"Sken addad", hideContext:"Ffer addad", warning:"Addad n usenqed", modeExport:"Tafutumiṭrit CSV", modeLab:"Asensu kan", modePro:"Tafutumiṭrit FITS PRO", journal:"Aɣbalu n yisefka d waddad n tuzna"
    }
  };

  const stepPacks={
    ru:["Цель","Исходные файлы","Проверка качества","Кривые блеска","Экспорт","Шаги сессии"],
    en:["Target","Source files","Quality review","Light curves","Export","Session steps"],
    es:["Objetivo","Archivos de origen","Revisar calidad","Curvas de luz","Exportar","Pasos de la sesión"],
    de:["Ziel","Quelldateien","Qualitätsprüfung","Lichtkurven","Export","Sitzungsschritte"],
    fr:["Cible","Fichiers sources","Contrôle qualité","Courbes de lumière","Export","Étapes de la session"],
    zh:["目标","源文件","质量检查","光变曲线","导出","会话步骤"],
    cs:["Cíl","Zdrojové soubory","Kontrola kvality","Světelné křivky","Export","Kroky relace"],
    ber:["Iswi","Ifuyla n tazwara","Asenqed n tɣara","Izirigen n tafat","Tuzna","Isurifen n tɣimit"]
  };
  for(const [lg,labels] of Object.entries(stepPacks))
    ["stepTarget","stepSource","stepQuality","stepCurves","stepExport","stepsTitle"].forEach((key,i)=>packs[lg][key]=labels[i]);

  const homePacks={"ru": ["Чем займёмся сегодня?", "Ещё в AstroLab", "Сессии", "Локальная история", "Звёзды", "Уникальные цели", "Цели в радаре", "Текущий каталог", "Окно темноты", "Нет данных", "Научная выгрузка", "Недоступна", "Требует проверки", "Не оценена", "Исследование доступно", "Прогноз и площадка", "Показать первый запуск", "＋ Новая сессия", "Тема", "Площадка", "Параметры наблюдателя", "Проект и партнёры", "Планировать на ночь", "Наблюдать и обработать", "Продолжить проверку", "Показать PRO FITS", "Начать →", "Открыть →"], "en": ["What are we doing today?", "More in AstroLab", "Sessions", "Local history", "Stars", "Unique targets", "Targets in radar", "Current catalogue", "Darkness window", "No data", "Scientific export", "Unavailable", "Review required", "Not evaluated", "Research remains available", "Forecast and site", "Show first-run tour", "＋ New session", "Theme", "Site", "Observer context", "Project and partners", "Plan for tonight", "Observe and process", "Continue review", "Show PRO FITS", "Start →", "Open →"], "es": ["¿Qué hacemos hoy?", "Más en AstroLab", "Sesiones", "Historial local", "Estrellas", "Objetivos únicos", "Objetivos en radar", "Catálogo actual", "Ventana de oscuridad", "Sin datos", "Exportación científica", "No disponible", "Requiere revisión", "No evaluada", "Investigación disponible", "Pronóstico y sitio", "Mostrar guía inicial", "＋ Nueva sesión", "Tema", "Sitio", "Contexto del observador", "Proyecto y socios", "Planificar la noche", "Observar y procesar", "Continuar revisión", "Mostrar PRO FITS", "Empezar →", "Abrir →"], "de": ["Was steht heute an?", "Mehr in AstroLab", "Sitzungen", "Lokaler Verlauf", "Sterne", "Einzelne Ziele", "Ziele im Radar", "Aktueller Katalog", "Dunkelheitsfenster", "Keine Daten", "Wissenschaftsexport", "Nicht verfügbar", "Prüfung erforderlich", "Nicht bewertet", "Forschung bleibt möglich", "Wetter und Standort", "Einführung anzeigen", "＋ Neue Sitzung", "Design", "Standort", "Beobachterkontext", "Projekt und Partner", "Nacht planen", "Beobachten und verarbeiten", "Prüfung fortsetzen", "PRO FITS anzeigen", "Starten →", "Öffnen →"], "fr": ["Que faisons-nous aujourd’hui ?", "Plus dans AstroLab", "Sessions", "Historique local", "Étoiles", "Cibles uniques", "Cibles au radar", "Catalogue actuel", "Fenêtre de nuit", "Pas de données", "Export scientifique", "Indisponible", "À vérifier", "Non évalué", "Recherche disponible", "Météo et site", "Afficher la visite initiale", "＋ Nouvelle session", "Thème", "Site", "Contexte observateur", "Projet et partenaires", "Planifier la nuit", "Observer et traiter", "Continuer la vérification", "Afficher PRO FITS", "Démarrer →", "Ouvrir →"], "zh": ["今天做什么？", "更多 AstroLab 工具", "会话", "本地历史", "恒星", "唯一目标", "雷达目标", "当前星表", "黑暗时段", "无数据", "科学导出", "不可用", "需要检查", "尚未评估", "仍可研究", "预报与地点", "显示首次使用教程", "＋ 新建会话", "主题", "地点", "观测者环境", "项目与伙伴", "规划今晚", "观测与处理", "继续检查", "显示 PRO FITS", "开始 →", "打开 →"], "cs": ["Co dnes podnikneme?", "Další nástroje AstroLab", "Relace", "Místní historie", "Hvězdy", "Jedinečné cíle", "Cíle v radaru", "Aktuální katalog", "Okno tmy", "Bez dat", "Vědecký export", "Nedostupný", "Vyžaduje kontrolu", "Nehodnoceno", "Výzkum je možný", "Předpověď a místo", "Zobrazit úvodní průvodce", "＋ Nová relace", "Motiv", "Místo", "Kontext pozorovatele", "Projekt a partneři", "Naplánovat noc", "Pozorovat a zpracovat", "Pokračovat v kontrole", "Zobrazit PRO FITS", "Začít →", "Otevřít →"], "ber": ["D acu ara nexdem ass-a?", "Ugar deg AstroLab", "Tɣimiyin", "Amazray adigan", "Itran", "Iswan imyaken", "Iswan deg uradar", "Akaram amiran", "Tallit n tillas", "Ulac isefka", "Tuzna tusnant", "Ur tettwaf ara", "Yelaq usenqed", "Ur yettwasenqed ara", "Anadi yella", "Aɣawas d wadeg", "Sken amnir amezwaru", "＋ Tɣimit tamaynut", "Asentel", "Adeg", "Asatal n unay", "Asenfar d yimendiden", "Heggi iḍ", "Wali, sleḍ", "Kemmel asenqed", "Sken PRO FITS", "Bdu →", "Ldi →"]};
  for(const [lang,values] of Object.entries(homePacks)) ["today", "moreHome", "statSessions", "localHistory", "statStars", "uniqueStars", "statRadar", "currentCatalogue", "statNight", "noData", "exportState", "exportUnavailable", "exportReview", "exportUnknown", "researchAvailable", "forecastSite", "firstRun", "newSession", "theme", "site", "contextShort", "partners", "planTonight", "observeProcess", "continueReview", "showProFits", "startArrow", "openArrow"].forEach((key,i)=>packs[lang][key]=values[i]);
  const routes = ["home","radar","session","lab","fits","observations","learn","settings"];
  const groups = [["plan",["home","radar"]],["measure",["session"]],["analyse",["lab","fits"]],["archive",["observations"]],["help",["learn","settings"]]];
  const iconPaths = {
    theme:"M12 3a9 9 0 1 0 9 9 7 7 0 0 1-9-9", home:"M3 10 12 3l9 7v11H5V10M9 21v-7h6v7",radar:"M12 2a10 10 0 1 0 10 10M12 12 20 4M12 8a4 4 0 1 0 4 4",session:"M4 5h16v16H4zM8 3v4M16 3v4M12 11v6M9 14h6",lab:"M3 3v18h18M5 15l4-5 5 4 5-7",fits:"M3 3h18v18H3zM12 5v14M5 12h14M8 8l8 8M16 8l-8 8",observations:"M5 4h14v16H5zM8 8h8M8 12h8M8 16h5",learn:"M3 5h8l1 2 1-2h8v14h-8l-1 2-1-2H3z",settings:"M4 6h16M4 12h16M4 18h16M8 4v4M15 10v4M9 16v4"
  };
  const navState = {route:"home", history:[], guide:null, step:0, raf:0};
  const getLang = () => {
    const raw = document.documentElement.lang || $("langSelect")?.value || "en";
    const lg = (window.__normAstroLang ? window.__normAstroLang(raw) : String(raw).toLowerCase().split(/[-_]/)[0]) || "en";
    return packs[lg] ? lg : "en";
  };
  const text = key => packs[getLang()][key] ?? packs.en[key] ?? key;
  function element(tag,id,cls,parent) {
    const el = document.createElement(tag);
    if(id) el.id=id;
    if(cls) el.className=cls;
    if(parent) parent.append(el);
    return el;
  }
  function word(el,key) { el.dataset.uxWord=key; el.textContent=text(key); return el; }
  function svg(route) {
    const el=document.createElementNS("http://www.w3.org/2000/svg","svg");
    el.setAttribute("viewBox","0 0 24 24"); el.setAttribute("aria-hidden","true"); el.setAttribute("class","ux-icon");
    const path=document.createElementNS("http://www.w3.org/2000/svg","path");
    path.setAttribute("d",iconPaths[route]||iconPaths.home); el.append(path); return el;
  }
  function button(parent,id,key,action,style="secondary") {
    const el=element("button",id,"ux-btn ux-"+style,parent); el.type="button"; word(el,key);
    el.addEventListener("click",action); return el;
  }
  function clickExisting(id) {
    const el=$(id);
    if(el && !el.disabled) el.click();
  }
  function routeButton(parent,id,key,route,style="secondary") {
    const el=button(parent,id,key,()=>navigate(route),style);
    el.dataset.uxRouteTarget=route; return el;
  }
  const sidebar=element("aside","uxSidebar","ux-sidebar");
  app.prepend(sidebar);
  const brand=element("button","uxBrand","ux-brand",sidebar);brand.type="button";brand.addEventListener("click",()=>clickExisting("btnLogoHome"));
  const logo=element("span",null,"ux-logo",brand);
  logo.setAttribute("aria-hidden","true");
  const title=element("div",null,"ux-brand-text",brand);
  element("b",null,null,title).textContent="AstroLab";
  element("small",null,null,title).textContent="SEESTAR × AAVSO";
  const nav=element("nav","uxNav","ux-nav",sidebar);
  nav.setAttribute("aria-label",text("nav"));
  for (const [label,items] of groups) {
    const group=element("div",null,"ux-navgroup",nav);
    word(element("div",null,"ux-group-label",group),label);
    for(const id of items) {
      const btn=element("button","uxNav-"+id,"ux-navitem",group);
      btn.type="button"; btn.dataset.uxRouteTarget=id;
      btn.append(svg(id),word(element("span"),id));
      btn.addEventListener("click",()=>navigate(id));
    }
  }
  // Guidance module places stable support/contact/first-run UI here.
  const sideSupport=element("div","astrolabUxGuidanceBottom","ux-guidance-bottom",sidebar);
  word(element("small",null,"ux-partners-label",sideSupport),"partners");
  const profileFooter=element("div","uxProfileFooter","ux-profile-footer",sidebar);
  const profileText=element("div",null,"ux-profile-text",profileFooter);
  element("b","uxProfileScope",null,profileText);element("small","uxProfileSite",null,profileText);
  word(element("p","uxNavHint","ux-navhint",profileText),"navHint");

  const top=element("header","uxTopbar","ux-topbar");
  app.insertBefore(top,originalHeader);
  const crumbs=element("div",null,"ux-crumb-row",top);
  const back=button(crumbs,"uxBack","back",()=>goBack(),"quiet"); back.disabled=true;
  const breadcrumb=element("div","uxBreadcrumb","ux-breadcrumb",crumbs);
  breadcrumb.setAttribute("aria-live","polite"); breadcrumb.setAttribute("role","status");
  const utilities=element("div",null,"ux-top-utilities",top);
  element("div","astrolabUxGuidanceTop","ux-top-extensions",utilities);
  const themeToggle=button(utilities,"uxThemeToggle","theme",()=>clickExisting(document.documentElement.dataset.theme==="light"||document.body.dataset.theme==="light"?"btnThemeDark":"btnThemeLight"),"quiet");
  themeToggle.removeAttribute("data-ux-word");delete themeToggle.dataset.uxWord;themeToggle.textContent="";themeToggle.append(svg("theme"),word(element("span"),"theme"));

  // The original controls remain in the DOM, in their original container, under
  // a clear user-facing disclosure. Original CSS IDs and engine listeners work.
  const context=element("details","uxContextDetails","ux-context");
  app.insertBefore(context,originalHeader);
  const summary=word(element("summary",null,"ux-context-summary",context),"context");
  summary.id="uxContextSummary"; context.append(originalHeader);
  // Compact context in top utility row; original controls retain identity.
  utilities.append(context); summary.dataset.uxWord="contextShort";summary.textContent=text("contextShort");
  // Retire the redundant legacy banner, not its actions. Reuse each genuine
  // quick control in a clean compact panel. No old navbar can reappear.
  const contextPanel=element("div","uxQuickObserverPanel","ux-quick-observer-panel",context);
  const observerSettingsShortcut=button(utilities,"uxObserverSettingsShortcut","contextShort",()=>{
    if(navState.route!=="settings")return;
    if(window.AstroLabUXSecondary?.showObserverSettings) window.AstroLabUXSecondary.showObserverSettings();
    else $("headerObscodeQuick")?.focus({preventScroll:true});
  },"quiet");
  observerSettingsShortcut.hidden=true;
  const oldNav=$("appNavbar");
  const partner=oldNav?.querySelector(".partner-logos");
  // Keep the quick panel limited to observer/context controls. The original
  // Settings gear belongs only to the dedicated Settings page, not this popup.
  // Original logo action is bound to the new brand.
  if($("uiThemeToggleBar"))contextPanel.append($("uiThemeToggleBar"));
  originalHeader.hidden=true; originalHeader.setAttribute("aria-hidden","true"); originalHeader.setAttribute("inert","");
  summary.title=text("context");
  element("div","uxHomeUpdateSlot","ux-update-slot",app); const updateSlot=$("uxHomeUpdateSlot"); app.insertBefore(updateSlot,layout);
  const routeHeader=element("header","uxRouteHeader","ux-pagehead");
  app.insertBefore(routeHeader,layout);
  const routeHeaderCopy=element("div",null,"ux-pagehead-copy",routeHeader);
  const routeTitle=element("h1","uxRouteTitle","ux-route-title",routeHeaderCopy);
  routeTitle.tabIndex=-1;
  const routeSub=element("p","uxRouteSubtitle","ux-route-subtitle",routeHeaderCopy);
  // A single, non-blocking status strip tracks real asynchronous engine work.
  // It lives outside the parked wizard sections and uses no estimated percentages.
  const operationWords={
    ru:["Ищем звезду в SIMBAD / AAVSO","Проверяем карту AAVSO VSP","Останавливаем запрос","Каталоги проверены","Данные каталогов получены частично","Не удалось получить данные каталогов","Запрос остановлен","Обрабатываем FITS","Ожидаем данные о ходе обработки","Обработка FITS завершена","Не удалось обработать FITS","Прочитано","Измерено","Остановить запрос","Закрыть"],
    en:["Looking up star in SIMBAD / AAVSO","Checking AAVSO VSP chart","Stopping request","Catalogue lookup completed","Catalogue data received in part","Catalogue lookup failed","Request stopped","Processing FITS","Waiting for progress data","FITS processing finished","FITS processing failed","Read","Measured","Stop request","Dismiss"],
    es:["Consultando SIMBAD","Cargando carta AAVSO VSP","Deteniendo solicitud","Consulta de catálogos terminada","Datos de catálogos parciales","Falló la consulta de catálogos","Solicitud detenida","Procesando FITS","Esperando datos de progreso","Procesamiento FITS terminado","Falló el procesamiento FITS","Leídos","Medidos","Detener solicitud","Cerrar"],
    de:["SIMBAD wird abgefragt","AAVSO-VSP-Karte wird geladen","Anfrage wird gestoppt","Katalogabfrage abgeschlossen","Katalogdaten teilweise empfangen","Katalogabfrage fehlgeschlagen","Anfrage gestoppt","FITS werden verarbeitet","Warten auf Fortschrittsdaten","FITS-Verarbeitung abgeschlossen","FITS-Verarbeitung fehlgeschlagen","Gelesen","Gemessen","Anfrage stoppen","Schließen"],
    fr:["Interrogation SIMBAD","Chargement de la carte AAVSO VSP","Arrêt de la requête","Recherche des catalogues terminée","Données de catalogues partielles","Échec de la recherche des catalogues","Requête arrêtée","Traitement FITS","En attente des données de progression","Traitement FITS terminé","Échec du traitement FITS","Lues","Mesurées","Arrêter la requête","Fermer"],
    zh:["正在查询 SIMBAD","正在加载 AAVSO VSP 星图","正在停止请求","星表查询完成","已获取部分星表数据","星表查询失败","请求已停止","正在处理 FITS","正在等待进度数据","FITS 处理完成","FITS 处理失败","已读取","已测量","停止请求","关闭"],
    cs:["Dotaz do SIMBAD","Načítání mapy AAVSO VSP","Zastavování požadavku","Vyhledávání v katalozích dokončeno","Získána část dat z katalogů","Vyhledávání v katalozích selhalo","Požadavek zastaven","Zpracování FITS","Čekání na údaje o průběhu","Zpracování FITS dokončeno","Zpracování FITS selhalo","Načteno","Změřeno","Zastavit požadavek","Zavřít"],
    ber:["Anadi deg SIMBAD","Asali n tkarḍa AAVSO VSP","Aseḥbes n tuttra","Anadi n yikatalugen yemmed","Isefka n yikatalugen d kra kan","Anadi n yikatalugen ur yemmid ara","Tuttra teḥbes","Asesfer n FITS","Araǧu n yisefka n usesfer","Asesfer n FITS yemmed","Asesfer n FITS ur yemmid ara","Yettwaɣran","Yettwaktalen","Seḥbes tuttra","Mdel"]
  };
  const folderWords={
    en:["Choose a folder in Windows","Still waiting for the Windows folder dialog. Close it with Cancel or Esc if open.","Source operation in progress; wait for it to finish.","Choose or read CSV files","Waiting for CSV selection or reading. Close the Windows dialog if it is open."],
    ru:["Выберите папку в Windows","Ожидаем окно выбора папки Windows. Если оно открыто, закройте его кнопкой «Отмена» или Esc.","Работа с исходными файлами ещё выполняется. Дождитесь завершения.","Выбор или чтение CSV","Ожидаем выбор или чтение CSV. Если окно выбора открыто, закройте его."],
    es:["Elige una carpeta en Windows","Esperando el diálogo de Windows. Ciérralo con Cancelar o Esc si está abierto.","Operación de origen en curso; espera a que termine.","Selecciona o lee CSV","Esperando la selección o lectura de CSV. Cierra el diálogo si está abierto."],
    de:["Ordner in Windows auswählen","Warten auf den Windows-Ordnerdialog. Wenn geöffnet, mit Abbrechen oder Esc schließen.","Quelldateien werden verarbeitet; bitte warten.","CSV auswählen oder lesen","Warten auf Auswahl oder Lesen von CSV. Geöffneten Dialog schließen."],
    fr:["Choisissez un dossier dans Windows","En attente de la boîte de dialogue Windows. Fermez-la avec Annuler ou Échap si elle est ouverte.","Traitement des sources en cours ; attendez la fin.","Sélection ou lecture des CSV","En attente de la sélection ou lecture CSV. Fermez le dialogue s’il est ouvert."],
    zh:["在 Windows 中选择文件夹","正在等待 Windows 文件夹窗口。如果窗口已打开，请点击取消或按 Esc 关闭。","源文件操作进行中，请等待完成。","选择或读取 CSV","正在等待 CSV 选择或读取。如果窗口已打开，请关闭它。"],
    cs:["Vyberte složku ve Windows","Čekání na dialog Windows. Je-li otevřen, zavřete jej tlačítkem Zrušit nebo Esc.","Operace se zdrojem probíhá; vyčkejte na dokončení.","Výběr nebo čtení CSV","Čekání na výběr nebo čtení CSV. Je-li dialog otevřen, zavřete jej."],
    ber:["Fren akaram deg Windows","Araǧu n usfaylu Windows. Mdel-it s Semmet neɣ Esc ma yeldi.","Tarmit n yifuyla tedda; rǧu ad temmed.","Afran neɣ taɣuri n CSV","Araǧu n ufran neɣ taɣuri n CSV. Mdel asfaylu ma yeldi."]
  };
  const operationStrip=element("section","uxOperationProgress","ux-operation-progress");routeHeader.after(operationStrip);
  operationStrip.hidden=true;operationStrip.setAttribute("aria-label","AstroLab");
  const live=element("div","uxOperationProgressLive","ux-operation-live",operationStrip);
  live.setAttribute("role","status");live.setAttribute("aria-live","polite");live.setAttribute("aria-atomic","true");
  let operationSignature="";
  function renderOperationProgress(){
    const allValues=window.AstroLabOperationProgress?.snapshot?.()||[];
    // FITS progress replaces the generic source activity while it is visible.
    // If target/settings clear FITS progress, the guarded source status remains.
    const values=allValues.filter(row=>!(row.kind==="folder"&&row.stage==="working"&&allValues.some(r=>r.kind==="fits"&&r.active)));
    const code=(window.AstroLabUX?.lang?.()||document.documentElement.lang||"en").toLowerCase().split("-")[0];
    const words=operationWords[({cz:"cs",be:"ber"}[code]||code)]||operationWords.en;
    const signature=JSON.stringify([code,values]);
    if(operationSignature!==signature){
      operationSignature=signature;operationStrip.querySelectorAll(".ux-operation-row").forEach(n=>n.remove());
      const textRows=[];
      for(const row of values){
        const box=element("div",null,"ux-operation-row",operationStrip);box.dataset.operation=row.kind;box.dataset.stage=row.stage;box.dataset.active=String(row.active);
        const indicator=element("span",null,"ux-operation-orbit",box);indicator.setAttribute("aria-hidden","true");indicator.textContent=row.active?"":row.stage==="complete"?"✓":row.stage==="error"?"!":"•";
        const copy=element("span",null,"ux-operation-copy",box);
        const info=row.kind==="fits"&&row.active?window.AstroLabSeestarWifi?.progressInfo(row.telemetry):null;
        const key=row.kind==="catalogue"?({identity:0,chart:1,stopping:2,complete:3,partial:4,error:5,stopped:6}[row.stage]??5):({processing:7,complete:9,error:10}[row.stage]??7);
        const folderStage={picker:0,picker_wait:1,working:2,csvsource:3,csv_wait:4}[row.stage];
        const fw=folderWords[({cz:"cs",be:"ber"}[code]||code)]||folderWords.en;
        const headline=element("strong",null,null,copy);headline.textContent=(row.kind==="folder"?fw[folderStage??2]:info?.heading||words[key])+(row.target?": "+row.target:"")+(row.active?"…":"");
        const counts=[];
        if(row.kind==="fits"){
          if(Number.isInteger(row.read))counts.push(words[11]+": "+row.read);
          if(Number.isInteger(row.measured))counts.push(words[12]+": "+row.measured);
          if(row.active&&info?.detail)counts.push(info.detail);
          else if(row.active&&!info)counts.push(words[8]);
        }
        if(counts.length){const sub=element("small",null,null,copy);sub.textContent=counts.join(" · ");}
        if(row.kind==="fits"&&row.active){const bar=element("progress",null,"ux-operation-bar",copy);bar.max=1;bar.setAttribute("aria-label",headline.textContent);if(info?.fraction!==null&&info?.fraction!==undefined)bar.value=info.fraction;}
        textRows.push(headline.textContent+(counts.length?" "+counts.join(" · "):""));
        if(row.active&&row.kind==="catalogue"&&row.stage!=="stopping"){
          const cancel=element("button",null,"ux-btn ux-quiet",box);cancel.type="button";cancel.textContent=words[13];cancel.addEventListener("click",()=>{const btn=$("btnStop");if(btn&&!btn.disabled)btn.click();});
        } else if(!row.active){
          const dismiss=element("button",null,"ux-btn ux-quiet",box);dismiss.type="button";dismiss.textContent=words[14];dismiss.addEventListener("click",()=>window.AstroLabOperationProgress?.clear(row.kind));
        }
      }
      live.textContent=textRows.join(". ");operationStrip.hidden=!values.length;
    }
    const modal=["proFitsLightboxModal","fullPageLightCurveModal"].map($).find(n=>n?.classList.contains("open"));
    operationStrip.classList.toggle("ux-operation-modal",Boolean(modal));
    if(modal&&operationStrip.parentElement!==modal)modal.append(operationStrip);
    else if(!modal&&operationStrip.parentElement!==app)routeHeader.after(operationStrip);
  }
  window.addEventListener("astrolab:operationprogress",renderOperationProgress);
  window.addEventListener("astrolab:routechange",renderOperationProgress);
  new MutationObserver(renderOperationProgress).observe(document.documentElement,{attributes:true,attributeFilter:["lang"]});
  document.addEventListener("change",e=>{if(e.target?.id==="langSelect")queueMicrotask(renderOperationProgress);});
  for(const id of ["proFitsLightboxModal","fullPageLightCurveModal"]){const modal=$(id);if(modal)new MutationObserver(renderOperationProgress).observe(modal,{attributes:true,attributeFilter:["class"]});}
  renderOperationProgress();
  const homeActions=element("div","uxHomeHeaderActions","ux-actions",routeHeader);
  routeButton(homeActions,"uxNewSession","newSession","session","primary");
  // Keep the original .layout a direct child of #appShell; updater inserts
  // its genuine release banner before it using insertBefore(layout).
  const landing=element("div","uxRouteLanding","ux-landing");
  app.insertBefore(landing,layout);
  const ext=element("div","uxMainExtensions","ux-main-extensions"); app.insertBefore(ext,layout);
  const panels={};
  for(const name of routes) {
    const section=panels[name]=element("section","uxRoute-"+name,"ux-route-panel",landing);
    section.dataset.route=name;
    section.setAttribute("aria-labelledby","uxRouteTitle"); section.hidden=true;
  }
  const h=panels.home;
  const hero=element("section","uxCurrentSession","ux-hero",h);
  hero.dataset.sessionActive="false";
  const heroMain=element("div",null,"ux-hero-info",hero);
  // Seasonal greeting occupies the hero independently of real session data.
  const heroSession=element("div","uxHomeSessionDetails","ux-home-session-details",heroMain);heroSession.hidden=true;
  word(element("div",null,"ux-eyebrow",heroSession),"resume");
  const heroStar=element("h2","uxActiveStar","ux-hero-star",heroSession);
  element("p","uxActiveMode","ux-hero-mode",heroSession);
  const activeData=element("p","uxActiveData","ux-hero-data",heroSession);activeData.hidden=true;
  const heroActions=element("div",null,"ux-actions",heroSession);
  routeButton(heroActions,"uxReviewSession","continueReview","session","primary");
  const status=element("section","uxSessionStatus","ux-status",hero);status.hidden=true;
  word(element("small",null,"ux-status-label",status),"exportState");
  element("strong","uxExportState","ux-export-state",status);
  word(element("p",null,"ux-muted",status),"researchAvailable");
  const quality=element("p","uxQualityText","ux-live-status",status);
  quality.setAttribute("role","status"); quality.setAttribute("aria-live","polite");

  // Home-only presentation of the existing site, weather and lunar ephemerides.
  const weather=element("section","uxWeatherCard","ux-home-card ux-weather-panel",h);
  const weatherHead=element("div",null,"ux-weather-heading",weather);
  const weatherTitle=element("div",null,"ux-weather-title",weatherHead);
  const sun=document.createElementNS("http://www.w3.org/2000/svg","svg");
  sun.setAttribute("viewBox","0 0 24 24");sun.setAttribute("class","ux-icon");sun.setAttribute("aria-hidden","true");
  const rays=document.createElementNS("http://www.w3.org/2000/svg","path");
  rays.setAttribute("d","M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2m0-14-2 2M7 17l-2 2");sun.append(rays);weatherTitle.append(sun);
  word(element("h2",null,null,weatherTitle),"weather");
  const weatherLocation=element("div",null,"ux-weather-location",weatherHead);
  element("span","uxWeatherLocation",null,weatherLocation);
  element("span","uxWeatherTime",null,weatherLocation);
  const weatherGrid=element("div",null,"ux-weather-grid",weather);
  function weatherTile(kind) {
    const tile=element("section",null,"ux-weather-tile ux-weather-"+kind,weatherGrid);
    const top=element("div",null,"ux-weather-tile-top",tile);
    element("span","uxWeather"+kind+"Title",null,top);
    element("span","uxWeather"+kind+"Badge","ux-weather-badge",top);
    const body=element("div",null,"ux-weather-body",tile);
    const major=element("div",null,"ux-weather-main",body);
    element("strong","uxWeather"+kind+"Value",null,major);
    element("small","uxWeather"+kind+"Caption",null,major);
    const info=element("div",null,"ux-weather-info",body);
    const line=element("div",null,"ux-weather-line",info);
    element("b","uxWeather"+kind+"Detail",null,line);
    element("span","uxWeather"+kind+"Note",null,line);
    const bar=element("div",null,"ux-weather-bar",info);bar.setAttribute("aria-hidden","true");
    element("span","uxWeather"+kind+"Bar",null,bar);
    element("small","uxWeather"+kind+"Sub",null,info);
  }
  weatherTile("Sky");weatherTile("Moon");
  const weatherPacks={
    ru:["Небо · прогноз","Без облаков","Облачность","Влажность","Низкая","Средняя","Высокая","Луна","Освещённость диска","Высота","Обновлено","Под горизонтом","Над горизонтом","Температура"],
    en:["Sky · forecast","Cloud-free","Cloud cover","Humidity","Low","Mid","High","Moon","Disc illumination","Altitude","Updated","Below horizon","Above horizon","Temperature"],
    es:["Cielo · pronóstico","Sin nubes","Nubosidad","Humedad","Bajas","Medias","Altas","Luna","Iluminación del disco","Altura","Actualizado","Bajo el horizonte","Sobre el horizonte","Temperatura"],
    de:["Himmel · Prognose","Wolkenfrei","Bewölkung","Feuchte","Tief","Mittel","Hoch","Mond","Scheibenbeleuchtung","Höhe","Aktualisiert","Unter dem Horizont","Über dem Horizont","Temperatur"],
    fr:["Ciel · prévision","Sans nuages","Nuages","Humidité","Bas","Moyens","Hauts","Lune","Éclairement du disque","Hauteur","Mis à jour","Sous l’horizon","Au-dessus de l’horizon","Température"],
    zh:["天空 · 预报","无云","云量","湿度","低云","中云","高云","月球","月面照明比例","高度","更新时间","地平线下","地平线上","温度"],
    cs:["Obloha · předpověď","Bez oblaků","Oblačnost","Vlhkost","Nízká","Střední","Vysoká","Měsíc","Osvětlení disku","Výška","Aktualizováno","Pod obzorem","Nad obzorem","Teplota"],
    ber:["Ajenna · tasnarayt","War asignu","Asignu","Taneɣmi","Adday","Alemmas","Afella","Ayyur","Tifawt n uḍebsi","Tattayt","Yettwalqem","Ddaw n ugama","Sennig n ugama","Tazɣelt"]
  };
  const homeStats=element("div","uxHomeStats","ux-home-stats",h);
  const stat=(id,label,hint)=>{const box=element("section",null,"ux-stat",homeStats);word(element("small",null,null,box),label);element("b",id,null,box).textContent="—";word(element("small",null,"ux-stat-hint",box),hint);};
  stat("uxStatSessions","statSessions","localHistory");stat("uxStatStars","statStars","uniqueStars");stat("uxStatRadar","statRadar","currentCatalogue");stat("uxStatNight","statNight","forecastSite");
  word(element("h2",null,"ux-section-title",h),"today");
  function tile(parent,id,route,heading,sub,primary) {
    const card=element("section",id,"ux-taskcard",parent);
    const icon=element("div",null,"ux-taskicon",card); icon.append(svg(route));
    word(element("h2",null,null,card),heading);
    word(element("p",null,"ux-muted",card),sub);
    routeButton(card,id+"Button",primary?"startArrow":"openArrow",route,primary?"primary":"quiet");
    return card;
  }
  const mainTasks=element("div","uxHomeTasks","ux-taskgrid",h);
  tile(mainTasks,"uxPlanTask","radar","planTonight","selectSub",true);
  tile(mainTasks,"uxProcessTask","session","observeProcess","processSub",true);
  tile(mainTasks,"uxStudyTask","lab","study","studySub",true);
  word(element("h2",null,"ux-section-title",h),"moreHome");
  const more=element("div","uxOtherTasks","ux-taskgrid ux-secondary-grid",h);
  tile(more,"uxArchiveTask","observations","observations","journal",false);
  tile(more,"uxLearnTask","learn","learn","learnSub",false);
  tile(more,"uxSettingsTask","settings","settings","settingsSub",false);


  const fitsEntryCopy={
    en:["Choose FITS folder (_sub)","Open PRO FITS? The current files and target are retained until you choose a new folder. Continue?","Choose a new FITS folder? Only an accepted selection replaces the current source; cancelling keeps it.","Wait for the current import, processing or export to finish."],
    ru:["Выбрать папку FITS (_sub)","Открыть ПРО FITS? Текущие файлы и цель сохранятся до выбора новой папки. Продолжить?","Выбрать новую папку FITS? Текущий источник заменится только после выбора; отмена сохранит данные.","Дождитесь завершения загрузки, обработки или экспорта."],
    es:["Elegir carpeta FITS (_sub)","¿Abrir PRO FITS? Se conservarán los archivos y el objetivo hasta elegir otra carpeta. ¿Continuar?","¿Elegir otra carpeta FITS? Solo una selección aceptada sustituye la fuente; cancelar conserva los datos.","Espera a que termine la importación, el procesamiento o la exportación."],
    de:["FITS-Ordner auswählen (_sub)","PRO FITS öffnen? Die aktuellen Dateien und das Ziel bleiben bis zur neuen Ordnerwahl erhalten. Fortfahren?","Neuen FITS-Ordner wählen? Nur eine bestätigte Auswahl ersetzt die Quelle; Abbrechen behält die Daten.","Warte, bis Import, Verarbeitung oder Export abgeschlossen sind."],
    fr:["Choisir un dossier FITS (_sub)","Ouvrir PRO FITS ? Les fichiers et la cible sont conservés jusqu’au choix d’un autre dossier. Continuer ?","Choisir un autre dossier FITS ? Seul un choix accepté remplace la source ; annuler conserve les données.","Attendez la fin de l’importation, du traitement ou de l’export."],
    zh:["选择 FITS 文件夹 (_sub)","打开 PRO FITS？选择新文件夹前将保留当前文件和目标。继续吗？","选择新的 FITS 文件夹？仅确认选择才会替换当前数据源；取消将保留数据。","请等待当前导入、处理或导出完成。"],
    cs:["Vybrat složku FITS (_sub)","Otevřít PRO FITS? Aktuální soubory a cíl zůstanou zachovány do výběru nové složky. Pokračovat?","Vybrat novou složku FITS? Pouze potvrzený výběr nahradí zdroj; zrušení zachová data.","Počkejte na dokončení importu, zpracování nebo exportu."],
    ber:["Fren akaram FITS (_sub)","Ldi PRO FITS? Ifuyla d yiswi ad qqimen alamma tferneḍ akaram amaynut. Kemmel?","Fren akaram FITS amaynut? Ala afran yettwaqeblen ara ibeddlen aɣbalu; asefsex ad iḥrez isefka.","Rǧu ad yemmed usali, usleḍ neɣ usifeḍ."]
  };
  const fitsDesktopCopy={
    en:"FITS folder selection is available in the AstroLab desktop application.",
    ru:"Выбор папки FITS доступен в настольном приложении AstroLab.",
    es:"La selección de carpetas FITS está disponible en la aplicación de escritorio AstroLab.",
    de:"Die FITS-Ordnerauswahl ist in der AstroLab-Desktopanwendung verfügbar.",
    fr:"La sélection d’un dossier FITS est disponible dans l’application de bureau AstroLab.",
    zh:"FITS 文件夹选择功能在 AstroLab 桌面应用中可用。",
    cs:"Výběr složky FITS je dostupný v desktopové aplikaci AstroLab.",
    ber:"Afran n ukaram FITS yella deg usnas AstroLab n uselkim."
  };
  Object.entries(fitsDesktopCopy).forEach(([lg,c])=>{packs[lg].fitsDesktopOnly=c;});
  // Step 2 follows the mode already chosen on Step 1. There is only one FITS
  // source action: the engine's original picker (and its existing Wi-Fi peer).
  // Keep the former shortcut's desktop-only explanation and loaded-source
  // confirmation on that action; do not inject another button into CSV/Lab.
  const primaryFitsButton=$("btnProSelectFitsFolder");
  const sourceFitsNotice=primaryFitsButton?word(element("small","uxSessionFitsDesktopNotice","ux-muted"),"fitsDesktopOnly"):null;
  if(sourceFitsNotice){
    primaryFitsButton.parentElement.after(sourceFitsNotice);
    sourceFitsNotice.hidden=true;sourceFitsNotice.setAttribute("role","status");sourceFitsNotice.setAttribute("aria-live","polite");
  }
  function fitsEntryBusy(){
    return !!(window.isAstroLabScientificExportBusy?.()||window.AstroLabProFits?.isChoosing?.()||
      window.AstroLabOperationProgress?.snapshot?.().some(row=>row.active&&row.kind==="fits")||
      $("btnSelectPerFrameFolder")?.disabled);
  }
  function hasCurrentSource(){
    const d=window.getAstroLabScientificDatasetState?.(),fit=window.AstroLabProFits?._getState?.();
    return !!((d?.source&&d.source!=="unknown")||String(window._exposedCurrentCsvText||"").trim()||
      window._STATE_CURVES?.currentSessionPoints?.some(p=>p?.source==="LAB_IMPORT")||
      $("csvFile")?.files?.length||$("csvFolderInput")?.files?.length||fit?.folderPath||fit?.result);
  }
  function askFitsEntry(kind){
    const c=fitsEntryCopy[getLang()]||fitsEntryCopy.en;
    if(fitsEntryBusy()){window.showIosNotification?.(text("fits"),c[3],"","warn");return false;}
    return !hasCurrentSource()||window.confirm(c[kind==="choose"?2:1]);
  }
  primaryFitsButton?.addEventListener("click",event=>{
    // The browser input has no raw-FITS reader. Preserve the session and show
    // an explicit status instead of opening a non-functional browser dialog.
    if(typeof window.pywebview?.api?.backend_choose_fits_folder!=="function"){
      if(sourceFitsNotice)sourceFitsNotice.hidden=false;
      event.stopImmediatePropagation();
      return;
    }
    if(sourceFitsNotice)sourceFitsNotice.hidden=true;
    // The direct Step-1 mode selection does not replace existing CSV/Lab data.
    // Preserve the formerly cross-mode shortcut's confirmation before the user
    // replaces that source. The engine owns native selection/analysis and all
    // busy, stale-selection, cancellation and scientific export gates.
    const source=window.getAstroLabScientificDatasetState?.()?.source;
    const hasNonFitsSource=source&&source!=="unknown"?source!=="fits_pro":
      !!(window._STATE_CURVES?.currentSessionPoints?.some(p=>p?.source==="LAB_IMPORT")||
         $("csvFile")?.files?.length||$("csvFolderInput")?.files?.length);
    // Unknown after a failed/stale FITS operation is not a CSV source; do not
    // introduce a new replacement prompt when merely retrying a FITS picker.
    if(navState.route==="session"&&modeKey()==="modePro"&&
       hasNonFitsSource&&!askFitsEntry("choose"))event.stopImmediatePropagation();
  },true);
  const stepsBar=element("nav","uxSessionSteps","ux-session-steps",panels.session);
  stepsBar.setAttribute("aria-label",text("stepsTitle"));
  const steps=["stepTarget","stepSource","stepQuality","stepCurves","stepExport"];
  function scrollOriginal(id,openDetails=false) {
    const node=$(id);if(!node)return;
    if(openDetails && node.tagName==="DETAILS") node.open=true;
    requestAnimationFrame(()=>node.scrollIntoView({block:"start"}));
  }
  function selectStep(index) {
    navState.step=index;
    syncStepHighlight();
    switch(index) {
      case 0: scrollOriginal("accObserverStar",true); break;
      case 1:
        if(modeKey()==="modePro") {navigate("fits",{focus:false,origin:"session-step"});scrollOriginal("proFitsStudioPanel");}
        else scrollOriginal("accFileSelect",true);
        break;
      case 2:
        if(modeKey()==="modePro") scrollOriginal(shown($("proFitsStatusBanner"))?"proFitsStatusBanner":"proFitsStudioPanel");
        else scrollOriginal("previewCard");
        break;
      case 3: navigate("lab",{origin:"session-step"}); break;
      case 4:
        if(modeKey()==="modePro") scrollOriginal(shown($("btnProDirectConvertAavso"))?"btnProDirectConvertAavso":"proFitsStudioPanel");
        else scrollOriginal("accConvertSection",true);
        break;
    }
  }
  function syncStepHighlight(){
    for(const child of stepsBar.querySelectorAll("button")) {
      if(Number(child.dataset.uxStep)===navState.step) child.setAttribute("aria-current","step");
      else child.removeAttribute("aria-current");
    }
  }
  for(const [i,key] of steps.entries()){
    const btn=element("button","uxStep-"+i,"ux-step",stepsBar);btn.type="button";btn.dataset.uxStep=String(i);
    element("span",null,"ux-step-number",btn).textContent=String(i+1);
    word(element("span",null,null,btn),key);
    btn.addEventListener("click",()=>selectStep(i));
  }
  syncStepHighlight();

  const labPanel=panels.lab;
  const labBar=element("div","uxLabActions","ux-section-actions",labPanel);
  word(element("p",null,"ux-muted",labBar),"labHint");
  button(labBar,"uxLabExpand","labFull",()=>{
    if(typeof window.openFullPageLightCurveModal==="function") window.openFullPageLightCurveModal(window.AstroLabArchivePoints?.preferredLabMode?.()||"aavso_combined");
    else clickExisting("btnExpandAavsoCurveFullPage");
  },"primary");
  routeButton(labBar,"uxLabBack","inspect","session","quiet");
  const labQuality=element("section","uxLabQuality","ux-inline-note ux-lab-quality",labPanel);
  word(element("b",null,null,labQuality),"warning");
  const labQualityText=element("p","uxLabQualityText","ux-live-status",labQuality);
  labQualityText.setAttribute("role","status");labQualityText.setAttribute("aria-live","polite"); labQuality.hidden=true;


  const fitPanel=panels.fits;
  routeButton(fitPanel,"uxFitsSession","inspect","session","quiet");

  const obsPanel=panels.observations;
  const obsActions=element("div","uxObsActions","ux-section-actions",obsPanel);
  button(obsActions,"uxObsOpen","obsOpen",()=>window.openObsTracker?.(),"primary");
  const obsMount=element("div","uxObservationMount","ux-inline-mount",obsPanel);

  const learnPanel=panels.learn;
  const guideChoices=element("div","uxGuideChoices","ux-taskgrid ux-guide-grid",learnPanel);
  const makeGuide=(id,titleKey,subKey,kind,imgName)=>{
    const card=element("section",null,"ux-taskcard ux-guide-card",guideChoices);
    const img=element("img",null,"ux-guide-image",card);
    img.src="assets/"+imgName; img.alt=""; img.loading="lazy";
    word(element("h2",null,null,card),titleKey);word(element("p",null,"ux-muted",card),subKey);
    button(card,id,"next",()=>openGuide(kind),"primary");
  };
  makeGuide("uxGuideStart","guideStart","guideStartSub","start","pptx_slide_1.jpg");
  makeGuide("uxGuideGraphs","guideGraph","guideGraphSub","graphs","graph_slide_2.png");
  const learnMount=element("div","uxLearningMount","ux-inline-mount",learnPanel);

  const settingsPanel=panels.settings;
  word(element("p",null,"ux-muted",settingsPanel),"settingsHint");
  const settingsMount=element("div","uxSettingsMount","ux-settings-mount",settingsPanel);
  const originalSettings=$("settingsGearWrap");
  if(originalSettings) settingsMount.append(originalSettings);
  // Support dialogs retain original QR/content and listeners without duplicating
  // the old navigation or logos in the quick observer panel.
  const partnerDetails=element("details","uxPartnerDetails","ux-partner-details",settingsPanel);
  word(element("summary",null,null,partnerDetails),"partners");
  if(partner)partnerDetails.append(partner);

  // Stable placeholders retain exact original position and parent when
  // closing a route. Dialogs are inline only in their corresponding route.
  const originals=new Map();
  function remember(id) {
    const node=$(id);
    if(!node || !node.parentNode) return;
    const mark=document.createComment("AstroLab UX original position: "+id);
    node.parentNode.insertBefore(mark,node);
    originals.set(id,{node,mark,role:node.getAttribute("role"),modal:node.getAttribute("aria-modal")});
  }
  ["uiThemeToggleBar","obsTrackerModal","beginnerGuidePresentationModal","graphGuideModal"].forEach(remember);
  function mount(id,parent,inline) {
    const old=originals.get(id); if(!old) return;
    if(old.node.parentNode!==parent) parent.append(old.node);
    if(inline) {
      old.node.classList.add("ux-inline-dialog");
      old.node.setAttribute("role","region"); old.node.removeAttribute("aria-modal");
    }
  }
  function restore(id) {
    const old=originals.get(id); if(!old) return;
    if(old.node.parentNode!==old.mark.parentNode) old.mark.after(old.node);
    old.node.classList.remove("ux-inline-dialog");
    if(old.role==null) old.node.removeAttribute("role"); else old.node.setAttribute("role",old.role);
    if(old.modal==null) old.node.removeAttribute("aria-modal"); else old.node.setAttribute("aria-modal",old.modal);
  }
  function activeSlide(id) {
    const tabs=Array.from($(id)?.querySelectorAll(".beginner-slide-tab")||[]);
    const which=tabs.findIndex(x=>x.classList.contains("active"));
    return Math.max(0,which);
  }
  function openGuide(kind) {
    if(navState.route!=="learn") navigate("learn",{focus:false});
    navState.guide=kind;
    if(kind==="start") {
      window.closeGraphGuideModal?.();
      if(window.openBeginnerGuideModal) window.openBeginnerGuideModal(activeSlide("beginnerSlideTabsBar"));
      else clickExisting("btnOpenBeginnerGuideTop");
    } else {
      window.closeBeginnerGuideModal?.();
      if(window.openGraphGuideModal) window.openGraphGuideModal(activeSlide("graphGuideTabsBar"));
      else clickExisting("btnOpenGraphGuideTop");
    }
    requestAnimationFrame(()=>{
      if(navState.route!=="learn") return;
      learnMount.scrollIntoView({block:"start"});
      const tabs=kind==="start"?$("beginnerSlideTabsBar"):$("graphGuideTabsBar");
      tabs?.querySelector(".beginner-slide-tab.active")?.focus({preventScroll:true});
    });
  }
  function leaveRoute(route) {
    if(route==="observations") { window.closeObsTracker?.(); restore("obsTrackerModal"); }
    if(route==="learn") {
      window.closeBeginnerGuideModal?.(); window.closeGraphGuideModal?.();
      restore("beginnerGuidePresentationModal"); restore("graphGuideModal");
    }
    if(route==="settings") {
      const menu=$("settingsPopoverMenu");
      if(menu?.classList.contains("open")) window.toggleSettingsPopover?.();
      restore("uiThemeToggleBar");
    }
  }
  function enterRoute(route) {
    if(route==="observations") {
      mount("obsTrackerModal",obsMount,true); if(!$("obsTrackerModal")?.classList.contains("open")) window.openObsTracker?.();
    }
    if(route==="learn") {
      mount("beginnerGuidePresentationModal",learnMount,true);
      mount("graphGuideModal",learnMount,true);
      if(navState.guide) openGuide(navState.guide);
    }
    if(route==="settings") {
      mount("uiThemeToggleBar",settingsMount,false);
      // The old engine closes the gear if the user clicks outside its wrap.
      // Open after the originating click has finished bubbling.
      requestAnimationFrame(()=>{
        if(navState.route==="settings"&&!$("settingsPopoverMenu")?.classList.contains("open")) clickExisting("btnSettingsGear");
      });
    }
  }
  function parked(el,on) {
    el.classList.toggle("ux-parked",on);
    if(on) {
      el.setAttribute("inert",""); el.setAttribute("aria-hidden","true");
    } else {
      el.removeAttribute("inert"); el.removeAttribute("aria-hidden");
    }
  }
  function updateVisibility(route) {
    for(const name of routes) panels[name].hidden=name!==route;
    parked(radar,route!=="radar");
    parked(left,route!=="session"&&route!=="fits");
    parked(right,route!=="session"&&route!=="fits"&&route!=="lab");
    for(const n of nav.querySelectorAll(".ux-navitem")) {
      if(n.dataset.uxRouteTarget===route) n.setAttribute("aria-current","page");
      else n.removeAttribute("aria-current");
    }
    homeActions.hidden=route!=="home";
    if(route!=="home") context.open=false;
    // The Settings page contains the full observer controls already. Its
    // top-bar shortcut focuses those controls instead of opening an empty popup.
    context.hidden=route==="settings";
    if(context.hidden)context.open=false;
    observerSettingsShortcut.hidden=route!=="settings";
    app.dataset.uxRoute=route;
    document.documentElement.dataset.uxRoute=route;
    back.disabled=navState.history.length===0;
    syncModePresentation();
    renderLanguage();
  }
  function renderLanguage() {
    for(const node of app.querySelectorAll("[data-ux-word]")) node.textContent=text(node.dataset.uxWord);
    nav.setAttribute("aria-label",text("nav"));stepsBar.setAttribute("aria-label",text("stepsTitle"));
    routeTitle.textContent=text(navState.route);
    routeSub.textContent=text(navState.route+"Sub");
    breadcrumb.textContent="AstroLab / "+text(navState.route);
    summary.title=text("context");
    syncCurrent();
  }
  function modeKey() {
    if(document.body.classList.contains("astrolab-pro-fits")) return "modePro";
    if(document.body.classList.contains("astrolab-lab-only")) return "modeLab";
    return "modeExport";
  }
  function syncModePresentation() {
    // Advanced navigation is permanent, independent of stored legacy interface preferences.
    const fitNav=$("uxNav-fits");
    fitNav.hidden=false;
  }
  function shown(el) {
    if(!el || el.hidden || el.style.display==="none") return false;
    const css=window.getComputedStyle(el);
    return css.display!=="none";
  }
  function put(id,value){const node=$(id);if(node&&node.textContent!==String(value))node.textContent=String(value);}
  let lastNightSource="",nightValue="—";
  function syncHomeFacts(){
    const records=window.getObsTrackerRecords?.();
    if(Array.isArray(records)){
      put("uxStatSessions",records.length);
      const stars=new Set(records.map(r=>String(r?.star||"").trim()).filter(Boolean).map(n=>String(window.AstroLabCore?.getCanonicalStarKey?.(n)||n).toUpperCase()));
      put("uxStatStars",stars.size);
    }
    // The engine exposes the real catalogue used by radar; translated heading
    // is only a fallback while that actual collection is not available.
    const catalogue=window.AAVSO_URGENT_CATALOGUE;
    const radarCount=$("v6RadarHeaderTitle")?.textContent?.match(/\(([\d\s,._]+)\)\s*$/)?.[1]||$("radarFilterAllBtn")?.textContent?.match(/\(([\d\s,._]+)\)\s*$/)?.[1];
    put("uxStatRadar",Array.isArray(catalogue)?catalogue.length:(radarCount?.trim()||"—"));
    const site=$("headerCitySelect")?.selectedOptions?.[0]?.textContent?.trim()||"—";
    const scope=$("headerScopeSelect")?.selectedOptions?.[0]?.textContent?.split(" (")[0]?.trim()||"Seestar";
    const observer=$("headerObscodeQuick")?.value?.trim()||"";
    put("uxProfileScope",scope);put("uxProfileSite",[observer,site].filter(Boolean).join(" · "));
    const nightSource=$("v6NighttimeWindowText")?.textContent?.trim()||"";
    if(nightSource!==lastNightSource){lastNightSource=nightSource;nightValue="—";
      if(nightSource){const n=window.computeLocalNighttimeWindow?.();if(n?.status==="approximate"||n?.status==="polar_night_24h")nightValue=[n.startStr,n.endStr].map(v=>String(v||"").replace(/^\d\d-\d\d /,"").replace(/ UTC$/,"" )).join("–")+" UTC";else if(n?.status==="no_astronomical_night")nightValue="—";}
    }
    put("uxStatNight",nightValue);
    $("uxStatNight").title=nightSource||text("noData");
  }
  function syncHomeWeather(){
    const st=window._OBSERVER_GEO_STATE||{},lg=getLang(),w=weatherPacks[lg]||weatherPacks.en;
    const ux=k=>window.AstroLabUX?.text?.(k)||text("noData");
    const finite=v=>typeof v==="number"&&Number.isFinite(v);
    const validPct=v=>finite(v)&&v>=0&&v<=100;
    const pct=v=>validPct(v)?v+"%":"—";
    const fmt=v=>String(v).replace(".",lg==="ru"||lg==="de"||lg==="es"||lg==="fr"||lg==="cs"?",":".");
    const coord=(v,pos,neg)=>finite(v)?Math.abs(v).toFixed(2)+"° "+(v>=0?pos:neg):"—";
    const validSite=finite(st.lat)&&Math.abs(st.lat)<=90&&finite(st.lon)&&Math.abs(st.lon)<=180;
    const place=validSite?st.lat.toFixed(4)+","+st.lon.toFixed(4):"";
    const hasForecast=validSite&&st.weatherPlaceKey===place&&validPct(st.skyClarityPct)&&validPct(st.cloudCoverPct);
    const forecastStatus=hasForecast?(st.weatherStatus==="fresh"?"fresh":"cached"):(st.weatherStatus==="loading"?"loading":"unavailable");
    put("uxWeatherLocation",validSite?["📍 "+(st.city||"—"),coord(st.lat,"N","S")+", "+coord(st.lon,"E","W")].join(" · "):text("noData"));
    put("uxWeatherTime",hasForecast&&st.lastSkySyncStr&&st.lastSkySyncStr!=="—"?w[10]+": "+st.lastSkySyncStr:"");
    put("uxWeatherSkyTitle",w[0]);put("uxWeatherSkyBadge",hasForecast?(forecastStatus==="cached"?"Open-Meteo · "+ux("cached"):"Open-Meteo"):ux(forecastStatus));
    put("uxWeatherSkyValue",hasForecast?pct(st.skyClarityPct):"—");
    put("uxWeatherSkyCaption",w[1]);put("uxWeatherSkyDetail",w[2]+" "+(hasForecast?pct(st.cloudCoverPct):"—"));
    const temp=hasForecast&&st.tempC!==null&&st.tempC!==undefined&&st.tempC!==""&&Number.isFinite(Number(st.tempC))?fmt(st.tempC)+" °C":"—";
    put("uxWeatherSkyNote",w[3]+" "+(hasForecast?pct(st.humidity):"—")+" · "+temp);
    put("uxWeatherSkySub",[w[4]+" "+(hasForecast?pct(st.cloudLow):"—"),w[5]+" "+(hasForecast?pct(st.cloudMid):"—"),w[6]+" "+(hasForecast?pct(st.cloudHigh):"—")].join(" · "));
    $("uxWeatherSkyBar").style.width=(hasForecast?st.cloudCoverPct:0)+"%";
    $("uxWeatherCard").dataset.weatherState=forecastStatus;
    let lunar=null;
    try{if(validSite&&window.computeRegionalLunarEphemeris)lunar=window.computeRegionalLunarEphemeris(st.lat,st.lon,new Date());}catch(_){}
    const phase=window.SKY_MOON_I18N?.[lg]?.phases?.[lunar?.phaseIdx]||"";
    const validMoon=validPct(lunar?.illumPct)&&finite(lunar?.topoAltDeg);
    const above=validMoon&&lunar.topoAltDeg>=0;
    const usno=validSite&&st.weatherPlaceKey===place&&validPct(st.usnoIllumPct);
    const finalIllum=usno?st.usnoIllumPct:lunar?.illumPct;
    put("uxWeatherMoonTitle",w[7]+(phase?" · "+phase:""));
    put("uxWeatherMoonBadge",validMoon?(above?w[12]:w[11]):text("noData"));
    put("uxWeatherMoonValue",validMoon?pct(finalIllum):"—");
    put("uxWeatherMoonCaption",w[8]);
    put("uxWeatherMoonDetail",w[9]+" "+(validMoon?(lunar.topoAltDeg>0?"+":"")+lunar.topoAltDeg+"°":"—"));
    put("uxWeatherMoonNote",validMoon?ux("localMoon")+(usno?" · USNO "+pct(finalIllum):""):"—");
    put("uxWeatherMoonSub",validMoon?ux(above?"moonAbove":"moonBelow"):text("noData"));
    $("uxWeatherMoonBar").style.width=(validMoon?finalIllum:0)+"%";
    $("uxWeatherCard").dataset.moonState=validMoon?(above?"above":"below"):"unknown";
  }
  function syncCurrent() {
    const target=String($("starid")?.value||"").trim();
    const targetLabel=target||text("notSelected");
    if(heroStar.textContent!==targetLabel) heroStar.textContent=targetLabel;
    const modeLabel=text("activeMode")+": "+text(modeKey());
    if($("uxActiveMode").textContent!==modeLabel) $("uxActiveMode").textContent=modeLabel;
    // Copy only the existing human-readable status. Never interpret numeric
    // values, assert eligibility, or alter the underlying validation result.
    const source=modeKey()==="modePro"?$("proFitsStatusBanner"):$("convertLockReasonBanner");
    const csv=$("csvModePipelineBadge");
    const readable=e=>shown(e)?e.textContent?.trim()||"":"";
    // Preserve semantic list/block boundaries even when the original panel is
    // off-route. textContent alone would concatenate adjacent warning blocks.
    const warningLines=e=>{
      if(!e)return [];
      const kids=Array.from(e.children||[]);
      if(kids.length&&kids.every(n=>["DIV","P","LI","UL","OL"].includes(n.tagName)))return kids.flatMap(warningLines);
      const v=e.textContent?.trim()||"";return v?[v]:[];
    };
    const gate=modeKey()==="modePro"?$("btnProDirectConvertAavso"):$("btnConvert");
    const guardLocked=Boolean(window.AstroLabCalibrationGuard?.isLocked?.());
    const guardLines=guardLocked&&shown($("calibrationGuardInlineBanner"))?warningLines($("calibGuardInlineSummary")):[];
    const datasetState=navState.route==="home"||guardLocked?window.getAstroLabScientificDatasetState?.():undefined;
    // Only actual local-file provenance counts as a current observation.
    // Target selection, demo data, radar/cache and archived history are not a started file session.
    const hasUserFiles=["seestar_per_frame","summary","existing_extended","fits_pro"].includes(datasetState?.source);
    if(navState.route==="home"){hero.dataset.sessionActive=String(hasUserFiles); heroSession.hidden=!hasUserFiles; status.hidden=!hasUserFiles;}
    // The existing gate title may be stale immediately after a locale switch.
    // Resolve the original reason code through the application's own i18n.
    const localizedReason=gate?.disabled&&datasetState?.blockReason?String(window.AstroLabUX?.text?.(datasetState.blockReason)||"").trim():"";
    const gateReason=gate?.disabled?(localizedReason||String(gate.title||"").trim()):"";
    const composeWarnings=parts=>{
      const unique=parts.flatMap(v=>Array.isArray(v)?v:[v]).map(v=>String(v||"").trim()).filter(Boolean).filter((v,i,a)=>a.indexOf(v)===i);
      // A hard-reason line already rendered by the calibration guard includes
      // its localized prefix; do not append the same bare reason again.
      if(gateReason&&unique.some(v=>v!==gateReason&&v.endsWith(gateReason)))return unique.filter(v=>v!==gateReason).join("\n");
      if(gateReason&&!unique.includes(gateReason))unique.push(gateReason);
      return unique.join("\n");
    };
    // The real FITS banner has a concise heading with the actual frame counts
    // and a human-readable verdict; its technical disclosure remains in PRO.
    const fitsHeading=modeKey()==="modePro"&&shown(source)?source.querySelector("strong")?.textContent?.trim()||"":"";
    put("uxActiveData",fitsHeading); activeData.hidden=!fitsHeading;
    const fitsHuman=modeKey()==="modePro"&&fitsHeading?Array.from(source.children).filter(n=>!["STRONG","DETAILS"].includes(n.tagName)).flatMap(warningLines):[];
    const directMessage=fitsHuman.length?fitsHuman:readable(source);
    const message=composeWarnings([directMessage,guardLines,readable(csv)]);
    const homeMessage=composeWarnings([fitsHuman[0]||directMessage,guardLines,readable(csv)]);
    // Observe the existing real button and guard. Never compute or grant eligibility.
    const sourceKind=datasetState?.source;
    const noSource=sourceKind==="unknown"||(!target&&!sourceKind);
    const exportState=gate?.disabled&&((Array.isArray(directMessage)?directMessage.length:directMessage)||guardLocked||sourceKind&&sourceKind!=="unknown")?"exportUnavailable":(noSource?"exportUnknown":(message?"exportReview":"exportUnknown"));
    put("uxExportState",text(exportState));status.dataset.state=exportState;
    syncHomeFacts();
    if(quality.textContent!==homeMessage) quality.textContent=homeMessage;
    quality.hidden=!homeMessage;
    if(labQualityText.textContent!==message)labQualityText.textContent=message;
    labQuality.hidden=!message;
    if(navState.route==="home") syncHomeWeather();

  }

  function visibleCanvas(id) {
    const el=$(id);
    return Boolean(el&&el.parentElement&&el.getBoundingClientRect().width>0&&
      el.parentElement.getBoundingClientRect().width>0&&!el.closest(".ux-parked,[inert]")&&window.getComputedStyle(el).visibility!=="hidden"&&shown(el));
  }
  // Use only the existing native plot and frame functions. No forced catalogue
  // refresh, no synthetic event for science controls, no reassignment of data.
  function scheduleRedraw() {
    cancelAnimationFrame(navState.raf);
    navState.raf=requestAnimationFrame(()=>requestAnimationFrame(()=>{
      if(["session","lab","fits"].includes(navState.route)) {
        const sc=window._STATE_CURVES;
        // A prepared past observation may have a presentation series without
        // live CSV text. The original renderer parses the live CSV; using it
        // here would overwrite that series just because a route was opened.
        const preparedHistory=Array.isArray(sc?.currentSessionPoints)&&sc.currentSessionPoints.some(p=>p?.source==="LAB_IMPORT");
        if(!preparedHistory&&!$("fullPageLightCurveModal")?.classList.contains("open")) {
          if(visibleCanvas("lightCurveCanvas")) window.renderUserOnlyLightCurveCard?.();
          // Redraw existing cached AID only for the exact engine request key
          // (same target, observer and date window). Never force a lookup
          // solely because a user navigated.
          const active=String($("starid")?.value||window.STATE?.catalogStarName||sc?.currentSessionPoints?.[0]?.star||"").trim();
          const canonical=active&&window.AstroLabCore?.getCanonicalStarKey?.(active);
          const observer=String($("obscode")?.value||$("headerObscodeQuick")?.value||"").trim().toUpperCase();
          const days=Number($("fpDaysBackSelect")?.value||180);
          const cached=canonical?[canonical,observer,days].join("||"):"";
          if(visibleCanvas("dssFallbackCanvas")&&cached&&sc?.aavsoLoadedForStar===cached&&sc?.aavsoNetworkStatus!=="loading") {
            Promise.resolve(window.renderAavsoAndContributionWidget?.("",false)).catch(e=>console.warn("AstroLab UX chart redraw:",e));
          }
        }
      }
      if(navState.route==="fits"&&visibleCanvas("proFitsCanvas")) {
        const pro=window.AstroLabProFits,state=pro?._getState?.();
        if(state?.previewFrames?.length) pro.drawFrame?.(state.frameIdx);
      }
      if(navState.route==="observations"&&$("obsTrackerModal")?.classList.contains("open")) window.renderObsTrackerModal?.();
    }));
  }
  function navigate(route,options={}) {
    if(!routes.includes(route)) return false;
    if(route==="fits"&&modeKey()!=="modePro"){
      // A tour must not alter a scientific mode or open a replacement prompt.
      if(options.origin==="tour"){
        navigate("session",{...options,origin:"tour-fits-source"});
        window.AstroLabUXSession?.selectStep(1,{focus:false});
        return true;
      }
      if(!askFitsEntry("open"))return false;
      window.setAstrolabWorkflowMode?.("pro_fits");
      if(modeKey()!=="modePro")return false;
    }
    const previous=navState.route;
    if(previous!==route) {
      if(options.history!==false) navState.history.push(previous);
      leaveRoute(previous);
      navState.route=route;
      updateVisibility(route);
      enterRoute(route);
      window.dispatchEvent(new CustomEvent("astrolab:routechange",{detail:{route,previous,origin:options.origin||"navigation"}}));
      // Do not jump the user into a modal or change the workflow mode.
      if(options.focus!==false) {
        window.scrollTo({top:0,left:0,behavior:"instant"});
        routeTitle.focus({preventScroll:true});
      }
      scheduleRedraw();
    } else {
      updateVisibility(route); scheduleRedraw();
      if(route==="observations"&&!$("obsTrackerModal")?.classList.contains("open")) window.openObsTracker?.();
      if(route==="settings"&&!$("settingsPopoverMenu")?.classList.contains("open")) requestAnimationFrame(()=>clickExisting("btnSettingsGear"));
    }
    return true;
  }
  function goBack() {
    if(navState.history.length) navigate(navState.history.pop(),{history:false,origin:"back"});
  }
  // Engine actions that historically revealed/focused controls on the one-page
  // layout now reveal that route before the original listener runs. They still
  // run exactly once and use original data/gates.
  document.addEventListener("click",ev=>{
    const action=ev.target?.closest?.("button,a");
    if(!action) return;
    if(["btnCritModalOpenInputs","btnLabReminderPrepare"].includes(action.id)) navigate("session",{focus:false,origin:"original-action"});
    if(["btnV6EditLocation","btnUrgentEditLocation"].includes(action.id)) {
      navigate("settings",{focus:false,origin:"change-site"});
      // Focus after both the legacy close-on-outside handler and the original
      // location action have run. Do not trigger geolocation or change the city.
      requestAnimationFrame(()=>{
        if(navState.route!=="settings") return;
        if(!$("settingsPopoverMenu")?.classList.contains("open")) clickExisting("btnSettingsGear");
        requestAnimationFrame(()=>{
          const city=$("headerCitySelect");
          if(city&&navState.route==="settings") {city.scrollIntoView({block:"center"});city.focus({preventScroll:true});}
        });
      });
    }
    if(action.id==="btnDiagnose") {
      if(navState.route!=="settings") navigate("settings",{focus:false,origin:"diagnostics"});
      requestAnimationFrame(()=>{
        if(navState.route!=="settings") return;
        if(!$("settingsPopoverMenu")?.classList.contains("open")) clickExisting("btnSettingsGear");
        if($("settingsTechCollapsible")) $("settingsTechCollapsible").open=true;
      });
    }
    if(action.id==="btnPullStarToConverterModal") queueMicrotask(()=>navigate("session",{focus:false,origin:"dossier"}));
    if(action.id==="btnAcceptUniverseLuckTarget") navigate("session",{focus:false,origin:"accepted-radar-target"});
    if(action.classList.contains("btn-obs-prep-aavso")) {
      const wasOpen=$("obsTrackerModal")?.classList.contains("open");
      // A trusted click can run a microtask checkpoint between capture and
      // target listeners. Await the next frame, after the original handler
      // has actually prepared its selected record and closed the dialog.
      requestAnimationFrame(()=>{
        if(wasOpen&&!$("obsTrackerModal")?.classList.contains("open"))
          navigate("session",{focus:false,origin:"prepared-observation"});
      });
    }
    if(["btnSplashQuickSync","btnSplashQuickLoadCsv"].includes(action.id)) navigate("session",{focus:false,origin:"startup-shortcut"});
    if(action.id==="btnSplashQuickTracker") queueMicrotask(()=>navigate("observations",{focus:false,origin:"startup-shortcut"}));
    if(action.id==="btnSplashQuickRadar") queueMicrotask(()=>navigate("radar",{focus:false,origin:"startup-shortcut"}));
    if(action.id==="btnModeProFits"&&navState.route!=="session") queueMicrotask(()=>navigate("fits",{focus:false,origin:"explicit-mode"}));
    if(["btnModeLabOnly","btnModeExportAavso"].includes(action.id)&&navState.route==="fits") queueMicrotask(()=>navigate("session",{focus:false,origin:"explicit-mode"}));
    if(["btnEmptyStateSelectCsv","btnEmptyStateLoadDemo"].includes(action.id)&&navState.route==="lab") navigate(modeKey()==="modePro"?"fits":"session",{focus:false,origin:"original-action"});
    // Inline guides cannot both remain open. Original book contents and
    // navigation are untouched. Top shortcuts outside this route stay modal.
    if(navState.route==="learn") {
      if(action.id==="btnOpenBeginnerGuideTop"){window.closeGraphGuideModal?.();navState.guide="start";}
      if(action.id==="btnOpenGraphGuideTop"){window.closeBeginnerGuideModal?.();navState.guide="graphs";}
    }
  },true);
  // If the original graph linker successfully selects a FITS frame while the
  // image column is parked, reveal the original FITS route. Result validation,
  // frame identity and selection are performed entirely by the existing engine.
  const proForLink=window.AstroLabProFits;
  if(proForLink&&typeof proForLink.goToLinkedFrame==="function") {
    const originalGoToFrame=proForLink.goToLinkedFrame;
    proForLink.goToLinkedFrame=function(...args) {
      const result=originalGoToFrame.apply(this,args);
      if(result&&navState.route!=="fits"&&navState.route!=="session") navigate("fits",{focus:false,origin:"linked-frame"});
      return result;
    };
  }
  // Keep mode/locale/presentation labels synchronized with the original app.
  new MutationObserver(()=>{syncModePresentation();syncCurrent();}).observe(document.body,{attributes:true,attributeFilter:["class"]});
  new MutationObserver(()=>{renderLanguage();syncModePresentation();}).observe(document.documentElement,{attributes:true,attributeFilter:["lang","data-astrolab-ux-expert"]});
  document.addEventListener("input",ev=>{if(["starid","headerObscodeQuick"].includes(ev.target?.id)) syncCurrent();});
  document.addEventListener("change",ev=>{if(["starid","langSelect","splashLangSelect","headerScopeSelect","headerCitySelect","headerObscodeQuick"].includes(ev.target?.id)) queueMicrotask(renderLanguage);});
  window.addEventListener("astrolab:expertchange",syncModePresentation);
  window.addEventListener("resize",scheduleRedraw,{passive:true});
  for(const id of ["proFitsStatusBanner","convertLockReasonBanner","csvModePipelineBadge","headerSkyClarityText","headerSkyClaritySubText","headerMoonPhaseText","headerMoonPhaseSubText","v6RadarHeaderTitle","v6NighttimeWindowText","obsTrackerTableBody","settingsCityAutoStatus","calibrationGuardInlineBanner","calibGuardInlineSummary","btnConvert","btnProDirectConvertAavso"]) {
    const node=$(id); if(node) new MutationObserver(syncCurrent).observe(node,{attributes:true,attributeFilter:["style","hidden","class","disabled","title"],childList:true,subtree:true,characterData:true});
  }
  // The original star field sometimes changes programmatically without an
  // event. Read it when the existing reconciliation/status nodes change.
  const targetStatus=$("previewStatus");
  if(targetStatus) new MutationObserver(syncCurrent).observe(targetStatus,{childList:true,subtree:true,characterData:true});

  // Programmatic heading focus remains for keyboard/screen-reader navigation;
  // ordinary pointer route changes do not draw a giant title outline.
  document.addEventListener("pointerdown",()=>{app.dataset.uxInput="pointer";},true);
  document.addEventListener("keydown",e=>{if(["Tab","Enter"," ","ArrowUp","ArrowDown","ArrowLeft","ArrowRight"].includes(e.key))app.dataset.uxInput="keyboard";},true);
  app.classList.add("ux-shell");
  updateVisibility("home");
  window.AstroLabUXShell=Object.freeze({
    navigate, goBack,
    get currentRoute(){return navState.route;},
    get routes(){return routes.slice();},
    text, refresh:scheduleRedraw,
    openContext(){context.open=true;},
    openGuide
  });
  window.dispatchEvent(new CustomEvent("astrolab:routechange",{detail:{route:"home",previous:null,origin:"init"}}));
})();
