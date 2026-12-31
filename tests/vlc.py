# VLC still tells its old place for a moment after a jump. That must not pull the room back. vlc.py <source>
import sys,types
sys.path.insert(0,sys.argv[1])
from syncplay.players import vlc
bad=0; now=[1000.0]; vlc.time=types.SimpleNamespace(time=lambda:now[0],sleep=lambda s:None)
def ok(what,right,note=''):
    global bad; bad+=not right; print('ok  ' if right else 'FAIL','vlc:',what,note)
def player(paused=False,position=25.0):
    p=vlc.VlcPlayer.__new__(vlc.VlcPlayer); p.sent=[]; p.radixChar='.'
    p._client=types.SimpleNamespace(ui=types.SimpleNamespace(showDebugMessage=lambda m:None,showErrorMessage=lambda m:None),getGlobalPosition=lambda:0.0,getGlobalPaused=lambda:False)
    p._listener=types.SimpleNamespace(sendLine=p.sent.append); p.shownVLCLatencyError=False
    p._paused=paused; p._position=position; p._previousPosition=p._previousPreviousPosition=-2; p._duration=180.0; p._filechanged=False; p._vlcVersion='3.0.24'; p._lastVLCPositionUpdate=now[0]
    p._positionAsk=p._pausedAsk=types.SimpleNamespace(set=lambda:None); return p
def says(p,position,later=0.1): now[0]+=later; p.lineReceived(('position: %s'%position).encode()); return p.getCalculatedPosition()
def near(a,b): return abs(a-b)<0.5
p=player(); p.setPosition(60.0); ok('right after the jump, before VLC says anything',near(p.getCalculatedPosition(),60),p.getCalculatedPosition())
r=[says(p,25.1+i/10) for i in range(10)]; ok('VLC is slow: we say where it goes, not where it was',all(near(x,60+(i+1)/10) for i,x in enumerate(r)),r[-1])
ok('and it is asked once',p.sent.count('set-position: 60.0')==1)
ok('it arrives',near(says(p,60.3),60.3)); ok('from then on VLC is believed',near(says(p,90.0),90.0))
p=player(); p.setPosition(60.0); [says(p,25+i/10) for i in range(25)]; ok('VLC missed it: asked again, once',p.sent.count('set-position: 60.0')==1 and sum(s.startswith('set-position') for s in p.sent)==2,p.sent)
[says(p,27.5+i/10) for i in range(40)]; ok('VLC never goes: after a while we say where it really is',near(says(p,32.0),32.0))
p=player(paused=True); p.setPosition(10.0); ok('paused, and back',near(says(p,25.0),10.0) and near(says(p,25.0,1),10.0) and near(says(p,10.0),10.0) and near(says(p,40.0),40.0))
p=player(); p.setPosition(179.5); now[0]+=1; ok('never past the end',says(p,25.0)<=180.0)
p=player(); ok('without a jump nothing changes',near(says(p,25.1),25.1) and near(says(p,80.0),80.0))
sys.exit(bool(bad))
