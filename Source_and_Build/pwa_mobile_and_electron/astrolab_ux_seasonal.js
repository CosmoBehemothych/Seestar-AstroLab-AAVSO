/* Calendar-driven seasonal presentation for AstroLab UX.
 * Isolated from photometry, catalogues, conversion/export, files and navigation logic.
 * Original assets are shipped locally. No network, audio, science canvas or background RAF.
 */
(function seasonalModule(){
  'use strict';
  const YEAR_KEY='astrolab_seasonal_newyear_year_v1';
  function isSeason(d){return d instanceof Date && Number.isFinite(d.getTime())&&(d.getMonth()===11||(d.getMonth()===0&&d.getDate()<=15));}
  function localSeasonYear(d){const y=d.getFullYear();return d.getMonth()===0?`${y-1}–${y}`:`${y}–${y+1}`;}
  function sampleAt(wall,mono,visible=true){const d=new Date(wall);return {wall,mono,visible,offset:d.getTimezoneOffset()};}
  function crossingYear(prev,cur,{lastYear=0,quarantineUntil=0}={}){
    if(!prev||!cur||typeof prev.visible!=='boolean'||prev.visible!==cur.visible||!Number.isFinite(prev.wall)||!Number.isFinite(cur.wall)||!Number.isFinite(prev.mono)||!Number.isFinite(cur.mono)||prev.offset!==cur.offset||cur.mono<quarantineUntil)return null;
    const a=new Date(prev.wall),b=new Date(cur.wall),year=b.getFullYear();
    if(b.getMonth()!==0||b.getDate()!==1||a.getMonth()!==11||a.getDate()!==31||a.getFullYear()!==year-1||year<=Number(lastYear||0))return null;
    const midnight=new Date(year,0,1,0,0,0,0).getTime(), dw=cur.wall-prev.wall,dm=cur.mono-prev.mono;
    // Observe the actual local midnight with live monotonic time (foreground or an
    // awake background window with the same visibility); never replay a
    // missed event after suspension, clock adjustment, timezone change or launch.
    if(prev.wall>=midnight||cur.wall<midnight||midnight-prev.wall>1200||cur.wall-midnight>800||dw<=0||dw>1200||dm<=0||dm>1200||Math.abs(dw-dm)>100)return null;
    return year;
  }
  function delayFor(wall){
    const d=new Date(wall),y=d.getFullYear();if(!Number.isFinite(wall))return 60000;
    const nextNewYear=new Date(y+1,0,1).getTime(), currentNewYear=new Date(y,0,1).getTime();
    const remaining=nextNewYear-wall;
    if(remaining>=0&&remaining<=5000||wall-currentNewYear>=0&&wall-currentNewYear<=1500)return 100;
    if(remaining>5000&&remaining<65000)return Math.max(100,remaining-5000);
    let nextBoundary=d.getMonth()===0&&d.getDate()<=15?new Date(y,0,16).getTime():d.getMonth()!==11?new Date(y,11,1).getTime():nextNewYear;
    if(nextBoundary<=wall)nextBoundary=new Date(y+1,11,1).getTime();
    return Math.max(100,Math.min(60000,nextBoundary-wall+25));
  }
  const policy=Object.freeze({isSeason,localSeasonYear,sampleAt,crossingYear,delayFor});
  if(typeof module==='object'&&module.exports){module.exports=policy;return;}
  if(typeof document==='undefined'||!window.AstroLabUXShell)return;
  const $=id=>document.getElementById(id),shell=window.AstroLabUXShell;
  const setText=(node,value)=>{if(node&&node.textContent!==value)node.textContent=value;};
  const TEXT={
    en:['Winter season','Warm evenings','and clear skies!','May each frame be a little discovery.','Happy New Year!','Thank you for welcoming this night with us.','May the year ahead bring clear nights, discoveries and warm encounters.','With warmth, the AstroLab team','Dismiss New Year greeting','New Year'],
    ru:['Зимний сезон','Тёплых вечеров','и ясного неба!','Пусть каждый кадр станет маленьким открытием.','С Новым годом!','Спасибо, что встречаете эту ночь вместе с нами.','Пусть впереди будет больше ясных ночей, удивительных открытий и тёплых встреч.','С теплом, команда AstroLab','Закрыть новогоднее поздравление','Новый год'],
    de:['Wintersaison','Warme Abende','und klaren Himmel!','Möge jedes Bild eine kleine Entdeckung sein.','Frohes neues Jahr!','Danke, dass Sie diese Nacht mit uns begrüßen.','Möge das kommende Jahr klare Nächte, Entdeckungen und herzliche Begegnungen bringen.','Herzliche Grüße, das AstroLab-Team','Neujahrsgruß schließen','Neues Jahr'],
    fr:['Saison hivernale','Des soirées chaleureuses','et des ciels dégagés !','Que chaque image soit une petite découverte.','Bonne année !','Merci de partager cette nuit avec nous.','Que l’année à venir apporte des nuits claires, des découvertes et de belles rencontres.','Chaleureusement, l’équipe AstroLab','Fermer les vœux de nouvelle année','Nouvel An'],
    es:['Temporada de invierno','¡Noches acogedoras','y cielos despejados!','Que cada imagen sea un pequeño descubrimiento.','¡Feliz Año Nuevo!','Gracias por recibir esta noche con nosotros.','Que el próximo año traiga noches claras, descubrimientos y encuentros entrañables.','Con cariño, el equipo AstroLab','Cerrar felicitación de Año Nuevo','Año Nuevo'],
    zh:['冬季主题','温暖的夜晚','和晴朗的星空！','愿每一帧都带来小小的发现。','新年快乐！','感谢您与我们一起迎接这个夜晚。','愿新的一年带来晴朗的夜空、惊喜的发现和温暖的相聚。','诚挚祝福，AstroLab 团队','关闭新年祝福','新年'],
    cs:['Zimní sezóna','Příjemné večery','a jasnou oblohu!','Ať každý snímek přinese malý objev.','Šťastný nový rok!','Děkujeme, že tuto noc vítáte s námi.','Ať nadcházející rok přinese jasné noci, objevy a milá setkání.','S vřelými pozdravy, tým AstroLab','Zavřít novoroční přání','Nový rok']
  };
  const locale=()=>{const l=String(window.AstroLabUX?.lang?.()||document.documentElement.lang||'en').toLowerCase().split('-')[0];return ({cz:'cs',be:'ber'}[l]||l);};
  const T=i=>(TEXT[locale()]||TEXT.en)[i];
  const read=k=>{try{return window.safeGetStorage?.(k,null)??localStorage.getItem(k);}catch(_){return null;}};
  const write=(k,v)=>{try{if(typeof window.safeSetStorage==='function')window.safeSetStorage(k,String(v));else localStorage.setItem(k,String(v));}catch(_){}};
  // Old off/static settings are deliberately ignored: the calendar alone controls
  // seasonal artwork, and the operating-system motion preference controls animation.
  let lastYear=Number(read(YEAR_KEY))||0,activeYear=null,animEnd=0,animTimer=null;
  let promo=null,heroArt=null,promoSnow=null,stepArt=null,greeting=null;
  const hero=$('uxCurrentSession'),steps=$('uxSessionSteps');
  const reduce=matchMedia('(prefers-reduced-motion: reduce)'), staticMode=()=>reduce.matches;
  const now=()=>sampleAt(Date.now(),performance.now(),!document.hidden);
  const e=(tag,id,cls,parent)=>{const n=document.createElement(tag);if(id)n.id=id;if(cls)n.className=cls;if(parent)parent.append(n);return n;};
  const NS='http://www.w3.org/2000/svg';
  const sv=(tag,attrs,parent)=>{const n=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attrs||{}))n.setAttribute(k,String(v));if(parent)parent.append(n);return n;};
  const rand=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
  let intersections={home:true,session:true};
  const io=typeof IntersectionObserver==='function'?new IntersectionObserver(es=>{for(const entry of es){if(entry.target===hero)intersections.home=entry.isIntersecting&&entry.intersectionRatio>0;else if(entry.target===steps)intersections.session=entry.isIntersecting&&entry.intersectionRatio>0;}refreshMotion();},{threshold:0}):null;
  if(hero)io?.observe(hero);if(steps)io?.observe(steps);
  function makeArt(parent,id,src,viewBox,alignment='xMaxYMax meet'){
    const art=e('div',id,'ux-seasonal-art',parent);art.setAttribute('aria-hidden','true');art.setAttribute('inert','');
    const im=e('img',null,'ux-seasonal-image',art);im.alt='';im.decoding='async';im.draggable=false;im.src=src;
    const v=sv('svg',{viewBox,preserveAspectRatio:alignment,class:'ux-seasonal-effects','aria-hidden':'true',focusable:'false'},art);return {art,v};
  }
  function makeCozyArt(){
    const {art,v}=makeArt(hero,'uxSeasonalCozyArt','assets/seasonal_cozy_s30pro.webp','550 0 1122 941','xMaxYMid slice');
    const defs=sv('defs',{},v),clip=sv('clipPath',{id:'uxSeasonalWindowClip'},defs);
    const rects=[[934,8,157,88],[1115,8,232,88],[1377,8,170,88],[934,130,158,240],[1115,131,230,150],[1377,131,127,269]];
    for(const [x,y,w,h] of rects)sv('rect',{x,y,width:w,height:h},clip);
    const grad=sv('radialGradient',{id:'uxSeasonalBulbGlow'},defs);sv('stop',{offset:'0','stop-color':'#fff4c4','stop-opacity':'.9'},grad);sv('stop',{offset:'.42','stop-color':'#ffc063','stop-opacity':'.45'},grad);sv('stop',{offset:'1','stop-color':'#ffc063','stop-opacity':'0'},grad);
    const snow=sv('g',{'clip-path':'url(#uxSeasonalWindowClip)'},v),r=rand(12343);
    for(const [x,y,w,h] of rects){const count=h>100?9:4;for(let i=0;i<count;i++){
      const cx=x+8+r()*(w-16),cy=y-h-r()*h,rr=2.2+r()*2.2,c=sv('circle',{cx,cy,r:rr,fill:'#deefff',class:'ux-seasonal-windowflake'},snow);
      c.style.setProperty('--flake-dy',`${h*3}px`);c.style.setProperty('--flake-dx',`${(r()-.5)*18}px`);c.style.setProperty('--flake-time',`${8+r()*5}s`);c.style.setProperty('--flake-delay',`${-r()*12}s`);
    }}
    const lightPositions=[[1625,153],[1661,151],[1576,241],[1635,264],[1552,341],[1579,357],[1491,439],[1474,528],[1517,542],[1578,648],[1650,617],[1536,642],[1622,46]];
    for(const [i,[cx,cy]] of lightPositions.entries()){
      const g=sv('g',{class:'ux-seasonal-light'},v);g.style.setProperty('--light-delay',`${-i*.56}s`);
      sv('circle',{cx,cy,r:22,fill:'url(#uxSeasonalBulbGlow)'},g);sv('circle',{cx,cy,r:3.0,fill:'#ffefcf',opacity:'.9'},g);
    }
    for(let i=0;i<3;i++){const path=sv('path',{d:`M${1139+i*7} 541 Q${1124+i*8} 519 ${1142+i*6} 501 T${1140+i*5} 470`,fill:'none',stroke:'#e1edf0','stroke-width':'4','stroke-linecap':'round',class:'ux-seasonal-steam'},v);path.style.setProperty('--steam-delay',`${-i*1.35}s`);}
    return art;
  }
  // Pixel-sized flakes use percentage position and absolute vertical travel,
  // rather than stretching circles with a changing SVG aspect ratio.
  function snowLayer(parent,id,cls,flakeCls,count,seed){
    const art=e('div',id,cls,parent);art.setAttribute('aria-hidden','true');art.setAttribute('inert','');
    const r=rand(seed);
    for(let i=0;i<count;i++){
      const n=e('span',null,'ux-seasonal-background-flake '+flakeCls,art);
      n.style.setProperty('--flake-x',`${3+r()*94}%`);
      n.style.setProperty('--flake-size',`${1.5+r()*2.5}px`);
      n.style.setProperty('--flake-alpha',`${.10+r()*.21}`);
      n.style.setProperty('--flake-dx',`${(r()-.5)*18}px`);
      n.style.setProperty('--flake-time',`${9+r()*8}s`);
      n.style.setProperty('--flake-delay',`${-r()*17}s`);
    }return art;
  }
  function makeStepArt(){
    const art=e('div','uxSeasonalStepArt','ux-seasonal-step-art',steps);art.setAttribute('aria-hidden','true');art.setAttribute('inert','');
    // Keep the snowbank in a fixed-height bottom-safe strip. It never stretches
    // through the five step buttons and never introduces a horizontal scrollbar.
    const v=sv('svg',{viewBox:'0 0 1000 16',preserveAspectRatio:'none',class:'ux-seasonal-step-ground','aria-hidden':'true',focusable:'false'},art);
    sv('path',{d:'M0 10 Q28 5 56 10 T115 9 T174 10 T233 9 T292 11 T350 9 T408 10 T466 8 T524 10 T583 9 T642 10 T701 8 T760 10 T819 9 T878 10 T937 9 T1000 8 L1000 16 L0 16Z',fill:'#c0dae8',opacity:'.46'},v);
    snowLayer(art,null,'ux-seasonal-step-snow','ux-seasonal-stepflake',42,822);
    return art;
  }
  function textPromo(d){if(!promo)return;promo.querySelector('.ux-seasonal-season').textContent=T(0)+' · '+localSeasonYear(d)+(TEXT[locale()]?'':' · English');promo.querySelector('.ux-seasonal-title-a').textContent=T(1);promo.querySelector('.ux-seasonal-title-b').textContent=T(2);promo.querySelector('.ux-seasonal-sub').textContent=T(3);}
  function mountSeason(d){
    if(hero&&!promo){hero.dataset.seasonal='on';heroArt=makeCozyArt();promoSnow=snowLayer(hero,'uxSeasonalPromoSnow','ux-seasonal-promo-snow','ux-seasonal-promoflake',32,441);const info=hero.querySelector('.ux-hero-info');if(info){promo=e('div','uxSeasonalPromo','ux-seasonal-promo');e('div',null,'ux-seasonal-season',promo);const head=e('div',null,'ux-seasonal-title',promo);e('span',null,'ux-seasonal-title-a',head);e('span',null,'ux-seasonal-title-b',head);e('p',null,'ux-seasonal-sub',promo);info.prepend(promo);}}
    if(steps&&!stepArt){steps.dataset.seasonal='on';stepArt=makeStepArt();}
    textPromo(d);
  }
  function removeSeason(){promo?.remove();heroArt?.remove();promoSnow?.remove();stepArt?.remove();promo=heroArt=promoSnow=stepArt=null;if(hero)delete hero.dataset.seasonal;if(steps)delete steps.dataset.seasonal;}
  function makeFireworks(parent){
    const {v}=makeArt(parent,'uxSeasonalMidnightArt','assets/seasonal_midnight_s30pro.webp','0 0 1672 941');
    const r=rand(2027);const stars=sv('g',{class:'ux-seasonal-sparks'},v);
    for(const [x,y] of [[944,355],[1009,175],[1138,264],[1450,166],[1555,419],[1540,428]]){sv('path',{d:`M${x-10} ${y}H${x+10}M${x} ${y-10}V${y+10}`,stroke:'#d6e8f0','stroke-width':2,opacity:.75,fill:'none'},stars);}
    const bursts=[[1120,287,156,'#ffd18a',.15],[1410,247,179,'#9dddff',2.2],[1320,415,120,'#ffe5b1',4.4],[1500,365,136,'#ffc779',6.9]];
    for(const [cx,cy,rad,color,delay] of bursts){const g=sv('g',{class:'ux-seasonal-firework',style:`--burst-delay:${delay}s;transform-origin:${cx}px ${cy}px`},v);for(let i=0;i<42;i++){
      const a=i/42*Math.PI*2+(r()-.5)*.045,dx=Math.cos(a),dy=Math.sin(a),distance=rad*(.65+r()*.4),x=cx+dx*distance,y=cy+dy*distance;
      sv('line',{x1:cx+dx*(distance-30),y1:cy+dy*(distance-30),x2:x,y2:y,stroke:color,'stroke-width':3.5,'stroke-linecap':'round',opacity:.8},g);sv('circle',{cx:x,cy:y,r:3+r()*2,fill:color},g);
    }}
  }
  function textGreeting(){if(!greeting||!activeYear)return;setText(greeting.querySelector('.ux-seasonal-midnight-label'),`00:00 · ${T(9)} ${activeYear}`);setText(greeting.querySelector('h2'),T(4));setText(greeting.querySelector('.ux-seasonal-thanks'),T(5));setText(greeting.querySelector('.ux-seasonal-wishes'),T(6));setText(greeting.querySelector('.ux-seasonal-signature'),T(7));greeting.setAttribute('aria-label',`${T(9)} ${activeYear}`);const close=greeting.querySelector('button');close.title=T(8);close.setAttribute('aria-label',T(8));}
  function stopGreetingMotion(){animEnd=0;if(animTimer!==null){clearTimeout(animTimer);animTimer=null;}if(greeting)greeting.dataset.motion='static';}
  function dismissGreeting(){stopGreetingMotion();activeYear=null;greeting?.remove();greeting=null;}
  function placeGreeting(){if(!greeting)return;const route=shell.currentRoute;
    const host=route==='home'?$('uxRoute-home'):route==='session'?$('uxSessionWorkspace'):null;
    if(host){if(greeting.parentElement!==host||host.firstElementChild!==greeting)host.prepend(greeting);}
    else{const h=$('uxRouteHeader');if(h&&h.nextElementSibling!==greeting)h.after(greeting);}
  }
  function showGreeting(y){
    if(activeYear===y)return;dismissGreeting();activeYear=y;
    greeting=e('section','uxSeasonalGreeting','ux-seasonal-greeting');greeting.setAttribute('role','region');makeFireworks(greeting);snowLayer(greeting,'uxSeasonalGreetingSnow','ux-seasonal-greeting-snow','ux-seasonal-greetingflake',26,2026);
    const copy=e('div',null,'ux-seasonal-greeting-copy',greeting);const label=e('div',null,'ux-seasonal-midnight-label',copy);const body=e('div',null,'ux-seasonal-greeting-status',copy);body.setAttribute('role','status');body.setAttribute('aria-live','polite');
    const h=e('h2',null,null,body);e('p',null,'ux-seasonal-thanks',body);e('p',null,'ux-seasonal-wishes',body);e('p',null,'ux-seasonal-signature',body);
    const close=e('button','uxSeasonalDismiss','ux-seasonal-dismiss',greeting);close.type='button';close.textContent='×';close.addEventListener('click',dismissGreeting);
    greeting.dataset.motion=staticMode()||document.hidden?'static':'play';textGreeting();placeGreeting();
    if(greeting.dataset.motion==='play'){animEnd=performance.now()+11000;animTimer=setTimeout(stopGreetingMotion,11000);}
  }
  function refreshMotion(){
    const running=!staticMode()&&!document.hidden;
    if(heroArt)heroArt.dataset.running=String(running&&shell.currentRoute==='home'&&intersections.home);
    if(promoSnow)promoSnow.dataset.running=String(running&&shell.currentRoute==='home'&&intersections.home);
    if(stepArt)stepArt.dataset.running=String(running&&shell.currentRoute==='session'&&intersections.session);
    if(greeting&&(!running||performance.now()>=animEnd))stopGreetingMotion();
  }
  function reconcile(d=new Date()){
    if(isSeason(d)){mountSeason(d);}else{removeSeason();if(activeYear!==null)dismissGreeting();}
    textGreeting();refreshMotion();
  }
  let prev=now(),quarantineUntil=0,timer=null,planned=0,calendarKey='';
  const calKey=d=>`${d.getFullYear()}-${d.getMonth()}-${d.getDate()}`;
  function poll(){
    timer=null;const cur=now(),dw=cur.wall-prev.wall,dm=cur.mono-prev.mono;
    // No false catch-up after a wall clock jump, long timer sleep or timezone change.
    if(dw<0||dm<0||Math.abs(dw-dm)>300||dw>planned+2000||dm>planned+2000||cur.offset!==prev.offset||cur.visible!==prev.visible)quarantineUntil=cur.mono+5000;
    const y=crossingYear(prev,cur,{lastYear,quarantineUntil});prev=cur;
    if(y!==null){lastYear=y;write(YEAR_KEY,y);showGreeting(y);}
    const d=new Date(cur.wall),ck=calKey(d);if(ck!==calendarKey){calendarKey=ck;reconcile(d);}
    schedule(cur.wall);
  }
  function schedule(wall=Date.now()){planned=delayFor(wall);timer=setTimeout(poll,planned);}
  function reschedule(){if(timer!==null)clearTimeout(timer);prev=now();schedule(prev.wall);}
  function resumeGuard(){stopGreetingMotion();prev=now();quarantineUntil=prev.mono+5000;reconcile(new Date(prev.wall));reschedule();}
  document.addEventListener('visibilitychange',resumeGuard);
  window.addEventListener('pageshow',ev=>{if(ev.persisted)resumeGuard();});
  window.addEventListener('pagehide',()=>{if(timer!==null){clearTimeout(timer);timer=null;}stopGreetingMotion();});
  window.addEventListener('astrolab:routechange',()=>{if(greeting){stopGreetingMotion();placeGreeting();}queueMicrotask(()=>reconcile());});
  reduce.addEventListener?.('change',()=>{if(reduce.matches)stopGreetingMotion();reconcile();});
  window.addEventListener('pywebviewready',()=>{lastYear=Math.max(lastYear,Number(read(YEAR_KEY))||0);reconcile();reschedule();});
  window.addEventListener('storage',ev=>{if(ev.key===YEAR_KEY)lastYear=Math.max(lastYear,Number(ev.newValue)||0);});
  new MutationObserver(()=>{textPromo(new Date());textGreeting();}).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
  calendarKey=calKey(new Date());reconcile();schedule(prev.wall);
})();
