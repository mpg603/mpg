// Caveman (CVMN): vowels go, and every consonant left becomes its own grunt. Loaded by every page; does nothing unless CVMN is chosen.
(()=>{
const S={b:'gack',c:'erk',d:'urng',f:'yerk',g:'booga',h:'hurng',j:'jerga',k:'kaka',l:'lug',m:'mog',n:'ooga',p:'puk',q:'kwok',r:'grah',s:'bunga',t:'unga',v:'vrum',w:'wugga',x:'zug',y:'yub',z:'zonk'};
const GRUNTS=new Set(Object.values(S)),ODD={'ß':'ss','ł':'l','đ':'d','ð':'d','þ':'t','ø':'o','æ':'ae','œ':'oe','ı':'i'};
const UNITS=/^(km|mm|cm|m|h|mph|kph|kg|ft)$/;
const grunts=(word,i,all)=>{
  if(GRUNTS.has(word.toLowerCase()))return word;                      // already caveman: doing it twice changes nothing
  if(/\d/.test((all[i-1]||'')+(all[i+word.length]||'')))return word;  // 3rd, 8.3B, a hex time
  if(word.length>1&&/^[IVXLCDM]+$/.test(word))return word;            // Roman numerals
  if(all[i-1]==='°'||(UNITS.test(word)&&/(\d\s*|\/)$/.test(all.slice(Math.max(0,i-3),i))))return word;  // °C, 78 km/h
  const plain=word.normalize('NFD').replace(/[\p{M}'’]/gu,'').toLowerCase().replace(/[ßłđðþøæœı]/g,c=>ODD[c]);
  if(!/^[a-z]+$/.test(plain))return word;                             // other alphabets stay as they are
  const out=[...plain].map(c=>S[c]).filter(Boolean).join(' ');        // vowels have no grunt, so they drop out
  return out&&/^\p{Lu}/u.test(word)?out[0].toUpperCase()+out.slice(1):out;
};
/* a word that was all vowels vanishes, and takes the space after it along */
const cave=text=>String(text).replace(/(\p{L}[\p{L}\p{M}'’]*)( ?)/gu,(m,word,gap,i,all)=>{const g=grunts(word,i,all);return g?g+gap:''});
/* the English behind a piece of the page, for code that reads the page back */
const raw=e=>{if(!e)return '';if(e.nodeType===3)return e.data===e.__out?e.__in:e.data;let s='';e.childNodes.forEach(n=>{if(n.nodeType===1||n.nodeType===3)s+=raw(n)});return s};
let on=false;try{on=localStorage.getItem('mpg-lang')==='cv'}catch(e){}
window.mpgCave=cave;window.mpgRaw=raw;window.mpgCaveOn=on;
if(!on)return;
const root=document.documentElement;root.dataset.cv='1';
/* grunts run long, so let headings and labels wrap instead of running off their cards */
const CSS=`html[data-cv] :is(h1,h2,h3,.chead,.cap,.sw-t,.wx-value,.rd-lab,.wr-go,.wv-av,.tg,.kt,#sr-place a,#cal0 span){white-space:normal!important;overflow-wrap:anywhere;min-width:0;max-width:100%}
html[data-cv] .wx-value{font-size:22px!important;line-height:1.15!important}
html[data-cv] :is(.wx-value span,.sr-spot,#sr-place){white-space:normal!important;overflow:visible!important;overflow-wrap:anywhere}`;
const SKIP='script,style,textarea,[translate="no"],.mark,#mark,#ipa-sym';
function watch(doc){
  if(!doc||!doc.body||doc.body.__cv)return;doc.body.__cv=1;
  doc.documentElement.dataset.cv='1';const st=doc.createElement('style');st.textContent=CSS;doc.head.appendChild(st);
  const skip=SKIP+(doc.documentElement.dataset.caveSkip?','+doc.documentElement.dataset.caveSkip:'');
  const text=n=>{const p=n.parentElement;if(!p||n.data===n.__out||n.data.trim().length<2||p.closest(skip))return;
    const was=n.data,now=cave(was);if(now!==was){n.__in=was;n.__out=now;n.data=now}};
  const walk=r=>{if(r.nodeType===3)return text(r);if(r.nodeType!==1)return;const w=doc.createTreeWalker(r,4);let n;while(n=w.nextNode())text(n)};
  walk(doc.body);
  new doc.defaultView.MutationObserver(ms=>{for(const m of ms)if(m.type==='characterData')text(m.target);else m.addedNodes.forEach(walk)}).observe(doc.body,{subtree:true,childList:true,characterData:true});
}
/* ios.html leaves its little pictures-of-pages alone; the page inside it loads this file itself */
const frames=!('caveSkip' in root.dataset);
if(frames)document.addEventListener('load',e=>{if(e.target.tagName==='IFRAME')try{watch(e.target.contentDocument)}catch(x){}},true);
const go=()=>{watch(document);if(frames)document.querySelectorAll('iframe').forEach(f=>{try{watch(f.contentDocument)}catch(x){}})};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',go);else go();
})();
