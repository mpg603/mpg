// The earthquake card: tap it and it shakes, then stays wherever it ended up. Tap again and it wanders further.
// Hold it for a second and it glides back home. Position is remembered on this device. Desktop only.
(()=>{
if(matchMedia('(max-width:759px)').matches)return;
const el=document.getElementById('eq');if(!el)return;
const KEY='mpg-quake',reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
let s={x:0,y:0,r:0};
try{const v=JSON.parse(localStorage.getItem(KEY)||'null');if(v&&isFinite(v.x)&&isFinite(v.y)&&isFinite(v.r))s=v}catch(e){}
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(s))}catch(e){}};
const apply=()=>{el.style.translate=s.x+'px '+s.y+'px';el.style.rotate=s.r+'deg';el.style.zIndex=(s.x||s.y)?'6':''};
/* The white quote bar above the cards is a wall: the card bumps against it and never slides over it. */
const ceiling=()=>{const p=el.parentElement.getBoundingClientRect();return p.top+scrollY-14};
const keepBelowBar=()=>{const r=el.getBoundingClientRect(),over=ceiling()-(r.top+scrollY);if(over>0&&(s.x||s.y)){s={x:s.x,y:Math.round(s.y+over),r:s.r};save();apply()}};
apply();
addEventListener('load',()=>setTimeout(keepBelowBar,3500));
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
let down=null,held=false,timer=0;
el.addEventListener('pointerdown',e=>{if(e.button||e.target.closest('a,button,input,select,textarea'))return;
 held=false;down={x:e.clientX,y:e.clientY};clearTimeout(timer);
 timer=setTimeout(()=>{if(!down)return;held=true;home()},1100)});
addEventListener('pointermove',e=>{if(down&&Math.hypot(e.clientX-down.x,e.clientY-down.y)>8){down=null;clearTimeout(timer)}});
addEventListener('pointerup',()=>{clearTimeout(timer)});
el.addEventListener('click',e=>{
 if(held){held=false;return}
 if(!down||e.target.closest('a,button,input,select,textarea'))return;
 down=null;shake()});
function shake(){
 const r=el.getBoundingClientRect(),bx=r.left+scrollX-s.x,by=r.top+scrollY-s.y,w=r.width,h=r.height;
 const a=Math.random()*Math.PI*2,m=70+Math.random()*130;
 const nx=clamp(s.x+Math.cos(a)*m,8-bx,document.documentElement.clientWidth-w-8-bx);
 const top=ceiling()-by,ny=clamp(s.y+Math.sin(a)*m,top,document.documentElement.scrollHeight-h*.4-by);
 const nr=clamp(s.r+(Math.random()*8-4),-7,7);
 const from={x:s.x,y:s.y,r:s.r};
 s={x:Math.round(nx),y:Math.round(ny),r:Math.round(nr*10)/10};save();el.style.zIndex='6';
 if(reduce||!el.animate){apply();return}
 const j=()=>(Math.random()*2-1);
 const kf=[];for(let i=0;i<7;i++){const k=i/7*(1-i/9);kf.push({translate:(from.x+j()*(9-i))+'px '+Math.max(top,from.y+j()*(9-i))+'px',rotate:(from.r+j()*(3-i*.3))+'deg'})}
 kf.push({translate:s.x+'px '+s.y+'px',rotate:s.r+'deg'});
 el.style.translate=s.x+'px '+s.y+'px';el.style.rotate=s.r+'deg';
 el.animate(kf,{duration:650,easing:'cubic-bezier(.2,.8,.2,1)'});
}
function home(){
 s={x:0,y:0,r:0};save();
 if(reduce||!el.animate){apply();return}
 const f={translate:el.style.translate||'0px 0px',rotate:el.style.rotate||'0deg'};
 el.style.translate='0px 0px';el.style.rotate='0deg';
 el.animate([f,{translate:'0px 0px',rotate:'0deg'}],{duration:600,easing:'cubic-bezier(.22,.8,.2,1)'}).finished.then(()=>{el.style.zIndex=''},()=>{});
}
})();
