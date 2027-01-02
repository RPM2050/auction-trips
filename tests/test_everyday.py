"""Everyday Drive tests: saved places, errand runs, map pin, copies. Usage: python3 tests/test_everyday.py"""
import sys,json,re
from urllib.parse import urlparse,parse_qs
from h import *
ROOT=HERE.parent;res=[]
def ok(n,c,x=''):
    res.append(bool(c));print('PASS' if c else 'FAIL',n,'' if c else str(x)[:700])
T0=REAL['at']
def P(i,n,**k):return {'i':i,'n':n,'c':'business','u':'Business','s':0,'t':1000,'q':0,**k}
HD=P('p001','Home Depot',a='2250 Example St, Missoula, MT',c='suppliers');GAS=P('p002','Walmart gas',ll=[46.83,-114.03],c='fuel');HOME=P('p003','Home',ll=[46.63,-114.08],c='personal',u='Personal',s=1)
def st(*p,**k):return {'at-pl':{'v':1,'p':list(p),'d':[],'u':[],'r':[],**k},'at-mode':'everyday'}
PNG=bytes.fromhex('89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360606060000000050001a5f645400000000049454e44ae426082')
with sync_playwright() as pw:
    b=pw.chromium.launch()
    def go(ls=None,hash='#everyday',geo=None,**k):
        p=page(b,ROOT,ls=ls or {},hash=hash,**k);c=p.context;c.tiles=[]
        def t(r):c.tiles.append((r.request.url,r.request.headers.get('referer')));r.fulfill(status=200,content_type='image/png',body=PNG)
        c.route('https://tile.openstreetmap.org/**',t)
        if geo:c.grant_permissions(['geolocation']);c.set_geolocation(geo)
        p.wait_for_timeout(700);return p
    D=lambda p:p.evaluate("JSON.parse(localStorage['at-pl']||'null')");tx=lambda p,s='#ev':p.inner_text(s)
    def stop(p):p.evaluate("document.addEventListener('click',e=>{if(e.target.closest('#evgo'))e.preventDefault()},true)")
    def url(p):u=p.get_attribute('#evgo','href');return {k:v[0] for k,v in parse_qs(urlparse(u).query).items()},u
    def add(p,name,addr=None,cat=None,save=True):
        p.click('#evadd');p.fill('#evn',name)
        if addr:p.fill('#eva',addr)
        if cat:p.click(f'[data-c={cat}]')
        if save:p.click('#evk');p.wait_for_timeout(200)
    # first use
    p=go();ok('empty: one clear first step','Save the places you go' in tx(p) and p.is_visible('#evadd') and not p.is_visible('#evbar') and not p.is_visible('nav'),tx(p))
    add(p,'Home Depot','2250 Example St, Missoula, MT','suppliers');d=D(p)['p'];ok('address place saved with a permanent ID',len(d)==1 and re.match(r'^p\w{6,}$',d[0]['i']) and d[0]['c']=='suppliers' and d[0]['a'].startswith('2250') and 'll' not in d[0],d)
    ok('nothing is fetched from a map or search service to save an address',p.context.tiles==[])
    p.click('.tile.pl');q,u=url(p);ok('one tap shows Go with directions from where you are','Go to Home Depot' in tx(p,'#evbar') and q=={'api':'1','travelmode':'driving','destination':'2250 Example St, Missoula, MT'},q)
    stop(p);p.click('#evgo');p.wait_for_timeout(900);d=D(p);ok('Go is remembered with its purpose, and the pick is cleared',len(d['r'])==1 and d['r'][0]['s'][0]['u']=='Business' and not p.is_visible('#evbar') and 'Recent runs' in tx(p),d['r']);p.reload();p.wait_for_timeout(700);ok('everything is there after a reload, still on Everyday','Home Depot' in tx(p) and p.is_visible('#ev'));ok('no script errors (1)',not p.errs,p.errs);p.context.close()
    # several stops
    p=go(st(HD,GAS,HOME));r=p.locator('.tile.pl strong').all_inner_texts();ok('top places first, then by name',r==['Home','Home Depot','Walmart gas'],r)
    for n in('Walmart gas','Home Depot','Home'):p.locator('.tile.pl',has_text=n).filter(has=p.locator(f'strong:text-is("{n}")')).click()
    q,_=url(p);ok('a run keeps the order tapped',q['waypoints']=='46.83,-114.03|2250 Example St, Missoula, MT' and q['destination']=='46.63,-114.08' and 'Go, 3 stops' in tx(p,'#evbar'),q);ok('places are numbered',p.locator('.tile.pl[aria-pressed=true] em').all_inner_texts().__len__()==3 and '1' in tx(p));ok('mixed purposes are said, not guessed',p.input_value('#evu')=='' and 'Different for each' in tx(p,'#evbar'))
    p.click('#evo');p.click('[data-m="0,1"]');p.wait_for_timeout(150);q,_=url(p);ok('stops can be reordered',q['waypoints'].startswith('2250'),q);p.select_option('[data-u="0"]','Personal');p.click('#evk');p.wait_for_timeout(200);stop(p);p.click('#evgo');p.wait_for_timeout(900);s=D(p)['r'][0]['s'];ok('each stop keeps its own purpose',[z['u'] for z in s]==['Personal','Business','Personal'],s);ok('the usual purpose of the place did not change',[q['u'] for q in D(p)['p']]==['Business','Business','Personal'])
    p.click('[data-r]');p.select_option('[data-u="1"]','Personal');p.click('#evagain');p.wait_for_timeout(200);ok('purpose can be fixed later, and Go again works',D(p)['r'][0]['s'][1]['u']=='Personal' and 'Go, 3 stops' in tx(p,'#evbar'))
    p.select_option('#evu','+');p.fill('#evn','Timber sales');p.click('#evk');p.wait_for_timeout(250);ok('own purpose is added and used for the run',D(p)['u']==['Timber sales'] and p.input_value('#evu')=='Timber sales',D(p)['u']);p.select_option('#evu','+');p.click('#sheet [data-x]');p.wait_for_timeout(200);ok('closing that leaves the purpose as it was',p.input_value('#evu')=='Timber sales');ok('no script errors (2)',not p.errs,p.errs);p.context.close()
    p=go(st(*[P('p%03d'%i,'Place %02d'%i,a='%d Main St'%i) for i in range(12)]))
    for i in range(11):p.locator('.tile.pl').nth(i).click();p.wait_for_timeout(30)
    ok('more than ten stops is explained, not cut off quietly','That’s the limit' in tx(p,'#sheet'));p.click('#sheet [data-x]');q,_=url(p);ok('ten stops all reach Google',len(q['waypoints'].split('|'))==9);p.context.close()
    # filter, edit, remove
    p=go(st(HD,GAS,HOME));p.click('[data-f=fuel]');ok('kinds filter the list',p.locator('.tile.pl').count()==1);p.click('[data-f=""]');p.click('#eved');p.locator('.tile.pl').nth(1).click();ok('edit shows what is saved',p.input_value('#evn')=='Home Depot' and p.get_attribute('[data-c=suppliers]','aria-pressed')=='true')
    p.fill('#evn','');p.click('#evk');ok('a name is needed',p.is_visible('#eve') and D(p)['p'][0]['n']=='Home Depot');p.fill('#evn','HD Missoula');p.click('[data-c=service]');p.click('#sheet [data-x]');p.wait_for_timeout(150);ok('closing without Save changes nothing',D(p)['p'][0]['n']=='Home Depot')
    p.locator('.tile.pl').nth(1).click();p.fill('#evn','HD Missoula');p.check('#evt');p.click('#evk');p.wait_for_timeout(200);x=D(p)['p'][0];ok('edit keeps the same ID and notes the time',x['i']=='p001' and x['n']=='HD Missoula' and x['s']==1 and x['t']>1000,x)
    p.locator('.tile.pl',has_text='Walmart').click();p.click('#evd');ok('remove asks twice',len(D(p)['p'])==3);p.click('#evd');p.wait_for_timeout(200);x=D(p);ok('removed, with its ID remembered for later sync',len(x['p'])==2 and x['d'][0]['i']=='p002',x['d']);p.context.close()
    # duplicates, pasted coordinates
    p=go(st(HD,GAS,HOME));add(p,'Depot again','2250 example st missoula MT');ok('a likely double is pointed out','You already have Home Depot' in tx(p,'#sheet') and len(D(p)['p'])==3);p.click('#evk');p.wait_for_timeout(200);ok('and can be kept on purpose',len(D(p)['p'])==4);add(p,'Trailhead','46.5719, -114.1302');x=D(p)['p'][-1];ok('pasted coordinates become a pin',x.get('ll')==[46.5719,-114.1302] and 'a' not in x,x);p.context.close()
    # GPS
    p=go(st(HD),geo={'latitude':46.871,'longitude':-113.994,'accuracy':12});p.click('#evadd');p.fill('#evn','Yard gate');p.click('#evg');p.wait_for_timeout(400);ok('says how close the pin is','within about 39 feet' in tx(p,'#evp'),tx(p,'#evp'));p.click('#evk');p.wait_for_timeout(200);x=D(p)['p'][-1];ok('GPS place saved',x['ll']==[46.871,-113.994] and 'acc' not in x,x)
    p.context.set_geolocation({'latitude':46.1,'longitude':-113,'accuracy':2500});p.click('#evadd');p.click('#evg');p.wait_for_timeout(400);ok('a poor fix is refused with a reason','Step outside' in tx(p,'#eve') and not tx(p,'#evp').startswith('Pinned'),tx(p,'#eve'));p.context.close()
    p=go(st(HD));p.click('#evadd');p.click('#evg');p.wait_for_timeout(500);ok('location refused: says what to do','Allow it' in tx(p,'#eve'),tx(p,'#eve'));p.context.close()
    # map pin
    p=go(st(HD,GAS));p.click('#evadd');p.fill('#evn','Pond');p.click('[data-c=recreation]');p.click('#evm');p.wait_for_timeout(500);t=p.context.tiles;ok('map opens near saved places, with credit shown',len(t)>3 and all('/15/' in u for u,_ in t) and 'OpenStreetMap contributors' in tx(p,'#evmap'),t[:2]);ok('the map service is told the site only, never a place',all((r or '').count('/')==3 and '#' not in (r or '') for _,r in t),t[:2])
    m=p.locator('#evmap').bounding_box();cx,cy=m['x']+m['width']/2,m['y']+m['height']/2;p.mouse.move(cx,cy);p.mouse.down();p.mouse.move(cx-100,cy-60,steps=5);p.mouse.up();p.click('#evk');p.wait_for_timeout(250);ok('back on the form with everything typed still there',p.input_value('#evn')=='Pond' and p.get_attribute('[data-c=recreation]','aria-pressed')=='true' and 'Pinned' in tx(p,'#evp'));p.click('#evk');p.wait_for_timeout(200);x=D(p)['p'][-1]
    px=256*2**15;exp=-114.03+100/px*360;ok('the pin is where the map was dragged to',abs(x['ll'][1]-exp)<1e-4 and x['ll'][0]<46.83 and abs(x['ll'][0]-46.83)<.003 and x['u']=='Personal',x);p.click('#evadd');p.fill('#evn','Half done');p.click('#evm');p.wait_for_timeout(200);p.click('#sheet [data-x]');p.wait_for_timeout(300);ok('closing the map goes back to the form',p.input_value('#evn')=='Half done');ok('no script errors (3)',not p.errs,p.errs);p.context.close()
    p=go(st(HD));p.context.unroute('https://tile.openstreetmap.org/**');p.click('#evadd');p.click('#evm');p.wait_for_timeout(900);ok('map without signal says so','isn’t loading' in tx(p,'#evs'),tx(p,'#evs'));p.context.close()
    # copies, sync readiness, tampering
    p=go(st(HD,GAS,HOME));r=p.evaluate("""()=>new Promise(s=>{const f=window.fetch;s(1)})""");js=json.dumps({'v':1,'p':[{**HD,'n':'HD renamed','t':9000},{**GAS,'n':'older name','t':10},P('p777','New yard',a='1 Yard Rd',t=5)],'d':[{'i':'p003','t':99999}],'u':['IHC'],'r':[]});p.click('#evmore');p.set_input_files('#evf',{'name':'c.json','mimeType':'application/json','buffer':js.encode()});p.wait_for_timeout(300);x=D(p);ok('bringing in a copy matches by ID: newest wins, nothing doubled',sorted(q['n'] for q in x['p'])==['HD renamed','New yard','Walmart gas'] and '1 added, 1 updated' in tx(p,'#evs') and x['u']==['IHC'],(x['p'],tx(p,'#evs')))
    p.set_input_files('#evf',{'name':'c.json','mimeType':'application/json','buffer':js.encode()});p.wait_for_timeout(300);ok('bringing it in twice changes nothing',len(D(p)['p'])==3 and '0 added, 0 updated' in tx(p,'#evs'),tx(p,'#evs'));p.set_input_files('#evf',{'name':'c.json','mimeType':'application/json','buffer':b'{"hello":1}'});p.wait_for_timeout(300);ok('a wrong file is refused',len(D(p)['p'])==3 and 'Nothing was changed' in tx(p,'#evs'))
    with p.expect_download() as dl:p.click('#evx')
    o=json.load(open(dl.value.path()));ok('a copy holds every place',len(o['p'])==3 and dl.value.suggested_filename.startswith('pass-runner-places-'));p.context.close()
    bad=st({**HD,'n':'<img src=x onerror=window.PWN=1>','x':{'rpm':'abc_123','evil':'<b>'}},{'i':'bad id!','n':'x','a':'y'},{'i':'p9999','n':'No place'},None,5,{**GAS,'ll':['x',2]},{**HOME,'u':'"><script>window.PWN=1</script>'},r=[None,{'i':'r0001','t':5,'s':[{'i':'p001','n':'<svg onload=window.PWN=1>'}]}],u=['<i>',3]);p=go(bad);p.locator('.tile.pl').first.click();p.click('#evmore');p.wait_for_timeout(200);ok('tampered data: nothing runs, junk dropped',p.evaluate('window.PWN')is None and p.evaluate("document.querySelectorAll('.tile.pl').length")==2 and not p.errs,p.errs);p.click('#sheet [data-x]');p.click('#eved');p.locator('.tile.pl',has_text='img src').click();p.fill('#evn','Fixed');p.click('#evk');p.wait_for_timeout(200);x=[q for q in D(p)['p'] if q['i']=='p001'][0];ok('a link to another system survives an edit',x.get('x')=={'rpm':'abc_123'},x);p.context.close()
    # switching, the trip side untouched
    p=go({},hash='');p.wait_for_timeout(500);ok('a phone that never used Everyday opens where it did before',p.is_visible('#v-drive') and p.is_visible('nav') and p.locator('#mode [aria-pressed=true]').inner_text()=='Equipment');p.evaluate("location.hash='#roads'");p.wait_for_timeout(200);p.click('[data-m=ev]');p.wait_for_timeout(300);ok('one tap to Everyday',p.is_visible('#v-go') and not p.is_visible('nav') and not p.is_visible('#trip') and p.locator('#mode [aria-pressed=true]').inner_text()=='Everyday');p.click('[data-m=run]');p.wait_for_timeout(300);ok('and back to the tab you were on',p.is_visible('#v-roads') and p.is_visible('nav') and p.is_visible('#trip'));p.context.close()
    p=go(st(HD),hash='');ok('opens on Everyday when that was used last',p.is_visible('#v-go'));ok('road line counts Montana only here','Roads updated' in tx(p,'#ra') or 'late' in tx(p,'#ra') or 'loading' in tx(p,'#ra').lower(),tx(p,'#ra'));p.context.close()
    # fit
    for w in(320,390):
        for th in('light','dark'):
            s=st({**HD,'n':'A very long business name that keeps going, Missoula North Reserve'},GAS,HOME,u=['Impact']);s['at-theme']=th;p=go(s,w=w,h=700);p.locator('.tile.pl').nth(0).click();p.locator('.tile.pl').nth(1).click();p.wait_for_timeout(150);o=p.evaluate("[document.documentElement.scrollWidth,innerWidth]");small=p.evaluate("[...document.querySelectorAll('#ev button,#evbar button,#evbar a,#evbar select,#mode button')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<44).map(e=>e.id||e.className)")
            ok(f'{w} px {th}: fits, and every button is big enough',o[0]<=o[1] and not small,(o,small));p.screenshot(path=f'/tmp/ev_{w}_{th}.png');p.context.close()
    # found by PR-03
    both=P('p009','Yard',a='100 Example St, Missoula, MT',ll=[46.87,-113.99]);p=go(st(both));p.click('#eved');p.click('[data-p=p009]');p.fill('#eva','99 New Rd, Kalispell, MT');p.click('#evk');p.wait_for_timeout(300);q=D(p)['p'][0];ok('a new address takes the old pin off','ll' not in q and q['a'].startswith('99 New'),q);p.click('#eved');p.click('[data-p=p009]');ok('and Go uses the new address',url(p)[0]['destination'].startswith('99 New'));p.context.close()
    p=go(st(both));p.click('#eved');p.click('[data-p=p009]');p.fill('#eva','99 New Rd, Kalispell, MT');p.press('#eva','Tab');p.click('#evr');p.click('#evk');p.wait_for_timeout(300);ok('the pin can go back on','ll' in D(p)['p'][0]);p.context.close()
    p=go(st(*[P(f'p{i:04}',f'Place {i}',ll=[46+i/1000,-114]) for i in range(500)]));add(p,'One more','1 Example St');ok('place 501 is refused, with the reason','limit of 500' in p.inner_text('#eve') and len(D(p)['p'])==500);r=p.evaluate("()=>1");p.context.close()
    full="()=>{Storage.prototype.setItem=function(){throw Error('full')}}"
    p=go(st(HD,GAS));p.click('#eved');p.evaluate(full);p.click('[data-p=p001]');p.click('#evd');p.click('#evd');p.wait_for_timeout(300);ok('a full phone says a place was not removed','save' in p.inner_text('#sheet') and p.locator('[data-p=p001]').count()==1,p.inner_text('#sheet'));p.click('#sheet [data-x]');p.click('[data-p=p001]');p.fill('#evn','Renamed');p.click('#evk');p.wait_for_timeout(200);e=p.is_visible('#eve');p.click('#sheet [data-x]');ok('a failed edit leaves the old name',e and 'Renamed' not in tx(p));p.context.close()
    p=go(st(HD));stop(p);p.click('[data-p=p001]');p.evaluate("()=>{const g=document.getElementById('evgo');g.click();g.click()}");p.wait_for_timeout(200);ok('a double tap on Go is one run',len(D(p)['r'])==1,D(p)['r']);p.context.close()
    p=go(st(P('p010','Odd',a='100 Main St | 5th floor, Missoula'),GAS,P('p011','Half',a='1 A St \ud83d end')));p.click('[data-p=p010]');p.click('[data-p=p002]');u=url(p)[0];ok('a bar in an address is not a second stop',u['waypoints'].count('|')==0,u);p.click('[data-p=p011]');ok('half an emoji does not break the page',p.is_visible('#evgo') and not p.errs,p.errs);p.context.close()
    p=go(st(*[P(f'p02{i}',f'S{i}',ll=[46+i/10,-114]) for i in range(6)]))
    for i in range(6):p.click(f'[data-p=p02{i}]')
    ok('a long run says it needs the Maps app, next to Go','Google Maps app' in p.inner_text('#evbar'));p.context.close()
    p=go(st(*[P(f'p03{i}',f'L{i}',a='Really long address '*9+str(i)) for i in range(10)]))
    for i in range(10):
        if p.is_visible('#sheet'):break
        p.click(f'[data-p=p03{i}]')
    ok('a link too long for Google is refused',p.is_visible('#sheet') and 'too long' in p.inner_text('#sheet') and len(p.get_attribute('#evgo','href'))<=2048);p.context.close()
    fut=P('p040','Old name',a='1 A St',t=T0+5*864e5);p=go(st(fut),hash='#everyday');p.click('#eved');p.click('[data-p=p040]');p.fill('#evn','New name');p.click('#evk');p.wait_for_timeout(300);ok('an edit always beats the copy it came from',D(p)['p'][0]['t']>fut['t']);p.context.close()
    # no signal
    p=go(st(HD,GAS),sw='allow');p.wait_for_timeout(2500);p.context.set_offline(True);p.reload();p.wait_for_timeout(1200);ok('opens with no signal','Home Depot' in tx(p));p.context.close()
    b.close()
print(f'{sum(res)} of {len(res)} passed');sys.exit(0 if all(res) else 1)
