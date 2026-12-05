// Writes the time under a clock, in that clock's own system.
(()=>{
const id=location.pathname.split('/').pop().replace('.html','');
const pad=(n,w=2,base=10)=>Math.floor(n).toString(base).toUpperCase().padStart(w,'0');
const bin=(n,w)=>pad(n,w,2);
const sinceMidnight=d=>((d.getHours()*60+d.getMinutes())*60+d.getSeconds())*1000+d.getMilliseconds(); // milliseconds
const plural=(n,word)=>n+' '+word+(n===1?'':'s');
// each entry returns [the time as that clock writes it, a short explanation]
const SYSTEMS={
  'classic':d=>[(d.getHours()%12||12)+':'+pad(d.getMinutes())+(d.getHours()<12?' a.m.':' p.m.'),''],
  '24-hour':d=>[pad(d.getHours())+':'+pad(d.getMinutes()),''],
  'french':d=>{const t=Math.floor(sinceMidnight(d)/864),h=Math.floor(t/10000),m=Math.floor(t/100)%100;
    return [h+':'+pad(m),plural(h,'decimal hour')+' and '+plural(m,'decimal minute')+' since midnight']},
  'beat':d=>{const beat=pad(Math.floor(((d.getTime()+36e5)%864e5)/86400),3);
    return ['@'+beat,'.beats since midnight in Biel (UTC+1)']},
  'hex':d=>{const code=pad(Math.floor(sinceMidnight(d)/864e5*65536),4,16);
    return ['.'+code,'Hour '+code[0]+', minute '+code.slice(1,3)+', second '+code[3]+', in base 16']},
  'binary-columns':d=>{const h=d.getHours(),m=d.getMinutes(),s=d.getSeconds(),two=(n,w)=>bin(Math.floor(n/10),w)+' '+bin(n%10,4);
    return [two(h,2)+' : '+two(m,3)+' : '+two(s,3),pad(h)+':'+pad(m)+':'+pad(s)+', each digit in binary']},
  'binary-watch':d=>{const h=d.getHours()%12||12,m=d.getMinutes();
    return [bin(h,4)+' : '+bin(m,6),plural(h,'hour')+', '+plural(m,'minute')]},
  'binary-shapes':d=>{const h=d.getHours(),m=d.getMinutes(),s=d.getSeconds();
    return [bin(h,5)+' : '+bin(m,6)+' : '+bin(s,6),plural(h,'hour')+', '+plural(m,'minute')+', '+plural(s,'second')]}
};
const read=SYSTEMS[id];if(!read)return;
const css=document.createElement('style');
css.textContent='@font-face{font-family:SayLato;font-weight:400;src:url(../fonts/lato-latin-400-normal.woff2)}@font-face{font-family:SayLato;font-weight:700;src:url(../fonts/lato-latin-700-normal.woff2)}'
  +'.say{font-family:SayLato,Lato,system-ui,sans-serif;text-align:center;margin:12px 8px 0}.say b{display:block;font-size:20px;color:#171717;font-variant-numeric:tabular-nums}.say span{display:block;font-size:12px;color:#57554D;margin-top:6px}';
document.head.appendChild(css);
const box=document.createElement('div');box.className='say';
const big=box.appendChild(document.createElement('b')),small=box.appendChild(document.createElement('span'));
document.body.appendChild(box);
const put=(el,text)=>{if(el.textContent!==text)el.textContent=text};
const tick=()=>{const [a,b]=read(new Date());put(big,a);put(small,b);small.hidden=!b};
tick();setInterval(tick,100);
})();
