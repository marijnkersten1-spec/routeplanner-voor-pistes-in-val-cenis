"""Een slechtere kopie mag een betere stand niet vervangen, een nieuwere stand altijd wel."""
import sys,os,datetime
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
import status as s
nu=datetime.datetime.now(datetime.timezone.utc)
def j(min_oud,pistes,lift='open'):
    t=nu-datetime.timedelta(minutes=min_oud)
    return {'fetched':nu.isoformat(timespec='seconds'),'updated':f"{t.day} {t:%b}, {t:%H:%M}",'lifts':[{'n':'a','s':lift}],'runs':[{'n':str(i),'s':p} for i,p in enumerate(pistes)]}
goed,slecht=j(60,['open','closed']),j(60,['unknown']*2,'night')
assert s.kies(slecht,goed)['runs']==goed['runs'],'oude kopie overschrijft'
assert s.kies(goed,slecht)==goed
avond=j(1,['unknown']*2,'night');assert s.kies(avond,goed)==avond,'nieuwere stand moet winnen'
dicht=j(1,['closed']*2,'closed');assert s.kies(dicht,goed)==dicht
assert s.kies(goed,None)==goed
print('status kiezen: goed')
