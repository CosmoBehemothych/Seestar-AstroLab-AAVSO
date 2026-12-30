/* Presentation-only guidance. No photometric state or workflow mode is changed. */
(function () {
  'use strict';
  if (window.AstroLabUXGuidance) return;
  const TEXT = {
    en: {
      simple:'Basic', expert:'PRO', mode:'Interface detail', modeHint:'Show advanced tools in the navigation. This does not change the calculation or clear measurements.', search:'Find a tool', searchHint:'Search tools and screens…', noMatch:'No matching tools', close:'Close', tour:'Navigation tour', tourIntro:'Get to know the application in five steps. No settings or data will be changed.', start:'Start tour', skip:'Skip tour', back:'Back', next:'Next', finish:'Finish', replay:'Repeat tour', step:'Step {n} of 5', go:'Open this screen', support:'Support the author', donate:'Support AAVSO', vendor:'Seestar', email:'Email the author', update:'Updates', check:'Check for updates', checking:'Checking GitHub Releases…', unchecked:'A release check is pending.', current:'Installed v{local} · no newer release found (latest v{latest}).', available:'Installed v{local} · release v{latest} is available.', offline:'Installed v{local} · could not reach GitHub. Try again when online.', release:'Open release page', manual:'Downloads and installation are always manual.', routes:['Home','Target radar','Observation session','Light-curve laboratory','PRO FITS photometry','My observations','Learning and guides','Settings'], tools:['Find targets, filters and observing conditions','Load Seestar CSV files and check data','Light curve, phase, quality and reference observations','FITS files, calibration and star selection','Local history and submission journal','Getting started and reading graphs','Language, telescope, location and API settings'], steps:[['Home and navigation','Use the navigation to open each screen; Ctrl+K finds any tool.','home'],['Find a target','The radar helps choose targets and see observing conditions.','radar'],['Prepare observations','In the session, choose the star and source files; review all quality warnings before export.','session'],['Explore the laboratory','Inspect your light curve and reference observations. Turn on PRO to reveal advanced FITS tools.','lab'],['Your history and settings','Use My observations for local history; find configuration in Settings and lessons in Learning.','observations']]
    },
    ru: {
      simple:'Обычный', expert:'ПРО', mode:'Детализация интерфейса', modeHint:'Показывает расширенные инструменты в навигации. Не меняет расчёт и не удаляет измерения.', search:'Найти инструмент', searchHint:'Поиск инструментов и страниц…', noMatch:'Инструменты не найдены', close:'Закрыть', tour:'Знакомство с программой', tourIntro:'Познакомьтесь с программой за пять шагов. Настройки и данные не изменятся.', start:'Начать обучение', skip:'Пропустить', back:'Назад', next:'Далее', finish:'Готово', replay:'Повторить обучение', step:'Шаг {n} из 5', go:'Открыть этот раздел', support:'Поддержать автора', donate:'Поддержать AAVSO', vendor:'Seestar', email:'Написать автору', update:'Обновления', check:'Проверить обновления', checking:'Проверяем релизы GitHub…', unchecked:'Ожидается проверка релизов.', current:'Установлена v{local} · более новой версии не найдено (последняя v{latest}).', available:'Установлена v{local} · доступна версия v{latest}.', offline:'Установлена v{local} · нет связи с GitHub. Повторите при подключении к сети.', release:'Открыть страницу релиза', manual:'Загрузка и установка выполняются только вручную.', routes:['Главная','Радар целей','Сессия наблюдений','Лаборатория кривой блеска','ПРО: FITS-фотометрия','Мои наблюдения','Обучение и справка','Настройки'], tools:['Поиск целей, фильтры и условия наблюдений','Загрузка CSV Seestar и проверка данных','Кривая блеска, фаза, качество и опорные наблюдения','FITS-файлы, калибровка и выбор звёзд','Локальная история и журнал отправки','С чего начать и как читать графики','Язык, телескоп, место наблюдения и API'], steps:[['Главная и навигация','Открывайте нужные разделы через меню; Ctrl+K поможет найти любой инструмент.','home'],['Поиск цели','Радар поможет выбрать звезду и оценить условия наблюдения.','radar'],['Подготовка наблюдений','В сессии выберите звезду и файлы; перед экспортом изучите все предупреждения о качестве.','session'],['Лаборатория','Здесь можно изучить кривую блеска и опорные наблюдения. Включите ПРО для расширенных FITS-инструментов.','lab'],['История и настройки','В разделе «Мои наблюдения» хранится локальная история; настройки и учебные материалы находятся в отдельных разделах.','observations']]
    },
    es: {
      simple:'Básico',expert:'PRO',mode:'Detalle de la interfaz',modeHint:'Muestra herramientas avanzadas en la navegación. No cambia los cálculos ni borra las mediciones.',search:'Buscar herramienta',searchHint:'Buscar herramientas y pantallas…',noMatch:'No hay herramientas coincidentes',close:'Cerrar',tour:'Visita guiada',tourIntro:'Conoce la aplicación en cinco pasos. No se modificarán ajustes ni datos.',start:'Iniciar recorrido',skip:'Omitir',back:'Atrás',next:'Siguiente',finish:'Finalizar',replay:'Repetir recorrido',step:'Paso {n} de 5',go:'Abrir esta pantalla',support:'Apoyar al autor',donate:'Apoyar AAVSO',vendor:'Seestar',email:'Escribir al autor',update:'Actualizaciones',check:'Buscar actualizaciones',checking:'Consultando GitHub Releases…',unchecked:'Pendiente de consulta.',current:'Instalada v{local} · no hay una versión más reciente (última v{latest}).',available:'Instalada v{local} · disponible v{latest}.',offline:'Instalada v{local} · no se pudo conectar con GitHub. Reintenta en línea.',release:'Abrir página de la versión',manual:'La descarga y la instalación siempre son manuales.',routes:['Inicio','Radar de objetivos','Sesión de observación','Laboratorio de curvas de luz','Fotometría FITS PRO','Mis observaciones','Aprendizaje y guías','Ajustes'],tools:['Buscar objetivos, filtros y condiciones de observación','Cargar CSV de Seestar y comprobar datos','Curva de luz, fase, calidad y observaciones de referencia','Archivos FITS, calibración y selección de estrellas','Historial local y registro de envíos','Primeros pasos y lectura de gráficas','Idioma, telescopio, ubicación y API'],steps:[['Inicio y navegación','Abre las pantallas desde el menú; Ctrl+K encuentra herramientas.','home'],['Buscar un objetivo','El radar ayuda a elegir objetivos y consultar condiciones.','radar'],['Preparar las observaciones','Elige la estrella y archivos; revisa todas las alertas de calidad antes de exportar.','session'],['Explorar el laboratorio','Examina la curva de luz y observaciones de referencia. Activa PRO para ver herramientas FITS avanzadas.','lab'],['Historial y ajustes','Mis observaciones contiene el historial local; en Ajustes y Aprendizaje encontrarás opciones y guías.','observations']]
    },
    de: {
      simple:'Einfach',expert:'PRO',mode:'Detailgrad der Oberfläche',modeHint:'Zeigt erweiterte Werkzeuge in der Navigation. Berechnungen und Messungen bleiben unverändert.',search:'Werkzeug suchen',searchHint:'Werkzeuge und Ansichten suchen…',noMatch:'Keine passenden Werkzeuge',close:'Schließen',tour:'Einführung',tourIntro:'Lerne die Anwendung in fünf Schritten kennen. Einstellungen und Daten bleiben unverändert.',start:'Einführung starten',skip:'Überspringen',back:'Zurück',next:'Weiter',finish:'Fertig',replay:'Einführung wiederholen',step:'Schritt {n} von 5',go:'Ansicht öffnen',support:'Autor unterstützen',donate:'AAVSO unterstützen',vendor:'Seestar',email:'E-Mail an den Autor',update:'Aktualisierungen',check:'Nach Updates suchen',checking:'GitHub Releases werden geprüft…',unchecked:'Release-Prüfung steht aus.',current:'Installiert v{local} · keine neuere Version gefunden (aktuell v{latest}).',available:'Installiert v{local} · Version v{latest} verfügbar.',offline:'Installiert v{local} · GitHub nicht erreichbar. Online erneut versuchen.',release:'Release-Seite öffnen',manual:'Download und Installation erfolgen immer manuell.',routes:['Start','Zielradar','Beobachtungssitzung','Lichtkurven-Labor','PRO FITS-Photometrie','Meine Beobachtungen','Lernen und Anleitungen','Einstellungen'],tools:['Ziele, Filter und Beobachtungsbedingungen','Seestar-CSV laden und Daten prüfen','Lichtkurve, Phase, Qualität und Referenzbeobachtungen','FITS-Dateien, Kalibrierung und Sternauswahl','Lokaler Verlauf und Übermittlungsprotokoll','Erste Schritte und Diagramme lesen','Sprache, Teleskop, Standort und API'],steps:[['Start und Navigation','Öffne Ansichten im Menü; Ctrl+K findet Werkzeuge.','home'],['Ziel suchen','Das Radar hilft bei der Zielauswahl und den Beobachtungsbedingungen.','radar'],['Beobachtungen vorbereiten','Stern und Dateien wählen; vor dem Export alle Qualitätswarnungen prüfen.','session'],['Labor erkunden','Lichtkurve und Referenzbeobachtungen ansehen. PRO zeigt erweiterte FITS-Werkzeuge.','lab'],['Verlauf und Einstellungen','Meine Beobachtungen enthält den lokalen Verlauf; Einstellungen und Lernmaterial haben eigene Ansichten.','observations']]
    },
    fr: {
      simple:'Simple',expert:'PRO',mode:'Niveau de détail',modeHint:'Affiche les outils avancés dans la navigation. Les calculs et mesures restent inchangés.',search:'Trouver un outil',searchHint:'Rechercher outils et écrans…',noMatch:'Aucun outil correspondant',close:'Fermer',tour:'Visite guidée',tourIntro:'Découvrez l’application en cinq étapes, sans modifier vos paramètres ni vos données.',start:'Commencer la visite',skip:'Ignorer',back:'Retour',next:'Suivant',finish:'Terminer',replay:'Refaire la visite',step:'Étape {n} sur 5',go:'Ouvrir cet écran',support:'Soutenir l’auteur',donate:'Soutenir AAVSO',vendor:'Seestar',email:'Écrire à l’auteur',update:'Mises à jour',check:'Vérifier les mises à jour',checking:'Vérification de GitHub Releases…',unchecked:'Vérification des versions en attente.',current:'Installée v{local} · aucune version plus récente (dernière v{latest}).',available:'Installée v{local} · version v{latest} disponible.',offline:'Installée v{local} · GitHub inaccessible. Réessayez en ligne.',release:'Ouvrir la page de version',manual:'Téléchargement et installation toujours manuels.',routes:['Accueil','Radar des cibles','Session d’observation','Laboratoire de courbes de lumière','Photométrie FITS PRO','Mes observations','Apprentissage et guides','Paramètres'],tools:['Cibles, filtres et conditions d’observation','Charger les CSV Seestar et vérifier les données','Courbe de lumière, phase, qualité et observations de référence','Fichiers FITS, étalonnage et sélection des étoiles','Historique local et journal des envois','Premiers pas et lecture des graphiques','Langue, télescope, lieu et API'],steps:[['Accueil et navigation','Ouvrez les écrans par le menu ; Ctrl+K trouve les outils.','home'],['Trouver une cible','Le radar aide à choisir une cible et à connaître les conditions.','radar'],['Préparer les observations','Choisissez l’étoile et les fichiers ; vérifiez tous les avertissements de qualité avant l’export.','session'],['Explorer le laboratoire','Examinez la courbe de lumière et les observations de référence. Activez PRO pour les outils FITS avancés.','lab'],['Historique et paramètres','Mes observations contient l’historique local ; les paramètres et guides ont leurs propres écrans.','observations']]
    },
    cs: {
      simple:'Základní',expert:'PRO',mode:'Podrobnost rozhraní',modeHint:'Zobrazí pokročilé nástroje v navigaci. Výpočty ani měření se nemění.',search:'Najít nástroj',searchHint:'Hledat nástroje a obrazovky…',noMatch:'Žádné odpovídající nástroje',close:'Zavřít',tour:'Průvodce navigací',tourIntro:'Poznejte aplikaci v pěti krocích. Nastavení ani data se nezmění.',start:'Spustit průvodce',skip:'Přeskočit',back:'Zpět',next:'Další',finish:'Hotovo',replay:'Zopakovat průvodce',step:'Krok {n} z 5',go:'Otevřít obrazovku',support:'Podpořit autora',donate:'Podpořit AAVSO',vendor:'Seestar',email:'Napsat autorovi',update:'Aktualizace',check:'Zkontrolovat aktualizace',checking:'Kontrola GitHub Releases…',unchecked:'Kontrola verzí zatím neproběhla.',current:'Nainstalováno v{local} · novější verze nenalezena (poslední v{latest}).',available:'Nainstalováno v{local} · dostupná v{latest}.',offline:'Nainstalováno v{local} · GitHub nedostupný. Zkuste znovu po připojení.',release:'Otevřít stránku verze',manual:'Stažení a instalace jsou vždy ruční.',routes:['Domů','Radar cílů','Pozorovací relace','Laboratoř světelných křivek','PRO FITS fotometrie','Moje pozorování','Výuka a návody','Nastavení'],tools:['Cíle, filtry a pozorovací podmínky','Načíst Seestar CSV a zkontrolovat data','Světelná křivka, fáze, kvalita a referenční pozorování','Soubory FITS, kalibrace a výběr hvězd','Místní historie a deník odesílání','První kroky a čtení grafů','Jazyk, dalekohled, místo a API'],steps:[['Domů a navigace','Otevírejte obrazovky z nabídky; Ctrl+K najde nástroje.','home'],['Najít cíl','Radar pomáhá vybírat cíle a sledovat podmínky.','radar'],['Příprava pozorování','Vyberte hvězdu a soubory; před exportem zkontrolujte všechna varování o kvalitě.','session'],['Laboratoř','Prohlédněte světelnou křivku a referenční pozorování. PRO zpřístupní pokročilé nástroje FITS.','lab'],['Historie a nastavení','Moje pozorování obsahuje místní historii; nastavení a výuka mají vlastní obrazovky.','observations']]
    },
    zh: {
      simple:'基础',expert:'PRO',mode:'界面详细程度',modeHint:'在导航中显示高级工具，不改变计算方法或清除测量数据。',search:'查找工具',searchHint:'搜索工具和页面…',noMatch:'没有匹配的工具',close:'关闭',tour:'导航导览',tourIntro:'五步了解应用，不会修改设置或数据。',start:'开始导览',skip:'跳过',back:'上一步',next:'下一步',finish:'完成',replay:'重新导览',step:'第 {n} 步，共 5 步',go:'打开此页面',support:'支持作者',donate:'支持 AAVSO',vendor:'Seestar',email:'联系作者',update:'更新',check:'检查更新',checking:'正在查询 GitHub Releases…',unchecked:'等待检查发布版本。',current:'已安装 v{local} · 未发现更新版本（最新 v{latest}）。',available:'已安装 v{local} · 可用版本 v{latest}。',offline:'已安装 v{local} · 无法连接 GitHub，请联网后重试。',release:'打开发布页面',manual:'下载和安装均由用户手动完成。',routes:['首页','目标雷达','观测会话','光变曲线实验室','PRO FITS 测光','我的观测','学习与指南','设置'],tools:['查找目标、筛选器和观测条件','加载 Seestar CSV 并检查数据','光变曲线、相位、质量和参考观测','FITS 文件、校准和恒星选择','本地历史和提交日志','入门和图表阅读','语言、望远镜、位置和 API'],steps:[['首页与导航','通过菜单打开页面；Ctrl+K 可查找工具。','home'],['寻找目标','雷达帮助选择目标并查看观测条件。','radar'],['准备观测','选择恒星和源文件，导出前查看所有质量警告。','session'],['探索实验室','检查光变曲线和参考观测。启用 PRO 显示高级 FITS 工具。','lab'],['历史与设置','我的观测保存本地历史；设置和学习页面提供配置和指南。','observations']]
    },
    ber: {
      simple:'Afessas',expert:'PRO',mode:'Talɣa n ugrudem',modeHint:'Sken ifecka n PRO deg tunigin. Ur ibeddel ara asiḍen neɣ akkes iktalen.',search:'Nadi afecku',searchHint:'Nadi ifecka d yisebtar…',noMatch:'Ulac afecku i yettwafen',close:'Mdel',tour:'Amnir n tunigin',tourIntro:'Issin asnas s semmus n yisurifen. Iɣewwaṛen d yisefka ur ttbeddilen ara.',start:'Bdu amnir',skip:'Zgel',back:'Uɣal',next:'Ddu ɣer zdat',finish:'Fak',replay:'Ales amnir',step:'Asurif {n} seg 5',go:'Ldi asebtar-a',support:'Ɛiwen ameskar',donate:'Ɛiwen AAVSO',vendor:'Seestar',email:'Azen imayl i umeskar',update:'Isnifal',check:'Senqed isnifal',checking:'Asenqed n GitHub Releases…',unchecked:'Asenqed n tiseqqalin ur yebdi ara.',current:'Yettwasbedd v{local} · ulac taseqqelt tamaynut (taneggarut v{latest}).',available:'Yettwasbedd v{local} · taseqqelt v{latest} tella.',offline:'Yettwasbedd v{local} · GitHub ur yettwattwaḍ ara. Ɛreḍ tikkelt-nniḍen mi ara tili teqqneḍ.',release:'Ldi asebtar n tseqqelt',manual:'Asider d usebded s ufus kan.',routes:['Asnubeg','Radar n yiswi','Tiɣimit n tmuɣli','Tanezribt n uzrir n tafat','PRO FITS','Timɣliwin-iw','Almad d yimniren','Iɣewwaṛen'],tools:['Nadi iswi, imzizdeg d tegnatin n tmuɣli','Sali CSV Seestar, senqed isefka','Azrir n tafat, azgen, taɣara d tmuɣliwin n usmenyif','Ifuyla FITS, asenqed d ufran n yitran','Amazray adigan d uɣmis n tuzna','Isurifen imezwura d tɣuri n yidlifen','Tutlayt, teleskop, adeg d API'],steps:[['Asnubeg d tunigin','Ldi isebtar seg wumuɣ; Ctrl+K ad d-yaf ifecka.','home'],['Nadi iswi','Radar yettɛawan deg ufran n yiswi d tegnatin n tmuɣli.','radar'],['Heggi timɣliwin','Fren itri d yifuyla; senqed akk ilɣa n tɣara send asifeḍ.','session'],['Issin tanezribt','Wali azrir n tafat d tmuɣliwin n usmenyif. Rmed PRO i yifecka FITS.','lab'],['Amazray d yiɣewwaṛen','Timɣliwin-iw yesɛa amazray adigan; iɣewwaṛen d ulmad sɛan isebtar-nsen.','observations']]
    }
  };
  const GUIDANCE_TEXT={
    en:{welcome:'Welcome to AstroLab',welcomeDesc:'Start with the tools you need for your first observation. You can reveal advanced controls at any time.',welcomeMeta:'5 short steps · your data stay unchanged',help:'Navigation guide',basicHint:'Basic hides advanced tools until needed. It never changes your observations, calculations or safety checks.',expertHint:'PRO shows advanced tools directly. It does not change calculation methods or the selected scientific mode.',chartMore:'Advanced chart tools',chartLess:'Hide advanced chart tools',chartActive:'Advanced chart settings are active',filtersActive:'Filters active',tourAnchor:'Highlighted control',tourPaused:'Guide paused while another dialog is open',examples:['Find a target','Prepare measurements','Check the light curve'],modeState:'Interface mode',resume:'Continue guide'},
    ru:{welcome:'Добро пожаловать в AstroLab',welcomeDesc:'Начните с инструментов для первого наблюдения. Расширенные настройки можно открыть в любой момент.',welcomeMeta:'5 коротких шагов · данные не изменятся',help:'Обучение навигации',basicHint:'Обычный режим скрывает расширенные инструменты до тех пор, пока они не понадобятся. Измерения, расчёты и проверки качества не меняются.',expertHint:'ПРО сразу показывает расширенные инструменты. Методы расчёта и выбранный научный режим не меняются.',chartMore:'Расширенные инструменты графика',chartLess:'Скрыть расширенные инструменты графика',chartActive:'Расширенные настройки графика действуют',filtersActive:'Фильтры действуют',tourAnchor:'Выделенный элемент',tourPaused:'Обучение приостановлено, пока открыто другое окно',examples:['Найти цель','Подготовить замеры','Проверить кривую блеска'],modeState:'Режим интерфейса',resume:'Продолжить обучение'},
    es:{welcome:'Bienvenido a AstroLab',welcomeDesc:'Empieza con las herramientas de tu primera observación. Puedes mostrar los controles avanzados cuando quieras.',welcomeMeta:'5 pasos breves · tus datos no cambian',help:'Guía de navegación',basicHint:'Básico oculta herramientas avanzadas hasta que las necesites. No cambia observaciones, cálculos ni comprobaciones de seguridad.',expertHint:'PRO muestra las herramientas avanzadas directamente. No cambia métodos ni modo científico.',chartMore:'Herramientas avanzadas de gráficas',chartLess:'Ocultar herramientas avanzadas',chartActive:'Hay ajustes avanzados activos',filtersActive:'Filtros activos',tourAnchor:'Control resaltado',tourPaused:'Guía en pausa mientras hay otro diálogo abierto',examples:['Encontrar un objetivo','Preparar las mediciones','Comprobar la curva de luz'],modeState:'Modo de interfaz',resume:'Continuar guía'},
    de:{welcome:'Willkommen in AstroLab',welcomeDesc:'Beginne mit den Werkzeugen für deine erste Beobachtung. Erweiterte Einstellungen sind jederzeit verfügbar.',welcomeMeta:'5 kurze Schritte · Daten bleiben unverändert',help:'Navigationshilfe',basicHint:'Einfach blendet erweiterte Werkzeuge bei Bedarf ein. Beobachtungen, Berechnungen und Sicherheitsprüfungen bleiben unverändert.',expertHint:'PRO zeigt erweiterte Werkzeuge direkt. Berechnungsmethoden und wissenschaftlicher Modus bleiben unverändert.',chartMore:'Erweiterte Diagrammwerkzeuge',chartLess:'Erweiterte Werkzeuge ausblenden',chartActive:'Erweiterte Diagrammeinstellungen aktiv',filtersActive:'Filter aktiv',tourAnchor:'Markiertes Bedienelement',tourPaused:'Einführung pausiert, solange ein anderer Dialog geöffnet ist',examples:['Ziel finden','Messungen vorbereiten','Lichtkurve prüfen'],modeState:'Oberflächenmodus',resume:'Einführung fortsetzen'},
    fr:{welcome:'Bienvenue dans AstroLab',welcomeDesc:'Commencez par les outils utiles à votre première observation. Affichez les options avancées à tout moment.',welcomeMeta:'5 étapes courtes · données inchangées',help:'Guide de navigation',basicHint:'Le mode simple masque les outils avancés jusqu’à leur utilisation, sans modifier observations, calculs ni contrôles.',expertHint:'PRO affiche directement les outils avancés, sans modifier les méthodes de calcul ni le mode scientifique.',chartMore:'Outils de graphique avancés',chartLess:'Masquer les outils avancés',chartActive:'Paramètres de graphique avancés actifs',filtersActive:'Filtres actifs',tourAnchor:'Commande mise en évidence',tourPaused:'Visite suspendue pendant l’ouverture d’une autre fenêtre',examples:['Trouver une cible','Préparer les mesures','Vérifier la courbe de lumière'],modeState:'Mode de l’interface',resume:'Reprendre la visite'},
    cs:{welcome:'Vítejte v AstroLab',welcomeDesc:'Začněte s nástroji pro první pozorování. Pokročilé volby můžete kdykoli zobrazit.',welcomeMeta:'5 krátkých kroků · data se nezmění',help:'Průvodce navigací',basicHint:'Základní režim skrývá pokročilé nástroje do doby, než je potřebujete. Pozorování, výpočty a kontroly se nemění.',expertHint:'PRO zobrazuje pokročilé nástroje přímo. Výpočetní metody ani vědecký režim se nemění.',chartMore:'Pokročilé nástroje grafu',chartLess:'Skrýt pokročilé nástroje',chartActive:'Pokročilá nastavení grafu jsou aktivní',filtersActive:'Aktivní filtry',tourAnchor:'Zvýrazněný prvek',tourPaused:'Průvodce pozastaven, dokud je otevřen jiný dialog',examples:['Najít cíl','Připravit měření','Zkontrolovat světelnou křivku'],modeState:'Režim rozhraní',resume:'Pokračovat v průvodci'},
    zh:{welcome:'欢迎使用 AstroLab',welcomeDesc:'先使用首次观测需要的工具；随时可以显示高级选项。',welcomeMeta:'5 个简短步骤 · 不更改数据',help:'导航指南',basicHint:'基础模式按需显示高级工具，不改变观测、计算或安全检查。',expertHint:'PRO 直接显示高级工具，不改变计算方法或所选科学模式。',chartMore:'高级图表工具',chartLess:'隐藏高级图表工具',chartActive:'高级图表设置已启用',filtersActive:'筛选器已启用',tourAnchor:'高亮控件',tourPaused:'其他对话框打开时暂停导览',examples:['寻找目标','准备测量','检查光变曲线'],modeState:'界面模式',resume:'继续导览'},
    ber:{welcome:'Ansuf ɣer AstroLab',welcomeDesc:'Bdu s yifecka n tmuɣli tamezwarut. Tzemreḍ ad d-teskneḍ ifecka imeẓla melmi tebɣiḍ.',welcomeMeta:'5 n yisurifen · isefka ur ttbeddilen ara',help:'Amnir n tunigin',basicHint:'Afessas yeffer ifecka imeẓla alamma teḥwaǧeḍ-ten. Timɣliwin, asiḍen d usenqed ur ttbeddilen ara.',expertHint:'PRO yesskan-d ifecka imeẓla. Tarrayin n usiḍen d uskar ussnan ur ttbeddilen ara.',chartMore:'Ifecka imeẓla n udlif',chartLess:'Ffer ifecka imeẓla',chartActive:'Iɣewwaṛen imeẓla ttwasermden',filtersActive:'Imzizdeg ttwasermden',tourAnchor:'Afecku yettwasemden',tourPaused:'Amnir yeḥbes mi yeldi udiwenni-nniḍen',examples:['Nadi iswi','Heggi iktalen','Senqed azrir n tafat'],modeState:'Askar n ugrudem',resume:'Kemmel amnir'}
  };
  const LIVE_TOUR_STEPS={
    "ru": [
        [
            "Выберите модель телескопа",
            "В Радаре сначала нажмите модель вашего Seestar: S30, S30 Plus, S30 Pro, S50 или S50 Pro. От неё зависит оценка выдержки и подходящих целей.",
            "radar"
        ],
        [
            "Отберите видимые звёзды",
            "«Видимые в моём городе» оставляет цели с максимальной высотой не ниже 20°. «Над горизонтом сейчас» оставляет только звёзды с текущей высотой от 15°. Проверьте город в Настройках.",
            "radar"
        ],
        [
            "Найдите координаты звезды",
            "На карточке цели найдите RA и Dec: это небесные координаты звезды. По ним можно выполнить наведение; имя звезды и координаты должны совпадать.",
            "radar"
        ],
        [
            "Оцените выдержку",
            "На карточке цели посмотрите рекомендуемую выдержку в секундах и SNR (отношение сигнала к шуму). Это оценка: перед серией проверьте пробные кадры на пересвет, смаз и слабый сигнал. Затем нажмите «Выбрать».",
            "radar"
        ],
        [
            "Укажите снятую звезду",
            "После съёмки откройте «Новое наблюдение», шаг 1 «Цель». Введите код наблюдателя и имя снятой звезды. Нажмите «Загрузить SIMBAD + VSP», чтобы проверить её по каталогу.",
            "session"
        ],
        [
            "Загрузите исходные файлы",
            "На шаге 2 выберите папку MyWorks/<Звезда>_sub с покадровыми CSV или исходными FITS в режиме ПРО. Следом проверьте качество кадров перед экспортом.",
            "session"
        ],
        [
            "Изучите кривую блеска",
            "На графике можно сравнить свои измерения с AAVSO, выбрать фотометрическую полосу и видимые слои. В полной Лаборатории доступны фазовый график и оценка периода.",
            "lab"
        ],
        [
            "Фотометрия исходных FITS",
            "Откройте ПРО FITS или выберите папку FITS на шаге 2 «Исходные файлы». После расчёта проверьте кадры, положение целевой звезды T, звёзды сравнения C и независимую контрольную K.",
            "fits"
        ],
        [
            "Храните результаты наблюдений",
            "В «Моих наблюдениях» найдите собственные сеансы и локальные конвертации. Отметьте отправку только после фактической загрузки файла в AAVSO. Дополнительные уроки находятся в разделе «Справка и обучение».",
            "observations"
        ]
    ],
    "en": [
        [
            "Choose your telescope",
            "In Target Radar, start by selecting your Seestar model: S30, S30 Plus, S30 Pro, S50 or S50 Pro. This determines the estimated exposure and suitable targets.",
            "radar"
        ],
        [
            "Filter by visibility",
            "Visible in My City keeps targets whose maximum altitude reaches at least 20°. Above Horizon Right Now keeps targets at 15° altitude or higher now. Check your city in Settings.",
            "radar"
        ],
        [
            "Find the target coordinates",
            "Each target card shows RA and Dec, its celestial coordinates. Use them to point the telescope; the target name and position must match.",
            "radar"
        ],
        [
            "Check recommended exposure",
            "Read the estimated exposure in seconds and SNR (signal-to-noise ratio) on the card. Test frames for saturation, blur and weak signal before a series, then select the target.",
            "radar"
        ],
        [
            "Identify the star you observed",
            "After imaging, open New Observation, step 1 (Target). Enter your observer code and the observed star’s name. Load SIMBAD + VSP to verify the target in the catalogue.",
            "session"
        ],
        [
            "Load source files",
            "At step 2 select the MyWorks/<Star>_sub folder with per-frame CSVs, or original FITS in PRO. Review frame quality before export.",
            "session"
        ],
        [
            "Explore the light curve",
            "Compare your measurements with AAVSO, select a photometric band and visible layers. The full laboratory includes phase views and period estimation.",
            "lab"
        ],
        [
            "Work with original FITS",
            "Open PRO FITS or choose a FITS folder in step 2, Source files. After processing check the frames, target position T, comparison stars C and independent check star K.",
            "fits"
        ],
        [
            "Keep your observation records",
            "Find sessions and local conversions in My Observations. Mark a submission only after actually uploading the file to AAVSO. More lessons are in Learning and Guides.",
            "observations"
        ]
    ],
    "es": [
        [
            "Elige tu telescopio",
            "En el Radar de objetivos, selecciona primero tu modelo Seestar: S30, S30 Plus, S30 Pro, S50 o S50 Pro. De él dependen la exposición estimada y los objetivos adecuados.",
            "radar"
        ],
        [
            "Filtra por visibilidad",
            "Visibles en mi ciudad conserva objetivos con una altura máxima de al menos 20°. Sobre el horizonte ahora conserva los que están a 15° o más en este momento. Comprueba tu ciudad en Ajustes.",
            "radar"
        ],
        [
            "Encuentra las coordenadas",
            "La tarjeta muestra RA y Dec: son las coordenadas celestes de la estrella. Úsalas para apuntar el telescopio; el nombre y la posición deben coincidir.",
            "radar"
        ],
        [
            "Consulta la exposición estimada",
            "Lee la exposición en segundos y la relación señal/ruido (SNR) en la tarjeta. Prueba los fotogramas para comprobar saturación, desenfoque y señal débil antes de iniciar la serie; luego elige el objetivo.",
            "radar"
        ],
        [
            "Identifica la estrella observada",
            "Tras la captura, abre Nueva observación, paso 1 (Objetivo). Introduce tu código y el nombre de la estrella observada. Carga SIMBAD + VSP para verificar el objetivo en el catálogo.",
            "session"
        ],
        [
            "Carga los archivos originales",
            "En el paso 2, elige MyWorks/<Estrella>_sub con CSV por fotograma, o FITS originales en PRO. Comprueba después la calidad antes de exportar.",
            "session"
        ],
        [
            "Explora la curva de luz",
            "Compara mediciones con AAVSO y elige una banda fotométrica y las capas visibles. El laboratorio completo incluye fase y estimación del periodo.",
            "lab"
        ],
        [
            "Trabaja con FITS originales",
            "Abre PRO FITS o selecciona una carpeta FITS en el paso 2, Archivos originales. Tras el cálculo, comprueba los fotogramas, la posición de T, las estrellas de comparación C y la estrella de control independiente K.",
            "fits"
        ],
        [
            "Guarda tus observaciones",
            "Consulta sesiones y conversiones locales en Mis observaciones. Marca el envío solo después de cargar realmente el archivo en AAVSO. Hay más lecciones en Guías.",
            "observations"
        ]
    ],
    "de": [
        [
            "Wähle dein Teleskop",
            "Wähle im Zielradar zuerst dein Seestar-Modell: S30, S30 Plus, S30 Pro, S50 oder S50 Pro. Davon hängen die geschätzte Belichtungszeit und geeignete Ziele ab.",
            "radar"
        ],
        [
            "Filtere sichtbare Sterne",
            "In meiner Stadt sichtbar zeigt Ziele mit maximaler Höhe von mindestens 20°. Jetzt über dem Horizont zeigt Ziele mit aktueller Höhe von mindestens 15°. Prüfe deinen Ort in den Einstellungen.",
            "radar"
        ],
        [
            "Finde die Sternkoordinaten",
            "Die Zielkarte zeigt RA und Dec, die Himmelskoordinaten des Sterns. Nutze sie zum Ausrichten; Name und Position müssen übereinstimmen.",
            "radar"
        ],
        [
            "Prüfe die Belichtungszeit",
            "Lies geschätzte Belichtungszeit in Sekunden und SNR (Signal-Rausch-Verhältnis) auf der Karte. Prüfe Testaufnahmen auf Sättigung, Unschärfe und schwaches Signal und wähle dann das Ziel.",
            "radar"
        ],
        [
            "Gib den beobachteten Stern an",
            "Öffne nach der Aufnahme Neue Beobachtung, Schritt 1 (Ziel). Gib Beobachtercode und Sternnamen ein. Lade SIMBAD + VSP zur Überprüfung im Katalog.",
            "session"
        ],
        [
            "Lade die Ausgangsdateien",
            "Wähle in Schritt 2 den Ordner MyWorks/<Stern>_sub mit Einzelbild-CSV oder Original-FITS in PRO. Prüfe die Qualität vor dem Export.",
            "session"
        ],
        [
            "Erkunde die Lichtkurve",
            "Vergleiche Messungen mit AAVSO. Wähle das photometrische Band und sichtbare Ebenen. Das vollständige Labor bietet Phasenansicht und Periodenschätzung.",
            "lab"
        ],
        [
            "Arbeite mit Original-FITS",
            "Öffne PRO FITS oder wähle einen FITS-Ordner in Schritt 2, Quelldateien. Prüfe nach der Berechnung die Bilder, die Position von T, Vergleichssterne C und den unabhängigen Kontrollstern K.",
            "fits"
        ],
        [
            "Bewahre Beobachtungen auf",
            "Meine Beobachtungen enthält Sitzungen und lokale Konvertierungen. Markiere eine Übermittlung erst nach tatsächlichem Hochladen bei AAVSO. Weitere Lektionen stehen unter Anleitungen.",
            "observations"
        ]
    ],
    "fr": [
        [
            "Choisissez votre télescope",
            "Dans le Radar de cibles, sélectionnez d’abord votre modèle Seestar : S30, S30 Plus, S30 Pro, S50 ou S50 Pro. Il détermine l’exposition estimée et les cibles adaptées.",
            "radar"
        ],
        [
            "Filtrez par visibilité",
            "Visibles dans ma ville conserve les cibles dont la hauteur maximale atteint 20° ou plus. Au-dessus de l’horizon maintenant conserve celles à au moins 15° actuellement. Vérifiez la ville dans les paramètres.",
            "radar"
        ],
        [
            "Trouvez les coordonnées",
            "La carte cible indique RA et Dec, les coordonnées célestes de l’étoile. Utilisez-les pour le pointage ; le nom et la position doivent correspondre.",
            "radar"
        ],
        [
            "Consultez l’exposition conseillée",
            "La carte indique l’exposition estimée en secondes et le rapport signal/bruit SNR. Vérifiez saturation, flou et signal faible sur des images d’essai avant la série, puis sélectionnez la cible.",
            "radar"
        ],
        [
            "Identifiez l’étoile observée",
            "Après la prise de vues, ouvrez Nouvelle observation, étape 1 (Cible). Saisissez votre code et le nom de l’étoile. Chargez SIMBAD + VSP pour la vérifier dans le catalogue.",
            "session"
        ],
        [
            "Chargez les fichiers sources",
            "À l’étape 2, sélectionnez MyWorks/<Étoile>_sub contenant les CSV par image, ou les FITS originaux en PRO. Vérifiez la qualité avant l’export.",
            "session"
        ],
        [
            "Explorez la courbe de lumière",
            "Comparez vos mesures avec AAVSO, choisissez la bande photométrique et les couches visibles. Le laboratoire complet permet la vue en phase et l’estimation de période.",
            "lab"
        ],
        [
            "Traitez les FITS originaux",
            "Ouvrez PRO FITS ou choisissez un dossier FITS à l’étape 2, Fichiers sources. Après calcul, vérifiez les images, la position de T, les étoiles de comparaison C et l’étoile de contrôle indépendante K.",
            "fits"
        ],
        [
            "Conservez vos observations",
            "Mes observations contient les sessions et conversions locales. Ne confirmez l’envoi qu’après le téléchargement effectif du fichier vers AAVSO. D’autres leçons sont dans les guides.",
            "observations"
        ]
    ],
    "cs": [
        [
            "Vyberte dalekohled",
            "V Radaru cílů nejdřív zvolte model Seestar: S30, S30 Plus, S30 Pro, S50 nebo S50 Pro. Od něj se odvíjí odhad expozice a vhodné cíle.",
            "radar"
        ],
        [
            "Filtrujte viditelné hvězdy",
            "Viditelné v mém městě ponechá cíle s maximální výškou alespoň 20°. Právě nad horizontem ponechá cíle s aktuální výškou alespoň 15°. Ověřte město v Nastavení.",
            "radar"
        ],
        [
            "Najděte souřadnice",
            "Karta cíle zobrazuje RA a Dec, nebeské souřadnice hvězdy. Použijte je k nasměrování; název a poloha musí souhlasit.",
            "radar"
        ],
        [
            "Zkontrolujte odhad expozice",
            "Na kartě hledejte expozici v sekundách a SNR (poměr signálu k šumu). Před sérií zkontrolujte zkušební snímky na saturaci, rozmazání a slabý signál; poté vyberte cíl.",
            "radar"
        ],
        [
            "Určete pozorovanou hvězdu",
            "Po snímání otevřete Nové pozorování, krok 1 (Cíl). Zadejte kód pozorovatele a název hvězdy. Načtěte SIMBAD + VSP pro ověření v katalogu.",
            "session"
        ],
        [
            "Načtěte zdrojové soubory",
            "V kroku 2 vyberte MyWorks/<Hvězda>_sub s CSV jednotlivých snímků nebo původními FITS v PRO. Před exportem ověřte kvalitu.",
            "session"
        ],
        [
            "Prozkoumejte světelnou křivku",
            "Porovnejte měření s AAVSO, zvolte fotometrické pásmo a viditelné vrstvy. Plná laboratoř obsahuje fázový graf a odhad periody.",
            "lab"
        ],
        [
            "Zpracujte původní FITS",
            "Otevřete PRO FITS nebo vyberte složku FITS v kroku 2, Zdrojové soubory. Po výpočtu zkontrolujte snímky, polohu T, srovnávací hvězdy C a nezávislou kontrolní hvězdu K.",
            "fits"
        ],
        [
            "Uchovávejte záznamy",
            "V Moje pozorování najdete relace a místní převody. Odeslání označte až po skutečném nahrání souboru do AAVSO. Další lekce jsou v Návodech.",
            "observations"
        ]
    ],
    "zh": [
        [
            "选择您的望远镜",
            "在目标雷达中首先选择 Seestar 型号：S30、S30 Plus、S30 Pro、S50 或 S50 Pro。型号决定估算曝光时间和适合的目标。",
            "radar"
        ],
        [
            "按可见性筛选",
            "“在我的城市可见”保留最大高度至少 20° 的目标；“目前在地平线以上”保留当前高度至少 15° 的目标。请在设置中核对城市。",
            "radar"
        ],
        [
            "查找恒星坐标",
            "目标卡片显示 RA（赤经）和 Dec（赤纬），即恒星的天球坐标。用于指向望远镜；名称与位置必须一致。",
            "radar"
        ],
        [
            "检查建议曝光",
            "在目标卡片查看估算曝光秒数和 SNR（信噪比）。开始序列前检查测试图像的过曝、模糊和弱信号，然后选择目标。",
            "radar"
        ],
        [
            "指定已观测恒星",
            "拍摄后打开“新观测”的第 1 步（目标）。输入观测者代码和恒星名称。加载 SIMBAD + VSP 以核对星表身份。",
            "session"
        ],
        [
            "载入原始文件",
            "第 2 步选择含逐帧 CSV 的 MyWorks/<恒星>_sub 文件夹，或在 PRO 中选择原始 FITS。导出前检查图像质量。",
            "session"
        ],
        [
            "研究光变曲线",
            "将自己的测量与 AAVSO 比较，选择测光波段和可见数据层。完整实验室提供相位图和周期估计。",
            "lab"
        ],
        [
            "处理原始 FITS",
            "打开 PRO FITS，或在第 2 步“源文件”选择 FITS 文件夹。计算后检查图像、目标恒星 T 的位置、比较星 C 和独立校验星 K。",
            "fits"
        ],
        [
            "保留观测记录",
            "在“我的观测”中查看会话和本地转换。仅在确实上传文件到 AAVSO 后确认提交。更多课程位于学习与指南。",
            "observations"
        ]
    ],
    "ber": [
        [
            "Fren ateleskup-ik",
            "Deg Radar, fren qbel anaw n Seestar-ik: S30, S30 Plus, S30 Pro, S50 neɣ S50 Pro. Akud n uskan d yiswan iwulmen bedden ɣef anaw-a.",
            "radar"
        ],
        [
            "Fren itran i d-ittbanen",
            "Aferdis «deg temdint-iw» yeskan iswan s teɣzi tafellayt ≥ 20°; «tura» yeskan iswan s teɣzi tura ≥ 15°. Senqed tamdint deg Iɣewwaṛen.",
            "radar"
        ],
        [
            "Af-d RA d Dec",
            "Deg tkarḍa n yiswi, RA d Dec d tasuddest n yitri deg igenni. Semres-iten i wawwet n uteleskup; isem d wadeg ilaq ad mṣadan.",
            "radar"
        ],
        [
            "Senqed akud n uskan",
            "Deg tkarḍa, wali akud n uskan s tasinin d SNR (assagh gar usignal d ṣṣut). Senqed tugniwin n usekyed: saturation, tugna tarniḍt d usignal d uḥezzib, sakin fren iswi.",
            "radar"
        ],
        [
            "Sekcem itri i twalaḍ",
            "Mbaɛd tukksa n tugniwin, ldi «Tamuɣli tamaynut», asurif 1 (Iswi). Sekcem tangalt n umuɣli d yisem n yitri. Sali SIMBAD + VSP i usenqed deg ukatalug.",
            "session"
        ],
        [
            "Sali ifuyla ineḍruyen",
            "Deg usurif 2, fren akaram MyWorks/<Itri>_sub s CSV n yal tugna, neɣ FITS ineḍruyen deg PRO. Senqed taɣara send asifeḍ.",
            "session"
        ],
        [
            "Wali azrir n tafat",
            "Snemhel iktalen-ik d AAVSO; fren taggayt n tfawt d yiswiren i d-ittbanen. Tanezribt tameqqrant tesɛa azrir n phase d usenqed n wakud.",
            "lab"
        ],
        [
            "Xdem s FITS ineḍruyen",
            "Ldi PRO FITS neɣ fren akaram FITS deg usurif 2, Ifuyla n tazwara. Mbaɛd asiḍen, senqed tugniwin, adeg n T, itran n usnemhel C d yitri n usenqed K iman-is.",
            "fits"
        ],
        [
            "Ḥrez timɣliwin",
            "Deg Timɣliwin-iw af-d tiɣimiyin d yifuyla yettwaheggan adigan. Creḍ tuzna kan mi tceggaḍ afaylu ɣer AAVSO. Imniren-nniḍen llan deg Lemmed.",
            "observations"
        ]
    ]
};
  const TOUR_LENGTH=LIVE_TOUR_STEPS.en.length;
  const TOUR_COPY={
    en:{welcomeDesc:'Learn to plan a target, load and verify observations, and use the laboratory and FITS tools.',welcomeMeta:'9 practical steps',tourIntro:'Learn to use the main tools in nine steps.',step:'Step {n} of {total}',proActive:'PRO tools available'},
    ru:{welcomeDesc:'Научитесь выбирать цель, загружать и проверять наблюдения, пользоваться Лабораторией и FITS-инструментами.',welcomeMeta:'9 практических шагов',tourIntro:'Познакомьтесь с основными инструментами за девять шагов.',step:'Шаг {n} из {total}',proActive:'ПРО-инструменты доступны'},
    es:{welcomeDesc:'Aprende a elegir un objetivo, cargar y verificar observaciones y usar el laboratorio y FITS.',welcomeMeta:'9 pasos prácticos',tourIntro:'Conoce las herramientas principales en nueve pasos.',step:'Paso {n} de {total}',proActive:'Herramientas PRO disponibles'},
    de:{welcomeDesc:'Lerne, ein Ziel zu wählen, Beobachtungen zu laden und zu prüfen sowie Labor und FITS zu nutzen.',welcomeMeta:'9 praktische Schritte',tourIntro:'Lerne die Hauptwerkzeuge in neun Schritten kennen.',step:'Schritt {n} von {total}',proActive:'PRO-Werkzeuge verfügbar'},
    fr:{welcomeDesc:'Apprenez à choisir une cible, à charger et vérifier les observations, et à utiliser le laboratoire et FITS.',welcomeMeta:'9 étapes pratiques',tourIntro:'Découvrez les principaux outils en neuf étapes.',step:'Étape {n} sur {total}',proActive:'Outils PRO disponibles'},
    cs:{welcomeDesc:'Naučte se vybrat cíl, načíst a ověřit pozorování a používat laboratoř a FITS.',welcomeMeta:'9 praktických kroků',tourIntro:'Poznejte hlavní nástroje v devíti krocích.',step:'Krok {n} z {total}',proActive:'Nástroje PRO dostupné'},
    zh:{welcomeDesc:'了解如何选择目标、载入与检查观测，并使用实验室和 FITS 工具。',welcomeMeta:'9 个实践步骤',tourIntro:'通过九步了解主要工具。',step:'第 {n} 步，共 {total} 步',proActive:'PRO 工具可用'},
    ber:{welcomeDesc:'Lmed amek ad tferneḍ iswi, ad d-tessaliḍ yerna ad tesneqdeḍ timɣliwin, ad tesmerseḍ tanezribt d FITS.',welcomeMeta:'9 n yisurifen',tourIntro:'Issin ifecka igejdanen s 9 n yisurifen.',step:'Asurif {n} seg {total}',proActive:'Ifecka PRO llan'}
  };
  const ROUTES = ['home','radar','session','lab','fits','observations','learn','settings'];
  const KEY = 'seestar_ux_v2_detail', TOUR_KEY = 'seestar_ux_v3_tour'; const OLD_TOUR_KEY='seestar_ux_v2_tour';
  const links = [ ['support',null],['donate','https://aavso.org/donate-now/'],['vendor','https://www.seestar.com/'],['email','mailto:cosmobehemothych@gmail.com'] ];
  const $ = id => document.getElementById(id);
  function language() { const L = window.AstroLabUX?.lang?.() || document.documentElement.lang || 'en'; return ({cz:'cs',be:'ber'}[L] || L).toLowerCase(); }
  function msg(key) { if(key==='steps')return LIVE_TOUR_STEPS[language()]||LIVE_TOUR_STEPS.en;return (TOUR_COPY[language()]||TOUR_COPY.en)[key] ?? (GUIDANCE_TEXT[language()]||GUIDANCE_TEXT.en)[key] ?? (TEXT[language()] || TEXT.en)[key]; }
  function read(key) { try { return window.safeGetStorage(key, null); } catch (_) { return null; } }
  function write(key, value) { try { window.safeSetStorage(key, value); } catch (_) {} }
  // All users have expanded navigation; the three scientific modes remain separate.
  const existingProfile=()=>Number(read('seestar_donate_launch_count')||0)>1||Boolean(read('seestar_user_obscode')||read('seestar_saved_obscode')||read(OLD_TOUR_KEY));
  const existing=existingProfile();
  const expert=true;
  let provisionalDefault=false;
  function persistInitialMode(){
    if(read(KEY)==='expert')return;
    if(window.__SEESTAR_DISK_STORE__?.seestar_host_counted_this_launch==='1')write(KEY,'expert');
    else {try{localStorage.setItem(KEY,'expert');provisionalDefault=true;}catch(_){}}
  }
  function el(tag,id,cls) { const e=document.createElement(tag); if (id)e.id=id;if(cls)e.className=cls; return e; }
  function button(id, fn) { const b=el('button', id, 'uxg-button'); b.type='button'; if(fn)b.addEventListener('click',fn);return b; }
  function navigate(route, origin) { if (!ROUTES.includes(route))return; window.AstroLabUXShell?.navigate?.(route,{origin,focus:true}); }
  function showExpert(){
    document.documentElement.dataset.astrolabUxExpert='true';
    applyComplexity(true);
    document.dispatchEvent(new CustomEvent('astrolab:expertchange',{bubbles:true,detail:{expert:true}}));
  }
  const top = $('astrolabUxGuidanceTop') || $('uxTopExtensions') || $('appShell');
  const bottom = $('astrolabUxGuidanceBottom') || $('uxMainExtensions') || $('appShell');
  if (!top || !bottom) return;
  const toolbar=el('div','uxgToolbar','uxg-toolbar');
  // Advanced tools are always available; no redundant mode badge/control in the toolbar.
  const find=button('uxgSearch',()=>openSearch());
  const replay=button('uxgTourReplay',()=>{if(tourIndex>=0)focusTour();else startTour();});
  toolbar.append(find,replay);top.append(toolbar);
  const FIRST_RUN_LABEL={en:'Show introduction',ru:'Показать первый запуск',es:'Mostrar introducción',de:'Einführung anzeigen',fr:'Afficher la présentation',cs:'Zobrazit úvod',zh:'查看首次使用介绍',ber:'Sken asenked amezwaru'};
  function moveReplay(){
    const isHome=window.AstroLabUXShell?.currentRoute==='home',slot=isHome&&$('uxHomeHeaderActions');
    if(slot){if(replay.parentElement!==slot){const nextButton=$('uxNewSession');if(nextButton?.parentElement===slot)slot.insertBefore(replay,nextButton);else slot.append(replay);}}
    else if(replay.parentElement!==toolbar)toolbar.append(replay);
    replay.textContent=isHome?(FIRST_RUN_LABEL[language()]||FIRST_RUN_LABEL.en):msg('replay');
    replay.hidden=Boolean(isHome&&$('uxgWelcome')&&!$('uxgWelcome').hidden);
  }
  const footer=el('nav','uxgLinks','uxg-links');
  for(const [key,href] of links) {
    // Supporting the author first opens the established explanatory/QR modal.
    // Its own explicit button is the only action that opens the Boosty site.
    if(key==='support'){
      const b=el('button',`uxgLink-${key}`,'uxg-link');b.type='button';
      b.setAttribute('aria-haspopup','dialog');b.setAttribute('aria-controls','donateModal');
      b.addEventListener('click',()=>window.openDonateModal?.());footer.append(b);continue;
    }
    const a=el('a',`uxgLink-${key}`,'uxg-link');a.href=href;
    if(!href.startsWith('mailto:')){a.target='_blank';a.rel='noopener noreferrer';}footer.append(a);
  }
  bottom.append(footer);
  // Same explicit support flow on the first-run screen: the Boosty site is
  // opened only by the existing donation dialog's own explicit link.
  const splashPartners=$('splashModal')?.querySelector('.splash-hero-overlay .partner-logos');
  const splashSupport=splashPartners?el('button','uxgLink-supportSplash','logo-pill author-pill'):null;
  const splashSupportLabel=splashSupport?el('span'):null;
  if(splashSupport){
    splashSupport.type='button';
    splashSupport.setAttribute('aria-haspopup','dialog');splashSupport.setAttribute('aria-controls','donateModal');
    splashSupport.addEventListener('click',()=>window.openDonateModal?.());
    splashSupport.append(splashSupportLabel);splashPartners.append(splashSupport);
  }
  const update=el('section','uxgUpdates','uxg-updates');
  const uTitle=el('strong','uxgUpdateTitle'),uStatus=el('span','uxgUpdateStatus');uStatus.setAttribute('role','status');uStatus.setAttribute('aria-live','polite');
  const check=button('uxgCheckUpdate',()=>window.checkGithubReleaseOnceOnStartup?.(true));
  const updateLink=el('a','uxgRelease','uxg-link');updateLink.target='_blank';updateLink.rel='noopener noreferrer';updateLink.hidden=true;
  const uManual=el('small','uxgUpdateManual');const bannerMount=el('div','astrolabUxUpdateBanner');
  update.append(uTitle,uStatus,check,updateLink,uManual);bottom.append(update);($('uxHomeUpdateSlot')||update).append(bannerMount);
  function renderUpdate() {
    const state=window.AstroLabUpdateStatus || {};
    const status=state.phase || 'unchecked';
    const local=String(state.localVersion || ''); const latest=String(state.latestVersion || '');
    uStatus.textContent=msg(['checking','current','available','offline'].includes(status)?status:'unchecked').replace('{local}',local).replace('{latest}',latest);
    check.disabled=status==='checking' || typeof window.checkGithubReleaseOnceOnStartup!=='function';
    updateLink.hidden=status!=='available';
    // Never use arbitrary URLs from external responses.
    if(status==='available')updateLink.href=state.releaseUrl || 'https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/latest';else updateLink.removeAttribute('href');
    uTitle.textContent=msg('update');check.textContent=msg('check');updateLink.textContent=msg('release');uManual.textContent=msg('manual');
  }
  document.addEventListener('astrolab:updatechange',renderUpdate);
  // Welcome is in-flow and optional; no second blocking splash. The tour points at actual controls.
  const welcome=el('section','uxgWelcome','uxg-welcome');welcome.hidden=true;welcome.setAttribute('aria-labelledby','uxgWelcomeTitle');
  const welcomeTitle=el('h2','uxgWelcomeTitle'),welcomeDesc=el('p','uxgWelcomeDesc'),welcomeMeta=el('span','uxgWelcomeMeta','uxg-step');
  const welcomeExamples=el('ol','uxgWelcomeExamples','uxg-welcome-steps');
  const welcomeActions=el('div','uxgWelcomeActions','uxg-controls');
  const start=button('uxgTourStart',()=>startTour());start.classList.add('uxg-primary');
  const skip=button('uxgTourSkip',()=>endTour());skip.classList.add('uxg-quiet');
  welcomeActions.append(start,skip);welcome.append(welcomeMeta,welcomeTitle,welcomeDesc,welcomeExamples,welcomeActions);
  ($('uxOnboardingMount')||$('uxRoute-home')||top).prepend(welcome);
  const tour=el('section','uxgTour','uxg-tour');tour.hidden=true;tour.setAttribute('role','dialog');tour.setAttribute('aria-labelledby','uxgTourTitle');tour.setAttribute('aria-describedby','uxgTourText');
  const tourTitle=el('h2','uxgTourTitle'),tourText=el('p','uxgTourText'),tourStep=el('span','uxgTourStep','uxg-step');tourTitle.tabIndex=-1;
  const tourProgress=el('div','uxgTourProgress','uxg-progress');tourProgress.setAttribute('role','progressbar');tourProgress.setAttribute('aria-valuemin','0');tourProgress.setAttribute('aria-valuemax',String(TOUR_LENGTH));
  const anchorText=el('small','uxgTourAnchorText','uxg-anchor-text');
  const tourGo=button('uxgTourGo',()=>{if(tourIndex>=0){if(msg('steps')[tourIndex][2]==='fits')navigate('fits','tour-open');else goToTourStep(tourIndex,false);}});
  const prev=button('uxgTourBack',()=>{if(tourIndex>0)goToTourStep(tourIndex-1);});
  const next=button('uxgTourNext',()=>{if(tourIndex===TOUR_LENGTH-1)endTour();else goToTourStep(tourIndex+1);});next.classList.add('uxg-primary');
  const tourControls=el('div','uxgTourControls','uxg-controls');tourControls.append(tourGo,prev,next);tour.append(tourStep,tourProgress,tourTitle,tourText,anchorText,tourControls);document.body.append(tour);
  const ANCHORS=[
    ['#v6ScopeSelectorBox','#headerScopeSelect','#uxNav-radar'],
    ['.v6-vis-checkboxes-row','#v6ChkVisCity','#uxNav-radar'],
    ['#v6RadarListContainer .v6-target-coords-bar','#v6RadarSearch','#uxNav-radar'],
    ['#v6RadarListContainer .exp-highlight-pill','#v6RadarSearch','#uxNav-radar'],
    ['#starid','#btnFetchAll','#uxStep-0','#uxNav-session'],
    ['#btnSelectPerFrameFolder','#btnProSelectFitsFolder','#uxStep-1','#uxNav-session'],
    ['#uxLabExpand','#starImageBox','#uxNav-lab'],
    ['#btnProSelectFitsFolder','#proCatalogStarsMini','#uxSessionChooseFitsFolder','#uxNav-fits'],
    ['#btnObsTabConversions','#uxNav-observations','#btnOpenObsTracker']
  ];
  let tourIndex=-1,tourAnchor=null,tourOpener=null,tourFrame=0,autoTourSuppressed=false;
  function isVisible(e){return !!(e&&e.isConnected&&e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden'&&!e.closest('[hidden]'));}
  function realAnchor(){for(const selector of ANCHORS[tourIndex]||[]){const node=Array.from(document.querySelectorAll(selector)).find(isVisible);if(node)return node;}return null;}
  function clearAnchor(){if(tourAnchor){delete tourAnchor.dataset.uxgTourAnchor;tourAnchor=null;}}
  function focusTour(){if(!tour.hidden)tourTitle.focus({preventScroll:true});}
  function positionTour(scroll=false){
    if(tourIndex<0||tour.hidden)return;
    const modalOpen=Array.from(document.querySelectorAll('.ios-modal-backdrop.open,[role="alertdialog"][aria-modal="true"],dialog[open]')).some(e=>e!==tour&&!e.classList.contains('ux-inline-dialog')&&isVisible(e));
    // Never sit above a legitimate scientific warning, native-like modal, or command palette.
    tour.dataset.paused=String(modalOpen);if(modalOpen){clearAnchor();return;}
    const anchor=realAnchor();if(anchor!==tourAnchor){clearAnchor();tourAnchor=anchor;if(anchor)anchor.dataset.uxgTourAnchor='true';}
    if(scroll&&anchor)anchor.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'});
    anchorText.textContent=anchor?`${msg('tourAnchor')}: ${anchor.getAttribute('aria-label')||anchor.textContent?.trim().slice(0,100)||anchor.getAttribute('placeholder')||msg('routes')[ROUTES.indexOf(msg('steps')[tourIndex][2])]}`:'';
    const r=anchor?.getBoundingClientRect();const margin=14,gap=12,w=Math.min(410,innerWidth-margin*2),h=tour.getBoundingClientRect().height||220;
    let x=margin,y=margin;
    if(r){
      if(innerWidth-r.right>w+gap+margin){x=r.right+gap;y=r.top;}
      else if(r.left>w+gap+margin){x=r.left-w-gap;y=r.top;}
      else if(innerHeight-r.bottom>h+gap+margin){x=r.left;y=r.bottom+gap;}
      else if(r.top>h+gap+margin){x=r.left;y=r.top-h-gap;}
      else{x=Math.max(margin,innerWidth-w-margin);y=innerHeight-h-margin;}
    }else{x=innerWidth-w-margin;y=innerHeight-h-margin;}
    tour.style.left=`${Math.max(margin,Math.min(x,innerWidth-w-margin))}px`;
    tour.style.top=`${Math.max(margin,Math.min(y,innerHeight-h-margin))}px`;
  }
  function scheduleTourPosition(scroll=false){cancelAnimationFrame(tourFrame);tourFrame=requestAnimationFrame(()=>positionTour(scroll));}
  function renderWelcome(){welcomeTitle.textContent=msg('welcome');welcomeDesc.textContent=msg('welcomeDesc');welcomeMeta.textContent=msg('welcomeMeta');start.textContent=msg('start');welcomeExamples.replaceChildren();for(const t of msg('examples')){const li=el('li');li.textContent=t;welcomeExamples.append(li);}if(!welcome.hidden)skip.textContent=msg('skip');}
  function renderTour(){
    if(tourIndex<0){tour.hidden=true;clearAnchor();return;}
    const [title,body]=msg('steps')[tourIndex];tour.hidden=false;tourTitle.textContent=title;tourText.textContent=body;tourStep.textContent=msg('step').replace('{n}',tourIndex+1).replace('{total}',TOUR_LENGTH);
    tourProgress.setAttribute('aria-label',tourStep.textContent);tourProgress.setAttribute('aria-valuenow',String(tourIndex+1));tourProgress.style.setProperty('--uxg-progress',`${(tourIndex+1)*100/TOUR_LENGTH}%`);
    prev.disabled=tourIndex===0;prev.textContent=msg('back');next.textContent=msg(tourIndex===TOUR_LENGTH-1?'finish':'next');skip.textContent=msg('skip');tourGo.textContent=msg('go');tourGo.hidden=window.AstroLabUXShell?.currentRoute===msg('steps')[tourIndex][2];scheduleTourPosition();
  }
  function goToTourStep(index,focus=true){tourIndex=index;clearAnchor();navigate(msg('steps')[index][2],'tour');if(index===4||index===5)window.AstroLabUXSession?.selectStep(index===4?0:1,{focus:false});renderTour();requestAnimationFrame(()=>{positionTour(true);if(focus)focusTour();});}
  function startTour(){if(tourIndex>=0){focusTour();return;}tourOpener=document.activeElement;welcome.hidden=true;tourControls.append(skip);goToTourStep(0);}
  function endTour(){tourIndex=-1;autoTourSuppressed=true;write(TOUR_KEY,'done');write(OLD_TOUR_KEY,'done');welcome.hidden=true;tour.hidden=true;clearAnchor();cancelAnimationFrame(tourFrame);moveReplay();if(isVisible(tourOpener)&&tourOpener!==start)tourOpener.focus();else replay.focus();tourOpener=null;}
  function maybeWelcome(){if(autoTourSuppressed||tourIndex>=0||existing||read(TOUR_KEY)==='done'||read(OLD_TOUR_KEY)==='done')return;welcome.hidden=false;welcomeActions.append(skip);renderWelcome();}
  // New profiles only; original splash still controls language and initial launch.
  maybeWelcome();
  window.addEventListener('resize',()=>scheduleTourPosition());document.addEventListener('scroll',()=>scheduleTourPosition(),true);
  window.addEventListener('astrolab:routechange',()=>{moveReplay();if(tourIndex>=0)renderTour();scheduleTourPosition();});
  const visibilityObserver=new MutationObserver(records=>{if(tourIndex<0)return;if(records.some(r=>r.type==='attributes'||(r.type==='childList'&&r.target.closest?.('#v6RadarListContainer'))))scheduleTourPosition();});
  visibilityObserver.observe(document.body,{subtree:true,childList:true,attributes:true,attributeFilter:['class','hidden','open']});
  tour.addEventListener('keydown',e=>{if(e.key==='ArrowRight'&&e.target===tourTitle){e.preventDefault();next.click();}if(e.key==='ArrowLeft'&&e.target===tourTitle&&!prev.disabled){e.preventDefault();prev.click();}});
  const dialog=el('dialog','uxgSearchDialog','uxg-dialog');dialog.setAttribute('aria-labelledby','uxgSearchHeading');
  const searchHeading=el('h2','uxgSearchHeading');
  const searchClose=button('uxgSearchClose',()=>closeSearch());
  const searchInput=el('input','uxgSearchInput');searchInput.type='search';searchInput.autocomplete='off';
  const results=el('div','uxgSearchResults','uxg-results');results.setAttribute('role','group');
  dialog.append(searchHeading,searchInput,results,searchClose);document.body.append(dialog);
  let trigger=null;
  function fold(v){return String(v||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLocaleLowerCase();}
  function renderSearch() {
    searchHeading.textContent=msg('search');searchInput.placeholder=msg('searchHint');searchInput.setAttribute('aria-label',msg('search'));searchClose.textContent=msg('close');
    results.replaceChildren();let matches=0;
    const terms=fold(searchInput.value).split(/\s+/).filter(Boolean);
    ROUTES.forEach((route,i)=>{
      const name=msg('routes')[i], description=msg('tools')[i-1]||msg('tourIntro');
      const searchable=fold(`${route} ${name} ${description} ${TEXT.en.routes[i]} ${TEXT.en.tools[i-1]||''}`);
      if(!terms.every(q=>searchable.includes(q)))return;
      matches++;
      const b=button(`uxgSearch-${route}`,()=>{closeSearch(false);navigate(route,'search');});
      const title=el('strong');title.textContent=name;const desc=el('small');desc.textContent=description;b.append(title,desc);results.append(b);
    });
    if(!matches){const s=el('p');s.textContent=msg('noMatch');results.append(s);}
  }
  function openSearch(){ if(dialog.open)return;const openExisting=Array.from(document.querySelectorAll('[aria-modal="true"], dialog[open]')).some(e=>e!==dialog&&e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden'&&(!e.classList.contains('ios-modal-backdrop')||e.classList.contains('open'))&&!e.classList.contains('closing'));if(openExisting)return;trigger=document.activeElement;searchInput.value='';renderSearch();dialog.showModal();searchInput.focus(); }
  function closeSearch(restore=true){if(dialog.open)dialog.close();if(restore&&trigger?.isConnected)trigger.focus();trigger=null;}
  searchInput.addEventListener('input',renderSearch);
  searchInput.addEventListener('keydown',e=>{if(e.key==='ArrowDown'){e.preventDefault();results.querySelector('button')?.focus();}if(e.key==='Enter'){const items=results.querySelectorAll('button');if(items.length===1){e.preventDefault();items[0].click();}}});
  results.addEventListener('keydown',e=>{if(!['ArrowDown','ArrowUp'].includes(e.key))return;const buttons=Array.from(results.querySelectorAll('button'));const i=buttons.indexOf(document.activeElement);if(i<0)return;e.preventDefault();if(e.key==='ArrowUp'&&i===0)searchInput.focus();else buttons[Math.min(buttons.length-1,Math.max(0,i+(e.key==='ArrowUp'?-1:1)))]?.focus();});
  dialog.addEventListener('cancel',e=>{e.preventDefault();closeSearch();});
  document.addEventListener('keydown',e=>{if(dialog.open&&e.key==='Escape'){e.preventDefault();e.stopImmediatePropagation();closeSearch();return;}if(e.key==='Escape'&&tourIndex>=0&&tour.dataset.paused!=='true'){e.preventDefault();e.stopImmediatePropagation();endTour();return;}if((e.ctrlKey||e.metaKey)&&!e.altKey&&e.key.toLowerCase()==='k'){e.preventDefault();openSearch();}},true);
  const externalAdvanced=[];
  const chartToolbar=$('fullPageSciToolbar');
  const chartNodes=['fpXAxisUnitSelect','fpBinningSelect','chkFpSigmaClip'].map(id=>$(id)?.closest('label')).concat(['btnFpTogglePhaseMode','btnFpDoublePeriod','btnRunLightCurveAnalysis'].map($)).filter(Boolean);
  const chartDisclosure=button('uxgChartAdvanced');chartDisclosure.hidden=true;chartDisclosure.classList.add('uxg-disclose');
  if(chartToolbar)chartToolbar.append(chartDisclosure);
  for(const [index,node] of chartNodes.entries())if(!node.id)node.id=`uxgChartOption${index}`;
  chartDisclosure.setAttribute('aria-controls',chartNodes.map(x=>x.id).join(' '));
  function chartSettingsActive(){return String($('fpXAxisUnitSelect')?.value||'auto')!=='auto'||String($('fpBinningSelect')?.value||'0')!=='0'||Boolean($('chkFpSigmaClip')?.checked)||Boolean(window._fpPhaseModeActive)||window._fpPeriodMultiplier===2;}
  const radarDetails=$('v6CollapsibleTypes');
  const radarSummary=radarDetails?.querySelector('summary');const filterBadge=el('span','uxgRadarAdvancedActive','uxg-filter-active');filterBadge.hidden=true;if(radarSummary)radarSummary.append(filterBadge);
  function radarFiltersActive(){return Boolean($('v6FilterRaInput')?.value.trim()||$('v6FilterDecInput')?.value.trim()||document.querySelector('#v6RadarFilters .v6-filter-chip.active:not([data-radar-filter="all"])'));}
  function applyComplexity(modeChanged=false){
    const chartActive=chartSettingsActive(),expanded=true;
    chartDisclosure.hidden=true;
    chartDisclosure.setAttribute('aria-expanded',String(expanded));chartDisclosure.textContent=msg(chartActive?'chartActive':expanded?'chartLess':'chartMore');
    for(const n of chartNodes){if(expanded)delete n.dataset.uxgCollapsed;else n.dataset.uxgCollapsed='true';}
    const radarActive=radarFiltersActive();filterBadge.hidden=!radarActive;filterBadge.textContent=msg('filtersActive');
    if(radarDetails&&modeChanged)radarDetails.open=true;
    for(const g of externalAdvanced){const active=typeof g.active==='function'&&g.active();if(g.details&&active&&!g.details.open)g.details.open=true;}
  }
  // Other route modules may register existing, safe disclosure details by ID; never arbitrary controls.
  function registerAdvancedDetails(id,active){const details=$(id);if(!details||details.tagName!=='DETAILS'||externalAdvanced.some(g=>g.details===details))return false;const g={details,active,revealed:false};externalAdvanced.push(g);details.addEventListener('toggle',()=>{if(!expert)g.revealed=details.open;});applyComplexity(true);return true;}
  document.addEventListener('change',e=>{if(e.target?.closest('#fullPageSciToolbar,#v6CollapsibleTypes'))requestAnimationFrame(()=>applyComplexity());});
  document.addEventListener('input',e=>{if(e.target?.closest('#v6CollapsibleTypes'))requestAnimationFrame(()=>applyComplexity());});
  document.addEventListener('click',e=>{if(e.target?.closest('#fullPageSciToolbar,#v6RadarFilters'))requestAnimationFrame(()=>applyComplexity());},true);
  function renderLanguage(){const previousBanner=$('githubUpdateBanner');if(previousBanner?.dataset.updateVersion && window.AstroLabUpdateStatus?.phase==='available')window.showGithubUpdateBanner?.(previousBanner.dataset.updateVersion,window.AstroLabUpdateStatus.releaseUrl);find.textContent=`${msg('search')} · Ctrl+K`;moveReplay();replay.title=msg('replay');for(const [key] of links)$(`uxgLink-${key}`).textContent=msg(key)+(['email','support'].includes(key)?'':' ↗');if(splashSupportLabel)splashSupportLabel.textContent=`♥ ${msg('support')} · Boosty`;renderUpdate();renderWelcome();renderTour();applyComplexity();if(dialog.open)renderSearch();}
  document.addEventListener('change',e=>{if(['langSelect','splashLangSelect'].includes(e.target?.id))setTimeout(renderLanguage,0);});
  new MutationObserver(renderLanguage).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
  persistInitialMode();showExpert();renderLanguage();
  // Ignore any legacy Basic preference; persist the migrated value only after native restoration.
  function restoreGuidance(){
    if(provisionalDefault||read(KEY)!=='expert'){provisionalDefault=false;write(KEY,'expert');}
    showExpert();
    if(existingProfile()||read(TOUR_KEY)==='done'||read(OLD_TOUR_KEY)==='done'){welcome.hidden=true;if(tourIndex>=0&&!tourOpener){tourIndex=-1;renderTour();}}
    renderLanguage();
  }
  window.addEventListener('astrolab:store-restored',restoreGuidance);
  window.AstroLabUXGuidance=Object.freeze({get expert(){return expert;},get tourStep(){return tourIndex;},get languages(){return Object.keys(TEXT);},get modeState(){return {expert,chartAdvancedActive:chartSettingsActive(),chartAdvancedVisible:chartNodes.some(n=>n.dataset.uxgCollapsed!=='true'),radarAdvancedExpanded:!!radarDetails?.open};},registerAdvancedDetails,openSearch,startTour});
})();
