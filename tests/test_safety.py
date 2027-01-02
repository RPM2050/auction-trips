"""Safety tests. Each starts from perfect weather and dry roads, adds one fault, and checks the headline isn't green.
Most come from the independent test of January 1, 2027. Usage: python3 tests/test_safety.py"""
import sys,copy,re
from h import *
import h;h.FLAT=True
import h as hh
ROOT=HERE.parent;res=[];NOW=REAL['at'];S=NOW//1000;PT=(ROOT/'trips/places.js').read_text()
def ok(n,c,x=''):res.append(bool(c));print('PASS' if c else 'FAIL',n,'' if c else str(x)[:700])
ALL=re.findall(r'"(\w+)":\{"n"',PT);FU=lambda k:re.search(r'"%s":\{"n":"[^"]*","ll":\[([^\]]*)\],"fu":"([^"]+)"'%k,PT)
def U(k,w):
    ll,fu=FU(k).groups()
    return{'p':'/gridpoints/'+fu,'h':'/gridpoints/'+fu+'/hourly','g':'/gridpoints/'+fu.replace('/forecast',''),'a':'/alerts/active?point='+re.sub(r'\.0(?=,|$)','',ll)}[w]
def setw(d,ks,t,pop,sf,det='',which='ph'):
    for k in ks:
        for w in which:
            for q in d['wx'][U(k,w)]['properties']['periods']:q['temperature']=t;q['probabilityOfPrecipitation']={'value':pop};q['shortForecast']=sf;q['detailedForecast']=det
            
def clean():
    d=copy.deepcopy(REAL);setw(d,ALL,50,0,'Sunny')
    for k in ALL:
        d['wx'][U(k,'a')]={'features':[]};g=d['wx'][U(k,'g')]['properties']
        for v in g['windGust']['values']:v['value']=8
        for v in g['visibility']['values']:v['value']=16000
        for v in g['iceAccumulation']['values']:v['value']=0
    R=d['roads'];R['mt']['roads']=[[a,'dry'] for a,_ in R['mt']['roads']];R['mt']['events']=[]
    for p in R['wa']['passes'].values():p['road']='Bare and dry';p['rules']=[['Eastbound','No restrictions'],['Westbound','No restrictions']]
    R['wa']['alerts']=[]
    for c in('id','or','ut'):
        R[c]['events']=[]
        for q in R[c]['roads']:
            q[3]='Dry';q[4]=''
            if len(q)>7:q[7]=q[8]=''
    return d
P=lambda k='chehalis',d='2027-01-02',a=17,**o:{'i':'r1','k':k,'n':'','ph':'','nt':'','ap':1,'d':d,'e':d,'a':a,'b':17,'m':60,'wk':0,**o}
RIG={'t':[{'i':'ra','n':'T','m':10,'g':50,'r':9000}],'l':[{'i':'rb','n':'L','r':7000,'e':None}],'s':'ra','ls':'rb'}
def go(b,data,ps,tour=None,hash='#trip',**k):
    nc0=b.new_context
    def nc(**a):c=nc0(**a);c.add_init_script('window.PR_TEST=x=>{window.X=x}');return c
    b.new_context=nc
    try:p=hh.page(b,ROOT,data=data,hash=hash,ls={'at-trip':ps[0]['k'] if ps else 'chehalis','at-rigs':RIG,'at-tour':{'p':ps,'lv':'','hd':11,'lim':11,**(tour or {})},**k.pop('ls',{})},**k)
    finally:b.new_context=nc0
    return p
def done(p,ms=1500):p.wait_for_function("()=>window.X&&X.chk().TR&&!document.querySelector('#tv .skel')",timeout=60000);p.wait_for_timeout(ms+3000)
TV=lambda p:p.inner_text('#tv .sign')+'\n'+whole(p,'#tal') if p.locator('#tal').count() else p.inner_text('#tv .sign')
def case(b,n,f,want=None,ps=None,tour=None,lvl=1,**k):
    d=clean();f(d);p=go(b,d,ps or[P()],tour,**k);done(p);t=TV(p);r=p.evaluate("()=>{const w=X.chk().TR.win;return w&&[w.v,w.L[0].z.k,w.c]}")
    good=r and r[0]>=lvl and 'Looks good' not in t.split('\n')[0] and(not want or re.search(want,t,re.I));ok(n,good,(r,t));e=p.errs;p.context.close();return t
def pins(d,ks,f):
    for k in ks:f(k)
ONLY={'pin':{'out':None,'home':None}}
with sync_playwright() as pw:
    b=pw.chromium.launch()
    d=clean();p=go(b,d,[P()]);done(p);t=TV(p);ok('control: perfect weather is green with nothing to watch',t.startswith('Looks good') and p.locator('#tv .al li').count()==0,t);R0=p.evaluate("()=>X.chk().TR.win.L[0].z.k");p.context.close();print('   route used:',R0)
    HI=['lookout','fourth']
    # B1
    d=clean();p=go(b,d,[P(d='2027-01-04')]);done(p);n=clean();setw(n,ALL,18,95,'Heavy Snow','New snow accumulation of 8 to 12 inches possible.')
    for k in ALL:n['wx'].pop(U(k,'h'));n['wx'].pop(U(k,'g'))
    for c in('wa','mt','id','or','ut'):n['roads'][c]['got']+=36000
    p.context.box[0]=n;p.clock.fast_forward(10*3600*1000);p.wait_for_timeout(16000);t=TV(p);v=p.evaluate('X.chk().TR.win.v');ok('B1 new daily snow beats an old hourly forecast',v==2 and re.search('chains look likely',t,re.I),(v,t));p.context.close()
    # B2
    mt=lambda loc,rep,la,lo:['1','Incident',loc,rep,S-600,la,lo]
    case(b,'B2 Montana interstate closure',lambda d:d['roads']['mt']['events'].append(mt('I-90 at Lookout Pass','I-90 CLOSED both directions at Lookout Pass until further notice.',47.456,-115.69)),'Closed right now',lvl=2)
    case(b,'B2 Idaho full closure',lambda d:d['roads']['id']['events'].append(['9','I-90','closures','Crash on I-90 Both Directions near MP 28. All lanes closed.',S-600,S-3600,0,47.617,-116.53,True]),'Closed right now',lvl=2)
    wa=lambda mp,la,lo,x,cat='Closure',pr='Highest':[1,'090',mp,pr,cat,x,S-600,S-3600,la,lo,'',0]
    case(b,'B2 Washington closure',lambda d:d['roads']['wa']['alerts'].append(wa(250,47.45,-117.95,'I-90 is closed in both directions at milepost 250 due to a collision.')),'Closed right now')
    d=clean();d['roads']['wa']['alerts']=[wa(154,47.1034,-119.7813,'I-90 Exit 154/Adams Rd. overpass: the overpass is closed due to a hole in the bridge deck.','Incident','High'),wa(250,47.45,-117.95,'The right lane of I-90 is closed for repairs.','Construction','Moderate')];d['roads']['id']['events'].append(['8','I-90','roadwork','Utility work on I-90. All Shoulders Closed.',S,S-60,0,47.6,-116.6,False]);p=go(b,d,[P()]);done(p);t=TV(p);ok('overpass, lane and shoulder closures don’t shut the route',t.startswith('Looks good'),t);p.context.close()
    al=lambda e,a=-3600,z=72*3600:{'features':[{'properties':{'event':e,'onset':__import__('datetime').datetime.fromtimestamp(S+a,__import__('datetime').timezone.utc).isoformat(),'ends':__import__('datetime').datetime.fromtimestamp(S+z,__import__('datetime').timezone.utc).isoformat(),'expires':None,'parameters':{},'description':'x','instruction':''}}]}
    def setal(d,e,*a):
        for k in HI:d['wx'][U(k,'a')]=al(e,*a)
    case(b,'B2 Blizzard Warning',lambda d:setal(d,'Blizzard Warning'),'Blizzard Warning',lvl=2);case(b,'B2 Winter Weather Advisory',lambda d:setal(d,'Winter Weather Advisory'),'Winter Weather Advisory')
    d=clean();setal(d,'Blizzard Warning',-36000,-60);p=go(b,d,[P()]);done(p);ok('an alert that has ended doesn’t count',TV(p).startswith('Looks good'),TV(p));p.context.close()
    # closure wording: real notices and invented ones, by how bad they are
    T=json.loads((HERE/'notices.json').read_text());bad=[]
    d=clean();p=go(b,d,[P()]);done(p)
    for k,xs in T.items():
        for x in xs:
            v=p.evaluate('x=>X.sev(x)',x)
            if str(v) not in k:bad.append((k,v,x))
    ok(f'closure notices graded right ({sum(map(len,T.values()))} of them)',not bad,bad);p.context.close()
    idc=lambda x,a,z:['9','I-90','closures',x,S-600,a,z,47.617,-116.53,False]
    case(b,'R1 Washington closure with no map position',lambda d:d['roads']['wa']['alerts'].append([1,'090',250,'Highest','Closure','I-90 is closed between Exit 220 and Exit 245 due to blowing snow.',S-600,S-3600,None,None,'',0]),'Closed right now')
    case(b,'R2 closure due to reopen just before you get there',lambda d:d['roads']['id']['events'].append(idc('Crash on I-90. All lanes closed.',S-3600,S+2*3600)),'May still be closed|Closed right now')
    case(b,'R3 pass report posted 78 hours ago in a fresh file',lambda d:[q.__setitem__('t',S-78*3600) for q in d['roads']['wa']['passes'].values()],'road report from Snoqualmie',ps=[P(a=20)],tour={'pin':{'out':['snoq',1798898400000,False],'home':None}})
    def nf(d):
        for k in HI:d['wx'][U(k,'a')]=al('Blizzard Warning',-3600,3600);q=d['wx'][U(k,'a')]['features'][0]['properties'];q['expires']=q['ends'];q['ends']=None
    case(b,'R4 storm warning with no end time',nf,'Blizzard Warning')
    for nm,x in(('an odd wording','Motorists are advised the Lookout grade has ice falling onto the travel way.'),('a Closure label with the word exit','Traffic is being sent off at Exit 245.')):
        for tour,wh in((None,'today'),({'lv':'2027-01-02'},'tomorrow')):case(b,f'S1 {nm} is never silent, leaving {wh}',lambda d,x=x:d['roads']['wa']['alerts'].append([1,'090',250,'Highest','Closure' if 'Exit' in x else 'Weather',x,S-600,S-3600,47.33,-117.9,'',0]),'Posted on this drive|Closure notice|Closed right now',ps=[P(d='2027-01-04')],tour=tour)
    # T1, T2: serious notices that carry a routine-looking word, leaving today and tomorrow
    SER=['A snow plow has overturned across I-90 and no vehicles can get by','Construction crane has fallen over both sides of I-90','Ground has given way beneath I-90. Maintenance is on scene','Troopers are holding westbound I-90 traffic at Exit 245','Several jackknifed trucks in the right lane and median','Large boulders across driving lanes','Severe driving conditions. PLOWS PULLED OFF THE ROAD','Road construction on I-90, pavement missing after washout','Utility work on I-90. 1 Right lane closed. Downed power lines across highway','Interstate is a sheet of ice; plows cannot keep up','Road construction on I-90 near MP 250. Width Restriction: 9ft','Road construction on I-90 Eastbound where the hillside is sliding onto the travel lanes','Utility work on I-90 near MP 250 with live wires on the pavement','1 Left lane closed. 1 Right lane closed.','Travelers can expect the following: animals until further notice. DEAD CATTLE COVERING BOTH LANES','Maintenance on I-90 Westbound while an overturned tanker leaks fuel','Emergency repairs on I-90 after the eastbound bridge deck dropped','Avalanche work on I-90 Eastbound with debris across the travel lanes']
    d=clean();p=go(b,d,[P()]);done(p);bad=[x for x in SER if p.evaluate('x=>X.routine(x)',x)];ok(f'{len(SER)} serious notices: none treated as routine',not bad,bad)
    R=[e[3] for e in REAL['roads']['id']['events'] if e[2]=='roadwork'];bad=[x for x in R if not p.evaluate('x=>X.routine(x)',x)];print('   real Idaho roadwork notices shown instead of hidden:',len(bad),'of',len(R),bad[:6]);p.context.close()
    case(b,'U2 cattle on the road is shown',lambda d:d['roads']['mt']['events'].append(mt('I-90 at MP 30.0','Travelers can expect the following: animals until further notice. DEAD CATTLE COVERING BOTH LANES',47.3,-115.1)),'DEAD CATTLE')
    for lv in('2027-01-01','2027-01-02'):case(b,'T1 overturned plow reaches the headline, leaving '+lv,lambda d:d['roads']['wa']['alerts'].append([1,'090',250,'Low','Maintenance',SER[0],S-600,S-3600,47.33,-117.9,'',0]),'Posted on this drive',ps=[P(d='2027-01-04')],tour={'lv':lv})
    # B3
    case(b,'B3 blizzard counts as snow',lambda d:setw(d,HI,20,90,'Blizzard','New snow accumulation of 10 to 14 inches possible.'),'chains look likely',lvl=2);case(b,'B3 blowing snow',lambda d:setw(d,HI,20,0,'Areas Of Blowing Snow'),'snow')
    # B4
    for c,n in(('wa','Washington'),('id','Idaho'),('mt','Montana'),('or','Oregon')):
        case(b,f'B4 {n} report missing',lambda d,c=c:d['roads'].pop(c),n);case(b,f'B4 {n} report 5 hours old',lambda d,c=c:d['roads'][c].__setitem__('got',d['roads'][c]['got']-18000),n)
    # B5
    case(b,'B5 hourly missing at two passes',lambda d:[d['wx'].pop(U(k,'h')) for k in HI],'hour by hour');case(b,'B5 no wind data',lambda d:[d['wx'].pop(U(k,'g')) for k in ALL],'gusts weren');case(b,'B5 weather alerts missing',lambda d:[d['wx'].pop(U(k,'a')) for k in HI],'alerts weren')
    # M1
    case(b,'M1 heavy snow in two towns',lambda d:setw(d,['missoula','spokane'],20,95,'Heavy Snow','New snow accumulation of 6 to 10 inches possible.'),'Heavy snow or ice',lvl=2);case(b,'M1 freezing rain in one town',lambda d:setw(d,['spokane'],30,95,'Freezing Rain'),'Heavy snow or ice',lvl=2);case(b,'M1 light snow in one town',lambda d:setw(d,['spokane'],30,60,'Light Snow'),'slick')
    # M2
    d=clean();p=go(b,d,[P(d='2027-01-04')],{'pin':{'out':['gorge',1798826400000,True],'home':None}});done(p);a=p.evaluate('X.chk().TR.win.L[0].z.dep');p.context.down.update(('wx','roads'));p.clock.fast_forward(4*3600*1000);p.wait_for_timeout(5000);t=TV(p);ok('M2 a picked departure that passed is dropped and explained',a==1798826400000 and p.evaluate('X.chk().TR.win.L[0].z.dep')>NOW+4*3600_000 and 'has passed or no longer fits' in t,(a,t));p.context.close()
    # M3, M4 on real data
    W=P(d='2027-01-04',ap=0,e='2027-01-07',a=8,b=16)
    p=go(b,REAL,[W]);done(p);ok('M4 a forecast day beats an unknown one',p.evaluate('X.chk().TR.win.c')==1,p.evaluate('[X.chk().TR.win.c,X.chk().TR.win.d]'));p.click('[data-leg="0"]');n=p.locator('[data-alt]').count();bad=[];p.click('#sheet [data-x]')
    for i in range(n):
        p.click('[data-leg="0"]')
        if p.locator('[data-alt]').count()<=i:p.click('#sheet [data-x]');continue
        w=p.locator('[data-alt]').nth(i).locator('strong').inner_text()+' '+p.locator('[data-alt]').nth(i).locator('.bt').inner_text();p.click(f'[data-alt="{i}"]');p.wait_for_timeout(300);g=p.locator('[data-leg="0"] strong + span').inner_text().split(' to ')[0]+' '+p.locator('[data-leg="0"] strong').inner_text().split(': ')[1]
        if w!=g:bad.append((w,g))
    ok(f'M3 every choice offered is the one you get ({n} tried)',n>3 and not bad,bad);p.context.close()
    # M5, M6
    def cl(d):
        for q in('snoqualmie','white'):d['roads']['wa']['passes'][q]['rules']=[['Eastbound','Pass closed'],['Westbound','Pass closed']];d['roads']['wa']['passes'][q]['road']='Closed'
    d=clean();cl(d);p=go(b,d,[P(d='2027-01-07')],hash='#trip',ls={'at-prefs':{'h':{'I-84':-1}}});done(p);t=TV(p);ok('M5 a pass closed now is mentioned for a drive days away','Closed right now' in t and not t.startswith('Looks good'),t);p.context.close()
    def cr(d):d['roads']['wa']['passes']['snoqualmie']['rules']=[['Eastbound','Chains required on all vehicles'],['Westbound','Chains required on all vehicles']];d['roads']['wa']['passes']['snoqualmie']['road']='Compact snow and ice'
    case(b,'M6 chains required is said in those words',cr,'Chains are required',ps=[P(a=20)],tour={'pin':{'out':['snoq',1798898400000,False],'home':None}})
    # M7, M8
    case(b,'M7 driving limit counts the whole day',lambda d:0,'driving in one day',ps=[P('billings',a=14)],tour={'hd':8,'lim':8,'lv':'2027-01-02','pin':{'out':None,'home':['i90',1798927200000,True]}})
    case(b,'M8 late drive between pickups',lambda d:0,'late into the night',ps=[P(d='2027-01-04',a=20),{**P('washougal',d='2027-01-05',a=9),'i':'r2'}],lvl=2)
    # M9
    d=clean();[d['wx'].pop(U(k,'p')) for k in('snoqualmie','white')];p=go(b,d,[P()]);done(p,9000);t=TV(p);ok('M9 no false banner for stops not on the plan',"didn’t load" not in t,t);p.context.close()
    # wind, and the Drive tab shares all this
    def gu(d):
        for v in d['wx'][U('spokane','g')]['properties']['windGust']['values']:v['value']=105
    case(b,'65 mph gusts on every route',gu,'wind',lvl=1)
    d=clean();d['roads'].pop('wa');p=go(b,d,[],hash='#drive',ls={'at-by2-chehalis':'2027-01-02','at-bh-chehalis':17});settle(p);t=p.inner_text('#ans')+p.inner_text('#s-al');ok('Drive tab also turns careful when a state is missing','looks good' not in p.inner_text('#ans').lower() and 'Washington' in t,t);p.context.close()
print(sum(res),'of',len(res),'passed');sys.exit(not all(res))
