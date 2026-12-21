// Phone layout. Four questions (Where? When? What? How many?) -> a short list for each -> the full widget.
// Only runs below 760px. The cards stay in the page (so videos, clocks and counters keep running); this chooses which one is shown
// and builds the live panels, the list and the transitions between them.
(()=>{
const mq=matchMedia('(max-width:759px)');
if(!mq.matches)return;
const root=document.documentElement,$=i=>document.getElementById(i),home=document.querySelector('.home'),pair=document.querySelector('.pair');
if(!home||!pair)return;
root.classList.add('mob');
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
const T={sr:['Webcam','Cámara web'],iss:['Space station','Estación espacial'],eq:['Earthquakes','Terremotos'],wx:['World extremes','Extremos del mundo'],sm:['Local news, somewhere','Noticias locales, en algún lugar'],
 cell:['Calendar of the day','Calendario del día'],clockcell:['Clock of the day','Reloj del día'],an:['Newest animals','Animales nuevos'],ipa:['IPA sound of the day','Sonido IPA del día'],
 fs:['First Spins','Primeras escuchas'],yt:['Que viva YouTube','Que viva YouTube'],wr:['Latest writing','Última escritura'],hu:['Humans','Humanos'],emp:['The British Empire','El Imperio Británico'],wv:['The World Votes','El mundo vota'],rd:['Radio Somewhere','Radio en algún lugar'],sw:['NYC Subwaits','NYC Subwaits']};
const title=id=>T[id][es()?1:0],L=o=>es()?o.es:o.en;
const avail=id=>{const e=$(id);return !!e&&!e.hidden&&!e.dataset.gone};

/* ---------- reading the cards (works while they are hidden) ---------- */
const read=e=>{if(!e)return[];const out=[],w=document.createTreeWalker(e,NodeFilter.SHOW_TEXT,{acceptNode:n=>{for(let p=n.parentElement;p&&p!==e.parentElement;p=p.parentElement){const t=p.tagName;if(t==='SCRIPT'||t==='STYLE'||t==='SVG'||t==='svg'||p.hidden||(p.getAttribute&&p.getAttribute('aria-hidden')==='true'))return NodeFilter.FILTER_REJECT}return clean(n.nodeValue)?NodeFilter.FILTER_ACCEPT:NodeFilter.FILTER_REJECT}});while(w.nextNode())out.push(clean(w.currentNode.nodeValue));return out};
const tx=id=>read($(id)).join(' ');
const frameDoc=id=>{const f=$(id)&&$(id).querySelector('iframe');try{return f&&f.contentDocument&&f.contentDocument.body?f.contentDocument:null}catch(e){return null}};
const fq=(id,sels)=>{const d=frameDoc(id);if(!d)return '';for(const s of sels.split('|')){const e=d.querySelector(s);const t=e&&clean(e.textContent);if(t)return t}return ''};
const fre=(id,re)=>{const d=frameDoc(id);if(!d)return '';const m=clean(d.body.innerText||d.body.textContent).match(re);return m?m[0]:''};
const localTime=()=>new Intl.DateTimeFormat(es()?'es':'en',{hour:'numeric',minute:'2-digit'}).format(new Date());
const localDate=()=>new Intl.DateTimeFormat(es()?'es':'en',{weekday:'long',day:'numeric',month:'long'}).format(new Date());
const clockNow=()=>fq('clockcell','#sub|#time|#readout|#digital')||fre('clockcell',/\b\d{1,2}:\d{2}(?::\d{2})?\s?(?:[ap]\.?m\.?)?/i)||'';
const clockName=()=>fq('clockcell','h1')||'';
const calName=()=>fq('cell','.sf-name|h1|h2')||'';
const calDate=()=>fq('cell','.primary|#stamp')||'';
const camId=()=>{const a=[...document.querySelectorAll('#sr a')].map(x=>x.href).join(' ');const m=a.match(/[?&]v=([\w-]{11})/)||a.match(/youtu\.be\/([\w-]{11})/);return m?m[1]:''};
const camImg=()=>{const i=document.querySelector('#sr img');return i&&i.src&&/^https:/.test(i.src)?i.src:''};

/* ---------- each day gets its own order and its own thumbnails (day turns over at 4am New York, same as the desktop) ---------- */
const dayNo=(()=>{const p={};new Intl.DateTimeFormat('en-US',{timeZone:'America/New_York',year:'numeric',month:'numeric',day:'numeric',hour:'numeric',hourCycle:'h23'}).formatToParts(new Date()).forEach(x=>{p[x.type]=x.value});return Math.floor(Date.UTC(+p.year,+p.month-1,+p.day,+p.hour-4)/864e5)})();
const rng=a=>()=>{a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const perm=(seed,n)=>{const r=rng(seed),a=[...Array(n).keys()];for(let i=n-1;i>0;i--){const j=Math.floor(r()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a};
const order=(()=>{const y=perm((dayNo-1)*7919+13,CATS.length);let p=perm(dayNo*7919+13,CATS.length),s=1;while(p.every((x,i)=>x===y[i])&&s<9)p=perm(dayNo*7919+13+s++,CATS.length);return p})();

/* ---------- what each tile can show: one candidate per widget, the day picks which ---------- */
const imgOf=sel=>{const i=document.querySelector(sel);const u=i&&!i.hidden&&i.getAttribute('src');return u&&/^https:/.test(i.src)?i.src:''};
const first=(id,sel)=>{const e=$(id)&&$(id).querySelector(sel);return e?clean(e.textContent):''};
const longestWait=()=>{const l=$('sw-list');if(!l||l.hidden||!l.lastElementChild)return null;const li=l.lastElementChild,g=c=>{const e=li.querySelector(c);return e?clean(e.textContent):''},n=g('.sw-n'),svg=li.querySelector('.sw-bul'),r=svg?(svg.getAttribute('aria-label')||'').replace(/\s*train$/i,''):'';return /^\d+$/.test(n)?{n,st:g('.sw-st'),to:g('.sw-de'),r}:null};
const SWCOL={1:'#EE352E',2:'#EE352E',3:'#EE352E',4:'#00933C',5:'#00933C',6:'#00933C',7:'#B933AD',A:'#0039A6',C:'#0039A6',E:'#0039A6',B:'#FF6319',D:'#FF6319',F:'#FF6319',M:'#FF6319',G:'#6CBE45',J:'#996633',Z:'#996633',L:'#A7A9AC',N:'#FCCC0A',Q:'#FCCC0A',R:'#FCCC0A',W:'#FCCC0A',S:'#808183'};
const bulHTML=r=>{r=SWCOL[r]?r:'S';const dk=/^[NQRW]$/.test(r);return '<svg class="pn-bul" viewBox="0 0 30 30" aria-hidden="true"><path d="M15 1a14 14 0 1 0 0 28 14 14 0 0 0 0-28Z" fill="'+SWCOL[r]+'"/><text x="15" y="15" dy=".35em" text-anchor="middle" font-size="19" font-weight="700" fill="'+(dk?'#111':'#fff')+'">'+r+'</text></svg>'};
/* ---------- a small symbol for tiles with no photo, bottom right, like the IPA letter and the subway bullet ---------- */
const arc=(parts,rest,r=17,w=9)=>{const c=2*Math.PI*r;let o=0,h='<circle cx="26" cy="26" r="'+r+'" fill="none" stroke="'+rest+'" stroke-width="'+w+'"/>';
 for(const [f,col] of parts){const l=Math.max(0,Math.min(1,f))*c;if(l>0.4){h+='<circle cx="26" cy="26" r="'+r+'" fill="none" stroke="'+col+'" stroke-width="'+w+'" stroke-dasharray="'+l.toFixed(2)+' '+(c-l).toFixed(2)+'" stroke-dashoffset="'+(-o).toFixed(2)+'" transform="rotate(-90 26 26)"/>'}o+=l}return h};
const num=(str,d)=>{const m=/\b(\d{1,2})\b/.exec(str||'');return m?m[1]:String(d)};
const ICON={
 cell:x=>'<rect x="4" y="7" width="44" height="42" rx="8" fill="#fff" stroke="#d9d3c4" stroke-width="1.5"/><path d="M4 15a8 8 0 0 1 8-8h28a8 8 0 0 1 8 8v7H4z" fill="#b8452c"/><rect x="14" y="2.5" width="4.5" height="9" rx="2.25" fill="#171717"/><rect x="33.5" y="2.5" width="4.5" height="9" rx="2.25" fill="#171717"/><text x="26" y="42" text-anchor="middle" font-size="21" font-weight="600" font-family="Georgia,serif" fill="#171717">'+num(x.s,new Date().getDate())+'</text>',
 clockcell:()=>'<circle cx="26" cy="26" r="23" fill="#fff" stroke="#171717" stroke-width="3"/><g stroke="#171717" stroke-width="2.4" stroke-linecap="round"><path d="M26 6v4M26 42v4M6 26h4M42 26h4"/></g><line class="h-h" x1="26" y1="26" x2="26" y2="14" stroke="#171717" stroke-width="3.4" stroke-linecap="round"/><line class="h-m" x1="26" y1="26" x2="26" y2="9" stroke="#b8452c" stroke-width="2.4" stroke-linecap="round"/><circle cx="26" cy="26" r="2.4" fill="#171717"/>',
 iss:()=>'<g fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><circle cx="26" cy="26" r="11"/><ellipse cx="26" cy="26" rx="23" ry="9" transform="rotate(-28 26 26)" opacity=".7"/></g><circle cx="43" cy="16.5" r="3.8" fill="#ffd166"/>',
 eq:()=>'<g fill="none" stroke="currentColor" stroke-width="2.4"><circle cx="26" cy="26" r="11" opacity=".9"/><circle cx="26" cy="26" r="19" opacity=".55"/><circle cx="26" cy="26" r="25" opacity=".28"/></g><circle cx="26" cy="26" r="4.6" fill="#ff8a65"/>',
 wx:()=>'<rect x="20.5" y="4" width="11" height="31" rx="5.5" fill="none" stroke="currentColor" stroke-width="2.4"/><line x1="26" y1="14" x2="26" y2="37" stroke="#ff8a65" stroke-width="4.4" stroke-linecap="round"/><circle cx="26" cy="39" r="9" fill="#ff8a65"/>',
 wk:()=>arc([[.44,'#4b3fa8'],[.13,'#1f7c8c'],[.1,'#c4472a'],[.08,'#d4a82a']],'#b9b6c9'),
 emp:()=>{const f=parseFloat((tx('emp-lp')||'').replace(',','.'))/100||0;return arc([[f,'#E9D7A2']],'#020E30')+'<circle cx="26" cy="26" r="21.8" fill="none" stroke="rgba(255,255,255,.35)" stroke-width="1"/><circle cx="26" cy="26" r="12.2" fill="none" stroke="rgba(255,255,255,.35)" stroke-width="1"/>'},
 wv:()=>'<rect x="6" y="26" width="40" height="22" rx="4" fill="currentColor"/><rect x="17" y="31" width="18" height="3.6" rx="1.8" fill="#fffdf8"/><path d="M15 22 18.5 5h15L37 22z" fill="#fffdf8" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="m21.5 13 3.2 3.2 6-6.7" fill="none" stroke="#b8452c" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>',
 rd:()=>'<rect x="4" y="15" width="44" height="31" rx="7" fill="currentColor"/><path d="M33 15 44 5" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/><rect x="26" y="21" width="17" height="8" rx="2" fill="#ffe0a0"/><g fill="#fffdf8" opacity=".85"><circle cx="12" cy="24" r="1.6"/><circle cx="18" cy="24" r="1.6"/><circle cx="12" cy="30" r="1.6"/><circle cx="18" cy="30" r="1.6"/><circle cx="12" cy="36" r="1.6"/><circle cx="18" cy="36" r="1.6"/></g><circle cx="38" cy="37" r="5" fill="#e7793c"/>',
 hu:()=>'<circle cx="26" cy="15" r="8.5" fill="currentColor"/><path d="M8 47c0-11 8-17.5 18-17.5S44 36 44 47z" fill="currentColor"/>'};
const symHTML=x=>{if(!x||x.img||x.kind==='ipa'||!ICON[x.id])return '';let h='';try{h=ICON[x.id](x)}catch(e){}return h?'<svg class="pn-sym" data-sym="'+x.id+'" viewBox="0 0 52 52" aria-hidden="true">'+h+'</svg>':''};
const clockHM=()=>{const m=/(\d{1,2}):(\d{2})/.exec(clockNow()||'');if(m)return[+m[1]%24,+m[2]];const d=new Date();return[d.getHours(),d.getMinutes()]};
const setHands=svg=>{const [h,m]=clockHM(),a=svg.querySelector('.h-h'),b=svg.querySelector('.h-m');if(a)a.setAttribute('transform','rotate('+((h%12)*30+m*.5)+' 26 26)');if(b)b.setAttribute('transform','rotate('+(m*6)+' 26 26)')};
const C={
 sr:()=>{if(!avail('sr'))return null;const id=camId(),img=camImg(),place=tx('sr-place');if(!place||!(id||img))return null;
   return{id:'sr',k:es()?'Cámara web':'Webcam',v:place,s:tx('sr-spot'),img:id?'https://i.ytimg.com/vi/'+id+'/hqdefault_live.jpg':img,live:'tag'}},
 iss:()=>{if(!avail('iss'))return null;const v=tx('iss-over')||tx('iss-reg');return v?{id:'iss',k:es()?'Estación espacial':'Space station',v,s:es()?'Pasando por encima ahora':'Passing overhead now'}:null},
 eq:()=>{if(!avail('eq'))return null;const v=tx('eq-big');return v?{id:'eq',k:es()?'Terremotos':'Earthquakes',v,s:''}:null},
 rd:()=>{if(!avail('rd'))return null;const w=document.getElementById('rd'),v=(w&&w.dataset.where)||tx('rd-country'),s=tx('rd-station');return v&&v!=='—'?{id:'rd',k:es()?'Radio en algún lugar':'Radio somewhere',v,s}:null},
 sm:()=>{if(!avail('sm'))return null;const v=tx('sm-place');return v?{id:'sm',k:es()?'Noticias locales':'Local news',v,s:first('sm','.sm-title'),img:imgOf('#sm-img')}:null},
 wx:()=>{const v=first('wx','.wx-value'),k=first('wx','.wx-label');return avail('wx')&&v&&k?{id:'wx',k:(es()?'Extremos del mundo · ':'World extremes · ')+k,v,s:first('wx','.wx-place')}:null},
 sw:()=>{const w=avail('sw')&&longestWait();if(!w)return null;const to=/^to\s/i.test(w.to)?w.to:(es()?'Hacia ':'To ')+w.to;return{id:'sw',kind:'sw',k:es()?'La espera más larga en Nueva York':'Longest wait in New York City',v:w.n+' min',s:w.st?w.st+(w.to?' · '+to:''):to,r:w.r}},
 cell:()=>{if(!avail('cell'))return null;const v=calName()||'';return v?{id:'cell',k:es()?'Calendario del día':'Calendar of the day',v,s:calDate()||localDate()}:null},
 clockcell:()=>{if(!avail('clockcell'))return null;const n=clockName(),v=clockNow()||localTime();return{id:'clockcell',k:n?n+(es()?' · reloj del día':' · clock of the day'):(es()?'Reloj del día':'Clock of the day'),v,s:calDate()||localDate(),live:'time'}},
 an:()=>{const v=tx('an-n');return avail('an')&&v?{id:'an',kind:'an',k:es()?'Animal nuevo':'Newest animal',v,s:tx('an-k'),img:imgOf('#an-img')}:null},
 ipa:()=>{const v=tx('ipa-sym');return avail('ipa')&&v?{id:'ipa',kind:'ipa',k:es()?'Sonido del día':'Sound of the day',v,s:tx('ipa-name')}:null},
 fs:()=>{const v=tx('fs-t');return avail('fs')&&v?{id:'fs',kind:'fs',k:es()?'Última primera escucha':'Latest first spin',v,s:tx('fs-a'),img:imgOf('#fs-cover img')}:null},
 wk:()=>{const v=tx('wk-n');return avail('wk')&&v&&v!=='—'?{id:'wk',kind:'hu',k:es()?'Ediciones en Wikipedia, desde siempre':'Wikipedia edits, ever',v,s:es()?'en todos los idiomas, contando en directo':'in every language, counting live',live:'wk'}:null},
 emp:()=>{const v=tx('emp-km');return avail('emp')&&v&&v!=='—'?{id:'emp',kind:'hu',k:es()?'Luz del sol en el Imperio Británico':'Sunlight on the British Empire',v,s:es()?'con sol ahora mismo, y el contador desde el último ocaso':'in sunlight right now, plus the count since its last sunset',live:'emp'}:null},
 wv:()=>{if(!avail('wv'))return null;const v=first('wv','.wv-when').replace(/\u00a0/g,'').trim(),c=first('wv','.wv-c'),ty=first('wv','.wv-type');return v&&c?{id:'wv',k:es()?'El mundo vota · próxima elección':'The World Votes · next election',v,s:c+(ty?' · '+ty:'')}:null},
 hu:()=>{const v=tx('hu-now');return avail('hu')&&v?{id:'hu',kind:'hu',k:es()?'Humanos vivos ahora':'Humans alive right now',v,s:tx('hu-ever')?tx('hu-ever')+(es()?' han nacido en total':' ever born'):'',live:'hu'}:null}};
/* the tiles' candidates: the page's own widgets (yt has no tile), in page order; a widget on two pages is only featured once per day */
const cand=Object.fromEntries(CATS.map(c=>[c.k,c.ids.filter(i=>C[i])]));
function feature(c,used){const ci=CATS.indexOf(c),ids=cand[c.k],n=ids.length;
 for(let j=0;j<n;j++){const id=ids[(dayNo+ci+j)%n];if(used.has(id))continue;let x=null;try{x=C[id]()}catch(e){}if(x){used.add(id);return x}}
 return{id:'',k:'',v:es()?'Toca para explorar':'Tap to explore',s:''}}

/* ---------- styles ---------- */
const css=document.createElement('style');
css.textContent=`
html.mob{--paper:#f6f2e7;--rule:rgba(23,23,23,.11)}
html.mob .home{display:flex;flex-direction:column;padding:0 14px calc(36px + env(safe-area-inset-bottom))}
html.mob #mn{order:1}html.mob .pair{order:2}html.mob .home>.qt{order:3}
#mn{display:block;margin:10px 0 0}
#mn button{font:inherit;color:inherit;-webkit-tap-highlight-color:transparent;touch-action:manipulation}
#mn .pn{position:relative;display:block;width:100%;min-height:124px;margin:0 0 14px;padding:0;border:0;border-radius:24px;overflow:hidden;text-align:left;cursor:pointer;transition:transform .2s cubic-bezier(.2,.8,.2,1),filter .2s}
#mn .pn:active{transform:scale(.975);filter:brightness(.96)}
#mn .pn-img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
#mn .pn.has-img::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(6,12,10,.5) 0%,rgba(6,12,10,.04) 40%,rgba(6,12,10,.82) 100%)}
#mn .pn-in{position:relative;z-index:1;display:flex;flex-direction:column;justify-content:space-between;gap:10px;box-sizing:border-box;min-height:124px;padding:14px 18px 14px}
#mn .pn-top{display:flex;align-items:baseline;justify-content:space-between;gap:12px}
#mn .pn-q{font:600 20px/1 var(--text);letter-spacing:-.01em}
#mn .pn-tag{font:700 10.5px/1 var(--ui);letter-spacing:.16em;text-transform:uppercase;opacity:.9}
#mn .pn-tag i{display:inline-block;width:7px;height:7px;margin-right:6px;border-radius:50%;background:#ff5a4d;vertical-align:1px;animation:mn-pulse 1.8s ease-in-out infinite}
#mn .pn-k{display:block;margin-bottom:5px;font:700 10px/1.2 var(--ui);letter-spacing:.15em;text-transform:uppercase;opacity:.72;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#mn .pn-v{display:block;font:400 21px/1.18 var(--text);letter-spacing:-.01em;font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#mn .pn-s{display:block;margin-top:3px;font:400 12.5px/1.35 var(--ui);opacity:.82;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#mn .pn-s:empty{display:none}
#mn .pn.has-img .pn-q,#mn .pn.has-img .pn-body{text-shadow:0 1px 10px rgba(0,0,0,.45)}
#mn .pn[data-kind=an] .pn-v{font-style:italic}
#mn .pn[data-kind=hu] .pn-v{font-size:28px;font-weight:300}
#mn .pn[data-kind=ipa] .pn-v{position:absolute;right:20px;bottom:12px;max-width:40%;font-size:58px;line-height:1;overflow:visible;text-overflow:clip}
#mn .pn[data-kind=ipa] .pn-body{padding-right:90px}
#mn .pn-where{color:#fff;background:#1d3540}
#mn .pn[data-kind=sw]{background:#1b1c1e;color:#f2f2ef;font-family:"Helvetica Neue",Helvetica,Arial,sans-serif;box-shadow:inset 0 0 0 1px #2c2d30}
#mn .pn[data-kind=sw] .pn-k,#mn .pn[data-kind=sw] .pn-v,#mn .pn[data-kind=sw] .pn-s,#mn .pn[data-kind=sw] .pn-q{font-family:inherit}
#mn .pn[data-kind=sw] .pn-q{font-weight:700;letter-spacing:.03em;text-transform:uppercase;font-size:17px}
#mn .pn[data-kind=sw] .pn-v{font-size:34px;font-weight:700;line-height:1;letter-spacing:-.01em;margin-top:2px}
#mn .pn[data-kind=sw] .pn-s{margin-top:7px;color:#b9b9b4;opacity:1}
#mn .pn[data-kind=sw] .pn-body{padding-right:72px}
#mn .pn-sym{position:absolute;right:18px;bottom:16px;width:52px;height:52px;z-index:1}
#mn .pn-where .pn-sym{color:#cfe6ee}#mn .pn-when .pn-sym{color:#171717}#mn .pn-what .pn-sym{color:#d5e5a8}#mn .pn-much .pn-sym{color:#efc29b}
#mn .pn[data-sym] .pn-body{padding-right:72px}
#mn .pn-bul{position:absolute;right:18px;bottom:16px;width:52px;height:52px;z-index:1}
#mn .pn[data-kind=sw] .pn-bul text{font-family:"Helvetica Neue",Helvetica,Arial,sans-serif}
#mn .pn-when{background:#fffdf8;color:#171717;box-shadow:inset 0 0 0 1px var(--rule)}
#mn .pn-when .pn-q{color:#b8452c}
#mn .pn-what{background:#26331f;color:#eef2e1}
#mn .pn-what .pn-q{color:#d5e5a8}
#mn .pn-much{background:#2d1f18;color:#f8ece0}
#mn .pn-much .pn-q{color:#efc29b}
#mn .pn-where .pn-q{color:#fff}
.mn-ex{position:fixed;z-index:60;overflow:hidden;pointer-events:none;will-change:top,left,width,height}
.mn-ex img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.mn-ex i{position:absolute;inset:0;background:linear-gradient(180deg,rgba(6,12,10,.5) 0%,rgba(6,12,10,.04) 40%,rgba(6,12,10,.82) 100%)}
.mn-ex b{position:absolute;left:18px;top:14px;font:600 20px/1 var(--text);letter-spacing:-.01em}
#mn .mn-back{display:inline-flex;align-items:center;gap:6px;min-height:44px;margin:0 0 0 -4px;padding:0 12px 0 4px;border:0;background:none;color:var(--muted);font:700 15px/1 var(--ui);cursor:pointer}
#mn .mn-back span{font:400 26px/1 var(--ui);margin-top:-3px}
#mn .mn-back:active{opacity:.55}
#mn .mn-hd{margin:0 0 16px}
#mn .mn-k{display:block;font:700 11px/1 var(--ui);letter-spacing:.16em;text-transform:uppercase}
#mn .mn-h{margin:8px 0 6px;font:600 30px/1.05 var(--text);letter-spacing:-.015em}
#mn .mn-sub{margin:0;font:400 14px/1.4 var(--ui);color:var(--muted)}
html.mob .pair{margin:2px 0 0;width:100%;max-width:none}
html.mob[data-mv=home] .pair{margin:6px 0 0}
html.mob .pair>.m-on{margin:0 auto;max-width:520px}
html.mob[data-mv=home] .pair{display:contents!important}
html.mob[data-mv=home] .pair>.m-on{width:100%;box-sizing:border-box;order:2}
html.mob[data-mv=home] .pair>.m-on.m-hr{order:0;margin:10px auto 0}
#mn-hrl{display:none;order:0;margin:14px 2px 0;font:700 10.5px/1 var(--ui);letter-spacing:.16em;text-transform:uppercase;color:var(--muted)}
html.mob[data-mv=home] #mn-hrl.on{display:block}
html.mob[data-mv=list] .pair{display:flex!important;flex-direction:column;gap:14px;margin:0}
html.mob[data-mv=list] .pair>.m-on{width:100%;max-width:none;margin:0}
html.mob .qt{margin:26px 0 0;padding:18px 0 0;border-top:1px solid var(--rule)}
html.mob .qt #qtext{font-size:17px;line-height:1.45}
html.mob .top{padding:14px 14px 0}
html.mob .xp,html.mob .xp-top,html.mob .xp-next{display:none!important}
@keyframes mn-pulse{50%{opacity:.35}}
@media(prefers-reduced-motion:reduce){#mn .pn{transition:none}#mn .pn-tag i{animation:none}}
`;
document.head.appendChild(css);
const nav=document.createElement('div');nav.id='mn';home.insertBefore(nav,pair);
const hrl=document.createElement('p');hrl.id='mn-hrl';home.insertBefore(hrl,pair);
/* one widget picked at random each hour sits above the four questions. The pick is fixed by the clock hour (same for every visit within it), never repeats last hour's, and skips widgets already featured in a tile. */
const POOL=['sr','iss','eq','sm','rd','wx','sw','cell','clockcell','an','ipa','fs','yt','hu','wk','emp','wv'];
const hourNo=()=>Math.floor((Date.now()-new Date().getTimezoneOffset()*-6e4)/36e5);
const hourOrder=h=>perm(h*7919+101,POOL.length).map(i=>POOL[i]);
function hourPick(){const h=hourNo(),prev=hourOrder(h-1)[0],tiles=new Set(feats().map(f=>f.x.id));
 const has=id=>{if(!avail(id))return false;if(!C[id])return true;try{return !!C[id]()}catch(e){return false}};
 const ok=hourOrder(h).filter(id=>!tiles.has(id)&&has(id));
 return ok.find(id=>id!==prev)||ok[0]||''}
let curHr='';
function applyHourly(){const id=hourPick();
 pair.querySelectorAll('.m-hr').forEach(e=>{e.classList.remove('m-on','m-hr');e.style.order=''});
 curHr=id;if(id&&$(id)){$(id).classList.add('m-on','m-hr')}
 hrl.classList.toggle('on',!!(id&&$(id)));hrl.textContent=es()?'Selección de la hora':'Pick of the hour'}

/* ---------- routing ---------- */
const depth=v=>v==='home'?0:1;
function parse(){let h=decodeURIComponent(location.hash.replace(/^#/,''));if(/^many(\/|$)/.test(h))h='much'+h.slice(4);const [k,id]=h.split('/'),c=CATS.find(x=>x.k===k);
 if(!c)return{v:'home'};return{v:'list',c,id:id&&c.ids.includes(id)?id:''}}
const keyOf=st=>st.v+'|'+(st.c?st.c.k:'');
let lastView='',lastData='',lastSt=null,pushed=0,busy=false,again=false;
const scrolls={};
let lastTouch=0;for(const ev of ['touchstart','touchmove','touchend','scroll','wheel'])addEventListener(ev,()=>{lastTouch=Date.now()},{passive:true,capture:true});
/* when only the numbers or words on the home tiles changed, edit them where they stand; rebuilding the list under a moving finger made iPhone Safari drop the scroll and jump. A rebuild that really is needed waits until the finger has been off the screen for a moment. */
function patchHome(){
 const fs=feats(),sig=f=>f.c.k+'~'+f.x.id+'~'+(f.x.img?1:0)+'~'+(f.x.r||'')+'~'+(f.x.kind||'')+'~'+(f.x.live==='tag'?1:0)+'~'+(symHTML(f.x)?1:0);
 const tiles=[...nav.querySelectorAll('.pn')];
 if(tiles.length!==fs.length||fs.some((f,i)=>tiles[i].getAttribute('data-go')!==f.c.k||tiles[i].dataset.sig!==sig(f)))return false;
 fs.forEach((f,i)=>{const t=tiles[i],set=(sel,v)=>{const e=t.querySelector(sel);if(e&&e.textContent!==v)e.textContent=v};
  set('.pn-k',f.x.k);if(!f.x.live)set('.pn-v',f.x.v);set('.pn-s',f.x.s);
  const im=t.querySelector('.pn-img');if(im&&f.x.img&&im.getAttribute('src')!==f.x.img)im.setAttribute('src',f.x.img);
  const sy=t.querySelector('.pn-sym');if(sy&&f.x.id!=='clockcell'){const n=document.createElement('div');n.innerHTML=symHTML(f.x);const ne=n.firstChild;if(ne&&ne.innerHTML!==sy.innerHTML)sy.innerHTML=ne.innerHTML}});
 return true}

/* ---------- building the views ---------- */
function tileHTML(c,x){
 const live=x.live?' data-live="'+x.live+'"':'';
 return '<button type="button" data-sig="'+esc(c.k+'~'+x.id+'~'+(x.img?1:0)+'~'+(x.r||'')+'~'+(x.kind||'')+'~'+(x.live==='tag'?1:0)+'~'+(symHTML(x)?1:0))+'" class="pn pn-'+c.k+(x.img?' has-img':'')+'" data-go="'+c.k+'"'+(x.kind?' data-kind="'+x.kind+'"':'')+(!x.r&&symHTML(x)?' data-sym="1"':'')+'>'
  +(x.img?'<img class="pn-img" alt="" referrerpolicy="no-referrer" src="'+esc(x.img)+'">':'')
  +'<span class="pn-in"><span class="pn-top"><span class="pn-q">'+esc(L(c))+'</span>'+(x.live==='tag'?'<span class="pn-tag"><i></i>'+(es()?'En vivo':'Live')+'</span>':'')+'</span>'
  +(x.r?bulHTML(x.r):symHTML(x))+'<span class="pn-body"><span class="pn-k">'+esc(x.k)+'</span><span class="pn-v"'+live+'>'+esc(x.v)+'</span><span class="pn-s">'+esc(x.s)+'</span></span></span></button>';
}
const feats=()=>{const used=new Set();return order.map(i=>({c:CATS[i],x:feature(CATS[i],used)}))};
function homeHTML(){return feats().map(f=>tileHTML(f.c,f.x)).join('')}
function listHTML(st){
 return '<button type="button" class="mn-back" data-go=""><span aria-hidden="true">‹</span>'+(es()?'Inicio':'Home')+'</button>'
  +'<div class="mn-hd"><span class="mn-k" style="color:'+st.c.acc+'">'+(es()?'Explorar':'Explore')+'</span><h2 class="mn-h">'+esc(L(st.c))+'</h2><p class="mn-sub">'+esc(st.c.sub[es()?1:0])+'</p></div>';
}
function paint(st){
 root.dataset.mv=st.v;
 pair.querySelectorAll('.m-on').forEach(e=>{e.classList.remove('m-on','m-hr');e.style.order=''});hrl.classList.remove('on');curHr='';
 nav.innerHTML=st.v==='home'?homeHTML():listHTML(st);
 {const ck=nav.querySelector('.pn-sym[data-sym=clockcell]');if(ck)setHands(ck)}
 if(st.v==='list')st.c.ids.filter(avail).forEach((id,i)=>{const e=$(id);e.style.order=i;e.classList.add('m-on')});
 if(st.v==='home'&&avail('wr'))$('wr').classList.add('m-on');
 if(st.v==='home')applyHourly();
}

/* ---------- live bits that update without rebuilding ---------- */
setInterval(()=>{
 const ck=nav.querySelector('.pn-sym[data-sym=clockcell]');if(ck)setHands(ck);
 const t=nav.querySelector('[data-live=time]');if(t){const v=clockNow()||localTime();if(t.textContent!==v)t.textContent=v}
 const n=nav.querySelector('[data-live=hu]');if(n){const v=tx('hu-now');if(v&&n.textContent!==v)n.textContent=v}
 const w=nav.querySelector('[data-live=wk]');if(w){const v=tx('wk-n');if(v&&w.textContent!==v)w.textContent=v}
 const m=nav.querySelector('[data-live=emp]');if(m){const v=tx('emp-km');if(v&&v!=='—'&&m.textContent!==v)m.textContent=v}
},1000);

/* ---------- opening and closing, the way iOS does it: the tile grows into the page and shrinks back into its place ---------- */
const EASE='cubic-bezier(.32,.72,0,1)';
function overlay(tile){
 const o=document.createElement('div');o.className='mn-ex';o.style.background=getComputedStyle(tile).backgroundColor;
 const im=tile.querySelector('.pn-img');if(im&&tile.classList.contains('has-img')){o.appendChild(im.cloneNode());o.appendChild(document.createElement('i'))}
 const q=tile.querySelector('.pn-q'),b=document.createElement('b');b.textContent=q?q.textContent:'';b.style.color=q?getComputedStyle(q).color:'#fff';o.appendChild(b);
 document.body.appendChild(o);return o;
}
const boxOf=r=>({top:r.top+'px',left:r.left+'px',width:r.width+'px',height:r.height+'px',borderRadius:'24px'});
const FULL={top:'0px',left:'0px',width:'100vw',height:'100dvh',borderRadius:'0px'};
const run=(o,from,to,ms)=>o.animate([from,to],{duration:ms,easing:EASE,fill:'forwards'}).finished.catch(()=>{});
async function openTile(tile,apply){
 busy=true;const r=tile.getBoundingClientRect(),o=overlay(tile);Object.assign(o.style,boxOf(r));
 await run(o,boxOf(r),FULL,460);
 apply();
 await o.animate([{opacity:1},{opacity:0}],{duration:260,easing:'ease-out',fill:'forwards'}).finished.catch(()=>{});
 o.remove();done();
}
async function closeTile(k,apply){
 busy=true;apply();
 const tile=nav.querySelector('[data-go="'+k+'"]');
 if(!tile){done();return}
 const r=tile.getBoundingClientRect(),o=overlay(tile);tile.style.visibility='hidden';Object.assign(o.style,FULL);
 await run(o,FULL,boxOf(r),420);
 tile.style.visibility='';o.remove();done();
}
function done(){busy=false;if(again){again=false;render()}}

/* ---------- moving between views ---------- */
function render(force){
 if(busy){again=true;return}
 const st=parse(),view=keyOf(st);
 const data=st.v==='list'?[es(),st.c.ids.filter(avail).join()].join('|'):[feats().map(f=>f.c.k+'~'+f.x.id+'~'+(f.x.live?'':f.x.v)+'~'+f.x.s+'~'+f.x.img).join('^'),es(),avail('wr'),hourPick()].join('|');
 const changed=view!==lastView;
 if(!force&&!changed&&data===lastData)return;
 if(!force&&!changed&&st.v==='home'&&!busy){const same=patchHome();if(same&&hourPick()===curHr){lastData=data;return}
  if(Date.now()-lastTouch<1500)return;if(same){applyHourly();lastData=data;dispatchEvent(new Event('mpg:layout'));return}}
 const prev=lastSt;lastView=view;lastData=data;lastSt=st;
 if(changed&&prev)scrolls[keyOf(prev)]=scrollY;
 const back=!!prev&&depth(st.v)<depth(prev.v);
 const apply=()=>{paint(st);
  if(changed||force){
   if(st.v==='list'){setTimeout(()=>{dispatchEvent(new Event('resize'));dispatchEvent(new Event('mpg:layout'));if(st.id&&$(st.id))$(st.id).scrollIntoView({block:'start'})},60)}
   if(!(st.v==='list'&&st.id))scrollTo(0,back?(scrolls[view]||0):0)}};
 if(changed&&prev&&!reduce.matches){
  if(!back&&st.v==='list'){const tile=nav.querySelector('[data-go="'+st.c.k+'"]');if(tile){openTile(tile,apply);return}}
  if(back&&prev.v==='list'){closeTile(prev.c.k,apply);return}
 }
 apply();
}
function forward(g){pushed++;location.hash=g;render(true)}
nav.addEventListener('click',e=>{const b=e.target.closest('[data-go]');if(!b||busy)return;const g=b.getAttribute('data-go');
 if(b.classList.contains('mn-back')){
  if(pushed>0){pushed--;history.back()}else{history.replaceState(null,'',g?'#'+g:location.pathname+location.search);render(true)}
  return}
 forward(g)});
const onNav=()=>{const was=lastSt?depth(lastSt.v):0,now=depth(parse().v);if(now<was&&pushed>0)pushed=Math.max(0,pushed-(was-now));render()};
addEventListener('hashchange',onNav);addEventListener('popstate',onNav);
render(true);setInterval(()=>render(),4000);
})();
