"""Pass Runner tests. Runs the real page on saved weather and road reports with the clock frozen. Usage: python3 tests/test_app.py"""
import sys,copy,re,time
from h import *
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
    if ps is not None:ls['at-tour']={'p':ps,'lv':'','hd':9,**(tour or {})}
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
        p.click(f'nav a[href="#{t}"]');p.wait_for_timeout(300);ok(f'{t} tab opens',p.is_visible(f'#v-{t}'))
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
    t=p.inner_text('#tv');ok('checked plates are marked and the reminder goes away','from the plates' in t and 'as entered' not in t,t[-700:]);p.click('[data-rg=l]');p.click('[data-s=r][data-d="1"]');p.click('#rok');p.wait_for_timeout(500);t=p.inner_text('#tv');ok('changing a rating clears its plate check and 26,100 is flagged','Not checked against the plate' in t and 'Class A CDL' in t,t[:700])
    ok('Trip sections keep their side margins',p.evaluate("document.querySelector('[data-rg=t]').getBoundingClientRect().left")>=16)
    p.click('[data-rg=l]');p.fill('#in-r','12');p.dispatch_event('#in-r','change');p.wait_for_timeout(300);ok('a typo is refused and the old rating kept','Nothing was changed' in p.inner_text('#shb') and p.input_value('#in-r')=='12,600');p.reload();ready(p);ok('specs survive a reload','Rated 12,600 pounds' in p.inner_text('#tv') and not p.errs,p.errs);p.context.close()
    p=go(b,ps=[CH],ls={'at-rigs':RIG(13500,16000)});ready(p);p.click('[data-rg=l]');p.click('#in-r');p.keyboard.press('Control+A');p.keyboard.type('12500');p.click('.pck');p.wait_for_timeout(300)
    ok('E1 type a rating, then tick the plate box once',p.is_checked('#rck') and p.input_value('#in-r')=='12,500');p.click('#in-e');p.keyboard.type('3000');p.click('[data-s=e][data-d="1"]');p.wait_for_timeout(300);ok('E1 type a number, then tap + once',p.input_value('#in-e')=='3,050',p.input_value('#in-e'));p.click('#rok');p.wait_for_timeout(500)
    x=p.evaluate("()=>{const l=[...document.querySelectorAll('#tv .al li')],i=l.findIndex(e=>/Entered ratings/.test(e.textContent));return[i,l[i]?.querySelector('.mk').className,l.findIndex(e=>/Some snow|Slick|slick/.test(e.textContent))]}");ok('E2 the entered total is yellow and below weather',x[0]>x[2]>=0 and 'm1' in x[1],x);p.context.close()
    p=go(b,ps=[CH]);ready(p);p.click('[data-rg=t]');p.fill('#rn','Test truck');p.click('#rok');p.wait_for_timeout(500);ok('a first truck can be added from the Trip tab','Test truck' in p.inner_text('#tv'));p.context.close()
    # 8 weather drives the answer
    d=wx(REAL,ALL,setw(20,90,'Heavy Snow','New snow accumulation of 6 to 10 inches possible.'));p=go(b,ps=[CH],data=d);ready(p);ok('heavy snow everywhere: wait, chains likely',p.evaluate('X.chk().TR.win.v')==2 and 'Chains look likely' in p.inner_text('#tv'));p.context.close()
    dr=copy.deepcopy(REAL);dr['roads']['mt']['roads']=[[a,'dry'] for a,_ in dr['roads']['mt']['roads']]
    d=wx(dr,ALL,setw(50,0,'Sunny'));p=go(b,'#drive',data=d,ls={'at-by2-chehalis':'2027-01-04','at-bh-chehalis':8});settle(p);ok('clear weather: no snow warnings','snow is possible' not in p.inner_text('#s-al').lower());p.context.close()
    d=wx(dr,['lookout'],setw(36,98,'Rain And Snow'));p=go(b,'#drive',data=d,ls={'at-by2-chehalis':'2027-01-04','at-bh-chehalis':8});settle(p);t=p.inner_text('#s-why')+p.inner_text('#s-al');ok('rain and snow at 36 degrees is never called "no snow"',not re.search(r'No snow is forecast at [^.]*Lookout',t) and 'Snow is in the forecast at Lookout' in t,t);p.context.close()
    # 9 missing and old data
    p=go(b,ps=[CH],down=('wx','roads'));p.wait_for_function("()=>document.querySelector('#tv .big')",timeout=90000);t=p.inner_text('#tv');ok('nothing loads: says so and gives no all-clear','didn’t load' in t and 'Looks good' not in t and 'No forecast yet' in t,t[:300]);p.context.close()
    d=copy.deepcopy(REAL)
    for k in('wa','mt','id','or'):d['roads'][k]['got']-=5*3600
    p=go(b,ps=[CH],data=d);ready(p);ok('five hour old road reports are called out','Road reports are missing or old' in p.inner_text('#tv') and p.evaluate('X.chk().TR.win.v')>=1);p.context.close()
    # 10 plan change after new reports
    p=go(b,ps=[CH]);ready(p);n=wx(REAL,ALL,setw(20,90,'Heavy Snow','New snow accumulation of 6 to 10 inches possible.'));p.context.box[0]=n
    p.clock.fast_forward(17*60*1000);p.wait_for_timeout(9000);t=p.inner_text('#tv');ok('refreshes by itself and says the plan changed','The plan changed' in t and 'to wait' in t,t[:400]);p.context.close()
    # 11 offline, with the saved copy
    p=go(b,ps=[CH],sw='allow');ready(p);p.wait_for_timeout(2500);c=p.context;ok('first visit saves the whole app',p.evaluate("async()=>{const c=await caches.open('auction-trips-4');return(await c.keys()).length}")>=15);c.down.update(('wx','roads'));c.set_offline(True);p.clock.fast_forward(9*3600*1000);p.reload();p.wait_for_function("()=>window.X&&X.chk().TR&&X.chk().TR.win",timeout=90000);p.wait_for_timeout(1500);t=p.inner_text('#tv');ok('offline: plan opens from the saved copy and says how old it is','Saved copy, 9 hours old' in t and 'Leave' in t,t[:300]);c.close()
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
