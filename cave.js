// Caveman (CVMN): vowels go, every consonant left becomes its own grunt, and numbers become tally scratches. Loaded by every page; does nothing unless CVMN is chosen.
(()=>{
const S={b:'gack',c:'erk',d:'urng',f:'yerk',g:'booga',h:'hurng',j:'jerga',k:'kaka',l:'lug',m:'mogga',n:'ooga',p:'puk',q:'kwok',r:'grah',s:'bunga',t:'unga',v:'vrum',w:'wugga',x:'zug',y:'yub',z:'zonk'};
const GRUNTS=new Set(Object.values(S)),ODD={'ß':'ss','ł':'l','đ':'d','ð':'d','þ':'t','ø':'o','æ':'ae','œ':'oe','ı':'i'};
const UNITS=/^(km|mm|cm|m|h|mph|kph|kg|ft)$/;
/* up to 60 is counted out in fives; anything bigger is scratched one digit at a time, or the page would fill with marks */
const scratch=n=>n?'\u{1D378}'.repeat(n/5|0)+'\u{1D377}'.repeat(n%5):'\u25CB';
const BINARY=/^(?=.*[01]{4})(?=.*[ :])[01 :]+$/;   // the binary clock keeps its ones and noughts
const tally=text=>BINARY.test(text.trim())?text:/^\s*0\d\s*$/.test(text)?text.replace(/\d+/,d=>scratch(+d)):text.replace(/\d{1,3}(?:,\d{3})+|\d+/g,run=>
  run.length<=2&&!(run.length===2&&run[0]==='0')&&+run<=60?scratch(+run):run.split(',').map(g=>[...g].map(d=>scratch(+d)).join('\u2009')).join(',')).replace(/:(?=[\u25CB\u{1D377}\u{1D378}])/gu,':\u200B');   // a long time of day may break after a colon
const AFTER=/[\d\u25CB\u{1D377}\u{1D378}]$/u,BEFORE=/^[\d\u25CB\u{1D377}\u{1D378}]/u,NUMBERED=/([\d\u25CB\u{1D377}\u{1D378}]\s*|\/)$/u,MARKS=/[\u{1D377}\u{1D378}]/u;
const grunts=(word,i,all)=>{
  if(GRUNTS.has(word.toLowerCase()))return word;                      // already caveman: doing it twice changes nothing
  if(AFTER.test(all.slice(Math.max(0,i-2),i))||BEFORE.test(all.slice(i+word.length,i+word.length+2)))return word;  // 3rd, 8.3B, a hex time
  if(word.length>1&&/^[IVXLCDM]+$/.test(word))return word;            // Roman numerals
  if(word==='in'&&NUMBERED.test(all.slice(Math.max(0,i-4),i))&&!/^\s*\p{L}/u.test(all.slice(i+2)))return word;  // 3.86 in
  if(all[i-1]==='°'||(UNITS.test(word)&&NUMBERED.test(all.slice(Math.max(0,i-4),i))))return word;  // °C, 78 km/h
  const plain=word.normalize('NFD').replace(/[\p{M}'’]/gu,'').toLowerCase().replace(/[ßłđðþøæœı]/g,c=>ODD[c]);
  if(!/^[a-z]+$/.test(plain))return word;                             // other alphabets stay as they are
  const out=[...plain].map(c=>S[c]).filter(Boolean).join(' ');        // vowels have no grunt, so they drop out
  return out&&/^\p{Lu}/u.test(word)?out[0].toUpperCase()+out.slice(1):out;
};
/* a word that was all vowels vanishes, and takes the space after it along */
const cave=text=>tally(String(text).replace(/(\p{L}[\p{L}\p{M}'’]*)( ?)/gu,(m,word,gap,i,all)=>{const g=grunts(word,i,all);return g?g+gap:''}));
/* the English behind a piece of the page, for code that reads the page back */
const raw=e=>{if(!e)return '';if(e.nodeType===3)return e.data===e.__out?e.__in:e.data;let s='';e.childNodes.forEach(n=>{if(n.nodeType===1||n.nodeType===3)s+=raw(n)});return s};
let on=false;try{on=localStorage.getItem('mpg-lang')==='cv'}catch(e){}
window.mpgCave=cave;window.mpgRaw=raw;window.mpgCaveOn=on;
if(!on)return;
const root=document.documentElement;root.dataset.cv='1';
/* most devices have no shape for the tally characters, so here is one */
const FONT='data:font/ttf;base64,AAEAAAAKAIAAAwAgT1MvMsTfRYIAAAEoAAAAYGNtYXAAHqeiAAABlAAAAFBnbHlm6BK7MAAAAewAAABmaGVhZDBfK0QAAACsAAAANmhoZWEFtgJ/AAAA5AAAACRobXR4BbYAVQAAAYgAAAAMbG9jYQANADMAAAHkAAAACG1heHAACQAWAAABCAAAACBuYW1lsdrN7QAAAlQAAABjcG9zdAAZABgAAAK4AAAAKAABAAAAAQAAb81R0F8PPPUAAwPoAAAAAOdZ88oAAAAA51nzygAK//YCigLaAAAAAwACAAAAAAAAAAEAAAMg/zgAAAL4AAoASwKKAAEAAAAAAAAAAAAAAAAAAAADAAEAAAADABQABQAAAAAAAgAAAAAAAAAAAAAAAAAAAAAAAwHnAZAABQAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAgAAAAAAAAAAAIAAPz8/PwAA/////wMg/zgAAAMgAMgAAAAAAAAAAAAAAAAAAAAgAAAB9AAAAMoASwL4AAoAAAADAAAAAwAAABwAAwABAAAAHAADAAoAAAA0AAQAGAAAAAIAAgAAAAD//wAA//8AAQAAAAwAAAAAABwAAAAAAAAAAQAB03cAAdN4AAAAAQAAAAAADQAzAAEAS//2AH8C2gADAAAXETMRSzQKAuT9HAAABQAK//YCigLaAAMABwALAA8AEwAAFxEzETMRMxEzETMRMxEzESU1ARVGNGc0ZzRnNP2/AoAKAuT9HALk/RwC5P0cAuT9HIw+AY4+AAAAAAAEADYAAQAAAAAAAQAIAAAAAQAAAAAAAgAHAAgAAwABBAkAAQAQAA8AAwABBAkAAgAOAB9tcGd0YWxseVJlZ3VsYXIAbQBwAGcAdABhAGwAbAB5AFIAZQBnAHUAbABhAHIAAAIAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAwAAABQAGA==';
/* grunts run long, so let headings and labels wrap instead of running off their cards */
const CSS=`@font-face{font-family:mpgtally;src:url(${FONT}) format('truetype');unicode-range:U+1D377-1D378}
html[data-cv] .ic text{font-family:mpgtally,Lato,system-ui,sans-serif}
html[data-cv] :is(h1,h2,h3,.chead,.cap,.sw-t,.wx-value,.rd-lab,.wr-go,.wv-av,.tg,.kt,#sr-place a,#cal0 span){white-space:normal!important;overflow-wrap:anywhere;min-width:0;max-width:100%}
html[data-cv] .wx-value{font-size:22px!important;line-height:1.15!important}
html[data-cv] :is(.wx-value span,.sr-spot,#sr-place){white-space:normal!important;overflow:visible!important;overflow-wrap:anywhere}
html[data-cv] :is(.nc-h,.sw-t,.yt-h,.fs-h,.wx h2,.chead){font-size:12px!important;letter-spacing:.03em!important;line-height:1.3!important}
html[data-cv] .week span{font-size:7px!important;white-space:nowrap!important;overflow-wrap:normal!important}
html[data-cv] .hu-n{font-size:13px!important;overflow-wrap:anywhere}
html[data-cv] .rd-time{font-size:10px!important}
html[data-cv] .nc-h{box-sizing:border-box;padding-inline:22px!important;margin-inline:0!important}   /* clear of the ? button */
[style*="mpgtally"]{white-space:normal!important;overflow-wrap:anywhere}
html[data-cv] :is(#say p,#say p *){white-space:normal!important;overflow-wrap:anywhere}
html[data-cv] .yt-h{display:flex!important;align-items:center;justify-content:center;gap:8px}
html[data-cv] .yt-mark{flex:none;margin:0!important}
html[data-cv] .fs-m{flex-wrap:wrap;white-space:normal!important;row-gap:6px}
html[data-cv] .sw-st{font-size:14px!important;line-height:1.2!important}
html[data-cv] .sr-pill{font-size:9px!important;letter-spacing:.02em!important;max-width:calc(100% - 18px);line-height:1.2!important}
html[data-cv] .sr-frame a{font-size:10px!important;letter-spacing:.02em!important;line-height:1.25!important;max-width:92%}
html[data-cv] .ipa-btns{flex-wrap:wrap;gap:8px 14px}
html[data-cv] .ipa-btns :is(button,a){font-size:11px!important;white-space:normal!important}`;
/* words drawn inside the Wikipedia ring cannot wrap, so cut them to the width of the hole */
const HOLE={'wk-c1':96,'wk-c2':108,'wk-c3':96};
const fit=n=>{const p=n.parentElement,box=p.closest('#wk-c1,#wk-c2,#wk-c3');if(!box||!p.getComputedTextLength)return;
  let t=n.data;while(t.length>4&&p.getComputedTextLength()>HOLE[box.id]){t=t.slice(0,-1);n.data=t.trimEnd()+'…'}n.__out=n.data};
const SKIP='script,style,textarea,[translate="no"],.mark,#mark,#ipa-sym,.sw-bul';   // a train's number is its name
function watch(doc){
  if(!doc||!doc.body||doc.body.__cv)return;doc.body.__cv=1;
  doc.documentElement.dataset.cv='1';const st=doc.createElement('style');st.textContent=CSS;doc.head.appendChild(st);
  const skip=SKIP+(doc.documentElement.dataset.caveSkip?','+doc.documentElement.dataset.caveSkip:'');
  const text=n=>{const p=n.parentElement;if(!p||n.data===n.__out||(n.data.trim().length<2&&!/\d/.test(n.data))||p.closest(skip))return;
    const was=n.data,now=cave(was);if(now!==was){n.__in=was;n.__out=now;n.data=now;
      if(MARKS.test(now)&&!p.style.fontFamily.includes('mpgtally'))p.style.fontFamily='mpgtally,'+doc.defaultView.getComputedStyle(p).fontFamily;
      fit(n)}};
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
