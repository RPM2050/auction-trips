// Auction Trips: the drawings. Icons, road shields and the truck and trailer.
const ART=(()=>{
const P={drive:'<path d="M12 21s7-6.200 7-11.500a7 7 0 1 0-14 0C5 14.800 12 21 12 21z"/><circle cx="12" cy="9.500" r="2.500"/>',
roads:'<path d="M8 3L4 21M16 3l4 18M12 4v3M12 11v3M12 18v3"/>',
cameras:'<path d="M3 8.500A1.500 1.500 0 0 1 4.500 7H8l1.500-2.500h5L16 7h3.500A1.500 1.500 0 0 1 21 8.500v9a1.500 1.500 0 0 1-1.500 1.500h-15A1.500 1.500 0 0 1 3 17.500z"/><circle cx="12" cy="13" r="3.500"/>',
pack:'<path d="M4 6l1.500 1.500L8 5M4 12.500L5.500 14 8 11.500M4 19l1.500 1.500L8 18M12 6.500h8M12 13h8M12 19.500h8"/>',
sun:'<circle cx="12" cy="12" r="4"/><path d="M12 3v1.500M12 19.500V21M3 12h1.500M19.500 12H21M5.600 5.600l1.100 1.100M17.300 17.300l1.100 1.100M5.600 18.400l1.100-1.100M17.300 6.700l1.100-1.100"/>',
moon:'<path d="M20 14.500A8.500 8.500 0 0 1 9.500 4 8.500 8.500 0 1 0 20 14.500z"/>',
part:'<path d="M9 4v1M4 9h1M5.500 5.500l.7.7M12.500 5.500l-.7.7M6.200 10.200A3 3 0 1 1 11.500 8"/><path d="M9.500 19h8a3.500 3.500 0 0 0 .3-7 5 5 0 0 0-9.500 1.200A3 3 0 0 0 9.500 19z"/>',
cloud:'<path d="M7 18.500h10a4 4 0 0 0 .4-8 6 6 0 0 0-11.300 1.300A3.400 3.400 0 0 0 7 18.500z"/>',
rain:'<path d="M7 14.500h10a3.700 3.700 0 0 0 .4-7.300A5.700 5.700 0 0 0 6.500 8.400 3.100 3.100 0 0 0 7 14.500zM8 18l-1 2.500M12.500 18l-1 2.500M17 18l-1 2.500"/>',
snow:'<path d="M7 14h10a3.700 3.700 0 0 0 .4-7.300A5.700 5.700 0 0 0 6.500 7.900 3.100 3.100 0 0 0 7 14zM8 17.500v.1M12 17.500v.1M16 17.500v.1M10 20.500v.1M14 20.500v.1"/>',
fog:'<path d="M7 11.500h10a3.300 3.300 0 0 0 .4-6.500A5.400 5.400 0 0 0 7 5.900a2.900 2.900 0 0 0 0 5.600zM4 15.500h16M6.500 19.500h11"/>',
wind:'<path d="M3 9h11a2.700 2.700 0 1 0-2.700-2.700M3 13h15a2.700 2.700 0 1 1-2.700 2.700M3 17h7.500a2.200 2.200 0 1 1-2.200 2.200"/>',
mtn:'<path d="M2.500 19L9 7l4 7 2-3 6.500 8z"/>',bed:'<path d="M3 6v13M3 16h18v3M21 16v-3a3 3 0 0 0-3-3h-7v6"/><circle cx="7" cy="12" r="1.700"/>',
flag:'<path d="M6 21V4M6 5h12l-3 4 3 4H6"/>',clock:'<circle cx="12" cy="12" r="8.500"/><path d="M12 7v5l3.500 2"/>',cal:'<rect x="4" y="5.500" width="16" height="15" rx="2.500"/><path d="M4 10.500h16M8.500 3v4M15.500 3v4"/>',
swap:'<path d="M7 4L3.500 7.500 7 11M4 7.500h16M17 13l3.500 3.500L17 20M20 16.500H4"/>',chev:'<path d="M9 5l7 7-7 7"/>',down:'<path d="M5 9l7 7 7-7"/>',x:'<path d="M6 6l12 12M18 6L6 18"/>',nav:'<path d="M20.500 3.500L3.500 10.500l7 3 3 7z"/>',
ref:'<path d="M20 11a8 8 0 0 0-14.500-3.500L4 9.500M4 4.500v5h5M4 13a8 8 0 0 0 14.500 3.500l1.500-2M20 19.500v-5h-5"/>',call:'<path d="M5 4h4l1.500 5L8 10.500a12 12 0 0 0 5.500 5.500l1.500-2.500 5 1.500v4a1.500 1.500 0 0 1-1.500 1.500A15.500 15.500 0 0 1 3.500 5.500 1.500 1.500 0 0 1 5 4z"/>',dot:'<circle cx="12" cy="12" r="4" class="f"/>'};
const I=n=>`<svg class="i" viewBox="0 0 24 24" aria-hidden="true">${P[n]||P.dot}</svg>`;
const wx=(t,night)=>I(/snow|flurr|wintry|sleet|ice|freezing (rain|driz)/i.test(t)?'snow':/rain|shower|drizzle|storm/i.test(t)?'rain':/fog|haze|smoke/i.test(t)?'fog':/wind|breez|blust/i.test(t)&&!/cloud|sun/i.test(t)?'wind':/^(cloudy|overcast)|mostly cloudy/i.test(t)?'cloud':/partly|part /i.test(t)?'part':/sun|clear/i.test(t)?(night?'moon':'sun'):'cloud');
/* Shields in the shape drivers know: interstate, US highway, state highway */
const one=(k,n)=>{const s=n.length>2?13:17;
if(k==='I')return`<svg class="sh" viewBox="0 0 40 40" role="img" aria-label="I-${n}"><path d="M20 1.500c3.500 2.300 8.300 2.900 12.600.8 3.300 4.200 5.400 8.700 5.400 14.500C38 27.500 30.500 34.500 20 39 9.500 34.500 2 27.500 2 16.800 2 11 4.100 6.500 7.400 2.300c4.300 2.100 9.100 1.500 12.600-.8z" fill="#fff"/><path d="M20 4c3.500 1.900 7.900 2.500 11.700 1 1.900 2.500 3.200 5 3.900 7.700H4.400C5.100 10 6.400 7.500 8.300 5c3.800 1.500 8.200.9 11.700-1z" fill="#c8281d"/><path d="M4 14.700h32c.8 9.500-5.300 16.800-16 21.800C9.300 31.500 3.200 24.200 4 14.700z" fill="#1d4f9e"/><text x="20" y="28.500" text-anchor="middle" font-size="${s-1}" font-weight="800" fill="#fff">${n}</text></svg>`;
if(k==='US')return`<svg class="sh" viewBox="0 0 40 40" role="img" aria-label="US ${n}"><path d="M8.500 2c3.500 2.200 8 2.300 11.500-.5 3.500 2.800 8 2.700 11.500.5L37 8.500c-2.500 4 .8 8 .8 13C37.800 31 28 32.500 20 38.500 12 32.500 2.200 31 2.200 21.500c0-5 3.300-9 .8-13z" fill="#fff" stroke="#141d1a" stroke-width="2.500" stroke-linejoin="round"/><text x="20" y="25.500" text-anchor="middle" font-size="${s}" font-weight="800" fill="#141d1a">${n}</text></svg>`;
return`<svg class="sh" viewBox="0 0 40 40" role="img" aria-label="Highway ${n}"><rect x="2" y="4" width="36" height="32" rx="8" fill="#fff" stroke="#141d1a" stroke-width="2.500"/><text x="20" y="26" text-anchor="middle" font-size="${s}" font-weight="800" fill="#141d1a">${n}</text></svg>`};
const shields=(t,sep='')=>[...String(t).matchAll(/\b(I|US|Highway)[- ](\d+)/g)].filter((m,i,a)=>!i||a[i-1][0]!==m[0]).map(m=>one(m[1],m[2])).join(sep);
/* Truck and trailer, facing right, standing on y=0 */
const rig=`<g stroke="#0c1210" stroke-width="14" stroke-linejoin="round" paint-order="stroke"><path d="M-184-66H32v24H-184zM32-60h40v12H32z" fill="#cfd8d3"/><path d="M-156-66v-26q0-8 8-8h36v-34q0-8 8-8h36q7 0 9 7l11 35h38q8 0 8 8v26z" fill="#f28c1e"/><path d="M72-101h70v-42q0-18 18-18h42q11 0 16 10l25 50 26 7q11 3 11 14v45H72z" fill="#fff"/></g><path d="M160-146h32q6 0 9 6l19 39h-60z" fill="#9fd3e8"/><path d="M-98-134h26l10 30h-36z" fill="#ffd9a8"/><path d="M262-82h18v12h-18z" fill="#ffcc1d"/>${[-118,-58,112,238].map(x=>`<circle cx="${x}" cy="-30" r="30" fill="#0c1210"/><circle cx="${x}" cy="-30" r="13" fill="#cfd8d3"/>`).join('')}`;
return{I,wx,shields,rig}})();
