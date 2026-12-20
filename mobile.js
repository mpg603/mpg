// Phone home screen: four questions (Where? When? What? How many?) -> a list of small rows -> the full card.
// Only runs below 760px. The cards stay in the page (so videos and clocks keep running); this just chooses which one is shown.
(()=>{
const mq=matchMedia('(max-width:759px)');
if(!mq.matches)return;
const root=document.documentElement,$=i=>document.getElementById(i),home=document.querySelector('.home'),pair=document.querySelector('.pair');
if(!home||!pair)return;
root.classList.add('mob');
mq.addEventListener('change',e=>{if(!e.matches)location.reload()});
const es=()=>(root.lang||'').startsWith('es');
const CATS=[
 {k:'where',en:'Where?',es:'¿Dónde?',ids:['sr','iss','eq','wx','sm']},
 {k:'when',en:'When?',es:'¿Cuándo?',ids:['cell','clockcell']},
 {k:'what',en:'What?',es:'¿Qué?',ids:['an','ipa','fs','yt','wr']},
 {k:'many',en:'How many?',es:'¿Cuántos?',ids:['hu','sw']}];
const T={sr:['Webcam','Cámara web'],iss:['Space station','Estación espacial'],eq:['Earthquakes','Terremotos'],wx:['World extremes','Extremos del mundo'],sm:['Local news, somewhere','Noticias locales, en algún lugar'],
 cell:['Calendar of the day','Calendario del día'],clockcell:['Clock of the day','Reloj del día'],an:['Animal of the day','Animal del día'],ipa:['IPA sound of the day','Sonido IPA del día'],
 fs:['First spin','Primera escucha'],yt:['Que viva YouTube','Que viva YouTube'],wr:['Latest writing','Última escritura'],hu:['Humans','Humanos'],sw:['NYC Subwaits','NYC Subwaits']};
const L=o=>es()?o.es:o.en,title=id=>T[id][es()?1:0];
const clean=s=>(s||'').replace(/\s+/g,' ').trim();
const tx=id=>{const e=$(id);return e?clean(e.innerText):''};
const slug=id=>{const f=$(id)&&$(id).querySelector('iframe');const m=f&&(f.getAttribute('src')||'').match(/([\w-]+)\.html/);return m?m[1].replace(/-/g,' ').replace(/^./,c=>c.toUpperCase()):''};
const generic=id=>{const e=$(id);if(!e)return '';const ls=(e.innerText||'').split('\n').map(clean).filter(x=>x.length>3&&x.length<80&&x!=='?'&&!/^(see all|source|watch on|read my|all songs|meet it)/i.test(x));return ls.slice(1,2).join('')};
const PK={sr:()=>tx('sr-place'),iss:()=>tx('iss-over')||tx('iss-reg'),eq:()=>tx('eq-big'),an:()=>tx('an-n'),
 hu:()=>{const n=tx('hu-now');return n?n+(es()?' vivos hoy':' alive today'):''},
 ipa:()=>[tx('ipa-sym'),tx('ipa-name')].filter(Boolean).join(' '),sm:()=>tx('sm-place'),
 fs:()=>[tx('fs-t'),tx('fs-a')].filter(Boolean).join(' · '),wr:()=>tx('wr-title'),
 cell:()=>slug('cell'),clockcell:()=>slug('clockcell'),sw:()=>{const l=$('sw-list');return l&&l.children[0]?clean(l.children[0].innerText):''}};
const peek=id=>{let s='';try{s=(PK[id]||(()=>''))()||generic(id)}catch(e){}return s.length>70?s.slice(0,68)+'…':s};
const avail=id=>{const e=$(id);return !!e&&!e.hidden&&!e.dataset.gone};
const css=document.createElement('style');
css.textContent='#mn{display:block;margin:18px 0 0}'
+'#mn .mn-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}'
+'#mn .mn-tile{display:flex;flex-direction:column;justify-content:space-between;min-height:168px;padding:16px 16px 14px;border:1px solid var(--line);border-radius:16px;text-align:left;font:inherit;cursor:pointer;-webkit-tap-highlight-color:transparent}'
+'#mn .mn-q{font:700 30px/1.05 var(--text);letter-spacing:-.01em}'
+'#mn .mn-pk{display:block;font:400 14px/1.35 var(--ui);opacity:.82;margin-top:10px}'
+'#mn .mn-pk span{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}'
+'#mn .mn-bar{position:sticky;top:0;z-index:6;display:flex;align-items:center;gap:10px;padding:8px 0;background:var(--paper)}'
+'#mn .mn-back{min-height:44px;padding:0 16px 0 12px;border:1px solid var(--line);border-radius:22px;background:var(--card);color:var(--ink);font:700 15px/1 var(--ui);cursor:pointer}'
+'#mn .mn-bt{font:700 13px/1.2 var(--ui);letter-spacing:.08em;text-transform:uppercase;color:var(--muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}'
+'#mn .mn-h{font:700 34px/1.1 var(--text);margin:10px 0 14px}'
+'#mn .mn-row{display:flex;align-items:center;gap:12px;width:100%;min-height:68px;margin:0 0 10px;padding:12px 16px;border:1px solid var(--line);border-radius:14px;text-align:left;font:inherit;cursor:pointer;-webkit-tap-highlight-color:transparent}'
+'#mn .mn-rt{flex:1;min-width:0}#mn .mn-t{display:block;font:700 13px/1.2 var(--ui);letter-spacing:.07em;text-transform:uppercase}'
+'#mn .mn-p{display:block;margin-top:4px;font:400 16px/1.3 var(--text);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;opacity:.85}'
+'#mn .mn-c{font:400 26px/1 var(--ui);opacity:.6}'
+'html.mob[data-mv=home] .xp-next{display:none}';
document.head.appendChild(css);
const nav=document.createElement('div');nav.id='mn';home.insertBefore(nav,pair);
const look=id=>{const c=$(id),s=getComputedStyle(c);return 'background:'+s.backgroundColor+';color:'+s.color+';border-color:'+s.borderTopColor};
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let lastView='',lastData='';
function parse(){const h=decodeURIComponent(location.hash.replace(/^#/,'')),[k,id]=h.split('/'),c=CATS.find(x=>x.k===k);
 if(!c)return{v:'home'};if(id&&c.ids.includes(id)&&avail(id))return{v:'card',c,id};return{v:'list',c}}
function render(force){
 const st=parse(),ids=st.c?st.c.ids.filter(avail):[];
 const view=st.v+'|'+(st.c?st.c.k:'')+'|'+(st.id||'');
 const data=st.v==='card'?es():CATS.map(c=>c.ids.filter(avail).map(peek).join('~')).join('^')+es();
 const viewChanged=view!==lastView;
 if(!force&&!viewChanged&&data===lastData)return;
 lastView=view;lastData=data;
 root.dataset.mv=st.v;
 pair.querySelectorAll('.m-on').forEach(e=>e.classList.remove('m-on'));
 let h='';
 if(st.v==='home'){
  h='<div class="mn-grid">'+CATS.map(c=>{const a=c.ids.filter(avail);const ps=a.map(peek).filter(Boolean).slice(0,2);
   return '<button type="button" class="mn-tile" data-go="'+c.k+'" style="'+look(c.ids[0])+'"><span class="mn-q">'+esc(L(c))+'</span><span class="mn-pk">'+ps.map(p=>'<span>'+esc(p)+'</span>').join('')+'</span></button>'}).join('')+'</div>';
 }else if(st.v==='list'){
  h='<div class="mn-bar"><button type="button" class="mn-back" data-go="">‹ '+(es()?'Inicio':'Home')+'</button></div><h2 class="mn-h">'+esc(L(st.c))+'</h2>'
   +(ids.length?'':'<p style="font:400 16px/1.4 var(--ui);color:var(--muted)">'+(es()?'Cargando…':'Loading…')+'</p>')+ids.map(id=>'<button type="button" class="mn-row" data-go="'+st.c.k+'/'+id+'" style="'+look(id)+'"><span class="mn-rt"><span class="mn-t">'+esc(title(id))+'</span><span class="mn-p">'+esc(peek(id)||'\u00a0')+'</span></span><span class="mn-c" aria-hidden="true">›</span></button>').join('');
 }else{
  h='<div class="mn-bar"><button type="button" class="mn-back" data-go="'+st.c.k+'">‹ '+esc(L(st.c))+'</button><span class="mn-bt">'+esc(title(st.id))+'</span></div>';
  $(st.id).classList.add('m-on');
 }
 nav.innerHTML=h;
 if(viewChanged||force){scrollTo(0,0);if(st.v==='card')setTimeout(()=>{dispatchEvent(new Event('resize'));dispatchEvent(new Event('mpg:layout'))},60)}
}
nav.addEventListener('click',e=>{const b=e.target.closest('[data-go]');if(!b)return;const g=b.getAttribute('data-go');
 if(g===''){if(location.hash)history.pushState(null,'',location.pathname+location.search);else{}render()}else location.hash=g});
addEventListener('hashchange',()=>render());addEventListener('popstate',()=>render());
render(true);setInterval(()=>render(),4000);
})();
