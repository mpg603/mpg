// Phone layout. Four questions (Where? When? What? How many?) -> a short list for each -> the full widget.
// Only runs below 760px. The cards stay in the page (so videos, clocks and counters keep running); this chooses which one is shown
// and builds the live panels, the list and the transitions between them.
(()=>{
const mq=matchMedia('(max-width:759px)');
if(!mq.matches)return;
const root=document.documentElement,$=i=>document.getElementById(i),home=document.querySelector('.home'),pair=document.querySelector('.pair');
if(!home||!pair)return;
/* hold the home view until fonts and pictures are in (2s at most), then fade it in as one piece */
if(root.classList.contains('mob')&&!matchMedia('(prefers-reduced-motion: reduce)').matches){
  const t0=Date.now();let fonts=!document.fonts;if(document.fonts)document.fonts.ready.then(()=>{fonts=true});
  home.style.opacity='0';
  const show=()=>{const t=Date.now()-t0,pics=[...home.querySelectorAll('img')].every(i=>i.loading==='lazy'||!i.getAttribute('src')||i.complete);
    if(t<2000&&(t<600||!fonts||!pics))return setTimeout(show,80);
    home.style.transition='opacity .4s ease';home.style.opacity='1'};
  setTimeout(show,80);
}
mq.addEventListener('change',e=>{if(!e.matches)location.reload()});
const reduce=matchMedia('(prefers-reduced-motion: reduce)');
const es=()=>(root.lang||'').startsWith('es');
const clean=s=>(s||'').replace(/\s+/g,' ').trim();
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

/* ---------- what lives where ---------- */
const CATS=[
 {k:'where',en:'Where?',es:'¿Dónde?',ids:['sr','iss','eq','sm','rd','wx','sw'],acc:'#2b6e7f',
  sub:['Cameras, space, quakes, news, radio, extremes and trains.','Cámaras, espacio, sismos, noticias, radio, extremos y trenes.']},
 {k:'when',en:'When?',es:'¿Cuándo?',ids:['cell','clockcell','wv','sw'],acc:'#b8452c',
  sub:['Calendars, clocks, the next election and the next train.','Calendarios, relojes, la próxima elección y el próximo tren.']},
 {k:'what',en:'What?',es:'¿Qué?',ids:['an','ipa','fs','yt'],acc:'#5f7a22',
  sub:['Animals, sounds and songs.','Animales, sonidos y canciones.']},
 {k:'much',en:'How much?',es:'¿Cuánto?',ids:['hu','wk','emp','sw','wx','eq'],acc:'#a65f35',
  sub:['People, Wikipedia, the sun on the Empire, waits, extremes and quakes.','Personas, Wikipedia, el sol en el Imperio, esperas, extremos y sismos.']}];
const T={wk:['Wikipedia','Wikipedia'],sr:['Webcam','Cámara web'],iss:['Space station','Estación espacial'],eq:['Earthquakes','Terremotos'],wx:['World extremes','Extremos del mundo'],sm:['Local news, somewhere','Noticias locales, en algún lugar'],
 cell:['Calendar of the day','Calendario del día'],clockcell:['Clock of the day','Reloj del día'],an:['Newest animals','Animales nuevos'],ipa:['IPA sound of the day','Sonido IPA del día'],
 fs:['First Spins','Primeras escuchas'],yt:['Que viva YouTube','Que viva YouTube'],wr:['Latest writing','Última escritura'],hu:['Humans','Humanos'],emp:['The British Empire','El Imperio Británico'],wv:['The World Votes','El mundo vota'],rd:['Radio Somewhere','Radio en algún lugar'],sw:['NYC Subwaits','NYC Subwaits']};
const title=id=>T[id][es()?1:0],L=o=>es()?o.es:o.en;
const avail=id=>{const e=$(id);return !!e&&!e.hidden&&!e.dataset.gone};

/* ---------- reading the cards (works while they are hidden) ---------- */
const read=e=>{if(!e)return[];const out=[],w=document.createTreeWalker(e,NodeFilter.SHOW_TEXT,{acceptNode:n=>{for(let p=n.parentElement;p&&p!==e.parentElement;p=p.parentElement){const t=p.tagName;if(t==='SCRIPT'||t==='STYLE'||t==='SVG'||t==='svg'||p.hidden||(p.getAttribute&&p.getAttribute('aria-hidden')==='true'))return NodeFilter.FILTER_REJECT}return clean(n.nodeValue)?NodeFilter.FILTER_ACCEPT:NodeFilter.FILTER_REJECT}});while(w.nextNode())out.push(clean(w.currentNode.nodeValue));return out};
const tx=id=>read($(id)).join(' ');
const frameDoc=id=>{const f=$(id)&&$(id).querySelector('iframe');try{return f&&f.contentDocument&&f.contentDocument.body?f.contentDocument:null}catch(e){return null}};
const fq=(id,sels)=>{const d=frameDoc(id);if(!d)return '';for(const s of sels.split('|')){const e=d.querySelector(s);const t=e&&clean(e.textContent);if(t)return t}return ''};
const frameSrc=id=>{const f=$(id)&&$(id).querySelector('iframe');return f&&f.getAttribute('src')||''};
const calName=()=>fq('cell','.sf-name|h1|h2')||'';
const calDate=()=>fq('cell','.primary')||'';
const CLOCKS={classic:['A classic dial','Esfera clásica'],'24-hour':['A 24-hour dial','Esfera de 24 horas'],french:['French Revolutionary time','Hora revolucionaria francesa'],beat:['Internet beats','Tiempo Internet'],catalan:['Catalan quarter-hours','Cuartos a la catalana'],'binary-columns':['Time in binary','La hora en binario'],'binary-watch':['A binary watch','Reloj binario'],'binary-shapes':['Binary in shapes','Binario en formas'],bell:['Time told by bells','La hora a campanadas'],unix:['Seconds since 1970','Segundos desde 1970'],ethiopian:['Ethiopian time','Hora etíope'],swahili:['Swahili time','Hora suajili'],mars:['What time is it on Mars?','¿Qué hora es en Marte?'],thai:['The Thai six-hour clock','El reloj tailandés de seis horas'],hex:['Hexadecimal time','Hora hexadecimal'],sidereal:['Time by the stars','La hora según las estrellas'],molossia:['Molossia Standard Time','Hora oficial de Molossia']};
const clockId=()=>{const f=$('clockcell')&&$('clockcell').querySelector('iframe'),m=f&&/clocks\/([\w-]+)\.html/.exec(f.getAttribute('src')||'');return m&&CLOCKS[m[1]]?m[1]:''};
const camId=()=>{const a=[...document.querySelectorAll('#sr a')].map(x=>x.href).join(' ');const m=a.match(/[?&]v=([\w-]{11})/)||a.match(/youtu\.be\/([\w-]{11})/);return m?m[1]:''};
const camImg=()=>{const i=document.querySelector('#sr img');return i&&i.src&&/^https:/.test(i.src)?i.src:''};

/* ---------- the tiles move on every hour, counted in universal time, so everyone sees the same widget at the same moment ---------- */
const hourU=()=>Math.floor(Date.now()/36e5);

/* ---------- what each category card can preview. Time of day is never used: a phone already shows it. ---------- */
const imgOf=sel=>{const i=document.querySelector(sel);const u=i&&!i.hidden&&i.getAttribute('src');return u&&/^https:/.test(i.src)?i.src:''};
const first=(id,sel)=>{const e=$(id)&&$(id).querySelector(sel);return e?clean(e.textContent):''};
const longestWait=()=>{const l=$('sw-list');if(!l||l.hidden||!l.lastElementChild)return null;const li=l.lastElementChild,g=c=>{const e=li.querySelector(c);return e?clean(e.textContent):''},n=g('.sw-n'),svg=li.querySelector('.sw-bul'),r=svg?(svg.getAttribute('aria-label')||'').replace(/\s*train$/i,''):'';return /^\d+$/.test(n)?{n,st:g('.sw-st'),to:g('.sw-de'),r}:null};
const SWCOL={1:'#EE352E',2:'#EE352E',3:'#EE352E',4:'#00933C',5:'#00933C',6:'#00933C',7:'#B933AD',A:'#0039A6',C:'#0039A6',E:'#0039A6',B:'#FF6319',D:'#FF6319',F:'#FF6319',M:'#FF6319',G:'#6CBE45',J:'#996633',Z:'#996633',L:'#A7A9AC',N:'#FCCC0A',Q:'#FCCC0A',R:'#FCCC0A',W:'#FCCC0A',S:'#808183'};
const bulHTML=r=>{r=SWCOL[r]?r:'S';const dk=/^[NQRW]$/.test(r);return '<svg class="pn-bul" viewBox="0 0 30 30" aria-hidden="true"><path d="M15 1a14 14 0 1 0 0 28 14 14 0 0 0 0-28Z" fill="'+SWCOL[r]+'"/><text x="15" y="15" dy=".35em" text-anchor="middle" font-size="19" font-weight="700" fill="'+(dk?'#111':'#fff')+'">'+r+'</text></svg>'};
/* ---------- a small symbol for tiles with no photo, bottom right, like the IPA letter and the subway bullet ---------- */
const arc=(parts,rest,r=17,w=9)=>{const c=2*Math.PI*r;let o=0,h='<circle cx="26" cy="26" r="'+r+'" fill="none" stroke="'+rest+'" stroke-width="'+w+'"/>';
 for(const [f,col] of parts){const l=Math.max(0,Math.min(1,f))*c;if(l>0.4){h+='<circle cx="26" cy="26" r="'+r+'" fill="none" stroke="'+col+'" stroke-width="'+w+'" stroke-dasharray="'+l.toFixed(2)+' '+(c-l).toFixed(2)+'" stroke-dashoffset="'+(-o).toFixed(2)+'" transform="rotate(-90 26 26)"/>'}o+=l}return h};
const ICON={
 iss:()=>'<g fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><circle cx="26" cy="26" r="11"/><ellipse cx="26" cy="26" rx="23" ry="9" transform="rotate(-28 26 26)" opacity=".7"/></g><circle cx="43" cy="16.5" r="3.8" fill="#ffd166"/>',
 eq:()=>'<g fill="none" stroke="currentColor" stroke-width="2.4"><circle cx="26" cy="26" r="11" opacity=".9"/><circle cx="26" cy="26" r="19" opacity=".55"/><circle cx="26" cy="26" r="25" opacity=".28"/></g><circle cx="26" cy="26" r="4.6" fill="#ff8a65"/>',
 wx:()=>'<rect x="20.5" y="4" width="11" height="31" rx="5.5" fill="none" stroke="currentColor" stroke-width="2.4"/><line x1="26" y1="14" x2="26" y2="37" stroke="#ff8a65" stroke-width="4.4" stroke-linecap="round"/><circle cx="26" cy="39" r="9" fill="#ff8a65"/>',
 wk:()=>arc([[.44,'#4b3fa8'],[.13,'#1f7c8c'],[.1,'#c4472a'],[.08,'#d4a82a']],'#b9b6c9'),
 emp:()=>{const f=parseFloat((tx('emp-lp')||'').replace(',','.'))/100||0;return arc([[f,'#E9D7A2']],'#020E30')+'<circle cx="26" cy="26" r="21.8" fill="none" stroke="rgba(255,255,255,.35)" stroke-width="1"/><circle cx="26" cy="26" r="12.2" fill="none" stroke="rgba(255,255,255,.35)" stroke-width="1"/>'},
 wv:()=>'<rect x="6" y="26" width="40" height="22" rx="4" fill="currentColor"/><rect x="17" y="31" width="18" height="3.6" rx="1.8" fill="#fffdf8"/><path d="M15 22 18.5 5h15L37 22z" fill="#fffdf8" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="m21.5 13 3.2 3.2 6-6.7" fill="none" stroke="#b8452c" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>',
 rd:()=>'<rect x="4" y="15" width="44" height="31" rx="7" fill="currentColor"/><path d="M33 15 44 5" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/><rect x="26" y="21" width="17" height="8" rx="2" fill="#ffe0a0"/><g fill="#fffdf8" opacity=".85"><circle cx="12" cy="24" r="1.6"/><circle cx="18" cy="24" r="1.6"/><circle cx="12" cy="30" r="1.6"/><circle cx="18" cy="30" r="1.6"/><circle cx="12" cy="36" r="1.6"/><circle cx="18" cy="36" r="1.6"/></g><circle cx="38" cy="37" r="5" fill="#e7793c"/>',
 hu:()=>'<circle cx="26" cy="15" r="8.5" fill="currentColor"/><path d="M8 47c0-11 8-17.5 18-17.5S44 36 44 47z" fill="currentColor"/>'};
const symHTML=x=>{if(!x||x.img||x.kind==='ipa'||!ICON[x.id])return '';let h='';try{h=ICON[x.id](x)}catch(e){}return h?'<svg class="pn-sym" data-sym="'+x.id+'" viewBox="0 0 52 52" aria-hidden="true">'+h+'</svg>':''};
const C={
 sr:()=>{if(!avail('sr'))return null;const id=camId(),img=camImg(),place=tx('sr-place');if(!place)return null;
   return{id:'sr',k:es()?'Cámara en directo':'Live webcam',v:place,s:tx('sr-spot'),img:id?'https://i.ytimg.com/vi/'+id+'/hqdefault_live.jpg':img}},
 iss:()=>{if(!avail('iss'))return null;const v=tx('iss-over')||tx('iss-reg');return v?{id:'iss',k:es()?'Estación espacial':'Space station',v,s:es()?'Pasando por encima ahora':'Passing overhead now'}:null},
 eq:()=>{if(!avail('eq'))return null;const v=tx('eq-big');return v?{id:'eq',k:es()?'Terremotos':'Earthquakes',v,s:''}:null},
 rd:()=>{if(!avail('rd'))return null;const w=document.getElementById('rd'),v=(w&&w.dataset.where)||tx('rd-country'),s=tx('rd-station');return v&&v!=='—'?{id:'rd',k:es()?'Radio en algún lugar':'Radio somewhere',v,s}:null},
 sm:()=>{if(!avail('sm'))return null;const v=tx('sm-place');return v?{id:'sm',k:es()?'Noticias locales':'Local news',v,s:first('sm','.sm-title'),img:imgOf('#sm-img')}:null},
 wx:()=>{const v=first('wx','.wx-value'),k=first('wx','.wx-label');return avail('wx')&&v&&k?{id:'wx',k:(es()?'Extremos del mundo: ':'World extremes: ')+k,v,s:first('wx','.wx-place')}:null},
 sw:()=>{const w=avail('sw')&&longestWait();if(!w)return null;const to=/^to\s/i.test(w.to)?w.to:(es()?'Hacia ':'To ')+w.to;return{id:'sw',kind:'sw',k:es()?'La espera más larga en Nueva York':'Longest wait in New York City',v:w.n+' min',s:w.st?w.st+(w.to?', '+to:''):to,r:w.r}},
 cell:()=>{if(!avail('cell'))return null;const n=calName(),d=calDate();return n&&d?{id:'cell',k:es()?'Hoy en el calendario: '+n:'Today on the '+n+' calendar',v:d,s:es()?'Un calendario distinto cada día':'A different calendar every day',mini:frameSrc('cell')}:null},
 clockcell:()=>{const id=clockId();return avail('clockcell')&&id?{id:'clockcell',k:es()?'El reloj de hoy':"Today's clock",v:CLOCKS[id][es()?1:0],s:es()?'Otra manera de decir la hora':'Another way to tell the time',mini:frameSrc('clockcell')}:null},
 an:()=>{const v=tx('an-n');return avail('an')&&v?{id:'an',kind:'an',k:es()?'Animal nuevo':'Newest animal',v,s:tx('an-k'),img:imgOf('#an-img')}:null},
 ipa:()=>{const v=tx('ipa-sym');return avail('ipa')&&v?{id:'ipa',kind:'ipa',k:es()?'Sonido del día':'Sound of the day',v,s:tx('ipa-name')}:null},
 fs:()=>{const v=tx('fs-t');return avail('fs')&&v?{id:'fs',kind:'fs',k:es()?'Última primera escucha':'Latest first spin',v,s:tx('fs-a'),img:imgOf('#fs-cover img')}:null},
 wk:()=>{const v=tx('wk-n');return avail('wk')&&v&&v!=='—'?{id:'wk',kind:'hu',k:es()?'Ediciones en Wikipedia, desde siempre':'Wikipedia edits, ever',v,s:es()?'en todos los idiomas, contando en directo':'in every language, counting live',live:'wk'}:null},
 emp:()=>{const v=tx('emp-km');return avail('emp')&&v&&v!=='—'?{id:'emp',kind:'hu',k:es()?'Luz del sol en el Imperio Británico':'Sunlight on the British Empire',v,s:es()?'con sol ahora mismo':'in sunlight right now',live:'emp'}:null},
 wv:()=>{if(!avail('wv'))return null;const v=first('wv','.wv-when').replace(/\u00a0/g,'').trim(),c=first('wv','.wv-c'),ty=first('wv','.wv-type');return v&&c?{id:'wv',k:es()?'El mundo vota: próxima elección':'The World Votes: next election',v,s:c+(ty?', '+ty:'')}:null},
 hu:()=>{const v=tx('hu-now');return avail('hu')&&v?{id:'hu',kind:'hu',k:es()?'Humanos vivos ahora':'Humans alive right now',v,s:tx('hu-ever')?tx('hu-ever')+(es()?' han nacido en total':' ever born'):'',live:'hu'}:null},
 yt:()=>avail('yt')?{id:'yt',k:'¡Que viva YouTube!',v:'',s:'',img:imgOf('.yt-play img')}:null};
/* Each widget sits in one list only, so two tiles can never show the same one. Every hour each tile moves to the next in its list. */
const PREV={where:['sr','iss','sm','eq','rd'],when:['wv','cell','sw','clockcell'],what:['an','fs','ipa','yt'],much:['hu','emp','wk','wx']};
/* Where? always opens on the webcam and its picture; the other tiles take turns by the hour */
const startAt=c=>c.k==='where'?0:(hourU()+CATS.indexOf(c))%PREV[c.k].length;
const lead=c=>PREV[c.k][startAt(c)];
const previews=c=>{const l=PREV[c.k],n=l.length,start=startAt(c),out=[];
 for(let j=0;j<n;j++){const id=l[(start+j)%n];let x=null;try{x=C[id]()}catch(e){}if(x)out.push(x)}return out};

/* ---------- a live miniature of the real calendar or clock: the same page, shrunk, with only its face in the window ---------- */
const MINI=100,MINIW=360;
const miniHTML=x=>x.mini?'<span class="pn-mini" aria-hidden="true"><iframe tabindex="-1" scrolling="no" src="'+esc(x.mini)+'"></iframe></span>':'';
function face(d){
 const big=l=>l.map(e=>[e,e.getBoundingClientRect()]).filter(p=>p[1].width>40&&p[1].height>20).sort((a,b)=>b[1].width*b[1].height-a[1].width*a[1].height)[0];
 return big([...d.querySelectorAll('svg,canvas')])||big([...d.querySelectorAll('.primary,.time,.readout,output,time')])||big([...d.querySelectorAll('article,main,body')]);
}
function frameMini(box){
 const f=box.firstChild;let d=null;try{d=f.contentDocument}catch(e){}
 if(!d||!d.body)return;
 const hit=face(d);if(!hit)return;
 [d.documentElement,d.body,...d.querySelectorAll('main,.card')].forEach(e=>e.style.setProperty('background','transparent','important'));
 const r=hit[1],k=Math.min(MINI/r.width,MINI/r.height);
 f.style.height=Math.max(MINIW,Math.ceil(r.bottom+20))+'px';
 f.style.transform='translate('+((MINI-r.width*k)/2-r.left*k)+'px,'+((MINI-r.height*k)/2-r.top*k)+'px) scale('+k+')';
 box.classList.add('ok');
}
/* the faces draw themselves a moment after loading, so look again a few times */
function mountMini(box){const f=box.firstChild;f.addEventListener('load',()=>[60,500,1500,3500].forEach(t=>setTimeout(()=>frameMini(box),t)))}

const nav=$('mn'),bar=$('mn-bar'),ph=$('mn-ph'),dotsEl=$('mn-dots'),wr=$('wr');
if(wr)home.appendChild(wr);   /* the writing card sits under the categories */
const calm=()=>reduce.matches?'auto':'smooth';

/* ---------- Pick of the hour: a row you swipe. The browser does the scrolling; nothing here listens to touches. ---------- */
const H=window.mpgHome;
let hrIds=[],hrAt=0,hrShown=[],hrHour=-1,hrKeep='';
const hrWait=Date.now();
const gap=28;
/* card width plus gap, and each card's height: measured when they change, never during a swipe */
let stepW=0;const tall=new Map(),PAD=36; /* room under the cards for the drop of the arc */
const step=()=>stepW||pair.clientWidth;
/* the row is as tall as the card in front; CSS eases the change */
function setH(i){const h=tall.get(hrShown[i]);if(h>9&&pair.style.height!==h+PAD+'px')pair.style.height=h+PAD+'px'}
function measure(){const e=hrShown.length&&$(hrShown[0]);if(!e)return;stepW=e.offsetWidth+gap;hrShown.forEach(id=>tall.set(id,$(id).offsetHeight))}
/* The browser snaps to these fixed invisible markers, never to the cards, so a card can tilt without moving the place it stops at */
let marks=[];
function setMarks(){marks.forEach(m=>m.remove());marks=hrShown.map((id,i)=>{const m=document.createElement('i');m.className='hr-snap';m.setAttribute('aria-hidden','true');m.style.left=i*step()+'px';pair.appendChild(m);return m})}
/* the cards ride an arc: each one tilts and drops as it leaves, in step with the finger */
function tilt(){const w=step();hrShown.forEach((id,i)=>{const e=$(id);if(!e)return;const d=reduce.matches?0:Math.max(-1,Math.min(1,i-pair.scrollLeft/w));
 e.style.rotate=d?(d*7).toFixed(2)+'deg':'';e.style.translate=d?'0 '+(d*d*36).toFixed(1)+'px':'';e.style.opacity=Math.abs(d)>.98?'0':''})}
const untilt=e=>{e.style.rotate=e.style.translate=e.style.opacity=''};
/* once per visit the front card leans aside to show there is another beside it */
let nudged=false;
function nudge(){if(nudged||reduce.matches||hrShown.length<2)return;nudged=true;
 setTimeout(()=>{if(root.dataset.mv!=='home'||hrAt!==0||pair.scrollLeft>1)return;
  hrShown.slice(0,2).forEach(id=>$(id).animate([{translate:'0px',rotate:'0deg'},{translate:'-56px',rotate:'-3deg',offset:.4},{translate:'-56px',rotate:'-3deg',offset:.6},{translate:'0px',rotate:'0deg'}],{duration:1100,easing:'ease-in-out'}))},2200)}
function hrList(){const h=H.hourNo();if(h===hrHour&&hrIds.length)return;hrHour=h;hrIds=H.order(h);hrAt=0}
const usable=id=>{const e=$(id);return !!e&&!e.dataset.gone&&!e.hidden};
function hrSync(){
 if(root.dataset.mv!=='home')return;
 hrList();
 const first=hrIds.find(id=>{const e=$(id);return e&&!e.dataset.gone});
 /* give the chosen widget up to five seconds to load before moving on, so the front card does not change under the visitor */
 if(!hrShown.length&&first&&!usable(first)&&Date.now()-hrWait<5000)return;
 const kept=hrShown.filter(usable),ids=kept.concat(hrIds.filter(id=>usable(id)&&!kept.includes(id))).slice(0,6);
 if(ids.join()===hrShown.join())return;
 const cur=hrShown[hrAt]||hrKeep;
 hrShown=ids;
 pair.querySelectorAll('.m-on').forEach(e=>{e.classList.remove('m-on','m-far');e.style.order='';untilt(e);ro.unobserve(e)});
 ids.forEach((id,i)=>{const e=$(id);e.classList.add('m-on');e.style.order=i;ro.observe(e)});
 hrAt=Math.max(0,ids.indexOf(cur));hrSeen=hrAt;
 pair.hidden=false;ph.hidden=!!ids.length;bar.classList.toggle('on',ids.length>1);
 dotsEl.innerHTML=ids.map((id,i)=>'<button type="button" data-hr="'+i+'" aria-label="'+esc(title(id))+'"></button>').join('');
 measure();setMarks();
 pair.scrollLeft=hrAt*step();
 hrMark();
}
function hrMark(){
 hrShown.forEach((id,i)=>{const e=$(id);e.classList.toggle('m-far',Math.abs(i-hrAt)>1);e.inert=i!==hrAt});
 [...dotsEl.children].forEach((d,i)=>d.setAttribute('aria-current',i===hrAt?'true':'false'));
 setH(hrAt);tilt();nudge();
}
const ro=new ResizeObserver(l=>{if(root.dataset.mv!=='home'||!hrShown.length)return;const was=stepW;
 l.forEach(x=>{if(hrShown.includes(x.target.id))tall.set(x.target.id,x.target.offsetHeight)});
 const e=$(hrShown[0]);if(e.offsetWidth)stepW=e.offsetWidth+gap;
 if(was!==stepW){setMarks();pair.scrollLeft=hrAt*step()}
 setH(hrSeen)});
let hrT=0,hrSeen=0;
pair.addEventListener('scroll',()=>{if(root.dataset.mv!=='home')return;clearTimeout(hrT);tilt();
 /* while two cards are in view the row is as tall as the taller one, so neither is cut off */
 {const f=Math.max(0,pair.scrollLeft/step()),h=Math.max(tall.get(hrShown[Math.floor(f+.02)])||0,tall.get(hrShown[Math.ceil(f-.02)])||0);if(h>9&&pair.style.height!==h+PAD+'px')pair.style.height=h+PAD+'px'}
 const i=Math.max(0,Math.min(hrShown.length-1,Math.round(pair.scrollLeft/step())));
 if(i!==hrSeen){hrSeen=i;[...dotsEl.children].forEach((d,n)=>d.setAttribute('aria-current',n===i?'true':'false'));
  hrShown.forEach((id,n)=>{if(Math.abs(n-i)<=1)$(id).classList.remove('m-far')})}
 hrT=setTimeout(()=>{hrAt=i;hrMark()},140)},{passive:true});
bar.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;const n=hrShown.length;if(!n)return;
 const i=b.dataset.hr!=null?+b.dataset.hr:(hrAt+(+b.dataset.step)+n)%n;
 $(hrShown[i]).classList.remove('m-far');pair.scrollTo({left:i*(step()),behavior:calm()})});
function hrOff(){hrKeep=hrShown[hrAt]||hrKeep;pair.querySelectorAll('.m-on').forEach(e=>{e.classList.remove('m-on','m-far');e.style.order='';e.inert=false;untilt(e);ro.unobserve(e)});marks.forEach(m=>m.remove());marks=[];pair.scrollLeft=0;pair.style.height='';hrSeen=0;hrShown=[];bar.classList.remove('on');ph.hidden=true}

/* ---------- the four category cards ---------- */
const at={},swiped={};  /* which preview each card is showing, and whether the visitor chose it */
const born=Date.now();
const sigOf=x=>x.id+'~'+(x.img?1:0)+'~'+(x.r||'')+'~'+(x.mini||'');
function slideHTML(c,x){
 return '<button type="button" class="pn-sl'+(x.img?' has-img':'')+'" data-go="'+c.k+'/'+x.id+'" data-id="'+x.id+'"'+(x.kind?' data-kind="'+x.kind+'"':'')+(x.r||x.mini||symHTML(x)?' data-sym="1"':'')+(x.mini?' data-mini="1"':'')+'>'
  +(x.img?'<img class="pn-img" alt="" decoding="async" loading="lazy" referrerpolicy="no-referrer" src="'+esc(x.img)+'">':'')
  +(x.r?bulHTML(x.r):x.mini?miniHTML(x):symHTML(x))+'<span class="pn-body"><span class="pn-k">'+esc(x.k)+'</span><span class="pn-v">'+esc(x.v)+'</span><span class="pn-s">'+esc(x.s)+'</span></span></button>';
}
const cardOf=k=>nav.querySelector('.pn[data-cat="'+k+'"]');
function tone(card){const t=card.querySelector('.pn-track'),i=Math.max(0,Math.round(t.scrollLeft/(t.clientWidth||1))),sl=t.children[i];
 [...card.querySelector('.pn-dots').children].forEach((d,n)=>d.classList.toggle('on',n===i));
 card.dataset.tone=sl&&sl.classList.contains('has-img')?'img':sl&&sl.dataset.kind==='sw'?'sw':'';
 if(sl)at[card.dataset.cat]=sl.dataset.id}
function fill(c){
 const card=cardOf(c.k),track=card.querySelector('.pn-track'),list=previews(c);
 /* a new hour starts every tile afresh, even one the visitor had swiped */
 if(+card.dataset.hour!==hourU()){card.dataset.hour=hourU();swiped[c.k]=0;delete card.dataset.sig}
 const q=card.querySelector('.pn-q');if(q.textContent!==L(c))q.textContent=L(c);
 if(!list.length)return;
 if(!card.dataset.sig&&list[0].id!==lead(c)&&Date.now()-born<3500)return;
 if(card.dataset.sig&&swiped[c.k]){const old=[...track.children].map(x=>x.dataset.id),pos=x=>{const i=old.indexOf(x.id);return i<0?99:i};list.sort((a,b)=>pos(a)-pos(b))}
 const sig=list.map(sigOf).join('|');
 if(card.dataset.sig===sig){
  list.forEach((x,i)=>{const sl=track.children[i],set=(sel,v)=>{const e=sl.querySelector(sel);if(e&&e.textContent!==v)e.textContent=v};
   set('.pn-k',x.k);set('.pn-v',x.v);set('.pn-s',x.s);
   const im=sl.querySelector('.pn-img');if(im&&im.getAttribute('src')!==x.img)im.setAttribute('src',x.img)});
  return}
 /* never rebuild a row while a finger is on the screen */
 if(card.dataset.sig&&Date.now()-lastTouch<1500)return;
 card.dataset.sig=sig;
 track.innerHTML=list.map(x=>slideHTML(c,x)).join('');
 track.querySelectorAll('.pn-img').forEach(im=>im.addEventListener('error',()=>{im.parentElement.classList.remove('has-img');im.remove();tone(card)},{once:true}));
 card.querySelector('.pn-dots').innerHTML=list.length>1?list.map(()=>'<i></i>').join(''):'';
 const keep=swiped[c.k]?list.findIndex(x=>x.id===at[c.k]):0;
 track.scrollLeft=keep>0?keep*track.clientWidth:0;
 track.querySelectorAll('.pn-mini').forEach(mountMini);
 tone(card);
}
const fillAll=()=>{if(root.dataset.mv==='home')CATS.forEach(fill)};
nav.querySelectorAll('.pn').forEach(card=>{let t=0;card.querySelector('.pn-track').addEventListener('touchstart',()=>{swiped[card.dataset.cat]=1},{passive:true});card.querySelector('.pn-track').addEventListener('scroll',()=>{clearTimeout(t);t=setTimeout(()=>tone(card),80)},{passive:true})});

/* ---------- routing ---------- */
const depth=v=>v==='home'?0:1;
function parse(){let h=decodeURIComponent(location.hash.replace(/^#/,''));if(/^many(\/|$)/.test(h))h='much'+h.slice(4);const [k,id]=h.split('/'),c=CATS.find(x=>x.k===k);
 if(!c)return{v:'home'};return{v:'list',c,id:id&&c.ids.includes(id)?id:''}}
const keyOf=st=>st.v+'|'+(st.c?st.c.k:'');
let lastView='',lastData='',lastSt=null,pushed=0,busy=false,again=false;
const scrolls={};
let lastTouch=0;for(const ev of ['touchstart','touchmove','touchend','scroll','wheel'])addEventListener(ev,()=>{lastTouch=Date.now()},{passive:true,capture:true});
const list=$('mn-list');
function listHTML(st){
 return '<button type="button" class="mn-back" data-go=""><span aria-hidden="true">‹</span>'+(es()?'Inicio':'Home')+'</button>'
  +'<div class="mn-hd"><span class="mn-k" style="color:'+st.c.acc+'">'+(es()?'Explorar':'Explore')+'</span><h2 class="mn-h">'+esc(L(st.c))+'</h2><p class="mn-sub">'+esc(st.c.sub[es()?1:0])+'</p></div>';
}
function paint(st){
 hrOff();root.dataset.mv=st.v;
 if(st.v==='list'){list.innerHTML=listHTML(st);st.c.ids.filter(avail).forEach((id,i)=>{const e=$(id);e.style.order=i;e.classList.add('m-on')});pair.hidden=false}
 else{list.innerHTML='';pair.hidden=true;ph.hidden=false;fillAll();hrSync()}
}
$('mn-hrl').innerHTML=(es()?'Selección de la hora':'Pick of the hour')+'<span style="display:inline-block;margin-left:1em;opacity:.7">'+(es()?'Desliza':'Swipe')+'</span>';

/* ---------- opening and closing, the way iOS does it: the card grows into the page and shrinks back into its place ---------- */
const EASE='cubic-bezier(.32,.72,0,1)';
function overlay(card){
 const o=document.createElement('div');o.className='mn-ex';o.style.background=getComputedStyle(card).backgroundColor;
 const id=at[card.dataset.cat],im=card.querySelector('[data-id="'+id+'"] .pn-img');if(im){o.appendChild(im.cloneNode());o.appendChild(document.createElement('i'))}
 const q=card.querySelector('.pn-q'),b=document.createElement('b');b.textContent=q.textContent;b.style.color=getComputedStyle(q).color;o.appendChild(b);
 document.body.appendChild(o);return o;
}
const boxOf=r=>({top:r.top+'px',left:r.left+'px',width:r.width+'px',height:r.height+'px',borderRadius:'24px'});
const FULL={top:'0px',left:'0px',width:'100vw',height:'100dvh',borderRadius:'0px'};
const run=(o,from,to,ms)=>o.animate([from,to],{duration:ms,easing:EASE,fill:'forwards'}).finished.catch(()=>{});
async function openTile(card,apply){
 busy=true;const r=card.getBoundingClientRect(),o=overlay(card);Object.assign(o.style,boxOf(r));
 await run(o,boxOf(r),FULL,460);
 apply();
 await o.animate([{opacity:1},{opacity:0}],{duration:260,easing:'ease-out',fill:'forwards'}).finished.catch(()=>{});
 o.remove();done();
}
async function closeTile(k,apply){
 busy=true;apply();
 const card=cardOf(k);
 if(!card){done();return}
 const r=card.getBoundingClientRect(),o=overlay(card);card.style.visibility='hidden';Object.assign(o.style,FULL);
 await run(o,FULL,boxOf(r),420);
 card.style.visibility='';o.remove();done();
}
function done(){busy=false;if(again){again=false;render()}}

/* ---------- moving between views ---------- */
function render(force){
 if(busy){again=true;return}
 const st=parse(),view=keyOf(st),changed=view!==lastView;
 const data=st.v==='list'?[es(),st.c.ids.filter(avail).join()].join('|'):'';
 if(st.v==='home'&&!changed&&!force){fillAll();hrSync();return}
 if(!force&&!changed&&data===lastData)return;
 const prev=lastSt;lastView=view;lastData=data;lastSt=st;
 if(changed&&prev)scrolls[keyOf(prev)]=scrollY;
 const back=!!prev&&depth(st.v)<depth(prev.v);
 const apply=()=>{paint(st);
  if(changed||force){
   if(st.v==='list'){setTimeout(()=>{dispatchEvent(new Event('resize'));dispatchEvent(new Event('mpg:layout'));if(st.id&&$(st.id))$(st.id).scrollIntoView({block:'start'})},60)}
   if(!(st.v==='list'&&st.id))scrollTo(0,back?(scrolls[view]||0):0)}};
 if(changed&&prev&&!reduce.matches){
  if(!back&&st.v==='list'){openTile(cardOf(st.c.k),apply);return}
  if(back&&prev.v==='list'){closeTile(prev.c.k,apply);return}
 }
 apply();
}
function forward(g){pushed++;location.hash=g;render(true)}
home.addEventListener('click',e=>{const b=e.target.closest('#mn [data-go],#mn-list [data-go]');if(!b||busy)return;const g=b.getAttribute('data-go');
 if(b.classList.contains('mn-back')){
  if(pushed>0){pushed--;history.back()}else{history.replaceState(null,'',g?'#'+g:location.pathname+location.search);render(true)}
  return}
 forward(g)});
const onNav=()=>{const was=lastSt?depth(lastSt.v):0,now=depth(parse().v);if(now<was&&pushed>0)pushed=Math.max(0,pushed-(was-now));render()};
addEventListener('hashchange',onNav);addEventListener('popstate',onNav);
addEventListener('mpg:layout',()=>{if(root.dataset.mv==='home'){measure();setH(hrAt)}});
render(true);
/* fill the cards as their information arrives: quickly while the page loads, then every few seconds */
let n=0;(function again_(){setTimeout(()=>{if(!document.hidden)render();again_()},++n<16?400:4000)})();
})();
