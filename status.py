"""Haalt de stand van liften en pistes op bij Open Lifts en schrijft status.json.
De bron geeft soms een oudere kopie van de pagina. Daarom: meer pogingen, en een vorige stand (vorige.json)
blijft staan als de nieuwe van hetzelfde moment is en minder weet."""
import re,html,json,subprocess,datetime,os,time
U='https://openlifts.com/en/resorts/val-cenis-lanslevillard-lanslebourg-termignon/piste-map/'
NU=lambda:datetime.datetime.now(datetime.timezone.utc)

def lees(s):
    b=re.search(r'data-testid="piste-map-lifts".*?</ul>',s,re.S).group(0)
    up=re.search(r'Updated[^0-9<]*(?:<[^>]+>|\s)*([0-9]{1,2} \w{3}, [0-9:]{5})',s)
    L=[]
    for li in re.findall(r'<li>(.*?)</li>',b,re.S):
        p=[x.strip() for x in html.unescape(re.sub(r'<[^>]+>','',li)).split('·')];q=' · '.join(p[1:]).lower()
        st='night' if 'for the night' in q else 'unknown' if 'not reported' in q else 'closed' if re.search(r'closed|hold|stopped|not running',q) else 'open' if re.search(r'\bopen\b|running',q) else 'unknown'
        L.append({'n':p[0],'s':st})
    assert len(L)>=20
    t=s.replace('\\"','"');i=t.find('"runsToday":[');Q=[]
    if i>0:
        try:Q=[{'n':x['name'],'s':{True:'open',False:'closed'}.get(x['open'],'unknown')} for x in json.JSONDecoder().raw_decode(t[i+12:])[0]]
        except (ValueError,KeyError,TypeError):Q=[]
    return {'fetched':NU().isoformat(timespec='seconds'),'updated':up.group(1) if up else '','lifts':L,'runs':Q}

def moment(j):
    """Wanneer de bron de stand vaststelde; de pagina noemt geen jaar."""
    f=datetime.datetime.fromisoformat(j['fetched'])
    try:d=datetime.datetime.strptime(f"{f.year} {j['updated']}",'%Y %d %b, %H:%M')
    except ValueError:return datetime.datetime.min
    return d.replace(year=f.year-1) if d>f.replace(tzinfo=None)+datetime.timedelta(days=2) else d

weet=lambda j:sum(x['s']!='unknown' for x in j['runs'])
# later vastgesteld wint; bij hetzelfde moment wint de kopie die de meeste pistes kent
rang=lambda j:(moment(j),weet(j))

def haal():
    beste=None
    for n in range(4):
        if n:time.sleep(6)
        try:j=lees(subprocess.run(['curl','-fsSL','-m','30','-H','Cache-Control: no-cache',f'{U}?t={int(time.time())}'],capture_output=True,text=True,check=True).stdout)
        except (subprocess.CalledProcessError,AttributeError,AssertionError) as e:print('poging mislukt:',type(e).__name__);continue
        if beste is None or rang(j)>rang(beste):beste=j
        if weet(beste)>=len(beste['runs'])*.5 and beste['runs']:break
    return beste

def kies(nieuw,oud):
    if oud and rang(oud)>rang(nieuw) and NU()-datetime.datetime.fromisoformat(oud['fetched'])<datetime.timedelta(hours=14):
        return {**oud,'fetched':nieuw['fetched']}
    return nieuw

if __name__=='__main__':
    j=haal()
    if not j:raise SystemExit('bron niet leesbaar')
    oud=None
    if os.path.exists('vorige.json'):
        try:oud=json.load(open('vorige.json'))
        except ValueError:pass
    k=kies(j,oud)
    if k is not j:print('vorige stand blijft staan: de nieuwe kopie wist minder')
    tel=lambda a:', '.join(f"{sum(x['s']==s for x in a)} {s}" for s in('open','night','closed','unknown'))
    print('stand van',k['updated'],'| liften:',tel(k['lifts']),'| pistes:',tel(k['runs']))
    json.dump(k,open('status.json','w'),ensure_ascii=False,indent=0)
