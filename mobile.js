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
 {k:'where',en:'Where?',es:'¿Dónde?',ids:['sr','iss','eq','wx','sm'],acc:'#2b6e7f',
  sub:['Cameras, space, quakes, weather and news.','Cámaras, espacio, sismos, clima y noticias.']},
 {k:'when',en:'When?',es:'¿Cuándo?',ids:['cell','clockcell'],acc:'#b8452c',
  sub:['Calendars and clocks from around the world.','Calendarios y relojes de todo el mundo.']},
 {k:'what',en:'What?',es:'¿Qué?',ids:['an','ipa','fs','yt','wr'],acc:'#5f7a22',
  sub:['Animals, sounds, songs and writing.','Animales, sonidos, canciones y escritos.']},
 {k:'many',en:'How many?',es:'¿Cuántos?',ids:['hu','sw'],acc:'#a65f35',
  sub:['People and trains.','Personas y trenes.']}];
const T={sr:['Webcam','Cámara web'],iss:['Space station','Estación espacial'],eq:['Earthquakes','Terremotos'],wx:['World extremes','Extremos del mundo'],sm:['Local news, somewhere','Noticias locales, en algún lugar'],
 cell:['Calendar of the day','Calendario del día'],clockcell:['Clock of the day','Reloj del día'],an:['Newest animals','Animales nuevos'],ipa:['IPA sound of the day','Sonido IPA del día'],
 fs:['First Spins','Primeras escuchas'],yt:['Que viva YouTube','Que viva YouTube'],wr:['Latest writing','Última escritura'],hu:['Humans','Humanos'],sw:['NYC Subwaits','NYC Subwaits']};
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
const PK={sr:()=>tx('sr-place'),iss:()=>tx('iss-over')||tx('iss-reg'),eq:()=>tx('eq-big'),an:()=>tx('an-n'),
 hu:()=>{const n=tx('hu-now');return n?n+(es()?' vivos hoy':' alive today'):''},
 ipa:()=>[tx('ipa-sym'),tx('ipa-name')].filter(Boolean).join(' '),sm:()=>tx('sm-place'),
 fs:()=>[tx('fs-t'),tx('fs-a')].filter(Boolean).join(' · '),wr:()=>tx('wr-title'),
 cell:()=>[calName(),calDate()].filter(Boolean).join(' · '),clockcell:()=>[clockName(),clockNow()].filter(Boolean).join(' · '),
 sw:()=>{const l=$('sw-list');return l&&l.children[0]?read(l.children[0]).join(' '):''}};
const generic=id=>{const ls=read($(id)).filter(x=>x.length>3&&x.length<90&&x!=='?'&&!/↗|→$|^(see all|source|watch on|ver en|read my|all songs|meet it|loading)/i.test(x));return ls.slice(1,2).join('')};
const peek=id=>{let s='';try{s=(PK[id]||(()=>''))()||generic(id)}catch(e){}return s.length>90?s.slice(0,88)+'…':s};

/* ---------- styles ---------- */
const css=document.createElement('style');
css.textContent=`
html.mob{--paper:#f6f2e7;--rule:rgba(23,23,23,.11)}
html.mob .home{display:flex;flex-direction:column;padding:0 16px calc(36px + env(safe-area-inset-bottom))}
html.mob #mn{order:1}html.mob .pair{order:2}html.mob .home>.qt{order:3}
#mn{display:block;margin:10px 0 0}
html[data-mv=home] #mn{min-height:60vh;min-height:60dvh}
#mn button{font:inherit;color:inherit;-webkit-tap-highlight-color:transparent;touch-action:manipulation}
#mn .pn{position:relative;display:block;width:100%;margin:0 0 12px;padding:0;border:0;border-radius:24px;overflow:hidden;text-align:left;cursor:pointer;transition:transform .2s cubic-bezier(.2,.8,.2,1),filter .2s}
#mn .pn:active{transform:scale(.97);filter:brightness(.96)}
#mn .pn-in{position:relative;z-index:1;display:flex;flex-direction:column;justify-content:space-between;height:100%;min-height:inherit;padding:16px 20px 18px}
#mn .pn-top{display:flex;align-items:baseline;justify-content:space-between;gap:12px}
#mn .pn-q{font:600 24px/1 var(--text);letter-spacing:-.01em}
#mn .pn-tag{font:700 10.5px/1 var(--ui);letter-spacing:.16em;text-transform:uppercase;opacity:.9}
#mn .pn-tag i{display:inline-block;width:7px;height:7px;margin-right:6px;border-radius:50%;background:#ff5a4d;vertical-align:1px;animation:mn-pulse 1.8s ease-in-out infinite}
#mn .pn-k{display:block;font:700 10.5px/1 var(--ui);letter-spacing:.16em;text-transform:uppercase;opacity:.7;margin-bottom:7px}
#mn .pn-v{display:block;font:500 30px/1.08 var(--text);letter-spacing:-.015em;font-variant-numeric:tabular-nums}
#mn .pn-s{display:block;margin-top:6px;font:400 14px/1.35 var(--ui);opacity:.82}
#mn .pn-where{min-height:212px;color:#fff;background:#1d3540 center/cover no-repeat}
#mn .pn-where::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(8,20,26,.45) 0%,rgba(8,20,26,.05) 38%,rgba(8,20,26,.78) 100%)}
#mn .pn-where .pn-v{font-size:25px;text-shadow:0 1px 12px rgba(0,0,0,.4)}
#mn .pn-where .pn-s{opacity:.9}
#mn .pn-when{min-height:156px;background:#fffdf8;color:#171717;box-shadow:inset 0 0 0 1px var(--rule)}
#mn .pn-when .pn-q{color:#b8452c}
#mn .pn-what{min-height:156px;background:#26331f;color:#eef2e1}
#mn .pn-what .pn-q{color:#d5e5a8}
#mn .pn-rot{display:block;flex:1;min-width:0;transition:opacity .28s ease}
#mn .pn-rot.out{opacity:0}
#mn .pn-rot .pn-v{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden}
#mn .pn-dots{display:flex;gap:5px;align-items:center;padding-bottom:6px}
#mn .pn-dots b{width:5px;height:5px;border-radius:50%;background:currentColor;opacity:.28;transition:opacity .25s}
#mn .pn-dots b.on{opacity:.95}
#mn .pn-many{min-height:150px;background:#2d1f18;color:#f8ece0}
#mn .pn-many .pn-q{color:#efc29b}
#mn .pn-many .pn-v{font-size:34px}
#mn .pn-foot{display:flex;align-items:flex-end;justify-content:space-between;gap:12px}
#mn .mn-back{display:inline-flex;align-items:center;gap:6px;min-height:44px;margin:0 0 0 -4px;padding:0 12px 0 4px;border:0;background:none;color:var(--muted);font:700 15px/1 var(--ui);cursor:pointer}
#mn .mn-back span{font:400 26px/1 var(--ui);margin-top:-3px}
#mn .mn-back:active{opacity:.55}
#mn .mn-hd{margin:4px 0 20px;view-transition-name:cat}
#mn .mn-k{display:block;font:700 11px/1 var(--ui);letter-spacing:.16em;text-transform:uppercase}
#mn .mn-h{margin:10px 0 8px;font:600 40px/1.02 var(--text);letter-spacing:-.02em}
#mn .mn-sub{margin:0;font:400 15px/1.4 var(--ui);color:var(--muted)}
#mn .mn-list{border-bottom:1px solid var(--rule)}
#mn .mn-row{display:flex;align-items:center;gap:14px;width:100%;min-height:76px;padding:12px 2px;border:0;border-top:1px solid var(--rule);background:none;text-align:left;cursor:pointer;transition:background .15s}
#mn .mn-row:active{background:rgba(23,23,23,.05)}
#mn .mn-bar{align-self:stretch;flex:none;width:5px;border-radius:3px}
#mn .mn-rt{flex:1;min-width:0}
#mn .mn-t{display:block;font:700 11px/1.2 var(--ui);letter-spacing:.14em;text-transform:uppercase;color:var(--muted)}
#mn .mn-p{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;margin-top:5px;font:500 17px/1.3 var(--text)}
#mn .mn-c{flex:none;font:300 28px/1 var(--ui);color:var(--muted)}
#mn .mn-wk{display:block;margin:0 0 10px;font:700 11px/1 var(--ui);letter-spacing:.16em;text-transform:uppercase}
html.mob .pair{margin:2px 0 0;width:100%;max-width:none}
html.mob .pair>.m-on{view-transition-name:w;margin:0 auto;max-width:520px}
html.mob .qt{margin:26px 0 0;padding:18px 0 0;border-top:1px solid var(--rule)}
html.mob .qt #qtext{font-size:17px;line-height:1.45}
html.mob .top{padding:14px 16px 0}
html.mob .xp,html.mob .xp-top,html.mob .xp-next{display:none!important}
@keyframes mn-pulse{50%{opacity:.35}}
@keyframes mn-in{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}
@media(prefers-reduced-motion:no-preference){
 html.mn-fallback #mn>*,html.mn-fallback .pair>.m-on{animation:mn-in .3s cubic-bezier(.22,.8,.2,1)}
 ::view-transition-group(cat),::view-transition-group(w){animation-duration:.32s;animation-timing-function:cubic-bezier(.22,.8,.2,1)}
 ::view-transition-old(root),::view-transition-new(root){animation-duration:.22s}
}
@media(prefers-reduced-motion:reduce){#mn .pn,#mn .pn-rot{transition:none}#mn .pn-tag i{animation:none}}
`;
document.head.appendChild(css);
const nav=document.createElement('div');nav.id='mn';home.insertBefore(nav,pair);

/* ---------- routing ---------- */
const depth=v=>v==='home'?0:v==='list'?1:2;
function parse(){const h=decodeURIComponent(location.hash.replace(/^#/,'')),[k,id]=h.split('/'),c=CATS.find(x=>x.k===k);
 if(!c)return{v:'home'};if(id&&c.ids.includes(id)&&avail(id))return{v:'card',c,id};return{v:'list',c}}
const keyOf=st=>st.v+'|'+(st.c?st.c.k:'')+'|'+(st.id||'');
let lastView='',lastData='',lastSt=null,pushed=0,rot=0,rotTimer=0;
const scrolls={};

/* ---------- building the views ---------- */
function items(){
 const out=[],push=(k,v,s)=>{if(v)out.push({k,v,s:s||''})};
 push(es()?'Animal nuevo':'Newest animal',tx('an-n'));
 push(es()?'Sonido del día':'Sound of the day',[tx('ipa-sym'),tx('ipa-name')].filter(Boolean).join('  '));
 push(es()?'Última primera escucha':'Latest first spin',tx('fs-t'),tx('fs-a'));
 push(es()?'Lo último que escribí':'Latest writing',tx('wr-title'));
 return out;
}
function homeHTML(){
 const id=camId(),img=camImg(),place=tx('sr-place'),spot=tx('sr-spot'),srOn=avail('sr');
 const thumb=id?'https://i.ytimg.com/vi/'+id+'/hqdefault_live.jpg':img;
 const where='<button type="button" class="pn pn-where" data-go="where" '+(thumb?'style="background-image:url(\''+esc(thumb)+'\')"':'')+'><span class="pn-in"><span class="pn-top"><span class="pn-q">'+esc(L(CATS[0]))+'</span>'+(srOn&&id?'<span class="pn-tag"><i></i>'+(es()?'En vivo':'Live')+'</span>':'')+'</span>'
  +'<span><span class="pn-v">'+esc(place||(es()?'Cámaras, espacio y clima':'Cameras, space and weather'))+'</span>'+(spot?'<span class="pn-s">'+esc(spot)+'</span>':(!place&&peek('iss')?'<span class="pn-s">'+esc(peek('iss'))+'</span>':''))+'</span></span></button>';
 const cn=clockName(),cnow=clockNow()||localTime(),cd=calDate()||localDate(),cal=calName();
 const when='<button type="button" class="pn pn-when" data-go="when"><span class="pn-in"><span class="pn-top"><span class="pn-q">'+esc(L(CATS[1]))+'</span></span>'
  +'<span class="pn-foot"><span><span class="pn-k">'+esc(cn?cn+(es()?' · reloj':' clock'):(es()?'Ahora':'Now'))+'</span><span class="pn-v" data-live="time">'+esc(cnow)+'</span>'
  +'<span class="pn-s">'+esc(cd)+(cal?' · '+esc(cal):'')+'</span></span></span></span></button>';
 const it=items();
 const what='<button type="button" class="pn pn-what" data-go="what"><span class="pn-in"><span class="pn-top"><span class="pn-q">'+esc(L(CATS[2]))+'</span></span>'
  +'<span class="pn-foot"><span class="pn-rot" data-live="rot"><span class="pn-k"></span><span class="pn-v"></span><span class="pn-s"></span></span>'
  +'<span class="pn-dots" aria-hidden="true">'+it.map(()=>'<b></b>').join('')+'</span></span></span></button>';
 const hn=tx('hu-now'),he=tx('hu-ever');
 const many='<button type="button" class="pn pn-many" data-go="many"><span class="pn-in"><span class="pn-top"><span class="pn-q">'+esc(L(CATS[3]))+'</span></span>'
  +'<span><span class="pn-k">'+(es()?'Humanos vivos ahora':'Humans alive right now')+'</span><span class="pn-v" data-live="hu">'+esc(hn||'—')+'</span>'
  +(he?'<span class="pn-s">'+esc(he)+(es()?' han nacido en total':' ever born')+'</span>':'')+'</span></span></button>';
 return where+when+what+many;
}
function listHTML(st){
 const ids=st.c.ids.filter(avail);
 let h='<button type="button" class="mn-back" data-go=""><span aria-hidden="true">‹</span>'+(es()?'Inicio':'Home')+'</button>'
  +'<div class="mn-hd"><span class="mn-k" style="color:'+st.c.acc+'">'+(es()?'Explorar':'Explore')+'</span><h2 class="mn-h">'+esc(L(st.c))+'</h2><p class="mn-sub">'+esc(st.c.sub[es()?1:0])+'</p></div>';
 h+='<div class="mn-list">'+(ids.length?'':'<p class="mn-sub" style="padding:14px 2px">'+(es()?'Cargando…':'Loading…')+'</p>')
  +ids.map(id=>{const line=getComputedStyle($(id)).getPropertyValue('--line').trim()||'#cdc4a9';
   return '<button type="button" class="mn-row" data-go="'+st.c.k+'/'+id+'" data-id="'+id+'"><span class="mn-bar" style="background:'+esc(line)+'"></span><span class="mn-rt"><span class="mn-t">'+esc(title(id))+'</span><span class="mn-p">'+esc(peek(id)||'\u00a0')+'</span></span><span class="mn-c" aria-hidden="true">›</span></button>'}).join('')+'</div>';
 return h;
}
function cardHTML(st){
 return '<button type="button" class="mn-back" data-go="'+st.c.k+'"><span aria-hidden="true">‹</span>'+esc(L(st.c))+'</button>';
}
function paint(st,focus){
 root.dataset.mv=st.v;
 pair.querySelectorAll('.m-on').forEach(e=>e.classList.remove('m-on'));
 nav.innerHTML=st.v==='home'?homeHTML():st.v==='list'?listHTML(st):cardHTML(st);
 if(st.v==='card')$(st.id).classList.add('m-on');
 if(focus){const el=st.v==='home'?nav.querySelector('[data-go="'+focus+'"]'):nav.querySelector('[data-id="'+focus+'"]');if(el)el.style.viewTransitionName=st.v==='home'?'cat':'w'}
 startRot();
}

/* ---------- live bits that update without rebuilding ---------- */
function startRot(){
 clearInterval(rotTimer);const box=nav.querySelector('[data-live=rot]');if(!box)return;
 const dots=[...nav.querySelectorAll('.pn-dots b')];
 const show=first=>{const it=items();if(!it.length)return;rot=rot%it.length;const x=it[rot];
  const set=()=>{box.children[0].textContent=x.k;box.children[1].textContent=x.v;box.children[2].textContent=x.s;dots.forEach((d,i)=>d.classList.toggle('on',i===rot));box.classList.remove('out')};
  if(first||reduce.matches)set();else{box.classList.add('out');setTimeout(set,280)}};
 show(true);
 rotTimer=setInterval(()=>{if(document.hidden||root.dataset.mv!=='home')return;rot++;show(false)},5000);
}
setInterval(()=>{
 const t=nav.querySelector('[data-live=time]');if(t){const v=clockNow()||localTime();if(t.textContent!==v)t.textContent=v}
 const n=nav.querySelector('[data-live=hu]');if(n){const v=tx('hu-now');if(v&&n.textContent!==v)n.textContent=v}
},1000);

/* ---------- moving between views ---------- */
function render(force){
 const st=parse(),view=keyOf(st);
 const data=st.v==='card'?String(es()):[CATS.map(c=>c.ids.filter(avail).map(peek).join('~')).join('^'),camId(),es()].join('|');
 const changed=view!==lastView;
 if(!force&&!changed&&data===lastData)return;
 const prev=lastSt;lastView=view;lastData=data;lastSt=st;
 if(changed&&prev)scrolls[keyOf(prev)]=scrollY;
 const back=!!prev&&depth(st.v)<depth(prev.v);
 const focus=back?(prev.v==='list'?prev.c.k:prev.v==='card'?prev.id:''):'';
 const apply=()=>{paint(st,changed?focus:'');
  if(changed||force){scrollTo(0,back?(scrolls[view]||0):0);if(st.v==='card')setTimeout(()=>{dispatchEvent(new Event('resize'));dispatchEvent(new Event('mpg:layout'))},60)}};
 if(changed&&prev&&document.startViewTransition&&!reduce.matches){
  root.classList.remove('mn-fallback');
  try{document.startViewTransition(apply).finished.catch(()=>{}).finally(()=>{nav.querySelectorAll('[style*=view-transition-name]').forEach(e=>{e.style.viewTransitionName=''})});return}catch(e){}
 }
 if(changed&&prev&&!reduce.matches){root.classList.add('mn-fallback');apply();setTimeout(()=>root.classList.remove('mn-fallback'),400)}else apply();
}
function forward(g,el){
 if(el&&document.startViewTransition&&!reduce.matches)el.style.viewTransitionName=g.includes('/')?'w':'cat';
 pushed++;location.hash=g;render(true);
}
nav.addEventListener('click',e=>{const b=e.target.closest('[data-go]');if(!b)return;const g=b.getAttribute('data-go');
 if(b.classList.contains('mn-back')){
  if(pushed>0){pushed--;history.back()}else{history.replaceState(null,'',g?'#'+g:location.pathname+location.search);render(true)}
  return}
 forward(g,b)});
const onNav=()=>{const was=lastSt?depth(lastSt.v):0,now=depth(parse().v);if(now<was&&pushed>0)pushed=Math.max(0,pushed-(was-now));render()};
addEventListener('hashchange',onNav);addEventListener('popstate',onNav);
render(true);setInterval(()=>render(),4000);
})();
