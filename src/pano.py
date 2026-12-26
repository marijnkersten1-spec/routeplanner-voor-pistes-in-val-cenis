import numpy as np,math,pickle,shapely,sys,os,json
from PIL import Image,ImageDraw
from scipy.ndimage import map_coordinates as mc,gaussian_filter as gf
from scipy.spatial import cKDTree
from pyproj import Transformer
rng=np.random.default_rng(3)
W,E,S,N=6.816,6.956,45.2505,45.2985;KX=111320*math.cos(math.radians(45.275));KY=111200;DW=(E-W)*KX
z=np.load('far.npz');D=gf(z['D'],.8);a0,b0,n=z['o'];ss=z['S'].astype('f4');t=z['t']
lon=lambda x:(DW-x)/KX+W;lat=lambda y:y/KY+S;SX=lambda lo:DW-(lo-W)*KX;SY=lambda la:(la-S)*KY
def hgt(x,y):
    la=np.radians(lat(y));return mc(D,[((1-np.arcsinh(np.tan(la))/np.pi)/2*n-b0)*256-.5,((lon(x)+180)/360*n-a0)*256-.5],order=1,mode='nearest')
# wereldraster
G=10;gx0,gx1,gy0,gy1=-13500,21500,-20500,5700
gx,gy=np.meshgrid(np.arange(gx0,gx1,G)+G/2,np.arange(gy0,gy1,G)+G/2)
H=hgt(gx,gy);dy,dx=np.gradient(gf(H,.8),G);VE=1.35
ex,ny=Transformer.from_crs(4326,32632,always_xy=True).transform(lon(gx),lat(gy))
sat=np.stack([mc(ss[...,i],[(ny-t[5])/t[4]-.5,(ex-t[2])/t[0]-.5],order=1,mode='nearest') for i in range(3)],-1);lum=sat.mean(-1)
nn=np.sqrt((dx*VE)**2+(dy*VE)**2+1);L=np.array([.72,.02,.55]);L/=np.linalg.norm(L)
sh=np.clip((-dx*VE*L[0]-dy*VE*L[1]+L[2])/nn,0,1);sh=np.clip((sh-.05)/.86,0,1);sh=sh*sh*(3-2*sh)
snow=np.array([112,154,212.])+(np.array([253,254,255.])-np.array([112,154,212.]))*sh[...,None]
rock=np.array([70,84,116.])+(np.array([158,152,156.])-np.array([70,84,116.]))*sh[...,None]
sl=np.hypot(dx,dy)
rk=np.clip((4200-gf(lum,.6))/2600,0,1)*np.clip((H-2050)/200,0,1)*np.clip((sl-.35)/.25,0,1)*.8
col=snow*(1-rk[...,None])+rock*rk[...,None]
fo=(lum<1500)&(H<2230)&(sat[...,0]<=sat[...,1]*1.12)
fs=gf(fo.astype(float),1.2)
und=np.array([84,122,150.])+(np.array([150,182,196.])-np.array([84,122,150.]))*sh[...,None]
fa=np.clip(fs*1.2,0,.85)[...,None];col=col*(1-fa)+und*fa
print('forest km2',fo[(gy>-3000)].sum()/1e4)
wat=pickle.load(open('x_water.pkl','rb'));im=Image.new('L',(gx.shape[1],gx.shape[0]));dr=ImageDraw.Draw(im);rivers=[]
for d in wat:
    g=shapely.from_wkb(d['geometry']);nm=(d['names']or{}).get('primary')
    if g.geom_type in('Polygon','MultiPolygon'):
        for q in getattr(g,'geoms',[g]):
            if q.area*KX*KY>40000 and d.get('subtype') in('lake','reservoir','water','human_made'):dr.polygon([((SX(a)-gx0)/G,(SY(b)-gy0)/G) for a,b in q.exterior.coords],fill=255)
    elif g.geom_type=='LineString' and nm in("L'Arc","Arc","l'Arc"):rivers.append([(SX(a),SY(b)) for a,b in g.coords])
lk=gf(np.array(im)/255.,.8)[...,None];col=col*(1-lk)+np.array([146,204,228.])*lk;print('rivers',len(rivers))
# camera
CX,CY,CZ=5500,11000,8300;F=1700;Q=2
U0,U1=-1.08,1.5;A0,A1=math.radians(3.2),math.radians(49);FV=2250
PW,PH=int((U1-U0)*F),int((A1-A0)*FV)
def proj(x,y,h):
    d=CY-np.asarray(y,float);return ((np.asarray(x)-CX)/d-U0)*F,(np.arctan((CZ-np.asarray(h)*VE)/d)-A0)*FV,d
SW,SH=PW*Q//1,PH*Q
dd=np.concatenate([np.arange(CY-5650,12000,6.),12000*1.0009**np.arange(0,1060)]);dd=dd[dd<31000]
rows=np.arange(SH)/Q;out=np.zeros((SH,SW,3),'f4');dep=np.full((SH,SW),1e9,'f4')
for c0 in range(0,SW,400):
    c=np.arange(c0,min(SW,c0+400));u=(c+.5)/Q/F+U0
    X=CX+u[None]*dd[:,None];Y=np.broadcast_to((CY-dd)[:,None],X.shape)
    P=[(Y-gy0)/G-.5,(X-gx0)/G-.5];h=mc(H,P,order=1,mode='constant',cval=0)
    r=(np.arctan((CZ-h*VE)/dd[:,None])-A0)*FV; m=np.minimum.accumulate(r,0)
    ii=np.zeros((SH,len(c)))
    for k in range(len(c)):
        mm=m[:,k][::-1];j=np.searchsorted(mm,rows,side='left') # oplopend
        i=len(dd)-1-j;hit=(i>=0)&(i<len(dd));i=np.clip(i,0,len(dd)-2)
        i=np.where(rows>=mm[-1],0,i);a,b=m[i,k],m[i+1,k];f=np.where(a>b,np.clip((a-rows)/np.maximum(a-b,1e-6),0,1),0)
        ii[:,k]=np.where(rows<mm[0],-1,i+f)
    s=ii<0;I=np.clip(ii,0,len(dd)-1);i0=I.astype(int);i1=np.minimum(i0+1,len(dd)-1);f=I-i0
    de=dd[i0]*(1-f)+dd[i1]*f;x=CX+u[None]*de;y=CY-de
    P=[(y-gy0)/G-.5,(x-gx0)/G-.5]
    for q in range(3):out[:,c,q]=np.where(s,-1,mc(col[...,q],P,order=1,mode='nearest'))
    od=(x<gx0+30)|(x>gx1-30)|(y<gy0+30);out[:,c][od]=-1;s=s|od
    fg=rows[:,None]>m[0][None];out[:,c]=np.where(fg[...,None],np.array([222,234,247.]),out[:,c])
    dep[:,c]=np.where(s,1e9,de)
sky0,sky1=np.array([33,96,170.]),np.array([176,214,240.])
sk=out[...,0]<0;hz=np.clip((dep-10500)/17000,0,.62)[...,None];hz[sk]=0
out=out*(1-hz)+np.array([150,192,230.])*hz
g=np.clip(rows/(FV*math.radians(7)),0,1)[:,None,None]**1.1;sky=np.broadcast_to(sky0+(sky1-sky0)*g,out.shape);out=np.where(sk[...,None],sky,out)
img=Image.fromarray(out.clip(0,255).astype('uint8'));dr=ImageDraw.Draw(img)
# rivier
for r in rivers:
    p=np.array(r);p=p[(p[:,1]<5600)&(p[:,0]>-6000)&(p[:,0]<15500)]
    if len(p)<2:continue
    a,b,_=proj(p[:,0],p[:,1],hgt(p[:,0],p[:,1]));dr.line([(x*Q,y*Q) for x,y in zip(a,b)],fill=(86,150,190),width=5,joint='curve')
# bomen en huizen
V,Ed,C,A,Pi,ze,GG,main,w,h_=pickle.load(open('g.pkl','rb'))
pp=[];
for e in Ed:
    q=shapely.LineString(e['c'])
    pp+=[(w-q.interpolate(s).x,q.interpolate(s).y) for s in np.arange(0,q.length,9)]
for a in A:
    q=shapely.LineString([a['c'][0],a['c'][-1]]);pp+=[(w-q.interpolate(s).x,q.interpolate(s).y) for s in np.arange(0,q.length,9)]
T=cKDTree(pp)
B=[]
for d in pickle.load(open('x_building.pkl','rb')):
    g=shapely.from_wkb(d['geometry']);c=g.centroid;B.append((SX(c.x),SY(c.y),math.sqrt(g.area*KX*KY)))
TB=cKDTree([b[:2] for b in B])
sp=23;tx,ty=np.meshgrid(np.arange(-9000,17500,sp),np.arange(-5000,5600,sp));tx=(tx+rng.uniform(-11,11,tx.shape)).ravel();ty=(ty+rng.uniform(-11,11,ty.shape)).ravel()
f=mc(fs,[(ty-gy0)/G-.5,(tx-gx0)/G-.5],order=1);k=f>rng.uniform(.25,.75,f.shape);tx,ty=tx[k],ty[k]
k=(T.query(np.c_[tx,ty])[0]>24)&(TB.query(np.c_[tx,ty])[0]>18);tx,ty=tx[k],ty[k];th=hgt(tx,ty)
its=[(ty[i],0,tx[i],th[i],0) for i in range(len(tx))]+[(b[1],1,b[0],float(hgt(np.array([b[0]]),np.array([b[1]]))[0]),b[2]) for b in B if b[1]<5600]
print('trees',len(tx));its.sort()
for y,k,x,h,s in its:
    a,b,d=proj(x,y,h);X,Y=a*Q,b*Q
    if not(4<X<SW-4 and 4<Y<SH-1) or dep[int(Y)-3,int(X)]<d-90:continue
    m=F/d*Q
    if k==0:
        r=rng.uniform(.75,1.25);hh=36*m*r;ww=9.5*m*r;v=rng.uniform(-9,9);hz=min(.35,max(0,(d-8000)/12000))
        c1=[int(q*(1-hz)+z*hz+v) for q,z in zip((38,72,92),(150,185,215))];c2=[int(q*(1-hz)+z*hz+v) for q,z in zip((86,128,136),(165,198,222))]
        dr.polygon([(X-ww*1.9,Y+ww*.35),(X,Y-ww*.3),(X+ww*.6,Y+ww*.4)],fill=(92,130,172))
        dr.polygon([(X-ww,Y),(X,Y-hh),(X+ww,Y)],fill=tuple(c1));dr.polygon([(X+ww*.05,Y),(X,Y-hh),(X+ww,Y)],fill=tuple(c2))
        if r>.95:dr.line([(X,Y-hh),(X+ww*.45,Y-hh*.5)],fill=(214,230,242),width=1)
    else:
        q=min(26,max(9,s))*1.5*m/2;hh=q*.95
        dr.polygon([(X-q,Y),(X-q,Y-hh),(X+q,Y-hh),(X+q,Y)],fill=(134,98,78));dr.rectangle([X+q*.2,Y-hh,X+q,Y],fill=(186,146,112))
        dr.polygon([(X-q*1.25,Y-hh*.9),(X-q*.75,Y-hh*1.9),(X+q*.75,Y-hh*1.9),(X+q*1.25,Y-hh*.9)],fill=(250,252,255));dr.line([(X-q*1.25,Y-hh*.9),(X+q*1.25,Y-hh*.9)],fill=(120,140,170),width=1)
img=img.resize((PW,PH),Image.LANCZOS)
a=np.array(img).astype(float);bt=np.array([222,234,247.]);f=np.clip((np.arange(PH)-(PH-110))/110,0,1)[:,None,None];a=a*(1-f)+bt*f
Image.fromarray(a.astype('uint8')).save('pano.webp',quality=76,method=6);print(PW,PH,os.path.getsize('pano.webp'))
# coordinaten
ux=[];K=4.3
def pj(x,y):
    h=hgt(np.atleast_1d(x).astype(float),np.atleast_1d(y).astype(float));return proj(np.atleast_1d(x),np.atleast_1d(y),h)
vx=np.array([(w-v[0],v[1]) for v in V]);a,b,_=pj(vx[:,0],vx[:,1]);OX=a.min();OY=b.min()-30
R=lambda a,b:[int(q) for p in zip(np.round((a-OX)*K),np.round((b-OY)*K)) for q in p]
EP=[]
for e in Ed:
    if e['u'] not in main or e['v'] not in main:continue
    q=shapely.LineString(e['c']);m=max(1,int(q.length/45));p=shapely.segmentize(q,45);p=np.array(p.coords);a1,b1,_=pj(w-p[:,0],p[:,1])
    a1[0],b1[0]=a[e['u']],b[e['u']];a1[-1],b1[-1]=a[e['v']],b[e['v']]
    l=shapely.LineString(np.c_[a1,b1]).simplify(.35);c=np.array(l.coords);EP.append(R(c[:,0],c[:,1]))
want={'Pointe de Charbonnel':0,'Pointe de Ronce':0,'Pointe du Lamet':0,'Rocciamelone':'Rochemelon','Signal du Grand Mont Cenis':0,"Mont d'Ambin / Rocca d'Ambin":"Mont d'Ambin",'Signal du Petit Mont Cenis':0,'Pointe de Cugne':0,'Mont Froid':0,'Aiguille de Scolette / Pierre Menue':'Aiguille de Scolette'}
pk=[]
for d in pickle.load(open('x_landpeak.pkl','rb')):
    nm=(d['names']or{}).get('primary') or ''
    if nm in want:
        g=shapely.from_wkb(d['geometry']);x,y=SX(g.x),SY(g.y);h=float(max(hgt(x+np.arange(-40,41,20)[:,None]*np.ones(5),y+np.arange(-40,41,20)*np.ones((5,1))).ravel()));a2,b2,dd2=proj(x,y,h)
        i,j=int(b2*Q)+3,int(a2*Q);vis=0<=i<SH and 0<=j<SW and dep[i,j]>dd2-250;print(nm,d.get('elevation'),round(float(a2)),round(float(b2)),vis)
        if vis:pk.append([want[nm] or nm,d.get('elevation'),*R(np.array([a2]),np.array([b2]))])
lx,ly,_=proj(1992,-1483,1960);
json.dump(dict(V=[R(np.array([p]),np.array([q])) for p,q in zip(a,b)],E=EP,pk=pk,lake=R(np.array([lx]),np.array([ly])),w=round((a.max()-OX)*K),h=round((b.max()-OY)*K),r=[round(-OX*K),round(-OY*K),round(PW*K),round(PH*K)]),open('pano.json','w'),separators=(',',':'));print(os.path.getsize('pano.json'),json.load(open('pano.json'))['r'],round((a.max()-OX)*K),round((b.max()-OY)*K))
