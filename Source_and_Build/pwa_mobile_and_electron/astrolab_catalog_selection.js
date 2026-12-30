/* AstroLab FITS catalogue selection — presentation and verified-selection requests only.
 * Native photometry owns star identity, quality, T/C/K assignments and export eligibility.
 * Never derive identity or sky coordinates from a catalogue name or apparent pixel proximity. */
(function installCatalogueSelection(){
  'use strict';
  const $=id=>document.getElementById(id);
  const texts={
    en:['Catalogue stars','Automatic selection','Manual selection','Target','Comparison','Check star','Catalogue V','Measured','Position verified','Not found / unverified','Saturated','Not measured in this frame','Good frames','Complete T/C/K set','Replace check star (K)','Choose a verified candidate','Recalculate','Use automatic K','A comparison star chosen as K is removed from the comparison set; the native engine recalculates the entire set.','No independent suitable candidate','Previous result — recalculate','Catalogue selection unavailable','Insufficient suitable stars for this series','Requested K rejected — select another or use automatic K','No independently verified field solution','Selected','Candidate','Comparison star — will recalculate','Not suitable','Chart','RA / Dec (J2000)','Quality','The listed stars are real measurements in this series; V is a catalogue value, not measured TG. Click a verified star to centre it in the large viewer.','Measured preview — unreliable','No verified current catalogue selection','Frame','Not selected','Quality too low','Too near target','Ambiguous association','Blended catalogue position','Insufficient series coverage','Fixed set incomplete','No measured position','Measured values are not an export approval.','Choose a different verified star or return to automatic selection.','Check star request rejected','Recalculating…'],
    ru:['Звёзды по каталогу','Автоматический выбор','Ручной выбор','Целевая','Опорная','Контрольная','Каталог V','Измерено','Положение подтверждено','Не найдена или не подтверждена','Пересвет','В этом кадре не измерена','Качественные кадры','Полный набор T/C/K','Заменить контрольную (K)','Выберите проверенную звезду','Пересчитать','Автоматический выбор K','Если опорная звезда выбрана как K, она исключается из опорного набора. Программа заново рассчитывает весь набор.','Нет подходящей независимой звезды','Предыдущий результат — пересчитайте данные','Каталожный выбор недоступен','Недостаточно подходящих звёзд для этой серии','Запрошенная K отклонена — выберите другую или верните автоматический выбор','Нет независимой координатной привязки кадра','Выбрана','Кандидат','Опорная — будет выполнен пересчёт','Не подходит','Карта','RA / Dec (J2000)','Качество','Здесь реальные измерения звёзд этой серии. V — значение каталога, не измерение TG. Нажмите на подтверждённую звезду, чтобы найти её в крупном просмотре.','Предварительный блеск ненадёжен','Нет подтверждённого каталожного выбора для текущей серии','Кадр','Не выбрана','Низкое качество','Слишком близко к цели','Неоднозначное совпадение','Соседние звёзды сливаются','Недостаточное покрытие серии','Неполный фиксированный набор','Нет измеренного положения','Измерение не означает разрешение экспорта.','Выберите другую проверенную звезду или верните авто.','Контрольная звезда не принята','Пересчёт…'],
    de:['Katalogsterne','Automatische Auswahl','Manuelle Auswahl','Ziel','Vergleich','Kontrollstern','Katalog V','Gemessen','Position bestätigt','Nicht gefunden / ungeprüft','Gesättigt','Im Bild nicht gemessen','Gute Bilder','Vollständiger T/C/K-Satz','Kontrollstern (K) ersetzen','Geprüften Kandidaten wählen','Neu berechnen','Automatisches K','Ein als K gewählter Vergleichsstern wird aus dem Vergleichssatz entfernt; die Engine berechnet den gesamten Satz neu.','Kein unabhängiger geeigneter Kandidat','Vorheriges Ergebnis — neu berechnen','Katalogauswahl nicht verfügbar','Zu wenige geeignete Sterne in dieser Serie','Gewünschtes K abgelehnt — anderes wählen oder automatisch zurücksetzen','Keine unabhängig geprüfte Feldlösung','Ausgewählt','Kandidat','Vergleichsstern — Neuberechnung','Ungeeignet','Karte','RA / Dec (J2000)','Qualität','Reale Messungen dieser Serie. V ist ein Katalogwert, nicht gemessenes TG. Geprüften Stern anklicken, um ihn groß zu zentrieren.','Unzuverlässige Vorschaumessung','Keine geprüfte aktuelle Katalogauswahl','Bild','Nicht ausgewählt','Geringe Qualität','Zu nah am Ziel','Uneindeutige Zuordnung','Verschmolzene Katalogposition','Zu wenig Serienabdeckung','Fester Satz unvollständig','Keine gemessene Position','Messungen sind keine Exportfreigabe.','Anderen geprüften Stern wählen oder automatische Auswahl verwenden.','Kontrollstern abgelehnt','Berechnung…'],
    es:['Estrellas de catálogo','Selección automática','Selección manual','Objetivo','Comparación','Estrella de control','Catálogo V','Medido','Posición verificada','No encontrada / sin verificar','Saturada','No medida en este cuadro','Cuadros válidos','Conjunto T/C/K completo','Cambiar estrella de control (K)','Elegir candidata verificada','Recalcular','Usar K automática','Si se elige una comparación como K, se retira del conjunto y se recalcula todo el conjunto.','Sin candidata independiente adecuada','Resultado anterior — recalcular','Selección de catálogo no disponible','Estrellas adecuadas insuficientes para la serie','K solicitada rechazada — elija otra o vuelva a automático','Sin solución de campo verificada independientemente','Seleccionada','Candidata','Comparación — se recalculará','No adecuada','Carta','RA / Dec (J2000)','Calidad','Mediciones reales de esta serie. V es del catálogo, no TG medido. Pulse una estrella verificada para centrarla en el visor grande.','Medición de vista previa no fiable','Sin selección de catálogo actual verificada','Cuadro','No seleccionada','Calidad baja','Demasiado cerca del objetivo','Asociación ambigua','Posición mezclada','Cobertura insuficiente','Conjunto fijo incompleto','Sin posición medida','Las mediciones no autorizan la exportación.','Elija otra estrella verificada o la selección automática.','Estrella de control rechazada','Recalculando…'],
    fr:['Étoiles du catalogue','Sélection automatique','Sélection manuelle','Cible','Comparaison','Étoile de contrôle','Catalogue V','Mesuré','Position vérifiée','Introuvable / non vérifiée','Saturée','Non mesurée sur cette image','Images valides','Ensemble T/C/K complet','Remplacer l’étoile de contrôle (K)','Choisir une candidate vérifiée','Recalculer','Utiliser K automatique','Une comparaison choisie comme K est retirée de l’ensemble ; le moteur recalcule tout l’ensemble.','Aucune candidate indépendante adaptée','Résultat précédent — recalculer','Sélection du catalogue indisponible','Pas assez d’étoiles adaptées pour la série','K demandée rejetée — choisir une autre ou rétablir automatique','Aucune solution du champ vérifiée indépendamment','Sélectionnée','Candidate','Comparaison — recalcul nécessaire','Inadaptée','Carte','RA / Dec (J2000)','Qualité','Mesures réelles de cette série. V est une valeur de catalogue, pas le TG mesuré. Cliquez une étoile vérifiée pour la centrer dans le grand aperçu.','Mesure provisoire non fiable','Aucune sélection de catalogue actuelle vérifiée','Image','Non sélectionnée','Qualité faible','Trop proche de la cible','Association ambiguë','Position de catalogue mélangée','Couverture insuffisante de la série','Ensemble fixe incomplet','Aucune position mesurée','Une mesure ne constitue pas un accord d’export.','Choisir une autre étoile vérifiée ou revenir à l’automatique.','Étoile de contrôle rejetée','Recalcul…'],
    zh:['星表恒星','自动选择','手动选择','目标星','比较星','检验星','星表 V','实测','位置已验证','未找到或未验证','过曝','本帧未测量','有效帧','完整 T/C/K 组合','更换检验星 (K)','选择已验证候选星','重新计算','恢复自动 K','若将比较星选为 K，则从比较星组中移除并重新计算整个组合。','没有合适的独立候选星','上次结果 — 请重新计算','星表选择不可用','此序列缺少合适的恒星','所选 K 被拒绝 — 请选择其他恒星或恢复自动','没有独立验证的星场解算','已选择','候选星','比较星 — 将重新计算','不合适','星图','RA / Dec (J2000)','质量','列表是本序列中的真实测量。V 为星表值，不是测得的 TG。点击已验证恒星，在大图中居中。','预览测量不可靠','没有已验证的当前星表选择','帧','未选择','质量过低','离目标太近','匹配不明确','星表位置混叠','序列覆盖不足','固定组合不完整','没有实测位置','测量不代表允许导出。','选择另一颗已验证恒星或恢复自动选择。','检验星被拒绝','重新计算中…'],
    cs:['Katalogové hvězdy','Automatický výběr','Ruční výběr','Cíl','Srovnávací','Kontrolní hvězda','Katalog V','Změřeno','Poloha ověřena','Nenalezena / neověřena','Přesycena','Na tomto snímku nezměřena','Kvalitní snímky','Úplná sada T/C/K','Vyměnit kontrolní hvězdu (K)','Vyberte ověřenou kandidátku','Přepočítat','Automatická K','Srovnávací hvězda zvolená jako K se vyřadí ze sady a celá sada se znovu vypočítá.','Žádná vhodná nezávislá kandidátka','Předchozí výsledek — přepočítejte','Katalogový výběr nedostupný','Pro sérii je málo vhodných hvězd','Požadovaná K odmítnuta — vyberte jinou nebo automatickou','Chybí nezávisle ověřené řešení pole','Vybrána','Kandidátka','Srovnávací — přepočítá se','Nevhodná','Mapa','RA / Dec (J2000)','Kvalita','Skutečná měření této série. V je katalogová hodnota, ne změřené TG. Kliknutím na ověřenou hvězdu ji vystředíte ve velkém náhledu.','Nespolehlivé náhledové měření','Chybí aktuální ověřený katalogový výběr','Snímek','Nevybrána','Nízká kvalita','Příliš blízko cíle','Nejednoznačné přiřazení','Smíšená katalogová poloha','Nedostatečné pokrytí série','Neúplná pevná sada','Chybí změřená poloha','Měření neznamená povolení exportu.','Vyberte jinou ověřenou hvězdu nebo automatický výběr.','Kontrolní hvězda odmítnuta','Přepočítávání…']
  };
  // The existing Berber locale has no reviewed translation for this new scientific UI.
  // Label the fallback transparently rather than claim that machine terms are translated.
  const lang=()=>String(window.AstroLabUX?.lang?.()||document.documentElement.lang||'en').toLowerCase().split('-')[0];
  const T=i=>(texts[({cz:'cs',be:'ber'}[lang()]||lang())]||texts.en)[i]||'';
  const more={en:['Outside field','Independent check repeatability not yet established','Calculated','preview error (lower bound)'],ru:['За пределами кадра','Повторяемость контрольной звезды пока не подтверждена','Рассчитано','предварительная погрешность (нижняя граница)'],de:['Außerhalb des Feldes','Wiederholbarkeit des Kontrollsterns noch nicht bestätigt','Berechnet','vorläufiger Fehler (Untergrenze)'],es:['Fuera del campo','Repetibilidad de la estrella de control aún no confirmada','Calculado','error provisional (límite inferior)'],fr:['Hors champ','Répétabilité de l’étoile de contrôle non confirmée','Calculé','erreur provisoire (borne inférieure)'],zh:['超出视场','尚未确认检验星的重复性','计算值','预览误差（下限）'],cs:['Mimo pole','Opakovatelnost kontrolní hvězdy dosud nepotvrzena','Vypočteno','předběžná chyba (dolní mez)']};
  const M=i=>(more[lang()]||more.en)[i];
  const correctionCopy={"en":["No independent K until the field is verified. Check internet and retry, or use a clear unsaturated series.","Remove check star (K)","K removed; recalculate","Relative brightness Δm"],"ru":["Без подтверждённой привязки поля независимая K недоступна. Проверьте интернет и повторите расчёт или выберите более чёткую серию без пересвета.","Удалить контрольную (K)","K удалена; пересчитайте серию","Относительный блеск Δm"],"de":["Ohne geprüftes Feld kein unabhängiges K. Internet prüfen und neu berechnen oder eine klare ungesättigte Serie wählen.","Kontrollstern (K) entfernen","K entfernt; neu berechnen","Relative Helligkeit Δm"],"es":["Sin campo verificado no hay K independiente. Compruebe internet y repita el cálculo o elija una serie nítida sin saturación.","Quitar estrella de control (K)","K retirada; vuelva a calcular","Brillo relativo Δm"],"fr":["Pas de K indépendante sans champ vérifié. Vérifiez internet et recalculez ou choisissez une série nette non saturée.","Retirer l’étoile de contrôle (K)","K retirée ; recalculer","Éclat relatif Δm"],"cs":["Bez ověřeného pole není nezávislá K. Zkontrolujte internet a přepočítejte nebo zvolte ostrou nepřesycenou sérii.","Odstranit kontrolní hvězdu (K)","K odstraněna; přepočítejte","Relativní jasnost Δm"],"zh":["星场未经验证时不能选出独立 K 星。请检查网络并重新计算，或选择清晰且未过曝的序列。","删除检验星 (K)","已删除 K；请重新计算","相对亮度 Δm"],"ber":["No independent K until the field is verified. Check internet and retry, or use a clear unsaturated series.","Remove check star (K)","K removed; recalculate","Relative brightness Δm"]};
  const R=i=>(correctionCopy[lang()]||correctionCopy.en)[i];
  const reasonLabel=r=>({SATURATED:10,LOW_SNR:37,NEAR_TARGET:38,AMBIGUOUS_IMAGE_ASSOCIATION:39,BLENDED_CATALOGUE_POSITION:40,MISSING_MEASUREMENT:43,NO_VERIFIED_GEOMETRY:24,LOW_SERIES_COVERAGE:41,FIXED_SET_INCOMPLETE:42,NONE:null}[r]);
  const reasonText=r=>{if(r==='OUTSIDE_FIELD')return M(0);const code=reasonLabel(r);return code!=null?T(code):r&&r!=='NONE'?String(r):'';};
  const finite=x=>typeof x==='number'&&Number.isFinite(x);
  const point=q=>q&&finite(q.nx)&&finite(q.ny)&&q.nx>=0&&q.nx<=1&&q.ny>=0&&q.ny<=1;
  const idOf=q=>String(q?.id||q?.auid||'');
  const keyOf=(role,id)=>role+'\u0000'+id;
  const safeName=x=>String(x||'').trim();
  const fmt=(v,n=3)=>finite(v)?v.toFixed(n):'—';
  const ratio=(n,d)=>Number.isInteger(n)&&Number.isInteger(d)&&d>0?`${n}/${d}`:'—';
  const colors={T:'#38bdf8',C:'#10b981',K:'#f59e0b'};
  const create=(tag,cls,txt)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(txt!=null)e.textContent=txt;return e;};
  const codeOf=role=>role==='T'?3:role==='K'?5:4;
  const measuredCandidate=q=>point(q)&&q&&!['AMBIGUOUS_IMAGE_ASSOCIATION','BLENDED_CATALOGUE_POSITION','MISSING_MEASUREMENT','NO_VERIFIED_GEOMETRY'].includes(q.reason)&&(['comparison','check','eligible','rejected'].includes(q.status))&&((finite(q.peak_adu)&&q.peak_adu>0)||(finite(q.snr)&&q.snr>0));
  function positionFor(frame,role,id){
    if(!frame)return null;
    if(role==='T'){
      const marker=(frame.overlay_stars||[]).find(q=>q.role==='target'&&q.identity_verified===true&&point(q));
      if(frame.identity_verified===true&&marker&&(idOf(marker)===id||marker.name===id||frame.target_id===id))return marker;
      const q=frame.target_location;
      return frame.identity_verified===true&&frame.target_id===id&&['found','saturated'].includes(q?.state)&&point(q)?q:null;
    }
    if(!id)return null;
    const marker=(frame.overlay_stars||[]).find(q=>idOf(q)===id&&q.identity_verified===true&&point(q));
    if(marker)return marker;
    const candidate=(frame.catalogue_candidates||[]).find(q=>idOf(q)===id&&measuredCandidate(q));
    return candidate||null;
  }
  function selectedRows(result,frame){
    if(!result?.ok)return [];
    const a=result.auto_selection;
    const targetMarker=(frame?.overlay_stars||[]).find(q=>q.role==='target'&&q.identity_verified===true);
    const targetId=safeName(frame?.target_id||targetMarker?.id||result.meta?.object).replace(/ \[LAB\/unverified\]$/,'');
    const targetCoords=frame?.identity_verified===true?{ra_deg:frame.target_ra_deg??targetMarker?.ra_deg,dec_deg:frame.target_dec_deg??targetMarker?.dec_deg}:{};
    const rows=[{role:'T',id:targetId,display:targetId||T(36),catalog:targetMarker&&targetMarker.identity_verified===true?targetMarker:null,coords:targetCoords}];
    // In automatic mode this list is the actual fixed series selection returned
    // by native code, even when a selected identity is absent in one frame.
    const ids=Array.isArray(a?.comparison_ids)?a.comparison_ids:(frame?.comparisons||[]).map(idOf).filter(Boolean);
    const check=a?.enabled===true?String(a.check_id||''):idOf(frame?.check);
    const lookup=id=>a?.candidates?.find(q=>idOf(q)===id)||[...(frame?.comparisons||[]),frame?.check].find(q=>idOf(q)===id)||null;
    [...new Set(ids.map(String).filter(Boolean))].forEach((id,i)=>rows.push({role:'C'+(i+1),id,display:id,catalog:lookup(id),coords:lookup(id)}));
    rows.push({role:'K',id:check,display:check||T(36),catalog:lookup(check),coords:lookup(check)});
    return rows;
  }
  const selectable=q=>q&&typeof q.id==='string'&&q.id.trim()&&['comparison','eligible','check'].includes(q.status)&&Number.isInteger(q.quality_frames)&&q.quality_frames>0;
  let snapshot=null,focused=null;const panels=new Map();
  const bridge=()=>window.AstroLabProFits;
  function installStyles(){if($('proCatalogSelectionStyles'))return;const s=create('style');s.id='proCatalogSelectionStyles';s.textContent=`
    .pro-cat-selection{border:1px solid var(--ios-border,#294458);border-radius:8px;background:var(--ios-bg-card,#162133);color:var(--ios-text-primary,#e2e8f0);min-width:0;margin:6px 0;box-sizing:border-box;font-size:12px;line-height:1.45;overflow:hidden}
    .pro-cat-selection[hidden]{display:none!important}.pro-cat-selection>summary{cursor:pointer;display:flex;align-items:center;justify-content:space-between;gap:6px;padding:8px 10px;font-weight:700;list-style-position:inside;overflow-wrap:anywhere;flex-wrap:wrap}.pro-cat-selection>summary:focus-visible,.pro-cat-selection button:focus-visible,.pro-cat-selection select:focus-visible{outline:2px solid #38bdf8;outline-offset:1px}
    .pro-cat-selection-body{padding:0 10px 10px;display:grid;gap:7px;min-width:0}.pro-cat-selection p{margin:0;overflow-wrap:anywhere}.pro-cat-summary{color:var(--ios-text-secondary,#bac9d9)}.pro-cat-warning{color:var(--ios-yellow,#fcd34d);font-weight:600}.pro-cat-selection .pro-cat-rows{display:grid;gap:5px;max-height:230px;overflow:auto;scrollbar-width:thin;scrollbar-color:#65849e transparent;scrollbar-gutter:stable;padding:2px;min-width:0}
    .pro-cat-row{background:rgba(127,149,174,.08);border:1px solid var(--ios-border,#30485d);border-radius:6px;padding:6px 8px;display:grid;gap:3px;box-sizing:border-box;min-width:0;font:inherit;color:inherit;text-align:left;width:100%;caret-color:auto;cursor:pointer;white-space:normal!important;text-transform:none!important;letter-spacing:normal!important;line-height:1.35!important}.pro-cat-row[disabled]{opacity:.85;cursor:default}.pro-cat-row[aria-pressed=true]{border-color:#f8df7c;box-shadow:inset 0 0 0 1px #f8df7c}.pro-cat-row-top,.pro-cat-row-data{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:center;min-width:0;overflow-wrap:anywhere}.pro-cat-row-data{font-size:11px;color:var(--ios-text-secondary,#bac9d9)}.pro-cat-role{font-weight:800;border-left:3px solid var(--role-color,#38bdf8);padding-left:6px}.pro-cat-id{font-family:var(--font-mono,monospace);word-break:normal;overflow-wrap:anywhere}.pro-cat-status{font-size:11px;font-weight:600;color:var(--ios-text-primary,#e2e8f0)}.pro-cat-status[data-warning=true]{color:var(--ios-yellow,#fcd34d)}
    .pro-cat-kbox{display:grid;gap:5px;min-width:0;border-top:1px solid var(--ios-border,#30485d);padding-top:6px}.pro-cat-kactions{display:flex;flex-wrap:wrap;gap:6px;min-width:0}.pro-cat-kactions>select{flex:1 1 190px;width:auto!important;min-width:0!important;max-width:100%;font-size:12px!important}.pro-cat-kactions>button{width:auto!important;max-width:100%;white-space:normal!important;line-height:1.3!important;flex:0 1 auto;padding:5px 8px!important}.pro-cat-kbox[hidden]{display:none!important}
    #proCatalogStarsFull{flex:0 0 auto;max-height:36vh;overflow:auto;align-self:stretch}#proCatalogStarsFull .pro-cat-rows{grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr));max-height:150px}#proCatalogStarsFull>summary{position:sticky;top:0;background:var(--ios-bg-card,#162133);z-index:1}#proCatalogStarsFull .pro-cat-selection-body{padding-bottom:7px}
    @media(max-width:1500px){#proCatalogStarsFull{max-height:36vh}#proCatalogStarsFull .pro-cat-rows{max-height:110px}}
    @media(max-width:1100px){#proCatalogStarsFull{max-height:35vh}#proCatalogStarsFull .pro-cat-rows{max-height:100px}#proCatalogStarsMini .pro-cat-rows{max-height:215px}}
  `;document.head.append(s);}
  function makePanel(suffix,host){
    const panel=create('details','pro-cat-selection');panel.id='proCatalogStars'+suffix;panel.open=suffix==='Mini';panel.hidden=true;
    const summary=create('summary'),title=create('span',null),coverage=create('span','pro-cat-summary');summary.append(title,coverage);
    const body=create('div','pro-cat-selection-body'),desc=create('p','pro-cat-summary'),status=create('p','pro-cat-warning'),rows=create('div','pro-cat-rows');status.setAttribute('role','status');
    const box=create('div','pro-cat-kbox'),heading=create('strong'),actions=create('div','pro-cat-kactions'),select=create('select','ios-select');select.id='proCatalogCheckSelect'+suffix;
    const replace=create('button','ios-btn tiny'),reset=create('button','ios-btn secondary tiny');replace.type=reset.type='button';replace.id='btnProCatalogReplaceK'+suffix;reset.id='btnProCatalogAutomaticK'+suffix;
    const guide=create('p','pro-cat-summary');guide.id='proCatalogKGuide'+suffix;select.setAttribute('aria-describedby',guide.id);actions.append(select,replace,reset);box.append(heading,actions,guide);if(suffix==='Full')body.append(desc,status,box,rows);else body.append(desc,status,rows,box);panel.append(summary,body);
    if(suffix==='Mini')host.append(panel);else host.insertBefore(panel,host.querySelector(':scope > .pro-fits-player-bar')||null);
    const remove=create("button","ios-btn secondary tiny");remove.id="btnProCatalogRemoveK"+suffix;remove.type="button";remove.style.cssText="width:auto;padding:5px 9px";body.append(remove);
    const p={panel,title,coverage,desc,status,rows,box,heading,select,replace,reset,guide,remove,lastKey:null,rowNodes:new Map(),optionsKey:null};
    remove.addEventListener("click",()=>bridge()?.removeSelectedCheck?.());
    replace.addEventListener('click',()=>{const id=select.value;if(!id)return;bridge()?.replaceCatalogueCheck?.(id);});
    reset.addEventListener('click',()=>bridge()?.replaceCatalogueCheck?.(null));
    select.addEventListener('change',()=>{const q=snapshot?.result?.auto_selection?.candidates?.find(c=>c.id===select.value);updateActions(p,q);});
    panel.addEventListener('toggle',()=>{if(panel.open&&snapshot)refresh(snapshot);});
    panels.set(suffix,p);return p;
  }
  function ensure(){installStyles();if(!panels.has('Mini')&&$('proFitsPlayerBox'))makePanel('Mini',$('proFitsPlayerBox'));const full=$('proFitsLightboxCanvas')?.closest('.pro-fits-lightbox-dialog');if(!panels.has('Full')&&full)makePanel('Full',full);}
  function qualityText(frame,row,marker,measurement,candidate){
    const saturated=row.role==='T'?frame?.target_saturated===true:measurement?.saturated===true||candidate?.reason==='SATURATED'||marker?.saturated===true;
    const reason=reasonText(candidate?.reason);
    if(saturated)return [T(10),true];
    if(!marker)return [reason||T(9),true];
    if(!measurement&&row.role!=='T')return [T(11)+(reason?' · '+reason:''),true];
    if(row.role==='T'&&!finite(frame?.mag))return [T(8)+' · '+T(11),true];
    if(reason)return [reason,true];
    return [T(8),false];
  }
  function updateActions(p,q){
    const a=snapshot?.result?.auto_selection,live=snapshot?.current===true && snapshot?.canReplace===true;
    p.replace.disabled=!live||!selectable(q)||q.id===a?.check_id;
    p.select.disabled=!live||!Array.from(p.select.options).some(o=>o.value&&!o.disabled);
    p.reset.disabled=!live||!(a?.requested_check_id||snapshot?.requestedId);
    p.guide.textContent=!snapshot?.current?(snapshot?.checkRemoved?R(2):T(20)):a?.status==="no_verified_geometry"?R(0):!snapshot?.canReplace?T(21):q?.status==='comparison'?T(18):p.select.disabled?T(19):q?.status==='check'?T(25):'';
    p.remove.textContent=R(1);p.remove.disabled=!snapshot?.canRemoveCheck;p.remove.hidden=!snapshot?.canRemoveCheck;
  }
  function refresh(s){
    snapshot=s;ensure();const result=s?.result,frame=s?.frame,a=result?.auto_selection;
    if(!result?.ok||!frame){for(const p of panels.values()){p.panel.hidden=true;p.lastKey=null;p.optionsKey=null;}focused=null;return;}
    const rows=selectedRows(result,frame);if(s.checkRemoved){const k=rows.find(q=>q.role==="K");if(k)Object.assign(k,{id:"",display:R(2),catalog:null,coords:null});}if(focused&&!rows.some(q=>q.role===focused.role&&q.id===focused.id))focused=null;const rowKey=JSON.stringify([lang(),rows.map(x=>[x.role,x.id]),s.current]);
    const fallback=!texts[({cz:'cs',be:'ber'}[lang()]||lang())];
    const mode=result.mode_used==='custom_stars'?T(2):a?.enabled===true?T(1):T(21);
    const state=!s.current?(s.checkRemoved?R(2):T(20)):a?.status==='override_rejected'?T(23):a?.status==='insufficient_candidates'?T(22):a?.status==='no_verified_geometry'?R(0):!a?.enabled&&result.mode_used!=='custom_stars'?T(34):'';
    const series=ratio(a?.frames_with_full_set,a?.frames_considered);
    for(const [suffix,p] of panels){
      p.panel.hidden=false;p.title.textContent=T(0)+(fallback?' · English (translation pending)':'')+' · '+mode;
      p.coverage.textContent=a?.enabled===true?T(13)+': '+series:'';
      p.desc.textContent=T(32);const chart=result.wcs_info?.chartid||frame.chartid;const repeatability=a?.check_repeatability_status==='insufficient'?M(1):'';p.status.textContent=[state,repeatability,chart?T(29)+': '+String(chart):''].filter(Boolean).join(' · ');p.status.hidden=!p.status.textContent;
      const frameLive=s.current===true;
      if(p.lastKey!==rowKey||p.result!==result){p.lastKey=rowKey;p.result=result;p.rows.replaceChildren();p.rowNodes.clear();for(const row of rows){
        const button=create('button','pro-cat-row');button.type='button';button.dataset.catalogRole=row.role;button.dataset.catalogId=row.id;button.setAttribute('aria-pressed','false');
        const top=create('span','pro-cat-row-top'),role=create('span','pro-cat-role',row.role+' · '+T(codeOf(row.role)));role.style.setProperty('--role-color',colors[row.role[0]]);const name=create('strong','pro-cat-id',row.display);top.append(role,name);
        const data=create('span','pro-cat-row-data'),catalog=create('span'),measured=create('span'),coords=create('span'),coverage=create('span');data.append(catalog,measured,coords,coverage);const quality=create('span','pro-cat-status');button.append(top,data,quality);
        button.addEventListener('click',()=>{const now=snapshot;if(now?.current!==true||!positionFor(now.frame,row.role,row.id))return;focused={role:row.role,id:row.id};if(!bridge()?.centerCatalogueStar?.(row.role,row.id))focused=null;});
        p.rows.append(button);p.rowNodes.set(keyOf(row.role,row.id),{button,catalog,measured,coords,coverage,quality});
      }}
      for(const row of rows){const n=p.rowNodes.get(keyOf(row.role,row.id));if(!n)continue;const marker=frameLive?positionFor(frame,row.role,row.id):null;
        const candidate=(frame.catalogue_candidates||[]).find(q=>idOf(q)===row.id),measurement=row.role==='T'?frame:row.role==='K'?(idOf(frame.check)===row.id?frame.check:null):(frame.comparisons||[]).find(q=>idOf(q)===row.id);
        const cat=row.catalog,catMag=cat?.catalog_mag??cat?.cat_mag;const catBand=cat?.catalog_band||(cat&&row.role!=='T'&&finite(catMag)?'V':null);
        const catText=catBand==='V'&&finite(catMag)?fmt(catMag):'—';n.catalog.textContent=T(6)+': '+catText;
        const observed=measurement&&(row.role==='T'?measurement.mag:measurement.calculated_mag),band=frame.filter;
        const sat=row.role==='T'?frame.target_saturated===true:measurement?.saturated===true||candidate?.reason==='SATURATED'||marker?.saturated===true;
        n.measured.textContent=(row.role==='T'&&frame.mtype==="DIF"?R(3):row.role==='T'?T(7):M(2))+(typeof band==='string'&&band.trim()?' '+band:'')+': '+(finite(observed)?fmt(observed)+(finite(measurement?.merr)?(measurement.noise_model==='BACKGROUND_ONLY_LOWER_LIMIT'?' · '+M(3)+': ≥'+fmt(measurement.merr):' ± '+fmt(measurement.merr)):''):'—')+(finite(observed)&&sat?' · '+T(33):'');
        // Coordinates come from the selected verified catalogue or verified T row, never from image pixels.
        const q=row.coords;n.coords.textContent=T(30)+': '+(q&&finite(q.ra_deg)&&finite(q.dec_deg)?fmt(q.ra_deg,5)+'° / '+fmt(q.dec_deg,5)+'°':'—');
        n.coverage.textContent=row.role!=='T'&&a?.enabled===true?T(12)+': '+ratio(cat?.quality_frames,a.frames_considered):'';
        const [label,warn]=frameLive?qualityText(frame,row,marker,measurement,candidate):[T(20),true];n.quality.textContent=label;n.quality.dataset.warning=String(warn);n.button.disabled=!marker||!frameLive;n.button.setAttribute('aria-pressed',String(focused?.role===row.role&&focused?.id===row.id&&!!marker));
      }
      p.heading.textContent=T(14);p.replace.textContent=T(16);p.reset.textContent=T(17);p.select.setAttribute('aria-label',T(15));p.box.hidden=!(a?.enabled===true&&result.mode_used!=='custom_stars');
      const candidates=Array.isArray(a?.candidates)?a.candidates:[],optionsKey=JSON.stringify([lang(),candidates.map(q=>[q.id,q.status,q.quality_frames,q.reason]),a?.check_id,a?.frames_considered]);
      if(p.optionsKey!==optionsKey||p.optionResult!==result){const old=p.select.value;p.optionsKey=optionsKey;p.optionResult=result;p.select.replaceChildren();const blank=create('option',null,T(15));blank.value='';p.select.append(blank);
        const unique=new Set();for(const q of candidates){if(!q?.id||unique.has(q.id))continue;unique.add(q.id);const o=create('option');o.value=q.id;
          const role=q.id===a?.check_id?T(25):q.status==='comparison'?T(27):q.status==='eligible'?T(26):T(28);
          o.textContent=q.id+' · '+role+' · '+T(12)+': '+ratio(q.quality_frames,a?.frames_considered)+(reasonText(q.reason)?' · '+reasonText(q.reason):'');o.disabled=!selectable(q)||q.id===a?.check_id;p.select.append(o);}
        p.select.value=Array.from(p.select.options).some(o=>o.value===old&&!o.disabled)?old:'';
      }
      updateActions(p,candidates.find(q=>q.id===p.select.value));
    }
  }
  function highlight(frame){if(!focused||snapshot?.current!==true)return null;const p=positionFor(frame,focused.role,focused.id);return p?{...p,role:focused.role,id:focused.id}:null;}
  function clear(){focused=null;snapshot=null;for(const p of panels.values()){p.panel.hidden=true;p.lastKey=null;p.optionsKey=null;}}
  function paint(ctx,frame,w,h,aperture){const q=highlight(frame);if(!q)return;const x=q.nx*w,y=q.ny*h,r=Math.max(15,Math.min(38,(aperture||8)+8));ctx.save();ctx.strokeStyle='#f8df7c';ctx.lineWidth=3;ctx.shadowColor='#020617';ctx.shadowBlur=3;ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.moveTo(x-r-10,y);ctx.lineTo(x-r-3,y);ctx.moveTo(x+r+3,y);ctx.lineTo(x+r+10,y);ctx.moveTo(x,y-r-10);ctx.lineTo(x,y-r-3);ctx.moveTo(x,y+r+3);ctx.lineTo(x,y+r+10);ctx.stroke();ctx.restore();}
  window.AstroLabCatalogueSelection=Object.freeze({refresh,positionFor,highlight,paint,clear});
  for(const id of ['langSelect','splashLangSelect'])$(id)?.addEventListener('change',()=>{if(snapshot)setTimeout(()=>refresh(snapshot),0);});
  for(const event of ['input','change'])$('starid')?.addEventListener(event,()=>bridge()?.refreshCatalogueSelection?.());
  ensure();
})();
