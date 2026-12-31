# Joining a room late, when a friend already watches something. With a real mpv, no file of our own.
import sys,os,time,subprocess,signal
src,player,port,out,V=sys.argv[1:6]; how=sys.argv[6]; sys.path.insert(0,src)
sys.argv=['syncplay','-a','127.0.0.1:'+port,'-n','robin','-r','room','--player-path',player,'--no-store','--','--vo=null','--ao=null']
from syncplay import constants
constants.STREMIO_LOCAL_SERVER='127.0.0.1:21472' if how=='stremio-closed' else '127.0.0.1:21470'
from syncplay import ui; from syncplay.ui.ConfigurationGetter import ConfigurationGetter
from PySide6 import QtCore,QtWidgets; from syncplay.ui import GuiConfiguration as G; run_=G.GuiConfiguration.run
def go(): w=[x for x in QtWidgets.QApplication.topLevelWidgets() if isinstance(x,G.StartWindow)][0]; w.join()
def run(self): QtCore.QTimer.singleShot(300,go); return run_(self)
G.GuiConfiguration.run=run
cfg=ConfigurationGetter().getConfiguration(); cfg['mediaSearchDirectories']=[V]; cfg['trustedDomains']=['youtube.com']
from syncplay.client import SyncplayClient
gui=ui.getUi(graphical=True,passedBar=cfg.get('menuBar')); c=SyncplayClient(cfg['playerClass'],gui,cfg); gui.addClient(c)
from twisted.internet import reactor
t0=time.time(); lg=open(out+'.log','w',buffering=1); bad=[]
def L(*a): print('%6.2f'%(time.time()-t0),*a,file=lg)
def ok(what,right):
    L('ok  ' if right else 'FAIL',what)
    if not right: bad.append(what)
fr=subprocess.Popen([sys.executable,os.path.dirname(os.path.abspath(__file__))+'/friend.py',port,'room',out+'.friend'],stdin=subprocess.PIPE,text=True)
def F(x): fr.stdin.write(x+'\n'); fr.stdin.flush()
def kids():
    if os.name=='nt': return [int(l.split('","')[1]) for l in subprocess.run(['tasklist','/FI','IMAGENAME eq mpv.exe','/FO','CSV','/NH'],capture_output=True,text=True).stdout.splitlines() if l.startswith('"')]
    return [int(l.split()[0]) for l in subprocess.run(['ps','-o','pid=,stat=,comm=','--ppid',str(os.getpid())],capture_output=True,text=True).stdout.splitlines() if l.split()[2]=='mpv' and l.split()[1][0]!='Z']
def name(): return ((c.userlist.currentUser.file or {}).get('path') or '')
def people(): return [tuple(gui.peopleList.item(i).data(256+k) for k in range(3)) for i in range(gui.peopleList.count())]

S='http://127.0.0.1:21470/0123456789abcdef0123456789abcdef01234567/'; O='http://localhost:21470/0123456789abcdef0123456789abcdef01234567/0'
DEAD='http://127.0.0.1:21471/0123456789abcdef0123456789abcdef01234567/0'
if how=='stremio-closed': S=S.replace('21470','21472')
link=O if how in ('file-unknown','file-cut','list-unknown','paste') else S+'0'
if how!='file-unknown': link+='?'+'&'.join('tr=tracker%%3Audp%%3A%%2F%%2Ftracker%d.example.org%%3A1337%%2Fannounce'%i for i in range(25));  # As long as a real one
time.sleep(1.5)
if 'list' in how: F('list '+link)
if how!='dead': F('file '+link+' 180'); F('seek 40'); F('play'); time.sleep(3)
def act():
    if how=='paste': ok(how+': the friend is in the list with what they watch',people()[0][2]=='localhost'); gui.playLink(link)
    if how=='dead': gui.playLink(DEAD)
web=[]
from syncplay import utils
def same(): return utils.sameFilename(name(),link)
def openStremio():
    if how=='stremio-closed': ok(how+': says so, and waits',gui.chatBox.toPlainText().count('Stremio is not open')==1 and not name()); web.append(subprocess.Popen([sys.executable,os.path.dirname(os.path.abspath(__file__))+'/web.py'],env=dict(os.environ,S=os.path.dirname(V),WEBPORT='21472')))
reactor.callLater(6.5,openStremio)
def look():
    p,g=c.getPlayerPosition(),c.getGlobalPosition(); L(how,name(),people(),gui.linkLabel.text(),round(p,1),round(g,1),c.getPlayerPaused(),len(kids())); gui.grab().save(out+'.png')
    if how=='file-cut': ok(how+': a cut link of another site is not opened, and says why',not name() and not gui.linkFrame.isVisible() and 'too long to come along' in gui.chatBox.toPlainText())
    elif 'unknown' in how: ok(how+': asks first, and shows what the friend watches',gui.linkFrame.isVisible() and 'localhost' in gui.linkLabel.text() and not name() and people()[0][2]=='localhost'); gui.linkOpenButton.click()
    elif how=='dead': ok(how+': a link that does not work closes nothing',len(kids())==1 and c._running and gui.isVisible())
    else:
        if how in ('file','list'): t=c._player._listener.mpvpipe.command; ok(how+': mpv has a normal title',t('expand-text',t('get_property','title'))=='Stremio video')
        ok(how+': the video of the friend is open, at their place',same() and p>45 and abs(p-g)<1 and not c.getPlayerPaused() and not gui.linkFrame.isVisible() and not people()[0][2])
def last():
    p,g=c.getPlayerPosition(),c.getGlobalPosition(); L(name(),round(p,1),round(g,1))
    if 'unknown' in how: ok(how+': and opens at their place after Play',same() and p>50 and abs(p-g)<1)
    if how!='dead': ok(how+': the friend was not pulled back',g>50)
    L('RESULT','FAIL' if bad else 'all right'); gui.close()
reactor.callLater(6,act); reactor.callLater(11,look); reactor.callLater(16,last); reactor.callLater(26,lambda:os._exit(3)); c.start(cfg['host'],cfg['port']); hasattr(gui,'destroyWindows') and gui.destroyWindows(); fr.kill(); [w.kill() for w in web]
