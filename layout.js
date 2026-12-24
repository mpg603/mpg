// Home page card placement.
// Writing and subway never move. The other cards reshuffle at 4am, noon and 8pm New York time (same order for
// every visitor), then are shared between the columns by their real heights at the moment the page appears. Cards are positioned, not moved in the page, so videos and clocks never reload.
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
function seeded(a){return()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const base_=['cell','yt','fs','wx','hu','ipa','sm','an','iss','eq','sr','clockcell','wk','emp','wv','rd'].map($).filter(Boolean);
let slot=period();
function order(){
  const r=seeded(slot),a=base_.slice();
  for(let i=a.length-1;i>0;i--){const j=Math.floor(r()*(i+1));[a[i],a[j]]=[a[j],a[i]]}
  return a;
}
const free=order(),all=[wr,sw,...free],GAP=18;
const css=document.createElement('style');
css.textContent='.pair.placed{display:block;position:relative}.pair.placed>*{position:absolute!important;margin:0!important;max-width:none!important;box-sizing:border-box;opacity:0;scale:.965}'
 +'.pair.placed>.in{opacity:1;scale:1;transition:opacity .55s ease,scale .55s ease}'
 +'.pair.placed.glide>*{transition:top .45s ease,left .45s ease,height .35s ease,background-color .4s,border-color .4s,opacity .55s ease,scale .55s ease}'
 +'.pair.placed.glide.nogl>*{transition:opacity .55s ease,scale .55s ease}'
 +'@media(prefers-reduced-motion:reduce){.pair.placed>*{scale:1}.pair.placed>.in{transition:none}}';
document.head.appendChild(css);pair.classList.add('placed');
// Typical heights. Columns are chosen from these and never from what happened to load this time.
const DEF={wv:470,rd:405,emp:560,wk:780,wr:490,sw:390,cell:640,yt:430,fs:118,wx:395,clockcell:420,hu:282,ipa:290,an:250,sm:520,iss:420,eq:600,sr:450};
const start=Date.now();let mode=0,plan=null,width=0,shown=false;
// Planning uses typical heights, or the heights this device measured on an earlier visit. It never uses what happened to be loaded
// this time, and the finished plan is kept for the whole 8-hour period, so reloading the page never rearranges the cards.
const LS='mpg-lay';
const lsGet=()=>{try{return JSON.parse(localStorage.getItem(LS)||'null')||{}}catch(e){return{}}};
const lsSet=o=>{try{localStorage.setItem(LS,JSON.stringify(o))}catch(e){}};
const saved=lsGet();let HSok=false;
const tall=e=>HSok&&saved.h&&saved.h[e.id]?saved.h[e.id]:DEF[e.id];
// Height each card is heading for. When a card changes size after the page has appeared, it grows or shrinks smoothly
// while the cards around it glide to their new places, instead of everything jumping.
const H=new Map(),hOf=e=>H.has(e)?H.get(e):e.offsetHeight;
// A card that has not loaded yet keeps its place open, at a typical height, so nothing below it has to move when it arrives.
// Once everything has had its chance (or failed), the gaps of cards that never came close up.
let reserve=true;
const sz=e=>hOf(e)||(reserve&&e.hidden&&!e.dataset.gone?DEF[e.id]||0:0);
// Share the free cards between n columns as evenly as possible. Trying every combination takes n to the power k steps (about 14 million for
// three columns and fifteen cards, which froze the page for seconds), so instead: start from many shuffled deals, improve each one by moving
// or swapping cards until nothing helps, and pick (by this period's seed) among the plans that end up within 40px of the best.
function best(n,base,T){
  T=T||tall;
  const k=free.length,ht=free.map(e=>T(e)+GAP),rnd=seeded(slot),hs=new Array(n);
  const score=cols=>{for(let i=0;i<n;i++)hs[i]=base[i];for(let i=0;i<k;i++)hs[cols[i]]+=ht[i];let max=-Infinity,min=Infinity;for(let i=0;i<n;i++){if(hs[i]>max)max=hs[i];if(hs[i]<min)min=hs[i]}return max+(max-min)};
  const found=[],seen=new Set();let low=Infinity;
  for(let r=0;r<240;r++){
    const cols=[];for(let i=0;i<k;i++)cols.push(Math.floor(rnd()*n));
    let cur=score(cols),moved=true;
    while(moved){
      moved=false;
      for(let i=0;i<k;i++){
        const keep=cols[i];
        for(let q=0;q<n;q++){if(q===keep)continue;cols[i]=q;const s=score(cols);if(s<cur-.5){cur=s;moved=true;break}cols[i]=keep}
        if(cols[i]!==keep)continue;
        for(let j=i+1;j<k;j++){
          if(cols[j]===keep)continue;const o=cols[j];cols[j]=keep;cols[i]=o;const s=score(cols);
          if(s<cur-.5){cur=s;moved=true;break}cols[i]=keep;cols[j]=o}
      }
    }
    const key=cols.join('');if(!seen.has(key)){seen.add(key);found.push({cols:cols.slice(),s:cur});if(cur<low)low=cur}
  }
  const ok=found.filter(f=>f.s<=low+40);
  return{cols:ok[Math.floor(rnd()*ok.length)].cols,low};
}
// Four columns: too many combinations to try them all, so give each card (in this period's shuffled order) to the shortest column.
function shortest(base){
  const hs=base.slice(),cols=[],ht=free.map(e=>tall(e)+GAP);
  free.forEach((e,j)=>{let q=0;for(let i=1;i<hs.length;i++)if(hs[i]<hs[q]-1)q=i;cols.push(q);hs[q]+=ht[j]})
  return cols;
}
const baseOf=m=>m===4?[tall(wr)+GAP,tall(sw)+GAP,0,0]:m===3?[tall(wr)+GAP,tall(sw)+GAP,0]:[tall(sw)+GAP,0];
// The columns are first chosen from typical heights, before the cards' data has arrived. Once the cards are in, check once whether
// a different split is clearly more even, and if so let the cards glide to it. Small differences are left alone.
function layout(){
  const w=innerWidth,m=FOUR&&w>=1400?4:w>=1080?3:w>=760?2:1;pair.classList.toggle('four',m===4);const W=pair.clientWidth;
  const changed=m!==mode||W!==width;mode=m;width=W;
  const n=m,colW=(W-(n-1)*GAP)/n;
  const put=(e,x,y)=>{e.style.left=x+'px';e.style.top=y+'px'};
  all.forEach(e=>{e.style.width=(m===2&&e===wr?W:colW)+'px'});
  if(m===1){
    const list=[wr,sw,...free];
    let y=0;list.forEach(e=>{put(e,0,y);if(sz(e))y+=sz(e)+GAP});
    pair.style.height=y+'px';return;
  }
  const top=m===2?sz(wr)+GAP:0;
  if(changed||!plan){
    HSok=!!saved.hw&&Math.abs(saved.hw-W)<150;
    const key=slot+'|'+n+'|'+Math.round(W/40)+'|'+(HSok?1:0)+'|'+free.map(e=>e.id).join(',');
    if(m!==4&&saved.plan&&saved.plan.key===key)plan=saved.plan.cols;
    else{plan=m===4?shortest(baseOf(m)):best(n,baseOf(m)).cols;if(m!==4){saved.plan={key,cols:plan};lsSet(saved)}}
  }
  const y=new Array(n).fill(top);
  const drop=(e,k)=>{put(e,k*(colW+GAP),y[k]);if(sz(e))y[k]+=sz(e)+GAP};
  if(m>=3){put(wr,0,0);y[0]=sz(wr)+GAP;drop(sw,1)}else{put(wr,0,0);drop(sw,0)}
  free.forEach((e,i)=>drop(e,plan[i]));
  pair.style.height=Math.max(...y)+'px';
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
// The page appears as soon as fonts are in. Each card then materializes the moment it is ready (3.2s at most), in the place it was given.
let looping=true;
function reveal(){
  const t=Date.now()-start;
  if(!shown){
    if(!fonts&&t<1500)return setTimeout(reveal,40);
    plan=null;layout();shown=true;pair.classList.add('ready');
    if(!matchMedia('(prefers-reduced-motion: reduce)').matches)setTimeout(()=>pair.classList.add('glide'),350);
  }
  for(const e of all)if(!e.classList.contains('in')&&e.offsetHeight&&(t>3200||ready(e)))e.classList.add('in');
  if(t<6000)setTimeout(reveal,150);else looping=false;
}
reveal();
layout();
// After the cards have had their chance to load: close the gaps left by any that never came, and note the heights for next time.
setTimeout(()=>{
  reserve=false;locked=true;pair.classList.add('nogl');all.forEach(e=>{const h=e.offsetHeight;if(h>40&&h<MAXH&&!e.hidden){LK.set(e,h);e.style.minHeight=h+'px'}});layout();
  // The columns were chosen from typical heights. Now that every card has its real data, check them against the real heights, and if one
  // column has ended up clearly longer than the others, move to the most even split once. That split is then kept for the rest of the period.
  if(mode>=2&&mode<4&&plan){
    const real=e=>hOf(e)||0,n=mode,bs=n===3?[real(wr)+GAP,real(sw)+GAP,0]:[real(sw)+GAP,0];
    const hs=bs.slice();free.forEach((e,i)=>{if(real(e))hs[plan[i]]+=real(e)+GAP});
    const cur=Math.max(...hs)+(Math.max(...hs)-Math.min(...hs)),b=best(n,bs,real);
    if(cur>b.low+120){
      plan=b.cols;
      const key=slot+'|'+n+'|'+Math.round(pair.clientWidth/40)+'|1|'+free.map(e=>e.id).join(',');
      saved.plan={key,cols:plan};lsSet(saved);layout();
    }
  }
  const h={};let any=false;for(const e of all)if(!e.hidden&&e.offsetHeight>40){h[e.id]=Math.round(hOf(e));any=true}
  if(any&&mode>=2){saved.h=Object.assign(saved.h||{},h);saved.hw=pair.clientWidth;lsSet(saved)}
},5500);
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
    if(!looping&&!e.classList.contains('in')&&e.offsetHeight)e.classList.add('in');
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
setInterval(()=>{const p=period();if(p!==slot){slot=p;free.splice(0,free.length,...order());plan=null;layout();dispatchEvent(new Event('mpg:layout'))}},30000);
dispatchEvent(new Event('mpg:layout'));
})();
