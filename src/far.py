import numpy as np,math,requests,io,os,rasterio
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
from rasterio.windows import from_bounds,transform as wt
from pyproj import Transformer
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt')
LW,LE,LS,LN=6.62,7.16,45.06,45.335
Z=13;n=2**Z;tx=lambda l:(l+180)/360*n;ty=lambda a:(1-np.arcsinh(np.tan(np.radians(a)))/np.pi)/2*n
a0,a1,b0,b1=int(tx(LW)),int(tx(LE)),int(ty(LN)),int(ty(LS));D=np.zeros(((b1-b0+1)*256,(a1-a0+1)*256),'f4')
def g(q):
    x,y=q;a=np.array(Image.open(io.BytesIO(requests.get(f'https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{Z}/{x}/{y}.png',timeout=60).content)).convert('RGB')).astype(float)
    D[(y-b0)*256:(y-b0+1)*256,(x-a0)*256:(x-a0+1)*256]=a[...,0]*256+a[...,1]+a[...,2]/256-32768
def band(b):
    with rasterio.open('https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/32/T/LR/2026/3/S2B_32TLR_20260319_0_L2A/'+b+'.tif') as d:
        T=Transformer.from_crs(4326,d.crs,always_xy=True);e,nn=T.transform([LW,LE,LW,LE],[LS,LS,LN,LN]);w=from_bounds(min(e),min(nn),max(e),max(nn),d.transform).round_offsets().round_lengths()
        return d.read(1,window=w,boundless=True),wt(w,d.transform)
with ThreadPoolExecutor(20) as p:
    R=[p.submit(band,b) for b in('B04','B03','B02')];list(p.map(g,[(x,y) for x in range(a0,a1+1) for y in range(b0,b1+1)]));R=[r.result() for r in R]
np.savez('far.npz',D=D,o=[a0,b0,n],S=np.stack([r[0] for r in R],-1),t=np.array(R[0][1])[:6]);print(D.shape,D.min(),D.max(),R[0][0].shape)
