// Home page card placement.
// Writing and subway never move. The other cards are arranged from their real heights so the columns
// end as evenly as possible. Cards are positioned, not moved in the page, so videos and clocks never reload.
(()=>{
const pair=document.querySelector('.pair'),$=i=>document.getElementById(i);
const wr=$('wr'),sw=$('sw'),clock=$('clockcell');
if(!pair||!wr||!sw)return;
const others=['cell','yt','fs','wx'].map($).filter(Boolean);
for(let i=others.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[others[i],others[j]]=[others[j],others[i]]}
const free=clock?[...others,clock]:others,all=[wr,sw,...free],GAP=14,SETTLE=6000;
const css=document.createElement('style');
css.textContent='.pair.placed{display:block;position:relative}.pair.placed>*{position:absolute!important;margin:0!important;max-width:none!important;box-sizing:border-box}';
document.head.appendChild(css);pair.classList.add('placed');
// Heights seen on the last visit are used until a card has loaded, so there is little shifting.
const KEY='mpg-card-heights-v1',DEF={wr:490,sw:360,cell:506,yt:360,fs:118,wx:340,clockcell:515};
let saved={};try{saved=JSON.parse(localStorage.getItem(KEY))||{}}catch(e){}
const start=Date.now();let mode=0,plan=null,width=0;
const settling=()=>Date.now()-start<SETTLE;
const tall=e=>{const h=e.offsetHeight,old=saved[mode+e.id];return settling()?Math.max(h,old||(e.id==='fs'||e.id==='cell'||e.id==='clockcell'?h:DEF[e.id])):h||old||DEF[e.id]};
// Try every way of sharing the free cards between n columns; keep the most even.
function best(n,base){
  const options=[];
  for(let code=0;code<n**free.length;code++){
    const h=base.slice(),cols=[];let c=code;
    for(const e of free){const k=c%n;c=Math.floor(c/n);cols.push(k);h[k]+=tall(e)+GAP}
    const max=Math.max(...h);options.push({cols,score:max+(max-Math.min(...h))})
  }
  const low=Math.min(...options.map(o=>o.score)),good=options.filter(o=>o.score<=low+40);
  return good[Math.floor(Math.random()*good.length)];
}
const score=(cols,n,base)=>{const h=base.slice();free.forEach((e,i)=>h[cols[i]]+=tall(e)+GAP);const max=Math.max(...h);return max+(max-Math.min(...h))};
function layout(){
  const W=pair.clientWidth,w=innerWidth,m=w>=1080?3:w>=760?2:1;
  const changed=m!==mode||W!==width;mode=m;width=W;
  const n=m,colW=(W-(n-1)*GAP)/n;
  const put=(e,x,y)=>{e.style.left=x+'px';e.style.top=y+'px'};
  all.forEach(e=>{e.style.width=(m===2&&e===wr?W:colW)+'px'});
  if(m===1){
    const list=[wr,sw,...others];
    if(clock){if(changed||settling()||!plan){const after=list.slice(1).reduce((a,b)=>tall(b)<tall(a)?b:a);plan=list.indexOf(after)+1}list.splice(plan,0,clock)}
    let y=0;list.forEach(e=>{put(e,0,y);if(e.offsetHeight)y+=e.offsetHeight+GAP});
    pair.style.height=y+'px';return;
  }
  const top=m===2?wr.offsetHeight+GAP:0;
  const base=m===3?[tall(wr)+GAP,tall(sw)+GAP,0]:[tall(sw)+GAP,0];
  if(changed||!plan)plan=best(n,base).cols;
  else if(settling()){const next=best(n,base);if(score(plan,n,base)-next.score>80)plan=next.cols}
  const y=new Array(n).fill(top);
  const drop=(e,k)=>{put(e,k*(colW+GAP),y[k]);if(e.offsetHeight)y[k]+=e.offsetHeight+GAP};
  if(m===3){put(wr,0,0);y[0]=wr.offsetHeight+GAP;drop(sw,1)}else{put(wr,0,0);drop(sw,0)}
  free.forEach((e,i)=>drop(e,plan[i]));
  pair.style.height=Math.max(...y)+'px';
}
let queued=0;const later=()=>{if(!queued)queued=requestAnimationFrame(()=>{queued=0;layout()})};
layout();
const watch=new ResizeObserver(later);all.forEach(e=>watch.observe(e));
addEventListener('resize',later);
setTimeout(()=>{all.forEach(e=>{if(e.offsetHeight)saved[mode+e.id]=e.offsetHeight});try{localStorage.setItem(KEY,JSON.stringify(saved))}catch(e){}layout()},SETTLE+100);
dispatchEvent(new Event('mpg:layout'));
})();
