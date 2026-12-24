// Home page card placement.
// Writing and subway never move. Where every other card goes is decided for everybody by scripts/card_layout.py, which a
// scheduled job runs at 4am, noon and 8pm New York time. This file only places the cards: it never measures them to choose
// columns, so nothing changes column after the page appears. Cards are positioned, not moved in the page.
(()=>{
// FOUR COLUMNS: on screens at least 1400px wide the cards go into four columns (a bit narrower). To go back to the
// three-column page everywhere, change true to false on the next line. Nothing else needs to change.
const FOUR=false;
if(matchMedia('(max-width:759px)').matches)return; // phones use mobile.js instead
const pair=document.querySelector('.pair'),$=i=>document.getElementById(i);
const wr=$('wr'),sw=$('sw');
if(!pair||!wr||!sw)return;
function period(){
  const p={};new Intl.DateTimeFormat('en-US',{timeZone:'America/New_York',hourCycle:'h23',year:'numeric',month:'numeric',day:'numeric',hour:'numeric'}).formatToParts(new Date()).forEach(x=>p[x.type]=+x.value);
  return Math.floor((Date.UTC(p.year,p.month-1,p.day,p.hour)/36e5-4)/8);
}
const base_=['cell','yt','fs','wx','hu','ipa','sm','an','iss','eq','sr','clockcell','wk','emp','wv','rd'].map($).filter(Boolean);
const slot=period(),free=base_.slice(),all=[wr,sw,...free],GAP=18;
/* the layout decided on the server for this period; asked for once, before the cards appear */
let server=null,answered=false;
/* cards moved to a shorter column once their real heights were known: card -> column */
const moves=new Map();
fetch('https://raw.githubusercontent.com/mpg603/mpg/layout-data/layout.json?v='+slot).then(r=>r.ok?r.json():null).then(d=>{
  if(!shown)server=d&&d.periods&&d.periods[slot]||null}).catch(()=>{}).then(()=>{answered=true});
const css=document.createElement('style');
css.textContent='.pair.placed{display:block;position:relative}.pair.placed>*{position:absolute!important;margin:0!important;max-width:none!important;box-sizing:border-box;opacity:0}'
 +'.pair.placed>.in{opacity:1;transition:opacity .45s ease}'
 +'.pair.placed.glide>*{transition:top .45s ease,left .45s ease,height .35s ease,background-color .4s,border-color .4s,opacity .45s ease}'
 +'.pair.placed.glide.nogl>*{transition:opacity .45s ease}'
 +'@media(prefers-reduced-motion:reduce){.pair.placed>.in{transition:none}}';
document.head.appendChild(css);pair.classList.add('placed');
// Typical heights. Columns are chosen from these and never from what happened to load this time.
const DEF={wv:470,rd:405,emp:560,wk:780,wr:490,sw:390,cell:640,yt:430,fs:118,wx:395,clockcell:420,hu:282,ipa:290,an:250,sm:520,iss:420,eq:600,sr:450};
const start=Date.now();let mode=0,width=0,shown=false;
const tall=e=>DEF[e.id];
// Height each card is heading for. When a card changes size after the page has appeared, it grows or shrinks smoothly
// while the cards around it glide to their new places, instead of everything jumping.
const H=new Map(),hOf=e=>H.has(e)?H.get(e):e.offsetHeight;
// A card that has not loaded yet keeps its place open, at a typical height, so nothing below it has to move when it arrives.
// Once everything has had its chance (or failed), the gaps of cards that never came close up.
let reserve=true;
const sz=e=>hOf(e)||(reserve&&e.hidden&&!e.dataset.gone?DEF[e.id]||0:0);
/* used only if the server's file cannot be read: the same simple rule for everybody, from typical heights */
function shortest(list,base){
  const hs=base.slice();return list.map(e=>{let q=0;for(let i=1;i<hs.length;i++)if(hs[i]<hs[q]-1)q=i;hs[q]+=tall(e)+GAP;return q});
}
const baseOf=m=>m===4?[tall(wr)+GAP,tall(sw)+GAP,0,0]:m===3?[tall(wr)+GAP,tall(sw)+GAP,0]:[tall(sw)+GAP,0];
function layout(){
  const w=innerWidth,m=FOUR&&w>=1400?4:w>=1080?3:w>=760?2:1;pair.classList.toggle('four',m===4);const W=pair.clientWidth;
  const changed=m!==mode||W!==width;if(m!==mode)moves.clear();mode=m;width=W;
  const n=m,colW=(W-(n-1)*GAP)/n;
  const put=(e,x,y)=>{e.style.left=x+'px';e.style.top=y+'px'};
  all.forEach(e=>{e.style.width=(m===2&&e===wr?W:colW)+'px'});
  if(m===1){
    const list=[wr,sw,...(server?server.order.map($).filter(e=>free.includes(e)):free)];
    let y=0;list.forEach(e=>{put(e,0,y);if(sz(e))y+=sz(e)+GAP});
    pair.style.height=y+'px';return;
  }
  const top=m===2?sz(wr)+GAP:0;
  let list=free,cols=null;
  if(server&&server[n]){const by=server.order.map($).filter(e=>free.includes(e));if(by.length===free.length){list=by;cols=server[n]}}
  if(!cols)cols=shortest(list,baseOf(m));
  const y=new Array(n).fill(top);
  const drop=(e,k)=>{put(e,k*(colW+GAP),y[k]);if(sz(e))y[k]+=sz(e)+GAP};
  if(m>=3){put(wr,0,0);y[0]=sz(wr)+GAP;drop(sw,1)}else{put(wr,0,0);drop(sw,0)}
  list.forEach((e,i)=>{if(!moves.has(e))drop(e,cols[i])});
  moves.forEach((k,e)=>drop(e,k));
  pair.style.height=Math.max(...y)+'px';
}
/* The server picks columns from typical heights, so a column can end up much longer than the others. Once the real heights are
   in, the bottom card of the longest column moves under the shortest one, fading across. It moves even if it is on screen: a
   reload restores the scroll position, so the bottom cards are often in view. */
function rebalance(){
  if(mode<2)return;
  const step=(width-(mode-1)*GAP)/mode+GAP;
  for(let n=0;n<4;n++){
    const end=new Array(mode).fill(0),last=new Array(mode).fill(null);
    for(const e of all){
      const h=sz(e);if(!h)continue;
      const k=Math.round((parseFloat(e.style.left)||0)/step),b=(parseFloat(e.style.top)||0)+h;
      if(!(mode===2&&e===wr)&&b>end[k]){end[k]=b;last[k]=e}
    }
    const hi=end.indexOf(Math.max(...end)),lo=end.indexOf(Math.min(...end)),c=last[hi];
    if(!c||c===wr||c===sw||moves.has(c)||end[lo]+GAP+sz(c)>end[hi]-40)return;
    moves.set(c,lo);
    c.style.transition='none';c.classList.remove('in');layout();c.getBoundingClientRect();c.style.transition='';c.classList.add('in');
  }
}
let queued=0,moved=Date.now();const later=()=>{moved=Date.now();if(!queued)queued=requestAnimationFrame(()=>{queued=0;layout()})};
// Stay invisible until the cards have stopped resizing and their data and pictures are in (or 3.2s at most), then fade in. After that, columns are fixed and late changes glide.
let fonts=false;(document.fonts?document.fonts.ready:Promise.resolve()).then(()=>{fonts=true;later()});
// A card is ready when its data and pictures are in.
function ready(e){
  if(e.hidden||!e.offsetHeight)return false;
  if((e===wr||e===sw||e.id==='wx')&&(e.dataset.state==='loading'||/Loading|Cargando/.test(e.textContent)))return false;
  if(e.id==='fs'&&$('fs-t')&&!$('fs-t').textContent)return false;
  if([...e.querySelectorAll('img')].some(i=>i.offsetHeight&&i.getAttribute('src')&&i.loading!=='lazy'&&!i.complete))return false;
  return [...e.querySelectorAll('iframe')].every(f=>{if(!f.offsetHeight||f.closest('#yt')||f.closest('#sr')||f.loading==='lazy')return true;try{const d=f.contentDocument;return !!d&&d.URL!=='about:blank'&&d.readyState==='complete'}catch(x){return true}});
}
// Cards on the first screen fade in together, once they are all ready (3.2s at most). Cards further down follow as they are ready.
let looping=true,together=false;
function reveal(){
  const t=Date.now()-start;
  if(!shown){
    if((!fonts||!answered)&&t<1500)return setTimeout(reveal,40);
    layout();shown=true;pair.classList.add('ready');
    if(!matchMedia('(prefers-reduced-motion: reduce)').matches)setTimeout(()=>pair.classList.add('glide'),350);
  }
  if(!together){
    const top=pair.getBoundingClientRect().top;
    if(t<=3200&&!all.filter(e=>top+(parseFloat(e.style.top)||0)<innerHeight).every(e=>e.dataset.gone||ready(e)))return setTimeout(reveal,80);
    together=true;
  }
  for(const e of all)if(!e.classList.contains('in')&&e.offsetHeight&&(t>3200||ready(e)))e.classList.add('in');
  if(t<6000)setTimeout(reveal,150);else looping=false;
}
reveal();
layout();
// After the cards have had their chance to load: close the gaps left by any that never came. Cards keep their columns.
setTimeout(()=>{
  reserve=false;locked=true;pair.classList.add('nogl');all.forEach(e=>{const h=e.offsetHeight;if(h>40&&h<MAXH&&!e.hidden){LK.set(e,h);e.style.minHeight=h+'px'}});layout();rebalance();
},5500);
setTimeout(rebalance,9000); /* again, for cards whose data was slow */
/* Once the page has settled, a card never gets shorter during the visit, so nothing below it moves when its content changes. It can only grow, and only past its previous tallest. */
let locked=false;const LK=new Map();const MAXH=2400;   /* no card is ever this tall; a height this large is a transient measurement, never kept */
/* A change of width (window resize, zoom, rotating a phone) changes every card's natural height, so heights kept for the old width are dropped and taken again once it has settled. */
let lastW=innerWidth,rt=0;addEventListener('resize',()=>{clearTimeout(rt);rt=setTimeout(()=>{if(!locked||Math.abs(innerWidth-lastW)<4)return;lastW=innerWidth;LK.clear();all.forEach(e=>{e.style.minHeight=''});later();setTimeout(()=>{all.forEach(e=>{const h=e.offsetHeight;if(h>40&&h<MAXH&&!e.hidden){LK.set(e,h);e.style.minHeight=h+'px'}});later()},700)},250)});
/* A click is the visitor's own doing, so the card they clicked may shrink back (a closed section, a new calendar): re-measure it just after the change settles. */
const relock=c=>{if(!c||c.hidden)return;c.style.minHeight='';if(Date.now()<(window.__hintUntil||0))return later();const h=c.offsetHeight;if(h>40&&h<MAXH){LK.set(c,h);c.style.minHeight=h+'px'}later()};
addEventListener('click',ev=>{if(!locked)return;const c=ev.target.closest&&ev.target.closest('.pair>*');if(!c)return;[80,480,1500].forEach(t=>setTimeout(()=>relock(c),t))},true);
/* A card that animates its own size (the radio and its aerial) is followed frame by frame, not re-animated or held at its old height. */
addEventListener('mpg:grow',ev=>{const c=ev.detail,end=Date.now()+950,had=pair.classList.contains('nogl');window.__hintUntil=end;LK.delete(c);c.style.minHeight='';pair.classList.add('nogl');
  (function follow(){H.set(c,c.offsetHeight);layout();if(Date.now()<end)requestAnimationFrame(follow);else{if(!had&&!locked)pair.classList.remove('nogl');relock(c)}})()});
const calm=matchMedia('(prefers-reduced-motion: reduce)');
function settle(e){e.style.height='';e.style.overflow='';e._busy=false;const h=e.offsetHeight;if(h!==H.get(e)){H.set(e,h);later()}}
const watch=new ResizeObserver(list=>{
  for(const en of list){
    const e=en.target;if(locked&&!e.hidden&&Date.now()>=(window.__hintUntil||0)){const n=e.offsetHeight;if(n>(LK.get(e)||0)+1&&n<MAXH){LK.set(e,n);e.style.minHeight=n+'px'}}
    if(!looping&&together&&!e.classList.contains('in')&&e.offsetHeight)e.classList.add('in');
    if(e._busy)continue;
    const now=e.offsetHeight,was=H.get(e);
    if(Date.now()<(window.__hintUntil||0)){H.set(e,now);continue}
    if(was!==undefined&&now&&Math.abs(now-was)>2&&pair.classList.contains('glide')&&!calm.matches){
      e._busy=true;e.style.overflow='hidden';e.style.height=was+'px';e.getBoundingClientRect();
      e.style.height=now+'px';H.set(e,now);setTimeout(()=>settle(e),400);
    }else H.set(e,now);
  }
  later();
});
all.forEach(e=>watch.observe(e));
addEventListener('resize',later);
dispatchEvent(new Event('mpg:layout'));
})();
