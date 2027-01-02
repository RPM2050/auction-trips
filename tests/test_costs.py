"""Receipts, fuel and trip costs. Usage: python3 tests/test_costs.py"""
import sys,json,io
from h import *
from PIL import Image
ROOT=HERE.parent;res=[]
def ok(n,c,x=''):
    res.append(bool(c));print('PASS' if c else 'FAIL',n,'' if c else str(x)[:500])
def jpg(w=3000,h=4000):
    im=Image.new('RGB',(w,h),'#ffffff');im.paste('#222222',(200,200,w-200,500));x=im.getexif();x[0x010e]='SECRETPLACE';o=io.BytesIO();im.save(o,'JPEG',exif=x);return o.getvalue()
PIC={'name':'IMG_1.jpg','mimeType':'image/jpeg','buffer':jpg()}
BASE={'at-pl':{'v':1,'p':[{'i':'p001','n':'Hardware store','c':'business','u':'Business','s':0,'t':1000,'q':0,'a':'1 Example St'}],'d':[],'u':['Example Co'],'r':[]},'at-mode':'everyday','at-rigs':{'t':[{'i':'ra','n':'Ram','m':8,'g':50,'r':13500},{'i':'rc','n':'Ford','m':9,'g':30,'r':9900}],'l':[],'s':'ra','ls':None}}
E1=lambda i,**k:{'i':i,'d':'2027-01-01','c':5000,'k':'food','u':'Business','t':5,**k}
with sync_playwright() as pw:
    b=pw.chromium.launch();L=lambda p:p.evaluate("JSON.parse(localStorage['at-ex']||'null')");cnt=lambda p:p.evaluate("()=>new Promise(y=>{const r=indexedDB.open('pr-photos',1);r.onupgradeneeded=()=>r.result.createObjectStore('p');r.onsuccess=()=>{const q=r.result.transaction('p').objectStore('p').getAllKeys();q.onsuccess=()=>{r.result.close();y(q.result)}}})")
    def go(ls=None,**k):
        p=page(b,ROOT,ls={**BASE,**(ls or {})},hash='#everyday',**k);p.wait_for_timeout(700);return p
    save=lambda p:(p.click('#cxk'),p.wait_for_timeout(500))
    # quick
    p=go();p.click('#evcq');ok('the total is ready to type in',p.evaluate('document.activeElement.id')=='cxn');p.click('[data-k=food]');p.fill('#cxn','$1,234.5');save(p);e=L(p)['e'];ok('a total and one tap is enough, and cents are exact',len(e)==1 and e[0]['c']==123450 and e[0]['k']=='food' and e[0]['d']=='2027-01-01' and 'vi' not in e[0],e);ok('this month adds up','$1,234.50' in p.inner_text('#evci'))
    for v in('','abc','-4','0','1e3','99999999'):
        p.click('#evcq');p.fill('#cxn',v);p.click('#cxk');ok(f'"{v}" is refused',p.is_visible('#cxe') and len(L(p)['e'])==1);p.click('#sheet [data-x]')
    p.click('#evcq');p.click('[data-k=food]');p.fill('#cxn','1234.50');p.click('#cxk');ok('the same cost twice is questioned','already have $1,234.50' in p.inner_text('#cxe') and len(L(p)['e'])==1);save(p);ok('a second tap keeps it',len(L(p)['e'])==2);p.click('#evcq');p.fill('#cxn','5');p.fill('#cxd','2027-02-01');p.click('#cxk');ok('a future day is refused','happened yet' in p.inner_text('#cxe'));p.context.close()
    # photo
    p=go();p.click('#evcq');p.click('[data-k=fix]');p.click('[data-u="Example Co"]');p.click('[data-v=rc]');p.fill('#cxn','84.20');p.set_input_files('#cxc',PIC);p.wait_for_selector('.rcp',timeout=15000);ok('what he typed stays when the photo arrives',p.input_value('#cxn')=='84.20' and p.get_attribute('[data-k=fix]','aria-pressed')=='true');p.click('#cxf summary');p.fill('#cxw','Tire shop');p.fill('#cxj','Example pickup');save(p);e=L(p)['e'][0]
    ok('the photo is kept by ID, not in the record',e.get('ph') and cnt(p)==[e['ph']] and len(json.dumps(e))<400,e);ok('truck, business, project and who was paid',e['vi']=='rc' and e['v']=='Ford' and e['u']=='Example Co' and e['j']=='Example pickup' and e['w']=='Tire shop',e)
    raw=bytes(p.evaluate("async i=>[...new Uint8Array(await new Promise(y=>{const r=indexedDB.open('pr-photos',1);r.onsuccess=()=>{const q=r.result.transaction('p').objectStore('p').get(i);q.onsuccess=()=>{r.result.close();y(q.result)}}}))]",e['ph']));im=Image.open(io.BytesIO(raw));ok('the photo is smaller, readable, and its hidden details are gone',max(im.size)==1800 and len(raw)<700000 and b'SECRETPLACE' not in raw and not im.getexif(),(im.size,len(raw)))
    p.reload();p.wait_for_timeout(700);p.click('#evci');p.locator('[data-c]').first.click();p.wait_for_selector('.rcp',timeout=8000);ok('the photo is there after reopening',p.input_value('#cxn')=='84.20')
    p.set_input_files('#cxl',{**PIC,'buffer':jpg(800,600)});p.wait_for_timeout(1500);save(p);e2=L(p)['e'][0];ok('a new photo replaces the old one',e2['ph']!=e['ph'] and cnt(p)==[e2['ph']] and e2['i']==e['i'] and len(L(p)['e'])==1,cnt(p))
    p.click('#sheet [data-x]') if p.evaluate("document.getElementById('sheet').open") else 0
    p.click('#evci');p.locator('[data-c]').first.click();p.wait_for_timeout(800);p.set_input_files('#cxl',{'name':'a.jpg','mimeType':'image/jpeg','buffer':b'not a picture'});p.wait_for_timeout(800);ok('a bad photo says so, and the old one stays','opened' in p.inner_text('#cxe') and cnt(p)==[e2['ph']]);p.click('#cxr');save(p);ok('removing the photo removes it from the phone',cnt(p)==[] and 'ph' not in L(p)['e'][0])
    p.click('#sheet [data-x]') if p.evaluate("document.getElementById('sheet').open") else 0
    p.click('#evcq');p.click('[data-k=food]');p.fill('#cxn','9');p.set_input_files('#cxc',PIC);p.wait_for_selector('.rcp');p.click('#sheet [data-x]');ok('closing without Save keeps nothing',len(L(p)['e'])==1 and cnt(p)==[])
    p.click('#evcq');p.click('[data-k=food]');p.fill('#cxn','9');p.set_input_files('#cxc',PIC);p.wait_for_selector('.rcp');save(p);ok('saved with a photo',len(cnt(p))==1);p.click('#evci');p.locator('[data-c]',has_text='$9.00').click();p.wait_for_timeout(600);p.click('#cxx');p.click('#cxx');p.wait_for_timeout(500);ok('two taps remove a cost and its photo, and its ID is remembered',cnt(p)==[] and len(L(p)['e'])==1 and len(L(p)['d'])==1);ok('no script errors',not p.errs,p.errs);p.context.close()
    # a slow photo must not land on a different cost
    p=go();p.click('#evcq');p.fill('#cxn','7');p.evaluate("()=>{const o=HTMLCanvasElement.prototype.toBlob;HTMLCanvasElement.prototype.toBlob=function(f,...a){setTimeout(()=>o.call(this,f,...a),1500)}}");p.set_input_files('#cxc',PIC);p.wait_for_timeout(500);p.click('#cxk');ok('Save waits for the photo','getting ready' in p.inner_text('#cxe') and not L(p));p.click('#sheet [data-x]');p.click('#evcq');p.fill('#cxn','8');p.wait_for_timeout(2500);ok('a late photo never lands on the next cost',p.locator('.rcp').count()==0 and p.input_value('#cxn')=='8');p.context.close()
    # fuel
    F=lambda i,d,o,g,f=1,vi='ra':E1(i,d=d,k='fuel',c=int(g*400),g=g,**({'o':o} if o is not None else {}),**({'f':1} if f else {}),vi=vi,v='Ram')
    p=go({'at-ex':{'v':1,'e':[F('c01','2026-12-01',80000,40),F('c02','2026-12-10',80200,20,0),F('c03','2026-12-20',80500,30)]}});m=lambda i:p.evaluate("i=>{const c=COSTSX;const q=c.C.e.find(q=>q.i===i);return c.mpg(q)}",i)
    p.click('#evci');p.click('[data-y="2026"]');t=p.inner_text('#shb');ok('miles a gallon counts the part fill between',"10 miles a gallon" in t,t);p.click('#sheet [data-x]')
    p.click('#evcq');p.fill('#cxn','100');p.fill('#cxg','25');p.fill('#cxo','80100');p.click('#cxk');ok('a lower odometer is questioned','higher odometer' in p.inner_text('#cxe'));p.fill('#cxo','80750');save(p);p.click('#evci');t=p.inner_text('#shb');ok('a new fill-up gives its mileage','10 miles a gallon' in t,t);p.click('#sheet [data-x]')
    p.click('#evcq');p.fill('#cxn','400');p.fill('#cxg','4');p.click('#cxk');ok('an unlikely price is questioned','$100.00 a gallon' in p.inner_text('#cxe'));p.context.close()
    p=go({'at-ex':{'v':1,'e':[F('c01','2026-12-01',80000,40),F('c02','2026-12-10',None,20,0),F('c03','2026-12-20',80500,30)]}});p.click('#evci');p.click('[data-y="2026"]');ok('with a reading missing, no number is given','miles a gallon' not in p.inner_text('#shb'));p.context.close()
    # a whole trip, with miles from the mileage log
    p=go({'at-ex':{'v':1,'e':[E1('c01',j='Example pickup',c=10010),E1('c02',j='Example pickup',k='bed',c=9020),E1('c03',c=100)]},'at-mi':{'v':1,'e':[{'i':'m01','d':'2027-01-01','w':'Yard','p':[{'u':'Business','m':641}],'j':'Example pickup','t':1}]}});p.click('#evci');p.click('[data-t="Example pickup"]');t=p.inner_text('#shb');ok('a trip adds up its costs and its miles','$190.30' in t and '641' in t and 'Lodging' in t and '$1.00' not in t,t);mi=p.evaluate("localStorage['at-mi']");ok('miles are read, never copied','641' not in p.evaluate("localStorage['at-ex']") and '641' in mi)
    p.click('#ctb');
    with p.expect_download() as d:p.click('#clx')
    c=open(d.value.path(),encoding='utf-8-sig').read();ok('the export adds up',c.count('\n')==3 and '100.10' in c and '90.20' in c,c);p.context.close()
    bad={'v':1,'e':[E1('c01',w='<img src=x onerror=window.bad=1>',j='=HYPERLINK("http://x")',u='<b>x'),E1('c02',c=1.5),E1('c03',d='x'),None,E1('c04',c=-5),{'i':'"><script>','d':'2027-01-01','c':5,'u':'x'},E1('c05',ph='"><img src=x onerror=window.bad=1>',x={'money':'exp_9','bad':'<x>'})]}
    p=go({'at-ex':bad});p.click('#evci');t=p.inner_text('#shb');ok('saved text is never run, and bad records are dropped',not p.evaluate('window.bad') and '<img' in t and p.locator('[data-c]').count()==2 and not p.errs,t)
    with p.expect_download() as d:p.click('#clx')
    ok('no live formulas in the export',"'=HYPERLINK" in open(d.value.path(),encoding='utf-8-sig').read());p.locator('[data-c]').last.click();p.fill('#cxn','51');save(p);q=[z for z in L(p)['e'] if z['i']=='c05'];ok('a link to another system survives an edit',not q or q[0].get('x')=={'money':'exp_9'},q);p.context.close()
    # failures
    p=go();p.evaluate("()=>{Storage.prototype.setItem=function(){throw Error('full')}}");p.click('#evcq');p.fill('#cxn','5');p.set_input_files('#cxc',PIC);p.wait_for_selector('.rcp');save(p);ok('a full phone says so, and leaves no stray photo','save it' in p.inner_text('#cxe') and cnt(p)==[],cnt(p));p.context.close()
    p=go();p.evaluate("()=>{indexedDB.open=()=>{throw Error('no')}}");p.click('#evcq');p.fill('#cxn','5');p.set_input_files('#cxc',PIC);p.wait_for_selector('.rcp');save(p);ok('no photo storage: it says so and saves nothing by halves','save the photo' in p.inner_text('#cxe') and not L(p));p.click('#cxr');save(p);ok('and the cost alone still saves',len(L(p)['e'])==1);p.context.close()
    p=go({'at-ex':{'v':1,'e':[E1('c01',ph='pmissing')]}});p.click('#evci');p.wait_for_timeout(500);ok('a missing photo is said plainly','missing from this phone' in p.inner_text('#cls'),p.inner_text('#cls'));p.context.close()
    # sending receipts
    p=go();p.click('#evcq');p.click('[data-k=food]');p.fill('#cxn','9');p.set_input_files('#cxc',PIC);p.wait_for_selector('.rcp');save(p);p.evaluate("()=>{navigator.canShare=()=>true;navigator.share=async d=>{window.sent=d.files.map(f=>[f.name,f.type,f.size,navigator.userActivation.isActive])}}");p.click('#evci');p.wait_for_function("()=>!document.querySelector('#clp').disabled");p.click('#clp');p.wait_for_timeout(300);s=p.evaluate('window.sent');ok('receipts go to the share sheet, straight from the tap',s and s[0][0].startswith('receipt 2027-01-01 Food 9.00') and s[0][1]=='image/jpeg' and s[0][3],s);p.context.close()
    # no places saved yet; missing files; fit
    p=go({'at-pl':{'v':1,'p':[],'d':[],'u':[],'r':[]}});ok('works before any place is saved',p.is_visible('#evcq') and p.is_visible('#evmq'));p.context.close()
    for f,g in(('costs','#evmq'),('miles','#evcq')):
        p=page(b,ROOT,ls=BASE,hash='#pack');p.route(f'**/{f}.js*',lambda r:r.abort());p.evaluate("location.hash='#everyday'");p.reload();p.wait_for_timeout(900);ok(f'without {f}.js the rest works',p.is_visible(g) and p.locator('.tile.pl').count()==1 and not p.errs,p.errs);p.context.close()
    for w in(320,390):
        for th in('light','dark'):
            p=go({'at-theme':th,'at-ex':{'v':1,'e':[E1('c01',j='A fairly long project name here',w='A long store name that goes on')]}},w=w,h=664);p.click('#evcq');p.set_input_files('#cxc',PIC);p.wait_for_selector('.rcp');p.evaluate("document.querySelector('#cxf').open=true");FIT="()=>{const s=document.querySelector('#sheet .in');return[s.scrollWidth<=s.clientWidth,[...s.querySelectorAll('button,label.b,summary,select,input:not(.vh)')].filter(e=>e.offsetParent&&(e.getBoundingClientRect().height<43.5||e.getBoundingClientRect().width<43.5)).map(e=>e.textContent||e.id)]}";q=p.evaluate(FIT);ok(f'{w} {th}: the form fits, and every button is big enough',q[0] and not q[1],q);p.screenshot(path=f'/tmp/cost_{w}_{th}.png');p.click('#sheet [data-x]');p.click('#evci');q=p.evaluate(FIT);ok(f'{w} {th}: the list fits',q[0] and not q[1],q);p.screenshot(path=f'/tmp/costl_{w}_{th}.png');p.click('#sheet [data-x]');p.screenshot(path=f'/tmp/costh_{w}_{th}.png');p.context.close()
    b.close()
print(sum(res),'of',len(res),'passed');sys.exit(not all(res))
