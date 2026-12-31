/* AstroLab: dedicated observation workflow. The existing engine owns every
 * input, scientific calculation, validation, file chooser and export action.
 * This module only reveals existing original in-place regions and provides
 * reversible navigation; it never replaces original IDs or simulates clicks
 * on scientific controls. */
(function installObservationWorkflow(){
  "use strict";
  if(window.AstroLabUXSession)return;
  const $=id=>document.getElementById(id);
  const app=$("appShell"), shell=window.AstroLabUXShell, panel=$("uxRoute-session");
  if(!app||!shell||!panel)return;
  const layout=app.querySelector(".layout"), left=layout?.querySelector(".left-col"),right=layout?.querySelector(".right-col");
  const rail=$("uxSessionSteps");
  if(!left||!right||!rail)return;
  const LOCALES={
    en:["New observation","Step {n} of 5","Choose your target","Enter the observer code and the target. Select a source mode, then verify the target with the catalogues.","Choose source files","Select the folder containing the star's files on your telescope. MyWorks/<Star>_sub","Review data quality","Read the original measurement and catalogue notices. Review rejected frames, calibration and site information before moving on.","Review the light curves","Compare the current session, your archive and AAVSO series.","Review and prepare export","AstroLab","Previous","Continue","Back to target","Open target radar","Open settings","Need help?","Open the learning guide","Target","Observer","Mode","Not selected","","","Source mode","FITS advanced parameters","Optional measurement settings","The source and quality controls below are the original validated scientific workflow.","Review may be incomplete","Check the original file and quality status before trying to export.","Explore the full laboratory"],
    ru:["Новое наблюдение","Шаг {n} из 5","Выберите цель","Укажите код наблюдателя и звезду. Выберите режим обработки, затем сверьте объект с каталогами.","Выберите исходные файлы","Укажите папку с файлами звезды, расположенную в Вашем телескопе. MyWorks/<Звезда>_sub","Проверьте качество данных","Прочитайте предупреждения измерений и каталогов. До экспорта проверьте отбраковку кадров, калибровку и площадку.","Изучите кривые блеска","Сравните текущую сессию, свой архив и ряд AAVSO.","Проверьте и подготовьте экспорт","AstroLab","Назад","Далее","К выбору цели","Открыть радар целей","Открыть настройки","Нужна помощь?","Открыть руководство","Звезда","Наблюдатель","Режим","Не выбрано","","","Режим обработки","Расширенные параметры FITS","Дополнительные настройки измерения","Ниже используются исходные проверяемые инструменты измерения и контроля качества.","Проверка может быть не завершена","Перед экспортом проверьте исходный файл и предупреждения качества.","Открыть полную лабораторию"],
    es:["Nueva observación","Paso {n} de 5","Elige el objetivo","Introduce el código del observador y la estrella. Selecciona un modo y verifica el objeto en los catálogos.","Selecciona archivos originales","Selecciona la carpeta de archivos de la estrella en tu telescopio. MyWorks/<Estrella>_sub","Revisa la calidad","Lee los avisos originales de las mediciones y los catálogos. Comprueba los fotogramas rechazados, la calibración y el lugar.","Revisa las curvas de luz","Compara sesión actual, archivo propio y datos AAVSO.","Revisa y prepara la exportación","AstroLab","Anterior","Continuar","Volver al objetivo","Abrir radar de objetivos","Abrir ajustes","¿Necesitas ayuda?","Abrir guía","Estrella","Observador","Modo","Sin seleccionar","","","Modo de origen","Parámetros FITS avanzados","Ajustes de medición opcionales","Los controles siguientes son los originales de medición y calidad.","Revisión posiblemente incompleta","Revisa el archivo original y los avisos de calidad antes de exportar.","Abrir laboratorio completo"],
    de:["Neue Beobachtung","Schritt {n} von 5","Ziel auswählen","Beobachtercode und Stern eingeben. Modus wählen und das Ziel anhand der Kataloge prüfen.","Quelldateien auswählen","Wähle den Ordner mit den Dateien des Sterns auf deinem Teleskop. MyWorks/<Stern>_sub","Datenqualität prüfen","Originale Hinweise zu Messung und Katalog lesen. Verworfenes Material, Kalibrierung und Standort prüfen.","Lichtkurven prüfen","Aktuelle Sitzung, eigenes Archiv und AAVSO vergleichen.","Export prüfen und vorbereiten","AstroLab","Zurück","Weiter","Zur Zielauswahl","Zielradar öffnen","Einstellungen öffnen","Hilfe benötigt?","Anleitung öffnen","Stern","Beobachter","Modus","Nicht gewählt","","","Quellmodus","Erweiterte FITS-Parameter","Optionale Messeinstellungen","Unten stehen die ursprünglichen Mess- und Qualitätswerkzeuge.","Prüfung möglicherweise unvollständig","Quelldateien und Qualitätshinweise vor dem Export prüfen.","Vollständiges Labor öffnen"],
    fr:["Nouvelle observation","Étape {n} sur 5","Choisir la cible","Saisissez le code observateur et l’étoile. Sélectionnez un mode et vérifiez la cible dans les catalogues.","Choisir les fichiers sources","Sélectionnez le dossier contenant les fichiers de l’étoile sur votre télescope. MyWorks/<Étoile>_sub","Vérifier la qualité","Lisez les avis originaux de mesure et de catalogue. Vérifiez les images rejetées, l’étalonnage et le site.","Examiner les courbes de lumière","Comparez la session, vos archives et l’AAVSO.","Vérifier et préparer l’export","AstroLab","Précédent","Continuer","Retour à la cible","Ouvrir le radar","Ouvrir les réglages","Besoin d’aide ?","Ouvrir le guide","Étoile","Observateur","Mode","Non sélectionné","","","Mode source","Paramètres FITS avancés","Réglages de mesure facultatifs","Les outils ci-dessous sont les contrôles originaux de mesure et de qualité.","Vérification peut-être incomplète","Vérifiez les fichiers et les avis de qualité avant l’export.","Ouvrir le laboratoire complet"],
    zh:["新建观测","第 {n} 步，共 5 步","选择目标","输入观测者代码和恒星名称。选择模式，再通过星表核对目标。","选择源文件","请选择望远镜中包含恒星文件的文件夹。MyWorks/<恒星>_sub","检查数据质量","阅读原有测量与星表提示。检查拒绝的帧、校准和观测地点。","查看光变曲线","比较当前会话、自己的存档与 AAVSO 数据。","检查并准备导出","AstroLab","上一步","继续","返回目标","打开目标雷达","打开设置","需要帮助？","打开学习指南","恒星","观测者","模式","尚未选择","","","源模式","FITS 高级参数","可选测量设置","下方使用原有测量和质量控制工具。","检查可能尚未完成","尝试导出前检查源文件与质量提示。","打开完整实验室"],
    cs:["Nové pozorování","Krok {n} z 5","Vyberte cíl","Zadejte kód pozorovatele a hvězdu. Zvolte režim a ověřte objekt v katalozích.","Vyberte zdrojové soubory","Vyberte složku se soubory hvězdy v dalekohledu. MyWorks/<Hvězda>_sub","Zkontrolujte kvalitu","Přečtěte si původní upozornění. Zkontrolujte vyřazené snímky, kalibraci a stanoviště.","Zkontrolujte světelné křivky","Porovnejte relaci, vlastní archiv a AAVSO.","Ověřte a připravte export","AstroLab","Zpět","Pokračovat","Zpět k cíli","Otevřít radar cílů","Otevřít nastavení","Potřebujete pomoc?","Otevřít průvodce","Hvězda","Pozorovatel","Režim","Nevybráno","","","Zdrojový režim","Pokročilé parametry FITS","Volitelná nastavení měření","Následují původní nástroje měření a kontroly kvality.","Kontrola může být neúplná","Před exportem ověřte soubory a upozornění na kvalitu.","Otevřít celou laboratoř"],
    ber:["Annay amaynut","Asurif {n} seg 5","Fren iswi","Sekcem tangalt n umnay d yitri. Fren askar, senqed iswi deg yikatalugen.","Fren ifuyla n tazwara","Fren akaram n yifuyla n yitri deg utiliskup-ik. MyWorks/<Itri>_sub","Senqed taɣara","Ɣer ilɣa n uktal d ukatalug. Senqed tugniwin yettwageln, asizwer d wadig.","Senqed izirigen n tafat","Serwes tiɣimit tamirant, aḥraz-ik d yisefka AAVSO.","Senqed sakin heggi asifeḍ","AstroLab","Ɣer deffir","Kemmel","Ɣer ufran n yiswi","Ldi aradar n yiswi","Ldi iɣewwaṛen","Tesriḍ tallalt?","Ldi amnir","Itri","Amnay","Askar","Ur yettwafren ara","","","Askar n tazwara","Iɣewwaṛen FITS inermasen","Iɣewwaṛen n uktal ifraren","Ifecka-a d wid inezliyen n uktal d taɣara.","Asenqed izmer ur yemmid ara","Senqed ifuyla d yilɣa send asifeḍ.","Ldi tamawt tummidt"]
  };
  const labEnding={
    en:["Finish laboratory session","Review the original laboratory action and data. This mode does not permit scientific export."],
    ru:["Завершите работу в лаборатории","Проверьте данные и используйте исходное лабораторное действие. В этом режиме научный экспорт запрещён."],
    es:["Finaliza la sesión de laboratorio","Revisa los datos y la acción de laboratorio original. Este modo no permite la exportación científica."],
    de:["Laborsitzung abschließen","Daten und ursprüngliche Laboraktion prüfen. Dieser Modus erlaubt keinen wissenschaftlichen Export."],
    fr:["Terminer la session de laboratoire","Vérifiez les données et l’action de laboratoire originale. Ce mode ne permet pas l’export scientifique."],
    zh:["完成实验室会话","检查数据并使用原有实验室操作。此模式不能进行科学导出。"],
    cs:["Dokončete laboratorní relaci","Zkontrolujte data a původní laboratorní akci. Tento režim neumožňuje vědecký export."],
    ber:["Fakk tiɣimit n tmawtt","Senqed isefka d tigawt tanezlit n tmawtt. Askar-a ur isirig ara asifeḍ ussnan."]
  };
  const clearSessionWords={
    en:["Clear current session","Clear the current target, files and results? Your observer code, settings and saved observation history will remain unchanged."],
    ru:["Очистить текущую сессию","Очистить выбранную цель, файлы и результаты текущей сессии? Код наблюдателя, настройки и сохранённая история наблюдений останутся без изменений."],
    es:["Borrar sesión actual","¿Borrar el objetivo, los archivos y los resultados de esta sesión? Se conservarán el código del observador, los ajustes y el historial de observaciones guardado."],
    de:["Aktuelle Sitzung leeren","Aktuelles Ziel, Dateien und Ergebnisse löschen? Beobachtercode, Einstellungen und gespeicherter Beobachtungsverlauf bleiben erhalten."],
    fr:["Effacer la session actuelle","Effacer la cible, les fichiers et les résultats de la session actuelle ? Le code observateur, les réglages et l’historique enregistré seront conservés."],
    zh:["清除当前会话","清除当前目标、文件和结果？观测者代码、设置和已保存的观测历史将保留。"],
    cs:["Vymazat aktuální relaci","Vymazat aktuální cíl, soubory a výsledky? Kód pozorovatele, nastavení a uložená historie pozorování zůstanou zachovány."],
    ber:["Sfeḍ tiɣimit tamirant","Sfeḍ iswi, ifuyla d yigmaḍ n tɣimit tamirant? Tangalt n umnay, iɣewwaṛen d umezruy n yineẓriyen yettwakelsen ad qqimen."]
  };
  const names=["title","step","targetHead","targetHelp","filesHead","filesHelp","qualityHead","qualityHelp","graphHead","graphHelp","exportHead","exportHelp","previous","next","restart","radar","settings","help","guide","target","observer","mode","none","safety","safetyText","modeLabel","advanced","advancedSub","qualityNote","incomplete","incompleteText","lab"];
  const locale=()=>{let l=(window.AstroLabUX?.lang?.()||document.documentElement.lang||"en").toLowerCase().split("-")[0];return ({cz:"cs",be:"ber"}[l]||l);};
  const text=k=>k==="clearSession"?"🗑 "+(clearSessionWords[locale()]||clearSessionWords.en)[0]:(LOCALES[locale()]||LOCALES.en)[names.indexOf(k)]||"";
  const active=()=>shell.currentRoute==="session";
  const mode=()=>document.body.classList.contains("astrolab-pro-fits")?"pro":document.body.classList.contains("astrolab-lab-only")?"lab":"csv";
  const mk=(type,id,cls,parent)=>{const e=document.createElement(type);if(id)e.id=id;if(cls)e.className=cls;if(parent)parent.append(e);return e;};
  const ws=mk("section","uxSessionWorkspace","uxsw-workspace",panel);
  // Keep the existing five rail buttons and labels; intercept presentation-only
  // navigation at those exact buttons before their obsolete shortcut handler.
  ws.prepend(rail);
  const header=mk("div","uxSessionStageHeader","uxsw-stage-header",ws);
  const intro=mk("div",null,"uxsw-intro",header);
  const counter=mk("span","uxSessionStageCounter","uxsw-counter",intro);
  const heading=mk("h2","uxSessionStageHeading","uxsw-heading",intro);heading.tabIndex=-1;heading.setAttribute("aria-live","polite");
  const description=mk("p","uxSessionStageDescription","uxsw-description",intro);
  const ctx=mk("dl","uxSessionLiveContext","uxsw-context",header);
  const dataRows={};
  for(const key of ["target","observer","mode"]){
    const row=mk("div",null,"uxsw-context-row",ctx);
    dataRows[key]=[mk("dt",null,null,row),mk("dd",null,null,row)];
  }
  const actionBar=mk("div","uxSessionTools","uxsw-tools",ws);
  const action=(parent,id,key,fn,kind="quiet")=>{
    const b=mk("button",id,"uxsw-button uxsw-"+kind,parent);b.type="button";b.dataset.uxswText=key;b.addEventListener("click",fn);return b;
  };
  const radar=action(actionBar,"uxSessionFindTarget","radar",()=>shell.navigate("radar"));
  action(actionBar,"uxSessionSettings","settings",()=>shell.navigate("settings"));
  action(actionBar,"uxSessionGuide","guide",()=>{shell.navigate("learn");shell.openGuide?.("start");});
  const lab=action(actionBar,"uxSessionFullLab","lab",()=>shell.navigate("lab"));
  // The original step-five reset is the sole owner of session clearing.
  // Confirm first; a cancelled dialog must not trigger its event or routing.
  const clearSession=action(actionBar,"uxSessionClear","clearSession",()=>{
    if(!active()||step!==0)return;
    const original=$("btnClearAll");
    if(original&&!original.disabled&&window.confirm((clearSessionWords[locale()]||clearSessionWords.en)[1]))original.click();
  },"danger");
  // Scientific export gates stay in the existing engine and quality controls.
  const nav=mk("footer","uxSessionNavigation","uxsw-footer");
  layout.after(nav);
  const prev=action(nav,"uxSessionPrevious","previous",()=>selectStep(step-1),"quiet");
  const progress=mk("span","uxSessionProgress","uxsw-progress",nav);
  const next=action(nav,"uxSessionNext","next",()=>selectStep(step===4?0:step+1),"primary");
  let step=0;
  let advanced=null,fitParams=null;
  const pro=$("proFitsStudioPanel");
  if(pro){
    // Params grid stays in its original panel. This disclosure is presentation
    // only: no values/validation are modified; existing advanced details below
    // remain the owner of their own content and toggle.
    const params=pro.querySelector(".pro-fits-params-grid");
    if(params){
      advanced=mk("details","uxSessionFitsParams","uxsw-fit-params");
      const label=mk("summary",null,null,advanced);label.dataset.uxswText="advanced";
      const hint=mk("p",null,"uxsw-description",advanced);hint.dataset.uxswText="advancedSub";
      params.before(advanced);fitParams=params;advanced.hidden=true;
    }
  }
  const stages=new Map();
  function add(node,indices,onlyMode=null){
    if(node){stages.set(node,{indices,onlyMode});node.classList.add("uxsw-managed");}
  }
  add(left,[0,1,2,4]); add(right,[2,3]);
  add($("astrolabModeSwitch"),[0]);add($("accObserverStar"),[0]);
  add($("accFileSelect"),[1,2],"csv-or-lab");
  add($("accConvertSection"),[2,4]);add($("accDiffLogSection"),[4],"csv-or-lab");
  add(pro,[1,2,4],"pro");
  if(pro){
    add(pro.querySelector(".pro-fits-hero-bar"),[1]);
    add(pro.querySelector(".pro-fits-controls-row"),[1,2,4]);
    add($("btnProSelectFitsFolder"),[1]);add($("uxSeestarFitsPair"),[1]);add($("uxSessionFitsDesktopNotice"),[1]);add($("btnProReanalyzeFits"),[1,2]);
    add($("btnProSendToLabAndAavso"),[2,4]);add($("btnProDirectConvertAavso"),[4]);
    add(pro.querySelector(".pro-fits-toggles-row"),[1]);add(advanced,[1,2]);
    add($("proFitsProToolsDetails"),[1,2]);add($("proFitsStatusBanner"),[2,4]);add($("proFitsKpiStrip"),[2,4]);
    add($("proFitsPlayerBox"),[2]);add($("proFitsCkBox"),[2]);add($("proFitsLinearityBox"),[2]);
  }
  const file=$("accFileSelect");
  if(file){
    const wrap=file.querySelector(".file-select-unified-wrap");
    if(wrap) for(const node of Array.from(wrap.children)){
      if(node.matches("#csvModePipelineBadge,#sessionConditionsBanner,#duplicateFilterWarningBanner,#lowAltWarningBanner,#merrQualityWarningBanner,#selectedFileNamePill"))add(node,[1,2]);
      else if(node.tagName!=="INPUT")add(node,[1]);
    }
  }
  add($("hotfix7ExportQualityBox"),[2,4]);add($("calibrationGuardInlineBanner"),[2,4]);
  add($("btnAnalyzeInLabOnly"),[4]);add($("btnConvert"),[4]);add($("btnClearAll"),[4]);
  add($("convertLockReasonBanner"),[2,4]);add($("btnOpenAavsoCard"),[4]);
  add($("lightCurveCard"),[3]);add($("previewCard"),[2,3]);
  const preview=$("previewCard");
  if(preview){
    for(const node of Array.from(preview.children)){
      if(node.classList.contains("bento-bottom-grid"))add(node,[3]);
      else add(node,[2]);
    }
  }
  const stageHeads=["targetHead","filesHead","qualityHead","graphHead","exportHead"];
  const stageHelps=["targetHelp","filesHelp","qualityHelp","graphHelp","exportHelp"];
  function shouldShow(cfg){return cfg.indices.includes(step)&&(!cfg.onlyMode||cfg.onlyMode===mode()||(cfg.onlyMode==="csv-or-lab"&&mode()!=="pro"));}
  // Keep original DOM ancestry; inactive regions are clipped/parked rather
  // than removed or display:none so chart renderers can measure canvas sizes.
  const priorInert=new Map();
  function park(node,on){
    const was=node.classList.contains("uxsw-parked");
    node.classList.toggle("uxsw-parked",on);
    if(on&&!was){priorInert.set(node,node.hasAttribute("inert"));node.setAttribute("inert","");}
    if(!on&&was){if(!priorInert.get(node)&&!node.classList.contains("ux-parked"))node.removeAttribute("inert");priorInert.delete(node);}
  }
  const keepOpen=new Set(["accObserverStar","accFileSelect","accConvertSection","accDiffLogSection"]);
  let inactiveFitsPriorInert=null;
  function refreshInactiveFits(){
    const inactive=shell.currentRoute==="fits"&&mode()!=="pro";
    if(inactive){
      app.dataset.uxswFitsInactive="true";
      if(inactiveFitsPriorInert===null)inactiveFitsPriorInert=layout.hasAttribute("inert");
      layout.setAttribute("inert","");
    } else {
      delete app.dataset.uxswFitsInactive;
      if(inactiveFitsPriorInert!==null){if(!inactiveFitsPriorInert)layout.removeAttribute("inert");inactiveFitsPriorInert=null;}
    }
  }
  function refreshVisibility(){
    refreshInactiveFits();
    if(!active()){
      nav.hidden=true;app.removeAttribute("data-uxsw-step");
      if(advanced&&fitParams){if(fitParams.parentNode===advanced)advanced.after(fitParams);advanced.hidden=true;}
      for(const node of stages.keys())park(node,false);
      return;
    }
    nav.hidden=false;app.dataset.uxswStep=String(step);
    if(advanced&&fitParams){advanced.hidden=false;if(fitParams.parentNode!==advanced)advanced.append(fitParams);}
    for(const [node,cfg] of stages){
      const on=shouldShow(cfg);park(node,!on);
      if(on&&keepOpen.has(node.id)){
        // A legacy close may have started while this stage was parked.
        // Re-entering the stage supersedes that pending animation.
        if(node.classList.contains("accordion-collapsing"))window.smoothToggleAccordion?.(node,true);
        if(!node.open)node.open=true;
      }
    }
  }
  function displayMode(){const btn=app.querySelector('#astrolabModeSwitch [aria-selected="true"]')||app.querySelector("#astrolabModeSwitch .active");return btn?.textContent?.trim()||text("none");}
  function refreshLabels(){
    counter.textContent=text("step").replace("{n}",String(step+1));const labEnd=step===4&&mode()==="lab"?(labEnding[locale()]||labEnding.en):null;heading.textContent=labEnd?labEnd[0]:text(stageHeads[step]);description.textContent=labEnd?labEnd[1]:text(stageHelps[step]);
    for(const el of [ws,nav,advanced].filter(Boolean))for(const item of el.querySelectorAll("[data-uxsw-text]"))item.textContent=text(item.dataset.uxswText);
    for(const [key,[dt,dd]] of Object.entries(dataRows)){dt.textContent=text(key);dd.textContent=({"target":$("starid")?.value,"observer":$("obscode")?.value||$("headerObscodeQuick")?.value,"mode":displayMode()}[key]||text("none")).trim()||text("none");}
    next.textContent=text(step===4?"restart":"next");prev.disabled=step===0;
    progress.textContent=text("step").replace("{n}",String(step+1));
    for(const b of rail.querySelectorAll("[data-ux-step]")){if(Number(b.dataset.uxStep)===step)b.setAttribute("aria-current","step");else b.removeAttribute("aria-current");}
    radar.hidden=step!==0;lab.hidden=step!==3;clearSession.hidden=step!==0;
  }
  function redraw(){
    requestAnimationFrame(()=>requestAnimationFrame(()=>{
      if(!active())return;
      if(step===3)shell.refresh?.();
      else if(step===2&&mode()==="pro"){
        const p=window.AstroLabProFits,s=p?._getState?.();if(s?.previewFrames?.length)p.drawFrame?.(s.frameIdx);
      }
    }));
  }
  function selectStep(n,options={}){
    if(!Number.isInteger(n)||n<0||n>4)return false;
    step=n;
    if(!active())shell.navigate("session",{focus:false,origin:"observation-workflow"});
    refreshVisibility();refreshLabels();
    if(options.focus!==false&&active()){heading.focus({preventScroll:true});ws.scrollIntoView({block:"start",behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"instant":"smooth"});}
    redraw();return true;
  }
  for(const b of rail.querySelectorAll("[data-ux-step]"))b.addEventListener("click",e=>{e.preventDefault();e.stopImmediatePropagation();selectStep(Number(b.dataset.uxStep));},true);
  function openForControl(id,options={}){
    const node=$(id);if(!node)return false;
    for(let n=node;n;n=n.parentElement){const cfg=stages.get(n);if(cfg){return selectStep(cfg.indices[0],options);}}
    return false;
  }
  // Existing automatic accordion transitions are presentation only. While in
  // this flow, keep the current primary stage open; don't interfere with engine
  // logic, inner calibration disclosures or any other route.
  const originalToggle=window.smoothToggleAccordion;
  if(typeof originalToggle==="function")window.smoothToggleAccordion=function(node,open,...rest){
    if(active()&&node&&keepOpen.has(node.id)&&stages.has(node)&&shouldShow(stages.get(node))&&!open)return;
    return originalToggle.apply(this,[node,open,...rest]);
  };
  // Explicit actions in original UI: keep routing cues clear, don't trigger
  // data loading, alter input values, or enable any export button.
  document.addEventListener("click",e=>{
    const id=e.target?.closest?.("button,a")?.id;
    if(id==="btnClearAll"&&active())queueMicrotask(()=>selectStep(0,{focus:false}));
    if(id==="btnCritModalOpenInputs")queueMicrotask(()=>{if(active())selectStep(0,{focus:false});});
    if(id==="btnLabReminderPrepare")queueMicrotask(()=>{if(active())selectStep(4,{focus:false});});
    // The existing empty-state action dispatches a real source-picker click.
    // Finish this intended stage change before its native picker captures the
    // selection context, including programmatic clicks without a microtask
    // checkpoint between capture and the original target listener.
    if(id==="btnEmptyStateSelectCsv"&&active())selectStep(1,{focus:false});
    if(id==="btnEmptyStateLoadDemo")queueMicrotask(()=>{if(active())selectStep(1,{focus:false});});
    if(id==="btnPullStarToConverterModal"||id==="btnAcceptUniverseLuckTarget")queueMicrotask(()=>{if(active())selectStep(0,{focus:false});});
  },true);
  window.addEventListener("astrolab:routechange",e=>{refreshVisibility();refreshLabels();if(active())redraw();});
  document.addEventListener("change",e=>{if(["langSelect","splashLangSelect","starid","obscode","headerObscodeQuick"].includes(e.target?.id))queueMicrotask(refreshLabels);});
  document.addEventListener("input",e=>{if(["starid","obscode","headerObscodeQuick"].includes(e.target?.id))refreshLabels();});
  new MutationObserver(()=>{refreshVisibility();refreshLabels();}).observe(document.body,{attributes:true,attributeFilter:["class"]});
  new MutationObserver(refreshLabels).observe(document.documentElement,{attributes:true,attributeFilter:["lang"]});
  for(const id of ["accObserverSummaryPill","previewStatus","selectedFileNameText","proFitsStatusBanner"]){const n=$(id);if(n)new MutationObserver(refreshLabels).observe(n,{childList:true,subtree:true,characterData:true});}
  // Params disclosure is used intact off-route by the standalone FITS screen;
  // open it there, keep it user-controllable inside this workflow.
  if(advanced){window.addEventListener("astrolab:routechange",()=>{if(active())advanced.open=false;});}
  refreshVisibility();refreshLabels();
  window.AstroLabUXSession=Object.freeze({selectStep,openForControl,get currentStep(){return step;},get locale(){return locale();}});
})();
