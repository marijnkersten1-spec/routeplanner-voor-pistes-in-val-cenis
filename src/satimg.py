import numpy as np,math,os,rasterio
from rasterio.windows import from_bounds,transform as wt
from pyproj import Transformer
from PIL import Image
from scipy.ndimage import map_coordinates,gaussian_filter
from concurrent.futures import ThreadPoolExecutor
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt')
W,E,S,N=6.816,6.956,45.2505,45.2985;KX=111320*math.cos(math.radians(45.275));KY=111200;DW=(E-W)*KX
X0,X1,Y0,Y1=-2600,15800,-4200,9400
px=6.8;w,h=int((X1-X0)/px),int((Y1-Y0)/px)
sx,sy=np.meshgrid(X0+(np.arange(w)+.5)*px,Y0+(np.arange(h)+.5)*px)
B='https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/32/T/LR/2026/3/S2B_32TLR_20260319_0_L2A/'
def band(b):
    with rasterio.open(B+b+'.tif') as d:
        ex,ny=Transformer.from_crs(4326,d.crs,always_xy=True).transform((DW-sx)/KX+W,sy/KY+S)
        win=from_bounds(ex.min()-100,ny.min()-100,ex.max()+100,ny.max()+100,d.transform).round_offsets().round_lengths()
        a=d.read(1,window=win,boundless=True).astype(float);t=~wt(win,d.transform);print(b,a.shape,np.percentile(a,[1,25,50,75,99]),d.tags().get('OFFSET'),flush=True)
        c,r=t*(ex,ny);return map_coordinates(a,[r-.5,c-.5],order=3)
with ThreadPoolExecutor(3) as p:im=np.stack(list(p.map(band,['B04','B03','B02'])),-1)
np.save('sat.npy',im.astype('f4'))
lo=np.percentile(im,.5,axis=(0,1));print(lo)
v=np.clip((im-lo*.8)/(10500-lo*.8),0,1.15)
v=v/(1+.0*v);v=np.clip(v,0,None)**.62
v=v+(v-np.stack([gaussian_filter(v[...,i],1.8) for i in range(3)],-1))*.7
g=v.mean(-1,keepdims=True);v=g+(v-g)*1.15
v=np.where(v>.85,.85+.13*np.tanh((v-.85)/.13),v)
v=v*.8+.19
out=v*255
fog=np.array([226,234,242.]);r=130
ex=np.minimum(np.arange(w),np.arange(w)[::-1])/r;ey=np.minimum(np.arange(h),np.arange(h)[::-1])/r
a=np.clip(np.minimum(ex[None],ey[:,None]),0,1);a=(a*a*(3-2*a))[...,None];out=fog+(out-fog)*a
Image.fromarray(out.clip(0,255).astype('uint8')).save('sat.webp',quality=78,method=6);print(w,h,os.path.getsize('sat.webp'))
