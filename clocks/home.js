// Clock of the day: builds its own card.
(()=>{
const POOL=['classic', '24-hour', 'french', 'beat', 'catalan', 'binary-columns', 'binary-watch', 'binary-shapes', 'bell', 'unix', 'ethiopian', 'swahili', 'mars', 'thai', 'hex', 'sidereal', 'molossia'];
const pair=document.querySelector('.pair'),cell=document.getElementById('cell');if(!pair||!cell)return;
// The card is always the same height. A clock that is taller is scaled down to fit; a shorter one is centred.
const BOX=440;
const css=document.createElement('style');css.textContent='#clockcell .ckbox{transition:height .35s ease;position:relative;height:'+BOX+'px;overflow:hidden;margin-top:2px}#clockcell iframe{position:absolute;left:0;top:0;width:100%;border:0;background:transparent;margin:0;transform-origin:50% 0}';document.head.appendChild(css);
const card=document.createElement('section');card.className='cell';card.id='clockcell';
card.innerHTML='<div class="chead">Clock of the day</div><div class="ckbox"></div>';
let f=card.querySelector('.ckbox').appendChild(document.createElement('iframe'));f.style.height=BOX+'px';
const box=card.querySelector('.ckbox');
// The card is as tall as the clock needs (a tall clock is scaled down to fit), so a small clock does not float in empty space.
let last=0;const fit=h=>{const max=document.documentElement.dataset.mv==='home'?330:BOX;const k=Math.min(1,(max-12)/h);last=h;f.style.height=h+'px';f.style.top='6px';f.style.transform='scale('+k+')';box.style.height=Math.round(Math.max(150,h*k+12))+'px'};
// on a phone the featured row uses a shorter clock, the clock's own page the full one
addEventListener('mpg:view',()=>{if(last)fit(last)});
// one clock per local day, going through a fixed shuffled order
const day=Math.floor((Date.now()-new Date().getTimezoneOffset()*60000)/864e5),n=POOL.length;
let cur=POOL[((day*7)%n+n)%n];
const src=id=>'clocks/'+id+'.html?v=9';
box.dataset.keep='1';   /* this box always has a set height */
const show=id=>{cur=id;if(!f.getAttribute('src')){f.title=id+' clock';fit(BOX);f.src=src(id);return}
  window.mpgSwap(box,()=>f,()=>{const g=document.createElement('iframe');g.title=id+' clock';g.style.height=BOX+'px';g.dataset.pos='absolute';g.src=src(id);return g},g=>{f=g;fit(g._h||BOX)})};
addEventListener('message',e=>{if(!e.data||e.data.type!=='clock:height')return;if(e.source===f.contentWindow)return fit(e.data.height);const g=box._next;if(g&&e.source===g.contentWindow)g._h=e.data.height});
card.insertAdjacentHTML('beforeend','<a class="more" href="clocks.html">See all clocks →</a>');
const btn=card.appendChild(document.createElement('button'));btn.type='button';btn.className='shuf';btn.setAttribute('aria-label','Show a different clock');
btn.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M16 3h5v5M4 20 21 3M21 16v5h-5M15 15l6 6M4 4l5 5"/></svg>';
const asked=new URLSearchParams(location.search).get('clock');show(POOL.includes(asked)?asked:cur);
const go=window.mpgHistory(card,show,cur);
btn.onclick=()=>{const rest=POOL.filter(x=>x!==cur);go(rest[Math.floor(Math.random()*rest.length)])};
cell.after(card); // layout.js decides where it ends up
})();
