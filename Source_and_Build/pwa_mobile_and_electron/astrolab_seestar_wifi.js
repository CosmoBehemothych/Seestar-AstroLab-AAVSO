/* Approved Wi-Fi source shortcut. Settings own the saved local IP; the
   Windows picker opens the exact verified MyWorks share, without a web modal. */
(()=>{"use strict";
 const $=id=>document.getElementById(id);
 const W={
 en:["Seestar folder via Wi-Fi","Specify IP in Settings","Checking MyWorks…","Seestar available","Seestar unavailable","Choose folder in Windows…","Reading selected files…","Cancel transfer","Cancelling…","Processing FITS…","Seestar · Wi-Fi connection","Process observations directly from your telescope without USB-C.","Seestar telescope IP address","Save IP","Where to find the IP?","In the Seestar app open Wi-Fi settings → Station Mode. Find the telescope's local IP. The PC and telescope must be on the same local network.","The IP is stored on this PC only. AstroLab reads files without changing them or controlling the telescope.","Address saved. Availability will be checked when choosing files.","IP not set.","IP removed.","Cannot save IP.","Enter a local IPv4 address.","Choose a star folder ending in _sub inside MyWorks.","Windows could not open MyWorks. Check the connection.","Folder selection cancelled.","Transfer cancelled. No new files were imported.","The transfer was interrupted or files changed. Finish recording and try again.","Transfer timed out. Check the connection or copy the completed folder to the PC.","No suitable files.","Import limit exceeded. Copy the completed folder to the PC.","Matching per-frame CSV files are missing. Choose FITS-only if intended.","Another transfer is in progress.","Choose calibration files on the PC.","Observation changed. Choose the folder again.","Available in the Windows desktop app.","Availability must be checked again.","Opens MyWorks on the telescope","Finish recording before importing.","Files are temporarily copied and checked on the PC."],
 ru:["Папка Seestar по Wi-Fi","Укажите IP в настройках","Проверяем MyWorks…","Seestar доступен","Seestar недоступен","Выберите папку в Windows…","Читаем выбранные файлы…","Отменить передачу","Отменяем…","Обрабатываем FITS…","Seestar · подключение по Wi-Fi","Обрабатывайте наблюдения напрямую с телескопа, без подключения USB-C.","IP-адрес телескопа Seestar","Сохранить IP","Где посмотреть IP?","В приложении Seestar откройте настройки Wi-Fi → Station Mode (режим станции). Посмотрите IP телескопа. ПК и телескоп должны быть в одной локальной сети.","IP хранится только на этом компьютере. Программа читает файлы, не меняет их и не управляет телескопом.","Адрес сохранён. Доступность будет проверена при выборе файлов.","IP не задан.","IP удалён.","Не удалось сохранить IP.","Введите локальный IPv4-адрес.","Выберите папку звезды с окончанием _sub внутри MyWorks.","Windows не удалось открыть MyWorks. Проверьте подключение.","Выбор папки отменён.","Передача отменена. Новые файлы не импортированы.","Передача прервана или файлы изменились. Завершите съёмку и повторите.","Время передачи истекло. Проверьте связь или скопируйте готовую папку на ПК.","В папке нет подходящих файлов.","Папка превышает лимит импорта. Скопируйте готовую папку на ПК.","Нет соответствующих покадровых CSV. Выберите «Без CSV», если используете только FITS.","Уже выполняется другая передача.","Выберите калибровочные файлы на ПК.","Наблюдение изменилось. Выберите папку снова.","Доступно в настольной версии для Windows.","Нужно повторно проверить доступность Seestar.","Откроется MyWorks на телескопе","Завершите съёмку перед импортом.","На ПК создаётся временная проверенная копия."],
 es:["Carpeta Seestar por Wi-Fi","Configura la IP en Ajustes","Comprobando MyWorks…","Seestar disponible","Seestar no disponible","Elige la carpeta en Windows…","Leyendo los archivos…","Cancelar transferencia","Cancelando…","Procesando FITS…","Seestar · conexión Wi-Fi","Procesa observaciones directamente desde el telescopio, sin USB-C.","IP del telescopio Seestar","Guardar IP","¿Dónde encontrar la IP?","En la app Seestar abre Wi-Fi → Station Mode. Busca la IP local del telescopio. El PC y Seestar deben estar en la misma red local.","La IP solo se guarda en este PC. AstroLab lee los archivos sin modificarlos ni controlar el telescopio.","Dirección guardada. Se comprobará la disponibilidad al elegir archivos.","IP no configurada.","IP eliminada.","No se pudo guardar la IP.","Introduce una IPv4 local.","Elige una carpeta de estrella terminada en _sub dentro de MyWorks.","Windows no pudo abrir MyWorks. Comprueba la conexión.","Selección cancelada.","Transferencia cancelada. No se importaron archivos nuevos.","Se interrumpió la transferencia o cambiaron los archivos. Termina la captura y reintenta.","Tiempo agotado. Comprueba la conexión o copia la carpeta al PC.","No hay archivos adecuados.","Límite superado. Copia la carpeta al PC.","Faltan CSV por fotograma. Selecciona solo FITS si corresponde.","Hay otra transferencia en curso.","Elige los archivos de calibración en el PC.","La observación cambió. Elige la carpeta otra vez.","Disponible en la aplicación de Windows.","Hay que volver a comprobar la disponibilidad.","Abre MyWorks en el telescopio","Termina la captura antes de importar.","Copia temporal verificada en el PC."],
 de:["Seestar-Ordner per WLAN","IP in Einstellungen angeben","MyWorks wird geprüft…","Seestar erreichbar","Seestar nicht erreichbar","Ordner in Windows wählen…","Dateien werden gelesen…","Übertragung abbrechen","Abbruch läuft…","FITS werden verarbeitet…","Seestar · WLAN-Verbindung","Beobachtungen direkt vom Teleskop verarbeiten, ohne USB-C.","IP-Adresse des Seestar-Teleskops","IP speichern","Wo finde ich die IP?","Öffnen Sie in der Seestar-App WLAN → Station Mode. Lesen Sie die lokale IP des Teleskops ab. PC und Teleskop müssen im selben lokalen Netz sein.","Die IP bleibt auf diesem PC. AstroLab liest Dateien, verändert sie nicht und steuert das Teleskop nicht.","IP gespeichert. Erreichbarkeit wird bei der Dateiauswahl geprüft.","Keine IP hinterlegt.","IP gelöscht.","IP konnte nicht gespeichert werden.","Lokale IPv4-Adresse eingeben.","Wählen Sie einen Sternordner mit _sub in MyWorks.","Windows konnte MyWorks nicht öffnen. Prüfen Sie die Verbindung.","Ordnerauswahl abgebrochen.","Übertragung abgebrochen. Keine neuen Dateien importiert.","Übertragung unterbrochen oder Dateien geändert. Aufnahme beenden und erneut versuchen.","Zeitlimit erreicht. Verbindung prüfen oder Ordner auf den PC kopieren.","Keine geeigneten Dateien.","Importgrenze überschritten. Ordner auf den PC kopieren.","Passende Einzelbild-CSV fehlen. Falls gewünscht, nur FITS wählen.","Eine andere Übertragung läuft.","Kalibrierdateien auf dem PC wählen.","Beobachtung geändert. Ordner erneut wählen.","In der Windows-Desktop-App verfügbar.","Erreichbarkeit erneut prüfen.","Öffnet MyWorks auf dem Teleskop","Aufnahme vor dem Import beenden.","Geprüfte temporäre Kopie auf dem PC."],
 fr:["Dossier Seestar par Wi-Fi","Renseignez l’IP dans Réglages","Vérification de MyWorks…","Seestar accessible","Seestar inaccessible","Choisissez le dossier dans Windows…","Lecture des fichiers…","Annuler le transfert","Annulation…","Traitement FITS…","Seestar · connexion Wi-Fi","Traitez les observations directement depuis le télescope, sans USB-C.","Adresse IP du télescope Seestar","Enregistrer l’IP","Où trouver l’IP ?","Dans l’app Seestar, ouvrez Wi-Fi → Station Mode. Relevez l’IP locale du télescope. Le PC et le télescope doivent être sur le même réseau local.","L’IP reste sur ce PC. AstroLab lit les fichiers sans les modifier ni piloter le télescope.","Adresse enregistrée. Disponibilité vérifiée lors du choix des fichiers.","IP non configurée.","IP supprimée.","Impossible d’enregistrer l’IP.","Saisissez une IPv4 locale.","Choisissez un dossier d’étoile se terminant par _sub dans MyWorks.","Windows n’a pas pu ouvrir MyWorks. Vérifiez la connexion.","Sélection annulée.","Transfert annulé. Aucun nouveau fichier importé.","Transfert interrompu ou fichiers modifiés. Terminez l’acquisition et réessayez.","Délai dépassé. Vérifiez la connexion ou copiez le dossier sur le PC.","Aucun fichier adapté.","Limite dépassée. Copiez le dossier sur le PC.","Les CSV image par image manquent. Choisissez FITS seul si nécessaire.","Un autre transfert est en cours.","Choisissez les fichiers d’étalonnage sur le PC.","L’observation a changé. Choisissez à nouveau le dossier.","Disponible dans l’application Windows.","Vérifiez à nouveau la disponibilité.","Ouvre MyWorks sur le télescope","Terminez l’acquisition avant l’importation.","Copie temporaire vérifiée sur le PC."],
 zh:["通过 Wi-Fi 选择 Seestar 文件夹","请在设置中填写 IP","正在检查 MyWorks…","Seestar 可用","Seestar 不可用","在 Windows 中选择文件夹…","正在读取选定文件…","取消传输","正在取消…","正在处理 FITS…","Seestar · Wi-Fi 连接","无需 USB-C，直接处理望远镜观测数据。","Seestar 望远镜 IP 地址","保存 IP","在哪里找到 IP？","在 Seestar 应用中打开 Wi-Fi 设置 → Station Mode（站点模式）。查看望远镜本地 IP。电脑与望远镜须在同一局域网。","IP 仅保存在本机。AstroLab 只读取文件，不修改或控制望远镜。","地址已保存。选择文件时检查是否可用。","未设置 IP。","已删除 IP。","无法保存 IP。","请输入本地 IPv4 地址。","请选择 MyWorks 内以 _sub 结尾的目标文件夹。","Windows 无法打开 MyWorks，请检查连接。","已取消文件夹选择。","传输已取消，未导入新文件。","传输中断或文件有变化。请结束拍摄后重试。","传输超时。检查连接或将已完成文件夹复制到电脑。","没有适用文件。","超出导入限制，请复制到电脑。","缺少对应逐帧 CSV。若只使用 FITS，请选择仅 FITS。","另一项传输正在进行。","请在电脑上选择校准文件。","观测已更改，请重新选择文件夹。","仅适用于 Windows 桌面应用。","请重新检查设备可用性。","打开望远镜上的 MyWorks","导入前请结束拍摄。","在电脑上创建并检查临时副本。"],
 cs:["Složka Seestar přes Wi-Fi","Zadejte IP v nastavení","Kontrola MyWorks…","Seestar dostupný","Seestar nedostupný","Vyberte složku ve Windows…","Načítání souborů…","Zrušit přenos","Rušení…","Zpracování FITS…","Seestar · připojení Wi-Fi","Zpracujte pozorování přímo z dalekohledu bez USB-C.","IP adresa dalekohledu Seestar","Uložit IP","Kde najdu IP?","V aplikaci Seestar otevřete Wi-Fi → Station Mode. Zjistěte místní IP dalekohledu. PC a dalekohled musí být ve stejné místní síti.","IP zůstane jen v PC. AstroLab soubory čte, nemění je a dalekohled neovládá.","Adresa uložena. Dostupnost se ověří při výběru souborů.","IP není nastavena.","IP odstraněna.","IP se nepodařilo uložit.","Zadejte místní IPv4.","Vyberte složku hvězdy končící _sub uvnitř MyWorks.","Windows nemůže otevřít MyWorks. Zkontrolujte připojení.","Výběr složky zrušen.","Přenos zrušen. Nové soubory nebyly importovány.","Přenos přerušen nebo soubory změněny. Dokončete snímání a zkuste znovu.","Čas přenosu vypršel. Zkontrolujte připojení nebo složku zkopírujte do PC.","Žádné vhodné soubory.","Překročen limit importu. Zkopírujte složku do PC.","Chybí odpovídající snímkové CSV. Pokud chcete jen FITS, zvolte pouze FITS.","Probíhá jiný přenos.","Vyberte kalibrační soubory v PC.","Pozorování se změnilo. Vyberte složku znovu.","Dostupné v aplikaci Windows.","Ověřte dostupnost znovu.","Otevře MyWorks v dalekohledu","Před importem dokončete snímání.","Dočasná ověřená kopie v PC."],
 ber:["Akaram n Seestar s Wi-Fi","Sekcem IP deg iɣewwaṛen","Asenqed n MyWorks…","Seestar yewjed","Seestar ur yewjid ara","Fren akaram deg Windows…","Taɣuri n yifuyla…","Semmet anqal","Aseḥbes…","Asesfer n FITS…","Seestar · tuqqna s Wi-Fi","Ssefru isenqaden seg Seestar, war USB-C.","Tansa IP n Seestar","Sekles IP","Anda ara afed IP?","Deg Seestar, ldi iɣewwaṛen Wi-Fi → Station Mode. Wali IP adigan. PC akked Seestar ilaq ad ilin deg yiwen n uzeṭṭa.","IP yettwaseklas deg PC kan. AstroLab yeɣɣar ifuyla, ur ten-ibeddel ara, ur iselḥay ara Seestar.","Tansa tettwaseklas. Ad tettusenqed tuqqna deg ufran n yifuyla.","IP ur yettwasbadu ara.","IP yettwakkes.","Ur nezmir ara ad nsekles IP.","Sekcem IPv4 adigan.","Fren akaram n yitri ifukken s _sub deg MyWorks.","Windows ur yezmir ara ad yeldi MyWorks. Senqed tuqqna.","Afran n ukaram yemmet.","Anqal yemmet. Ulac ifuyla imaynuten.","Anqal yeḥbes neɣ ifuyla beddlen. Fak asekles, ɛreḍ tikkelt nniḍen.","Akud n unqal yemmed. Senqed tuqqna neɣ nɣel akaram ɣer PC.","Ulac ifuyla iwatan.","Akaram yezger tilisa. Nɣel-it ɣer PC.","CSV n yal tugna ulac-it. Fren FITS kan ma tebɣiḍ.","Yella unqal nniḍen.","Fren ifuyla n useɣti deg PC.","Asenqed ibeddel. Fren akaram tikkelt nniḍen.","Yella deg usnas Windows.","Senqed tuqqna tikkelt nniḍen.","Ldi MyWorks deg Seestar","Fak asekles send asali.","Nɣel askan askudan deg PC send asesfer."]
 };
 const lang=()=>{const l=(document.documentElement.lang||"en").toLowerCase().split("-")[0];return W[({cz:"cs",be:"ber"}[l]||l)]||W.en;};
 const text=i=>lang()[i];
 // Each stage reports an actual operation; no estimated overall percentage.
 const P={
  en:["Scanning files","Copying files","Verifying local copy","Preparing FITS","Checking frames","Final checks","Processing CSV","Files copied","Frames checked","Cancelling transfer"],
  ru:["Поиск файлов","Копирование файлов","Проверка локальной копии","Подготовка FITS","Проверка кадров","Итоговая проверка","Обработка CSV","Файлов скопировано","Кадров проверено","Отмена передачи"],
  es:["Buscando archivos","Copiando archivos","Verificando la copia local","Preparando FITS","Comprobando fotogramas","Comprobaciones finales","Procesando CSV","Archivos copiados","Fotogramas comprobados","Cancelando transferencia"],
  de:["Dateien werden gesucht","Dateien werden kopiert","Lokale Kopie wird geprüft","FITS werden vorbereitet","Bilder werden geprüft","Abschließende Prüfung","CSV werden verarbeitet","Dateien kopiert","Bilder geprüft","Übertragung wird abgebrochen"],
  fr:["Recherche de fichiers","Copie des fichiers","Vérification de la copie locale","Préparation FITS","Vérification des images","Vérifications finales","Traitement CSV","Fichiers copiés","Images vérifiées","Annulation du transfert"],
  zh:["正在扫描文件","正在复制文件","正在验证本地副本","正在准备 FITS","正在检查帧","最终检查","正在处理 CSV","已复制文件","已检查帧","正在取消传输"],
  cs:["Vyhledávání souborů","Kopírování souborů","Ověření místní kopie","Příprava FITS","Kontrola snímků","Závěrečná kontrola","Zpracování CSV","Zkopírované soubory","Zkontrolované snímky","Rušení přenosu"],
  ber:["Anadi n yifuyla","Anqal n yifuyla","Asenqed n unɣal adigan","Aheggi n FITS","Asenqed n tugniwin","Asenqed aneggaru","Asesfer n CSV","Ifuyla yettwanɣelen","Tugniwin yettwasneqden","Aseḥbes n unqal"]
 };
 const progressInfo=row=>{
  const l=(document.documentElement.lang||"en").toLowerCase().split("-")[0],w=P[({cz:"cs",be:"ber"}[l]||l)]||P.en;
  const k={scan:0,copy:1,verify:2,prepare:3,measure:4,finalize:5,csvprepare:6,cancelling:9}[row?.stage];
  if(k===undefined)return null;
  const heading=w[k],details=[];let fraction=null;
  const pair=(a,b)=>Number.isSafeInteger(a)&&Number.isSafeInteger(b)&&a>=0&&b>0&&a<=b;
  if((row.stage==="copy"||row.stage==="verify")&&pair(row.filesCopied,row.filesTotal)&&pair(row.bytesCopied,row.bytesTotal)){
   details.push(w[7]+": "+row.filesCopied+" / "+row.filesTotal);
   const unit=row.bytesTotal>=1048576?[1048576,"MiB"]:row.bytesTotal>=1024?[1024,"KiB"]:[1,"B"];
   const size=bytes=>(bytes/unit[0]).toFixed(unit[0]===1?0:1);
   details.push(size(row.bytesCopied)+" / "+size(row.bytesTotal)+" "+unit[1]);
   if(row.stage==="copy"&&row.bytesCopied<row.bytesTotal){
    fraction=row.bytesCopied/row.bytesTotal;details.push(Math.floor(fraction*100)+"%");
   }
  }
  if((row.stage==="measure"||row.stage==="finalize")&&pair(row.attempts,row.total)){
   details.push(w[8]+": "+row.attempts+" / "+row.total);
   if(row.stage==="measure"&&row.attempts<row.total){fraction=row.attempts/row.total;details.push(Math.floor(fraction*100)+"%");}
  }
  return {heading,detail:details.join(" · "),fraction};
 };
 const errors={SEESTAR_SAVE_FAILED:20,SEESTAR_ADDRESS:21,SEESTAR_FOLDER:22,SEESTAR_UNAVAILABLE:23,SEESTAR_PICK_CANCELLED:24,SEESTAR_CANCELLED:25,SEESTAR_INTERRUPTED:26,SEESTAR_TIMEOUT:27,SEESTAR_EMPTY:28,SEESTAR_LIMIT:29,SEESTAR_PAIRED_MISSING:30,SEESTAR_BUSY:31,SEESTAR_CALIBRATION_LOCAL:32,SEESTAR_STALE:33,SEESTAR_WINDOWS_ONLY:34,PICKER_UNAVAILABLE:34,SEESTAR_CHECK_REQUIRED:35,CSV_FOLDER_READ:26,CSV_FOLDER_LIMIT:29};
 const message=code=>Object.hasOwn(errors,code)?text(errors[code]):null;
 const api=()=>window.pywebview?.api;
 const native=()=>Boolean(api()?.backend_get_seestar_ip&&api()?.backend_save_seestar_ip&&api()?.backend_check_seestar_availability&&api()?.backend_choose_csv_folder&&api()?.backend_choose_fits_folder);
 const make=(tag,id,cls,parent)=>{const n=document.createElement(tag);if(id)n.id=id;if(cls)n.className=cls;if(parent)parent.append(n);return n;};
 const wifiIcon=()=>{const n=make("span",null,"ux-seestar-icon");n.setAttribute("aria-hidden","true");n.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M3 9a14 14 0 0 1 18 0M6 13a9 9 0 0 1 12 0M9 17a4 4 0 0 1 6 0"/><circle cx="12" cy="21" r="1" fill="currentColor"/></svg>';return n;};
 const entries={};
 let ip="",configured=false,phase="unset",sourceToken=null,visible=false,checkSerial=0,checkTimer=null,checkRunning=false,busy=false,activeKind=null,operationId=null,transfer=false,seenTransfer=false,cancelling=false,poll=null,pollingId=null,transferTelemetry=null,csvProcessing=false,lastError=null,settingsSerial=0;
 const visibleStep=()=>native()&&!document.hidden&&window.AstroLabUXShell?.currentRoute==="session"&&$("appShell")?.dataset.uxswStep==="1";
 const path=()=>ip?"\\\\"+ip+"\\EMMC Images\\MyWorks":"";
 const statusText=()=>phase==="processing"&&activeKind==="csv"?progressInfo({stage:"csvprepare"}).heading+"…":phase==="error"?(message(lastError)||text(4)):text(({unset:1,checking:2,available:3,unavailable:4,picker:5,copy:6,cancelling:8,processing:9})[phase]??4);
 function refresh(){
  for(const [kind,e] of Object.entries(entries)){
   const activeCopy=busy&&activeKind===kind&&transfer&&!cancelling;
   const otherSourceBusy=window.AstroLabFolderActivity?.active?.()===true&&!busy;
   const ready=!busy&&!otherSourceBusy&&phase==="available"&&Boolean(sourceToken);
   e.button.hidden=!visible;
   e.pair.classList.toggle("ux-seestar-pair-visible",visible);
   e.button.disabled=!(ready||activeCopy);
   e.button.dataset.state=activeCopy?"cancel":ready?"available":phase;
   const title=activeCopy?text(7):text(0);
   if(e.label.textContent!==title)e.label.textContent=title;
   const activeHere=busy&&activeKind===kind&&!cancelling;
   const info=activeCopy?progressInfo(transferTelemetry):activeHere&&phase==="processing"&&kind==="csv"?progressInfo({stage:"csvprepare"}):null;
   const detail=otherSourceBusy?text(31):info?[info.heading,info.detail].filter(Boolean).join(" · "):activeCopy?text(6):statusText();
   if(e.status.textContent!==detail)e.status.textContent=detail;
   e.bar.hidden=!(activeHere&&((activeCopy&&info)||phase==="processing"&&kind==="csv"));
   if(info?.fraction!==null&&info?.fraction!==undefined)e.bar.value=info.fraction;
   else e.bar.removeAttribute("value");
   e.button.title=lastError?message(lastError)||detail:ready?text(36)+"\n"+path()+"\n"+text(37):detail;
   e.button.setAttribute("aria-label",title+" — "+detail);
   const live=lastError?message(lastError)||detail:detail;
   if(e.live.textContent!==live)e.live.textContent=live;
  }
  const card=$("uxsSeestarWifiSettings");
  if(card){
   for(const n of card.querySelectorAll("[data-seestar-word]")){const value=text(Number(n.dataset.seestarWord));if(n.textContent!==value)n.textContent=value;}
  }
 }
 function scheduleCheck(delay=20000){
  clearTimeout(checkTimer);checkTimer=null;
  if(visible&&!busy&&configured)checkTimer=setTimeout(check,delay);
 }
 async function check(){
  if(!visible||busy||!configured||checkRunning)return;
  // Do not start a fresh SMB availability probe while a local source dialog
  // is pending. Recheck on the next bounded interval.
  if(window.AstroLabFolderActivity?.active?.()===true){scheduleCheck(20000);return;}
  sourceToken=null;phase="checking";refresh();checkRunning=true;
  const serial=++checkSerial;let result=null;
  try{result=await api()?.backend_check_seestar_availability?.();}catch(_){}
  checkRunning=false;
  if(serial!==checkSerial||!visible||busy){if(visible&&!busy&&configured)scheduleCheck(500);return;}
  if(result?.available===true&&typeof result.token==="string"){sourceToken=result.token;phase="available";lastError=null;}
  else{sourceToken=null;phase="unavailable";lastError=result?.errorCode||"SEESTAR_UNAVAILABLE";}
  refresh();scheduleCheck(result?.errorCode==="SEESTAR_BUSY"?2000:20000);
 }
 async function readConfig(serial){
  try{
   const r=await api()?.backend_get_seestar_ip?.();
   if(serial!==checkSerial||!visible)return;
   ip=r?.ok?String(r.ip||""):"";configured=Boolean(r?.ok&&r.configured&&ip);
  }catch(_){if(serial!==checkSerial||!visible)return;ip="";configured=false;}
  sourceToken=null;phase=configured?"checking":"unset";refresh();
  if(configured)check();
 }
 function visibility(){
  const next=visibleStep();
  if(next===visible){refresh();return;}
  visible=next;checkSerial++;sourceToken=null;clearTimeout(checkTimer);checkTimer=null;
  if(!busy){phase=visible?"checking":configured?"unavailable":"unset";lastError=null;}
  refresh();
  if(visible&&!busy)readConfig(checkSerial);
 }
 function finish(code){
  if(code==="SEESTAR_SELECTED"){phase="copy";refresh();return;}
  if(code==="SEESTAR_CSV_PROCESSING"){csvProcessing=true;phase="processing";transfer=false;transferTelemetry=null;refresh();return;}
  clearInterval(poll);poll=null;pollingId=null;busy=false;transfer=false;transferTelemetry=null;csvProcessing=false;seenTransfer=false;cancelling=false;activeKind=null;operationId=null;sourceToken=null;
  phase=code==="SEESTAR_READ_COMPLETE"?"checking":"error";
  lastError=code==="SEESTAR_READ_COMPLETE"?null:code;
  refresh();
  if(visible&&configured)scheduleCheck(code==="SEESTAR_READ_COMPLETE"?200:2500);
 }
 async function cancel(){
  if(!busy||!transfer||cancelling)return;
  cancelling=true;phase="cancelling";refresh();
  try{const r=await api()?.backend_cancel_seestar_transfer?.(operationId);if(r?.ok!==true&&busy){cancelling=false;phase="processing";refresh();}}
  catch(_){cancelling=false;refresh();}
 }
 function choose(kind){
  if(busy){if(activeKind===kind)cancel();return;}
  if(!visible||phase!=="available"||!sourceToken)return;
  const target=$(kind==="fits"?"btnProSelectFitsFolder":"btnSelectPerFrameFolder");
  if(!target||target.disabled){lastError="SEESTAR_BUSY";refresh();return;}
  const token=sourceToken;sourceToken=null;clearTimeout(checkTimer);checkTimer=null;
  busy=true;activeKind=kind;transfer=false;transferTelemetry=null;csvProcessing=false;seenTransfer=false;cancelling=false;lastError=null;phase="picker";
  operationId="wifi-"+(globalThis.crypto?.randomUUID?.()||Date.now()+"-"+(++checkSerial));const serial=operationId;
  refresh();
  poll=setInterval(async()=>{
   if(!busy||operationId!==serial||csvProcessing||pollingId===serial)return;
   pollingId=serial;
   try{
    const r=await api()?.backend_seestar_transfer_status?.(serial);
    if(!busy||operationId!==serial||csvProcessing)return;
    transfer=r?.active===true;
    transferTelemetry=transfer?r:null;
    if(transfer){seenTransfer=true;if(!cancelling)phase="copy";}
    else if(seenTransfer&&!cancelling)phase="processing";
    refresh();
   }catch(_){}finally{if(pollingId===serial)pollingId=null;}
  },300);
  target.dispatchEvent(new CustomEvent("astrolab:seestar-pick",{detail:{checkToken:token,requestId:serial,status:code=>{if(operationId===serial)finish(code);}}}));
 }
 for(const [kind,id,local] of [["csv","uxSeestarWifiCsv","btnSelectPerFrameFolder"],["fits","uxSeestarWifiFits","btnProSelectFitsFolder"]]){
  const target=$(local);if(!target)continue;
  const pair=make("div",kind==="fits"?"uxSeestarFitsPair":"uxSeestarCsvPair","ux-seestar-source-pair");
  target.before(pair);pair.append(target);
  const button=make("button",id,"ios-btn secondary ux-seestar-entry",pair);button.type="button";button.hidden=true;button.disabled=true;
  button.append(wifiIcon());
  const copy=make("span",null,"ux-seestar-copy",button),label=make("strong",null,null,copy),status=make("small",null,null,copy);
  const bar=make("progress",null,"ux-seestar-progressbar",copy);bar.max=1;bar.hidden=true;bar.setAttribute("aria-hidden","true");
  const live=make("span",null,"ux-seestar-sr",pair);live.setAttribute("aria-live","polite");live.setAttribute("role","status");
  entries[kind]={pair,button,label,status,bar,live};button.addEventListener("click",()=>choose(kind));
 }
 function word(parent,tag,idx,cls){const n=make(tag,null,cls,parent);n.dataset.seestarWord=String(idx);n.textContent=text(idx);return n;}
 function mountSettings(parent){
  if(!parent||$("uxsSeestarWifiSettings")||!native())return;
  const card=make("section","uxsSeestarWifiSettings","uxs-card ux-seestar-settings",parent);
  const head=make("div",null,"uxs-section-head",card);head.append(wifiIcon());word(head,"h2",10);
  word(card,"p",11,"ux-seestar-help");
  const label=word(card,"label",12,"ux-seestar-label");label.htmlFor="uxSeestarWifiIp";
  const row=make("div",null,"ux-seestar-settings-row",card);
  const field=make("input","uxSeestarWifiIp",null,row);field.type="text";field.inputMode="decimal";field.autocomplete="off";field.spellcheck=false;field.maxLength=15;field.placeholder="192.168.1.50";
  const save=word(row,"button",13,"ux-btn ux-primary");save.id="uxSeestarWifiSave";save.type="button";
  const status=make("p","uxSeestarWifiSaveStatus","ux-seestar-save-status",card);status.setAttribute("role","status");status.setAttribute("aria-live","polite");
  const help=make("div",null,"ux-seestar-settings-help",card);word(help,"strong",14);word(help,"p",15,"ux-seestar-help");
  word(card,"p",16,"ux-seestar-help");
  const serial=++settingsSerial;
  const setStatus=(idx)=>{status.dataset.seestarWord=String(idx);status.textContent=text(idx);status.dataset.status=idx===17?"saved":idx===20||idx===21?"error":"neutral";};
  setStatus(18);
  api().backend_get_seestar_ip().then(r=>{if(card.isConnected&&serial===settingsSerial&&!field.dataset.edited){field.value=r?.ok?String(r.ip||""):"";setStatus(r?.configured?17:18);}}).catch(()=>setStatus(20));
  field.addEventListener("input",()=>{field.dataset.edited="1";field.removeAttribute("aria-invalid");});
  save.addEventListener("click",async()=>{
   if(save.disabled)return;save.disabled=true;field.disabled=true;
   const value=field.value.trim();
   try{
    const r=await api().backend_save_seestar_ip(value);
    if(!r?.ok){setStatus(r?.errorCode==="SEESTAR_ADDRESS"?21:20);field.setAttribute("aria-invalid","true");return;}
    ip=r.configured?value:"";configured=Boolean(r.configured);sourceToken=null;checkSerial++;phase=configured?"checking":"unset";lastError=null;
    setStatus(configured?17:19);field.value=ip;refresh();
   }catch(_){setStatus(20);}
   finally{save.disabled=false;field.disabled=false;}
  });
  field.addEventListener("keydown",ev=>{if(ev.key==="Enter"){ev.preventDefault();save.click();}});
 }
 const app=$("appShell");if(app)new MutationObserver(visibility).observe(app,{attributes:true,attributeFilter:["data-uxsw-step"]});
 window.addEventListener("astrolab:routechange",()=>queueMicrotask(visibility));
 window.addEventListener("pywebviewready",()=>{visibility();const p=$("uxsSettingsPanel-profile");if(p&&p.isConnected)mountSettings(p);});
 document.addEventListener("visibilitychange",visibility);
 new MutationObserver(refresh).observe(document.documentElement,{attributes:true,attributeFilter:["lang"]});
 window.AstroLabSeestarWifi=Object.freeze({message,refresh,visibility,mountSettings,progressInfo});
 visibility();
})();