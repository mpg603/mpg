// Home page card placement.
// Writing and subway never move. Calendar, video, First Spin and weather are shuffled on each load,
// each going to the shortest column. The clock is placed last, in whichever column is then shortest.
(()=>{
const pair=document.querySelector('.pair'),$=i=>document.getElementById(i);
const wr=$('wr'),sw=$('sw'),clock=$('clockcell');
if(!pair||!wr||!sw)return;
const others=['cell','yt','fs','wx'].map($).filter(Boolean);
for(let i=others.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[others[i],others[j]]=[others[j],others[i]]}
// Typical card heights. Fixed numbers, so cards never jump while content loads.
const H={wr:560,sw:430,cell:480,yt:340,fs:110,wx:340,clockcell:520};
const tall=e=>H[e.id]||300,sum=a=>a.reduce((n,e)=>n+tall(e)+14,0);
const least=cols=>cols.reduce((a,b)=>sum(b)<sum(a)?b:a);
let mode=0,made=[];
const stack=(cls,kids)=>{const d=document.createElement('div');d.className='col stack '+cls;kids.forEach(k=>d.appendChild(k));pair.appendChild(d);made.push(d)};
function build(){
  const old=made;made=[];
  if(mode===1){
    const list=[wr,sw,...others];
    if(clock){const after=list.slice(1).reduce((a,b)=>tall(b)<tall(a)?b:a);list.splice(list.indexOf(after)+1,0,clock)}
    stack('one',list);
  }else{
    const cols=mode===3?[[wr],[sw],[]]:[[sw],[]];
    others.forEach(e=>least(cols).push(e));
    if(clock)least(cols).push(clock);
    if(mode===2)pair.appendChild(wr);
    cols.forEach((c,i)=>stack(i===0?'l':i===cols.length-1?'r':'m',c));
  }
  old.forEach(d=>d.remove());
  dispatchEvent(new Event('mpg:layout'));
}
function setMode(){const w=innerWidth,m=w>=1080?3:w>=760?2:1;if(m!==mode){mode=m;build()}}
setMode();addEventListener('resize',setMode);
})();
