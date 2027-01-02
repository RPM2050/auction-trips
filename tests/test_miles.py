"""Mileage log tests. Usage: python3 tests/test_miles.py"""
import sys,json
from h import *
ROOT=HERE.parent;res=[]
def ok(n,c,x=''):
    res.append(bool(c));print('PASS' if c else 'FAIL',n,'' if c else str(x)[:500])
T0=REAL['at'];P=lambda i,n,u='Business':{'i':i,'n':n,'c':'business','u':u,'s':0,'t':1000,'q':0,'a':'1 Example St'}
R=lambda i,*s:{'i':i,'t':T0-36e5,'s':[{'i':a,'n':b,'u':u} for a,b,u in s]}
PL=lambda *r:{'at-pl':{'v':1,'p':[P('p001','Home Depot'),P('p002','Cabin','Personal')],'d':[],'u':[],'r':list(r)},'at-mode':'everyday','at-rigs':{'t':[{'i':'ra','n':'Ram','m':8,'g':50,'r':13500}],'l':[],'s':'ra','ls':None}}
with sync_playwright() as pw:
    b=pw.chromium.launch();L=lambda p:p.evaluate("JSON.parse(localStorage['at-mi']||'null')")
    go=lambda ls,**k:(lambda p:(p.wait_for_timeout(700),p)[1])(page(b,ROOT,ls=ls,hash='#everyday',**k))
    p=go(PL(R('r001',('p001','Home Depot','Business'))));p.click('[data-r=r001]');p.click('#evml');ok('a run brings its place, purpose, day and truck',p.input_value('#miw')=='Home Depot' and p.input_value('#miu0')=='Business' and p.input_value('#mid')=='2027-01-01' and p.input_value('#miv')=='Ram')
    p.click('#mik');ok('miles are required','Enter the miles' in p.inner_text('#mie') and not L(p));p.fill('#mim0','24.5');p.click('#mik');p.wait_for_timeout(200);e=L(p)['e'];ok('saved against the run',len(e)==1 and e[0]['r']=='r001' and e[0]['p']==[{'u':'Business','m':24.5}],e);ok('the month total shows','24.5 logged this month' in p.inner_text('#evmi'))
    p.click('[data-r=r001]');ok('the run shows its miles','24.5 miles logged' in p.inner_text('#shb'));p.click('#evml');p.fill('#mim0','30');p.click('#mik');p.wait_for_timeout(200);ok('changing them does not add a second record',len(L(p)['e'])==1 and L(p)['e'][0]['p'][0]['m']==30 and L(p)['e'][0]['i']==e[0]['i'])
    pl=p.evaluate("localStorage['at-pl']");ok('saved places are untouched','"m"' not in pl);p.click('[data-r=r001]');p.click('#evdel');p.wait_for_timeout(200);ok('removing the run keeps the miles',len(L(p)['e'])==1);p.reload();p.wait_for_timeout(700);ok('kept after a reload','30 logged' in p.inner_text('#evmi'));p.context.close()
    p=go(PL(R('r002',('p001','Home Depot','Business'),('p002','Cabin','Personal'))));p.click('[data-r=r002]');p.click('#evml');ok('a mixed run asks for miles by purpose',p.locator('.mil [id^=mim]').count()==2);p.fill('#mim0','10');p.fill('#mim1','15');p.click('#mik');p.wait_for_timeout(200);p.click('#evmi');t=p.inner_text('#shb');ok('totals are split by purpose','Business' in t and '10 miles' in t and 'Personal' in t and '15 miles' in t,t)
    p.click('#mila');p.fill('#miw','=HYPERLINK("http://x")');p.evaluate("document.querySelector('#shb details').open=true");p.fill('#mia','1000');p.fill('#mib','1012.4');p.press('#mib','Tab');ok('odometer fills in the miles',p.input_value('#mim0')=='12.4',p.input_value('#mim0'));p.fill('#mim0','50');p.click('#mik');ok('a mismatch is questioned once','odometer says 12.4' in p.inner_text('#mie'));p.fill('#mim0','12.4');p.click('#mik');p.wait_for_timeout(200)
    with p.expect_download() as d:p.click('#milx')
    c=open(d.value.path(),encoding='utf-8-sig').read();ok('the export has every drive and no live formulas',c.count('\n')>=3 and "'=HYPERLINK" in c and 'Cabin' in c,c)
    for v in('abc','-5','0','6000','1e3'):
        p.click('#mila');p.fill('#mim0',v);p.click('#mik');ok(f'"{v}" is refused',p.is_visible('#mie') and len(L(p)['e'])==2);p.click('#sheet [data-x]');p.click('#evmi')
    p.locator('[data-mi]').first.click();p.click('#mix');p.click('#mix');p.wait_for_timeout(200);ok('two taps remove one, and its ID is remembered',len(L(p)['e'])==1 and len(L(p)['d'])==1);ok('no script errors',not p.errs,p.errs);p.context.close()
    bad={'v':1,'e':[{'i':'m01','d':'2027-01-01','w':'<img src=x onerror=window.bad=1>','p':[{'u':'<b>x','m':5}],'t':1},{'i':'m02','d':'nope','p':[]},None,{'i':'m03','d':'2026-05-05','w':'Last year','p':[{'u':'Business','m':7}],'t':1}]}
    p=go({**PL(),'at-mi':bad});p.click('#evmi');ok('saved text is never run, and bad records are dropped',not p.evaluate('window.bad') and '<img' in p.inner_text('#shb') and not p.errs);p.click('[data-y="2026"]');ok('another year is one tap away','Last year' in p.inner_text('#shb'));p.context.close()
    p=go(PL());p.evaluate("()=>{Storage.prototype.setItem=function(){throw Error('full')}}");p.click('#evmi');p.click('#mila');p.fill('#mim0','5');p.click('#mik');ok('a full phone says so','save it' in p.inner_text('#mie'));p.context.close()
    for w in(320,390):
        p=go({**PL(R('r003',('p001','Home Depot','Business'))),'at-theme':'dark'},w=w);p.click('[data-r=r003]');p.click('#evml');ok(f'{w} wide fits',p.evaluate("()=>{const s=document.querySelector('#sheet .in');return s.scrollWidth<=s.clientWidth&&[...document.querySelectorAll('#shb button,#shb input,#shb select')].filter(e=>e.offsetParent).every(e=>e.getBoundingClientRect().height>=44)}"));p.screenshot(path=f'/tmp/mi_{w}.png');p.context.close()
    p=page(b,ROOT,ls=PL(),hash='about:blank' if 0 else '#pack');p.route('**/miles.js*',lambda r:r.abort());p.evaluate("location.hash='#everyday'");p.reload();p.wait_for_timeout(900);ok('places still work without the mileage file',p.locator('.tile.pl').count()==2 and not p.is_visible('#evmi') and not p.errs,p.errs);p.context.close();b.close()
print(sum(res),'of',len(res),'passed');sys.exit(not all(res))
