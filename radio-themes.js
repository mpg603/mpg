// Radio Somewhere editions. A theme says what each colour does; index.html turns it into CSS variables on the radio only.
// Order of precedence: BASE, then the country, then a locality edition (matched by coordinates, or by name when a place has none).
// Statuses: approved, approved-concept, proposed, needs-review, rejected, generated-unreviewed.
(()=>{
const IVORY='#F1EBDD',CHAR='#292728',CREAM='#FFF8EF';
const rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16));
const hex=c=>'#'+c.map(v=>Math.round(Math.max(0,Math.min(255,v))).toString(16).padStart(2,'0')).join('').toUpperCase();
const lum=h=>{const q=rgb(h).map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4});return .2126*q[0]+.7152*q[1]+.0722*q[2]};
const con=(a,b)=>{const x=lum(a),y=lum(b);return(Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
const mix=(a,b,t)=>{const x=rgb(a),y=rgb(b);return hex(x.map((v,i)=>v+(y[i]-v)*t))};
const dark=(c,t)=>mix(c,'#000000',t),light=(c,t)=>mix(c,'#FFFFFF',t);
const ink=bg=>con(CREAM,bg)>=con('#1F1D1E',bg)?CREAM:'#1F1D1E';
/* nudge a background until its own text reads at 4.5:1 */
const readable=bg=>{const t=ink(bg)===CREAM;let c=bg;for(let i=0;i<30&&con(ink(c),c)<4.6;i++)c=t?dark(c,.05):light(c,.05);return c};
const firstOn=(list,bg,min)=>list.find(c=>c&&con(c,bg)>=min)||ink(bg);

const BASE={screen:'#1E1D1F',screenText:'#F2EFE6',screenMutedText:'#B5B1A8',speakerHole:'#070606',antenna:'#2B2829',antennaHighlight:'#3A3536'};

/* fills in everything a hand-written theme leaves to be derived, so every edition has every token */
function complete(t){
  const o={...BASE,...t};
  const d=(k,v)=>{if(!o[k])o[k]=v};
  d('shellShadow',dark(o.shell,.26));d('shellHighlight',light(o.shell,.1));d('shellText',ink(o.shell));
  d('faceplateShadow',dark(o.faceplate,.16));d('faceplateHighlight',light(o.faceplate,.12));d('faceplateText',ink(o.faceplate));
  d('speakerGrille','#292728');d('speakerSurround',o.faceplate);
  d('hardware','#4A4749');d('hardwareShadow',dark(o.hardware,.3));d('hardwareHighlight',light(o.hardware,.25));
  d('presetKey',IVORY);d('presetKeyText',ink(o.presetKey));d('presetKeyPressed',o.hardware);
  d('selected',firstOn([o.presetKeyPressed,o.hardware,o.shell,CHAR,IVORY],o.faceplate,3));d('selectedText',ink(o.selected));
  d('accent',o.powerButton||o.shell);d('powerButton',o.accent);d('powerButtonText',ink(o.powerButton));
  d('dialOuter',o.presetKey);d('dialOuterShadow',dark(o.dialOuter,.34));d('dialFace',o.presetKey);d('dialMarking',o.accent);
  d('knob',o.antenna);d('worldButton',o.presetKey);d('worldButtonText',ink(o.worldButton));
  return o;
}

/* ---- generated editions: the flag's colours and proportions choose one of four industrial treatments ---- */
function hsl(c){let[r,g,b]=rgb('#'+c).map(v=>v/255);const mx=Math.max(r,g,b),mn=Math.min(r,g,b),l=(mx+mn)/2;let h=0,s=0;if(mx!==mn){const d=mx-mn;s=l>.5?d/(2-mx-mn):d/(mx+mn);h=60*(mx===r?(g-b)/d+(g<b?6:0):mx===g?(b-r)/d+2:(r-g)/d+4)}return[h,s,l]}
function unhsl(h,s,l){const a=s*Math.min(l,1-l),f=n=>{const k=(n+h/30)%12;return 255*(l-a*Math.max(-1,Math.min(k-3,9-k,1)))};return hex([f(0),f(8),f(4)])}
const gap=(a,b)=>Math.abs(((a-b+540)%360)-180);
function flagParts(str){
  const all=(str||'').split(' ').filter(Boolean).map(t=>{const[h,s,l]=hsl(t.slice(0,6));return{h,s,l,share:+t.slice(6),kind:l>.86&&s<.3?'w':l<.16?'k':(l>.82?'w':'c')}});
  const chroma=[];for(const c of all.filter(c=>c.kind==='c').sort((a,b)=>b.share-a.share)){const m=chroma.find(x=>gap(x.h,c.h)<20);if(m)m.share+=c.share;else chroma.push({...c})}
  const sum=k=>all.filter(c=>c.kind===k).reduce((n,c)=>n+c.share,0);
  return{chroma,white:sum('w'),black:sum('k')};
}
/* moulded-plastic version of a flag colour: same hue, never neon; yellows keep enough light not to turn brown */
const plastic=(c,deep)=>{const y=c.h>=38&&c.h<=65;return unhsl(c.h,Math.min(y?.72:.62,Math.max(.36,c.s*.82)),y?(deep?.46:.55):Math.min(deep?.36:.5,Math.max(deep?.24:.38,c.l*(deep?.8:1))))};
const hash=s=>{let h=2166136261;for(const c of s)h=Math.imul(h^c.charCodeAt(0),16777619);return h>>>0};
function generate(code,flag){
  const f=flagParts(flag),a=f.chroma[0],b=f.chroma[1];
  if(!a)return complete({status:'generated-unreviewed',treatment:'restrained-monochrome',shell:'#53656B',faceplate:IVORY,powerButton:CHAR});
  const fits=[];
  if(f.black>=12)fits.push('dark-rubberized');
  if(f.white>=40)fits.push('warm-ivory-transistor');
  if(b&&b.share>=12)fits.push('two-tone-retro','two-tone-retro');
  fits.push('painted-enamel');
  const n=hash(code),treatment=fits[n%fits.length],flip=(n>>>8)&1;
  const main=plastic(a,true),second=b?plastic(b,false):main;
  let t;
  if(treatment==='warm-ivory-transistor')t={shell:'#E6DDC6',faceplate:readable(main),powerButton:b?plastic(b,true):CHAR,speakerSurround:'#C9C4B4',hardware:'#8E8B83'};
  else if(treatment==='dark-rubberized')t={shell:flip?'#2E2C2E':'#3B3A37',faceplate:readable(plastic(a,flip)),powerButton:b?plastic(b,false):IVORY,hardware:'#A7A59D'};
  else if(treatment==='two-tone-retro'){const x=flip&&b?plastic(b,true):main,y=flip&&b?plastic(a,false):second;t={shell:readable(x),faceplate:readable(con(x,y)>=1.45?y:IVORY),powerButton:f.chroma[2]?plastic(f.chroma[2],true):(flip?CHAR:x)};}
  else t={shell:readable(flip?plastic(a,false):main),faceplate:IVORY,powerButton:b?second:CHAR};
  if(con(t.shell,t.faceplate)<1.35)t.faceplate=lum(t.shell)>.3?'#34393D':IVORY;
  const light_=lum(t.faceplate)>.35;
  t.presetKey=light_?(f.black>=12?'#37353A':'#DDD6C6'):IVORY;
  if(con(t.presetKey,t.faceplate)<1.2)t.presetKey=light_?'#4A474B':'#D8D0BE';
  if(con(t.powerButton,t.faceplate)<1.5)t.powerButton=light_?CHAR:IVORY;
  t.dialMarking=firstOn([t.powerButton,t.shell,t.faceplate],t.presetKey,3);
  t.dialFace=t.presetKey;
  t.dialArtwork=['DK','NO','SE','FI','IS','FO','AX'].includes(code)?'nordic-cross':'flag-rings';
  t.ringColour=firstOn([second,main,t.shell,t.faceplate].filter(c=>c!==t.dialMarking),t.presetKey,1.6);
  return complete({status:'generated-unreviewed',treatment,...t});
}

/* ---- hand-designed editions ---- */
const COUNTRY={
  /* design rule: a knob inspired by the flag, not a knob with a flag on it */
  US:{status:'approved-concept',treatment:'warm-ivory-transistor',dialArtwork:'us-star',rimWidth:'13px',
    shell:'#E4D8BD',shellHighlight:'#F2E8D1',shellShadow:'#BCAF93',faceplate:'#354C65',faceplateShadow:'#24374B',speakerSurround:'#B9B9AF',speakerGrille:'#30363B',speakerHole:'#151A1D',
    hardware:'#B9B9AF',hardwareShadow:'#868B89',presetKey:'#E8DDC5',presetKeyText:'#27384A',presetKeyPressed:'#C5B89D',powerButton:'#A93D3B',accent:'#A93D3B',selected:'#F0E6D1',
    screen:'#242B30',screenText:'#F3DDAE',screenMutedText:'#BEB8A7',dialOuter:'#B9B9AF',dialFace:'#F0E6D1',dialMarking:'#354C65',antenna:'#292929'},
  JP:{status:'proposed',treatment:'painted-enamel',dialArtwork:'sun-disc',shell:'#D43D26',shellText:'#FFFFFF',shellShadow:'#99291A',faceplate:'#F3ECDC',speakerSurround:'#F3ECDC',speakerGrille:'#1F1D1E',
    hardware:'#1F1D1E',presetKey:'#2A2728',presetKeyText:'#FFF8EF',presetKeyPressed:'#1F1D1E',selected:'#D43D26',selectedText:'#FFFFFF',powerButton:'#1F1D1E',accent:'#1F1D1E',dialOuter:'#2A2728',dialOuterShadow:'#0F0E0F',dialFace:'#F3ECDC',dialMarking:'#D43D26'},
  BR:{status:'proposed',treatment:'painted-enamel',dialArtwork:'brazil-sky',shell:'#205C43',shellShadow:'#123828',faceplate:'#F1E7CD',speakerSurround:'#D9AC32',hardware:'#3A4A41',
    presetKey:'#DFD3B4',presetKeyText:'#1F2A24',presetKeyPressed:'#205C43',selected:'#205C43',powerButton:'#205C43',accent:'#205C43',dialOuter:'#D9AC32',dialOuterShadow:'#8F6F1C',dialFace:'#244B80',dialMarking:'#F1E7CD'},
  JM:{status:'proposed',treatment:'dark-rubberized',dialArtwork:'jamaica-saltire',shell:'#2B2A2C',shellShadow:'#141315',faceplate:'#BE9A45',speakerSurround:'#BE9A45',hardware:'#2B2A2C',
    presetKey:'#F1EBDD',presetKeyText:'#1F1D1E',selected:'#1D1C1E',powerButton:'#F1EBDD',accent:'#1F6B45',worldButton:'#1B5C3C',worldButtonText:'#FFF8EF',dialOuter:'#2B2A2C',dialOuterShadow:'#0F0E0F',dialFace:'#1B5C3C',dialMarking:'#E0B94F'},
  NZ:{status:'approved-concept',treatment:'dark-rubberized',dialArtwork:'southern-cross',
    shell:'#202223',shellHighlight:'#343738',shellShadow:'#101112',faceplate:'#24364F',faceplateHighlight:'#354963',faceplateShadow:'#17263B',
    speakerSurround:'#B8BDBF',speakerGrille:'#262B30',speakerHole:'#101419',hardware:'#BFC4C6',hardwareHighlight:'#E2E5E6',hardwareShadow:'#858C91',
    presetKey:'#BFC4C6',presetKeyPressed:'#969EA3',presetKeyText:'#20252B',powerButton:'#BD303B',accent:'#BD303B',selected:'#E3E5E4',
    screen:'#171C20',screenText:'#E5E8E6',screenMutedText:'#B1BCC2',dialOuter:'#BFC4C6',dialOuterShadow:'#858C91',dialFace:'#24364F',dialMarking:'#E7E9E8',
    antenna:'#242627',antennaHighlight:'#393C3D'},
  GB:{status:'proposed',treatment:'two-tone-retro',dialArtwork:'gb-abstract',
    shell:'#26384E',shellHighlight:'#3C4D62',shellShadow:'#172536',faceplate:'#E5DFD0',faceplateShadow:'#C5BDAE',
    speakerSurround:'#A9ADB0',speakerGrille:'#30373E',speakerHole:'#171D23',hardware:'#B7B9B8',hardwareShadow:'#848B90',
    presetKey:'#D8D1C1',presetKeyPressed:'#BDB5A6',presetKeyText:'#26313D',powerButton:'#AE3440',accent:'#AE3440',selected:'#26384E',
    screen:'#20282F',screenText:'#F2E3BD',screenMutedText:'#C2BBAA',dialOuter:'#A9ADB0',dialOuterShadow:'#747D85',dialFace:'#1D2C45',dialMarking:'#E5DFD0',antenna:'#292929'},
  ID:{status:'approved',treatment:'painted-enamel',shell:'#B91C2B',faceplate:'#F5EEE0',speakerSurround:'#F5EEE0',hardware:'#292929',presetKey:'#DED8CC',powerButton:'#B91C2B',selected:'#292929'}
};
const near=(lat,lon,r=.35)=>(c)=>c&&Math.abs(c[0]-lat)<r&&Math.abs(c[1]-lon)<r;
/* rough outline of Scotland as [lon,lat], enough to tell its places from England's and Northern Ireland's */
const SCOTLAND=[[-3.05,54.99],[-2.03,55.81],[-0.6,61],[-9,61],[-9,56],[-6.4,55.3],[-5.3,55.28],[-5.2,54.62],[-3.6,54.75]];
const inside=(poly,x,y)=>{let r=false;for(let i=0,j=poly.length-1;i<poly.length;j=i++){const[a,b]=poly[i],[c,d]=poly[j];if((b>y)!==(d>y)&&x<(c-a)*(y-b)/(d-b)+a)r=!r}return r};
const LOCALITY={
  GB:[{id:'scotland',anyLevel:true,names:['Scotland','Glasgow','Edinburgh','Aberdeen','Dundee','Inverness'],at:c=>!!c&&inside(SCOTLAND,c[1],c[0]),theme:{status:'proposed',treatment:'two-tone-retro',dialArtwork:'saltire',nation:['Scotland','Escocia'],flagCode:'gb-sct',
    shell:'#1D568F',shellShadow:'#123A63',shellHighlight:'#3670A8',faceplate:'#E7E8E2',speakerSurround:'#C7CBCC',speakerGrille:'#232A33',hardware:'#AEB4B8',hardwareShadow:'#6F777D',
    presetKey:'#CFD3D3',presetKeyText:'#17304C',presetKeyPressed:'#1D568F',selected:'#17304C',powerButton:'#66406F',accent:'#66406F',dialOuter:'#C7CBCC',dialOuterShadow:'#737B81',dialFace:'#1D568F',dialMarking:'#F4F4EF',screen:'#1B2430',screenText:'#F1EEE2',screenMutedText:'#BCC3CA'}},{id:'london',names:['London'],at:near(51.507,-.128,.22),theme:{status:'approved-concept',treatment:'bold-mod-colorblock',dialArtwork:'mod-target',
    shell:'#233E70',shellHighlight:'#38558A',shellShadow:'#162B52',faceplate:'#F0E9DB',faceplateShadow:'#CEC7BB',
    speakerSurround:'#BD293A',speakerGrille:'#28374B',speakerHole:'#142033',hardware:'#B8BDC0',hardwareShadow:'#7D878F',
    presetKey:'#F0E9DB',presetKeyText:'#233E70',presetKeyPressed:'#233E70',powerButton:'#BD293A',accent:'#BD293A',selected:'#233E70',
    screen:'#1C283A',screenText:'#F3E6C8',screenMutedText:'#C3C9CE',dialOuter:'#AEB5BC',dialOuterShadow:'#77818A',dialFace:'#233E70',dialMarking:'#F0E9DB',antenna:'#292929'}}],
  NZ:[{id:'tamaki-makaurau',names:['Auckland','Tāmaki Makaurau'],at:near(-36.85,174.76),theme:{status:'needs-review',treatment:'painted-enamel',dialArtwork:null,
    shell:'#2D5549',shellShadow:'#1F3931',shellHighlight:'#3C6658',faceplate:'#D8D5C6',faceplateShadow:'#B9B6A8',speakerSurround:'#D8D5C6',speakerGrille:'#25322D',
    hardware:'#444B49',hardwareShadow:'#2E3332',presetKey:'#444B49',presetKeyText:'#F4F1E4',presetKeyPressed:'#25322D',selected:'#1F3931',
    powerButton:'#C88C50',accent:'#C88C50',dialOuter:'#444B49',dialOuterShadow:'#25322D',dialFace:'#D8D5C6',dialMarking:'#1F3931',screen:'#25322D',screenText:'#F1EEDF',screenMutedText:'#BFC3B6',antenna:'#25322D'}}],
  ID:[{id:'palembang',names:['Palembang'],at:near(-2.976,104.775),theme:{status:'needs-review',treatment:'two-tone-retro',
    shell:'#80353C',shellShadow:'#54272C',faceplate:'#E8D9B0',faceplateShadow:'#C9BA92',speakerSurround:'#E8D9B0',speakerGrille:'#292728',
    hardware:'#292728',presetKey:'#8A6D3E',presetKeyText:'#FFF8EF',presetKeyPressed:'#54272C',selected:'#54272C',powerButton:'#AB7650',accent:'#AB7650',dialFace:'#E8D9B0',dialOuter:'#917342',dialMarking:'#54272C'}}]
};
/* the other US candidate, kept for comparison; not used on the site */
const PROPOSALS={
  'US-automotive':{status:'proposed',treatment:'brushed-metal',dialArtwork:'us-star',
    shell:'#304B60',shellHighlight:'#47657A',shellShadow:'#203545',faceplate:'#BFC3BE',faceplateShadow:'#969E99',speakerSurround:'#D9D0BB',speakerGrille:'#282D30',speakerHole:'#131719',
    hardware:'#C6C9C4',hardwareShadow:'#909893',presetKey:'#E6DCC5',presetKeyText:'#283D4E',presetKeyPressed:'#283D4E',powerButton:'#A43B38',accent:'#A43B38',selected:'#283D4E',
    screen:'#20272B',screenText:'#EEDBB3',screenMutedText:'#B9B7A8',dialOuter:'#C6C9C4',dialFace:'#304B60',dialMarking:'#E6DCC5',antenna:'#292929'}
};

/* ---- dial artwork (inside a 100 × 100 circle; it turns with the dial) ---- */
const star=(x,y,r,fill,stroke,w)=>{let p='';for(let i=0;i<10;i++){const a=-Math.PI/2+i*Math.PI/5,q=i%2?r*.42:r;p+=(x+q*Math.cos(a)).toFixed(1)+','+(y+q*Math.sin(a)).toFixed(1)+' '}return'<polygon points="'+p+'" fill="'+fill+'"'+(stroke?' stroke="'+stroke+'" stroke-width="'+w+'"':'')+'/>'};
const ART={
  /* star centres measured from the New Zealand flag: top, right (smallest), left, bottom */
  'southern-cross':t=>[[52,18,9.5],[73,37,8],[27,43,9.5],[52,82,11]].map(s=>star(...s,'#CC3543','#F0F0EB',2.2)).join(''),
  'mod-target':t=>'<circle cx="50" cy="50" r="50" fill="#233E70"/><circle cx="50" cy="50" r="33" fill="#F0E9DB"/><circle cx="50" cy="50" r="16" fill="#BD293A"/><circle cx="50" cy="9" r="5.5" fill="#F0E9DB"/>',
  'gb-abstract':t=>'<path d="M50 0V100M0 50H100" stroke="#E5DFD0" stroke-width="17"/><path d="M50 0V100M0 50H100" stroke="#AE3440" stroke-width="7"/><circle cx="73" cy="27" r="5" fill="#E5DFD0"/>',
  'saltire':t=>'<path d="M14 14 86 86M86 14 14 86" stroke="#F4F4EF" stroke-width="13"/><circle cx="50" cy="12" r="5.5" fill="#F4F4EF"/>',
  'us-star':t=>'<circle cx="50" cy="50" r="39" fill="none" stroke="#A93D3B" stroke-width="8"/><circle cx="50" cy="50" r="28" fill="#2F4660"/>'+star(50,51,21,'#F0E6D1'),
  'sun-disc':t=>'<circle cx="50" cy="52" r="24" fill="#D43D26"/><rect x="46.5" y="5" width="7" height="14" rx="3.5" fill="#1F1D1E"/>',
  'brazil-sky':t=>'<path d="M7 58Q48 34 94 60" fill="none" stroke="#F1E7CD" stroke-width="9"/>'+[[34,73,7],[56,80,5],[70,71,4],[58,24,6]].map(p=>star(...p,'#F1E7CD')).join(''),
  'jamaica-saltire':t=>'<path d="M16 16 84 84M84 16 16 84" stroke="#E0B94F" stroke-width="11"/><circle cx="50" cy="11" r="5.5" fill="#E0B94F"/>',
  'nordic-cross':t=>'<path d="M36 0V100M0 50H100" stroke="'+t.dialMarking+'" stroke-width="15"/>',
  /* automatic editions: a ring and a centre in the flag's own colours, with an index mark so the turning shows */
  'flag-rings':t=>'<circle cx="50" cy="50" r="33" fill="none" stroke="'+t.ringColour+'" stroke-width="9"/><circle cx="50" cy="50" r="16" fill="'+t.dialMarking+'"/><rect x="46.5" y="3" width="7" height="13" rx="3.5" fill="'+t.dialMarking+'"/>'
};

const norm=s=>String(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim();
function locality(code,sp){
  if(!sp||!sp.name)return null;
  return(LOCALITY[code]||[]).find(l=>(l.anyLevel||sp.level==='city')&&(sp.coords?l.at(sp.coords):l.names.some(n=>norm(n)===norm(sp.name))))||null;
}
function resolve(code,sp,flag){
  const made=generate(code,flag),c=COUNTRY[code],l=locality(code,sp);
  let t=made,source='generated';
  if(c){t=complete(c);source='national'}
  if(l){t=complete(l.theme);source='locality:'+l.id}
  return{...t,source};
}
const art=t=>t.dialArtwork&&ART[t.dialArtwork]?'<svg viewBox="0 0 100 100" aria-hidden="true">'+ART[t.dialArtwork](t)+'</svg>':'';
/* theme token -> CSS variable on the radio */
const VARS={'--case':'shell','--case-d':'shellShadow','--case-h':'shellHighlight','--ink':'shellText','--face':'faceplate','--face-d':'faceplateShadow','--face-ink':'faceplateText',
  '--surround':'speakerSurround','--grille':'speakerGrille','--hole':'speakerHole','--key':'presetKey','--key-ink':'presetKeyText','--key-edge':'hardwareShadow',
  '--sel':'selected','--sel-ink':'selectedText','--accent':'powerButton','--accent-ink':'powerButtonText','--disp':'screen','--lit':'screenText','--lit-off':'screenMutedText',
  '--rim':'dialOuter','--rim-d':'dialOuterShadow','--dial-face':'dialFace','--mark':'dialMarking','--ant':'antenna','--ant-h':'antennaHighlight','--knob':'knob','--world':'worldButton','--world-ink':'worldButtonText'};
function apply(root,t){
  for(const[v,k]of Object.entries(VARS))if(/^#[0-9a-f]{6}$/i.test(t[k]||''))root.style.setProperty(v,t[k]);
  const dial=root.querySelector('.rd-dial>i');if(dial){dial.innerHTML=art(t);dial.classList.toggle('art',!!t.dialArtwork)}
  root.style.setProperty('--rim-w',t.rimWidth||'10px');root.dataset.theme=t.status;root.dataset.treatment=t.treatment||'';
}
window.RadioThemes={resolve,apply,complete,generate,art,VARS,COUNTRY,LOCALITY,PROPOSALS};
})();
