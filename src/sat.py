import requests,re
from concurrent.futures import ThreadPoolExecutor
B='https://sentinel-cogs.s3.us-west-2.amazonaws.com/'
def ls(p):
    x=requests.get(B,params={'list-type':2,'prefix':p,'delimiter':'/'},timeout=40).text
    return re.findall(r'<CommonPrefixes><Prefix>([^<]+)',x)
P=[]
q=[f'sentinel-s2-l2a-cogs/32/T/LR/{y}/{m}/' for y in(2022,2023,2024,2025,2026) for m in(1,2,3,4)]
with ThreadPoolExecutor(10) as p:P=sum(p.map(ls,q),[])
def j(p):
    n=p.split('/')[-2]
    try:
        d=requests.get(B+p+n+'.json',timeout=40).json();r=d['properties'];return(r.get('eo:cloud_cover',100),r.get('s2:nodata_pixel_percentage',r.get('sentinel:data_coverage')),n,r.get('s2:snow_ice_percentage'),p)
    except Exception as e:return(999,0,n,str(e)[:50],p)
with ThreadPoolExecutor(16) as p:R=sorted(p.map(j,P),key=lambda r:r[0])
print(len(R));[print(r) for r in R[:22]]
