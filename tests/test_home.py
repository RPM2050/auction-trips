"""Home, Trips, Drive and More, and the driving screen. Usage: python3 tests/test_home.py"""
import sys,copy
from h import *
ROOT=HERE.parent;res=[]
def ok(n,c,x=''):
    res.append(bool(c));print('PASS' if c else 'FAIL',n,'' if c else str(x)[:500])
C={'i':'r1','k':'chehalis','n':'Example yard','ph':'360-555-0100','nt':'ID','ap':1,'d':'2027-01-04','e':'2027-01-04','a':8,'b':16,'m':60,'wk':1}
D={**C,'i':'r2','k':'washougal','ap':0,'e':'2027-01-05','a':9}
RIG={'t':[{'i':'ra','n':'Ram 3500','m':8.5,'g':52,'r':13500}],'l':[{'i':'rb','n':'Flatbed','r':12500,'e':None}],'s':'ra','ls':'rb'}
P=lambda i,n,u='Business':{'i':i,'n':n,'c':'business','u':u,'s':0,'t':1000,'q':0,'a':'1 Example St'}
PL={'at-pl':{'v':1,'p':[P('p001','Hardware store'),P('p002','Cabin','Personal')],'d':[],'u':[],'r':[]}}
LS={'at-trip':'chehalis','at-tour':{'p':[C,D],'lv':'','hd':9},'at-rigs':RIG,**PL}
with sync_playwright() as pw:
    b=pw.chromium.launch();o=b.new_context
    def nc(**a):
        c=o(**a);c.add_init_script('window.PR_TEST=x=>{window.X=x}');return c
    b.new_context=nc
    def go(ls,h='',ms=8000,**k):
        p=page(b,ROOT,ls=ls,hash=h,**k);p.wait_for_timeout(ms);return p
    on=lambda p:p.locator('nav a[aria-current=page]').inner_text().strip();to=lambda p,n:(p.locator('nav a',has_text=n).click(),p.wait_for_timeout(900))
    SAME="()=>{const c=X.chk(),l=c.TR.win.L.find(l=>l.z);return!!c.cur&&c.cur.k===l.z.k&&c.cur.dep===l.z.dep&&!!c.cur.sl===!!l.z.sl}"
    p=go(LS);t=p.inner_text('#hv');ok('it opens on Home, with the next trip',on(p)=='Home' and 'Chehalis and Washougal' in t and 'Leave Sun 3' in t,t)
    ok('four tabs, always there',p.locator('nav a').all_inner_texts()==['Home','Trips','Drive','More'] or [x.strip() for x in p.locator('nav a').all_inner_texts()]==['Home','Trips','Drive','More']);ok('Home shows the truck, places and quick entry',all(x in t for x in('Ram 3500','Flatbed','Hardware store','Log miles','Add receipt','New trip')),t)
    ok('Home fits near one screen',p.evaluate('document.body.scrollHeight')<1150,p.evaluate('document.body.scrollHeight'));w=p.locator('#hal .al>li').count();ok('Home shows the worst warnings, with the rest a tap away',w>=3 and p.locator('#hal .al>li:visible').count()>=3 and p.is_visible('#hall'),t);hw=[x.strip() for x in p.locator('#hal .al>li:visible').all_inner_texts()];p.evaluate("location.hash='#trip'");p.wait_for_timeout(700);tw=[x.strip() for x in p.locator('#tal .al>li').all_inner_texts()];ok('and they read the same as on Trips',hw==tw[:len(hw)],[hw,tw]);p.evaluate("location.hash='#home'");p.wait_for_timeout(700);p.locator('#hal [data-g]').first.click();p.wait_for_timeout(500);ok('a warning opens its place',p.evaluate("document.getElementById('sheet').open"));p.click('#sheet [data-x]')
    for n,h in(('Trips','#v-trip'),('Drive','#v-drive'),('More','#v-more'),('Home','#v-home')):
        to(p,n);ok(f'{n} opens and is marked',p.is_visible(h) and on(p)==n and p.locator('main>div:visible').count()==1)
    to(p,'Trips');h1=p.inner_text('#tv .big');ok('editing waits behind one button',not p.is_visible('#tq') and p.is_visible('#ted') and p.is_visible('#tst'));p.click('#ted');p.wait_for_timeout(300);ok('Edit trip has dates, pickups and truck',p.locator('#tq button:visible').count()==3);p.click('[data-q=pickups]');ok('pickups are in there',p.locator('[data-pe]:visible').count()==3);p.click('#ted');ok('Done puts it away',not p.is_visible('#tq') and p.locator('#tv .pan:visible').count()==0)
    to(p,'Drive');ok('Drive is the same plan',p.evaluate(SAME) and 'Your trip plan' in p.inner_text('#ans') and not p.is_visible('#alt'));bx=p.locator('#ans .act [data-go=start]').bounding_box();ok('Start drive is the big first button',bx['width']>300 and bx['height']>=56,bx);ok('Drive has Plan, Roads and Cameras',p.locator('#mode button:visible').all_inner_texts()==['Plan','Roads','Cameras'])
    for m,v in(('roads','#v-roads'),('cameras','#v-cameras'),('drive','#v-drive')):p.click(f'[data-m={m}]');p.wait_for_timeout(600);ok(f'{m} is part of Drive',p.is_visible(v) and on(p)=='Drive')
    p.click('#ded');p.wait_for_timeout(200);ok('dates, routes and truck open on Drive',p.locator('#dq button:visible').count()==3 and p.is_visible('#p-dates'));p.click('#ded');p.wait_for_timeout(200);ok('and close',not p.is_visible('#dq') and not p.is_visible('#p-dates'))
    to(p,'More')
    for k,x in(('mi','Miles'),('co','Costs'),('rg','truck'),('pf','oute'),('rs','Road report')):p.click(f'[data-mv={k}]');p.wait_for_timeout(300);ok(f'More opens {k}',x.lower() in p.inner_text('#sheet').lower(),p.inner_text('#sheet')[:100]);p.click('#sheet [data-x]')
    for h,v in(('#pack','#v-pack'),('#everyday','#v-go')):p.click(f'#mv a[href="{h}"]');p.wait_for_timeout(500);ok(f'More opens {h}, with the tabs still there',p.is_visible(v) and p.is_visible('nav') and on(p)=='More');to(p,'More')
    p.evaluate("location.hash='#everyday'");p.wait_for_timeout(400);p.locator('.tile.pl').first.click();p.wait_for_timeout(300);q=p.evaluate("()=>[document.getElementById('evbar').getBoundingClientRect().bottom,document.querySelector('nav').getBoundingClientRect().top]");ok('the Go bar sits above the tabs',abs(q[0]-q[1])<3,q);ok('no script errors',not p.errs,p.errs);p.context.close()
    # start drive from Home
    p=go(LS);p.context.grant_permissions(['geolocation']);p.context.set_geolocation({'latitude':47.29,'longitude':-115.1,'accuracy':20});p.click('#hst');p.wait_for_timeout(2500);t=p.inner_text('#go');ok('Start drive on Home opens the driving screen on the plan',p.is_visible('#go') and p.evaluate(SAME) and 'Chehalis' in t,t);ok('it shows arrival, miles left, the next pass and gas',' miles' in t and 'Pacific' in p.inner_text('.geta') and 'Lookout' in t and 'gallons' in t,t)
    p.locator('#go [data-cam]').first.click();p.wait_for_timeout(600);ok('cameras open over the drive',p.evaluate("document.getElementById('sheet').open") and 'amera' in p.inner_text('#shb'));p.keyboard.press('Escape');p.wait_for_timeout(300);ok('closing them keeps the drive going',p.is_visible('#go') and not p.evaluate("document.getElementById('sheet').open"))
    p.click('#go-x');p.wait_for_timeout(400);to(p,'Home');ok('Home offers to resume it','Resume drive' in p.inner_text('#hst'));p.click('#hst');p.wait_for_timeout(600);ok('and does',p.is_visible('#go'));p.click('[data-go=end]');p.wait_for_timeout(400);to(p,'Home');ok('ending it clears that','Start drive' in p.inner_text('#hst'));p.context.close()
    # moving
    p=go(LS,ms=100);p.context.grant_permissions(['geolocation']);p.add_init_script("navigator.geolocation.watchPosition=f=>{setTimeout(()=>f({coords:{latitude:47.29,longitude:-115.1,accuracy:10,speed:25}}),50);return 1};navigator.geolocation.clearWatch=()=>{}");p.reload();p.wait_for_timeout(8000);p.click('#hst');p.wait_for_timeout(1000);p.locator('#go [data-lk]').first.click();p.wait_for_timeout(300);ok('while moving, details wait','Pull over first' in p.inner_text('#sheet'));p.click('#rid');p.wait_for_timeout(500);ok('a passenger can look','Pull over' not in p.inner_text('#sheet'));p.keyboard.press('Escape');ok('critical warnings never wait','Road: ' in p.inner_text('#go-list') or 'packed' in p.inner_text('#go-list'),p.inner_text('#go-list'));p.context.close()
    # quick entry from Home
    p=go({**LS,**PL});p.click('#hmi');p.fill('#mqn','12');p.click('#mqk');p.wait_for_timeout(300);ok('miles from Home: a number and Save',p.evaluate("JSON.parse(localStorage['at-mi']).e.length")==1)
    with p.expect_file_chooser() as f:p.click('#hrc')
    ok('Add receipt goes straight to the camera',f.value.element.get_attribute('capture')=='environment');ok('with the cost form behind it',p.is_visible('#cxn'));p.click('#sheet [data-x]');r=p.evaluate("()=>{const a=document.querySelector('[data-hp=p001]');a.addEventListener('click',e=>e.preventDefault());a.click();return[a.href,JSON.parse(localStorage['at-pl']).r.length]}");ok('a place is one tap for directions, and the run is kept','destination=1%20Example' in r[0] and r[1]==1,r);p.context.close()
    # new trip
    p=go({'at-rigs':RIG},ms=5000);ok('with nothing planned, Home asks where to','Where to?' in p.inner_text('#hv'));p.click('#hnew');ok('New trip asks what kind',p.locator('#shb .r').count()==3);p.click('#nt2');p.wait_for_timeout(700);ok('equipment opens the pickup form, on Trips',on(p)=='Trips' and p.evaluate("document.getElementById('sheet').open") and p.is_visible('#pok'));p.click('#sheet [data-x]');to(p,'Home');p.click('#hnew');p.click('#nt1');p.wait_for_timeout(500);ok('everyday opens places',p.is_visible('#v-go'));p.context.close()
    # every red warning shows on Home
    d=copy.deepcopy(REAL)
    for u in d['wx']:
        if 'alerts' in u:d['wx'][u]['features']=[{'properties':{'event':'Avalanche Warning','ends':'2027-01-09T00:00:00-07:00','expires':'2027-01-09T00:00:00-07:00','onset':'2027-01-01T00:00:00-07:00','effective':'2027-01-01T00:00:00-07:00','headline':'x','description':'x','instruction':''}}]
    for z in d['roads']['mt']['roads'][:400]:
        if 'Lookout' in z[0] or 'St. Regis' in z[0]:z[1]='closed'
    p=go(LS,data=d);a=p.locator('#hal .al>li:visible .mk.m2').count();p.evaluate("location.hash='#trip'");p.wait_for_timeout(900);c=p.locator('#tal .al>li .mk.m2').count();ok('every red on Trips is on Home too',a==c and c>0,[a,c]);p.context.close()
    # nothing old is shown as new, and nothing breaks without a part
    d=copy.deepcopy(REAL);d['roads']['made']-=5*3600
    for c in('mt','wa','id','or','ut'):d['roads'][c]['got']-=5*3600
    p=go(LS,data=d);ok('old road reports are red on Home',p.locator('#ra.v2').count()==1 and '511' in p.inner_text('#ra'),p.inner_text('#ra'));p.context.close()
    p=page(b,ROOT,ls=LS,hash='#pack');p.route('**/everyday.js*',lambda r:r.abort());p.evaluate("location.hash=''");p.reload();p.wait_for_timeout(7000);ok('Home works without Everyday',p.is_visible('#hst') and not p.errs,p.errs);p.context.close()
    for w in(320,390,430):
        for th in('light','dark'):
            p=go({**LS,'at-theme':th},w=w)
            for h in('home','trip','drive','more'):
                p.evaluate("h=>{location.hash='#'+h}",h);p.wait_for_timeout(600);q=p.evaluate("()=>[document.documentElement.scrollWidth<=innerWidth,[...document.querySelectorAll('main button,main a[href],nav a,header button')].filter(e=>e.offsetParent&&!e.closest('#chn,#p-when')).filter(e=>{const r=e.getBoundingClientRect();return r.height&&(r.height<43.5||r.width<43.5)}).map(e=>e.textContent.trim().slice(0,30))]");ok(f'{w} {th} {h}: fits, and buttons are big enough',q[0] and not q[1],q)
            p.context.close()
    b.close()
print(sum(res),'of',len(res),'passed');sys.exit(not all(res))
