# Does Stremio hear what was watched? With a pretend StremBloom and a pretend player, no window.  watched.py <source> <empty folder>
import json,os,subprocess,sys,time
src,home=sys.argv[1:3]; sys.path.insert(0,src)
os.environ.update(HOME=home,XDG_DATA_HOME=home+'/data',XDG_RUNTIME_DIR=home+'/run',LOCALAPPDATA=home+'/data',QT_QPA_PLATFORM='offscreen',USERNAME=os.environ.get('USERNAME','')+'-test')
os.makedirs(home+'/run/app/io.github.robinmiljoen.StremGlow',mode=0o700,exist_ok=True); os.chmod(home+'/run',0o700)
from types import SimpleNamespace as N
from PySide6 import QtCore,QtNetwork; app=QtCore.QCoreApplication([])
from syncplay import constants,watched; from syncplay.client import SyncplayClient
bad=[]
def ok(what,right,note=''):
    print('ok  ' if right else 'FAIL','watched:',what,'' if right else note)
    if not right: bad.append(what)
clock=[1000.0]; now=[1.9e9]
watched.time=N(monotonic=lambda:clock[0],time=lambda:now[0])
A='http://%s/0123456789abcdef0123456789abcdef01234567/'%constants.STREMIO_LOCAL_SERVER
def link(n,video='tt1:1:2'): return A+'%d?stremio=series%%2Ftt1%%2F%s&tr=x'%(n,video.replace(':','%253A'))
said=[]
def client(**config):
    c=N(_config={'noStore':False,'tellStremio':True,**config},_player=None,position=None,userlist=N(currentUser=N(file=None)),ui=N(showMessage=lambda text,**k:said.append(text)))
    c.getStoredPlayerPosition=lambda:c.position
    c._isStremioVideo=lambda x:SyncplayClient._isStremioVideo(c,x); c.isLink=lambda x:x.startswith('http'); c.isStremioLink=lambda x:SyncplayClient.isStremioLink(c,x)
    return c
class StremBloom:
    def __init__(self): self.got=[]; self.answer=b'ok\n'; self.server=QtNetwork.QLocalServer(); self.server.newConnection.connect(self.new)
    def open(self): QtNetwork.QLocalServer.removeServer(watched.getPlace()); assert self.server.listen(watched.getPlace()),self.server.errorString()
    def new(self):
        c=self.server.nextPendingConnection(); self.c=c; c.readyRead.connect(lambda:self.read(c)); self.read(c)
    def read(self,c):
        if c.canReadLine(): self.got.append(json.loads(bytes(c.readLine()))); c.write(self.answer) if self.answer else None; c.flush()
def settle(ms=60):
    end=time.time()+ms/1000
    while time.time()<end: app.processEvents(QtCore.QEventLoop.AllEvents,10)
def start(c,path,duration=1440): c._player=c._player or object(); c.userlist.currentUser.file={'path':path,'duration':duration}
def play(w,c,a,b,step=1):
    p=a
    while p<=b: c.position=p; clock[0]+=1; w._look(); p+=step; app.processEvents()
    settle()
def new(**config): c=client(**config); w=watched.Watched(c); w._timer.stop(); return c,w
FILE=os.path.join(home,'data','SyncBloom' if watched.isWindows() else 'syncbloom','watched.json')
def saved(): return json.load(open(FILE)) if os.path.isfile(FILE) else None

ok('the episode comes out of the link',watched.getVideo(link(0))==['series','tt1','tt1:1:2'])
wrong=[A+'0',A+'0?stremio=',A+'0?stremio=a%2Fb',A+'0?stremio=a%2Fb%2Fc%2Fd',A+'0?stremio=a%2Fb%2Fc&stremio=a%2Fb%2Fc',A+'0?stremio=a%2Fb%2F%253Cscript%253E',A+'0?stremio=a%2Fb%2F'+'x'*201,A+'0?stremio=%2F%2F']
ok('nothing else does',[x for x in wrong if watched.getVideo(x)]==[])
from syncplay import utils
ok('it is the same video as the link without it',utils.sameFilename(link(0),A+'0?tr=y') and not utils.sameFilename(link(0),link(1)))

# No StremBloom on this PC
c,w=new(); start(c,link(0)); play(w,c,0,1430)
ok('without StremBloom nothing is written down',saved() is None and not said)
w.close()

s=StremBloom(); s.open(); c,w=new(); start(c,link(0)); play(w,c,0,4); c.position=900; w._look(); [w._look() for _ in range(20)]; settle()
ok('opening, jumping and a pause are not playing',s.got==[],str(s.got)); c.position=4; w._look(); play(w,c,5,50)
ok('the start is told after 5 seconds of playing, once',[(r['time'],r['played'],r['finished']) for r in s.got]==[(5000,5000,False)],str(s.got)); play(w,c,51,400)
ok('then the place is told every 3 minutes',[(r['time'],r['played'],r['finished']) for r in s.got[1:]]==[(185000,180000,False),(365000,180000,False)],str(s.got))
ok('with the episode',(s.got[0]['type'],s.got[0]['meta'],s.got[0]['video'],s.got[0]['link'],s.got[0]['duration'])==('series','tt1','tt1:1:2',link(0),1440000))
c.position=1350; w._look(); play(w,c,1351,1355)
ok('finished after playing for 5 minutes and reaching 90%',s.got[-1]['finished'] and saved()==[] and len(said)==1,str(s.got[-1])); n=len(s.got)
play(w,c,1356,1439); ok('once, and nothing after it',len(s.got)==n)
start(c,link(1,'tt1:1:3')); play(w,c,1439,1440); play(w,c,0,100); c.userlist.currentUser.file=None; c._player=None; w._look(); settle()
ok('the next episode starts from nothing, and closing the player tells the place',s.got[-1]['video']=='tt1:1:3' and 99000<=s.got[-1]['time']<=100000 and not s.got[-1]['finished'],str(s.got[-1])); n=len(s.got)
start(c,link(2)); play(w,c,0,30); c.position=1300; w._look(); play(w,c,1301,1360)
ok('skipping to the end is not finished',not any(r['finished'] for r in s.got[n:]),str(s.got[n:]))
start(c,link(3)); play(w,c,0,700); c.userlist.currentUser.file['duration']=700; play(w,c,701,703); n=[r for r in s.got if r['finished'] and '/3?' in r['link']]
ok('a video that breaks off halfway is not finished',n==[])
n=len(s.got); start(c,link(20)); s.answer=b'later\n'; play(w,c,0,64); ok('Stremio is busy at the start: not told again within a minute',len(s.got)==n+2,str(s.got[n:]))
play(w,c,65,66); ok('but after a minute it is',len(s.got)==n+3 and s.got[-1]['time']==65000,str(s.got[n:])); s.answer=b'ok\n'; play(w,c,67,125); play(w,c,126,300)
ok('until Stremio knows it, then every 3 minutes again',[r['time'] for r in s.got[n+3:]]==[125000],str(s.got[n:]))
n=len(s.got); start(c,link(21)); w._look(); settle(); s.answer=None; play(w,c,0,90); ok('StremBloom is frozen: no second report while the first one waits',len(s.got)==n+2,str(s.got[n:])); s.answer=b'ok\n'
for x in list(w._asked.values()): x.errorOccurred.emit(QtNetwork.QLocalSocket.LocalSocketError.SocketTimeoutError)
play(w,c,91,92); ok('and when it is given up, it is told again',len(s.got)==n+3,str(s.got[n:])); play(w,c,93,94)
n=len(s.got); start(c,link(3)); play(w,c,0,6); ok('a next episode is told at its own start',[r['time'] for r in s.got[n:]]==[94000,5000],str(s.got[n:]))
n=len(s.got); start(c,A+'4?tr=x'); play(w,c,0,1430); start(c,'https://a.example/?stremio=series%2Ftt1%2Ftt1'); play(w,c,0,1430); start(c,'/home/x/film.mkv'); play(w,c,0,1430)
ok('other videos are not told, apart from the place of the last one',all('/3?' in r['link'] for r in s.got[n:]),str(s.got[n:]))
c._config['tellStremio']=False; n=len(s.got); start(c,link(5)); play(w,c,0,1430); ok('switched off: nothing',len(s.got)==n); c._config['tellStremio']=True

# StremBloom is closed when the episode ends, and SyncBloom too
s.server.close(); s.got.clear(); start(c,link(6)); play(w,c,0,1430)
ok('StremBloom closed: it is kept',len(saved())==1 and saved()[0]['finished']); w.close()
s.open(); s.answer=b'later\n'; c,w=new(); w._look(); settle(); first=s.got[:]
ok('the next start tells it again, with the same number',len(first)==1 and first[0]['id']==saved()[0]['id'] and 'since' not in first[0])
for _ in range(50): clock[0]+=1; w._look(); settle(2)
ok('"later" waits a minute',len(s.got)==1); s.answer=b'ok\n'; clock[0]+=20; w._look(); settle(); ok('and then it works',len(s.got)==2 and saved()==[],str(saved()))
s.answer=b'no\n'; n=len(said); start(c,link(7)); play(w,c,0,1430); ok('a video that Stremio does not know is dropped, without a message',saved()==[] and len(said)==n)
s.answer=None; start(c,link(8)); play(w,c,0,1430); ok('no answer: it stays',len(saved())==1); now[0]+=8*24*3600; w._asked.clear(); w._look(); ok('for a week',saved()==[])
s.answer=b'ok\n'; start(c,link(9)); play(w,c,0,170); s.server.close()
LISTEN='''import sys
from PySide6 import QtCore,QtNetwork
app=QtCore.QCoreApplication([]); s=QtNetwork.QLocalServer(); QtNetwork.QLocalServer.removeServer(sys.argv[1]); assert s.listen(sys.argv[1])
def new():
    c=s.nextPendingConnection(); s.c=c; c.readyRead.connect(lambda:read(c)); read(c)
def read(c):
    if c.canReadLine(): print(bytes(c.readLine()).decode(),flush=True); app.quit()
s.newConnection.connect(new); QtCore.QTimer.singleShot(8000,app.quit); print('ready',flush=True); app.exec()'''
other=subprocess.Popen([sys.executable,'-c',LISTEN,watched.getPlace()],stdout=subprocess.PIPE,text=True); other.stdout.readline()  # A program of its own, like the real StremBloom. It never answers
began=time.time(); w.close(); took=time.time()-began; last=json.loads(other.communicate(timeout=15)[0].strip() or 'null')
ok('closing SyncBloom tells the place',bool(last) and last['time']==170000,str(last)); ok('and does not wait long',took<2,str(took))
s.open()
open(FILE,'w').write('{broken'); err=sys.stderr; sys.stderr=open(os.devnull,'w'); c,w=new(); sys.stderr=err; ok('a broken file does not stop SyncBloom, and is kept',w._waiting.getAll()==[] and os.path.isfile(FILE+'.broken'))
for x in (FILE,):
    if os.path.isfile(x): os.remove(x)
c,w=new(noStore=True); start(c,link(9)); play(w,c,0,1430); ok('--no-store writes nothing',saved() is None and s.got[-1]['finished'])
print('RESULT','FAIL' if bad else 'all right'); sys.exit(bool(bad))
