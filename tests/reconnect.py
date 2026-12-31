# The connection drops while watching and comes back: nobody may go back to 0:00. With a real mpv, a private server that
# is stopped and started again, and a pretend friend.   python reconnect.py <source folder> <folder with media/, for the logs>
import sys,os,time,subprocess,signal,socket
T=os.path.dirname(os.path.abspath(__file__))
CASES=('alone','alone-paused','friend-later','friend-first','friend-paused','cut-alone','cut-friend','other-video','friend-player-closed')
if sys.argv[1]=='far':  # Between SyncBloom and the server: 60 ms each way, like a server on the internet. Without it the fault often hides
    from twisted.internet import reactor,protocol
    class End(protocol.Protocol):
        other=None
        def connectionMade(self):
            self.waiting=[]
            if self.factory.first: self.factory.first.other=self; self.other=self.factory.first; [self.later(d) for d in self.other.waiting]
            else:
                f=protocol.ClientFactory(); f.protocol=End; f.first=self; f.clientConnectionFailed=lambda *a:self.transport.abortConnection()
                reactor.connectTCP('127.0.0.1',int(sys.argv[3]),f)
        def later(self,d): reactor.callLater(.06,self.transport.write,d)
        def dataReceived(self,d): self.other.later(d) if self.other else self.waiting.append(d)
        def connectionLost(self,reason): self.other and self.other.transport.loseConnection()
    f=protocol.Factory(); f.protocol=End; f.first=None; reactor.listenTCP(int(sys.argv[2]),f,interface='127.0.0.1'); reactor.run(); sys.exit()
if len(sys.argv)<4:
    src,S=sys.argv[1:3]; runs=[]
    for i,case in enumerate(CASES):
        home=S+'/home-reconnect-'+case; os.makedirs(home+'/.config',exist_ok=True)
        with open(home+'/.config/syncbloom.ini','w',encoding='utf-8') as f: f.write('[client_settings]\nforceguiprompt = False\n[general]\nlanguage = en\ncheckforupdatesautomatically = False\n')
        env=dict(os.environ,HOME=home,XDG_CONFIG_HOME=home+'/.config',QT_QPA_PLATFORM='offscreen',LANG='C.UTF-8',PYTHONDONTWRITEBYTECODE='1')
        with open(S+'/reconnect-'+case+'.out','w') as out: runs.append(subprocess.Popen([sys.executable,T+'/reconnect.py',src,S,str(19001+i),case],cwd=home,env=env,stdout=out,stderr=out))
    bad=0
    for case,r in zip(CASES,runs):
        code=r.wait(timeout=90)
        with open(S+'/reconnect-'+case+'.log',encoding='utf-8') as f: log=f.read()
        with open(S+'/reconnect-'+case+'.out',encoding='utf-8') as f: out=f.read()
        for l in log.splitlines():
            if l[7:].startswith(('ok  ','FAIL')): print(l[7:])
        if code or 'RESULT all right' not in log or 'Traceback' in out or 'Unhandled' in out: bad=1; print('FAIL connection back,',case+': see reconnect-'+case+'.log and .out, exit',code)
    sys.exit(bad)

src,S,port,case=sys.argv[1:5]; far=str(int(port)+20); V=S+'/media'; out=S+'/reconnect-'+case; sys.path.insert(0,src)
sys.argv=['syncplay','-a','127.0.0.1:'+far,'-n','robin','-r','room','--player-path','/usr/bin/mpv','--no-store',V+'/clip.mkv','--','--vo=null','--ao=null']
from syncplay import ui; from syncplay.ui.ConfigurationGetter import ConfigurationGetter
cfg=ConfigurationGetter().getConfiguration(); cfg['mediaSearchDirectories']=[V]
from syncplay.client import SyncplayClient
gui=ui.getUi(graphical=True,passedBar=cfg.get('menuBar')); c=SyncplayClient(cfg['playerClass'],gui,cfg); gui.addClient(c)
from twisted.internet import reactor,task
t0=time.time(); lg=open(out+'.log','w',buffering=1); bad=[]; lowest=[]; ahead=[]; fr=None; friends=0
def L(*a): print('%6.2f'%(time.time()-t0),*a,file=lg)
def ok(what,right):
    L('ok  ' if right else 'FAIL','connection back, '+case+':',what)
    if not right: bad.append(what)
def server():
    return subprocess.Popen([sys.executable,T+'/reconnect.py','far',far,port]),subprocess.Popen([sys.executable,os.path.dirname(src)+'/stock/syncplayServer.py','--port',port,'--ipv4-only'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def stop(): [(p.kill(),p.wait()) for p in srv]
def friend(at=0,how='paused'):
    global fr,friends
    friends+=1; fr=subprocess.Popen([sys.executable,T+'/friend.py',port,'room',out+'.friend%d'%friends,'friend',str(at),how],stdin=subprocess.PIPE,text=True)
def F(x): fr.stdin.write(x+'\n'); fr.stdin.flush()
def place(): return c._playerPosition if c._player else c.getGlobalPosition() if online() else before  # Without a player: the place of the room
def state(): return round(place(),1),round(c.getGlobalPosition(),1),c.getPlayerPaused(),c.getGlobalPaused(),(c.userlist.currentUser.file or {}).get('name')
def online(): return bool(c._protocol and c._protocol.logged)
withFriend='friend' in case; paused='paused' in case; closed='closed' in case; off=6 if closed else 3  # A closed player does not go on during the break
cut=case.startswith('cut'); video='clip.mkv'
srv=server(); time.sleep(2)
if withFriend: friend()
def other():
    global video
    video='clip2.mkv'; c.openNewVideo(V+'/'+video)
def jump(): c._player.setPosition(60) if not withFriend else F('seek 60')
def play(): c._player.setPaused(False) if not withFriend else F('play')
def pause(): c._player.setPaused(True) if not withFriend else F('pause')
def playStill():  # Alone, the first time only says that you are ready
    if c.getPlayerPaused(): play()
def close():
    for l in subprocess.run(['ps','-o','pid=,stat=,comm=','--ppid',str(os.getpid())],capture_output=True,text=True).stdout.splitlines():
        if l.split()[2]=='mpv' and l.split()[1][0]!='Z': os.kill(int(l.split()[0]),signal.SIGTERM)
def drop():
    global srv,before,since
    L('before',state()); before=place(); since=time.time(); ok('watching past 0:40',before>55 and c.getPlayerPaused()==paused and c.getGlobalPaused()==paused)
    watch.start(.1)
    if cut: c._protocol.transport.abortConnection(); return
    stop(); reactor.callLater(2.5,back)
def expected(): return before if paused else before+time.time()-since
def back():
    global srv
    srv=server()
    if case=='friend-first': reactor.callLater(.4,friendBack)
def friendBack():
    try: socket.create_connection(('127.0.0.1',int(port)),.5).close()
    except OSError: reactor.callLater(.1,friendBack); return  # The server is still starting
    friend(expected(),'paused' if paused else 'playing')
seen=[True]
def look():
    lowest.append(place()); ahead.append(c._player and not online() and c.getPlayerPosition()-place() or 0)
    if not online(): seen[0]=False
    elif not seen[0]:
        seen[0]=True; L('online again',state())
        if case in('friend-later','friend-paused','friend-player-closed'): reactor.callLater(.9,friendBack)
    if len(lowest)%5==0: L(state(),'online' if online() else 'offline')
watch=task.LoopingCall(look)
def after():
    watch.stop(); L('after',state(),'lowest',round(min(lowest),1),'expected',round(expected(),1))
    ok('the connection is back',online()); ok('never went back',min(lowest)>before-3); ok('did not count the break twice',max(ahead)<1); ok('still at the right place',abs(place()-expected())<off and abs(c.getGlobalPosition()-expected())<off)
    ok('still '+('paused' if paused else 'playing'),c.getPlayerPaused()==paused and c.getGlobalPaused()==paused); ok('still the same video',(c.userlist.currentUser.file or {}).get('name')==video)
    if withFriend:
        log=''.join(open(out+'.friend%d'%n,encoding='utf-8').read() for n in range(1,friends+1)); moved=[float(l.split('position ')[1].split()[0]) for l in log.split('CMD seek 60')[1].splitlines() if 'ROOM CHANGED' in l]
        L('friend moved to',moved); ok('the friend was not sent back',all(p>before-3 for p in moved))
        if not closed: F('seek 0')
def last():
    L('end',state())
    if withFriend and not closed: ok('a real jump to 0:00 by the friend still works',place()<8 and c.getGlobalPosition()<8)
    L('RESULT','FAIL' if bad else 'all right'); gui.close()
steps=[(5,jump),(6,play),(7,playStill),(7.7,playStill)]+([(8,pause)] if paused else [])+([(8,close)] if closed else [])+[(10,drop),(21,after),(24,last)]
if case=='other-video': steps.append((3.5,other)); steps=[(w+(2 if w>=5 else 0),s) for w,s in steps]
def run(step):
    try: step()
    except Exception:
        import traceback; bad.append('error'); L('FAIL',step.__name__,traceback.format_exc())
for when,step in steps: reactor.callLater(when,run,step)
reactor.callLater(40,lambda:(stop(),fr and fr.kill(),os._exit(3))); c.start(cfg['host'],cfg['port']); hasattr(gui,'destroyWindows') and gui.destroyWindows()
stop(); fr and fr.kill()
