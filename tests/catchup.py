# A slow mpv that first repeats the position it was told, and only later turns out to be behind. May not move the friends.
import sys,types
sys.path.insert(0,sys.argv[1])
from syncplay import client as m
def run(echo,behind,delay):
    now=[1000.0]; m.time=types.SimpleNamespace(time=lambda:now[0],strftime=lambda *a:'')
    c=m.SyncplayClient.__new__(m.SyncplayClient); room=lambda:now[0]-900
    sent=[]; real=[None]; corrected=[]
    c._catchingUpSince=now[0]; c.lastUpdatedFileTime=now[0]+.1; c._lastCatchUp=None; c._catchUpMatches=0; c._playerPosition=0.0; c._playerPaused=True; c._lastGlobalUpdate=1; c.serverFeatures={}
    c.getUserOffset=lambda:0; c.getGlobalPosition=room; c.getGlobalPaused=lambda:False; c.getPlayerPosition=lambda:c._playerPosition; c.getPlayerPaused=lambda:c._playerPaused
    c.userlist=types.SimpleNamespace(currentUser=types.SimpleNamespace(file={'duration':1000})); c.recentlyRewound=lambda:False; c._recentlyAdvanced=lambda:False; c._globalPosition=0
    c._protocol=types.SimpleNamespace(sendState=lambda p,pa,seek,*a:sent.append((round(now[0]-1000,1),seek)))
    c._player=types.SimpleNamespace(setPosition=lambda p:corrected.append(now[0]),setPaused=lambda p:None)
    start=now[0]; done=None
    while now[0]<start+15:
        now[0]+=.1; t=now[0]-start
        late=[x for x in corrected if x>start+echo]  # Only after it is really playing does a correction help
        position=room() if t<echo or (late and now[0]>late[0]+delay) else room()-behind
        c.updatePlayerStatus(False,position)
        if c._catchingUpSince is None and done is None: done=round(t,1)
    return [s for s in sent if s[1]],done
bad=0
for echo,behind,delay in ((1,2,.3),(2.6,2,.3),(3.2,2,.5),(3.2,5,.5),(0,40,.5)):
    seeks,done=run(echo,behind,delay); right=not seeks and done is not None; bad+=not right
    print('ok  ' if right else 'FAIL','slow mpv, repeats for %.1f s, %d s behind: jumps sent %s, done after %s s'%(echo,behind,seeks,done))
sys.exit(bool(bad))
