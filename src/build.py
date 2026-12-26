import pickle,shapely,numpy as np,math,requests,io,json,os,networkx as nx,collections
from shapely.geometry import LineString,Point
from shapely.ops import substring
from PIL import Image
from scipy.ndimage import gaussian_filter,map_coordinates
W,E,S,N=6.816,6.956,45.2505,45.2985
KX=111320*math.cos(math.radians(45.275));KY=111200
def xy(lon,lat):return((lon-W)*KX,(lat-S)*KY)
Z=14;n2=2**Z
def tx(lon):return(lon+180)/360*n2
def ty(lat):r=math.radians(lat);return(1-math.asinh(math.tan(r))/math.pi)/2*n2
x0,x1,y0,y1=int(tx(W-.01)),int(tx(E+.01)),int(ty(N+.01)),int(ty(S-.01))
if not os.path.exists('dem.npy'):
    D=np.zeros(((y1-y0+1)*256,(x1-x0+1)*256))
    for x in range(x0,x1+1):
        for y in range(y0,y1+1):
            a=np.array(Image.open(io.BytesIO(requests.get(f'https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{Z}/{x}/{y}.png',timeout=60).content)).convert('RGB')).astype(float)
            D[(y-y0)*256:(y-y0+1)*256,(x-x0)*256:(x-x0+1)*256]=a[...,0]*256+a[...,1]+a[...,2]/256-32768
    np.save('dem.npy',D)
D=gaussian_filter(np.load('dem.npy'),1.5)
def ele(lon,lat):return map_coordinates(D,[(np.vectorize(ty)(lat)-y0)*256-.5,(np.vectorize(tx)(lon)-x0)*256-.5],order=1)
def el(x,y):return ele(np.atleast_1d(np.array(x)/KX+W),np.atleast_1d(np.array(y)/KY+S))
print('dem',D.min(),D.max())
# --- relief, south up
sc=1700/((E-W)*KX);w=1700;h=int((N-S)*KY*sc)
gx,gy=np.meshgrid(((np.arange(w)+.5)/sc),((np.arange(h)+.5)/sc));gx=gx[:,::-1] # south-up: x flipped, y grows northward downwards
H=el(gx.ravel(),gy.ravel()).reshape(h,w)
dy,dx=np.gradient(gaussian_filter(H,1.2),1/sc);z=1.1
nn=np.sqrt((dx*z)**2+(dy*z)**2+1);L=np.array([-.5,-.6,.62]);L/=np.linalg.norm(L)
sh=(-dx*z*L[0]-dy*z*L[1]+L[2])/nn
sh=np.clip((sh-.05)/.95,0,1)
a=np.array([184,194,203.]);b=np.array([252,253,255.]);im=a+(b-a)*(sh[...,None]**.75)
low=np.clip((1750-H)/450,0,1)[...,None]*.22;im=im*(1-low)+np.array([190,204,190])*low
con=(np.floor(H/100)!=np.floor(np.roll(H,1,0)/100))|(np.floor(H/100)!=np.floor(np.roll(H,1,1)/100));con[0]=0;con[:,0]=0
im[con]=im[con]*.95
Image.fromarray(im.clip(0,255).astype('uint8')).save('relief.webp',quality=80,method=6);print('relief',w,h,os.path.getsize('relief.webp'))
# --- features
Ls=pickle.load(open('land_use.pkl','rb'));I=pickle.load(open('infrastructure.pkl','rb'))
fix={'Quebecoise':'Québecoise','vers la berche':'Vers la Berche','M. Jacot Solert':'M.J. Solert','MJ St.Genix':'M.J. St. Genix',"L'Arcelle":'Arcelle','Forestière':'La Forestière','Côte Essasarts':'Côte Essarts','Napoleon':'Napoléon','Tetras':'Tétras','Le lac':'Le Lac'}
col={'novice':0,'easy':1,'intermediate':2,'advanced':3,'expert':3}
P=[]
for d in Ls:
    if d['class'] not in('downhill','connection'):continue
    g=shapely.from_wkb(d['geometry'])
    if g.geom_type!='LineString' or g.centroid.x>6.96:continue
    t=dict(d['source_tags'] or [])
    if t.get('piste:difficulty')=='freeride':continue
    nm=(d['names'] or {}).get('primary');nm='Cugne' if d['sources'][0]['record_id'].startswith('w257415636') else fix.get(nm,nm);al=t.get('piste:name')
    if not nm and al:nm,al=al,None
    P.append(dict(g=LineString([xy(*c) for c in g.coords]),n=nm,al=al,c=col.get(t.get('piste:difficulty')),both=t.get('oneway')=='no',raw=t.get('piste:grooming')=='backcountry',id=d['sources'][0]['record_id']))
A=[]
spd=dict(gondola=6,mixed_lift=5,chair_lift=4.5,platter=3,magic_carpet=.7)
for d in I:
    if d['subtype']!='aerialway' or d['class'] not in spd:continue
    g=shapely.from_wkb(d['geometry']);
    if g.centroid.x>6.96 or g.centroid.x<6.812:continue
    t=dict(d['source_tags']);c=[xy(*q) for q in g.coords]
    e=el(*zip(c[0],c[-1]))
    if e[0]>e[1]+3:c=c[::-1];e=e[::-1];print('flip',d['names']['primary'])
    ln=LineString(c).length;u=t.get('aerialway:duration')
    v=spd[d['class']]
    if t.get('aerialway:occupancy') in('2','3'):v=2.4
    m=(int(u.split(':')[0])+int(u.split(':')[1])/60) if u and ':' in u else float(u) if u else ln/v/60
    nm0=d['names']['primary'].replace('TSD6 ','');ln3=math.hypot(ln,float(e[1]-e[0]))
    if d['class']=='chair_lift':v=2.4 if nm0 in('Plan Cardinal','Met','Sources','Pré Novel','Pont des Chèvres') else 5
    if not u or ln/m/60>7:m=ln3/v/60+(.4 if v>3 else .2)
    nm=d['names']['primary'].replace('TSD6 ','')
    A.append(dict(n=nm,k=d['class'],o=int(t.get('aerialway:occupancy',0)),m=round(m,1),c=c,e=[round(float(q)) for q in e]))
    print('LIFT',nm,d['class'],round(ln),e.round(),round(m,1),[(round(q[0]/KX+W,4),round(q[1]/KY+S,4)) for q in(c[0],c[-1])])
# --- noding
cuts=[{0.,p['g'].length} for p in P]
conn=[]
tree=shapely.STRtree([p['g'] for p in P])
for i,p in enumerate(P):
    for j in tree.query(p['g']):
        if j<=i:continue
        x=p['g'].intersection(P[j]['g'])
        pts=[]
        for q in(getattr(x,'geoms',None) or [x]):
            if q.is_empty:continue
            if q.geom_type=='Point':pts.append(q)
            else:pts+=[Point(q.coords[0]),Point(q.coords[-1])]
        for q in pts:cuts[i].add(p['g'].project(q));cuts[j].add(P[j]['g'].project(q))
def attach(pt,R,skip=None):
    for j in tree.query(pt.buffer(R)):
        if j==skip:continue
        dd=P[j]['g'].distance(pt)
        if dd<=R:
            s=P[j]['g'].project(pt);near=min(cuts[j],key=lambda c:abs(c-s))
            if abs(near-s)<12:s=near
            cuts[j].add(s);q=P[j]['g'].interpolate(s);conn.append((pt.coords[0],q.coords[0]))
for i,p in enumerate(P):
    for q in(p['g'].coords[0],p['g'].coords[-1]):attach(Point(q),45,i)
for a in A:
    for q in(a['c'][0],a['c'][-1]):attach(Point(q),110 if a['n']=='Tannes' else 85)
ends=[Point(q) for a in A for q in(a['c'][0],a['c'][-1])]
for i in range(len(ends)):
    for j in range(i):
        if ends[i].distance(ends[j])<130:conn.append((ends[i].coords[0],ends[j].coords[0]))
V=[]
def node(q):
    for k,v in enumerate(V):
        if math.dist(v,q)<9:return k
    V.append((q[0],q[1]));return len(V)-1
Ed=[]
for a in A:a['u'],a['v']=node(a['c'][0]),node(a['c'][-1])
for i,p in enumerate(P):
    s=sorted(cuts[i])
    for a,b in zip(s,s[1:]):
        if b-a<1:continue
        g=substring(p['g'],a,b).simplify(2.5);u,v=node(g.coords[0]),node(g.coords[-1])
        if u==v and b-a<25:continue
        m=max(2,int((b-a)/25));pr=[g.interpolate(k/m,normalized=True) for k in range(m+1)];z=el([q.x for q in pr],[q.y for q in pr])
        Ed.append(dict(p=i,u=u,v=v,l=b-a,c=list(g.coords),z=[float(q) for q in z]))
ds=collections.defaultdict(float)
for e in Ed:ds[e['p']]+=e['z'][-1]-e['z'][0]
rev=0
for e in Ed:
    p=P[e['p']]
    if ds[e['p']]>12:
        rev+=1;print('reverse?',p['n'],p['id'],round(ds[e['p']]));e['u'],e['v']=e['v'],e['u'];e['c']=e['c'][::-1];e['z']=e['z'][::-1]
    if abs(e['z'][0]-e['z'][-1])/e['l']<.02 and p['c'] is None:p['both']=True
C={}
for a,b in conn:
    u,v=node(a),node(b)
    if u!=v:C[(min(u,v),max(u,v))]=math.dist(V[u],V[v])
ze=el(*zip(*V))
G=nx.DiGraph()
for a in A:G.add_edge(a['u'],a['v'])
for e in Ed:
    G.add_edge(e['u'],e['v'])
    if P[e['p']]['both']:G.add_edge(e['v'],e['u'])
for u,v in C:
    d=ze[u]-ze[v]
    if d>-8:G.add_edge(u,v)
    if d<8:G.add_edge(v,u)
sc_=sorted(nx.strongly_connected_components(G),key=len,reverse=True)
print('V',len(V),'E',len(Ed),'conn',len(C),'SCC',[len(s) for s in sc_[:12]]);main=sc_[0]
for a in A:
    if a['u'] not in main or a['v'] not in main:print('lift off main',a['n'],a['k'],a['u'] in main,a['v'] in main)
for e in Ed:
    if e['u'] not in main or e['v'] not in main:print('edge off',P[e['p']]['n'],P[e['p']]['c'],P[e['p']]['id'],round(e['l']),e['u'] in main,e['v'] in main,[(round(V[k][0]/KX+W,4),round(V[k][1]/KY+S,4),round(ze[k])) for k in(e['u'],e['v'])])
pickle.dump((V,Ed,C,A,P,[float(q) for q in ze],G,main,(E-W)*KX,(N-S)*KY),open('g.pkl','wb'))
