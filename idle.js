// For the calendars and clocks shown inside a card on the home page. They stop redrawing while the card is off screen
// or the tab is hidden, and redraw the moment they come back, so what you scroll to is always current.
(()=>{
const inCard=parent!==window,wakers=[];
let vis=true;
const on=()=>!inCard||(vis&&!document.hidden);
const wake=()=>{if(on())wakers.forEach(f=>f())};
if(inCard){
  addEventListener('DOMContentLoaded',()=>{if('IntersectionObserver' in window)new IntersectionObserver(e=>{const v=e[e.length-1].isIntersecting;if(v!==vis){vis=v;wake()}}).observe(document.body)});
  document.addEventListener('visibilitychange',wake);
}
// Frame loop. On a full page it is an ordinary animation loop. In a card, a clock that is simply keeping time redraws once a second.
window.idleLoop=(fn,live)=>{
  let raf=0,timer=0;
  const next=()=>{if(!on())return;if(inCard&&live&&live())timer=setTimeout(run,1005);else raf=requestAnimationFrame(run)};
  const run=()=>{raf=timer=0;if(!on())return;fn(performance.now());next()};
  wakers.push(()=>{cancelAnimationFrame(raf);clearTimeout(timer);run()});
  next();
};
window.idleEvery=(fn,ms)=>{wakers.push(fn);return setInterval(()=>{if(on())fn()},ms)};
// Building a date formatter is slow, so each one is made once and reused.
const made=new Map();
window.DTF=(locale,opts)=>{const k=JSON.stringify([locale,opts]);let f=made.get(k);if(!f)made.set(k,f=new Intl.DateTimeFormat(locale,opts));return f};
})();
