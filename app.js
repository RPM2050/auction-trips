// Auction Trips: one template for every destination. Trip details live in trips/<city>.js.
{
const $=i=>document.getElementById(i),esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const get=(k,d)=>{try{return JSON.parse(localStorage.getItem(k))??d}catch(e){return d}},put=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}};
const calm=()=>matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth',H=36e5,NEAR=24*H; // leaving within a day: today's road reports count
const FEED='https://raw.githubusercontent.com/RPM2050/auction-trips/data/roads.json',NWS='https://api.weather.gov/';
const OK=['Looks good','Be careful','Wait'],tag=(v,t)=>`<span class="t${v==null?'':' v'+v}">${t}</span>`;

/* What you picked. Blank means "you choose". */
let id=get('at-trip',''),home=false,here=null,by='',day='',hour='',way='';if(!TRIPS[id])id=Object.keys(TRIPS)[0];
let T=TRIPS[id],F=null,ferr=false,hfail=false,cur=null,Z=[],RP=[];
for(const k in PLACES)PLACES[k].p=[];
const S={};for(const k in TRIPS){S[k]={live:false};TRIPS[k].wx=PLACES}
const HRS={},NAS={},HR=()=>HRS,NA=()=>NAS,A=()=>home?T.to:T.from,B=()=>home?T.from:T.to;
const nm=k=>T.wx[k].n.replace(' Pass',''),isPass=k=>!!PLACES[k].pass,climb=k=>isPass(k)&&!PLACES[k].low;
const list=a=>a.length<2?a.join(''):a.slice(0,-1).join(', ')+' and '+a.at(-1);

/* Time */
const tz=k=>PLACES[k].mtn?'America/Denver':'America/Los_Angeles',zn=k=>tz(k)==='America/Denver'?'Mountain':'Pacific';
const FM={},LP=new Map(),lp=(t,k)=>{const z=tz(k),K=z+Math.floor(t/6e4);let o=LP.get(K);if(o)return o;const f=FM[z]||(FM[z]=new Intl.DateTimeFormat('en-US',{timeZone:z,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',hourCycle:'h23',weekday:'short'}));o={};f.formatToParts(t).forEach(p=>o[p.type]=p.value);o={d:`${o.year}-${o.month}-${o.day}`,h:+o.hour,w:o.weekday};if(LP.size>2e4)LP.clear();LP.set(K,o);return o};
const ep=(d,h,k)=>{let t=Date.parse(d+'T00:00:00Z')+(h+7)*H;for(let i=0;i<2;i++){const q=lp(t,k);t+=((Date.parse(d)-Date.parse(q.d))/H+h-q.h)*H}return t};
const clk=(q,k,d)=>{const t=Math.round(q/6e5)*6e5;return new Date(t).toLocaleString('en-US',{timeZone:tz(k),...(d?{weekday:'short'}:{}),hour:'numeric',...(new Date(t).getMinutes()?{minute:'2-digit'}:{})}).replace(',','')};
const dn=(d,o)=>new Date(d+'T12:00').toLocaleDateString('en-US',o||{weekday:'short',month:'short',day:'numeric'});
const mtn=t=>new Date(t*1000).toLocaleString('en-US',{timeZone:'America/Denver',weekday:'short',hour:'numeric',minute:'2-digit'});
const dayname=(d,k)=>{const n=lp(Date.now(),k).d;return d===n?'Today':d===lp(Date.now()+864e5,k).d?'Tomorrow':dn(d,{weekday:'long'})};
const DAYS=()=>{const a=lp(Date.now(),A().k).d;return[0,1,2,3,4,5].map(i=>new Date(Date.parse(a+'T12:00:00Z')+i*24*H).toISOString().slice(0,10))};

/* Weather and chain chance */
const per=(k,d,i)=>T.wx[k].p.find(p=>p[0]===d&&p[1]===i),hrAt=(k,t)=>HR()[k]?.[Math.floor(t/H)*H];
const say=p=>p?`${p[2]}&deg;, ${esc(p[4]).toLowerCase()}, ${p[3]}% chance${p[5]?`. ${/inch/.test(p[5])?esc(p[5])[0].toUpperCase()+esc(p[5]).slice(1)+' possible':''}`:''}`:'';
const r1=(k,t)=>{const e=hrAt(k,t),q=lp(t,k),dayt=q.h>=6&&q.h<18,pd=q.h<6?lp(t-12*H,k).d:q.d,p=per(k,pd,dayt?1:0);if(!e&&!p)return null;const D=e?e[0]:p[2],P=e?e[1]:p[3],s=e?e[2]:p[4];if(/freez.*(rain|drizzle)|ice|sleet/i.test(s)&&P>=30)return 2;if(!/snow|wintry/i.test(s)||P<30||D>34)return 0;const n=(p?.[5].match(/\d+/g)||[]).map(Number);return isPass(k)&&P>=55&&!/less than/.test(p?.[5]||'')&&Math.max(0,...n)>=2?2:1};
const risk=(k,t)=>{const a=[0,1,2,3].map(i=>r1(k,t-i*H));return a[0]==null?null:Math.max(...a.map(x=>x||0))};
const CH=['low','possible','likely','required now','closed now'];

/* State road reports */
const old=(o,h)=>!o||Date.now()/1000-o.got>h*3600;
const MW={dry:'dry',wet:'wet',icy:'icy',reduced_vis:'poor visibility',season_closed:'closed for the season'},nice=v=>v.split(',').map(x=>MW[x]||x.replace(/_/g,' ')).join(', ');
const RL=['Good','','Slick spots','Slick','Closed'],RV=l=>l>=3?2:l?1:0,rlev=t=>/closed/i.test(t)?4:/patches|in places|in spots/i.test(t)&&!/black|chains required/i.test(t)?2:/\b(ice|icy)|icy_|black_ice|compact|snow_covered|snow covered|snow_packed|chains required/i.test(t)?3:/snow|slush|frost|reduced_vis|slick/i.test(t)?2:0;
const PN={snoqualmie:'Snoqualmie Pass',white:'White Pass',manastash:'Manastash Ridge',blewett:'Blewett Pass',stevens:'Stevens Pass'},HN={'090':'I-90','018':'Highway 18','005':'I-5','012':'US 12','082':'I-82','395':'US 395'};
const rule=p=>{const r=p.rules.map(q=>q[1]).join(' ');return/closed/i.test(r)?4:/chains required/i.test(r)?3:0};
const on=(k,a)=>{const g=T.routes[k].wa[a[1]];return g&&a[2]>=g[0]&&a[2]<=g[1]};
const mtr=k=>(T.routes[k].mt||[]).map(n=>F?.mt?.roads.find(q=>q[0]===n)).filter(Boolean),bare=n=>n.replace(/^(US \d+, |I-\d+, |Highway \d+, )/,'').replace(/^near /,'');
const NRM={},spotOn=(k,a,o)=>{const K=id+k+a+','+o;return NRM[K]||(NRM[K]=snap(k,[a,o]))};
const idr=k=>(F?.id?.roads||[]).map(q=>{const m=q[6].map(p=>spotOn(k,p[0],p[1]));return m.filter(x=>x[0]<5).length>=Math.max(1,m.length*.6)?[q,m.map(x=>x[1]).sort((a,b)=>a-b)[m.length>>1]]:null}).filter(Boolean).sort((a,b)=>a[1]-b[1]);
const IDN={},idrows=k=>{const K=id+k+(F?.id?.got||0);return IDN[K]||(IDN[K]=idr(k))};
const hw=n=>String(n||'').replace(/^(ID|SH)-/,'Highway ').replace(/^US-/,'US '),idname=q=>`${hw(q[1])}, ${q[2].replace(/\s*(from )?MP \d.*$/,'').replace(/\//g,' to ')||'Idaho'}`,idsay=q=>[q[3],q[4]].filter(Boolean).join('. '),idlev=q=>rlev(q[3]+' '+q[4]);
const onroad=(k,n)=>{const m=String(n).match(/(?:I|US|MT|ID|SH|Highway)[- ]?(\d+)/);return!m||new RegExp('\\b'+m[1]+'\\b').test(T.routes[k].seg.join(' '))};
const evs=k=>[...(F?.mt?.events||[]).filter(e=>e[5]!=null&&onroad(k,e[2])&&!/until further notice\W+watch for|animals until|animals around/i.test(e[3])&&spotOn(k,e[5],e[6])[0]<4).map(e=>({n:e[2],t:e[1],x:e[3],v:/clos|crash|incident|accident/i.test(e[1]+e[3])?2:1,s:'Montana',m:spotOn(k,e[5],e[6])[1],ll:[e[5],e[6]],u:e[4]})),...(F?.id?.events||[]).filter(e=>onroad(k,e[1])&&spotOn(k,e[7],e[8])[0]<4&&!(e[2]==='roadwork'&&e[5]>Date.now()/1000+6e5)).map(e=>({n:hw(e[1])+', Idaho',t:{roadwork:'Roadwork',closures:'Closure',accidentsAndIncidents:'Crash or incident'}[e[2]]||e[2].replace(/([a-z])([A-Z])/g,'$1 $2')||'Notice',x:e[3],v:e[9]||/closure|accident/i.test(e[2])?2:1,s:'Idaho 511',m:spotOn(k,e[7],e[8])[1],ll:[e[7],e[8]],u:e[4],a:e[5],z:e[6]}))].sort((a,b)=>(b.v-a.v)||(a.m-b.m));
const road=(k,st,s0)=>{const ahead=q=>!st||st.some(z=>z[0]===q),on2=a=>{if(!on(k,a)||!st||!a[8])return on(k,a);const m=snap(k,[+a[8],+a[9]])[1];return home?T.routes[k].mi-m>s0-3:m>s0-3},mt=F?.mt&&!old(F.mt,3)?F.mt:null,wa=F?.wa&&!old(F.wa,3)?F.wa:null,ido=F?.id&&!old(F.id,3)?F.id:null,hasI=/ID/.test(T.has),hasW=/WA/.test(T.has),b=[];
if(mt&&(!st||st.some(z=>PLACES[z[0]].mt)))mtr(k).forEach(q=>b.push([bare(q[0]),rlev(q[1])]));
if(ido)idrows(k).filter(([q,m])=>!st||(home?T.routes[k].mi-m>s0-5:m>s0-5)).forEach(([q])=>b.push([q[2].replace(/\s*(from )?MP \d.*$/,'').replace(/\//g,' to '),idlev(q)]));
if(wa){T.routes[k].wapass.filter(ahead).forEach(p=>{const q=wa.passes[p];if(q)b.push([PN[p]||p,Math.max(rlev(q.road),rule(q))])});wa.alerts.filter(a=>/road report/i.test(a[4])&&on2(a)).forEach(a=>b.push([(HN[a[1]]||a[1])+' milepost '+Math.round(a[2]),rlev(a[5])]))}
if(home)b.reverse();const got=[mt,hasW&&wa,hasI&&ido].filter(Boolean),max=Math.max(0,...b.map(x=>x[1]));return{ok:!!(mt&&(wa||!hasW)&&(ido||!hasI)),max,bad:b.filter(x=>x[1]===max&&max).map(x=>x[0]),n:b.filter(x=>x[1]>=3).length,t:got.length?Math.min(...got.map(x=>x.got)):0}};
const names=a=>esc(a.length>3?a.slice(0,3).join(', ')+` and ${a.length-3} more`:a.join(', '));
const stopRoad=k=>{const m=PLACES[k].mt&&F?.mt&&!old(F.mt,3)&&F.mt.roads.find(q=>q[0]===PLACES[k].mt);if(m)return[RV(rlev(m[1])),nice(m[1]),F.mt.got];const p=F?.wa&&!old(F.wa,3)&&F.wa.passes[k];if(!p&&F?.id&&!old(F.id,3)){const ll=PLACES[k].ll,a=idrows(rt()).map(([q])=>[Math.min(...q[6].map(z=>dist(z,ll))),q]).filter(q=>q[0]<9).sort((x,y)=>x[0]-y[0])[0];if(a)return[RV(idlev(a[1])),idsay(a[1]).toLowerCase(),a[1][5]||F.id.got]}return p?[RV(Math.max(rlev(p.road),rule(p))),p.road.replace(/\.$/,'').toLowerCase(),p.t]:null};

/* Working out a drive */
const dist=(a,b)=>{const x=(b[1]-a[1])*Math.cos((a[0]+b[0])*Math.PI/360),y=b[0]-a[0];return Math.hypot(x,y)*69.1},PT={};
const geo=k=>PT[id+k]||(PT[id+k]=(()=>{const[w,n,span]=T.box,K=T.W/span,m=a=>Math.log(Math.tan(Math.PI/4+a*Math.PI/360))*180/Math.PI,N=m(n),p=T.routes[k].d.slice(1).split('L').map(q=>{const[x,y]=q.split(',').map(Number);return[(Math.atan(Math.exp((N-y/K)*Math.PI/180))*360/Math.PI)-90,x/K+w]}),c=[0];for(let i=1;i<p.length;i++)c.push(c[i-1]+dist(p[i-1],p[i]));return{p,c}})());
const snap=(k,q)=>{const{p,c}=geo(k);let b=[1e9,0];for(let i=1;i<p.length;i++)for(let j=0;j<=10;j++){const f=j/10,z=[p[i-1][0]+f*(p[i][0]-p[i-1][0]),p[i-1][1]+f*(p[i][1]-p[i-1][1])],d=dist(z,q);if(d<b[0])b=[d,c[i-1]+f*(c[i]-c[i-1])]}return[b[0],b[1]/c.at(-1)*T.routes[k].mi]};
const stops=k=>{const r=T.routes[k];return home?r.st.map(([q,m])=>[q,r.mi-m]).reverse():r.st};
const RM={},roadc=k=>{const K=[id,k,home,F?.made||0,Math.floor(Date.now()/6e5)].join();return RM[K]||(RM[K]=road(k))};
const trip=(k,dep,night)=>{const r=T.routes[k],fl=stops(k);let s0=0;if(here){const[o,m]=snap(k,here);if(o>15)return null;s0=home?r.mi-m:m}
const mph=r.mi/r.hr,st=[];let add=0,sl=null,sm=0;
for(const[q,m]of fl){if(m<s0-3&&q!==fl.at(-1)[0])continue;const h=Math.max(0,m-s0)/mph,t=dep+(h+Math.floor(h/3)*.5)*H+add;if(night&&q===r.sleep&&m>s0+60){sl=[q,t];sm=m;const z=lp(t,q);let n=ep(z.d,8,q);if(n<t+7*H)n=ep(lp(n+24*H,q).d,8,q);add+=n-t}st.push([q,t,risk(q,t),m])}
if(night&&!sl)return null;
const now=Date.now();let R=st.map(([q,t,x])=>{const w=F?.wa?.passes[q];if(w&&t-now<4*H&&t>now-H&&!old(F.wa,3)){const z=rule(w);if(z)return z}return x});const known=R.every(x=>x!=null),slick=[];R=R.map((x,i)=>{if(x&&x<3&&!isPass(st[i][0])){slick.push(st[i][0]);return 0}return x||0});
const end=st.at(-1)[1],max=Math.max(...R),sum=R.reduce((a,b)=>a+b,0),rush=st.filter(([q,t])=>PLACES[q].metro&&(z=>!/S/.test(z.w[0])&&((z.h>=6&&z.h<9)||(z.h>=15&&z.h<19)))(lp(t,q))).map(x=>x[0]);
const dark=st.filter(([q,t])=>isPass(q)&&(z=>z.h<8||z.h>=16)(lp(t,q))).length,ref=T.to.k,n=t=>{const h=lp(t,ref).h;return h>=22||h<4},late=n(end)||n(dep)||(!sl&&end-dep>8*H&&lp(end,ref).d!==lp(dep,ref).d)||!!(sl&&n(sl[1]));
const left=Math.round(r.mi-s0),dr=(r.mi-s0)/mph,b=sl?(r.mi-sm)/mph:0,a=dr-b,long=Math.max(a,b),rd=dep-now<NEAR?(here?road(k,st,s0):roadc(k)):null,later=!rd&&dep-now<72*H?roadc(k):null,fog=st.filter(([q,t])=>/freezing fog|dense fog/i.test(hrAt(q,t)?.[2]||'')).map(q=>q[0]),climbs=st.filter(q=>climb(q[0])).length,wind=st.map(([q,t])=>[q,hrAt(q,t)?.[3]||0]).filter(q=>q[1]>=30),blow=Math.max(0,...wind.map(q=>q[1]));
return{k,dep,st,R,max,sum,known,end,sl,rush,dark,left,dr,a,b,slick,late,rd,later,fog,wind,
S:max*100+sum*40+slick.length*10+dark*12+fog.length*15+climbs*5+(r.extra||0)+Math.max(0,long-8)*10+(late?1000:0)+(known?0:30)+(rd?(dep-now<6*H?[0,0,30,120,400]:[0,0,20,60,400])[rd.max]+(rd.t?0:40):0)+rush.length*6+(later?[0,0,8,30,100][later.max]:0)+wind.length*15+(blow>=45?120:0)+left/25,
v:max>=2||late||(rd?.max>=3&&(dep-now<6*H||rd.max===4))||blow>=45?2:max===1||later?.max>=3||(rd&&(rd.max||!rd.t))||slick.length>2||fog.length||wind.length||long>10||!known?1:0}};
const sorted=a=>a.sort((x,y)=>x.S-y.S||x.dep-y.dep);
const good=()=>Object.keys(T.routes).filter(k=>T.routes[k].trailer);
const hoursFor=d=>{const a=[];for(let h=4;h<=20;h++){const t=ep(d,h,A().k);if(t>Date.now())a.push([h,t])}return a};
const combos=(ks,ts)=>ts.flatMap(t=>ks.flatMap(k=>[false,true].map(n=>trip(k,t,n)))).filter(Boolean);
const dayOf=z=>lp(z.dep,A().k).d;
const solve=()=>{const ks=way&&!good().includes(way)?[...good(),way]:good();let pool;
if(here||day==='now')pool=combos(ks,[Date.now()]);
else{pool=combos(ks,DAYS().slice(0,5).flatMap(d=>hoursFor(d).filter(([h])=>h>=6&&h<=14).map(x=>x[1])));if(day&&hour!=='')pool=pool.filter(z=>dayOf(z)!==day).concat(combos(ks,[ep(day,+hour,A().k)]))}
const dl=by?ep(by,8,B().k):Infinity;Z=sorted(pool.filter(z=>z.end<=dl));
RP=Z.filter(z=>way?z.k===way:T.routes[z.k].trailer);cur=RP.find(z=>!day||here||day==='now'||dayOf(z)===day)||null};
const rt=()=>cur?.k||way||good()[0];

/* The form at the top */
const opts=(el,a,v)=>{const h=a.map(([k,l])=>`<option value="${esc(k)}">${l}</option>`).join('');if(el.dataset.h!==h){el.innerHTML=h;el.dataset.h=h}el.value=v};
const form=()=>{const o=Object.keys(TRIPS),n=[...o.map(k=>[k+'|out',`${PLACES[TRIPS[k].from.k].n} to ${TRIPS[k].name}`]),...o.map(k=>[k+'|home',`${TRIPS[k].name} to ${PLACES[TRIPS[k].from.k].n}`])];
opts($('f-trip'),n,id+(home?'|home':'|out'));$('h1').textContent=home?`${T.name} to ${T.wx[T.from.k].n}`:`${T.wx[T.from.k].n} to ${T.name}`;
const ds=DAYS();if(by&&!ds.includes(by))by='';if(day&&day!=='now'&&!ds.includes(day))day=hour='';
opts($('f-by'),[['','Any day'],...ds.slice(1).map(d=>[d,dn(d)])],by);
opts($('f-day'),[['','Best day'],['now','Leave now'],['here','I\u2019m on the road'],...ds.filter(d=>hoursFor(d).length).map(d=>[d,dn(d)])],here?'here':day);
const t=day&&day!=='now'&&!here;$('l-hr').hidden=!t||view!=='drive';if(t)opts($('f-hr'),[['','Best time'],...hoursFor(day).map(([h])=>[h,(h%12||12)+(h<12?' AM':' PM')])],hour);
opts($('f-rt'),[['',way||!cur||t?'Safest route':'Safest: '+T.routes[cur.k].name],...Object.keys(T.routes).map(k=>[k,T.routes[k].name])],way);
$('l-rt').style.gridColumn=$('l-hr').hidden?'1/-1':'';
$('form').hidden=view==='pack';$('l-by').hidden=$('l-day').hidden=view!=='drive'};
const change=()=>{solve();draw();more()};
$('f-trip').onchange=e=>{const[k,d]=e.target.value.split('|');const sw=k!==id;id=k;T=TRIPS[k];put('at-trip',k);home=d==='home';if(here)unhere();day=hour='';if(sw){way='';by=get('at-by2-'+id,'')}change();if(sw)load()};
$('f-by').onchange=e=>{by=e.target.value;put('at-by2-'+id,by);change()};
$('f-day').onchange=e=>{const v=e.target.value;hour='';if(v==='here')return where();if(here)unhere();day=v;change()};
$('f-hr').onchange=e=>{hour=e.target.value;change()};$('f-rt').onchange=e=>{way=e.target.value;change()};
by=get('at-by2-'+id,'');
const note=t=>{$('loc').textContent=t;$('loc').hidden=!t},unhere=()=>{here=null;note('')};
const where=()=>{const no=t=>{note(t);form()};if(!navigator.geolocation)return no('This phone won\u2019t share a location here.');note('Finding you\u2026');navigator.geolocation.getCurrentPosition(p=>{here=[p.coords.latitude,p.coords.longitude];day='';let n=['',1e9];for(const k in T.wx){const d=dist(T.wx[k].ll,here);if(d<n[1])n=[T.wx[k].n,d]}note(`You\u2019re about ${Math.round(n[1])} miles from ${n[0]}. Your location stays on this phone unless you open Google Maps.`);change()},()=>no('Couldn\u2019t get your location. Check that your browser is allowed to use it in your phone\u2019s settings.'),{enableHighAccuracy:true,timeout:15000,maximumAge:0})};

/* Drive tab */
const gmap=k=>{const r=T.routes[k],v=home?r.gm.slice().reverse():r.gm;return'https://www.google.com/maps/dir/?api=1&travelmode=driving'+(here?'':'&origin='+encodeURIComponent(A().place))+'&destination='+encodeURIComponent(B().place)+'&waypoints='+encodeURIComponent((here&&cur?v.filter(w=>{const t=w.split(',')[0].replace('Kennewick','Tri-Cities');return cur.st.slice(1,-1).some(q=>PLACES[q[0]].n===t)}):v).join('|'))};
const hrs=x=>Math.round(x)+(Math.round(x)===1?' hour':' hours'),auto=()=>!day&&!way&&!here;
const reasons=z=>{const w=[],r=T.routes[z.k],oth=good().filter(k=>k!==z.k).map(k=>Z.find(q=>q.k===k&&(here||day==='now'||dayOf(q)===dayOf(z)))).filter(Boolean),worse=(r.trailer?oth:[]).filter(q=>q.max>z.max||(q.max===z.max&&q.sum>z.sum)),mt=z.st.filter(q=>climb(q[0]));
if(!r.trailer)w.push('<b>Hard with a trailer in winter.</b> '+r.note);else if(!r.why&&r.extra)w.push(r.note);
if(z.rd)w.push(z.rd.max>=3?`<b>The road is ${RL[z.rd.max].toLowerCase()} right now</b> near ${names(z.rd.bad)}. If it still says that when you leave, wait.`:z.rd.max?`<b>Slick spots right now</b> near ${names(z.rd.bad)}.`:z.rd.ok?'Roads are bare or wet right now where the states report them.':'<b>No current road report.</b> Dial 511 before you go.');
if(z.later?.max>=2)w.push(`${z.later.max>=3?`<b>Today it&rsquo;s ${RL[z.later.max].toLowerCase()}</b>`:'<b>Today there are slick spots</b>'} near ${names(z.later.bad)}. That could change before you leave.`);
if(z.late)w.push('<b>You&rsquo;d be driving late into the night.</b> Pick another day or time.');
if(z.max>=2)w.push(`<b>Chains look ${z.max===2?'likely':'required, or it&rsquo;s closed,'}</b> at ${list(z.st.filter((_,i)=>z.R[i]>=2).map(q=>nm(q[0])))}.`);
if(r.why&&r.trailer)w.push(r.why);
if(z.max<2&&mt.length&&z.known)w.push(`${list(mt.map(q=>nm(q[0])))} ${z.max?'could get light snow':mt.length>1?'have no snow in the forecast':'has no snow in the forecast'} when you&rsquo;d cross${z.dark?'':', in daylight'}. Check the road there for leftover snow.`);
if(worse.length)[[q=>q.max>=2,'Chains look likely on '],[q=>q.max<2,'More snow is forecast on ']].forEach(([f,t])=>{const g=worse.filter(f);if(g.length)w.push(t+list(g.map(q=>T.routes[q.k].name))+'.')});
if(z.sl)w.push(`It splits the drive into about ${hrs(z.a)} and ${hrs(z.b)}, so you&rsquo;re not towing tired.`);else if(z.dr>9)w.push(`It&rsquo;s a long day, about ${hrs(z.dr)} of driving. Stop if you get tired.`);
const sh=oth.filter(q=>q.left<z.left-30).sort((a,b)=>b.left-a.left)[0];if(sh&&!way)w.push(`It&rsquo;s ${z.left-sh.left} miles longer than ${T.routes[sh.k].name}, ${sh.max>z.max||sh.sum>z.sum||(sh.rd?.max||0)>(z.rd?.max||0)?'and worth it':'but an easier road with a trailer'}.`);
if(z.slick.length)w.push(`Watch for slick spots near ${list(z.slick.map(nm).slice(0,3))}.`);if(z.fog.length)w.push(`Freezing fog is in the forecast near ${list(z.fog.map(nm).slice(0,3))}.`);
if(z.wind.length)w.push(`<b>Strong wind</b> near ${list(z.wind.slice(0,3).map(q=>`${nm(q[0])} (${q[1]} mph)`))}. Hard on a trailer.`);if(z.rush.length)w.push(`You&rsquo;d hit ${list(z.rush.map(nm))} at rush hour.`);if(!z.known)w.push('The forecast doesn&rsquo;t reach every stop yet.');
if(z.dep-Date.now()>6*H)w.push('<b>Look here again the morning you leave.</b> Road reports only cover right now.');return w};
const answer=()=>{const a=$('ans'),ready=good().flatMap(k=>stops(k).map(q=>q[0])).filter(k=>!HR()[k]).length<4,show=['s-why','s-steps'],back='<button class="b" type="button" id="back">Go back to the safest pick</button>';
show.forEach(s=>$(s).hidden=!cur||!ready);
if(!ready){a.innerHTML=hfail?'<p>The hourly forecast didn&rsquo;t load, so I can&rsquo;t pick a safe route. Check your signal, then reload.</p>':'<p>Checking the forecast and roads for every route.</p>';return}
if(!cur){a.innerHTML=`${tag(2,'Wait')}<div class="big">${here?'You&rsquo;re off these routes':'That won&rsquo;t work'}</div><p>${here?'You&rsquo;re more than 15 miles from '+(way?'that route':'all of them')+', so I can&rsquo;t place you.':by?'No daytime drive with those choices gets you there by '+dn(by,{weekday:'long'})+' at 8 AM.':'It&rsquo;s too late to leave then.'}</p>${day||way||here?back:'<p style="margin-top:8px">Pick a later day under &ldquo;Be there by 8 AM,&rdquo; and call ahead.</p>'}`}
else{const z=cur,r=T.routes[z.k],A1=A().k,B1=B().k;
a.innerHTML=`${tag(z.v,(auto()?'Safest pick: ':here?'From where you are: ':'Your pick: ')+OK[z.v].toLowerCase())}<div class="big">${r.name}</div><p>${r.via}</p><dl>${here?'':`<dt>Leave</dt><dd>${dayname(dayOf(z),A1)}, ${clk(z.dep,A1)}</dd>`}${z.sl?`<dt>Sleep</dt><dd>${T.wx[z.sl[0]].n}, about ${clk(z.sl[1],z.sl[0])}.<br>Go on at 8 AM.</dd>`:''}<dt>Arrive</dt><dd>${clk(z.end,B1,1)} ${zn(B1)} time</dd><dt>Drive</dt><dd>${z.left} miles, ${hrs(z.dr)}, about $${Math.round(z.left*T.fuel/5)*5} in fuel</dd></dl><a class="b gold" href="${gmap(z.k)}">Directions and live traffic</a>${by||here?'':'<p style="margin-top:14px"><b>Have a pickup or auction time?</b> Set &ldquo;Be there by 8 AM&rdquo; above and this will plan around it.</p>'}${auto()?'':back}`;
$('why').innerHTML=reasons(z).slice(0,6).map(q=>`<li>${q}</li>`).join('')}
if($('back'))$('back').onclick=()=>{day=hour=way='';if(here)unhere();change();scrollTo({top:0,behavior:calm()})}};
/* One reading for a stop: forecast when you'd be there, plus the road if you're leaving soon */
const reading=(k,t,near)=>{const x=t==null?null:risk(k,t),e=t==null?null:hrAt(k,t),p=t==null?null:per(k,lp(t,k).d,lp(t,k).h>=6&&lp(t,k).h<18?1:0),rr=near?stopRoad(k):null,fog=/freezing fog|dense fog/i.test(e?.[2]||'');
let v=x==null?null:isPass(k)?Math.min(2,x):Math.min(1,x),w=[];if(rr&&rr[0]){v=Math.max(v||0,rr[0]);w.push('Road now: '+esc(rr[1]))}if(x)w.push(isPass(k)?'Chains '+CH[x]:'Slick spots possible');if(fog){v=Math.max(v||0,1);w.push('Freezing fog')}if(e?.[3]>=30){v=Math.max(v||0,e[3]>=45?2:1);w.push(`Wind ${e[3]} mph`)}
return{v,w,wx:e?`${e[0]}&deg;, ${esc(e[2]).toLowerCase()}`:p?`${p[2]}&deg;, ${esc(p[4]).toLowerCase()}`:'No forecast this far out'}};
const steps=()=>{if(!cur)return;const z=cur,r=T.routes[z.k],fl=stops(z.k).map(q=>q[0]),sg=home?r.seg.slice().reverse():r.seg,near=z.dep-Date.now()<NEAR;let dd='';
$('steps').innerHTML=z.st.map(([k,t,,m],i)=>{const q=reading(k,t,near),j=fl.indexOf(k),d=lp(t,k).d,nd=d!==dd&&dd;dd=d;const pm=i?z.st[i-1][3]:null;
return`<div>${j>0&&(i||here)?`<div class="via"><i></i><span>${sg[j-1]}${pm!=null?`, ${Math.round(m-pm)} miles`:''}</span></div>`:''}<button type="button" class="r" data-k="${k}"><b>${nd?lp(t,k).w+'<br>':''}${clk(t,k)}</b><span><strong>${T.wx[k].n}</strong><span class="sm">${q.wx}</span>${q.w.length?tag(q.v,q.w.join('. ')):''}${z.sl?.[0]===k?` ${tag(null,'Sleep here')}`:''}</span></button></div>`}).join('');
$('steps').querySelectorAll('button').forEach(b=>b.onclick=()=>place(b.dataset.k))};
const pos=([a,o])=>{const[w,n,span]=T.box,K=T.W/span,m=v=>Math.log(Math.tan(Math.PI/4+v*Math.PI/360))*180/Math.PI;return[(o-w)*K,(m(n)-m(a))*K]};
const map=()=>{const k0=rt(),st=stops(k0).map(q=>q[0]),at=Object.fromEntries((cur?.st||[]).map(q=>[q[0],q[1]])),near=cur&&cur.dep-Date.now()<NEAR,C=['#cfe0c8','#f0cf7e','#d2401c'];
$('map').setAttribute('viewBox',`0 0 ${T.W} ${T.H}`);$('map').innerHTML=T.states.map(s=>`<path class="land" d="${s}"/>`).join('')+Object.keys(T.routes).filter(k=>k!==k0).map(k=>`<path class="o" d="${T.routes[k].d}"/>`).join('')+`<path class="on" d="${T.routes[k0].d}"/>`+st.map(k=>{const w=T.wx[k],[x,y]=pos(w.ll),v=reading(k,at[k],near).v,l=T.label[k];return`<circle cx="${x}" cy="${y}" r="${l?14:9}" fill="${C[v]||'#e4e2d8'}" stroke="#1b2e25" stroke-width="4"/>${l?`<text x="${Math.min(T.W-(l[2]==='start'?0:l[2]==='end'?12:75),Math.max(l[2]==='middle'?85:12,x+l[0]))}" y="${y+l[1]}" text-anchor="${l[2]}">${nm(k)}</text>`:''}<circle class="hit" data-k="${k}" cx="${x}" cy="${y}" r="34"/>`}).join('');
$('map').querySelectorAll('.hit').forEach(h=>h.onclick=()=>place(h.dataset.k));$('key').innerHTML=OK.map((l,i)=>tag(i,l)).join('')+'<span class="sm">when you&rsquo;d be there. Tap a dot.</span>'};
const choices=()=>{const A1=A().k;$('s-days').hidden=!!here||day==='now';$('s-ways').hidden=false;
const rows=DAYS().slice(0,5).map(d=>[d,RP.find(z=>dayOf(z)===d)]).filter(([d,z])=>z||hoursFor(d).some(([h])=>h>=6&&h<=14));
$('days').innerHTML=rows.map(([d,z])=>`<button type="button" class="r" data-d="${d}" aria-pressed="${!!cur&&dayOf(cur)===d}" ${z?'':'disabled'}><b>${dn(d,{weekday:'short'})+' '+dn(d,{day:'numeric'})}</b><span>${z?`<strong>${T.routes[z.k].name}</strong><span class="sm">${clk(z.dep,A1)}${z.sl?', one night on the way':', straight through'}</span>${tag(z.v,OK[z.v])}`:'Too late to make it in time'}</span></button>`).join('');
$('days').querySelectorAll('button').forEach(b=>b.onclick=()=>{day=b.dataset.d;hour='';change();scrollTo({top:0,behavior:calm()})});
const d=cur&&!here&&day!=='now'?dayOf(cur):'';
$('ways').innerHTML=Object.keys(T.routes).map(k=>{const r=T.routes[k],z=Z.find(q=>q.k===k&&(!d||dayOf(q)===d)),n=z?.st.filter((_,i)=>z.R[i]===z.max&&z.max).map(q=>nm(q[0]));return`<button type="button" class="r full" data-r="${k}" aria-pressed="${rt()===k&&!!cur}"><span><strong>${r.name}</strong><span class="sm">${r.via}. ${r.mi} miles, ${hrs(r.hr)}.<br>Crosses ${r.crosses}.</span>${!r.trailer?tag(2,'Hard with a trailer in winter'):z?tag(z.v,OK[z.v]+(z.max?`: chains ${CH[z.max]} at ${list(n.slice(0,2))}`:z.rd?.max?`: ${RL[z.rd.max].toLowerCase()} right now`:'')):tag(null,here?'Not near you':'Won&rsquo;t make it in time')}</span></button>`}).join('');
$('ways').querySelectorAll('button').forEach(b=>b.onclick=()=>{way=b.dataset.r;change();scrollTo({top:0,behavior:calm()})})};

/* Sheets: everything you tap opens here, and Close brings you back to the same spot */
const IMG=/jpg$|Cctv\/\d/i,allcams=()=>Object.values(CAMS).flatMap(q=>q[1]);
const shots=a=>`<div class="cg">${a.map(([n,u,s])=>`<a href="${u}"${IMG.test(u)?` data-i="${u}"`:''}><b>${n}</b><span>${s||(IMG.test(u)?'':/mdt\.mt/.test(u)?'Camera and road sensor':'Opens the state site')}</span></a>`).join('')}</div>`;
const pics=el=>el.querySelectorAll('a[data-i]').forEach(a=>{const i=document.createElement('img');i.alt='';i.loading='lazy';i.onerror=()=>{i.remove();a.querySelector('span').textContent='No picture right now. Tap to try it.'};i.src=a.dataset.i+'?t='+Math.floor(Date.now()/12e4);a.prepend(i)});
let spot='';const sheet=(t,h)=>{$('sht').textContent=t;$('shb').innerHTML=h;pics($('shb'));if(!$('sheet').open){$('sheet').showModal();document.body.style.overflow='hidden'}$('sheet').querySelector('.in').scrollTop=0};
const para=x=>esc(x).split(/\n\s*\n/).map(q=>`<p>${q.replace(/\n/g,' ')}</p>`).join('');
const bar=k=>{const t0=Math.ceil(Date.now()/H)*H,c=[...Array(120)].map((_,i)=>[t0+i*H,risk(k,t0+i*H)]).filter(x=>x[1]!=null);if(!c.length)return'';let s=c.findIndex(x=>!x[1]),e=s;while(e<c.length&&e>=0&&!c[e][1])e++;const seg=[];c.forEach(([t])=>{const d=lp(t,k).w;seg.at(-1)?.[0]===d?seg.at(-1)[1]++:seg.push([d,1])});const f=t=>clk(t,k,1)+' '+zn(k);
return`<div class="bar" role="img" aria-label="Chain chance by hour">${c.map(([t,x],i)=>`<i class="c${x}${i&&lp(t,k).h===0?' m':''}"></i>`).join('')}</div><div class="dl">${seg.map(([d,n])=>`<span style="flex:${n}">${n>8?d:''}</span>`).join('')}</div><p class="sm">${s<0?'No low stretch in the next five days.':`Next low stretch: ${s?f(c[s][0]):'now'} ${e>=c.length?'on, as far as the forecast goes':'to '+f(c[e][0])}.`}</p>`};
const place=async k=>{spot=k;placed();if(!HR()[k]){await hr1(id,k);if(spot===k&&$('sheet').open)placed()}};
const placed=()=>{const k=spot,w=T.wx[k],p=F?.wa?.passes[k],rr=stopRoad(k),all=allcams(),cam=PLACES[k].cams.map(n=>all.find(q=>q[0]===n)).filter(Boolean),at=cur?.st.find(q=>q[0]===k),t0=Math.floor(Date.now()/H)*H,h=[...Array(16)].map((_,i)=>[t0+i*3*H,HR()[k]?.[t0+i*3*H]]).filter(x=>x[1]);
const q=at&&reading(k,at[1],false);
sheet(w.n,`${at?`<p><b>You&rsquo;d be here ${clk(at[1],k,1)}.</b> ${q.wx}. ${q.w.length?tag(q.v,q.w.join('. ')):''}</p>`:''}<h3${at?'':' style="margin-top:0"'}>Road now</h3><p style="margin-top:8px">${rr?`${tag(rr[0],esc(rr[1]).replace(/^./,c=>c.toUpperCase()))}</p><p class="sm">${p&&!PLACES[k].mt?`${esc([...new Set(p.rules.map(z=>z[1]))].join(' / ')).replace(/\.$/,'')}. ${esc(p.sky).replace(/\.$/,'')}. `:''}Reported ${mtn(rr[2])}, Montana time.`:'No state report for this spot in the app. Check the cameras, or dial 511.'}</p>`
+(NA()[k]||[]).map(a=>`<h3>${esc(a[0])}</h3>${para((a[3]||'')+(a[4]?'\n\n'+a[4]:''))}`).join('')+(cam.length?'<h3>Cameras</h3>'+shots(cam):'')+(isPass(k)?`<h3>Best time to cross</h3>${bar(k)}`:'')
+'<h3>Forecast</h3>'+(h.length?`<div class="hr" tabindex="0" role="group" aria-label="Forecast every three hours">${h.map(([t,e])=>{const c=isPass(k)?risk(k,t):null;return`<div>${clk(t,k,1)}<b>${Number(e[0])}&deg;</b>${esc(e[2])}, ${Number(e[1])}%${c!=null?`<br><span class="t v${Math.min(2,c)}" style="margin-top:6px">Chains ${CH[c]}</span>`:''}</div>`}).join('')}</div><p class="sm">${zn(k)} time.</p>`:'')
+`<div class="rows">${DAYS().slice(0,5).map(d=>{const a=per(k,d,1),b=per(k,d,0);return a||b?`<div class="r no"><b>${dn(d,{weekday:'short'})+' '+dn(d,{day:'numeric'})}</b><span class="sm">${a?`Day: ${say(a)}`:''}${a&&b?'<br>':''}${b?`Night: ${say(b)}`:''}</span></div>`:''}).join('')}</div>`)};
let camu='';const camload=()=>{const i=$('cami');i.hidden=true;$('camp').textContent='Loading\u2026';i.onload=()=>{i.hidden=false;$('camp').textContent=''};i.onerror=()=>{$('camp').textContent='No picture right now. Tap Refresh to try again.'};i.src=camu+'?t='+Date.now()};
document.addEventListener('click',e=>{const x=e.target.closest('[data-x]');if(x)return x.closest('dialog').close();const a=e.target.closest('a[href^="http"]');if(!a)return;if(a.dataset.i){e.preventDefault();camu=a.dataset.i;const n=a.querySelector('b').textContent;$('camt').textContent=n;$('cami').alt='Latest picture from '+n;$('cam').showModal();document.body.style.overflow='hidden';camload()}else{a.target='_blank';a.rel='noopener'}},true);
$('camr').onclick=camload;['cam','sheet'].forEach(i=>$(i).onclose=()=>{if(i==='cam')$('cami').removeAttribute('src');else spot='';if(!document.querySelector('dialog[open]'))document.body.style.overflow=''});

/* Roads tab */
const nearCams=(rd,mp)=>allcams().map(([n,u])=>{const q=u.match(/\/(\d{3})vc(\d{5})/i)||u.match(/wsdot_(\d{3})_(\d{5})/);return q&&q[1]===rd?[n,u,Math.abs(q[2]/100-mp)]:null}).filter((q,i,a)=>q&&q[2]<=15&&a.findIndex(z=>z&&z[1]===q[1])===i).sort((a,b)=>a[2]-b[2]).slice(0,2).map(([n,u,d])=>[n,u,d<1?'Right there':'About '+Math.round(d)+(Math.round(d)===1?' mile':' miles')+' away']);
const day2=t=>new Date(t*1000).toLocaleString('en-US',{timeZone:'America/Denver',month:'short',day:'numeric',...(Math.abs(t*1000-Date.now())>6048e5?{year:'numeric'}:{hour:'numeric',minute:'2-digit'})}),short=x=>x.length>125?x.slice(0,120).replace(/\s+\S*$/,'')+'\u2026':x;
const inc=a=>{const c=nearCams(a[1],a[2]);return para(a[5]+(a[10]&&a[10]!==a[5]?'\n\n'+a[10]:''))+`<p class="sm">${a[7]?(a[7]*1000>Date.now()?'Starts ':'Started ')+day2(a[7])+'. ':''}${a[6]?'Last updated '+day2(a[6])+'. ':''}${a[11]?'Expected to end '+day2(a[11])+'. ':''}Washington State DOT.</p>${a[8]?`<p><a class="b" href="https://www.google.com/maps/search/?api=1&query=${Number(a[8])},${Number(a[9])}">See it on the map</a></p>`:''}${c.length?'<h3>Nearest cameras</h3>'+shots(c):''}`};
const roads=()=>{const k=rt(),r=T.routes[k],wa=F?.wa,mt=F?.mt,o=[],add=(n,v,t,x,f)=>o.push([n,v,t,x,f]),now=Date.now()/1000,m=mtr(k);
const seen={};stops(k).forEach(([q])=>(NA()[q]||[]).forEach(a=>(seen[a[0]+a[2]]=seen[a[0]+a[2]]||[a,[]])[1].push(q)));
if(m.length){const g=m.map(q=>[q,rlev(q[1])]),L=Math.max(...g.map(q=>q[1])),b=g.filter(q=>q[1]===L);add('Montana roads',RV(L),L?RL[L]:'Bare or wet',(L?'Near '+names(b.map(q=>bare(q[0][0]))):'Every stretch on this route')+'. '+mtn(mt.got)+'.',()=>sheet('Montana roads',`<div class="rows">${(home?g.slice().reverse():g).map(([q,l])=>`<div class="r no full"><span><strong>${esc(q[0])}</strong>${tag(RV(l),esc(nice(q[1])).replace(/^./,c=>c.toUpperCase()))}</span></div>`).join('')}</div><p class="sm">Montana report, loaded ${mtn(mt.got)}, Montana time.</p>`))}
if(wa)r.wapass.forEach(p=>{const q=wa.passes[p];if(!q)return;const L=Math.max(rlev(q.road),rule(q)),u=[...new Set(q.rules.map(z=>z[1].replace(/\.$/,'')))];add(PN[p]||p,RV(L)||(/advised|required/i.test(u.join(' '))?1:0),esc(u.length===1?u[0]:q.rules.map(z=>z[0]+': '+z[1]).join(' ')),`${esc(q.road).replace(/\.$/,'')}${q.temp!=null?`, ${Number(q.temp)}&deg;`:''}. Posted ${mtn(q.t)}, Montana time.`,()=>place(p))});
const ir=idrows(k);if(ir.length){const g=ir.map(([q])=>[q,idlev(q)]),L=Math.max(...g.map(q=>q[1])),b=g.filter(q=>q[1]===L);add('Idaho roads',RV(L),L?RL[L]:'Bare or wet',(L?'Near '+names(b.map(q=>idname(q[0]).replace(/^[^,]*, /,''))):'Every stretch on this route')+'. '+mtn(F.id.got)+'.',()=>sheet('Idaho roads',`<div class="rows">${(home?g.slice().reverse():g).map(([q,l])=>`<div class="r no full"><span><strong>${esc(idname(q))}</strong>${tag(RV(l),esc(idsay(q)||'No report'))}</span></div>`).join('')}</div><p class="sm">From Idaho 511, loaded ${mtn(F.id.got)}, Montana time.</p>`))}
const ev=evs(k),wk=ev.filter(e=>e.t==='Roadwork');ev.filter(e=>e.t!=='Roadwork').forEach(e=>add(esc(e.n),e.v,esc(e.t),esc(short(e.x||'')),()=>sheet(e.n,`<p>${tag(e.v,esc(e.t))}</p>${para(e.x||'No more details posted.')}<p class="sm">${e.a?(e.a*1000>Date.now()?'Starts ':'Started ')+day2(e.a)+'. ':''}${e.z?'Expected to end '+day2(e.z)+'. ':''}${e.u?'Last updated '+day2(e.u)+'. ':''}${e.s}.</p><p><a class="b" href="https://www.google.com/maps/search/?api=1&query=${Number(e.ll[0])},${Number(e.ll[1])}">See it on the map</a></p>`)));
if(wk.length)add('Idaho roadwork',null,wk.length+(wk.length===1?' spot':' spots'),'Lane closures and work zones on this route.',()=>sheet('Idaho roadwork',`<div class="rows">${wk.map(e=>`<div class="r no full"><span><strong>${esc(e.n.replace(', Idaho',''))}</strong><span class="sm">${esc(e.x)}</span></span></div>`).join('')}</div><p class="sm">From Idaho 511, loaded ${mtn(F.id.got)}.</p>`));
if(wa)wa.alerts.filter(a=>on(k,a)&&a[3]!=='Low').forEach(a=>{const n=(HN[a[1]]||a[1])+' near milepost '+Math.round(a[2]);add(n,/High/.test(a[3])&&a[7]<=now+3600?2:1,(a[7]>now+3600?'Coming up: ':'')+esc(a[4]),esc(short(a[5])),()=>sheet(n,`<p>${tag(null,esc(a[4]))}</p>${inc(a)}`))});
Object.values(seen).forEach(([a,q])=>add(esc(a[0]),/Warning/.test(a[0])?2:1,'Weather Service',`${list([...new Set(q)].map(nm))}.${a[1]?' Until '+mtn(a[1])+', Montana time.':''}`,()=>sheet(a[0],(a[2]?`<p><b>${esc(a[2])}</b></p>`:'')+para(a[3]||'No more details posted.')+(a[4]?`<h3>What to do</h3>${para(a[4])}`:''))));
$('passes').innerHTML=o.map(([n,v,t,x])=>`<button type="button" class="r full"><span><strong>${n}</strong>${tag(v,t)}<span class="sm" style="margin-top:4px">${x}</span></span></button>`).join('');[...$('passes').children].forEach((b,i)=>b.onclick=o[i][4]);
const a=[];if(!F)a.push(ferr?'State road reports didn\u2019t load. Use the official links below.':'Loading state road reports.');else{[...(/WA/.test(T.has)?[['Washington',wa]]:[]),['Montana',mt],...(/ID/.test(T.has)?[['Idaho',F.id]]:[])].forEach(([n,q])=>{if(!q)a.push(n+'\u2019s report didn\u2019t load.');else if(old(q,1.5))a.push(`${n}\u2019s report is from ${mtn(q.got)}, so it may be out of date.`)});if(!a.length)a.push('State reports loaded '+mtn(Math.min(...[wa,mt,F.id].filter(Boolean).map(q=>q.got)))+', Montana time.')}$('rs').textContent=a.join(' ')+' Tap any line for details.';
const ps=stops(k).map(q=>q[0]).filter(isPass);$('s-win').hidden=!ps.length;$('win').innerHTML=ps.map(p=>`<div class="wn"><b>${PLACES[p].low||T.wx[p].n}</b>${bar(p)}</div>`).join('');
$('miss').textContent=(T.missing?T.missing+' ':'')+'Use these, or dial 511 from the road.';$('off').innerHTML=T.links.map(([n,u,b])=>`<a href="${u}"><b>${n}</b>${b}</a>`).join('')};

/* Cameras and Pack tabs */
let camk='';const cams=f=>{const k=rt(),K=id+k+home;if(!f&&K===camk)return;camk=K;let g=T.routes[k].cams.map(c=>CAMS[c]);if(home)g=g.slice().reverse().map(([n,c])=>[n,c.slice().reverse()]);$('cams').innerHTML=g.map(([n,c])=>`<h3>${n}</h3>${shots(c)}`).join('');pics($('cams'))};
$('rf').onclick=()=>cams(1);
const pack=()=>{const on=get('at-pack',{});$('chk').innerHTML=[['chains','Chains for the truck and trailer','Plus two spares if you\u2019re rated over 10,000 pounds.'],['tie','Straps, binders and ramps','Enough for the whole load.'],['tires','Tires, lights and spare','Truck and trailer.'],['warm','Blankets, food, water and a shovel','In case a pass closes with you on it.'],['maps','Maps saved offline','Long stretches have no signal.']].map(([k,b,s])=>`<li><label><input type="checkbox" data-k="${k}" ${on[k]?'checked':''}><span><b>${b}</b><span>${s}</span></span></label></li>`).join('');$('chk').onchange=e=>{const o=get('at-pack',{});o[e.target.dataset.k]=e.target.checked;put('at-pack',o)};
$('chn').innerHTML=T.chains.map(([a,b])=>`<p style="margin-top:12px"><b>${a}:</b> ${b}</p>`).join('')+`<p class="sm" style="margin-top:12px">${T.chainlinks.length?'From '+list(T.chainlinks.map(([a,u])=>`<a href="${u}">${a}</a>`))+'.':'Check each state&rsquo;s own rules on its 511 site before you go.'}</p>`};

/* Views and loading */
let view='drive';const draw=()=>{form();answer();steps();map();choices();roads();if(view==='cameras')cams();if(view==='pack')pack()};
const go=()=>{const h=location.hash.slice(1);view={drive:1,roads:1,cameras:1,pack:1}[h]?h:'drive';['drive','roads','cameras','pack'].forEach(k=>$('v-'+k).hidden=k!==view);document.querySelectorAll('nav a').forEach(a=>a.hash==='#'+view?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'));draw();scrollTo(0,0)};
addEventListener('hashchange',go);
const J=async u=>{const r=await fetch(u,{signal:AbortSignal.timeout(20000)});if(!r.ok)throw Error(r.status);return r.json()},pool=async(q,n,f)=>{q=q.slice();await Promise.all([...Array(n)].map(async()=>{while(q.length)await f(q.shift())}))};
const hr1=async(i,k)=>{for(let n=0;n<2;n++)try{const o={};(await J(NWS+'gridpoints/'+TRIPS[i].wx[k].fu+'/hourly')).properties.periods.forEach(p=>o[Date.parse(p.startTime)]=[p.temperature,p.probabilityOfPrecipitation?.value||0,p.shortForecast,Math.max(0,...(String(p.windSpeed).match(/\d+/g)||[]).map(Number))]);HRS[k]=o;return}catch(e){}};
const day1=async k=>{for(let c=0;c<3;c++)try{PLACES[k].p=(await J(NWS+'gridpoints/'+PLACES[k].fu)).properties.periods.map(p=>[p.startTime.slice(0,10),p.isDaytime?1:0,p.temperature,p.probabilityOfPrecipitation?.value||0,p.shortForecast,(p.detailedForecast.match(/accumulation of ([^.]*?)(?: possible| expected)?\./)||[])[1]||'']);return}catch(e){await new Promise(r=>setTimeout(r,1200*(c+1)))}};
const fore=async i=>{const g=TRIPS[i].routes;await pool([...new Set(Object.values(g).filter(r=>r.trailer).flatMap(r=>r.st.map(x=>x[0])))],5,day1);S[i].live=true};
const more=async()=>{const i=id,k=rt(),st=T.routes[k].st.map(q=>q[0]),h=st.filter(q=>!HRS[q]),n=st.filter(q=>!NAS[q]);if(!S[i].live||(!h.length&&!n.length))return;await Promise.all([pool(h,4,q=>hr1(i,q)),pool(st.filter(q=>!PLACES[q].p.length),3,day1),pool(n,4,async q=>{try{NAS[q]=(await J(NWS+'alerts/active?point='+TRIPS[i].wx[q].ll.join(','))).features.map(f=>[f.properties.event,Date.parse(f.properties.ends||f.properties.expires)/1000,f.properties.parameters?.NWSheadline?.[0]||'',f.properties.description||'',f.properties.instruction||'']).filter(a=>!/Coastal|Surf|Beach|Air/.test(a[0]))}catch(e){NAS[q]=null}})]);if(i===id){solve();draw()}};
let last=0;const load=async()=>{last=Date.now();const i=id;for(const k in NAS)delete NAS[k];hfail=false;const f=J(FEED+'?t='+Math.floor(Date.now()/3e5)).then(x=>{F=x;ferr=false},()=>{ferr=true}).then(()=>{if(i===id){solve();draw()}});await fore(i);if(i===id){solve();draw()}
const g=TRIPS[i].routes;await pool([...new Set(Object.keys(g).filter(k=>g[k].trailer).flatMap(k=>g[k].st.map(x=>x[0])))],5,k=>hr1(i,k));hfail=true;await f;if(i===id){solve();draw();await more()}};
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&Date.now()-last>9e5){load();if(view==='cameras')cams(1)}});
solve();go();load();
}
