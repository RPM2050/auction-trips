"""Save today's real forecasts and road reports so tests run the same way every time. Usage: python3 tests/capture.py"""
import json,re,sys,time,urllib.request,concurrent.futures as cf,pathlib
R=pathlib.Path(__file__).resolve().parent.parent;s=(R/'trips/places.js').read_text()
P={m[1]:(m[2],m[3]) for m in re.finditer(r'"(\w+)":\{"n":"[^"]*","ll":\[([-\d.,]+)\],"fu":"([^"]+)"',s)}
def get(u):
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'PassRunner-tests (github.com/RPM2050)'}),timeout=30) as r:return json.load(r)
        except Exception as e:
            if i==4:print('FAIL',u,e);return None
            time.sleep(1.5*(i+1))
def one(k):
    ll,fu=P[k];b='https://api.weather.gov/gridpoints/'+fu;o={}
    d=get(b);h=get(b+'/hourly');g=get(b.replace('/forecast',''));a=get('https://api.weather.gov/alerts/active?point='+ll)
    if d:o['/gridpoints/'+fu]={'properties':{'periods':[{q:p[q] for q in('startTime','isDaytime','temperature','probabilityOfPrecipitation','shortForecast','detailedForecast')} for p in d['properties']['periods']]}}
    if h:o['/gridpoints/'+fu+'/hourly']={'properties':{'periods':[{q:p[q] for q in('startTime','temperature','probabilityOfPrecipitation','shortForecast','windSpeed')} for p in h['properties']['periods']]}}
    if g:o['/gridpoints/'+fu.replace('/forecast','')]={'properties':{q:{'values':g['properties'].get(q,{}).get('values',[])} for q in('windGust','windDirection','visibility','iceAccumulation')}}
    if a:o['/alerts/active?point='+ll]={'features':[{'properties':{q:f['properties'].get(q) for q in('event','ends','expires','parameters','description','instruction')}} for f in a['features']]}
    return o
W={}
with cf.ThreadPoolExecutor(6) as ex:
    for o in ex.map(one,P):W.update(o)
roads=get('https://raw.githubusercontent.com/RPM2050/auction-trips/data/roads.json')
json.dump({'at':int(time.time()*1000),'wx':W,'roads':roads},open(R/'tests/fixtures/real.json','w'),separators=(',',':'));print(len(P),'places',len(W),'of',len(P)*4)
