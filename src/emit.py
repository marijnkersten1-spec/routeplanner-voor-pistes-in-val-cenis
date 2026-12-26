import pickle,collections,networkx as nx,json,base64,math
V,Ed,C,A,P,z,G,main,w,h=pickle.load(open('g.pkl','rb'))
Ed=[e for e in Ed if e['u'] in main and e['v'] in main]
gk={};groups=[]
def gid(p):
    k=p['n'] or p['id'].split('@')[0]
    if k not in gk:gk[k]=len(groups);groups.append(dict(k=k,n=p['n'] or '',cl=collections.Counter()))
    return gk[k]
for e in Ed:
    p=P[e['p']];e['g']=gid(p);c=p['c'];e['cc']=-1 if c is None else c;groups[e['g']]['cl'][e['cc']]+=e['l']
out=[]
for i,g in enumerate(groups):
    H=nx.DiGraph();ns=set()
    def add(u,v,cost,own,ref):
        if not H.has_edge(u,v) or H[u][v]['w']>cost:H.add_edge(u,v,w=cost,own=own,ref=ref)
    for j,e in enumerate(Ed):
        p=P[e['p']];mine=e['g']==i or (g['n'] and p['al']==g['n'])
        if e['g']==i:ns|={e['u'],e['v']}
        add(e['u'],e['v'],e['l']*(1 if mine else 15),e['l'] if mine else -3*e['l'],['p',j,0])
        if p['both']:add(e['v'],e['u'],e['l']*(1 if mine else 15),e['l'] if mine else -3*e['l'],['p',j,1])
    for j,((u,v),d) in enumerate(C.items()):
        if z[u]-z[v]>-8:add(u,v,d*4,-d*2,['w',j,0])
        if z[v]-z[u]>-8:add(v,u,d*4,-d*2,['w',j,1])
    best=(-1e9,None)
    for u in ns:
        _,pa=nx.single_source_dijkstra(H,u,weight='w')
        for v in ns:
            if v==u or v not in pa:continue
            q=pa[v];s=sum(H[a][b]['own'] for a,b in zip(q,q[1:]))+max(0,z[u]-z[v])*.5
            if s>best[0]:best=(s,q)
    q=best[1]
    if not q:print('norun',g['k'],g['cl']);q=[]
    r=[H[a][b]['ref'] for a,b in zip(q,q[1:])]
    L=sum(Ed[x[1]]['l'] for x in r if x[0]=='p');tot=sum(g['cl'].values())
    if g['n']:print(g['n'],dict((k,round(v)) for k,v in g['cl'].items()),'run',round(L),'drop',round(z[q[0]]-z[q[-1]]) if q else None)
    out.append([g['k'],g['n'],g['cl'].most_common(1)[0][0],max(g['cl']),r])
Es=[]
for e in Ed:
    p=P[e['p']];Zs=e['z'];st=max(1,len(Zs)//max(2,round(e['l']/80)));zz=[round(q) for q in Zs[:-1:st]]+[round(Zs[-1])]
    Es.append([e['u'],e['v'],round(e['l']),e['g'],e['cc'],int(p['both']),int(p['raw']),[round(q) for x,y in e['c'] for q in(w-x,y)],zz])
D=dict(w=round(w),h=round(h),V=[[round(w-x),round(y),round(q)] for (x,y),q in zip(V,z)],E=Es,
 C=[[u,v,round(d)] for (u,v),d in C.items()],G=out,
 L=[[a['n'],a['k'],a['o'],a['m'],a['u'],a['v'],round(math.dist(a['c'][0],a['c'][-1]))] for a in A])
pn=json.load(open('pano.json'));assert len(pn['E'])==len(Es);D['P']=pn
s=json.dumps(D,ensure_ascii=False,separators=(',',':'));print(len(s))
t=open('app.html').read() if __import__('os').path.exists('app.html') else ''
if t:
    t=t.replace('__PANO__','data:image/webp;base64,'+base64.b64encode(open('pano.webp','rb').read()).decode()).replace('/*DATA*/null',s).replace('__RELIEF__','data:image/webp;base64,'+base64.b64encode(open('sat.webp','rb').read()).decode())
    open('../claude.html','w').write(t.replace('<!--WEB-->\n',''))
    web='''<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="icon-192.png"><link rel="apple-touch-icon" href="icon-180.png">
<meta name="apple-mobile-web-app-title" content="Val Cenis"><meta name="apple-mobile-web-app-capable" content="yes">
<meta name="theme-color" content="#ff7a28"><meta name="description" content="Plan je skiroute over de pistes en liften van Val Cenis.">'''
    t=t.replace('<!--WEB-->',web);open('../index.html','w').write(t);print('html',len(t))
