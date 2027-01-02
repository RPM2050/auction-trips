"""Pass Runner tests. Runs the real page on saved weather and road reports with the clock frozen. Usage: python3 tests/test_app.py"""
import sys,copy,re,time
from h import *
import h;h.FLAT=True
ROOT=HERE.parent;H1=3600_000;res=[]
def ok(n,c,x=''):
    res.append(bool(c));print('PASS' if c else 'FAIL',n,'' if c else x)
HOOK='window.PR_TEST=x=>{window.X=x}'
CH={'i':'r1','k':'chehalis','n':'Example yard','ph':'360-555-0100','nt':'ID','ap':1,'d':'2027-01-04','e':'2027-01-04','a':8,'b':16,'m':60,'wk':1}
WG={**CH,'i':'r2','k':'washougal','ap':0,'d':'2027-01-04','e':'2027-01-05','a':9}
RIG=lambda a,b:{'t':[{'i':'ra','n':'Truck','m':8.5,'g':52,'r':a}],'l':[{'i':'rb','n':'Trailer','r':b,'e':None}],'s':'ra','ls':'rb'}
T0=REAL['at']
def go(b,hash='#trip',ps=None,tour=None,**k):
    ls={'at-trip':'chehalis',**(k.pop('ls',{}))}
    if ps is not None:ls['at-tour']={'p':ps,'lv':'','hd':9,'lim':9,**(tour or {})}
    p=page(b,ROOT,ls=ls,hash='about:blank' if 0 else hash,**k);return p
def ready(p):p.wait_for_function("()=>window.X&&X.chk().TR||document.querySelector('#tv .big')",timeout=40000);p.wait_for_timeout(2500)
def wx(data,places,f):
    d=copy.deepcopy(data);s=(ROOT/'trips/places.js').read_text()
    for k in places:
        fu=re.search(r'"%s":\{"n":"[^"]*","ll":\[[^\]]*\],"fu":"([^"]+)"'%k,s)[1]
        for u in('/gridpoints/'+fu,'/gridpoints/'+fu+'/hourly'):
            for q in d['wx'][u]['properties']['periods']:f(q)
    return d
def setw(t,pop,sf,det=''):
    def f(q):q['temperature']=t;q['probabilityOfPrecipitation']={'value':pop};q['shortForecast']=sf;q['detailedForecast']=det
    return f
ALL=re.findall(r'"(\w+)":\{"n"',(ROOT/'trips/places.js').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch();import h as hh
    _p=hh.page
    def page(br,root,**k):
        # the hook has to exist before the app runs
        orig=br.new_context
        def nc(**a):
            c=orig(**a);c.add_init_script(HOOK);return c
        br.new_context=nc
        try:return _p(br,root,**k)
        finally:br.new_context=orig
    globals()['page']=page
    # 1 ranking
    p=go(b,'#drive',ls={'at-by2-chehalis':'2027-01-04','at-bh-chehalis':8});settle(p)
    z=p.evaluate("()=>{const c=X.chk();return{v:c.cur.v,any:c.Z.some(q=>q.v<2&&q.end<=Infinity),dep:c.cur.dep}}")
    ok('a "wait" drive is never recommended when a safer one makes the deadline',z['v']<2 or not z['any'],z)
    # 2 explanation matches the stops, every departure
    bad=p.evaluate("""()=>{const o=[],c=X.chk(),n=k=>X.PLACES[k].n.replace(' Pass','');c.Z.forEach(z=>{const[g,b]=X.reasons(z),none=g.filter(x=>/^No snow is forecast/.test(x)).join(' ').split(' when you')[0],poss=b.filter(x=>/Some snow is possible/.test(x)).join(' ').replace(/\\([^)]*\\)/g,'');z.st.forEach(([k,t],i)=>{const e=X.hrAt(k,t);if(!X.PLACES[k].pass||X.PLACES[k].low)return;if(none.includes(n(k))&&(z.R[i]>0||(e&&/snow/i.test(e[2]))))o.push(['says none',k,X.clk(t,k,1),e]);if(poss.includes(n(k))&&z.R[i]!==1)o.push(['says possible',k,z.R[i]])})});return o}""")
    ok('explanations agree with each pass forecast, for every departure and route',not bad,bad[:4])
    for hm in(0,1):
        if hm:p.click('#swap');p.wait_for_timeout(1500)
    ok('drive home view works',p.inner_text('#ans') and not p.errs,p.errs)
    for t in('roads','cameras','pack','drive','trip'):
        p.evaluate("t=>location.hash='#'+t",t);p.wait_for_timeout(300);ok(f'{t} tab opens',p.is_visible(f'#v-{t}'))
    ok('no sideways scrolling',p.evaluate("document.documentElement.scrollWidth<=innerWidth"));ok('no script errors',not p.errs,p.errs);p.context.close()
    # 3 pickups
    INV="""()=>{const r=X.chk().TR.win;if(!r)return null;return r.L.map(l=>l.z?{t:l.t,dep:l.z.dep,end:l.z.end,v:l.z.v,k:l.z.k,q:l.q.k}:{t:l.t,arr:l.arr,s:l.s,f:l.f,dep:l.dep,end:l.end,q:l.q&&l.q.k})}"""
    def chain(L):
        t=0
        for l in L:
            a=l.get('dep') or l.get('arr');e=l.get('end') or l.get('f')
            if a<t-1:return False
            t=e
        return True
    A=1799078400000 # Jan 4 2027 8:00 Pacific
    p=go(b,ps=[CH]);ready(p);L=p.evaluate(INV)
    ok('one pickup: arrives by the appointment',L[0]['end']<=A and L[1]['s']==A,L);ok('one pickup: in order, out and home',chain(L) and L[-1]['t']=='home');p.context.close()
    p=go(b,ps=[CH,WG]);ready(p);L=p.evaluate(INV);loads=[l for l in L if l['t']=='load']
    ok('two pickups: both inside their times',[l['q'] for l in loads]==['chehalis','washougal'] and loads[0]['s']==A and A+H1<=loads[1]['s']<=A+32*H1,loads);ok('two pickups: nothing overlaps',chain(L),L);ok('home starts from the last pickup',L[-1]['q']=='washougal')
    c=p.evaluate("()=>{const c=X.conn('chehalis','washougal');return[c.mi,c.hr]}");ok('road between pickups uses the saved route miles',c[0]==92 and 1.5<c[1]<2.2,c)
    # choices, pinning
    p.click('[data-leg="0"]');n=p.locator('[data-alt]').count();ok('a drive offers other choices',n>=3,n);p.click('[data-alt="2"]');p.wait_for_timeout(500);L2=p.evaluate(INV);ok('owner can pick another choice and it sticks',L2[0]['dep']!=L[0]['dep'] or L2[0]['k']!=L[0]['k'])
    p.reload();ready(p);ok('the pick survives a reload',p.evaluate(INV)[0]['dep']==L2[0]['dep']);p.click('[data-leg="0"]');p.click('#tun');p.wait_for_timeout(400);ok('can go back to the recommended one',p.evaluate(INV)[0]['dep']==L[0]['dep'])
    p.click('[data-leg="0"]');p.click('#tgo');p.wait_for_timeout(800);q=p.evaluate("()=>{const c=X.chk();return[c.cur.k,c.cur.dep,c.id]}");ok('opens the same drive stop by stop',q[:2]==[L[0]['k'],L[0]['dep']],[q,L[0]]);p.context.close()
    # 4 impossible times
    p=go(b,ps=[CH,{**WG,'ap':1,'a':9}]);ready(p);ok('two pickups too close together are refused, with the reason',"won’t work" in p.inner_text('#tv') and 'misses its time' in p.inner_text('#tv'),p.inner_text('#tv')[:200]);p.context.close()
    p=go(b,ps=[CH,{**WG,'k':'billings'}]);ready(p);ok('no made-up road between cities it doesn’t know','don’t have the road' in p.inner_text('#tv'));p.context.close()
    p=go(b,ps=[{**CH,'d':'2026-12-30','e':'2026-12-30'}]);ready(p);ok('a pickup in the past says so','already passed' in p.inner_text('#tv'));p.context.close()
    # 5 beyond the forecast
    p=go(b,ps=[{**CH,'d':'2027-01-20','e':'2027-01-20'}]);ready(p);t=p.inner_text('#tv');ok('past the forecast: says no forecast, gives no weather verdict','No forecast yet' in t and 'Looks good' not in t and 'Be careful' not in t,t[:300]);p.context.close()
    p=go(b,ps=[{**CH,'d':'2027-01-07','e':'2027-01-07'}]);ready(p);t=p.inner_text('#tv');ok('partly past the forecast: marked as part forecast','Part forecast' in t or 'No forecast yet' in t,t[:300]);p.context.close()
    # 6 weekends and open hours
    p=go(b,ps=[{**WG,'k':'chehalis','d':'2027-01-02','e':'2027-01-05'}]);ready(p);s=p.evaluate("()=>{const l=X.chk().TR.win.L[1];return X.lp(l.s,'chehalis')}");ok('closed weekends are skipped',s['w'] not in('Sat','Sun') and 9<=s['h']<16,s);p.context.close()
    # 7 rating and chain law notices
    p=go(b,ps=[CH],ls={'at-rigs':RIG(13500,16000)});ready(p);t=p.inner_text('#tv');ok('over 26,000 pounds is flagged once',t.count('Class A CDL')==1);p.context.close()
    p=go(b,ps=[CH],ls={'at-rigs':RIG(13500,12000)});ready(p);ok('25,500 pounds is not flagged','Class A' not in p.inner_text('#tv'));p.context.close()
    # 7b editing specs from the Trip tab
    p=go(b,ps=[CH],ls={'at-rigs':RIG(13500,16000)});ready(p);p.click('[data-rg=l]');p.fill('#in-r','12,500');p.dispatch_event('#in-r','change');p.wait_for_timeout(300);p.click('#rok');p.wait_for_timeout(900);t=p.inner_text('#tv')
    ok('trailer rating edited from the Trip tab in one sheet','Rated 12,500 pounds' in t and 'Entered ratings total 26,000 pounds, right at the 26,000 limit' in p.evaluate("document.querySelector('#tv').textContent") and 'Class A' not in t and not p.evaluate("document.querySelector('#sheet').open"),t[:900])
    for k in 'tl':p.click(f'[data-rg={k}]');p.check('#rck');p.click('#rok');p.wait_for_timeout(500)
    t=p.inner_text('#tv');ok('checked plates are marked and the reminder goes away','from the plates' in t and 'Entered ratings' not in t,t[-700:]);p.click('[data-rg=l]');p.click('[data-s=r][data-d="1"]');p.click('#rok');p.wait_for_timeout(500);t=p.inner_text('#tv');ok('changing a rating clears its plate check and 26,100 is flagged','Not checked against the plate' in t and 'Class A CDL' in t,t[:700])
    ok('Trip sections keep their side margins',p.evaluate("document.querySelector('[data-rg=t]').getBoundingClientRect().left")>=16)
    p.click('[data-rg=l]');p.fill('#in-r','12');p.dispatch_event('#in-r','change');p.wait_for_timeout(300);ok('a typo is refused and the old rating kept','Nothing was changed' in p.inner_text('#shb') and p.input_value('#in-r')=='12,600');p.reload();ready(p);ok('specs survive a reload','Rated 12,600 pounds' in p.inner_text('#tv') and not p.errs,p.errs);p.context.close()
    p=go(b,ps=[CH],ls={'at-rigs':RIG(13500,16000)});ready(p);p.click('[data-rg=l]');p.click('#in-r');p.keyboard.press('Control+A');p.keyboard.type('12500');p.click('.pck');p.wait_for_timeout(300)
    ok('E1 type a rating, then tick the plate box once',p.is_checked('#rck') and p.input_value('#in-r')=='12,500');p.click('#in-e');p.keyboard.type('3000');p.click('[data-s=e][data-d="1"]');p.wait_for_timeout(300);ok('E1 type a number, then tap + once',p.input_value('#in-e')=='3,050',p.input_value('#in-e'));p.click('#rok');p.wait_for_timeout(500)
    x=p.evaluate("()=>{const l=[...document.querySelectorAll('#tv .al li')],i=l.findIndex(e=>/Entered ratings/.test(e.textContent));return[i,l[i]?.querySelector('.mk').className,l.findIndex(e=>/Some snow|Slick|slick/.test(e.textContent))]}");ok('E2 the entered total is yellow and below weather',x[0]>x[2]>=0 and 'm1' in x[1],x);p.context.close()
    p=go(b,ps=[CH]);ready(p);p.click('[data-rg=t]');p.fill('#rn','Test truck');p.click('#rok');p.wait_for_timeout(500);ok('a first truck can be added from the Trip tab','Test truck' in p.inner_text('#tv'));p.context.close()
    # 7c several vehicles, and loaded weights kept apart from ratings
    p=go(b,ps=[CH],ls={'at-rigs':RIG(13500,12500)});ready(p);p.click('#trg');p.click('[data-add=t]');p.fill('#rn','F-350');p.fill('#in-r','14000');p.click('#rok');p.wait_for_timeout(300);p.click('[data-add=l]');p.fill('#rn','Gooseneck');p.fill('#in-r','24000');p.click('#rok');p.wait_for_timeout(300)
    G=lambda:p.evaluate("JSON.parse(localStorage['at-rigs'])");g=G();ok('two trucks and two trailers saved, newest selected',[q['n'] for q in g['t']]==['Truck','F-350'] and len(g['l'])==2 and g['s']==g['t'][1]['i'] and g['ls']==g['l'][1]['i'],g)
    p.click('[data-pt=ra]');p.click('[data-pl=rb]');p.wait_for_timeout(300);ok('select switches both and says which is going',G()['s']=='ra' and G()['ls']=='rb' and p.inner_text('#shb').count('Taking this one')==2)
    p.locator('[data-epl]').nth(1).click();p.click('#rdel');p.click('#rdel');p.wait_for_timeout(300);ok('removing one leaves the others and the selection',len(G()['l'])==1 and G()['ls']=='rb' and len(G()['t'])==2)
    p.click('[data-add=t]');p.click('#sheet [data-x]');p.wait_for_timeout(400);ok('adding then closing leaves no blank truck',len(G()['t'])==2 and G()['s']=='ra',G())
    p.evaluate("()=>{const g=JSON.parse(localStorage['at-rigs']);g.s='ra';localStorage['at-rigs']=JSON.stringify(g)}");p.reload();ready(p)
    R0=[G()['t'][0]['r'],G()['l'][0]['r']];p.click('#twt');p.fill('#lw-at','10,200');p.fill('#lw-al','7800');p.click('#lws');p.wait_for_timeout(300);x=p.inner_text('#lwr');ok('scale weights compared with ratings',p.is_checked('#lws') and 'Room for 3,300 more' in x and 'Room for 4,700 more' in x and 'loaded 18,000' in x and 'about' not in x,x)
    p.click('#lwk');p.wait_for_timeout(400);ok('ratings are untouched by loaded weights',[G()['t'][0]['r'],G()['l'][0]['r']]==R0 and '18,000 pounds together' in p.inner_text('#tv') and 'Rated 26,000 pounds together' in p.inner_text('#tv'))
    TX=lambda:p.evaluate("document.querySelector('#tv').textContent")
    p.click('#twt');p.fill('#lw-al','13100');p.click('#lwk');p.wait_for_timeout(500);ok('overloaded trailer is flagged, and an edited weight stops counting as a scale weight','the trailer is about 600 pounds over its rating' in TX() and not G()['a']['ra+rb']['sc'],TX()[:900])
    p.click('#twt');p.fill('#lw-at','13400');p.click('#lwk');p.wait_for_timeout(500);ok('over 26,000 actual counts for the license even when ratings are 26,000','Your loaded weights add up to 26,500 pounds' in TX(),TX()[:900])
    p.click('#twt');p.fill('#lw-at','40');p.click('#lwk');p.wait_for_timeout(200);ok('a bad weight is refused and the old one kept','Nothing was changed' in p.inner_text('#shb') and p.input_value('#lw-at')=='13,400');p.click('#lwx');p.wait_for_timeout(300);p.click('#lwk');p.wait_for_timeout(400);ok('weights clear for a new load','Not weighed yet' in p.inner_text('#tv') and 'Too heavy' not in TX())
    p.click('[data-rg=l]');p.fill('#in-e','3000');p.click('#rok');p.wait_for_timeout(300);p.click('#twt');p.fill('#lw-ld','4,500');p.click('#lwk');p.wait_for_timeout(400);ok('load plus empty weight gives a marked estimate','Trailer about 7,500 pounds' in p.inner_text('#tv'));p.click('#trg');p.locator('[data-pt]').nth(1).click();p.click('#sheet [data-x]');p.wait_for_timeout(400);ok('another truck does not borrow these weights','Not weighed yet' in p.inner_text('#tv'));ok('no script errors in vehicles and weights',not p.errs,p.errs);p.context.close()
    p=go(b,ps=[CH],ls={'at-rigs':{**RIG(13500,12500),'w':4000}});ready(p);ok('a load weight saved by the older version carries over',p.evaluate("JSON.parse(localStorage['at-rigs'])")is not None and not p.errs);p.click('#twt');ok('and shows as the load',p.input_value('#lw-ld')=='4,000',p.input_value('#lw-ld'));p.context.close()
    # 7d what PR-03 found in the weights
    def rg(a,b,e=None,**w):
        g=RIG(a,b);g['l'][0]['e']=e;g.update(w);return g
    def op(g):
        p=go(b,ps=[CH],ls={'at-rigs':g});ready(p);return p
    W=lambda p:p.inner_text('#lwr')
    def put(p,k,v):p.fill('#lw-'+k,v);p.keyboard.press('Tab');p.wait_for_timeout(150)
    p=op(rg(13500,12500,4200));p.click('#twt');put(p,'ld','9000');ok('unknown truck weight: no all clear, says what is missing','Neither' not in W(p) and 'Missing the truck’s loaded weight' in W(p),W(p));put(p,'at','9000');ok('everything known but over: still says over','Over by 700' in W(p),W(p))
    p.click('#lwx');p.wait_for_timeout(150);put(p,'ld','4000');put(p,'at','11000');put(p,'al','8200');p.click('#lws');p.wait_for_timeout(150);ok('full check on a scale gives the all clear','Neither is over 26,000' in W(p) and 'about' not in W(p) and 'changed since' not in W(p),W(p))
    put(p,'ld','9000');ok('a heavier load ends the scale reading and uses the heavier number',not p.is_checked('#lws') and 'changed since you weighed' in W(p) and 'about 13,200' in W(p) and 'Over by 700' in W(p),W(p));p.click('#lwk');p.wait_for_timeout(400);ok('and the plan headline says too heavy','Too heavy. Lighten it first' in p.inner_text('#tv .sign'),p.inner_text('#tv .sign')[:200])
    p.click('#twt');p.click('#lws');p.wait_for_timeout(150);ok('ticking the scale again confirms the reading','8,200 pounds loaded' in W(p) and p.is_checked('#lws'),W(p));p.click('#lwk');p.click('[data-rg=l]');p.fill('#in-e','9500');p.click('#rok');p.wait_for_timeout(200);p.click('#twt');ok('empty weight above the loaded one is flagged','less than the trailer weighs empty' in W(p) and not p.is_checked('#lws'),W(p))
    p.fill('#lw-at','999999');p.click('#lwk');p.wait_for_timeout(200);ok('bad number: stays open with a message',p.is_visible('#lwk') and 'Nothing was changed' in p.inner_text('#shb'));p.click('#lwk');p.wait_for_timeout(300);ok('second Done closes',not p.evaluate("document.getElementById('sheet').open"))
    p.click('#twt');[ (put(p,'ld',v),ok('load box refuses '+v,'Nothing was changed' in p.inner_text('#shb') and p.input_value('#lw-ld')=='9,000')) for v in ('1e4','12-500','-900')];put(p,'ld','8,000 lbs');ok('load box takes commas and lbs',p.input_value('#lw-ld')=='8,000');p.context.close()
    p=op(rg(13500,12500));p.click('#twt');put(p,'at','13700');p.click('#lwk');p.wait_for_timeout(400);x=p.inner_text('#tv');ok('truck only: tile names it, and an estimate says about','Truck about 13,700 pounds. Trailer not weighed yet' in x and 'the truck is about 200 pounds over' in p.evaluate("document.querySelector('#tv').textContent"),x[:1500])
    sel=lambda:p.evaluate("(g=>[g.s,g.t.length])(JSON.parse(localStorage['at-rigs']))");p.click('#trg');p.click('[data-add=t]');p.fill('#rn','Second');p.click('#rok');p.wait_for_timeout(150);a=sel();p.click('[data-add=t]');p.click('#rdel');p.click('#rdel');p.wait_for_timeout(150);ok('add then remove keeps the truck you had picked',sel()==a,[a,sel()]);p.click('[data-add=t]');p.click('#rok');p.wait_for_timeout(150);ok('add then Done with nothing entered leaves nothing',sel()==a,[a,sel()]);p.context.close()
    g=rg(13500,12500,4000,w=5000);g['ls']=None;p=op(g);ok('no trailer picked: no weights row',not p.query_selector('#twt'));p.click('#trg');p.click('#rwt');ok('and it asks for a trailer','Pick a truck and a trailer first' in p.inner_text('#shb'));p.click('[data-pl=rb]');p.wait_for_timeout(200);p.click('#rwt');ok('an older saved load waits for the trailer',p.input_value('#lw-ld')=='5,000',p.input_value('#lw-ld'));p.context.close()
    g=rg(13500,12500);g['a']={'ra+rb':{'ld':'<img src=x onerror=window.PWN=1>','at':'x','al':7000,'lk':'<b>','wd':'<i>'},'__proto__':{'ld':1}};p=op(g);p.click('#twt');ok('tampered weights are dropped, good ones kept',p.evaluate('window.PWN')is None and p.input_value('#lw-ld')=='' and p.input_value('#lw-al')=='7,000' and not p.errs,p.errs);p.context.close()
    # 7e road update monitor
    def rr(**k):
        d=copy.deepcopy(REAL);R=d['roads'];now=T0//1000;R['made']=now-k.get('m',10)*60
        for c in('wa','mt','id','or','ut'):R[c]['got']=now-k.get(c,k.get('m',10))*60
        return d
    def ra(h='#trip',**k):
        p=go(b,h,ps=[CH],data=rr(**k));ready(p);x=(p.inner_text('#ra'),p.get_attribute('#ra','class'));p.click('#ra');y=p.inner_text('#shb');ok('monitor: no script errors',not p.errs,p.errs);p.context.close();return x+(y,)
    x=ra();ok('fresh: says when',x[0]=='Roads updated 10 minutes ago' and x[1]=='ra' and 'Oregon:' in x[2],x)
    x=ra(m=120);ok('two hours: running late, yellow','running late' in x[0] and 'v1' in x[1],x)
    x=ra(m=200);ok('over three hours: stopped, red','have stopped' in x[0] and 'Call 511' in x[0] and 'v2' in x[1],x)
    x=ra(wa=400);ok('one state behind in a fresh file is named','Washington' in x[0] and 'v1' in x[1],x)
    x=ra(ut=400);ok('a state off this trip does not raise the alarm',x[1]=='ra' and 'Utah' in x[2],x)
    x=ra(m=10,wa=400,mt=400,id=400,**{'or':400});ok('every state behind in a fresh file: red','v2' in x[1],x)
    x=ra(m=-60);ok('a time in the future is not called fresh','looks wrong' in x[0],x)
    # 7f missing road reports must show in the headline and never move the plan
    def clear(d):
        # dry roads everywhere, so the only difference left is whether the reports are there
        R=d['roads']
        if R['mt']:R['mt']['roads']=[[a,'dry'] for a,_ in R['mt']['roads']];R['mt']['events']=[]
        for c in('id','or','ut'):
            if R[c]:
                R[c]['events']=[]
                for q in R[c]['roads']:
                    for i in range(7,len(q)):q[i]=''
                    q[3],q[4]='Dry',''
        if R['wa']:
            R['wa']['alerts']=[]
            for q in R['wa']['passes'].values():q['road']='Bare and dry.';q['rules']=[]
        return wx(d,ALL,setw(45,0,'Sunny'))
    def plan(d):
        p=go(b,ps=[CH],data=clear(d));ready(p);v=p.evaluate("(r=>[r.win.L[0].z.dep,r.win.v,r.win.L[0].z.k])(X.chk().TR)");x=p.inner_text('#tv');p.context.close();return v,x
    def gone(**k):
        d=rr(**k);R=d['roads']
        for c in k.pop('none',[]):R[c]=None
        return d
    a,_=plan(rr());c,x=plan(rr(m=200));ok('stopped reports: plan is not green',c[1]>=1 and 'Looks good so far' not in x,[c,x[:400]]);ok('stopped reports: departure does not move',a[0]==c[0],[a,c]);ok('stopped reports: says which states','No current road report from' in x,x[:900])
    d=rr()
    for c0 in('mt','wa','id','or','ut'):d['roads'][c0]=None
    c,x=plan(d);ok('no state reports at all: same',c[1]>=1 and c[0]==a[0],[a,c])
    for nm0,ch in(('roads empty',lambda R:R['mt'].update(roads=[])),('Washington with nothing in it',lambda R:R.update(wa={'got':R['made']})),('a state dated tomorrow',lambda R:R['id'].update(got=R['made']+90000))):
        d=rr();ch(d['roads']);p=go(b,ps=[CH],data=d);ready(p);ok('bad state data is treated as missing: '+nm0,'v1' in p.get_attribute('#ra','class') and not p.errs and p.query_selector('#tv .big') is not None,[p.inner_text('#ra'),p.errs]);p.context.close()
    d=rr();d['roads']=None;p=go(b,ps=[CH],data=d);p.wait_for_timeout(9000);ok('empty feed: says it did not load','load. Call 511' in p.inner_text('#ra'),p.inner_text('#ra'));p.context.close()
    p=go(b,ps=[CH],data=rr(m=40));ready(p);p.context.set_offline(True);p.evaluate("dispatchEvent(new Event('offline'))");p.evaluate("location.hash='#drive'");p.wait_for_timeout(1500);ok('offline with the page open: says the phone cannot get reports','can’t get new road reports' in p.inner_text('#ra'),p.inner_text('#ra'));p.context.close()
    p=go(b,ps=[]);p.wait_for_timeout(5000);ok('no pickups: counts the states for the picked city','Roads updated' in p.inner_text('#ra') or 'late' in p.inner_text('#ra'));p.context.close()
    g=rg(13500,12500,4200);g['a']={'ra+rb':{'ld':4000,'at':11000,'al':8200,'sc':1,'lk':'4000|4200','wd':T0}};p=op(g);p.click('#twt');put(p,'ld','9000');p.click('#lws');p.wait_for_timeout(200);ok('re-ticking the scale keeps a warning when the numbers disagree','These don’t agree' in W(p) and '13,200' in W(p),W(p));p.click('#lwk');p.wait_for_timeout(500);ok('and the plan still warns','Check the trailer' in p.evaluate("document.querySelector('#tv').textContent"));p.context.close()
    # 7g last known bad roads, junk rows, the drive screen
    def slick(m):
        d=clear(rr(m=m))
        for q in d['roads']['mt']['roads']:q[1]='icy'
        return d
    def pl(d,h='#trip'):
        p=go(b,h,ps=[CH],data=d);ready(p);v=p.evaluate("(r=>[r.win.L[0].z.dep,r.win.v])(X.chk().TR)");x=p.evaluate("document.querySelector('#tv').textContent");p.context.close();return v,x
    a,_=pl(slick(10));c,x=pl(slick(240));ok('reports lost after slick roads: the plan does not move to a worse time',a[0]==c[0] and c[1]>=1,[a,c]);ok('and it says what was last reported and when','It was slick when last reported' in x and '4 hours ago' in x,x[:1500])
    c2,x=pl(slick(25*60));ok('after a day the old report is dropped, still not green','when last reported' not in x and c2[1]>=1,[c2])
    d=rr()
    for c0 in('mt','id','or','ut'):d['roads'][c0]['roads'][:0]=[None,5,['x'],[1,None,None,None,None,None,None]];d['roads'][c0]['events'][:0]=[None,3,[1]]
    d['roads']['wa']['alerts'][:0]=[None,7,[1]];d['roads']['wa']['passes']['blewett']=None
    p=go(b,ps=[CH],data=d);ready(p);ok('junk rows are skipped and the plan still loads',p.query_selector('#tv .big') is not None and not p.errs and p.get_attribute('#ra','class')=='ra',p.errs);p.evaluate("location.hash='#roads'");p.wait_for_timeout(800);ok('and the Roads tab',not p.errs,p.errs);p.context.close()
    p=go(b,'#drive',data=rr(m=200));p.wait_for_selector('[data-go=start]',timeout=40000);p.click('[data-go=start]');p.wait_for_timeout(2500);x=p.inner_text('#go-msg');ok('drive screen: stopped reports are red and said once','stop' in p.get_attribute('#go-msg','class').split() and x.count('511')==1,[x,p.get_attribute('#go-msg','class')]);p.context.close()
    d=rr(**{'or':300});p=go(b,'#drive',data=d);p.wait_for_selector('#al li',timeout=40000);p.wait_for_timeout(3000);x=p.inner_text('#al');ok('an Oregon gap is listed once',x.count('No current')<=1,x);p.context.close()
    # 7h closures newer than the road list
    d=clear(rr());now=T0//1000;R=d['roads']
    R['wa'].update(got=now-30*3600,egot=now-300,alerts=[[1,'090',52,'Highest','Closure','I-90 closed in both directions at milepost 52',now-600,now-600,47.42,-121.41,'',0]])
    p=go(b,'#roads',ps=[CH],data=d);p.wait_for_timeout(7000);x=p.evaluate("(()=>{const z=X;return 1})()");p.evaluate("document.getElementById('f-rt').value='snoq';document.getElementById('f-rt').onchange({target:{value:'snoq'}});location.hash='#drive'");p.wait_for_timeout(1500);x=p.inner_text('#al');ok('a fresh closure shows even when the pass list is over a day old','closed in both directions' in x,x[:900]);p.context.close()
    d=rr();d['roads']['wa']['passes'].pop('snoqualmie');p=go(b,'#roads',ps=[CH],data=d);p.wait_for_timeout(6000);p.evaluate("document.getElementById('f-rt').onchange({target:{value:'snoq'}})");p.wait_for_timeout(1000);x=p.inner_text('#passes');ok('a missing pass is listed as having no current report','Snoqualmie Pass' in x and 'No current report' in x and not p.errs,[x[:600],p.errs]);p.context.close()
    d=rr();d['roads']['wa']['passes']={};p=go(b,ps=[CH],data=d);ready(p);ok('closures with no passes at all still load',not p.errs and p.query_selector('#tv .big') is not None,p.errs);p.context.close()
    # 7i closures told honestly by age, and from a road list newer than the notices
    def al2(d):
        p=go(b,'#drive',ps=[CH],data=d);p.wait_for_timeout(6500);p.evaluate("document.getElementById('f-rt').onchange({target:{value:'snoq'}})");p.wait_for_timeout(1200);x=p.inner_text('#al');p.context.close();return x
    d=clear(rr());d['roads']['wa']['passes']['snoqualmie'].update(road='Pass closed',t=T0//1000-3*86400);x=al2(d);ok('a closure reported 3 days ago says when',"Closed when last reported" in x and '3 days ago' in x and 'Closed right now' not in x,x[:700])
    d=clear(rr());d['roads']['wa']['passes']['snoqualmie'].update(road='Pass closed',t=T0//1000-600);x=al2(d);ok('a fresh closure says right now','Closed right now' in x,x[:700])
    d=clear(rr(**{'id':1800}));d['roads']['id']['rgot']=T0//1000-600
    for q in d['roads']['id']['roads']:
        if 'I-90' in q[1]:q[3]='Road closed';q[5]=T0//1000-600
    x=al2(d);ok('closed roads show even when that state has sent no notices for 30 hours','Closed right now' in x,x[:900])
    # 8 weather drives the answer
    d=wx(REAL,ALL,setw(20,90,'Heavy Snow','New snow accumulation of 6 to 10 inches possible.'));p=go(b,ps=[CH],data=d);ready(p);ok('heavy snow everywhere: wait, chains likely',p.evaluate('X.chk().TR.win.v')==2 and 'Chains look likely' in whole(p,'#tv'));p.context.close()
    dr=copy.deepcopy(REAL);dr['roads']['mt']['roads']=[[a,'dry'] for a,_ in dr['roads']['mt']['roads']]
    d=wx(dr,ALL,setw(50,0,'Sunny'));p=go(b,'#drive',data=d,ls={'at-by2-chehalis':'2027-01-04','at-bh-chehalis':8});settle(p);ok('clear weather: no snow warnings','snow is possible' not in p.inner_text('#s-al').lower());p.context.close()
    d=wx(dr,['lookout'],setw(36,98,'Rain And Snow'));p=go(b,'#drive',data=d,ls={'at-by2-chehalis':'2027-01-04','at-bh-chehalis':8});settle(p);t=p.inner_text('#s-why')+whole(p,'#s-al');ok('rain and snow at 36 degrees is never called "no snow"',not re.search(r'No snow is forecast at [^.]*Lookout',t) and 'Snow is in the forecast at Lookout' in t,t);p.context.close()
    # 9 missing and old data
    p=go(b,ps=[CH],down=('wx','roads'));p.wait_for_function("()=>document.querySelector('#tv .big')",timeout=90000);t=p.inner_text('#tv');ok('nothing loads: says so and gives no all-clear','didn’t load' in t and 'Looks good' not in t and 'No forecast yet' in t,t[:300]);p.context.close()
    d=copy.deepcopy(REAL)
    for k in('wa','mt','id','or'):d['roads'][k]['got']-=5*3600
    p=go(b,ps=[CH],data=d);ready(p);ok('five hour old road reports are called out','Road reports are missing or old' in p.inner_text('#tv') and p.evaluate('X.chk().TR.win.v')>=1);p.context.close()
    # 10 plan change after new reports
    p=go(b,ps=[CH]);ready(p);n=wx(REAL,ALL,setw(20,90,'Heavy Snow','New snow accumulation of 6 to 10 inches possible.'));p.context.box[0]=n
    p.clock.fast_forward(17*60*1000);p.wait_for_timeout(9000);t=p.inner_text('#tv');ok('refreshes by itself and says the plan changed','The plan changed' in t and 'to wait' in t,t[:400]);p.context.close()
    # 11 offline, with the saved copy
    p=go(b,ps=[CH],sw='allow');ready(p);p.wait_for_timeout(2500);c=p.context;ok('first visit saves the whole app',p.evaluate("async()=>{const c=await caches.open('auction-trips-7');return(await c.keys()).length}")>=15);c.down.update(('wx','roads'));c.set_offline(True);p.clock.fast_forward(9*3600*1000);p.reload();p.wait_for_function("()=>window.X&&X.chk().TR&&X.chk().TR.win",timeout=90000);p.wait_for_timeout(1500);t=p.inner_text('#tv');ok('offline: plan opens from the saved copy and says how old it is','Saved copy, 9 hours old' in t and 'Leave' in t,t[:300]);c.close()
    # 12 setup link, hostile input
    import base64
    lk=lambda o:'#setup='+base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')
    p=go(b,lk({'tp':{'p':[CH]}}));p.wait_for_selector('#sok');p.click('#sok');p.wait_for_timeout(6000);ok('a setup link adds the pickup',p.evaluate("JSON.parse(localStorage['at-tour']).p.length")==1 and p.is_visible('#v-trip'));p.context.close()
    p=go(b,lk({'tp':{'p':[{**CH,'n':'<img src=x onerror=window.bad=1>','nt':'"><script>window.bad=1</script>','ph':'javascript:1','i':'"><b'},{'k':'__proto__','d':'2027-01-04'}],'hd':999}}));p.wait_for_selector('#sok');p.click('#sok');p.wait_for_timeout(6000);ok('a bad setup link can’t run code or break it',not p.evaluate('window.bad') and p.evaluate("X.chk().TP.p.length")==1 and not p.errs,p.errs);p.context.close()
    # 13 add a pickup by hand, small phone
    p=go(b,ps=[],w=320,h=640);p.wait_for_timeout(2500);p.click('#tv [data-pe]');p.select_option('[data-f=k]','chehalis');p.fill('[data-f=d]','2027-01-04');p.dispatch_event('[data-f=d]','change');p.click('#pok');p.wait_for_timeout(5000);ok('add a pickup by hand',p.evaluate("X.chk().TP.p.length")==1 and p.evaluate(INV)[1]['s']==A,p.errs);ok('small phone: no sideways scrolling',p.evaluate("document.documentElement.scrollWidth<=innerWidth"));p.context.close()
    # 14 every other city still works
    for k in('thedalles','homedale','jerome','lakepoint','belgrade','billings'):
        p=go(b,'#drive',ls={'at-trip':k});settle(p);ok(k+' still plans',p.locator('#ans .legs').count()==1 and not p.errs,p.errs);p.context.close()
print(sum(res),'of',len(res),'passed');sys.exit(not all(res))
