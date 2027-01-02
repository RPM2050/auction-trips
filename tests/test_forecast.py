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
    # an hourly copy too old to use is never shown as the hour you cross, and a tap asks for a new one
    import copy
    block[0]=1;n=[0];p=page(b,ROOT,ls=LS,hash='#pack')
    def old(q):
        if block[0]==2:n[0]+=1;return q.fallback()
        return q.fallback()
    p.evaluate("location.hash='#drive'");p.reload();settle(p);p.clock.fast_forward(10*3600*1000);p.route('**/hourly',lambda q:(n.__setitem__(0,n[0]+1),q.abort()) if block[0] else q.fallback());p.evaluate("()=>dispatchEvent(new Event('online'))");p.wait_for_timeout(16000)
    q=p.locator(L+':has-text("Lookout")');q.click();p.wait_for_timeout(600);h=p.locator('#shb p:has-text("be here")').inner_text();m=p.locator('#shb .hr .me');ok('an old hourly copy is never marked as your crossing',m.count()==0 or deg(h)[0]+'°' in m.inner_text(),[h,m.all_inner_texts()]);p.click('#sheet [data-x]')
    block[0]=0;q.click();p.wait_for_timeout(1500);h=p.locator('#shb p:has-text("be here")').inner_text();m=p.locator('#shb .hr .me');ok('and a tap gets a fresh one',m.count()==1 and deg(h)[0]+'°' in m.inner_text(),[h,m.all_inner_texts()]);p.context.close()
    # if the best time moves, it says so; quick taps ask once
    p=page(b,ROOT,ls={'at-trip':'chehalis'},hash='#pack');block[0]=1;c=[0]
    def one(q):
        if block[0]:return q.abort()
        c[0]+=1;d=copy.deepcopy(REAL['wx']['/gridpoints/'+FU+'/hourly'])
        for z in d['properties']['periods']:
            if z['startTime'][:10] in('2027-01-01','2027-01-02'):z.update(temperature=15,probabilityOfPrecipitation={'value':95},shortForecast='Blizzard')
        q.fulfill(status=200,headers={'access-control-allow-origin':'*'},content_type='application/json',body=json.dumps(d))
    p.route('**/gridpoints/'+FU+'/hourly',one);p.evaluate("location.hash='#drive'");p.reload();settle(p);t0=p.inner_text('#ans .legs')
    block[0]=0;p.evaluate("()=>{for(let i=0;i<6;i++)document.querySelector('#steps [data-k=lookout]').click()}");p.wait_for_timeout(1800);ok('quick taps ask for the forecast once',c[0]==1,c);t1=p.evaluate("()=>document.querySelector('#ans .legs').innerText");ok('a moved departure is announced on the stop and on the drive',t0!=t1 and 'New forecast for Lookout' in p.inner_text('#shb') and 'New forecast for Lookout' in p.evaluate("()=>document.getElementById('ans').innerText"),[t0,t1]);p.click('#sheet [data-x]');ok('and stays on the drive after closing','New forecast' in p.inner_text('#ans'))
    d=copy.deepcopy(REAL)
    for u in d['wx']:
        if 'hourly' in u:
            for z in d['wx'][u]['properties']['periods']:
                if z['startTime'][:10] in('2027-01-04','2027-01-05'):z.update(temperature=15,probabilityOfPrecipitation={'value':95},shortForecast='Blizzard')
    p.unroute('**/gridpoints/'+FU+'/hourly');p.context.box[0]=d;was=p.inner_text('#ans .legs');p.clock.fast_forward(16*60*1000);p.wait_for_timeout(9000);t=p.inner_text('#ans');ok('a later refresh that moves the plan again takes the message away',p.inner_text('#ans .legs')!=was and 'New forecast' not in t,t[:200]);ok('no script errors after that',not p.errs,p.errs);p.context.close()
    b.close()
print(sum(res),'of',len(res),'passed');sys.exit(not all(res))
