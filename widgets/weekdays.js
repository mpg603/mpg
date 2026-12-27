// Hover (or tap) a day of the week on any calendar: its name in the calendar's own language, then in English.
// Lists are in the order each calendar draws its days.
(()=>{
const cal=location.pathname.split('/').pop().replace(/\.html$/,'');
const EN=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
const from=start=>EN.map((_,i)=>EN[(start+i)%7]);
const pair=(names,english)=>names.map((n,i)=>[n,english[i]]);
const SUN=from(0),MON=from(1),SAT=from(6);
const indian=pair(['रविवार · Ravivār','सोमवार · Somvār','मंगलवार · Mangalvār','बुधवार · Budhvār','गुरुवार · Guruvār','शुक्रवार · Shukravār','शनिवार · Shanivār'],SUN);
const latin=['dies Lunae','dies Martis','dies Mercurii','dies Iovis','dies Veneris','dies Saturni','dies Solis'];
const WEEK={
 amazigh:pair(['ⴰⵙⴰⵎⴰⵙ · Asamas','ⴰⵢⵏⴰⵙ · Aynas','ⴰⵙⵉⵏⴰⵙ · Asinas','ⴰⴽⵕⴰⵙ · Akras','ⴰⴽⵡⴰⵙ · Akwas','ⴰⵙⵉⵎⵡⴰⵙ · Asimwas','ⴰⵙⵉⴹⵢⴰⵙ · Asiḍyas'],SUN),
 armenian:pair(['Կիրակի · Kiraki','Երկուշաբթի · Yerkushabti','Երեքշաբթի · Yerekshabti','Չորեքշաբթի · Chorekshabti','Հինգշաբթի · Hingshabti','Ուրբաթ · Urbat','Շաբաթ · Shabat'],SUN),
 bahai:pair(['جلال · Jalál','جمال · Jamál','كمال · Kamál','فضال · Fiḍál','عدال · ʿIdál','استجلال · Istijlál','استقلال · Istiqlál'],SAT),
 bengali:pair(['রবিবার · Robibar','সোমবার · Sombar','মঙ্গলবার · Mongolbar','বুধবার · Budhbar','বৃহস্পতিবার · Brihospotibar','শুক্রবার · Shukrobar','শনিবার · Shonibar'],SUN),
 burmese:pair(['တနင်္ဂနွေ · Taninganwe','တနင်္လာ · Taninla','အင်္ဂါ · Inga','ဗုဒ္ဓဟူး · Boddahu','ရာဟု · Yahu','ကြာသပတေး · Kyathabade','သောကြာ · Thaukkya','စနေ · Sanei'],
  ['Sunday (Garuda)','Monday (Tiger)','Tuesday (Lion)','Wednesday morning (Tusked elephant)','Wednesday afternoon (Tuskless elephant)','Thursday (Rat)','Friday (Guinea pig)','Saturday (Naga)']),
 byzantine:pair(['Κυριακή · Kyriakē','Δευτέρα · Deutera','Τρίτη · Tritē','Τετάρτη · Tetartē','Πέμπτη · Pemptē','Παρασκευή · Paraskeuē','Σάββατο · Sabbato'],SUN),
 chinese:pair(['星期一 · xīngqīyī','星期二 · xīngqī’èr','星期三 · xīngqīsān','星期四 · xīngqīsì','星期五 · xīngqīwǔ','星期六 · xīngqīliù','星期日 · xīngqīrì'],MON),
 coptic:pair(['Ϯⲕⲩⲣⲓⲁⲕⲏ · Tikyriakē','Ⲡⲓⲥⲛⲁⲩ · Pisnau','Ⲡⲓϣⲟⲙⲧ · Pishomt','Ⲡⲓϥⲧⲟⲟⲩ · Piftoou','Ⲡⲓⲧⲓⲟⲩ · Pitiou','Ⲡⲓⲥⲟⲟⲩ · Pisoou','Ⲡⲓⲥⲁⲃⲃⲁⲧⲟⲛ · Pisabbaton'],SUN),
 darian:pair(['Sol Solis','Sol Lunae','Sol Martis','Sol Mercurii','Sol Jovis','Sol Veneris','Sol Saturni'],SUN),
 discordian:pair(['Sweetmorn','Boomtime','Pungenday','Prickle-Prickle','Setting Orange'],[1,2,3,4,5].map(n=>'Day '+n+' of the five-day week')),
 ethiopian:pair(['እሑድ · Ehud','ሰኞ · Segno','ማክሰኞ · Maksegno','ረቡዕ · Rob','ሐሙስ · Hamus','ዓርብ · Arb','ቅዳሜ · Kidame'],SUN),
 'french-republican':pair(['Primidi','Duodi','Tridi','Quartidi','Quintidi','Sextidi','Septidi','Octidi','Nonidi','Décadi'],
  ['First','Second','Third','Fourth','Fifth','Sixth','Seventh','Eighth','Ninth','Tenth'].map(n=>n+' day of the ten-day week')),
 gregorian:pair(latin,MON),julian:pair(latin,MON),
 hebrew:pair(['יום ראשון · Yom Rishon','יום שני · Yom Sheni','יום שלישי · Yom Shlishi','יום רביעי · Yom Revi’i','יום חמישי · Yom Chamishi','יום שישי · Yom Shishi','שבת · Shabbat'],SUN),
 hindu:indian,saka:indian,
 'international-fixed':pair(SUN,SUN),
 islamic:pair(['الأحد · al-Aḥad','الإثنين · al-Ithnayn','الثلاثاء · ath-Thulāthāʾ','الأربعاء · al-Arbiʿāʾ','الخميس · al-Khamīs','الجمعة · al-Jumʿa','السبت · as-Sabt'],SUN),
 japanese:pair(['日曜日 · Nichiyōbi','月曜日 · Getsuyōbi','火曜日 · Kayōbi','水曜日 · Suiyōbi','木曜日 · Mokuyōbi','金曜日 · Kin’yōbi','土曜日 · Doyōbi'],SUN),
 javanese:pair(['ꦲꦲꦢ꧀ · Ahad','ꦱꦼꦤꦺꦤ꧀ · Senen','ꦱꦼꦭꦱ · Selasa','ꦉꦧꦺꦴ · Rebo','ꦏꦼꦩꦶꦱ꧀ · Kemis','ꦗꦸꦩꦸꦮꦃ · Jemuwah','ꦱꦼꦠꦸ · Setu'],SUN),
 'old-icelandic':pair(['laugardagur','sunnudagur','mánudagur','þriðjudagur','miðvikudagur','fimmtudagur','föstudagur'],SAT),
 persian:pair(['شنبه · Shanbe','یکشنبه · Yekshanbe','دوشنبه · Doshanbe','سه‌شنبه · Seshanbe','چهارشنبه · Chaharshanbe','پنجشنبه · Panjshanbe','جمعه · Jomʿe'],SAT),
 thai:pair(['วันอาทิตย์ · Wan Athit','วันจันทร์ · Wan Chan','วันอังคาร · Wan Angkhan','วันพุธ · Wan Phut','วันพฤหัสบดี · Wan Phruehat','วันศุกร์ · Wan Suk','วันเสาร์ · Wan Sao'],SUN),
 tibetan:pair(['གཟའ་ཉི་མ · Nyima','གཟའ་ཟླ་བ · Dawa','གཟའ་མིག་དམར · Mikmar','གཟའ་ལྷག་པ · Lhakpa','གཟའ་ཕུར་བུ · Phurbu','གཟའ་པ་སངས · Pasang','གཟའ་སྤེན་པ · Penpa'],SUN)
};
/* second rows: Java's five-day market week and the Soviet five- and six-day weeks */
const PASARAN=pair(['ꦊꦒꦶ · Legi','ꦥꦲꦶꦁ · Pahing','ꦥꦺꦴꦤ꧀ · Pon','ꦮꦒꦺ · Wage','ꦏ꧀ꦭꦶꦮꦺꦴꦤ꧀ · Kliwon'],[1,2,3,4,5].map(n=>'Day '+n+' of the five-day market week'));
const SOVIET5=pair(['Жёлтый день','Розовый день','Красный день','Фиолетовый день','Зелёный день'],['Yellow day','Pink day','Red day','Purple day','Green day']);
const SOVIET6=pair(['Первый','Второй','Третий','Четвёртый','Пятый','Шестой'].map(n=>n+' день шестидневки'),['First','Second','Third','Fourth','Fifth','Sixth'].map(n=>n+' day of the six-day week'));
/* calendars that draw the week as a ring on the dial: [first segment, names] */
const RING={
 akan:[6,pair(['Dwoada','Benada','Wukuada','Yawoada','Fiada','Memeneda','Kwasiada'],MON)],
 pawukon:[14,pair(['Redite','Soma','Anggara','Buda','Wraspati','Sukra','Saniscara'],SUN)]
};
const set=(el,x)=>{if(!x)return;const v=x[0]===x[1]?x[0]:x[0]+'\n'+x[1],label=v.replace('\n',', ');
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
st.textContent='[data-wd]{cursor:help;-webkit-tap-highlight-color:transparent}#wd-tip{position:fixed;left:0;top:0;z-index:100;pointer-events:none;background:#171717;color:#fff;font:400 12px/1.45 Lato,system-ui,sans-serif;padding:7px 10px;border-radius:8px;text-align:center;white-space:pre-line;max-width:min(260px,calc(100vw - 8px));box-sizing:border-box;opacity:0;transition:opacity .12s;box-shadow:0 2px 8px rgba(0,0,0,.25)}#wd-tip::first-line{font-size:15px;font-weight:700}';
document.head.appendChild(st);
const tip=document.createElement('div');tip.id='wd-tip';tip.setAttribute('role','tooltip');document.body.appendChild(tip);
let timer=0;
const find=n=>n&&n.closest?n.closest('[data-wd]'):null;
const hide=()=>{tip.style.opacity=0;clearTimeout(timer)};
const show=(el,e)=>{tip.textContent=el.dataset.wd;tip.style.opacity=1;
  const w=tip.offsetWidth,h=tip.offsetHeight,x=Math.max(4,Math.min(e.clientX-w/2,innerWidth-w-4));let y=e.clientY-h-14;if(y<4)y=e.clientY+18;
  tip.style.left=x+'px';tip.style.top=y+'px'};
document.addEventListener('pointermove',e=>{if(e.pointerType!=='mouse')return;const el=find(e.target);el?show(el,e):hide()});
document.addEventListener('pointerdown',e=>{if(e.pointerType==='mouse')return;const el=find(e.target);if(el){show(el,e);clearTimeout(timer);timer=setTimeout(hide,3500)}else hide()});
document.documentElement.addEventListener('mouseleave',hide);addEventListener('blur',hide);addEventListener('scroll',hide,true);
/* the home page lays a link over the whole calendar, so it passes the pointer's position in here */
window.wdAt=(x,y,touch)=>{const el=find(document.elementFromPoint(x,y));if(!el){hide();return false}
  show(el,{clientX:x,clientY:y});if(touch){clearTimeout(timer);timer=setTimeout(hide,3500)}return true};
tag();new MutationObserver(tag).observe(document.body,{childList:true,subtree:true});
})();
