// Clock of the day: adds its own card under the calendar. Nothing else on the page is changed.
(()=>{
const POOL=['classic', '24-hour', 'french', 'beat', 'catalan', 'binary-columns', 'binary-watch', 'binary-shapes', 'bell', 'unix', 'ethiopian', 'swahili', 'mars', 'thai', 'hex'];
const pair=document.querySelector('.pair'),cell=document.getElementById('cell');if(!pair||!cell)return;
const css=document.createElement('style');css.textContent='#clockcell iframe{display:block;width:100%;border:0;background:transparent;margin-top:2px}';document.head.appendChild(css);
const card=document.createElement('section');card.className='cell';card.id='clockcell';
card.innerHTML='<div class="chead">Clock of the day</div>';
const f=card.appendChild(document.createElement('iframe'));f.style.height='430px';
// one clock per local day, going through a fixed shuffled order
const day=Math.floor((Date.now()-new Date().getTimezoneOffset()*60000)/864e5),n=POOL.length;
let cur=POOL[((day*7)%n+n)%n];
const show=id=>{cur=id;f.title=id+' clock';f.src='clocks/'+id+'.html'};
addEventListener('message',e=>{if(e.source===f.contentWindow&&e.data&&e.data.type==='clock:height')f.style.height=e.data.height+'px'});
const btn=card.appendChild(document.createElement('button'));btn.type='button';btn.className='shuf';btn.setAttribute('aria-label','Show a different clock');
btn.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M16 3h5v5M4 20 21 3M21 16v5h-5M15 15l6 6M4 4l5 5"/></svg>';
btn.onclick=()=>{const rest=POOL.filter(x=>x!==cur);show(rest[Math.floor(Math.random()*rest.length)])};
const asked=new URLSearchParams(location.search).get('clock');show(POOL.includes(asked)?asked:cur);
// stay under the calendar however the page rearranges its columns
const wrap=document.createElement('div');wrap.className='col stack r';
const place=()=>{
  if(cell.parentNode===pair&&innerWidth>=760){cell.before(wrap);wrap.append(cell,card)}
  else if(cell.nextElementSibling!==card)cell.after(card);
  if(wrap.parentNode&&!wrap.children.length)wrap.remove();
};
place();new MutationObserver(place).observe(pair,{childList:true,subtree:false});
addEventListener('resize',()=>requestAnimationFrame(place));
})();
