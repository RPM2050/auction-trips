"""Shared test bench: serves the app, freezes the clock, and answers weather and road requests from saved data."""
import json,re,pathlib,threading,http.server,functools,copy
from playwright.sync_api import sync_playwright
HERE=pathlib.Path(__file__).resolve().parent
REAL=json.load(open(HERE/'fixtures/real.json'))
REAL['wx']={re.sub(r'\.0(?=,|$)','',k):v for k,v in REAL['wx'].items()}
# The older suites read whole screens, so they run with every panel and fold opened. test_compact.py uses the page as people see it.
FLAT=False
OPENALL="""addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='.pan[hidden]{display:block!important}';document.head.append(s);const o=()=>document.querySelectorAll('main details:not([open])').forEach(d=>d.open=true);new MutationObserver(o).observe(document.body,{childList:true,subtree:true});o()})"""
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
def serve(root):
    s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=str(root)));threading.Thread(target=s.serve_forever,daemon=True).start();return s
def page(br,root,at=None,data=None,ls=None,w=390,h=844,down=(),hash='#drive',sw='block',tz='America/Denver'):
    data=data or REAL;s=serve(root);c=br.new_context(viewport={'width':w,'height':h},device_scale_factor=2,timezone_id=tz,service_workers=sw,reduced_motion='reduce');c.base=f'http://127.0.0.1:{s.server_port}/';c.down=set(down);c.box=[data]
    def wx(r):
        u=r.request.url.replace('https://api.weather.gov','');data=c.box[0]
        if 'wx' in c.down or u not in data['wx']:return r.abort() if 'wx' in c.down else r.fulfill(status=404,body='{}')
        r.fulfill(status=200,headers={'access-control-allow-origin':'*'},content_type='application/json',body=json.dumps(data['wx'][u]))
    c.route('https://api.weather.gov/**',wx)
    c.route('https://raw.githubusercontent.com/**',lambda r:r.abort() if 'roads' in c.down else r.fulfill(status=200,headers={'access-control-allow-origin':'*'},content_type='application/json',body=json.dumps(c.box[0]['roads'])))
    c.route(lambda u:not u.startswith(('http://127.0.0.1','https://api.weather.gov','https://raw.github')),lambda r:r.abort())
    p=c.new_page();p.errs=[];p.on('pageerror',lambda e:p.errs.append(str(e)))
    p.clock.install(time=(at or data['at'])/1000);p.clock.resume() if hasattr(p.clock,'resume') else None
    if ls:p.add_init_script('if(!sessionStorage.seeded){sessionStorage.seeded=1;for(const[k,v]of Object.entries(%s))localStorage.setItem(k,JSON.stringify(v))}'%json.dumps(ls))
    if FLAT:p.add_init_script(OPENALL)
    # Dates, routes, pickups and truck sit behind Edit trip, so open that first, as a person would
    tap=p.click
    def click(sel,**k):
        if '[data-q=' in sel and not p.is_visible(sel):
            tap('#ded' if p.is_visible('#ded') else '#ted');p.wait_for_timeout(150)
            if p.get_attribute(sel,'aria-expanded')=='true':return
        return tap(sel,**k)
    p.click=click
    p.goto(c.base+hash);return p
def settle(p,ms=6000):
    p.wait_for_function("()=>!document.querySelector('#ans .skel')&&document.querySelector('#ans').children.length>1",timeout=40000);p.wait_for_timeout(ms//2)
def whole(p,sel):
    """Everything in part of the page, plus what opens behind each place on its warning list"""
    p.evaluate("s=>document.querySelectorAll(s+' details').forEach(d=>d.open=true)",sel);t=p.inner_text(sel);L=p.locator(sel+' [data-g]')
    for i in range(L.count()):
        p.evaluate("s=>document.querySelectorAll(s+' details').forEach(d=>d.open=true)",sel);L.nth(i).click();p.wait_for_timeout(40);t+='\n'+p.inner_text('#shb .al');p.click('#sheet [data-x]')
    return t
