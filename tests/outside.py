# Links from other apps, syncbloom://play?link=... With real second SyncBlooms that were started by such a link, and a real mpv.
# outside.py <source> <mpv> <port> <out> <media>   Start it with a HOME of its own, test.sh does that.
import json,os,random,subprocess,sys,time,urllib.parse
src,player,port,out,V=sys.argv[1:6]; sys.path.insert(0,src)
from syncplay import constants,utils
constants.STREMIO_LOCAL_SERVER='127.0.0.1:21470'
lg=open(out+'.log','w',buffering=1); t0=time.time(); bad=[]
def L(*a): print('%6.2f'%(time.time()-t0),*a,file=lg)
def ok(what,right):
    L('ok  ' if right else 'FAIL','other app:',what)
    if not right: bad.append(what)
S='http://127.0.0.1:21470/0123456789abcdef0123456789abcdef01234567/'; O='http://localhost:21470/0123456789abcdef0123456789abcdef01234567/'
LONG='?stremio=series%2Ftt1%2Ftt1%253A1%253A2&'+'&'.join('tr=tracker%%3Audp%%3A%%2F%%2Ftracker%d.example.org%%3A1337%%2Fannounce'%i for i in range(25))  # As long as a real one, and with the episode in it: that must not change where a video starts
def address(link): return 'syncbloom://play?'+urllib.parse.urlencode({'link':link})
# A website decides what is in the address, and maybe even adds arguments
a=['x','syncbloom://play?link=http%3A%2F%2Fa.example%2F1','--player-path','/tmp/evil','--host=evil']
ok('extra arguments next to a link are thrown away',utils.takeLinkAddress(a)=='syncbloom://play?link=http%3A%2F%2Fa.example%2F1' and a==['x'])
a=['x','--no-store','film.mkv']; ok('a normal start stays the same',utils.takeLinkAddress(a) is None and a==['x','--no-store','film.mkv'])
sys.argv=['syncplay',address(S+'0'+LONG)]  # This SyncBloom is started by a link itself
from syncplay import ui; from syncplay.ui.ConfigurationGetter import ConfigurationGetter
from PySide6 import QtCore,QtNetwork,QtWidgets; from syncplay.ui import GuiConfiguration as G; run_=G.GuiConfiguration.run
def go():
    w=[x for x in QtWidgets.QApplication.topLevelWidgets() if isinstance(x,G.StartWindow)][0]
    ok('started by a link: the start window comes first',w.isVisible()); w.nameInput.setText('robin'); w.roomInput.setEditText('room'); w.showServer(); w.hostInput.setEditText('127.0.0.1:'+port); w.join()
def run(self): QtCore.QTimer.singleShot(500,go); return run_(self)
G.GuiConfiguration.run=run
cfg=ConfigurationGetter().getConfiguration(); cfg.update(mediaSearchDirectories=[V],playerPath=player,playerArgs=['--vo=null','--ao=null'],trustedDomains=['youtube.com','youtu.be'])
from syncplay import openlink,watched
class StremBloom:  # A pretend one: it says yes once to a link that its user clicked, like the real one
    def __init__(self): self.clicked=[]; self.asked=[]; self.answers=True; self.open=[]; self.server=QtNetwork.QLocalServer(); self.server.newConnection.connect(self.new)
    def new(self): c=self.server.nextPendingConnection(); self.open.append(c); c.readyRead.connect(lambda:self.read(c)); self.read(c)
    def read(self,c):
        if not c.canReadLine(): return
        link=json.loads(bytes(c.readLine()))['opened']; self.asked.append(link); mine=link in self.clicked
        if mine: self.clicked.remove(link)
        if self.answers: c.write(b'yes\n' if mine else b'no\n'); c.flush()
from syncplay.ui import gui as window
PLACE=out+'.sb'; watched.getPlace=window.getPlace=lambda:PLACE  # Never the real one
good=[S+'0'+LONG,'https://a.example/x y'.replace(' ','%20'),'https://a.example/?a=1&b=2#c']
ok('links come through whole',all(openlink.getLink(address(x))==x for x in good))
wrong=['syncbloom:','syncbloom://','syncbloom://play','syncbloom://play?link=','syncbloom://other?link=http%3A%2F%2Fa.example','syncbloom://play?link=http%3A%2F%2Fa.example&link=http%3A%2F%2Fb.example','syncbloom://[','syncbloom://play?link=%ff']+[address(x) for x in ('file:///etc/passwd','javascript:alert(1)','--script=/tmp/x.lua','http://a.example/ --x','http://a.example/\nquit','edl://x','http://a.example/'+'x'*9000)]
ok('wrong ones give nothing',[x for x in wrong if openlink.getLink(x)]==[])
r=random.Random(5); odd=0
for _ in range(500):
    link=openlink.getLink('syncbloom://play?link='+''.join(r.choice('%0aF2:/?&=#[]@ht p\\"\'\x00é') for _ in range(r.randint(0,60)))); odd+=bool(link) and not link.startswith('http')
ok('500 odd addresses: no crash',odd==0)
from syncplay.client import SyncplayClient
gui=ui.getUi(graphical=True,passedBar=cfg.get('menuBar')); c=SyncplayClient(cfg['playerClass'],gui,cfg); gui.addClient(c)
from twisted.internet import reactor
def name(): return ((c.userlist.currentUser.file or {}).get('path') or '')
def kids(): return [l for l in subprocess.run(['ps','-o','stat=,comm=','--ppid',str(os.getpid())],capture_output=True,text=True).stdout.splitlines() if l.split()[1]=='mpv' and l[0]!='Z']
started=[]
def second(*arguments): started.append(subprocess.Popen([sys.executable,src+'/syncplayClient.py',*arguments],stdout=open(out+'.second','a'),stderr=subprocess.STDOUT))
def asks(what,before): ok(what,name()==before and gui.linkFrame.isVisible() and not gui.linkAlwaysButton.isVisible() and 'Another app' in gui.linkLabel.text() and 'Stremio' in gui.linkLabel.text())
def a1(): asks('a Stremio link asks first, a website could have sent it',''); gui.grab().save(out+'-asks-stremio.png'); gui.linkOpenButton.click()
def b1(): L(name()); ok('its video plays after joining the room, at 0:00',name()==S+'0'+LONG and c.getPlayerPosition()<1); second(address(S+'1'+LONG))
def a2(): asks('SyncBloom is open: it asks there',S+'0'+LONG); gui.linkOpenButton.click()
def b2(): L(name(),started[-1].poll()); ok('and Play plays it there',name()==S+'1'+LONG and not gui.linkFrame.isVisible()); ok('and the second one stops by itself, one mpv',started[-1].poll()==0 and len(kids())==1); second(address(O+'2'),'--player-path','/tmp/evil')
def b3(): ok('another site asks first',name()==S+'1'+LONG and gui.linkFrame.isVisible() and not gui.linkAlwaysButton.isVisible() and 'Another app' in gui.linkLabel.text() and 'localhost' in gui.linkLabel.text()); gui.grab().save(out+'-asks.png'); gui.linkIgnoreButton.click(); second(address('https://www.youtube.com/watch?v=x'))
def b4(): ok('YouTube asks too, every time',name()==S+'1'+LONG and gui.linkFrame.isVisible() and not gui.linkAlwaysButton.isVisible()); second(address('http://127.0.0.1:21470/settings'))
def b5(): ok('something else on this PC is not a Stremio video',name()==S+'1'+LONG and gui.linkFrame.isVisible() and '127.0.0.1' in gui.linkLabel.text()); gui.linkIgnoreButton.click(); second(address('file:///etc/passwd'))
def b6(): ok('a wrong link is not opened, and it says so',name()==S+'1'+LONG and not gui.linkFrame.isVisible() and 'It was not opened' in gui.chatBox.toPlainText()); second(address(O+'4'))
def b7(): gui.linkOpenButton.click()
def b8(): L(name()); ok('Play plays it',name()==O+'4'); second(address('https://films.example/1'))
def b9():
    base=S+'0'
    ok('a friend can not do that either',not any(c.isURITrusted(x) for x in (base+'/../../removeAll',base+'/%2e%2e/%2e%2e/removeAll')) and c.isURITrusted(base))
    ok('Always allow is there for a normal site',gui.linkFrame.isVisible() and gui.linkAlwaysButton.isVisible()); gui.addTrustedDomain('films.example'); gui.linkIgnoreButton.click()
    ok('after that, links of that site need no question',c.mayPlayFromOutside('https://films.example/2') and not c.mayPlayFromOutside('https://x.films.example/2'))
    for site in ('www.youtube.com','m.youtube.com','youtu.be','localhost','127.0.0.1','a.localhost','10.1','2130706433','0x7f.1','127.0.0x1'):
        gui.addTrustedDomain(site); ok(site+' keeps asking',not c.mayPlayFromOutside('http://'+site+'/x'))
    ok('no way around the question with a changed Stremio link',not any(c.mayPlayFromOutside(x) for x in (base,base+LONG,base+'/../../removeAll',base+'/%2e%2e/%2E%2e/removeAll',base+'/..%2f..%2fremoveAll',base+'/x',base+'/..\\..\\x',base+'%2f..',S.replace('127.0.0.1','a@127.0.0.1')+'0',S.replace(':21470',':80')+'0')))
    global junk; junk=[]
    for text in (b'\n',b'[]\n',b'{"link":1,"token":""}\n',b'\xff\xfe\n',b'x'*400000,b'no end'):
        s=QtNetwork.QLocalSocket(); s.connectToServer(openlink.receiver._place); s.waitForConnected(500); s.write(text); s.flush(); junk.append(s)
def b10(): ok('rubbish changes nothing',name()==O+'4'); second(address(S+'5')); second(address(S+'5'))
def a11(): asks('the same link twice at once: one question',O+'4'); gui.linkOpenButton.click()
def b11(): ok('the same link twice at once: one video, one mpv',name()==S+'5' and len(kids())==1 and [p.poll() for p in started]==[0]*len(started))
def c1():
    global sb; sb=StremBloom(); assert sb.server.listen(PLACE),sb.server.errorString(); sb.clicked=[S+'6'+LONG]; second(address(S+'6'+LONG))
def c2(): L(name(),sb.asked); ok('a video that was clicked in StremBloom plays without a question',name()==S+'6'+LONG and not gui.linkFrame.isVisible() and sb.asked==[S+'6'+LONG]); second(address(S+'7'))
def c3(): asks('one that StremBloom did not open still asks',S+'6'+LONG); gui.linkIgnoreButton.click(); sb.clicked=[S+'8']; second(address(S+'8?x=1'))
def c4(): asks('and so does one that only looks like it',S+'6'+LONG); gui.linkIgnoreButton.click(); sb.clicked=[O+'8']; n=len(sb.asked); second(address(O+'8')); sb.n=n
def c5(): ok('another site asks, and StremBloom is not even asked',gui.linkFrame.isVisible() and name()==S+'6'+LONG and len(sb.asked)==sb.n); gui.linkIgnoreButton.click(); sb.answers=False; sb.clicked=[S+'9']; second(address(S+'9'))
def c6(): asks('StremBloom hangs: it asks',S+'6'+LONG); gui.linkIgnoreButton.click(); sb.server.close()
def deaf():
    place=openlink.receiver._place+'-deaf'; server=QtNetwork.QLocalServer(); server.listen(place); openlink.ANSWER_TIME=300
    try: openlink.sendToOpenSyncBloom(place,S+'0',''); ok('a SyncBloom that hangs is noticed',False)
    except openlink.NoAnswer: ok('a SyncBloom that hangs is noticed',True)
    server.close(); open(place,'w').close(); left=openlink.LinkReceiver(place); ok('what a crashed one left behind is no problem',left.listen()); left.close()
def two():
    place=openlink.receiver._place+'-two'; openlink.TAKE_OVER_TIME=100; a,b=openlink.LinkReceiver(place),openlink.LinkReceiver(place)
    ok('a second SyncBloom leaves the links to the first',a.listen() and not b.listen()); a.close(); QtCore.QTimer.singleShot(400,lambda:(ok('and takes over when that one closes',b._server.isListening()),b.close()))
    w=openlink.LinkReceiver(place+'x'); w.receive('http://a.example/1'); w.receive(''); got=[]; w.setHandler(got.append); ok('a wrong link does not replace a good one that waits',got==['http://a.example/1'])
def end(): L('RESULT','FAIL' if bad else 'all right'); gui.close()
for when,step in ((6,a1),(9,b1),(14,a2),(17,b2),(20,b3),(23,b4),(26,b5),(29,b6),(32,b7),(35,b8),(39,b9),(41,b10),(45,a11),(48,b11),(49,c1),(52,c2),(55,c3),(58,c4),(61,c5),(65,c6),(66,deaf),(68,two),(69,end)):
    def run1(step=step):
        try: step()
        except BaseException:
            import traceback; bad.append('error'); L('FAIL',step.__name__,traceback.format_exc())
    reactor.callLater(when,run1)
reactor.callLater(77,lambda:os._exit(3)); c.start(cfg['host'],cfg['port']); gui.destroyWindows(); sys.exit(bool(bad))
