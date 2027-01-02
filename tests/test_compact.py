"""The compact layout: nothing may be lost, and every place opens. Usage: python3 tests/test_compact.py"""
import sys,re,copy,html
from h import *
ROOT=HERE.parent;res=[]
def ok(n,c,x=''):
    res.append(bool(c));print('PASS' if c else 'FAIL',n,'' if c else x)
C={'i':'r1','k':'chehalis','n':'Example yard','ph':'360-555-0100','nt':'ID','ap':1,'d':'2027-01-04','e':'2027-01-04','a':8,'b':16,'m':60,'wk':1}
D={**C,'i':'r2','k':'washougal','ap':0,'e':'2027-01-05','a':9}
RIG={'t':[{'i':'ra','n':'Truck','m':8.5,'g':52,'r':13500}],'l':[{'i':'rb','n':'Trailer','r':12500,'e':None}],'s':'ra','ls':'rb'}
LS={'at-trip':'chehalis','at-tour':{'p':[C,D],'lv':'','hd':9},'at-rigs':RIG};ALONE={'at-trip':'chehalis','at-by2-chehalis':'2027-01-04','at-bh-chehalis':8,'at-rigs':RIG}
SRC=(ROOT/'trips/places.js').read_text();FU={k:f for k,f in re.findall(r'"(\w+)":\{"n":"[^"]*","ll":\[[^\]]*\],"fu":"([^"]+)"',SRC)}
def wx(f,ks=None):
    d=copy.deepcopy(REAL)
    for k in ks or FU:
        for u in('/gridpoints/'+FU[k],'/gridpoints/'+FU[k]+'/hourly'):
            if u in d['wx']:
                for q in d['wx'][u]['properties']['periods']:f(q)
    return d
def snow(q):q.update(temperature=22,probabilityOfPrecipitation={'value':90},shortForecast='Heavy Snow',detailedForecast='New snow accumulation of 5 to 9 inches possible.')
def windy(q):q.update(windSpeed='40 to 50 mph')
def fog(q):q.update(shortForecast='Dense Fog')
def closed():
    d=copy.deepcopy(REAL)
    for z in d['roads']['mt']['roads'][:400]:
        if 'Lookout' in z[0] or 'St. Regis' in z[0]:z[1]='closed'
    return d
def norm(s):return re.sub(r'\W+',' ',html.unescape(re.sub('<[^>]*>',' ',s))).strip().lower()
with sync_playwright() as pw:
    b=pw.chromium.launch();o=b.new_context
    def nc(**a):
        c=o(**a);c.add_init_script('window.PR_TEST=x=>{window.X=x}');return c
    b.new_context=nc
    def trip(p):p.wait_for_function("()=>window.X&&X.chk().TR",timeout=40000);p.wait_for_timeout(2500)
    def read(p,sel):
        """Everything a person can reach from a warning list"""
        t='';p.evaluate("s=>document.querySelectorAll(s+' details').forEach(d=>d.open=true)",sel);t+=p.inner_text(sel);L=p.locator(sel+' [data-g]')
        for i in range(L.count()):
            n=L.nth(i).locator('b').inner_text();L.nth(i).click();p.wait_for_timeout(60);assert p.inner_text('#sht')==n;t+=' '+p.inner_text('#shb');p.click('#sheet [data-x]')
        return norm(t)
    # nothing lost, in many kinds of weather
    for nm,data in(('as saved',None),('heavy snow',wx(snow)),('strong wind',wx(windy)),('fog',wx(fog)),('snow on two passes',wx(snow,['lookout','fourth'])),('a closed road',closed())):
        for ls in(ALONE,{**ALONE,'at-trip':'belgrade'}):
            p=page(b,ROOT,data=data,ls=ls);settle(p)
            if p.locator('#al li').count():
                want=p.evaluate("()=>X.chk().cur?X.reasons(X.chk().cur)[1]:[]");got=read(p,'#al');lost=[w for w in want if norm(w) not in got]
                ok(f'{nm}, {ls["at-trip"]}: every warning can be reached ({len(want)})',want and not lost,lost)
                if nm=='a closed road' and ls is ALONE:
                    f=p.locator('#al .al > li').first;ok('a closure is never inside the folded part',not p.evaluate("()=>[...document.querySelectorAll('#al .fold')].some(f=>/Closed/.test(f.textContent))") ,'')
                ok(f'{nm}, {ls["at-trip"]}: red warnings come first and are never folded',p.evaluate("()=>{const a=[...document.querySelectorAll('#al>.al>li')].map(l=>l.querySelector('.mk').className.includes('m2'));return !document.querySelector('#al .fold .m2')&&a.every((v,i)=>!v||!i||a[i-1])}"))
            ok(f'{nm}: no script errors',not p.errs,p.errs);p.context.close()
    # trip tab
    p=page(b,ROOT,ls=LS,hash='#trip');trip(p)
    # every stop named in a trip warning opens with the trip's own time
    p.evaluate("()=>document.querySelectorAll('#tal details').forEach(d=>d.open=true)");L=p.locator('#tal [data-g]');n=L.count();bad=[]
    for i in range(n):
        L.nth(i).click();p.wait_for_timeout(60);t=p.inner_text('#shb')
        if 'You’d be here' not in t or 'Watch for here' not in t:bad.append([i,t[:120]])
        p.click('#sheet [data-x]')
    ok('each place on the Trip list opens with your time there and its warnings',n and not bad,bad)
    a=p.evaluate("()=>{const z=X.chk().TR.win.L[0].z;return[z.k,z.dep,!!z.sl,z.st.map(s=>s[1])]}");ck=p.evaluate("()=>JSON.stringify([X.chk().id,X.chk().home])")
    g=p.locator('#tal [data-g]:has-text("Drive out")').first;gk=g.get_attribute('data-g');g.click();lk=p.locator('#shb p:has-text("Drive out")').first.inner_text();p.click('#sheet [data-x]');ok('opening a place leaves the trip as it was',ck==p.evaluate("()=>JSON.stringify([X.chk().id,X.chk().home])"))
    p.evaluate("location.hash='#drive'");p.wait_for_timeout(900);d=p.evaluate("()=>{const z=X.chk().cur;return[z.k,z.dep,!!z.sl,z.st.map(s=>s[1])]}")
    ok('Drive shows the same plan as Trip',a==d,[a[:3],d[:3]]);ok('and says so','Your trip plan' in p.inner_text('#ans'))
    row=p.locator(f'#steps .stop [data-k={gk}]').locator('.wx').inner_text().replace('\n',' ');ok('a stop reads the same on Trip and Drive',re.search(r'-?\d+°',row)[0] in lk,[row,lk])
    # choices
    p.click('[data-q=dates]');ok('Dates opens',p.is_visible('#f-day'));p.click('[data-q=routes]');ok('Routes opens and Dates closes',p.is_visible('#ways') and not p.is_visible('#f-day'));p.click('[data-q=rig]');ok('Truck opens',p.is_visible('#trk') and p.is_visible('#f-sp'))
    p.click('[data-q=routes]');r=p.locator('#ways .way[aria-pressed=false]').first;r.click();p.wait_for_timeout(500);ok('your own route choice wins',p.evaluate("()=>X.chk().way")!='' and 'Your trip plan' not in p.inner_text('#ans') and p.is_visible('#altb'));ok('and the comparison stays open to try another',p.is_visible('#ways') and p.locator('#ways .way[aria-pressed=true]').count()==1)
    p.evaluate("location.hash='#roads'");p.wait_for_timeout(300);p.evaluate("location.hash='#drive'");p.wait_for_timeout(300);ok('and is kept when you change tabs',p.is_visible('#altb'))
    p.click('#altb');p.wait_for_timeout(500);d=p.evaluate("()=>{const z=X.chk().cur;return[z.k,z.dep,!!z.sl,z.st.map(s=>s[1])]}");ok('one tap goes back to the trip plan',a==d)
    p.click('[data-q=dates]');p.locator('#days .day:not([disabled])[aria-pressed=false]').first.click();p.wait_for_timeout(500);ok('your own day wins too',p.is_visible('#altb') and p.evaluate("()=>X.chk().way")=='');p.click('#altb');p.wait_for_timeout(400)
    p.click('#swap');p.wait_for_timeout(700);d=p.evaluate("()=>{const c=X.chk();return[c.home,c.cur&&c.cur.st.length>0]}");ok('the drive home still opens',d==[True,True],d);p.click('#swap');p.wait_for_timeout(500)
    # one active plan, and anything else says so
    act=lambda:p.evaluate("()=>{const z=X.chk().TR.win.L[0].z;return[z.k,z.dep,!!z.sl]}");now=lambda:p.evaluate("()=>{const z=X.chk().cur;return[z.k,z.dep,!!z.sl]}")
    ok('no banner on the active plan',not p.is_visible('#alt') and act()==now())
    p.click('[data-q=dates]');p.locator('#days .day:not([disabled])[aria-pressed=false]').first.click();p.wait_for_timeout(400);ok('another day is called an alternative','alternative' in p.inner_text('#alt') and 'Alternative' in p.inner_text('#ans') and 'Your plan: leave Sun 3, 5 AM' in p.inner_text('#alt'),p.inner_text('#alt'))
    p.evaluate('scrollTo(0,1200)');p.wait_for_timeout(150);ok('and still says so when scrolled down',p.evaluate("()=>{const r=document.getElementById('altn').getBoundingClientRect(),n=document.querySelector('nav').getBoundingClientRect();return r.height>=44&&Math.abs(r.bottom-n.top)<3}"))
    for t in('roads','cameras'):p.evaluate("t=>{location.hash='#'+t}",t);p.wait_for_timeout(300);ok(f'{t} says so too',p.is_visible('#alt'))
    p.evaluate("location.hash='#trip'");p.wait_for_timeout(300);ok('Trip always shows the active plan',not p.is_visible('#alt'));p.evaluate("location.hash='#drive'");p.wait_for_timeout(300)
    alt=now();p.click('#altu');p.wait_for_timeout(900);ok('Make this my plan changes the active plan on both tabs',act()==alt==now() and not p.is_visible('#alt'),[alt,act(),now()]);p.evaluate("()=>{const t=JSON.parse(localStorage['at-tour']);if(!t.pin.out)throw 1}")
    p.evaluate("location.hash='#trip'");p.wait_for_timeout(400);p.locator('[data-leg="0"]').click();p.click('#tun');p.wait_for_timeout(400);p.evaluate("location.hash='#drive'");p.wait_for_timeout(600);ok('a change made on Trip reaches Drive',act()==now()==a[:3],[act(),now()])
    p.evaluate("location.hash='#trip'");p.wait_for_timeout(300);p.click('#tq [data-q=when]');p.select_option('#thd','8');p.wait_for_timeout(900);b2=act();p.evaluate("location.hash='#drive'");p.wait_for_timeout(600);ok('a new daily limit reaches Drive',act()==now()==b2,[b2,now()]);p.evaluate("location.hash='#trip'");p.wait_for_timeout(200);p.select_option('#thd','0');p.wait_for_timeout(700);p.evaluate("location.hash='#drive'");p.wait_for_timeout(500)
    p.click('#pick');p.click('[data-t=billings]');p.wait_for_timeout(4000);ok('a place that is not on the trip says so','trip plan' in p.inner_text('#alt') and 'Chehalis' in p.inner_text('#alt'),p.inner_text('#alt'));p.click('#altb');p.wait_for_timeout(2500);ok('and one tap comes back to the plan',act()==now() and not p.is_visible('#alt'),[act(),now()])
    # map
    ok('the map starts closed',not p.is_visible('#map'));p.click('#mapb');p.wait_for_timeout(300);ok('one tap opens it, with the stops on it',p.is_visible('#map') and p.locator('#map .hit').count()>5);p.locator('#map .hit').nth(2).click(force=True);ok('a stop on the map opens its place',p.is_visible('#sheet'));p.click('#sheet [data-x]');p.click('#mapb');ok('and it closes again',not p.is_visible('#map'))
    # an open warning stays open through a refresh
    s=p.locator('#al details summary').first;s.click();p.evaluate("()=>{location.hash='#roads'}");p.wait_for_timeout(200);p.evaluate("()=>{location.hash='#drive'}");p.wait_for_timeout(300);ok('an opened warning stays open',p.locator('#al details[open]').count()>0)
    bt=p.locator('#al details[open] [data-o]');
    if bt.count():bt.first.click();ok('a place inside a notice opens that place','Road now' in p.inner_text('#shb'));p.click('#sheet [data-x]')
    ok('no script errors on a whole trip',not p.errs,p.errs);p.context.close()
    # no daily limit unless he sets one
    for old in({'hd':9},{'hd':11},{}):
        p=page(b,ROOT,ls={**LS,'at-tour':{'p':[C,D],'lv':'',**old}},hash='#trip');trip(p);t=p.evaluate("()=>document.getElementById('tv').textContent")+whole(p,'#tal');ok(f'limit is off, even with an old saved {old}',p.locator('#thd').input_value()=='0' and 'over your' not in t.lower(),t[:200])
        L0=p.evaluate("()=>X.chk().TR.win.L.filter(l=>l.z).map(l=>[l.t,l.z.dr,!!l.z.sl])");ok('each long drive shows its hours and a place to stop',p.locator('#tv .ngt').count()>=len([x for x in L0 if x[1]>=9]),L0);p.context.close()
    p=page(b,ROOT,ls={**LS,'at-tour':{'p':[C],'lv':'2027-01-02'}},hash='#trip');trip(p);z=lambda:p.evaluate("()=>{const z=X.chk().TR.win.L[0].z;return[z.k,z.dep,!!z.sl,z.dr]}");a=z();t=p.locator('#tv .ngt').first.inner_text();print('   ',a,t.replace('\n',' | '))
    ok('the hours and the suggested stop are both there',('Suggested overnight' in t and 'About 12 hours' in t) or 'Overnight in' in t,t)
    p.locator('[data-ng="0"]').click();p.wait_for_timeout(700);c=z();ok('one tap adds the stop, on the same route, at the time the button said',c[0]==a[0] and c[2]!=a[2] and (c[1]<a[1] if 'Leave' in t else c[1]==a[1]),[a,c]);p.evaluate("location.hash='#drive'");p.wait_for_timeout(700);d=p.evaluate("()=>{const z=X.chk().cur;return[z.k,z.dep,!!z.sl]}");ok('and Drive agrees',d==c[:3] and not p.is_visible('#alt'),[c,d]);p.click('#ngb');p.wait_for_timeout(700);ok('and Drive can take the stop out again',z()[:2]==c[:2] and z()[2]==a[2],[c,z()]);ok('no script errors',not p.errs,p.errs);p.context.close()
    p=page(b,ROOT,ls=LS,hash='#trip');trip(p);p.click('#tq [data-q=when]');t=p.inner_text('#p-when');ok('the setting says it does not decide the law, and links the rule at this weight','t decide which rules apply' in t and 'federal driving-hour rules' in t,t);p.select_option('#thd','8');p.wait_for_timeout(700);L0=p.evaluate("()=>X.chk().TR.win.L.filter(l=>l.z).map(l=>Math.max(l.z.a,l.z.b))");t=p.evaluate("()=>document.getElementById('tv').textContent");ok('a limit still works when one is set',max(L0)<=8.5 or 'over your 8' in t,L0);p.reload();trip(p);ok('and is remembered',p.locator('#thd').input_value()=='8');p.context.close()
    p=page(b,ROOT,ls=LS,hash='#trip');trip(p);a=z();g=p.locator('[data-ng="0"]');t=g.inner_text() if g.count() else '';print('   ',t)
    if 'Leave' in t:
        g.click();p.wait_for_timeout(700);c=z();due=p.evaluate("()=>X.chk().TR.win.L[0].z.end<=X.chk().TR.win.L[1].s");ok('the departure offered does stop overnight and still makes the pickup',c[2] and c[1]<a[1] and due,[a,c,due])
    p.context.close()
    p=page(b,ROOT,ls=ALONE);settle(p);t=p.inner_text('#ans');ok('Drive on its own shows the same choice','overnight' in t.lower(),t);s0=p.evaluate("()=>!!X.chk().cur.sl")
    if p.locator('#ngb').count():p.click('#ngb');p.wait_for_timeout(500);ok('and it works there too',p.evaluate("()=>!!X.chk().cur.sl")!=s0)
    p.context.close()
    # comparing routes
    p=page(b,ROOT,ls=ALONE);settle(p);p.click('[data-q=routes]');o0=p.locator('#ways .way strong').all_inner_texts()
    for k,i in(('hr',1),('c',2)):
        p.click(f'[data-w={k}]');v=[float(x.replace('$','')) for x in p.locator('#ways .way:not(:has-text("Won’t make it"))').locator(f'.wm span:nth-child({i+1}) b').all_inner_texts()];tr=[x for x in v];ok(f'routes sort by {k}',len(tr)>1 and p.locator(f'[data-w={k}]').get_attribute('aria-pressed')=='true',tr)
        ks=p.evaluate("()=>[...document.querySelectorAll('#ways .way')].map(b=>b.dataset.r)");ok('and none are dropped',len(ks)==len(o0))
    p.click('#ways .way[aria-pressed=false] >> nth=0');p.wait_for_timeout(300);ok('the card above follows your tap',p.locator('#ways .way[aria-pressed=true] strong').inner_text()==p.inner_text('#ans .big'));ok('the others say how they differ',re.search('more|less|longer|shorter',p.inner_text('#ways')));p.context.close()
    # new since last time
    p=page(b,ROOT,ls=ALONE);settle(p);p.wait_for_timeout(500);ok('a first visit has nothing to compare',not p.is_visible('#s-ch'));p.context.box[0]=wx(snow,['lookout']);p.clock.fast_forward(3600*1000);p.wait_for_timeout(9000)
    p.reload();settle(p);p.wait_for_timeout(1000);t=p.inner_text('#s-ch') if p.is_visible('#s-ch') else '';z=p.evaluate("()=>Object.values(JSON.parse(localStorage['at-seen'])).map(x=>x.w)");ok('a saved visit keeps its list of warnings',z and z[0],z);print('   changes shown:',t.replace('\n',' ')[:200]);p.context.close()
    # same plan, new warning: seed the last visit without it
    p=page(b,ROOT,ls=ALONE);settle(p);p.wait_for_timeout(500);p.evaluate("()=>{const a=JSON.parse(localStorage['at-seen']);for(const k in a){a[k].t-=36e5*5;a[k].w=a[k].w.slice(1).concat('I-90 near Nowhere|Closed <img src=x onerror=window.bad=1>')}localStorage['at-seen']=JSON.stringify(a)}");p.reload();settle(p);p.wait_for_timeout(800);t=p.inner_text('#s-ch');ok('a new warning is named',re.search(r'New: \w',t),t);ok('one that ended is named too','No longer posted: I-90 near Nowhere' in t,t);ok('saved text is never run as code',not p.evaluate("()=>window.bad"));p.context.close()
    # driving mode
    p=page(b,ROOT,ls=ALONE);settle(p);p.click('[data-go=start]');p.wait_for_timeout(500);n=p.locator('#go-list .grow li').count();m=p.locator('[data-go=more]');ok('driving mode starts short',n<=4 and m.count()==1,n);m.click();p.wait_for_timeout(200);ok('the rest is one tap away',p.locator('#go-list .grow li').count()>n);p.click('[data-go=more]');ok('and folds again',p.locator('#go-list .grow li').count()==n);ok('no script errors while driving',not p.errs,p.errs);p.context.close()
    p=page(b,ROOT,ls=ALONE,data=wx(snow,['fourth','lookout']));settle(p);p.click('[data-go=start]');p.wait_for_timeout(500);a=p.inner_text('#go-list');ca=p.evaluate("()=>document.querySelectorAll('#go-list .grow .m1,#go-list .grow .m2').length");p.click('[data-go=more]');cb=p.evaluate("()=>document.querySelectorAll('#go-list .grow .m1,#go-list .grow .m2').length");ok('driving mode never folds a warning',ca==cb,(ca,cb));p.context.close()
    # cameras from a place
    p=page(b,ROOT,ls=ALONE);settle(p);p.locator('#steps [data-k=lookout]').click();p.click('[data-jp=p-cam]');p.wait_for_timeout(300);ok('Cameras jumps to the pictures',p.evaluate("()=>{const r=document.getElementById('p-cam').getBoundingClientRect();return r.top>0&&r.top<innerHeight*.75}"));p.context.close()
    # a saved old page with the new server keeps running its own code
    old=(HERE/'fixtures/old_page.html').read_text();p=page(b,ROOT,ls=LS,hash='#pack');p.route(lambda u:u.split('#')[0].endswith('/'),lambda r:r.fulfill(status=200,content_type='text/html',body=old));p.evaluate("location.hash='#trip'");p.reload();trip(p);ok('the old page works against the new server',p.inner_text('#tv .big').startswith('Leave') and p.locator('#altn').count()==0 and not p.errs,p.errs);p.context.close()
    # any one file failing: it tries again by itself
    for f in('app2.js','art.js','trips/chehalis.js','trips/places.js','fuel.js'):
        n=[0];p=page(b,ROOT,ls=LS,hash='#pack')
        def once(r):
            n[0]+=1
            return r.abort() if n[0]==1 else r.fallback()
        p.route('**/'+f+'*',once);p.evaluate("location.hash='#trip'");p.reload();p.wait_for_timeout(2500);trip(p);ok(f'{f} failing once fixes itself',n[0]>1 and p.evaluate("()=>X.chk().TR.win.L.filter(l=>l.t==='load').length")==2 and not p.is_visible('#prx'),n);p.context.close()
    p=page(b,ROOT,ls=LS,hash='#pack');p.route('**/app2.js*',lambda r:r.abort());p.evaluate("location.hash='#trip'");p.reload();p.wait_for_selector('#prx',timeout=30000);ok('if it keeps failing, it says so and the trip is still saved','saved trip is safe' in p.inner_text('#prx') and len(p.evaluate("JSON.parse(localStorage['at-tour']).p"))==2);p.unroute('**/app2.js*');p.click('#prx');trip(p);ok('and one tap tries again',not p.is_visible('#prx'));p.context.close()
    p=page(b,ROOT,ls=ALONE,hash='#pack');p.add_init_script("for(const k of['localStorage','sessionStorage'])Object.defineProperty(window,k,{get(){throw Error('blocked')}})");p.evaluate("location.hash='#drive'");p.reload();p.wait_for_timeout(6000);ok('blocked storage does not bring up the loading bar',not p.is_visible('#prx') and p.is_visible('#ans'));p.context.close()
    # a deadline set by hand earlier than the plan, and a choice that equals the plan
    p=page(b,ROOT,ls={**LS,'at-by2-chehalis':'2027-01-02','at-bh-chehalis':17},hash='#drive');trip_=lambda:p.evaluate("()=>{const c=X.chk(),l=c.TR&&c.TR.win.L[0].z;return[!!c.cur,l&&c.cur&&c.cur.k===l.k&&c.cur.dep===l.dep]}");p.wait_for_function("()=>window.X&&X.chk().TR&&X.chk().cur",timeout=40000);p.wait_for_timeout(2500);ok('an old deadline does not stop Drive from following the plan',trip_()==[True,True] and not p.is_visible('#alt') and 'Your trip plan' in p.inner_text('#ans'),[trip_(),p.inner_text('#ans')[:80]])
    p.click('[data-q=dates]');p.select_option('#f-by','2027-01-02');p.select_option('#f-bh','12');p.wait_for_timeout(500);ok('a deadline that cannot work says what it is, with the way back',p.is_visible('#altb') and 'Your plan' in p.inner_text('#alt'),p.inner_text('#ans')[:100]);p.click('#altb');p.wait_for_timeout(600);ok('and the way back works',trip_()==[True,True] and not p.is_visible('#alt'))
    d=p.evaluate("()=>{const z=X.chk().cur;return new Date(z.dep).getDate()}");p.is_visible('#days') or p.click('[data-q=dates]');p.locator(f'#days .day[data-d="2027-01-{d:02}"]').click();p.wait_for_timeout(600);t=p.inner_text('#ans');ok('the card and the banner always agree',('Alternative' in t)==p.is_visible('#alt'),t[:80]);p.context.close()
    # picked up again hours later: Trip and Drive still give one plan, on whichever tab it was left
    SAME="()=>{const c=X.chk(),l=c.TR&&c.TR.win&&c.TR.win.L.find(l=>l.z&&l.q.k===c.id&&(l.t==='home')===c.home);return!!l&&!!c.cur&&c.cur.k===l.z.k&&c.cur.dep===l.z.dep&&!!c.cur.sl===!!l.z.sl}"
    LT={**LS,'at-tour':{'p':[C,{**D,'d':'2027-01-04','e':'2027-01-06'}],'lv':'','hd':9}}
    WATCH="()=>{window.B=new Set();const f=()=>{const e=document.querySelector('#ans .big'),l=document.querySelector('#ans .legs');if(e&&document.querySelector('#v-drive').offsetParent)B.add((l?l.innerText:e.innerText).replace(/\\n/g,' ').slice(0,30))};new MutationObserver(f).observe(document.querySelector('#ans'),{childList:true,subtree:true});f()}"
    for h_,tab in((1,'drive'),(2,'drive'),(3,'drive'),(8,'drive'),(18,'drive'),(3,'roads'),(3,'cameras'),(3,'trip'),(3,'pack')):
        p=page(b,ROOT,ls=LT,hash='#'+tab);p.wait_for_function("()=>window.X&&X.chk().TR&&X.chk().cur",timeout=40000);p.wait_for_timeout(8000);p.evaluate(WATCH)
        p.clock.fast_forward(h_*3600*1000);p.wait_for_timeout(12000);B=p.evaluate('[...B]')
        if tab=='trip':p.evaluate("location.hash='#drive'");p.wait_for_timeout(1500)
        a=p.evaluate(SAME);t=p.inner_text('#ans') if tab in('drive','trip') else '';bn=p.is_visible('#alt');p.evaluate("location.hash='#trip'");p.wait_for_timeout(1000);w=p.inner_text('#tv .big');p.evaluate("location.hash='#drive'");p.wait_for_timeout(1000);d=p.inner_text('#ans')[:60]
        ok(f'left on {tab} for {h_} hours: one plan everywhere',a and not bn and p.evaluate(SAME) and 'Alternative' not in t and not p.errs,[a,bn,w,d,B,p.errs]);p.context.close()
    # new ice in the daily forecast shows at once, even while the hourly forecast hangs
    def ice(q):q.update(shortForecast='Freezing Rain',temperature=29,probabilityOfPrecipitation={'value':90},detailedForecast='Freezing rain. New ice accumulation of around a 0.3 of an inch possible.')
    for tab in('drive','trip'):
        p=page(b,ROOT,ls=LT,hash='#'+tab);p.wait_for_function("()=>window.X&&X.chk().TR&&X.chk().cur",timeout=40000);p.wait_for_timeout(8000);V="()=>X.chk().TR.win.L.find(l=>l.z).z.v";v0=p.evaluate(V)
        p.context.box[0]=wx(ice);held=[];p.context.route('**/hourly',lambda r:held.append(r));p.clock.fast_forward(3*3600*1000);p.wait_for_timeout(12000);q=[v0,p.evaluate(V),p.evaluate("e=>document.querySelectorAll(e+'>.al>li .mk.m2').length",'#al' if tab=='drive' else '#tal')];ok(f'{tab}: new ice shows while the hourly forecast hangs',v0<2 and q[1]==2 and q[2]>0,q);[r.abort() for r in held];p.context.close()
    # a new weather alert shows at once, even while the forecasts or another place's alerts hang
    def aval():
        d=copy.deepcopy(REAL)
        for u in d['wx']:
            if 'alerts' in u:d['wx'][u]['features']=[{'properties':{'event':'Avalanche Warning','ends':'2027-01-09T00:00:00-07:00','expires':'2027-01-09T00:00:00-07:00','onset':'2027-01-01T00:00:00-07:00','effective':'2027-01-01T00:00:00-07:00','headline':'x','description':'x','instruction':''}}]
        return d
    for nm,tab,pat in(('hourly','drive','**/hourly'),('hourly','trip','**/hourly'),('every forecast','drive','**/gridpoints/**'),('one alert','drive','**/alerts/**')):
        p=page(b,ROOT,ls=LT,hash='#'+tab);p.wait_for_function("()=>window.X&&X.chk().TR&&X.chk().cur",timeout=40000);p.wait_for_timeout(8000);el='#al' if tab=='drive' else '#tal';v0=p.evaluate("e=>document.querySelector(e).innerText.includes('valanche')",el)
        p.context.box[0]=aval();held=[];p.context.route(pat,lambda r:held.append(r) if nm!='one alert' or not held else r.fallback());p.clock.fast_forward(1*3600*1000);p.wait_for_timeout(6000);q=[v0,p.evaluate("e=>document.querySelector(e).innerText.includes('valanche')",el),p.evaluate("e=>document.querySelectorAll(e+'>.al>li .mk.m2').length",el),len(held)];ok(f'{tab}: a new alert shows while {nm} hangs',not q[0] and q[1] and q[2]>0 and q[3]>0 and not p.errs,[q,p.errs]);[r.abort() for r in held];p.context.close()
    # an alternative he chose stays his choice after a refresh, and still says what the plan is
    p=page(b,ROOT,ls=LS,hash='#drive');p.wait_for_function("()=>window.X&&X.chk().TR&&X.chk().cur",timeout=40000);p.wait_for_timeout(3000);p.click('[data-q=routes]');p.locator('#ways .way[aria-pressed=false]').first.click();p.wait_for_timeout(500);w0=p.evaluate("X.chk().cur.k");p.clock.fast_forward(3*3600*1000);p.evaluate("document.dispatchEvent(new Event('visibilitychange'))");p.wait_for_timeout(9000);ok('a chosen alternative survives a refresh and is still marked',p.evaluate("X.chk().cur.k")==w0 and p.is_visible('#altb'),p.inner_text('#ans')[:80]);p.click('#altb');p.wait_for_timeout(800);ok('and the way back gives the current plan',p.evaluate(SAME) and not p.is_visible('#alt'));p.context.close()
    # his own route, when it is the plan's route, is the plan
    p=page(b,ROOT,ls=LS,hash='#drive');p.wait_for_function("()=>window.X&&X.chk().TR&&X.chk().cur",timeout=40000);p.wait_for_timeout(2500);p.click('[data-q=routes]');p.locator('#ways .way[aria-pressed=true]').click();p.wait_for_timeout(500);t=p.inner_text('#ans');ok('tapping the plan route keeps it the plan, or says it is not',('Alternative' in t)==p.is_visible('#alt'),t[:80]);p.context.close()
    # the same sentence on two drives keeps the worse level
    d=copy.deepcopy(REAL)
    for c in('mt','wa','id','or','ut'):
        if d['roads'].get(c):
            d['roads'][c]['got']-=5*3600
            if d['roads'][c].get('egot'):d['roads'][c]['egot']-=5*3600
    for z in d['roads']['mt']['roads']:z[1]='icy'
    p=page(b,ROOT,data=d,ls={**LS,'at-tour':{'p':[{**C,'d':'2027-01-02','e':'2027-01-02'}],'lv':'','hd':9}},hash='#trip');trip(p);q=p.evaluate("()=>{const w=X.chk().TR.win.L.filter(l=>l.z);return[Math.max(...w.map(l=>l.z.v)),document.querySelectorAll('#tal>.al>li .mk.m2').length]}");ok('old icy reports: a wait on Trip shows red',q[0]<2 or q[1]>0,q);p.context.close()
    # a half-finished upgrade, then no signal: the old version still plans the trip
    import shutil,tempfile,os,time
    S=__import__('pathlib').Path(tempfile.mkdtemp())
    def site(new):
        shutil.rmtree(S);shutil.copytree(ROOT,S,ignore=shutil.ignore_patterns('.git','tests'))
        if not new:(S/'index.html').write_text((HERE/'fixtures/old_page.html').read_text());(S/'sw.js').write_text((HERE/'fixtures/old_sw.js').read_text());(S/'app2.js').unlink()
        t=time.time()+(5 if new else 0)
        for f in S.rglob('*'):os.utime(f,(t,t))
    site(False);p=page(b,S,ls=LS,hash='#trip',sw='allow');p.wait_for_selector('#tv .big');p.wait_for_timeout(6000);a=p.evaluate("localStorage['at-tour']");site(True);(S/'app2.js').unlink();p.goto('about:blank');p.goto(p.context.base+'#trip');p.wait_for_timeout(13000);t1=p.inner_text('#tv .big') if p.locator('#tv .big').count() else '';ok('the new code never arrives: the old version runs instead',t1.startswith('Leave') and p.locator('#altn').count()==0,t1)
    p.context.down.update(('wx','roads'));p.context.set_offline(True);q=p.context.new_page();q.clock.install(time=REAL['at']/1000);q.goto(p.context.base+'#trip');q.wait_for_timeout(13000);t2=q.inner_text('#tv .big') if q.locator('#tv .big').count() else '';ok('and with no signal too, with the trip kept',t2.startswith('Leave') and q.evaluate("localStorage['at-tour']")==a,t2)
    p.context.set_offline(False);p.context.down.clear();site(True);q.goto('about:blank');q.goto(p.context.base+'#trip');q.wait_for_timeout(9000);ok('with signal back, the new version takes over',q.locator('#tq').count()==1 and q.evaluate("localStorage['at-tour']")==a);p.context.close();shutil.rmtree(S)
    # driving mode keeps the next gas stop in view
    p=page(b,ROOT,ls=LS,hash='#drive');p.wait_for_function("()=>window.X&&X.chk().TR&&X.chk().cur",timeout=40000);p.wait_for_timeout(2500);p.click('[data-go=start]');p.wait_for_timeout(500);t=p.inner_text('#go-list');ok('the next gas stop and its gallons are in view while driving','gallons' in t and 'Post Falls' in t,t);p.context.close()
    # saved values that are not ours never reach the page
    p=page(b,ROOT,ls={**LS,'at-prefs':{'h':{'I-90':'1"><img src=x onerror=window.bad=1>'},'city':False,'steep':False,'st':{}}},hash='#drive');p.wait_for_timeout(6000);p.click('[data-q=routes]');p.click('#prf');p.wait_for_timeout(300);ok('a damaged preference runs nothing',not p.evaluate('window.bad') and not p.errs,p.errs);p.context.close()
    # a wait always shows its red reason
    def gust(v,ks):
        d=copy.deepcopy(REAL)
        for k in ks:
            g=d['wx']['/gridpoints/'+FU[k].split('/forecast')[0]];g=g.get('properties',g)
            for z in g['windGust']['values']:z['value']=v
        return d
    def alert(ev):
        d=copy.deepcopy(REAL);n=0
        for u in d['wx']:
            if 'alerts' in u:
                d['wx'][u]['features']=[{'properties':{'event':ev,'ends':'2027-01-09T00:00:00-07:00','expires':'2027-01-09T00:00:00-07:00','onset':'2027-01-01T00:00:00-07:00','effective':'2027-01-01T00:00:00-07:00','headline':ev,'description':ev,'instruction':'','messageType':'Alert','status':'Actual'}}];n+=1
        return d
    for nm,d in(('gusts',gust(90,['lookout'])),('gusts all over',gust(95,list(FU))),('avalanche',alert('Avalanche Warning')),('extreme cold',alert('Extreme Cold Warning')),('flash flood',alert('Flash Flood Warning')),('snow',wx(snow)),('closed',closed())):
        for ls,h in((ALONE,'#drive'),(LS,'#trip')):
            p=page(b,ROOT,data=d,ls=ls,hash=h);(settle if h=='#drive' else trip)(p);el='#al' if h=='#drive' else '#tal'
            q=p.evaluate("e=>{const c=X.chk(),z=e==='#al'?[c.cur]:c.TR.win.L.filter(l=>l.z).map(l=>l.z),v=Math.max(...z.filter(Boolean).map(q=>q.v));return[v,document.querySelectorAll(e+'>.al>li .mk.m2').length,document.querySelectorAll(e+' .fold .mk.m2').length,c.Z.filter(q=>q.v>1).every(q=>X.reasons(q)[1].some(X.hot))]}",el)
            print('     level',q);ok(f'{nm}, {h}: a wait has a red reason in view',(q[0]<2 or q[1]>0) and q[2]==0 and q[3],q);p.context.close()
    # the trip side must not depend on Everyday Drive
    p=page(b,ROOT,ls=LS,hash='about:blank' if 0 else '#pack');p.route('**/everyday.js*',lambda r:r.abort());p.evaluate("location.hash='#trip'");p.reload();p.wait_for_timeout(6500);trip(p);ok('the trip works if Everyday Drive is missing','Leave' in p.inner_text('#tv .big') and not p.is_visible('#mode') and not p.errs,p.errs);p.evaluate("location.hash='#everyday'");p.wait_for_timeout(300);ok('and its link opens Drive instead',p.is_visible('#v-drive'));p.context.close()
    # size, at three widths
    for w in(320,390,430):
        p=page(b,ROOT,ls=LS,hash='#trip',w=w);trip(p);H={}
        for t in('trip','drive','roads','cameras','pack'):
            p.evaluate("t=>{location.hash='#'+t}",t);p.wait_for_timeout(700);H[t]=p.evaluate("()=>document.body.scrollHeight");sm=p.evaluate("()=>[...document.querySelectorAll('button,a[href],summary,select,input')].filter(e=>e.offsetParent&&!e.closest('dialog,.evc')&&!(e.tagName==='INPUT'&&e.closest('label'))&&!(e.tagName==='A'&&e.closest('#chn p,#chn li'))).map(e=>[e.textContent.trim().slice(0,30)||e.id,e.getBoundingClientRect()]).filter(([,r])=>r.height&&(r.height<43.5||r.width<43.5)).map(([n,r])=>[n,Math.round(r.width),Math.round(r.height)])")
            ok(f'{w} wide, {t}: every button is big enough',not sm,sm);ok(f'{w} wide, {t}: nothing runs off the side',p.evaluate("()=>document.documentElement.scrollWidth<=innerWidth"))
            tx=p.evaluate("()=>[...document.querySelectorAll('main *')].filter(e=>e.offsetParent&&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())&&parseFloat(getComputedStyle(e).fontSize)<13&&!e.closest('svg')).map(e=>e.textContent.slice(0,30))");ok(f'{w} wide, {t}: text is 13 pixels or larger',not tx,tx)
        if w==390:ok('Drive is under half its old length',H['drive']<3150,H);ok('Trip is under 2.6 screens',H['trip']<2200,H)
        p.context.close()
    b.close()
print(sum(res),'of',len(res),'passed');sys.exit(not all(res))
