// Hover (or tap) a day of the week on any calendar: its name in the calendar's own language, then in English.
// Lists are in the order each calendar draws its days.
(()=>{
const cal=location.pathname.split('/').pop().replace(/\.html$/,'');
const EN=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
const from=start=>EN.map((_,i)=>EN[(start+i)%7]);
const pair=(names,english)=>names.map((n,i)=>[n,english[i]]);
const SUN=from(0),MON=from(1),SAT=from(6);
const indian=pair(['रविवार\nRavivār','सोमवार\nSomvār','मंगलवार\nMangalvār','बुधवार\nBudhvār','गुरुवार\nGuruvār','शुक्रवार\nShukravār','शनिवार\nShanivār'],SUN);
const latin=['dies Lunae','dies Martis','dies Mercurii','dies Iovis','dies Veneris','dies Saturni','dies Solis'];
const WEEK={
 amazigh:pair(['ⴰⵙⴰⵎⴰⵙ\nAsamas','ⴰⵢⵏⴰⵙ\nAynas','ⴰⵙⵉⵏⴰⵙ\nAsinas','ⴰⴽⵕⴰⵙ\nAkras','ⴰⴽⵡⴰⵙ\nAkwas','ⴰⵙⵉⵎⵡⴰⵙ\nAsimwas','ⴰⵙⵉⴹⵢⴰⵙ\nAsiḍyas'],SUN),
 armenian:pair(['Կիրակի\nKiraki','Երկուշաբթի\nYerkushabti','Երեքշաբթի\nYerekshabti','Չորեքշաբթի\nChorekshabti','Հինգշաբթի\nHingshabti','Ուրբաթ\nUrbat','Շաբաթ\nShabat'],SUN),
 bahai:pair(['جلال\nJalál','جمال\nJamál','كمال\nKamál','فضال\nFiḍál','عدال\nʿIdál','استجلال\nIstijlál','استقلال\nIstiqlál'],SAT),
 bengali:pair(['রবিবার\nRobibar','সোমবার\nSombar','মঙ্গলবার\nMongolbar','বুধবার\nBudhbar','বৃহস্পতিবার\nBrihospotibar','শুক্রবার\nShukrobar','শনিবার\nShonibar'],SUN),
 burmese:pair(['တနင်္ဂနွေ\nTaninganwe','တနင်္လာ\nTaninla','အင်္ဂါ\nInga','ဗုဒ္ဓဟူး\nBoddahu','ရာဟု\nYahu','ကြာသပတေး\nKyathabade','သောကြာ\nThaukkya','စနေ\nSanei'],
  ['Sunday (Garuda)','Monday (Tiger)','Tuesday (Lion)','Wednesday morning (Tusked elephant)','Wednesday afternoon (Tuskless elephant)','Thursday (Rat)','Friday (Guinea pig)','Saturday (Naga)']),
 byzantine:pair(['Κυριακή\nKyriakē','Δευτέρα\nDeutera','Τρίτη\nTritē','Τετάρτη\nTetartē','Πέμπτη\nPemptē','Παρασκευή\nParaskeuē','Σάββατο\nSabbato'],SUN),
 chinese:pair(['星期一\nxīngqīyī','星期二\nxīngqī’èr','星期三\nxīngqīsān','星期四\nxīngqīsì','星期五\nxīngqīwǔ','星期六\nxīngqīliù','星期日\nxīngqīrì'],MON),
 coptic:pair(['Ϯⲕⲩⲣⲓⲁⲕⲏ\nTikyriakē','Ⲡⲓⲥⲛⲁⲩ\nPisnau','Ⲡⲓϣⲟⲙⲧ\nPishomt','Ⲡⲓϥⲧⲟⲟⲩ\nPiftoou','Ⲡⲓⲧⲓⲟⲩ\nPitiou','Ⲡⲓⲥⲟⲟⲩ\nPisoou','Ⲡⲓⲥⲁⲃⲃⲁⲧⲟⲛ\nPisabbaton'],SUN),
 darian:pair(['Sol Solis','Sol Lunae','Sol Martis','Sol Mercurii','Sol Jovis','Sol Veneris','Sol Saturni'],SUN),
 discordian:pair(['Sweetmorn','Boomtime','Pungenday','Prickle-Prickle','Setting Orange'],[1,2,3,4,5].map(n=>'Day '+n+' of the five-day week')),
 ethiopian:pair(['እሑድ\nEhud','ሰኞ\nSegno','ማክሰኞ\nMaksegno','ረቡዕ\nRob','ሐሙስ\nHamus','ዓርብ\nArb','ቅዳሜ\nKidame'],SUN),
 'french-republican':pair(['Primidi','Duodi','Tridi','Quartidi','Quintidi','Sextidi','Septidi','Octidi','Nonidi','Décadi'],
  ['First','Second','Third','Fourth','Fifth','Sixth','Seventh','Eighth','Ninth','Tenth'].map(n=>n+' day of the ten-day week')),
 gregorian:pair(latin,MON),julian:pair(latin,MON),
 hebrew:pair(['יום ראשון\nYom Rishon','יום שני\nYom Sheni','יום שלישי\nYom Shlishi','יום רביעי\nYom Revi’i','יום חמישי\nYom Chamishi','יום שישי\nYom Shishi','שבת\nShabbat'],SUN),
 hindu:indian,saka:indian,
 'international-fixed':pair(SUN,SUN),
 islamic:pair(['الأحد\nal-Aḥad','الإثنين\nal-Ithnayn','الثلاثاء\nath-Thulāthāʾ','الأربعاء\nal-Arbiʿāʾ','الخميس\nal-Khamīs','الجمعة\nal-Jumʿa','السبت\nas-Sabt'],SUN),
 japanese:pair(['日曜日\nNichiyōbi','月曜日\nGetsuyōbi','火曜日\nKayōbi','水曜日\nSuiyōbi','木曜日\nMokuyōbi','金曜日\nKin’yōbi','土曜日\nDoyōbi'],SUN),
 javanese:pair(['ꦲꦲꦢ꧀\nAhad','ꦱꦼꦤꦺꦤ꧀\nSenen','ꦱꦼꦭꦱ\nSelasa','ꦉꦧꦺꦴ\nRebo','ꦏꦼꦩꦶꦱ꧀\nKemis','ꦗꦸꦩꦸꦮꦃ\nJemuwah','ꦱꦼꦠꦸ\nSetu'],SUN),
 'old-icelandic':pair(['laugardagur','sunnudagur','mánudagur','þriðjudagur','miðvikudagur','fimmtudagur','föstudagur'],SAT),
 persian:pair(['شنبه\nShanbe','یکشنبه\nYekshanbe','دوشنبه\nDoshanbe','سه‌شنبه\nSeshanbe','چهارشنبه\nChaharshanbe','پنجشنبه\nPanjshanbe','جمعه\nJomʿe'],SAT),
 thai:pair(['วันอาทิตย์\nWan Athit','วันจันทร์\nWan Chan','วันอังคาร\nWan Angkhan','วันพุธ\nWan Phut','วันพฤหัสบดี\nWan Phruehat','วันศุกร์\nWan Suk','วันเสาร์\nWan Sao'],SUN),
 tibetan:pair(['གཟའ་ཉི་མ\nNyima','གཟའ་ཟླ་བ\nDawa','གཟའ་མིག་དམར\nMikmar','གཟའ་ལྷག་པ\nLhakpa','གཟའ་ཕུར་བུ\nPhurbu','གཟའ་པ་སངས\nPasang','གཟའ་སྤེན་པ\nPenpa'],SUN)
};
/* second rows: Java's five-day market week and the Soviet five- and six-day weeks */
const PASARAN=pair(['ꦊꦒꦶ\nLegi','ꦥꦲꦶꦁ\nPahing','ꦥꦺꦴꦤ꧀\nPon','ꦮꦒꦺ\nWage','ꦏ꧀ꦭꦶꦮꦺꦴꦤ꧀\nKliwon'],[1,2,3,4,5].map(n=>'Day '+n+' of the five-day market week'));
const SOVIET5=pair(['Жёлтый день','Розовый день','Красный день','Фиолетовый день','Зелёный день'],['Yellow day','Pink day','Red day','Purple day','Green day']);
const SOVIET6=pair(['Первый','Второй','Третий','Четвёртый','Пятый','Шестой'].map(n=>n+' день шестидневки'),['First','Second','Third','Fourth','Fifth','Sixth'].map(n=>n+' day of the six-day week'));
/* calendars that draw the week as a ring on the dial: [first segment, names] */
const RING={
 akan:[6,pair(['Dwoada','Benada','Wukuada','Yawoada','Fiada','Memeneda','Kwasiada'],MON)],
 pawukon:[14,pair(['Redite','Soma','Anggara','Buda','Wraspati','Sukra','Saniscara'],SUN)]
};
const set=(el,x)=>{if(!x)return;const v=x[0]===x[1]?x[0]:x[0]+'\n'+x[1],label=v.replace(/\n/g,', ');
  if(el.dataset.wd!==v)el.dataset.wd=v;
  if(el.getAttribute('aria-label')!==label){el.setAttribute('aria-label',label);el.dataset.tip=label}};
const tag=()=>{
  document.querySelectorAll('.week').forEach(w=>{
    const list=cal==='soviet'?(w.classList.contains('red')?SOVIET6:SOVIET5):w.classList.contains('pasaran')?PASARAN:WEEK[cal];
    if(list)[...w.children].forEach((el,i)=>set(el,list[i]));
  });
  const r=RING[cal];
  if(r)document.querySelectorAll('svg.dial').forEach(s=>{const p=[...s.children].filter(x=>x.tagName==='path');if(p.length>=r[0]+7)r[1].forEach((x,i)=>set(p[r[0]+i],x))});
};
const st=document.createElement('style');
st.textContent='[data-wd]{cursor:help;-webkit-tap-highlight-color:transparent}#wd-tip{width:max-content;position:fixed;left:0;top:0;z-index:100;pointer-events:none;background:#171717;color:#fff;font:400 12px/1.45 Lato,system-ui,sans-serif;padding:7px 10px;border-radius:8px;text-align:center;white-space:pre-line;max-width:min(260px,calc(100vw - 8px));box-sizing:border-box;opacity:0;transition:opacity .12s;box-shadow:0 2px 8px rgba(0,0,0,.25)}#wd-tip b{font-size:15px;font-weight:700}';
document.head.appendChild(st);
const tip=document.createElement('div');tip.id='wd-tip';tip.setAttribute('role','tooltip');document.body.appendChild(tip);
let timer=0;
const find=n=>n&&n.closest?n.closest('[data-wd]'):null;
const hide=()=>{tip.style.opacity=0;clearTimeout(timer)};
/* The big first line is a real element: ::first-line is left out when the box measures its width. */
const show=el=>{const[name,...rest]=el.dataset.wd.split('\n'),big=document.createElement('b');big.textContent=name;
  tip.replaceChildren(big,rest.map(t=>'\n'+t).join(''));tip.style.opacity=1;
  /* sits above the day itself, so it never covers it; below if there is no room */
  const r=el.getBoundingClientRect(),w=tip.offsetWidth,h=tip.offsetHeight,x=Math.max(4,Math.min(r.left+r.width/2-w/2,innerWidth-w-4));let y=r.top-h-6;if(y<4)y=r.bottom+6;
  tip.style.left=x+'px';tip.style.top=y+'px'};
document.addEventListener('pointermove',e=>{if(e.pointerType!=='mouse')return;const el=find(e.target);el?show(el):hide()});
document.addEventListener('pointerdown',e=>{if(e.pointerType==='mouse')return;const el=find(e.target);if(el){show(el);clearTimeout(timer);timer=setTimeout(hide,3500)}else hide()});
document.documentElement.addEventListener('mouseleave',hide);addEventListener('blur',hide);addEventListener('scroll',hide,true);
/* the home page lays a link over the whole calendar, so it passes the pointer's position in here */
window.wdAt=(x,y,touch)=>{const el=find(document.elementFromPoint(x,y));if(!el){hide();return false}
  show(el);if(touch){clearTimeout(timer);timer=setTimeout(hide,3500)}return true};
tag();new MutationObserver(tag).observe(document.body,{childList:true,subtree:true});
})();
