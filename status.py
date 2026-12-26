import re,html,json,subprocess,datetime
u='https://openlifts.com/en/resorts/val-cenis-lanslevillard-lanslebourg-termignon/piste-map/'
s=subprocess.run(['curl','-fsSL','-m','40',u],capture_output=True,text=True,check=True).stdout
b=re.search(r'data-testid="piste-map-lifts".*?</ul>',s,re.S).group(0)
up=re.search(r'Updated[^0-9<]*(?:<[^>]+>|\s)*([0-9]{1,2} \w{3}, [0-9:]{5})',s)
L=[]
for li in re.findall(r'<li>(.*?)</li>',b,re.S):
    p=[x.strip() for x in html.unescape(re.sub(r'<[^>]+>','',li)).split('·')];t=' · '.join(p[1:]);q=t.lower()
    st='night' if 'for the night' in q else 'unknown' if 'not reported' in q else 'closed' if re.search(r'closed|hold|stopped|not running',q) else 'open' if re.search(r'\bopen\b|running',q) else 'unknown'
    L.append({'n':p[0],'s':st}); print(p[0],'|',t,'|',st)
assert len(L)>=20
t=s.replace('\\"','"');i=t.find('"runsToday":[')
Q=[]
if i>0:
    try:Q=[{'n':x['name'],'s':{True:'open',False:'closed'}.get(x['open'],'unknown')} for x in json.JSONDecoder().raw_decode(t[i+12:])[0]]
    except (ValueError,KeyError,TypeError):Q=[]
print(len(Q),'pistes')
open('status.json','w').write(json.dumps({'fetched':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),'updated':up.group(1) if up else '','lifts':L,'runs':Q},ensure_ascii=False,indent=0))
