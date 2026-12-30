/* Shared UX result review: presentation-only inspection. No measurements, export gate,
   target selection, calibration, file loading or persistence are modified. */
(function installResultReview(){
"use strict";
if(window.AstroLabUXResultReview)return;
const $=id=>document.getElementById(id),shell=window.AstroLabUXShell,session=window.AstroLabUXSession,app=$("appShell");
if(!shell||!session||!app)return;
const buildVersion=(()=>{try{const v=new URL(document.currentScript.src).searchParams.get("v");return /^\d+\.\d+\.\d+(?:-(?:alpha|beta)\.\d+)?$/.test(v||"")?"v"+v:"";}catch{return "";}})();
const packs={"en":{"triage":"Frame review","triageHelp":"Inspect each actual FITS result and its quality reasons. Filters only change this list; they never change measurements or eligibility.","passportHelp":"Current-session results","noFrames":"No current FITS frames. Load a FITS series first.","stale":"Previous FITS result is no longer current. Reanalyse to inspect it.","all":"All frames","eligible":"Engine-eligible","review":"Measured; review required","unmeasured":"Not measured / rejected","frame":"Frame","time":"Time (UTC/JD as recorded)","status":"Status","reasons":"Reported reasons","metrics":"Reported metrics","view":"Show exact frame","unavailable":"No available image","previous":"Previous","next":"Next","page":"Page","targetMismatch":"Selected target differs from the result label. Verify identity before using these data.","noReason":"No reason supplied","unknown":"Unknown","source":"Source","target":"Selected target","verified":"Catalogue verified","notVerified":"Not verified","mode":"Mode","read":"Read","measured":"Measured","exportable":"Engine-eligible","gate":"Current preparation action","blocked":"Blocked / unavailable","available":"Button enabled; review required","guard":"Calibration warning","active":"Active","inactive":"Inactive","copy":"Copy result summary","copied":"Copied locally","manualCopy":"Select and copy the text below manually.","capture":"Captured at","filter":"Filter / band (reported)","reason":"Source-specific restriction","details":"Details","noMatching":"No frames match the display filter.","selected":"Viewing frame","noSource":"No active source","sourceSummary":"Seestar summary CSV","sourceExtended":"Existing AAVSO Extended file","sourceDemo":"Built-in training example (not an observation)","title":"Result and frame review"},"ru":{"triage":"Разбор кадров","triageHelp":"Посмотрите каждый реальный результат FITS и причины проверки. Фильтры меняют только этот список, не измерения и не допуск.","passportHelp":"Сведения о текущей сессии","noFrames":"Нет текущих FITS-кадров. Сначала загрузите серию FITS.","stale":"Прошлый результат FITS уже не текущий. Для разбора пересчитайте серию.","all":"Все кадры","eligible":"Допущено движком","review":"Измерено; требуется проверка","unmeasured":"Не измерено / отбраковано","frame":"Кадр","time":"Время (UTC/JD как записано)","status":"Статус","reasons":"Причины от движка","metrics":"Измеренные показатели","view":"Показать точный кадр","unavailable":"Изображение недоступно","previous":"Назад","next":"Далее","page":"Страница","targetMismatch":"Выбранная цель не совпадает с названием результата. Проверьте звезду до использования данных.","noReason":"Причина не указана","unknown":"Неизвестно","source":"Источник","target":"Выбранная цель","verified":"Подтверждена каталогом","notVerified":"Не подтверждена","mode":"Режим","read":"Прочитано","measured":"Измерено","exportable":"Допущено движком","gate":"Текущее действие подготовки","blocked":"Заблокировано / недоступно","available":"Кнопка доступна; нужна проверка","guard":"Предупреждение калибровки","active":"Активно","inactive":"Неактивно","copy":"Скопировать результат","copied":"Скопировано локально","manualCopy":"Выделите и скопируйте текст ниже вручную.","capture":"Зафиксировано","filter":"Полоса (по результату)","reason":"Ограничение источника","details":"Подробности","noMatching":"Нет кадров для выбранного фильтра просмотра.","selected":"Просмотр кадра","noSource":"Нет активного источника","sourceSummary":"Итоговый CSV Seestar","sourceExtended":"Готовый файл AAVSO Extended","sourceDemo":"Встроенный учебный пример (не наблюдение)","title":"Результат и разбор кадров"},"es":{"triage":"Revisión de fotogramas","triageHelp":"Consulte cada resultado FITS y los motivos de calidad. Los filtros solo cambian la lista, nunca las mediciones ni su admisibilidad.","passportHelp":"Datos de la sesión actual","noFrames":"No hay fotogramas FITS actuales. Cargue una serie FITS.","stale":"El resultado FITS anterior ya no es actual. Vuelva a analizar.","all":"Todos","eligible":"Admitidos por el motor","review":"Medidos; revisar","unmeasured":"No medidos / rechazados","frame":"Fotograma","time":"Hora (UTC/JD registrado)","status":"Estado","reasons":"Motivos registrados","metrics":"Métricas registradas","view":"Mostrar fotograma exacto","unavailable":"Imagen no disponible","previous":"Anterior","next":"Siguiente","page":"Página","targetMismatch":"El objeto seleccionado difiere del resultado. Verifique la identidad.","noReason":"Sin motivo indicado","unknown":"Desconocido","source":"Fuente","target":"Objeto seleccionado","verified":"Verificado en catálogo","notVerified":"Sin verificar","mode":"Modo","read":"Leídos","measured":"Medidos","exportable":"Admitidos por el motor","gate":"Acción de preparación actual","blocked":"Bloqueada / no disponible","available":"Botón habilitado; revisar","guard":"Aviso de calibración","active":"Activo","inactive":"Inactivo","copy":"Copiar resumen del resultado","copied":"Copiado localmente","manualCopy":"Seleccione y copie el texto manualmente.","capture":"Registrado en","filter":"Banda registrada","reason":"Restricción de la fuente","details":"Detalles","noMatching":"No hay fotogramas para este filtro.","selected":"Viendo fotograma","noSource":"Sin fuente activa","sourceSummary":"CSV resumido de Seestar","sourceExtended":"Archivo AAVSO Extended existente","sourceDemo":"Ejemplo de aprendizaje integrado (no es una observación)","title":"Resultado y revisión de fotogramas"},"de":{"triage":"Bildprüfung","triageHelp":"FITS-Ergebnisse und Qualitätsgründe prüfen. Filter ändern nur die Liste, nicht Messungen oder Zulassung.","passportHelp":"Angaben zur aktuellen Sitzung","noFrames":"Keine aktuellen FITS-Bilder. Eine FITS-Serie laden.","stale":"Das bisherige FITS-Ergebnis ist nicht aktuell. Neu analysieren.","all":"Alle Bilder","eligible":"Vom Motor zugelassen","review":"Gemessen; prüfen","unmeasured":"Nicht gemessen / verworfen","frame":"Bild","time":"Zeit (UTC/JD wie erfasst)","status":"Status","reasons":"Gemeldete Gründe","metrics":"Messwerte","view":"Genaues Bild anzeigen","unavailable":"Kein Bild verfügbar","previous":"Zurück","next":"Weiter","page":"Seite","targetMismatch":"Gewähltes Ziel weicht vom Ergebnis ab. Identität prüfen.","noReason":"Kein Grund angegeben","unknown":"Unbekannt","source":"Quelle","target":"Gewähltes Ziel","verified":"Im Katalog geprüft","notVerified":"Nicht geprüft","mode":"Modus","read":"Gelesen","measured":"Gemessen","exportable":"Vom Motor zugelassen","gate":"Aktuelle Vorbereitung","blocked":"Gesperrt / nicht verfügbar","available":"Schaltfläche aktiv; prüfen","guard":"Kalibrierwarnung","active":"Aktiv","inactive":"Inaktiv","copy":"Ergebnisübersicht kopieren","copied":"Lokal kopiert","manualCopy":"Text unten manuell auswählen und kopieren.","capture":"Erfasst am","filter":"Band laut Ergebnis","reason":"Quellensperre","details":"Details","noMatching":"Keine Bilder für diesen Anzeigefilter.","selected":"Bildansicht","noSource":"Keine aktive Quelle","sourceSummary":"Seestar-Zusammenfassungs-CSV","sourceExtended":"Vorhandene AAVSO-Extended-Datei","sourceDemo":"Integriertes Lernbeispiel (keine Beobachtung)","title":"Ergebnis und Bildprüfung"},"fr":{"triage":"Revue des images","triageHelp":"Consultez les résultats FITS et motifs de qualité. Les filtres changent seulement la liste, jamais les mesures ni leur admissibilité.","passportHelp":"Données de la session actuelle","noFrames":"Aucune image FITS actuelle. Chargez une série.","stale":"Le résultat FITS précédent n’est plus actuel. Relancez l’analyse.","all":"Toutes les images","eligible":"Admissibles selon le moteur","review":"Mesurées ; à vérifier","unmeasured":"Non mesurées / rejetées","frame":"Image","time":"Heure (UTC/JD enregistré)","status":"État","reasons":"Motifs signalés","metrics":"Mesures signalées","view":"Afficher l’image exacte","unavailable":"Image indisponible","previous":"Précédent","next":"Suivant","page":"Page","targetMismatch":"La cible sélectionnée diffère du résultat. Vérifiez son identité.","noReason":"Aucun motif indiqué","unknown":"Inconnu","source":"Source","target":"Cible sélectionnée","verified":"Vérifiée au catalogue","notVerified":"Non vérifiée","mode":"Mode","read":"Lues","measured":"Mesurées","exportable":"Admissibles selon le moteur","gate":"Action de préparation actuelle","blocked":"Bloquée / indisponible","available":"Bouton actif ; vérifier","guard":"Alerte d’étalonnage","active":"Active","inactive":"Inactive","copy":"Copier le résumé du résultat","copied":"Copié localement","manualCopy":"Sélectionnez et copiez le texte manuellement.","capture":"Relevé à","filter":"Bande signalée","reason":"Restriction de la source","details":"Détails","noMatching":"Aucune image pour ce filtre.","selected":"Image affichée","noSource":"Aucune source active","sourceSummary":"CSV récapitulatif Seestar","sourceExtended":"Fichier AAVSO Extended existant","sourceDemo":"Exemple d’apprentissage intégré (pas une observation)","title":"Résultat et revue des images"},"cs":{"triage":"Kontrola snímků","triageHelp":"Prohlédněte výsledky FITS a důvody kvality. Filtry mění pouze seznam, nikoli měření nebo přípustnost.","passportHelp":"Údaje aktuální relace","noFrames":"Žádné aktuální snímky FITS. Načtěte sérii FITS.","stale":"Předchozí výsledek FITS již není aktuální. Analyzujte znovu.","all":"Všechny snímky","eligible":"Přípustné podle systému","review":"Změřeno; zkontrolujte","unmeasured":"Nezměřeno / odmítnuto","frame":"Snímek","time":"Čas (jak zaznamenáno UTC/JD)","status":"Stav","reasons":"Uvedené důvody","metrics":"Uvedené hodnoty","view":"Zobrazit přesný snímek","unavailable":"Snímek nedostupný","previous":"Předchozí","next":"Další","page":"Strana","targetMismatch":"Vybraný cíl neodpovídá výsledku. Ověřte identitu.","noReason":"Důvod neuveden","unknown":"Neznámý","source":"Zdroj","target":"Vybraný cíl","verified":"Ověřen v katalogu","notVerified":"Neověřen","mode":"Režim","read":"Načteno","measured":"Změřeno","exportable":"Přípustné podle systému","gate":"Aktuální akce přípravy","blocked":"Blokováno / nedostupné","available":"Tlačítko aktivní; zkontrolujte","guard":"Varování kalibrace","active":"Aktivní","inactive":"Neaktivní","copy":"Kopírovat výsledek","copied":"Zkopírováno místně","manualCopy":"Vyberte a zkopírujte text ručně.","capture":"Zaznamenáno","filter":"Uvedené pásmo","reason":"Omezení zdroje","details":"Podrobnosti","noMatching":"Žádné snímky pro tento filtr.","selected":"Zobrazený snímek","noSource":"Žádný aktivní zdroj","sourceSummary":"Souhrnné CSV Seestar","sourceExtended":"Existující soubor AAVSO Extended","sourceDemo":"Vestavěný výukový příklad (nikoli pozorování)","title":"Výsledek a kontrola snímků"},"zh":{"triage":"逐帧检查","triageHelp":"查看实际 FITS 结果和质量原因。筛选仅改变列表，不改变测量或资格。","passportHelp":"当前会话信息","noFrames":"没有当前 FITS 帧。请先加载 FITS 序列。","stale":"先前 FITS 结果不再是当前结果。请重新分析。","all":"全部帧","eligible":"引擎判定合格","review":"已测量；待核查","unmeasured":"未测量 / 已拒绝","frame":"帧","time":"时间（记录的 UTC/JD）","status":"状态","reasons":"报告的原因","metrics":"报告的指标","view":"显示确切图像","unavailable":"图像不可用","previous":"上一页","next":"下一页","page":"页","targetMismatch":"选定目标与结果名称不同。请核实身份。","noReason":"未提供原因","unknown":"未知","source":"来源","target":"选定目标","verified":"已通过星表核实","notVerified":"未核实","mode":"模式","read":"已读取","measured":"已测量","exportable":"引擎判定合格","gate":"当前准备操作","blocked":"已阻止 / 不可用","available":"按钮可用；需核查","guard":"定标警告","active":"有效","inactive":"无效","copy":"复制结果摘要","copied":"已在本地复制","manualCopy":"请手动选择并复制下方文本。","capture":"记录时间","filter":"报告的波段","reason":"来源限制","details":"详情","noMatching":"没有符合此显示筛选条件的帧。","selected":"正在查看的帧","noSource":"无活动来源","sourceSummary":"Seestar 汇总 CSV","sourceExtended":"现有 AAVSO Extended 文件","sourceDemo":"内置学习示例（不是观测）","title":"结果与逐帧检查"},"ber":{"triage":"Asenqed n tugniwin","triageHelp":"Wali igmaḍ FITS d tmental n tɣara. Imzizdigen beddlen tabdart kan, mačči isektanen neɣ asireg.","passportHelp":"Isallen n tɣimit tamirant","noFrames":"Ulac tugniwin FITS timiranin. Sali azrir FITS.","stale":"Agmuḍ FITS aqbur mačči amiran. Ales tasleḍt.","all":"Akk tugniwin","eligible":"Yettwasireg s umsedday","review":"Yettwaktal; senqed","unmeasured":"Ur yettwaktal ara / yettwakkes","frame":"Tugna","time":"Akud (UTC/JD yettwaseklesen)","status":"Addad","reasons":"Timental yettwasekelsen","metrics":"Isektanen yettwasekelsen","view":"Sken tugna tusdidt","unavailable":"Ulac tugna","previous":"Ɣer deffir","next":"Ɣer zdat","page":"Asebter","targetMismatch":"Iswi yettwafernen yemgarad d ugmuḍ. Senqed asulay.","noReason":"Ulac sebba yettwabedren","unknown":"Ur yettwassen ara","source":"Aɣbalu","target":"Iswi yettwafernen","verified":"Yettwasenqed deg ukaram","notVerified":"Ur yettwasenqed ara","mode":"Askar","read":"Yettwaɣra","measured":"Yettwaktal","exportable":"Yettwasireg s umsedday","gate":"Tigawt n usewjed tamirant","blocked":"Yettusewḥel / ur yelli ara","available":"Taqeffalt tella; senqed","guard":"Alɣu n calibration","active":"Yermed","inactive":"Ur yermid ara","copy":"Nɣel agmuḍ","copied":"Yettwanɣel adigan","manualCopy":"Fren sakin nɣel aḍris s ufus.","capture":"Yettwasekles","filter":"Band yettwabedren","reason":"Tilist n uɣbalu","details":"Talqayt","noMatching":"Ulac tugniwin i umzizdeg-a.","selected":"Tugna yettwaskan","noSource":"Ulac aɣbalu urmid","sourceSummary":"CSV n Seestar s ugzul","sourceExtended":"Afaylu AAVSO Extended yellan","sourceDemo":"Amedya n ulmad usliɣ (mačči anagaw)","title":"Agmuḍ d usenqed n tugniwin"}};
const notMeasuredLabels={en:"Rejected / unmeasured",ru:"Отбраковано / без измерения",es:"Rechazados / sin medir",de:"Verworfen / nicht gemessen",fr:"Rejetées / non mesurées",cs:"Odmítnuto / nezměřeno",zh:"已拒绝 / 未测量",ber:"Yettwakkes / ur yettwaktal ara"};
for(const [locale,pack] of Object.entries(packs))pack.notMeasured=notMeasuredLabels[locale]||notMeasuredLabels.en;
const lang=()=>window.AstroLabUX?.lang?.()||"en";
const t=k=>(packs[lang()]||packs.en)[k]||packs.en[k]||k;
const mk=(tag,id,cls,parent)=>{const e=document.createElement(tag);if(id)e.id=id;if(cls)e.className=cls;if(parent)parent.append(e);return e;};
const put=(el,text)=>{if(el.textContent!==text)el.textContent=text;};
const num=v=>typeof v==="number"&&Number.isFinite(v);
const count=v=>Number.isInteger(v)&&v>=0?String(v):"—";
const notMeasuredCount=(read,measured)=>Number.isInteger(read)&&Number.isInteger(measured)&&read>=measured&&measured>=0?count(read-measured):"—";
const val=(v,n=2)=>num(v)?v.toFixed(n):"—";
const safeName=v=>typeof v==="string"&&v.length<=80&&/^[\p{L}\p{N}\s._+()'’\-\[\]:]*$/u.test(v)?v.trim()||"—":"—";
const safeCode=v=>typeof v==="string"&&/^[A-Z0-9_]{1,90}$/.test(v)?v:null;
const now=()=>window.getAstroLabScientificDatasetState?.()||{source:"unknown"};
const getFits=()=>window.AstroLabProFits?._getState?.();
const proMode=()=>document.body.classList.contains("astrolab-pro-fits");
const current=()=>{const ds=now(),s=getFits();const r=s?.result;if(r?.ok!==true||!Array.isArray(r.frames))return null;if(ds.source==="fits_pro")return {ds,s,r,stale:false};if(ds.source==="unknown"&&proMode()&&$("starid")?.value?.trim()&&r.meta?.object&&!mismatch(r))return {ds,s,r,stale:true};return null;};
const pageSize=25;
let pageNo=0,filterValue="all",lastKey="",lastResult=null;
const root=mk("section","uxExpResearchTools","uxexp-tools");root.hidden=true;
// One disclosure and one summary for the current result. The table below it
// is a display-only inspection of those same frames, not a second result.
const panel=mk("details","uxExpFrameReview","uxexp-card",root),panelSummary=mk("summary",null,null,panel);
panel.open=false;
const passport=mk("div","uxExpResultPassport","uxexp-result",panel);
const toolbar=mk("div",null,"uxexp-toolbar",passport),passportHelp=mk("p",null,"uxexp-help",toolbar);
const copy=mk("button","uxExpPassportCopy","uxexp-button uxexp-copy",toolbar);copy.type="button";
const facts=mk("dl","uxExpPassportFacts","uxexp-facts",passport);
const receipt=mk("textarea","uxExpPassportText","uxexp-receipt",passport);receipt.readOnly=true;receipt.rows=7;receipt.hidden=true;
const copyStatus=mk("p","uxExpCopyStatus","uxexp-help",passport);copyStatus.setAttribute("role","status");
const triage=mk("section","uxExpFrameDetails","uxexp-frames",panel);
const triageSummary=mk("h3",null,"uxexp-subheading",triage);
const triageHelp=mk("p",null,"uxexp-help",triage);
const triageNotice=mk("p","uxExpFrameNotice","uxexp-notice",triage);triageNotice.setAttribute("role","status");
const controls=mk("div",null,"uxexp-controls",triage),select=mk("select","uxExpFrameFilter",null,controls);
for(const value of ["all","eligible","review","unmeasured"]){const opt=mk("option",null,null,select);opt.value=value;}
const pager=mk("div",null,"uxexp-pager",controls),prev=mk("button","uxExpFramePrev","uxexp-button",pager),pageLabel=mk("span",null,null,pager),next=mk("button","uxExpFrameNext","uxexp-button",pager);
prev.type=next.type="button";
const listWrap=mk("div","uxExpFrameTableWrap","uxexp-table-wrap",triage),table=mk("table","uxExpFrameTable","uxexp-table",listWrap),thead=mk("thead",null,null,table),headRow=mk("tr",null,null,thead),tbody=mk("tbody",null,null,table);
const cols=["frame","time","status","reasons","metrics","view"];
for(const k of cols){const th=mk("th",null,null,headRow);th.scope="col";th.dataset.expText=k;}
const reply=mk("p","uxExpFrameViewStatus","uxexp-help",triage);reply.setAttribute("role","status");
function measured(f){return f?.rejected===false&&num(f.mag)&&num(f.jd_mid);}
function frameStatus(f){if(f?.aavso_eligible===true)return "eligible";if(measured(f))return "review";if(f?.rejected===true||f?.mag==null||f?.jd_mid==null)return "unmeasured";return "unknown";}
const reasons=f=>[...new Set(["reject_reasons","export_blockers","export_reasons"].flatMap(k=>Array.isArray(f?.[k])?f[k]:[]).map(safeCode).filter(Boolean))];
function reasonText(code){try { return typeof proReason==="function"?proReason(code):t("unknown"); }catch{return t("unknown");}}
function timeText(f){const d=f?.date_obs;if(typeof d==="string"&&/^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?$/.test(d))return d;return num(f?.jd_mid)?"JD "+val(f.jd_mid,6):"—";}
const mismatch=r=>{const selected=$("starid")?.value||"",name=String(r?.meta?.object||"").replace(/ \[LAB\/unverified\]$/,"");return !!selected&&!!name&&!(window.AstroLabCore?.areSameStar?.(selected,name)??selected===name);};
function showFrame(snapshot,f,ordinal){
 const cur=current();if(!cur||cur.ds.generation!==snapshot.ds.generation||cur.r!==snapshot.r||!cur.r.frames.includes(f)){put(reply,t("stale"));render(true);return;}
 const index=cur.s.previewFrames.indexOf(f);
 if(index<0||!f.preview_jpeg){put(reply,t("unavailable"));return;}
 // Exact object identity from the original renderer (not filename or nearest
 // timestamp). Even an excluded frame can be viewed without making it eligible.
 window.AstroLabProFits.stopAnimation();window.AstroLabProFits.drawFrame(index);
 put(reply,t("selected")+" "+ordinal);
 $("proFitsPlayerBox")?.scrollIntoView({block:"start",behavior:"auto"});
}
function cell(tr,txt){const td=mk("td",null,null,tr);td.textContent=txt;return td;}
function renderTriage(cur){
 triageSummary.textContent=t("triage");triageHelp.textContent=t("triageHelp");
 select.setAttribute("aria-label",t("status"));
 for(const opt of select.options)opt.textContent=t(opt.value);
 prev.textContent=t("previous");next.textContent=t("next");
 for(const th of headRow.children)th.textContent=t(th.dataset.expText);
 tbody.replaceChildren();
 const r=cur?.r;
 const stale=!cur&&!!getFits()?.result?.ok;
 triageNotice.textContent=cur?.stale?t("stale"):!cur?t(stale?"stale":"noFrames"):"";
 triageNotice.hidden=!triageNotice.textContent;
 controls.hidden=listWrap.hidden=!cur;
 if(!cur){pageLabel.textContent="";return;}
 const rows=r.frames.map((f,i)=>({f,i})).filter(({f})=>filterValue==="all"||frameStatus(f)===filterValue);
 const pages=Math.max(1,Math.ceil(rows.length/pageSize));pageNo=Math.min(pageNo,pages-1);
 prev.disabled=pageNo===0;next.disabled=pageNo>=pages-1;pageLabel.textContent=t("page")+" "+(pageNo+1)+" / "+pages+" · "+rows.length;
 if(!rows.length){const tr=mk("tr",null,null,tbody);const td=cell(tr,t("noMatching"));td.colSpan=cols.length;}
 for(const {f,i} of rows.slice(pageNo*pageSize,(pageNo+1)*pageSize)){
   const tr=mk("tr",null,null,tbody);tr.dataset.expFrameOrdinal=String(i+1);
   cell(tr,String(i+1));cell(tr,timeText(f));
   const state=frameStatus(f),st=cell(tr,t(state));st.className="uxexp-status uxexp-"+state;
   const td=cell(tr,""),rr=reasons(f);
   if(rr.length){const desc=mk("details",null,"uxexp-reasons",td),sum=mk("summary",null,null,desc);sum.textContent=reasonText(rr[0])+(rr.length>1?" (+"+(rr.length-1)+")":"");const ul=mk("ul",null,null,desc);for(const code of rr){const li=mk("li",null,null,ul);li.textContent=reasonText(code)+" ["+code+"]";}}
   else td.textContent=t("noReason");
   const metric=cell(tr,"SNR "+val(f.snr,1)+" · MERR "+val(f.merr,3)+" · ADU "+val(f.peak_adu,0)+" · FWHM "+val(f.fwhm_arcsec,2)+"″");metric.className="uxexp-metrics";
   const c=cell(tr,""),b=mk("button",null,"uxexp-button uxexp-frame-view",c);b.type="button";b.dataset.expFrame=String(i+1);b.disabled=cur.s.previewFrames.indexOf(f)<0||!f.preview_jpeg;b.textContent=t(b.disabled?"unavailable":"view");b.addEventListener("click",()=>showFrame(cur,f,i+1));
 }
}
function sourceName(source){return source==="fits_pro"?"FITS (PRO)":source==="seestar_per_frame"?"Seestar CSV (_sub)":source==="summary"?t("sourceSummary"):source==="existing_extended"?t("sourceExtended"):source==="demo"?t("sourceDemo"):source==="unknown"?t("noSource"):t("unknown");}
function receiptFacts(cur,ds){
 const selected=safeName($("starid")?.value),verified=window.getAstroLabVerifiedTarget?.();
 const mode=$("astrolabModeSwitch")?.querySelector('[aria-selected="true"]')?.textContent?.trim()||t("unknown");
 const r=cur?.r;
 const btn=$(proMode()?"btnProDirectConvertAavso":"btnConvert");
 const guard=window.AstroLabCalibrationGuard?.isLocked?.();
 const csv=ds.source==="seestar_per_frame"?ds.csvReview:null;
 const read=r?(r.frames_read??r.frames_processed):csv?.read, measured=r?(r.frames_measured??r.frames_accepted):csv?.measured;
 const csvLabels={en:["TG (CSV export band)","Awaiting validation","Not applicable in Lab"],ru:["TG (полоса CSV-экспорта)","Ожидает проверки","Не применяется в Лаборатории"],es:["TG (banda de exportación CSV)","Pendiente de validación","No aplicable en el laboratorio"],de:["TG (CSV-Exportband)","Prüfung ausstehend","Im Labor nicht anwendbar"],fr:["TG (bande d’export CSV)","En attente de validation","Sans objet dans le laboratoire"],cs:["TG (pásmo exportu CSV)","Čeká na ověření","V laboratoři se nepoužívá"],zh:["TG（CSV 导出波段）","等待验证","实验室模式不适用"],ber:["TG (band n usifeḍ CSV)","Aṛǧu n usenqed","Lab only"]};
 const csvText=csvLabels[lang()]||csvLabels.en;
 const bands=r?[...new Set(r.frames.map(f=>safeCode(f.filter)).filter(Boolean))].join(", "):csv?csvText[0]:"—";
 const reason=safeCode(ds.blockReason);
 const reasonLabel=reason?(window.AstroLabUX?.text?.(reason)||reason)+" ["+reason+"]":"—";
 return [
 ["source",cur?.stale?sourceName("fits_pro")+" · "+t("stale"):sourceName(ds.source)],["target",selected+" · "+t(verified?.verified===true?"verified":"notVerified")],["mode",mode],
 ["read",count(read)],["measured",count(measured)],["notMeasured",notMeasuredCount(read,measured)],["exportable",r?count(r.exportable_count):csv?(document.body.classList.contains("astrolab-lab-only")?csvText[2]:csv.exportable===null?csvText[1]:count(csv.exportable)):"—"],
 ["filter",bands||"—"],["gate",btn&&!btn.disabled&&ds.source!=="unknown"?t("available"):t("blocked")],
 ["reason",reasonLabel],["guard",typeof guard==="boolean"?t(guard?"active":"inactive"):t("unknown")]
 ];
}
function renderPassport(cur,ds){
 passportHelp.textContent=cur?.stale?t("stale"):t("passportHelp");
 copy.textContent=t("copy");receipt.setAttribute("aria-label",t("title"));facts.replaceChildren();
 const rows=receiptFacts(cur,ds);
 if(cur&&mismatch(cur.r))rows.push(["targetMismatch",safeName(cur.r.meta?.object)]);
 for(const [k,v] of rows){const row=mk("div",null,["read","measured","notMeasured","exportable"].includes(k)?"uxexp-stat":"",facts);row.dataset.reviewFact=k;mk("dt",null,null,row).textContent=t(k);mk("dd",null,null,row).textContent=v;}
 receipt.value="AstroLab"+(buildVersion?" "+buildVersion:"")+" · "+t("title")+"\n"+t("capture")+": "+new Date().toISOString()+"\n"+rows.map(([k,v])=>t(k)+": "+v).join("\n");
}
function routeVisibility(){
 const route=shell.currentRoute,stage=session.currentStep;
 const visible=route==="fits"&&proMode()||route==="session"&&(stage===2||stage===4);
 const host=route==="session"&&stage===2?($("uxRoute-session")?.querySelector(".right-col")||$("uxRoute-session")):$(route==="fits"?"uxRoute-fits":"uxRoute-session");
 if(visible&&host&&root.parentNode!==host)host.append(root);
 root.hidden=!visible;
 triage.hidden=!(proMode()&&(route==="fits"||stage===2));
}
function render(force=false){
 routeVisibility();put(panelSummary,t("title"));const ds=now(),cur=current();
 const key=[ds.source,ds.generation,ds.blockReason,ds.csvReview?.read,ds.csvReview?.measured,ds.csvReview?.exportable,lang(),shell.currentRoute,session.currentStep,$("starid")?.value,proMode(),document.body.classList.contains("astrolab-lab-only"),$("btnConvert")?.disabled,$("btnProDirectConvertAavso")?.disabled,window.AstroLabCalibrationGuard?.isLocked?.()].join("|");
 if(!force&&key===lastKey&&cur?.r===lastResult)return;
 if(cur?.r!==lastResult){pageNo=0;filterValue="all";select.value=filterValue;reply.textContent="";}
 lastKey=key;lastResult=cur?.r;
 if(!root.hidden&&panel.open){renderPassport(cur,ds);if(!triage.hidden)renderTriage(cur);}
}
panel.addEventListener("toggle",()=>render(true));
select.addEventListener("change",()=>{filterValue=select.value;pageNo=0;render(true);});
prev.addEventListener("click",()=>{pageNo=Math.max(0,pageNo-1);render(true);});next.addEventListener("click",()=>{pageNo++;render(true);});
copy.addEventListener("click",async()=>{renderPassport(current(),now());try{await navigator.clipboard.writeText(receipt.value);receipt.hidden=true;put(copyStatus,t("copied"));}catch{receipt.hidden=false;receipt.focus();receipt.select();put(copyStatus,t("manualCopy"));}});
let timer=0;const queue=()=>{if(!timer)timer=requestAnimationFrame(()=>{timer=0;render();});};
window.addEventListener("astrolab:routechange",queue);
document.addEventListener("input",e=>{if(e.target?.id==="starid")queue();});
document.addEventListener("change",queue);
new MutationObserver(queue).observe(app,{attributes:true,attributeFilter:["data-ux-route","data-uxsw-step"]});
new MutationObserver(queue).observe(document.documentElement,{attributes:true,attributeFilter:["lang"]});
new MutationObserver(queue).observe(document.body,{attributes:true,attributeFilter:["class"]});
for(const id of ["proFitsStatusBanner","previewStatus","csvModePipelineBadge","btnConvert","btnProDirectConvertAavso","convertLockReasonBanner","calibrationGuardInlineBanner"]){const node=$(id);if(node)new MutationObserver(queue).observe(node,{attributes:true,attributeFilter:["disabled","style"],childList:true,subtree:true,characterData:true});}
render(true);
window.AstroLabUXResultReview=Object.freeze({refresh:()=>render(true)});
})();
