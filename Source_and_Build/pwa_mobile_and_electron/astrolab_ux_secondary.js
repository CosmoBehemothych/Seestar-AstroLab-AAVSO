/* AstroLab secondary pages: present existing controls as task-oriented pages.
 * No catalogue requests, measurements, validation or persistence are added here.
 * All reparented nodes remain the originals, with their original event listeners.
 */
(function installAstrolabSecondaryPages(){
  'use strict';
  const shell=window.AstroLabUXShell, app=document.getElementById('appShell');
  if(!shell || !app || window.AstroLabUXSecondary) return;
  const $=id=>document.getElementById(id);
  const words={
    en:['Search and filters','Observing conditions','Available targets','Light curve comparison','Your measurements','Catalogue comparison','Open storage folder','Register old file','Course library','Course outline','Profile and appearance','Site and sky','AAVSO access','Diagnostics and data','Appearance','Observer','Network and security','Diagnostic log','Site profiles','Notifications','Select a settings category','Open course','Current observing site','Choose the telescope and sky conditions for planning.','The chart compares the available sources. Open the laboratory to adjust phase, band, and analysis.','Original measurements and catalogue values remain separate.','Changes are applied through the existing controls; no extra Save button is needed.'],
    ru:['Поиск и фильтры','Условия наблюдений','Подходящие цели','Сравнение кривых блеска','Ваши измерения','Сверка с каталогом','Папка хранения','Добавить старый файл','Библиотека курсов','Содержание курса','Профиль и вид','Площадка и небо','Доступ к AAVSO','Диагностика и данные','Оформление','Наблюдатель','Сеть и безопасность','Журнал диагностики','Профили площадок','Уведомления','Выберите раздел настроек','Открыть курс','Текущая площадка','Выберите телескоп и условия неба для планирования.','На графике сравниваются доступные источники. В Лаборатории можно настроить фазу, полосу и анализ.','Исходные измерения и значения каталога остаются раздельными.','Изменения применяются существующими элементами управления. Дополнительная кнопка сохранения не нужна.'],
    es:['Búsqueda y filtros','Condiciones de observación','Objetivos disponibles','Comparación de curvas de luz','Tus mediciones','Comparación con el catálogo','Abrir carpeta de datos','Registrar archivo antiguo','Biblioteca de cursos','Contenido del curso','Perfil y apariencia','Lugar y cielo','Acceso AAVSO','Diagnóstico y datos','Apariencia','Observador','Red y seguridad','Registro de diagnóstico','Perfiles de lugares','Notificaciones','Elige una categoría de ajustes','Abrir curso','Lugar de observación actual','Selecciona el telescopio y las condiciones del cielo para planificar.','El gráfico compara las fuentes disponibles. En el laboratorio puedes ajustar fase, filtro y análisis.','Las mediciones originales y los valores del catálogo siguen separados.','Los cambios se aplican mediante los controles existentes; no hay un botón de guardado adicional.'],
    de:['Suche und Filter','Beobachtungsbedingungen','Verfügbare Ziele','Lichtkurvenvergleich','Deine Messungen','Katalogvergleich','Datenordner öffnen','Alte Datei registrieren','Kursbibliothek','Kursinhalt','Profil und Darstellung','Standort und Himmel','AAVSO-Zugang','Diagnose und Daten','Darstellung','Beobachter','Netzwerk und Sicherheit','Diagnoseprotokoll','Standortprofile','Benachrichtigungen','Einstellungskategorie wählen','Kurs öffnen','Aktueller Beobachtungsort','Wähle Teleskop und Himmelsbedingungen für die Planung.','Das Diagramm vergleicht verfügbare Quellen. Phase, Band und Analyse im Labor einstellen.','Originalmessungen und Katalogwerte bleiben getrennt.','Änderungen werden über die vorhandenen Steuerelemente angewendet; keine zusätzliche Speichertaste nötig.'],
    fr:['Recherche et filtres','Conditions d’observation','Cibles disponibles','Comparaison des courbes de lumière','Vos mesures','Comparaison au catalogue','Ouvrir le dossier de données','Enregistrer un ancien fichier','Bibliothèque des cours','Contenu du cours','Profil et apparence','Site et ciel','Accès AAVSO','Diagnostic et données','Apparence','Observateur','Réseau et sécurité','Journal de diagnostic','Profils de sites','Notifications','Choisir une catégorie de paramètres','Ouvrir le cours','Site d’observation actuel','Choisissez le télescope et les conditions du ciel pour planifier.','Le graphique compare les sources disponibles. Le laboratoire permet de régler phase, bande et analyse.','Les mesures originales et les valeurs du catalogue restent distinctes.','Les modifications sont appliquées avec les contrôles existants, sans bouton Enregistrer supplémentaire.'],
    zh:['搜索和筛选','观测条件','可选目标','光变曲线对比','您的测量值','星表对比','打开存储目录','登记旧文件','课程库','课程目录','个人资料和外观','观测地和天空','AAVSO 访问','诊断和数据','外观','观测者','网络和安全','诊断日志','观测地配置','通知','选择设置类别','打开课程','当前观测地','选择望远镜和天空条件以制定观测计划。','图表比较可用的数据来源。在实验室中调整相位、波段和分析。','原始测量值与星表数据保持分开。','通过现有控件应用更改，无需额外的保存按钮。'],
    cs:['Hledání a filtry','Podmínky pozorování','Dostupné cíle','Porovnání světelných křivek','Vaše měření','Porovnání s katalogem','Otevřít složku úložiště','Zaregistrovat starší soubor','Knihovna kurzů','Obsah kurzu','Profil a vzhled','Stanoviště a obloha','Přístup AAVSO','Diagnostika a data','Vzhled','Pozorovatel','Síť a zabezpečení','Diagnostický záznam','Profily stanovišť','Oznámení','Vyberte kategorii nastavení','Otevřít kurz','Aktuální stanoviště','Vyberte teleskop a podmínky oblohy pro plánování.','Graf porovnává dostupné zdroje. V laboratoři lze nastavit fázi, pásmo a analýzu.','Původní měření a katalogové hodnoty zůstávají oddělené.','Změny se provedou stávajícími ovládacími prvky, další tlačítko Uložit není potřeba.'],
    ber:['Anadi d yimsizdig','Tignatin n usenqed','Iswi i yellan','Asnemhel n yizirigen n tafat','Tisekta-k','Asnemhel aked ukatalog','Ldi akaram n yisefka','Sekles afaylu aqbur','Tamkerḍit n temsirin','Agbur n temsirt','Amaḍan d tmuɣli','Amḍiq d igenni','Anekcum AAVSO','Asenqed d yisefka','Tamuɣli','Amasaḍ','Aẓeṭṭa d uḥraz','Aɣmis n usenqed','Iprofaylen n yimḍiqen','Ilɣa','Fren taggayt n yiɣewwaṛen','Ldi tamsirt','Amḍiq n usenqed amiran','Fren ateleskup d tegnatin n yigenni i uɣawas.','Udlif yesnemhel iɣbula i yellan. Deg usnirem seɣwer tafella, taɣult d tesleḍt.','Tisekta tineṣliyin d wazalen n ukatalog qqimen ferqen.','Isnifal ttwagen s yiɣewwaṛen i yellan; ulac taqeffalt n usekles-nniḍen.']
  };
  function lang(){const k=String(document.documentElement.lang||$('langSelect')?.value||'en').toLowerCase().split('-')[0];return k==='ber'||k==='zgh'||k==='tzm'?'ber':words[k]?k:'en';}
  const text=i=>words[lang()][i]||words.en[i];
  function e(tag,id,cls,parent){const n=document.createElement(tag);if(id)n.id=id;if(cls)n.className=cls;if(parent)parent.append(n);return n;}
  function label(n,i){n.dataset.uxsText=String(i);n.textContent=text(i);return n;}
  const paths={search:'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14Zm5 12 4 4',sky:'M12 3v3M5.6 5.6l2 2M3 12h3m12 0h3m-3.6-6.4-2 2M12 18v3M5.6 18.4l2-2m10.8 2-2-2M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8Z',target:'M12 3a9 9 0 1 0 9 9M12 7a5 5 0 1 0 5 5M12 12l8-8M17 4h3v3',chart:'M3 3v18h18M6 15l4-5 4 3 6-7',folder:'M3 6h7l2 2h9v12H3z',upload:'M12 17V4m-5 5 5-5 5 5M4 16v5h16v-5',book:'M12 5c-3-3-7-2-9-1v15c3-1 6-1 9 1 3-2 6-2 9-1V4c-3-1-6-2-9 1v15',profile:'M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM4 21c0-5 3-7 8-7s8 2 8 7',site:'M12 21S5 14 5 10a7 7 0 1 1 14 0c0 4-7 11-7 11Zm0-8a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z',key:'M14 13a5 5 0 1 0-5-5l-6 6v4h4v-3h3v-2Z',settings:'M4 7h16M4 17h16M8 4v6M16 14v6',arrow:'M6 12h12m-5-5 5 5-5 5',shield:'M12 3 4 6v6c0 5 8 9 8 9s8-4 8-9V6l-8-3Zm-4 9 3 3 5-6'};
  function icon(name){const n=document.createElementNS('http://www.w3.org/2000/svg','svg');n.setAttribute('viewBox','0 0 24 24');n.setAttribute('aria-hidden','true');n.setAttribute('class','uxs-icon');const p=document.createElementNS(n.namespaceURI,'path');p.setAttribute('d',paths[name]||paths.target);n.append(p);return n;}
  function heading(parent,key,ico){const row=e('div',null,'uxs-section-head',parent);row.append(icon(ico));label(e('h2',null,null,row),key);return row;}
  function card(parent,id,key,ico){const n=e('section',id,'uxs-card',parent);heading(n,key,ico);return n;}
  function action(parent,id,key,ico,original,cls='quiet'){const b=e('button',id,'ux-btn ux-'+cls+' uxs-action',parent);b.type='button';b.append(icon(ico),label(e('span'),key));b.addEventListener('click',()=>{const control=$(original);if(control&&!control.disabled)control.click();});return b;}
  function move(n,parent){if(n && parent && n.parentNode!==parent)parent.append(n);}
  const restorePoints=new Map();
  function reversible(n,parent){if(!n||!parent)return;if(!restorePoints.has(n)){const m=document.createComment('AstroLab secondary: original position '+(n.id||n.className||n.tagName));n.parentNode.insertBefore(m,n);restorePoints.set(n,m);}move(n,parent);}
  function restore(n){const p=restorePoints.get(n);if(p&&p.parentNode){p.after(n);p.remove();restorePoints.delete(n);}}
  function restoreAll(nodes){for(const n of nodes)restore(n);nodes.clear();}

  // Radar: a search/filter workspace and parallel observing-conditions panel.
  // No filtering, visibility, S/N or exposure computations are duplicated.
  const radar=$('v6RadarBody');
  if(radar){
    const search=$('v6RadarSearch'), scope=$('v6ScopeSelectorBox'), luck=$('v6UniverseLuckWrap'),types=$('v6CollapsibleTypes'),list=$('v6RadarListContainer'), count=$('v6RadarCountText');
    const rowHemi=$('v6HemiOnlySelect')?.closest('.v6-radar-toolbar-row'),rowVis=$('v6ChkVisCity')?.closest('.v6-radar-toolbar-row'),rowList=count?.closest('.v6-radar-toolbar-row');
    radar.classList.add('uxs-radar-layout');
    const top=e('div','uxsRadarTools','uxs-radar-tools',radar),filters=card(top,'uxsRadarFilters',0,'search'),conditions=card(top,'uxsRadarConditions',1,'sky');
    move(search,filters);move(rowHemi,filters);move(rowVis,filters);move(types,filters);
    move(scope,conditions);label(e('p',null,'uxs-description',conditions),23);move($('v6ObservabilityBox'),conditions);move(luck,conditions);
    const results=card(top,'uxsRadarResults',2,'target');move(rowList,results);move(list,results);move(conditions,radar);
  }
  // Lab: show the primary combined graph first instead of nesting it under
  // the source-file comparison. A reversible move keeps all converter layouts intact.
  const labPanel=$('uxRoute-lab'),right=app.querySelector('.layout>.right-col'),combined=$('starImageBox');
  const labNodes=new Set();let labCard=null;
  if(labPanel && right && combined){
    const bar=$('uxLabActions');if(bar){bar.classList.add('uxs-lab-intro');const hint=bar.querySelector('p');if(hint){hint.removeAttribute('data-ux-word');label(hint,24);}for(const id of ['uxLabExpand','uxLabBack']){$(id)?.classList.add('uxs-action');}}
    labCard=card(null,'uxsCombinedCurve','3','chart');labCard.classList.add('uxs-combined-card');
  }
  function mountLab(){
    if(!labCard || !combined || !right)return;
    if(!labCard.isConnected)right.prepend(labCard);
    reversible(combined,labCard);labNodes.add(combined);
    $('lightCurveCard')?.classList.add('uxs-lab-own-card');$('previewCard')?.classList.add('uxs-lab-preview-card');
    shell.refresh?.();
  }
  function leaveLab(){restoreAll(labNodes);labCard?.remove();$('lightCurveCard')?.classList.remove('uxs-lab-own-card');$('previewCard')?.classList.remove('uxs-lab-preview-card');}

  // Observations: the real tracker, with real folder and old-file actions
  // surfaced on the page; existing journal statuses, confirmations and guards are untouched.
  const obs=$('uxObsActions');
  if(obs){obs.classList.add('uxs-observation-actions');action(obs,'uxsObsStorage',6,'folder','btnOpenStorageFolderTop');action(obs,'uxsObsRegister',7,'upload','btnRegisterOldCsvAsSent','primary');}

  // Learning: preserve every original lesson, image, caption and navigation
  // control. The original course controls become a left-hand table of contents.
  const learn=$('uxRoute-learn');
  if(learn){
    const choices=$('uxGuideChoices');if(choices){const head=e('div','uxsCourseHeading','uxs-section-head');head.append(icon('book'));label(e('h2',null,null,head),8);choices.before(head);choices.classList.add('uxs-course-choices');
      for(const id of ['uxGuideStart','uxGuideGraphs']){const b=$(id);if(b){b.removeAttribute('data-ux-word');label(b,21);b.classList.add('uxs-course-open');}}
    }
    for(const id of ['beginnerSlideTabsBar','graphGuideTabsBar']){const n=$(id);if(n){const cap=e('div',null,'uxs-outline-title');label(cap,9);n.prepend(cap);}}
  }

  // Settings: a persistent, explicit preference page, split into the four
  // categories agreed in the prototype. Reversible mounting keeps the
  // original observer controls available in the quick context elsewhere,
  // while all settings themselves stay exclusively on this full page.
  const menu=$('settingsPopoverMenu'), settingsMount=$('uxSettingsMount');
  const settingsMoved=new Set();let settingsDock=null,settingsTabs=null,settingsActive='profile';
  const categories=[['profile',10,'profile'],['site',11,'site'],['api',12,'key'],['system',13,'settings']];
  let tabs={},panels={};

  function put(n,parent){if(n&&parent){reversible(n,parent);settingsMoved.add(n);}}
  function createSettings(){
    if(!menu||settingsDock)return;
    settingsDock=e('div','uxsSettingsDock','uxs-settings-dock');
    settingsTabs=e('div','uxsSettingsTabs','uxs-tabs',settingsDock);settingsTabs.setAttribute('role','tablist');settingsTabs.dataset.uxsAria='20';
    for(const [id,key,ico] of categories){const b=tabs[id]=e('button','uxsSettingsTab-'+id,'uxs-tab',settingsTabs);b.type='button';b.setAttribute('role','tab');b.setAttribute('aria-controls','uxsSettingsPanel-'+id);b.append(icon(ico),label(e('span'),key));b.addEventListener('click',()=>showSettings(id));}
    settingsTabs.addEventListener('keydown',ev=>{if(!['ArrowLeft','ArrowRight','Home','End'].includes(ev.key))return;ev.preventDefault();const ix=categories.findIndex(([id])=>id===settingsActive),j=ev.key==='Home'?0:ev.key==='End'?categories.length-1:(ix+(ev.key==='ArrowRight'?1:-1)+categories.length)%categories.length;showSettings(categories[j][0]);tabs[categories[j][0]].focus();});
    for(const [id] of categories){const p=panels[id]=e('section','uxsSettingsPanel-'+id,'uxs-settings-panel',settingsDock);p.setAttribute('role','tabpanel');p.setAttribute('aria-labelledby','uxsSettingsTab-'+id);p.dataset.settingsCategory=id;}
  }
  function showSettings(id, options={}){
    if(!(id in panels))return false;
    settingsActive=id;
    for(const [k,p] of Object.entries(panels)){const on=k===id;p.hidden=!on;tabs[k].setAttribute('aria-selected',String(on));tabs[k].tabIndex=on?0:-1;}
    settingsDock.dataset.active=id;
    // Selecting a presentation category never triggers saving a setting.
    if(options.focus)tabs[id].focus({preventScroll:true});
    return true;
  }
  // The actual page is not bounded by popover viewport height. Preserve the
  // original max-height computation everywhere outside this dedicated route.
  const originalSettingsMaxHeight=window.recalcSettingsPopoverMaxHeight;
  if(typeof originalSettingsMaxHeight==='function')window.recalcSettingsPopoverMaxHeight=function(...args){
    if(shell.currentRoute==='settings' && menu?.classList.contains('uxs-settings-menu')){menu.style.removeProperty('max-height');menu.style.removeProperty('overflow-y');return;}
    return originalSettingsMaxHeight.apply(this,args);
  };
  // The legacy document listener closes its flyout on outside clicks. A
  // dedicated preference page must remain open until the user navigates away.
  function holdSettingsPage(){
    if(shell.currentRoute!=="settings" || !menu?.classList.contains("uxs-settings-menu") || menu.classList.contains("open"))return;
    menu.classList.add("open");menu.setAttribute("aria-hidden","false");$("btnSettingsGear")?.setAttribute("aria-expanded","true");
  }
  if(menu)new MutationObserver(holdSettingsPage).observe(menu,{attributes:true,attributeFilter:["class"]});
  function mountSettings(origin){
    if(!menu||!settingsMount)return;createSettings();
    if(settingsDock.isConnected)return;
    menu.append(settingsDock);menu.classList.add('uxs-settings-menu');menu.style.removeProperty('max-height');menu.style.removeProperty('overflow-y');holdSettingsPage();
    // The cards are recreated on a route visit, not the controls. Their former
    // exact positions are held by comment markers, restored on leaving Settings.
    const a=card(panels.profile,'uxsSettingAppearance',14,'settings'),observer=card(panels.profile,'uxsSettingObserver',15,'profile'),notify=card(panels.profile,'uxsSettingNotify',19,'settings');
    const site=card(panels.site,'uxsSettingSite',22,'site'),siteConditions=card(panels.site,'uxsSettingSiteConditions',1,'sky'),siteProfiles=card(panels.site,'uxsSettingProfiles',18,'site');
    const api=card(panels.api,'uxsSettingApi',12,'key'),aid=e('section','uxsSettingAid','uxs-card',panels.api);const aidHead=e('div',null,'uxs-section-head',aid);aidHead.append(icon('key'));e('h2',null,null,aidHead).textContent='AAVSO AID';const net=card(panels.system,'uxsSettingNetwork',16,'shield'),log=card(panels.system,'uxsSettingLog',17,'book');
    put($('langSelect')?.closest('.settings-menu-item'),a);
    const theme=$('uiThemeToggleBar');if(theme){put(theme,observer);put(theme.querySelector('.ui-theme-toggle-group'),a);put($('headerSkyMoonExpandedRow'),siteConditions);}
    put($('chkGlobalToastsEnabled')?.closest('label'),notify);
    put($('headerCityChipWrap'),site);
    put($('settingsAavsoApiKeyWrap'),api);put($('settingsAavsoAidToken')?.closest('details'),aid);
    const netLink=e('button','uxsApiDiagnostics','ux-btn ux-quiet uxs-action',aid);netLink.type='button';netLink.append(icon('shield'),label(e('span'),16));netLink.addEventListener('click',()=>showSettings('system'));
    put($('btnOpenSiteProfilesFromSettings'),siteProfiles);
    put($('chkEnableDiagnosticLogging')?.closest('label'),log);put($('btnExportDiagnosticLog'),log);put($('btnChooseDiagLogDir')?.parentElement,log);put($('diagLogExportDirLabel'),log);
    put($('settingsTechCollapsible'),net);
    // Keep diagnostics truly reachable by the original action; disclosure is
    // still controlled by the original engine.
    const hint=settingsMount.parentElement?.querySelector(':scope > p.ux-muted');if(hint){hint.removeAttribute('data-ux-word');label(hint,26);}
    window.AstroLabSeestarWifi?.mountSettings?.(panels.profile);
    showSettings(origin==='change-site'?'site':origin==='diagnostics'?'system':'profile');
    renderWords();
  }
  function leaveSettings(){
    if(!settingsDock||!settingsDock.isConnected)return;
    // Restore in reverse movement order, so children of moved groups go home
    // before shell lifecycle restores their parent. If the shell has already
    // returned uiThemeToggleBar to its header marker, do not move it back.
    const originalTheme=$('uiThemeToggleBar');
    for(const n of [...settingsMoved].reverse()){
      if(n===originalTheme && !settingsDock.contains(n)){
        restorePoints.get(n)?.remove();restorePoints.delete(n);
      } else restore(n);
    }
    settingsMoved.clear();settingsDock.remove();menu.classList.remove('uxs-settings-menu');
    for(const p of Object.values(panels))p.replaceChildren();
  }
  function renderWords(){for(const n of app.querySelectorAll('[data-uxs-text]')){const v=text(Number(n.dataset.uxsText));if(n.textContent!==v)n.textContent=v;}if(settingsTabs)settingsTabs.setAttribute('aria-label',text(20));}
  // Legacy action handlers that lead to Settings keep the correct category.
  document.addEventListener('click',ev=>{const btn=ev.target?.closest?.('button');if(!btn)return;
    if(['btnV6EditLocation','btnUrgentEditLocation'].includes(btn.id)){requestAnimationFrame(()=>{if(shell.currentRoute==='settings')showSettings('site');});}
    if(btn.id==='btnDiagnose' && shell.currentRoute==='settings')showSettings('system');
  },true);
  window.addEventListener('astrolab:routechange',ev=>{const {route,origin}=ev.detail||{};if(route==='lab')mountLab();else leaveLab();if(route==='settings')mountSettings(origin);else leaveSettings();renderWords();});
  new MutationObserver(renderWords).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
  document.addEventListener('change',ev=>{if(['langSelect','splashLangSelect'].includes(ev.target?.id))queueMicrotask(renderWords);});
  renderWords();
  function showObserverSettings(){
    if(shell.currentRoute!=="settings"||!showSettings("profile"))return false;
    const observer=$("uxsSettingObserver");
    const input=$("headerObscodeQuick");
    observer?.scrollIntoView({block:"start"});
    input?.focus({preventScroll:true});
    return Boolean(observer);
  }
  window.AstroLabUXSecondary=Object.freeze({get activeSettingsCategory(){return settingsActive;},get categories(){return categories.map(x=>x[0]);},showObserverSettings});
  if(shell.currentRoute==='lab')mountLab();if(shell.currentRoute==='settings')mountSettings();
})();
