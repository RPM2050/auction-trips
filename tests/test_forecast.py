"""The list of stops and the place screen must tell the same story. Usage: python3 tests/test_forecast.py"""
import sys,re
from h import *
ROOT=HERE.parent;res=[]
def ok(n,c,x=''):
    res.append(bool(c));print('PASS' if c else 'FAIL',n,'' if c else x)
FU=re.search(r'"lookout":\{"n":"[^"]*","ll":\[[^\]]*\],"fu":"([^"]+)"',(ROOT/'trips/places.js').read_text())[1]
LS={'at-trip':'chehalis','at-by2-chehalis':'2027-01-04','at-bh-chehalis':8}
deg=lambda s:re.search(r'(-?\d+)°,? ([A-Za-z ]+)',s).groups()
same=lambda a,b:deg(a)[0]==deg(b)[0] and deg(b)[1].strip().lower().startswith(deg(a)[1].strip().lower()[:30])
with sync_playwright() as pw:
    b=pw.chromium.launch();L='#steps .stop button'
    p=page(b,ROOT,ls=LS);settle(p);bad=[]
    for i in range(p.locator(L).count()):
        e=p.locator(L).nth(i);a=e.locator('.wx').inner_text().replace('\n',' ');w=' '.join(e.locator('.t').all_inner_texts());e.click();p.wait_for_timeout(150);h=p.locator('#shb p:has-text("be here")').inner_text()
        if not same(a,h) or ('Gusts' in w)!=('Gusts' in h.split('Sun up')[1]):bad.append([a,w,h])
        if i==2:
            m=p.locator('#shb .hr .me');ok('the hour you cross is marked in the hourly list',m.count()==1 and deg(a)[0]+'°' in m.inner_text(),m.all_inner_texts());r=p.evaluate("()=>{const m=document.querySelector('#shb .me').getBoundingClientRect();return m.left>=0&&m.right<=innerWidth}");ok('and is on screen without scrolling sideways',r)
            ok('the 12 hour lines say what they are','covers 12 hours' in p.inner_text('#shb'))
        p.click('#sheet [data-x]')
    ok('every stop reads the same in the list and on its own screen',not bad,bad);ok('no script errors',not p.errs,p.errs);p.context.close()
    block=[1];p=page(b,ROOT,ls=LS,hash='#pack');p.route('**/gridpoints/'+FU+'/hourly',lambda r:r.abort() if block[0] else r.fallback());p.evaluate("location.hash='#drive'");p.reload();settle(p)
    q=p.locator(L+':has-text("Lookout")');block[0]=0;q.click();p.wait_for_timeout(1500);h=p.locator('#shb p:has-text("be here")').inner_text();p.click('#sheet [data-x]');p.wait_for_timeout(300);a=q.locator('.wx').inner_text().replace('\n',' ')
    ok('an hourly forecast that arrives on tap updates the list too',same(a,h),[a,h]);ok('and the rough guess warning goes away','hour by hour forecast for Lookout' not in p.inner_text('#al'));ok('no script errors after a late forecast',not p.errs,p.errs);p.context.close()
    b.close()
print(sum(res),'of',len(res),'passed');sys.exit(not all(res))
