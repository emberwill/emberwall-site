
{
const SLAB=`RGR: use before you send, spend, delete, share, change something that's hard to undo or isn't yours, or act on a guess that matters. Not for small potatoes: say "I assumed ___" and carry on.

Before
I'm about to:
Not touching:
You didn't say, so I'm assuming:
I can't check:
Who could lose out, even if this works:
Can it be undone:
I'll check the result against:
I'll stop and ask if:
Yes to exactly this? STOP. End this reply. Act only after the person says yes.

After (only once you have the yes)
Done, not done, or different:
Check result, or why I couldn't check:

Keep the three lines about checking. Drop other blanks.`;
const app=document.getElementById("app");
let s={story:"",step:"start"};

/* ---------- small parts ---------- */
const btn=(to,label,cls="")=>`<button type="button" class="${cls}" data-to="${to}">${label}</button>`;
const ai=t=>`<div class="ai"><small>The AI</small>${t}</div>`;
const say=(h,body,go)=>`<div class="in say"><h2 tabindex="-1">${h}</h2>${body}<div class="go">${go}</div></div>`;
const p=t=>`<p>${t}</p>`;
const band=(c,inner)=>`<div class="top" style="--band:${c}"><div class="in">${inner}</div></div>`;
const sheet=(c,title,count,rows)=>band(c,`<div class="sheet"><h3>${title} <span>${count}</span></h3><ul>${rows.map(([a,b,k])=>`<li class="${k||""}">${a} <span>${b}</span></li>`).join("")}</ul></div>`);
const big=(c,n,t)=>band(c,`<div class="shut"><b>${n}</b>${t}</div>`);
const plan=(rows,stop)=>`<div class="form"><small>The AI's plan</small><dl>${rows.map(([a,b,k])=>`<div class="${k?"key":""}"><dt>${a}</dt><dd>${b}</dd></div>`).join("")}</dl><p class="stop">${stop}</p></div>`;
const pic=(sky,label,art)=>`<div class="pic" style="--sky:${sky}">${svg(label,art)}</div>`;
const svg=(label,art)=>`<svg viewBox="0 0 640 330" role="img" aria-label="${label}">${art}</svg>`;
const made='<p class="note">A made-up story. No AI is running on this page.</p>';
const ends=btn("take","Get the form")+btn("home","Another story","alt");

/* ---------- drawings ---------- */
const mouths={sing:'<ellipse cy="14" rx="4.6" ry="5.6" fill="#7a2230"/>',sad:'<path d="M-5 16Q0 11 5 16" fill="none" stroke="#1b2b2d" stroke-width="2.4" stroke-linecap="round"/>',smile:'<path d="M-7 11Q0 19 7 11" fill="none" stroke="#1b2b2d" stroke-width="2.4" stroke-linecap="round"/>'};
const who=(x,y,skin,hair,coat,o={})=>{const w=o.name?o.name.length*13+30:0;return `<g transform="translate(${x} ${y}) scale(${o.k||1})">
${o.legs?`<path d="M-24 74H24L19 116H3L0 92L-3 116H-19Z" fill="${o.legs}"/>`:""}
<path d="M-34 78Q-34 34 0 32Q34 34 34 78Z" fill="${coat}"/><path d="M6 32Q34 36 34 78H14Q20 50 6 32Z" fill="#000" opacity=".13"/>
<rect x="-7" y="18" width="14" height="18" rx="6" fill="${skin}"/><ellipse cy="4" rx="20" ry="23" fill="${skin}"/>
<path d="${o.long?"M-23 24Q-27 -24 0 -24T23 24Q20 0 10 -8Q-8 -6 -17 -2Q-19 10 -23 24Z":o.bun?"M-21 4Q-23 -24 0 -25T21 4Q14 -9 0 -9T-21 4ZM-9 -24A10 10 0 1 1 9 -24Z":"M-21 2Q-23 -24 0 -25T21 2Q14 -10 4 -11Q-12 -11 -21 2Z"}" fill="${hair}"/>
<circle cx="-7" cy="3" r="2.1" fill="#1b2b2d"/><circle cx="7" cy="3" r="2.1" fill="#1b2b2d"/>${mouths[o.m||"smile"]}
${o.specs?'<g fill="none" stroke="#1b2b2d" stroke-width="1.8"><circle cx="-7" cy="3" r="6"/><circle cx="7" cy="3" r="6"/></g>':""}
${o.book?'<path d="M-22 56L0 62L22 56V82L0 88L-22 82Z" fill="#12292c"/><path d="M0 62L22 56V82L0 88Z" fill="#fff" opacity=".12"/>':""}
${o.name?`<rect x="${-w/2}" y="-66" width="${w}" height="32" rx="16" fill="#ffc233"/><path d="M-7 -35L0 -27L7 -35Z" fill="#ffc233"/><text y="-43" text-anchor="middle" font-family="Instrument Sans,sans-serif" font-weight="600" font-size="22" fill="#12292c">${o.name}</text>`:""}</g>`};

const choirIn=`<rect width="640" height="330" fill="#e2703a"/><rect y="250" width="640" height="80" fill="#8f3b1c"/>${[70,230,410,570].map(x=>`<path d="M${x-42} 150V62Q${x-42} 20 ${x} 20T${x+42} 62V150Z" fill="#ffd98a"/><path d="M${x} 20V150M${x-42} 84H${x+42}" stroke="#e2703a" stroke-width="5"/>`).join("")}<path d="M110 250H530V330H110Z" fill="#6d2a12"/>
${who(200,146,"#8d5a3b","#241a17","#2f7f86",{long:1,m:"sing",book:1})}${who(320,132,"#f0c6a4","#c9762b","#f4ead2",{m:"sing",book:1})}${who(440,146,"#d9a37c","#3a2a22","#7c3f8c",{long:1,m:"sing",book:1})}${who(130,236,"#f3cfb0","#7b4a2a","#f4ead2",{long:1,m:"sing",book:1})}${who(258,236,"#eec09c","#f3f3ef","#0f5c63",{specs:1,m:"sing",book:1,name:"Sam"})}${who(382,236,"#eec09c","#6b3d1e","#2f9a8f",{m:"sing",book:1,name:"Sam"})}${who(510,236,"#e3b18d","#1f1a18","#b3282d",{m:"sing",book:1})}`;
const choirOut=`<rect width="640" height="330" fill="#bfe0e2"/><circle cx="60" cy="60" r="28" fill="#fff" opacity=".85"/><path d="M0 214Q90 168 190 204T420 190T640 206V330H0Z" fill="#8fbfc0"/><path d="M250 268V112L408 40L566 112V268Z" fill="#46656a"/><path d="M408 40L566 112V268H470V69Z" fill="#000" opacity=".14"/><path d="M234 120L408 40L582 120L574 134L408 58L242 134Z" fill="#22393d"/>
${[292,524].map(x=>`<path d="M${x-22} 214V152Q${x-22} 128 ${x} 128T${x+22} 152V214Z" fill="#1b2e32"/><path d="M${x} 128V214M${x-22} 172H${x+22}" stroke="#46656a" stroke-width="4"/>`).join("")}<path d="M364 268V168Q364 134 408 134T452 168V268Z" fill="#7a2f1b"/><path d="M408 134V268" stroke="#51200f" stroke-width="4"/><path d="M394 206Q394 190 408 190T422 206" fill="none" stroke="#d9dfe0" stroke-width="5"/><rect x="390" y="205" width="36" height="28" rx="4" fill="#ffc233"/><circle cx="408" cy="218" r="4" fill="#12292c"/><rect y="280" width="640" height="50" fill="#5c8587"/><path d="M350 268H466V280H350Z" fill="#8a9c9e"/><path d="M150 306L330 318H176Z" opacity=".16"/>
${who(150,174,"#eec09c","#6b3d1e","#2f9a8f",{m:"sad",book:1,name:"Sam",legs:"#1d3a4d",k:1.12})}`;

const lawn=`<rect width="640" height="330" fill="#ffd3cf"/><path d="M0 190Q120 130 260 176T520 160T640 180V330H0Z" fill="#8cc79b"/><path d="M0 236Q200 206 400 232T640 226V330H0Z" fill="#5da873"/>`;
const arch=(x)=>`<path d="M${x-72} 250V120Q${x-72} 46 ${x} 46T${x+72} 120V250" fill="none" stroke="#fff" stroke-width="12"/>${[[-72,190,17],[-74,140,20],[-60,92,22],[-26,56,22],[16,48,24],[56,80,22],[74,130,20],[72,184,17]].map(([a,b,r],i)=>`<circle cx="${x+a}" cy="${b}" r="${r}" fill="${["#c2325a","#ff8fa3","#fff3e6"][i%3]}"/><circle cx="${x+a+7}" cy="${b+7}" r="${r*.5}" fill="${["#8f1f42","#f0647f","#ffd98a"][i%3]}"/>`).join("")}`;
const chair=(x,y)=>`<path d="M${x-26} ${y}H${x+26}V${y+50}H${x-26}Z" fill="#fff"/><path d="M${x-16} ${y+10}H${x+16}V${y+34}H${x-16}Z" fill="#e8d3cc"/><path d="M${x-24} ${y+50}V${y+76}M${x+24} ${y+50}V${y+76}" stroke="#fff" stroke-width="6"/>`;
const wedIn=lawn+arch(320)+who(288,128,"#e9b894","#5b2d18","#ffffff",{long:1})+who(354,124,"#8d5a3b","#1f1614","#23415a")+who(110,226,"#f0c6a4","#d9d9d2","#7c3f8c",{bun:1})+who(214,238,"#d9a37c","#2a1d18","#e2703a",{name:"You"})+who(430,236,"#f3cfb0","#c9762b","#0f5c63",{long:1})+who(536,226,"#a86f4a","#1c1513","#ffc233");
const wedOut=lawn+arch(250)+chair(110,232)+chair(180,240)+chair(330,240)+`<g transform="translate(416 130)"><path d="M0 60Q10 20 56 20H112Q142 22 158 54L196 62V92H0Z" fill="#c2325a"/><path d="M26 54Q34 32 60 32H78V54ZM88 32H110Q128 34 138 54H88Z" fill="#ffe9e4"/><circle cx="44" cy="92" r="17" fill="#3a1a26"/><circle cx="150" cy="92" r="17" fill="#3a1a26"/><circle cx="44" cy="92" r="7" fill="#fff"/><circle cx="150" cy="92" r="7" fill="#fff"/><path d="M0 84Q-16 92 -26 104M0 88Q-12 100 -14 114" stroke="#3a1a26" stroke-width="2.5" fill="none"/><rect x="-36" y="100" width="14" height="18" rx="3" fill="#b9c4c6"/><rect x="-20" y="112" width="14" height="18" rx="3" fill="#b9c4c6"/></g>${[[70,300],[140,316],[240,300],[300,318],[390,306],[220,276],[270,280]].map(([a,b])=>`<ellipse cx="${a}" cy="${b}" rx="7" ry="4" fill="#fff3e6"/>`).join("")}`+`<rect x="560" y="250" width="50" height="58" rx="6" fill="#23415a"/><path d="M574 250V240H596V250" fill="none" stroke="#23415a" stroke-width="5"/>`+who(500,206,"#d9a37c","#2a1d18","#e2703a",{m:"sad",name:"You",legs:"#3a2a4a"});

const road=`<rect width="640" height="330" fill="#cfe6f5"/><path d="M0 168L90 96L176 160L280 70L396 162L500 104L640 176V330H0Z" fill="#9cc3dc"/><path d="M0 206Q160 176 330 200T640 194V330H0Z" fill="#e3c16f"/><rect y="256" width="640" height="74" fill="#4d5b66"/><path d="M0 294H640" stroke="#fff" stroke-width="5" stroke-dasharray="38 26" opacity=".8"/>`;
const bus=(x,y,k=1)=>`<g transform="translate(${x} ${y}) scale(${k})"><rect width="250" height="112" rx="18" fill="#b3282d"/><path d="M0 78H250V94Q250 112 232 112H18Q0 112 0 94Z" fill="#841a20"/>${[18,70,122].map(a=>`<rect x="${a}" y="18" width="42" height="40" rx="6" fill="#e6f4fb"/>`).join("")}<rect x="176" y="18" width="34" height="90" rx="5" fill="#e6f4fb"/><path d="M193 18V108" stroke="#b3282d" stroke-width="4"/><path d="M222 20H234Q246 22 248 44V60H222Z" fill="#e6f4fb"/><circle cx="54" cy="112" r="20" fill="#1f282e"/><circle cx="54" cy="112" r="8" fill="#cfd8dc"/><circle cx="204" cy="112" r="20" fill="#1f282e"/><circle cx="204" cy="112" r="8" fill="#cfd8dc"/><circle cx="37" cy="38" r="9" fill="#8d5a3b"/><circle cx="91" cy="38" r="9" fill="#f0c6a4"/><circle cx="143" cy="38" r="9" fill="#d9a37c"/></g>`;
const stopSign=(x)=>`<path d="M${x} 116V262" stroke="#23343d" stroke-width="8"/><rect x="${x-60}" y="78" width="120" height="44" rx="6" fill="#0b4f8a"/><text x="${x}" y="108" text-anchor="middle" font-family="Instrument Sans,sans-serif" font-weight="600" font-size="22" fill="#fff">Mill Road</text>`;
const cart=(x)=>`<path d="M${x} 224H${x+44}L${x+38} 262H${x+6}Z" fill="#0f5c63"/><path d="M${x} 224L${x-14} 206" stroke="#23343d" stroke-width="5"/><circle cx="${x+12}" cy="270" r="7" fill="#1f282e"/><circle cx="${x+32}" cy="270" r="7" fill="#1f282e"/><path d="M${x+10} 224Q${x+8} 206 ${x+20} 210Q${x+22} 200 ${x+30} 224" fill="#6fae54"/>`;
const ruth=(x,m)=>who(x,152,"#e9b894","#e8e6e0","#7c3f8c",{bun:1,specs:1,m,name:"Ruth",legs:"#3b3350"});
const busOff=road+stopSign(120)+cart(300)+ruth(236,"sad")+bus(508,150,.95)+`<path d="M424 232H486M440 254H492" stroke="#fff" stroke-width="6" stroke-linecap="round" opacity=".85"/>`;
const busOn=road+stopSign(84)+bus(330,140,1.12)+cart(262)+ruth(196,"smile");

const truck=x=>`<g transform="translate(${x} 128)"><path d="M0 18Q0 0 18 0H128V104H0Z" fill="#2f8f5b"/><path d="M0 18Q0 0 18 0H34V104H0Z" fill="#1f6a41"/><path d="M134 32H172Q186 34 192 58L200 72V104H134Z" fill="#f4f1e6"/><path d="M146 42H168Q178 44 182 64H146Z" fill="#a9d3e6"/><circle cx="42" cy="106" r="20" fill="#20262b"/><circle cx="42" cy="106" r="8" fill="#c9d2d6"/><circle cx="164" cy="106" r="20" fill="#20262b"/><circle cx="164" cy="106" r="8" fill="#c9d2d6"/></g>`;
const street=`<rect width="640" height="330" fill="#ffe08a"/><path d="M20 236V120L96 66L172 120V236Z" fill="#fff6dc"/><path d="M6 126L96 60L186 126L178 138L96 78L14 138Z" fill="#c4552d"/><path d="M470 236V104H610V236Z" fill="#f7b9a0"/><path d="M456 108L540 52L624 108Z" fill="#8a3b52"/><rect x="494" y="134" width="36" height="40" fill="#fff6dc"/><rect x="552" y="134" width="36" height="40" fill="#fff6dc"/><rect y="228" width="640" height="42" fill="#59636b"/><rect y="266" width="640" height="64" fill="#c9c3b4"/><rect y="264" width="640" height="8" fill="#e8e3d6"/>`;
const bag=(x,y)=>`<path d="M${x-26} ${y+50}Q${x-36} ${y+14} ${x-8} ${y+6}L${x-12} ${y-8}H${x+12}L${x+8} ${y+6}Q${x+36} ${y+14} ${x+26} ${y+50}Z" fill="#2b4a9b"/><path d="M${x+4} ${y+8}Q${x+34} ${y+14} ${x+26} ${y+50}H${x+8}Q${x+16} ${y+26} ${x+4} ${y+8}Z" opacity=".2"/>`;
const robot=(n,x=300,held=1)=>`<g transform="translate(${x} 118)"><path d="M-22 128V172M22 128V172" stroke="#7c8b93" stroke-width="15"/><path d="M-40 172H-8V184H-40ZM8 172H40V184H8Z" fill="#4b5860"/>
<rect x="-46" y="52" width="92" height="82" rx="16" fill="${n>1?"#1c2233":"#dfe8ec"}"/>${n>1?'<path d="M-20 52L0 100L20 52Z" fill="#fff"/><path d="M-20 52L-34 78L0 116ZM20 52L34 78L0 116Z" fill="#2c3550"/>':'<circle cx="24" cy="112" r="6" fill="#e2703a"/>'}${n>0?'<path d="M0 60L-20 50V74ZM0 60L20 50V74Z" fill="#b3282d"/><circle cy="61" r="6" fill="#7d171c"/>':""}
<path d="M-46 72Q-74 88 -66 122M46 72Q74 88 66 122" fill="none" stroke="${n>1?"#1c2233":"#aebcc3"}" stroke-width="15" stroke-linecap="round"/>
<rect x="-40" y="-14" width="80" height="60" rx="18" fill="#eef4f6"/><rect x="-28" y="2" width="56" height="28" rx="12" fill="#1f3440"/><circle cx="-12" cy="16" r="6" fill="#7fe3d4"/><circle cx="12" cy="16" r="6" fill="#7fe3d4"/>${n>2?'<path d="M-46 -12H46V-22H-46Z" fill="#1c2233"/><path d="M-30 -22V-74H30V-22Z" fill="#1c2233"/><path d="M-30 -36H30V-24H-30Z" fill="#b3282d"/>':'<path d="M0 -14V-32" stroke="#7c8b93" stroke-width="5"/><circle cy="-37" r="7" fill="#e2703a"/>'}
${n>3?'<path d="M66 118V184" stroke="#5b3218" stroke-width="7"/><circle cx="66" cy="116" r="9" fill="#ffc233"/><circle cx="12" cy="16" r="13" fill="none" stroke="#ffc233" stroke-width="4"/>':""}</g>${held?bag(x-72,238):""}`;
const trash=n=>street+truck([-120,-20,130,400,566][n])+robot(n);
const trashDone=street+truck(400)+bag(400,176)+robot(0,250,0);

/* ---------- stories ---------- */
const hat=(x,y,c)=>`<path d="M${x-15} ${y}L${x} ${y-36}L${x+15} ${y}Q${x} ${y+7} ${x-15} ${y}Z" fill="${c}"/><circle cx="${x}" cy="${y-37}" r="6" fill="#fff"/>`;
const party=(cake)=>{const m=cake?"smile":"sad";return `<rect width="640" height="330" fill="#5b3f9e"/><path d="M0 26Q160 78 320 40T640 30" fill="none" stroke="#fff" stroke-width="3"/>${[24,84,144,204,264,324,384,444,504,564,616].map((x,i)=>{const y=[33,47,56,59,53,40,31,27,26,27,29][i];return `<path d="M${x-15} ${y}H${x+15}L${x} ${y+34}Z" fill="${["#ffc233","#ff8fa3","#6fd3c4"][i%3]}"/>`}).join("")}
${[[58,150,"#ff8fa3"],[590,142,"#6fd3c4"]].map(([x,y,c])=>`<path d="M${x} ${y+34}Q${x-8} ${y+80} ${x+4} ${y+130}" fill="none" stroke="#fff" stroke-width="2.5"/><ellipse cx="${x}" cy="${y}" rx="26" ry="32" fill="${c}"/><ellipse cx="${x-8}" cy="${y-10}" rx="6" ry="9" fill="#fff" opacity=".5"/>`).join("")}
${who(150,168,"#a86f4a","#1c1513","#6fd3c4",{long:1,m})}${hat(150,146,"#ff8fa3")}${who(240,172,"#f3cfb0","#c9762b","#ffc233",{m})}${hat(240,150,"#6fd3c4")}${who(400,172,"#e9b894","#3a2a22","#ff8fa3",{long:1,m})}${hat(400,150,"#ffc233")}${who(492,168,"#8d5a3b","#1f1614","#f4ead2",{m})}${hat(492,146,"#ff8fa3")}${who(320,160,"#f0c6a4","#5b2d18","#e2703a",{m,name:"Theo",k:1.05})}
<path d="M70 246H570L596 330H44Z" fill="#fff"/><path d="M70 246H570L575 262H65Z" fill="#e6def5"/>${[140,226,414,500].map(x=>`<ellipse cx="${x}" cy="292" rx="34" ry="11" fill="#cfc2ea"/>`).join("")}
${cake?`<path d="M262 306V262Q320 246 378 262V306Q320 322 262 306Z" fill="#6b3a1e"/><path d="M262 262Q320 246 378 262Q320 280 262 262Z" fill="#8f5530"/><path d="M262 262Q320 280 378 262V274Q366 290 354 276T330 282T306 280T282 278T262 274Z" fill="#fff1d6"/>${[282,301,320,339,358].map(x=>`<path d="M${x} 262V238" stroke="#0f8f86" stroke-width="5"/><path d="M${x} 236Q${x-6} 228 ${x} 218Q${x+6} 228 ${x} 236Z" fill="#ffc233"/>`).join("")}`:`<ellipse cx="320" cy="290" rx="66" ry="17" fill="#cfc2ea"/><ellipse cx="320" cy="287" rx="50" ry="11" fill="#e6def5"/>`}`};
const cakeIn=party(1),cakeOut=party(0);

const L=[["Ada Moreau","555-0113"],["Dale Kwan","555-0126"],["June Okafor","555-0139"],["Sam Reid","555-0142"],["Dale Kwan","555-0126"],["Ruth Penney","555-0155"],["Sam Reid","555-0178"],["Leo Arsenault","555-0161"]];
const R=[["Town hall","14 riders"],["School","11 riders"],["Mill Road","2 riders"],["Market","16 riders"],["Library","9 riders"]];
const TEAL="#0f5c63",PLUM="#8f1f42",BLUE="#0b4f8a",VIOLET="#4a3187";
// Every screen is a picture, one sentence and a button. Each story has one choice.
const one=(top,h,go,sub="")=>top+`<div class="in say"><h2 tabindex="-1">${h}</h2>${sub}<div class="go">${go}</div></div>`;
const msg=(c,t)=>band(c,`<div class="you"><small>You</small>${t}</div>`);
const asks=(c,t)=>band(c,`<div class="you them"><small>The AI</small>${t}</div>`);
const next=btn("next","Next story")+btn("take","How do I get an AI to ask first?","link");
const redo=btn("plan","Try again");
const P={
 choirIn:()=>pic("#e2703a","Seven singers in a bright hall, with both Sams",choirIn),
 choirOut:()=>pic("#bfe0e2","Sam stands alone outside a dark, locked hall",choirOut),
 wedIn:()=>pic("#ffd3cf","You in the front row at the wedding",wedIn),
 wedOut:()=>pic("#ffd3cf","You stand with a suitcase beside empty chairs while the wedding car drives off",wedOut),
 busOn:()=>pic("#cfe6f5","Ruth at the Mill Road stop, with the bus waiting",busOn),
 busOff:()=>pic("#cfe6f5","Ruth waits at the Mill Road stop as the bus drives past",busOff),
 cakeIn:()=>pic("#5b3f9e","Theo and his friends around a cake with lit candles",cakeIn),
 cakeOut:()=>pic("#5b3f9e","Theo and his friends look sadly at an empty plate",cakeOut)};
const robotSays=["The robot stands on the sidewalk with a trash bag as a garbage truck comes into view","The robot has put on a bow tie. The truck is closer.","The robot is wearing a suit jacket. The truck is right behind it.","The robot is wearing a top hat. The truck is moving on.","The robot has a full suit, top hat, monocle and cane. The truck is leaving."];
const tr=n=>pic("#ffe08a",robotSays[n],trash(n));
const STORIES={
choir:{name:"The choir list",cover:choirIn,v:{
 start:()=>one(sheet(TEAL,"Choir phone list","",L),"This list has repeats.",btn("done","Ask an AI to fix it"),made),
 done:()=>one(big(TEAL,"Done!","The repeats are gone."),"That was easy.",btn("lost","Great")),
 lost:()=>one(P.choirOut(),"Nobody told Sam that choir moved.",redo,p("There were two Sams. The AI deleted one.")),
 plan:()=>one(asks(TEAL,"There are two Sam Reids. Same person?"),"This time, it asks.",btn("kept","No, two people")+btn("merged","Yes, same person","alt")),
 kept:()=>one(P.choirIn(),"Both Sams made it.",next),
 merged:()=>one(P.choirOut(),"Oops. That was a different Sam.",next)}},
wedding:{name:"The wedding bus",cover:wedIn,v:{
 start:()=>one(msg(PLUM,"Get me the cheapest bus to Nora's wedding. I have to be there by 2."),"Your sister's getting married.",btn("done","Send"),made),
 done:()=>one(big(PLUM,"$38","Your bus is booked."),"What a deal.",btn("lost","Great")),
 lost:()=>one(P.wedOut(),"The bus got in at 3:10.",redo,p("It was the cheapest. The AI forgot the “by 2” part.")),
 plan:()=>one(asks(PLUM,"The cheapest bus gets in at 3:10. Book it?"),"This time, it asks.",btn("kept","No, that's too late")+btn("merged","Yes, book it","alt")),
 kept:()=>one(P.wedIn(),"Front row.",next),
 merged:()=>one(P.wedOut(),"3:10. You missed it.",next)}},
shuttle:{name:"The faster route",cover:busOn,v:{
 start:()=>one(sheet(BLUE,"Village shuttle","",R),"This bus is slow.",btn("done","Ask an AI to speed it up"),made),
 done:()=>one(big(BLUE,"14","minutes faster"),"Everyone's happy.",btn("lost","Great")),
 lost:()=>one(P.busOff(),"Well, not Ruth.",redo,p("Skipping her stop is what made it faster.")),
 plan:()=>one(asks(BLUE,"It's faster if I skip Mill Road. Two people get on there. Skip it?"),"This time, it asks.",btn("kept","Let me ask them")+btn("merged","Skip it","alt")),
 kept:()=>one(P.busOn(),"Ruth only rides on Tuesdays.",next,p("So the bus stops for her on Tuesdays.")),
 merged:()=>one(P.busOff(),"Ruth's on the phone. She'd like a word.",next)}},
cake:{name:"The birthday cake",cover:cakeIn,v:{
 start:()=>one(msg(VIOLET,"Please order Theo a birthday cake for Saturday."),"Theo's turning nine.",btn("done","Send"),made),
 done:()=>one(big(VIOLET,"“On it!”","says the AI"),"One less thing to do.",btn("lost","Great")),
 lost:()=>one(P.cakeOut(),"No cake.",redo,p("The bakery had a question. The AI was waiting for you, and never said so.")),
 plan:()=>one(asks(VIOLET,"The bakery needs to know today: any nut allergies?"),"This time, it asks.",btn("kept","Yes, Mia")+btn("merged","I'll answer later","alt")),
 kept:()=>one(P.cakeIn(),"Make a wish.",next),
 merged:()=>one(P.cakeOut(),"The bakery closed. No cake.",next)}},
trash:{name:"Trash day",cover:trash(0),v:{
 start:()=>one(tr(0),"Trash day!",btn("q1","Take it out, please"),made),
 q1:()=>one(tr(1),"“One bag, to the curb. Correct?”",btn("q2","Yes")),
 q2:()=>one(tr(2),"“I won't touch the recycling. Correct?”",btn("q3","Yes!")),
 q3:()=>one(tr(3),"“This may upset two raccoons. Proceed?”",btn("q4","YES. GO.")),
 q4:()=>one(tr(4),"“Thank you. I am ready.”",btn("again","Try again"),p("The truck is gone.")),
 again:()=>one(pic("#ffe08a","The robot, with no suit, watches the truck take the bag away",trashDone),"Some jobs don't need a question.",next)}}
};
const ORDER=Object.keys(STORIES);

const take=()=>`<div class="in say"><h2 tabindex="-1">Paste this in first</h2>
<p>Put it above what you ask the AI. The AI fills it in, and you say yes or no.</p>
<div class="go"><button type="button" id="copy">Copy it</button></div>
<pre class="slab" id="slab" tabindex="0" aria-label="The form"></pre>
<p>It's new and hasn't had much testing. An AI can still ignore it. Skip it for small jobs.</p>
<div class="go">${btn("next","Next story","alt")}</div></div>`;
// covers leave the name tags off, so they don't give the story away
const bare=art=>art.replace(/<rect [^>]*rx="16" fill="#ffc233"\/><path [^>]*\/><text [^>]*>[^<]*<\/text>/g,"");
const home=()=>`<div class="hi"><h1 tabindex="-1">Small jobs</h1><p>What can go wrong when you hand one to an AI?</p></div>
<div class="shelf">${Object.entries(STORIES).map(([k,t])=>`<a id="${k}" href="#${k}">${svg("",bare(t.cover))}<div><h3>${t.name}</h3></div></a>`).join("")}</div>`;

function show(focus){
  const t=STORIES[s.story];
  app.innerHTML=`<div id="stage">${!t?home():s.step==="take"?take():t.v[s.step]()}</div>`;
  const f=document.getElementById("slab"); if(f)f.textContent=SLAB;
  if(focus){scrollTo(0,0);app.querySelector("h1,h2").focus({preventScroll:true})}
}
const fromHash=()=>{const k=location.hash.slice(1);return Object.hasOwn(STORIES,k)?k:""};
addEventListener("hashchange",()=>{const k=fromHash();if(k!==s.story){s={story:k,step:"start"};show(true)}});
app.addEventListener("click",async e=>{
  const link=e.target.closest(".shelf a");
  if(link){
    // Quarto's smooth scrolling intercepts these story routes.
    e.preventDefault();
    location.hash=link.hash;
    return;
  }
  const b=e.target.closest("button"); if(!b)return;
  if(b.id==="copy"){
    try{await navigator.clipboard.writeText(SLAB);b.textContent="Copied"}
    catch{const r=document.createRange();r.selectNodeContents(document.getElementById("slab"));const g=getSelection();g.removeAllRanges();g.addRange(r);b.textContent="Selected. Now copy it."}
    return;
  }
  const to=b.dataset.to;
  if(to==="next"){location.hash=ORDER[ORDER.indexOf(s.story)+1]||"all";return}
  s.step=to;show(true);
});
s.story=fromHash();
show(false);
}
