// Home page card placement.
// Writing and subway never move. The other cards reshuffle at 4am, noon and 8pm New York time (same order for
// every visitor), then are shared between the columns by their real heights at the moment the page appears. Cards are positioned, not moved in the page, so videos and clocks never reload.
(()=>{
// FOUR COLUMNS: on screens at least 1400px wide the cards go into four columns (a bit narrower). To go back to the
// three-column page everywhere, change true to false on the next line. Nothing else needs to change.
const FOUR=false;
const pair=document.querySelector('.pair'),$=i=>document.getElementById(i);
const wr=$('wr'),sw=$('sw'),clock=$('clockcell');
if(!pair||!wr||!sw)return;
function period(){
  const p={};new Intl.DateTimeFormat('en-US',{timeZone:'America/New_York',hourCycle:'h23',year:'numeric',month:'numeric',day:'numeric',hour:'numeric'}).formatToParts(new Date()).forEach(x=>p[x.type]=+x.value);
  return Math.floor((Date.UTC(p.year,p.month-1,p.day,p.hour)/36e5-4)/8);
}
function seeded(a){return()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const base_=['cell','yt','fs','wx','hu','ipa','sm','an','iss','eq','sr','clockcell'].map($).filter(Boolean);
let slot=period();
function order(){
  const r=seeded(slot),a=base_.slice();
  for(let i=a.length-1;i>0;i--){const j=Math.floor(r()*(i+1));[a[i],a[j]]=[a[j],a[i]]}
  return a;
}
const free=order(),all=[wr,sw,...free],GAP=14;
const css=document.createElement('style');
css.textContent='.pair.placed{display:block;position:relative}.pair.placed>*{position:absolute!important;margin:0!important;max-width:none!important;box-sizing:border-box;opacity:0;scale:.965}'
 +'.pair.placed>.in{opacity:1;scale:1;transition:opacity .55s ease,scale .55s ease}'
 +'.pair.placed.glide>*{transition:top .35s ease,height .35s ease,background-color .4s,border-color .4s,opacity .55s ease,scale .55s ease}'
 +'@media(prefers-reduced-motion:reduce){.pair.placed>*{scale:1}.pair.placed>.in{transition:none}}';
document.head.appendChild(css);pair.classList.add('placed');
// Typical heights. Columns are chosen from these and never from what happened to load this time.
const DEF={wr:490,sw:390,cell:640,yt:430,fs:142,wx:430,clockcell:420,hu:282,ipa:290,an:250,sm:620,iss:420,eq:600,sr:450};
const start=Date.now();let mode=0,plan=null,width=0,shown=false;
let real=false;// until the page is revealed, typical heights; after that, the heights the cards really have
const tall=e=>real&&ready(e)?hOf(e):DEF[e.id];
// Height each card is heading for. When a card changes size after the page has appeared, it grows or shrinks smoothly
// while the cards around it glide to their new places, instead of everything jumping.
const H=new Map(),hOf=e=>H.has(e)?H.get(e):e.offsetHeight;
// Try every way of sharing the free cards between n columns; keep the most even.
function best(n,base){
  const k=free.length,total=n**k,score=new Float32Array(total),hs=new Array(n),ht=free.map(e=>tall(e)+GAP);let low=Infinity;
  for(let code=0;code<total;code++){
    for(let i=0;i<n;i++)hs[i]=base[i];
    let c=code;for(let i=0;i<k;i++){const q=c%n;c=(c-q)/n;hs[q]+=ht[i]}
    let max=-Infinity,min=Infinity;for(let i=0;i<n;i++){if(hs[i]>max)max=hs[i];if(hs[i]<min)min=hs[i]}
    const s=max+(max-min);score[code]=s;if(s<low)low=s;
  }
  let count=0;for(let code=0;code<total;code++)if(score[code]<=low+40)count++;
  let pick=Math.floor(seeded(slot)()*count),chosen=0;
  for(let code=0;code<total;code++)if(score[code]<=low+40){if(pick--===0){chosen=code;break}}
  const cols=[];let c=chosen;for(let i=0;i<k;i++){const q=c%n;c=(c-q)/n;cols.push(q)}
  return{cols};
}
// Four columns: too many combinations to try them all, so give each card (in this period's shuffled order) to the shortest column.
function shortest(base){
  const hs=base.slice(),cols=[],ht=free.map(e=>tall(e)+GAP);
  free.forEach((e,j)=>{let q=0;for(let i=1;i<hs.length;i++)if(hs[i]<hs[q]-1)q=i;cols.push(q);hs[q]+=ht[j]})
  return cols;
}
function layout(){
  const w=innerWidth,m=FOUR&&w>=1400?4:w>=1080?3:w>=760?2:1;pair.classList.toggle('four',m===4);const W=pair.clientWidth;
  const changed=m!==mode||W!==width;mode=m;width=W;
  const n=m,colW=(W-(n-1)*GAP)/n;
  const put=(e,x,y)=>{e.style.left=x+'px';e.style.top=y+'px'};
  all.forEach(e=>{e.style.width=(m===2&&e===wr?W:colW)+'px'});
  if(m===1){
    const list=[wr,sw,...free];
    let y=0;list.forEach(e=>{put(e,0,y);if(hOf(e))y+=hOf(e)+GAP});
    pair.style.height=y+'px';return;
  }
  const top=m===2?hOf(wr)+GAP:0;
  const base=m===4?[tall(wr)+GAP,tall(sw)+GAP,0,0]:m===3?[tall(wr)+GAP,tall(sw)+GAP,0]:[tall(sw)+GAP,0];
  if(changed||!plan)plan=m===4?shortest(base):best(n,base).cols;
  const y=new Array(n).fill(top);
  const drop=(e,k)=>{put(e,k*(colW+GAP),y[k]);if(hOf(e))y[k]+=hOf(e)+GAP};
  if(m>=3){put(wr,0,0);y[0]=hOf(wr)+GAP;drop(sw,1)}else{put(wr,0,0);drop(sw,0)}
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
  return [...e.querySelectorAll('iframe')].every(f=>{if(!f.offsetHeight||f.closest('#yt')||f.loading==='lazy')return true;try{const d=f.contentDocument;return !!d&&d.URL!=='about:blank'&&d.readyState==='complete'}catch(x){return true}});
}
// The page appears as soon as fonts are in. Each card then materializes the moment it is ready (3.2s at most), in the place it was given.
let looping=true;
function reveal(){
  const t=Date.now()-start;
  if(!shown){
    if(!fonts&&t<1500)return setTimeout(reveal,40);
    real=true;plan=null;layout();shown=true;pair.classList.add('ready');
    if(!matchMedia('(prefers-reduced-motion: reduce)').matches)setTimeout(()=>pair.classList.add('glide'),350);
  }
  for(const e of all)if(!e.classList.contains('in')&&e.offsetHeight&&(t>3200||ready(e)))e.classList.add('in');
  if(t<6000)setTimeout(reveal,150);else looping=false;
}
reveal();
layout();
const calm=matchMedia('(prefers-reduced-motion: reduce)');
function settle(e){e.style.height='';e.style.overflow='';e._busy=false;const h=e.offsetHeight;if(h!==H.get(e)){H.set(e,h);later()}}
const watch=new ResizeObserver(list=>{
  for(const en of list){
    const e=en.target;if(!looping&&!e.classList.contains('in')&&e.offsetHeight)e.classList.add('in');
    if(e._busy)continue;
    const now=e.offsetHeight,was=H.get(e);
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
