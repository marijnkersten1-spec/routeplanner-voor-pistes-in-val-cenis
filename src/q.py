import requests,re,io,pyarrow.parquet as pq,sys,collections,pickle
from concurrent.futures import ThreadPoolExecutor
B='https://overturemaps-us-west-2.s3.amazonaws.com/'
S=requests.Session()
class F(io.RawIOBase):
    def __init__(s,u,n):s.u,s.n,s.p=u,n,0
    def seekable(s):return True
    def readable(s):return True
    def tell(s):return s.p
    def seek(s,o,w=0):s.p=[0,s.p,s.n][w]+o;return s.p
    def readinto(s,b):
        n=min(len(b),s.n-s.p)
        if n<=0:return 0
        for k in range(4):
            r=S.get(s.u,headers={'Range':f'bytes={s.p}-{s.p+n-1}'},timeout=90)
            if r.status_code==206:break
        d=r.content;b[:len(d)]=d;s.p+=len(d);return len(d)
W,E,So,N=6.80,7.06,45.19,45.35
def ls(t):
    x=S.get(B,params={'list-type':2,'prefix':f'release/2026-12-16.0/{t}/'}).text
    return [(k,int(n)) for k,n in re.findall(r'<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>',x)]
def one(kn):
    f=pq.ParquetFile(io.BufferedReader(F(B+kn[0],kn[1]),1<<20));m=f.metadata;out=[]
    ix={m.schema.column(i).path:i for i in range(m.num_columns)}
    for g in range(m.num_row_groups):
        r=m.row_group(g);st=lambda c:r.column(ix['bbox.'+c]).statistics
        if st('xmin').min>E or st('xmax').max<W or st('ymin').min>N or st('ymax').max<So:continue
        out+=[d for d in f.read_row_group(g).to_pylist() if d['bbox']['xmin']<E and d['bbox']['xmax']>W and d['bbox']['ymin']<N and d['bbox']['ymax']>So]
    return out
for t in sys.argv[1:]:
    fs=ls(t);print(t,len(fs),sum(n for _,n in fs)/1e9,flush=True)
    with ThreadPoolExecutor(12) as p:R=sum(p.map(one,fs),[])
    pickle.dump(R,open(t.split('=')[-1]+'.pkl','wb'))
    print(len(R),collections.Counter((d.get('subtype'),d.get('class')) for d in R).most_common(50),flush=True)
