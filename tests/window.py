# The room window and the start of a new video, with a real mpv and a pretend friend.
import sys,os,time,subprocess,signal
src,player,port,out,V=sys.argv[1:6]; sys.path.insert(0,src)
sys.argv=['syncplay','-a','127.0.0.1:'+port,'-n','robin','-r','room','--player-path',player,'--no-store',V+'/clip.mkv','--','--vo=null','--ao=null']
from syncplay import constants
constants.STREMIO_LOCAL_SERVER='127.0.0.1:21470'
from syncplay import ui; from syncplay.ui.ConfigurationGetter import ConfigurationGetter
cfg=ConfigurationGetter().getConfiguration(); cfg['mediaSearchDirectories']=[V]; cfg['trustedDomains']=['youtube.com']
from syncplay.client import SyncplayClient
from PySide6 import QtWidgets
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
def chat(): return gui.chatBox.toPlainText()
S='http://127.0.0.1:21470/0123456789abcdef0123456789abcdef01234567/'; O='http://localhost:21470/0123456789abcdef0123456789abcdef01234567/0'
def pos(): return round(c.getPlayerPosition(),1),round(c.getGlobalPosition(),1),c.getPlayerPaused(),c.getGlobalPaused()
def snap(n): gui.grab().save(out+n+'.png')
def a1():
    ok('first video is there, friend in the list',name().endswith('clip.mkv') and [p[0] for p in people()]==['friend','robin']); ok('server and file texts stay out of the chat','TLS' in gui.outputbox.toPlainText() and 'updated the playlist' not in chat()); L(people()); F('play'); gui.resize(720,520)
def a2(): L('before',pos()); c.openNewVideo(V+'/clip2.mkv')
def a3(): L(pos(),name()); p=pos(); ok('a new file starts at 0:00, paused, for everyone',name().endswith('clip2.mkv') and p[0]<1 and p[1]<1 and p[2] and p[3]); ok('friend with another video has a second line',people()[0][2]=='clip.mkv'); F('play')
def a4(): F('seek 70')
def a5(): L('before',pos()); c.openNewVideo(V+'/clip.mkv')
def a6(): L(pos(),name()); p=pos(); ok('a file a friend already watches joins at their place',name().endswith('clip.mkv') and p[0]>70 and abs(p[0]-p[1])<1 and not p[3])
def a7():
    n=chat(); ok('wrong text is refused',gui.playLink('hello')is False and gui.playLink('javascript:alert(1)') is False and gui.playLink('http://[abc') is False and gui.playLink('file:///etc/passwd') is False); ok('and says so','not a link' in chat()[len(n):])
    gui.linkInput.setText('  '+O+' '); gui.linkInput.returnPressed.emit(); ok('the field is empty again',gui.linkInput.text()=='')
def a8(): L(pos(),name()); p=pos(); ok('own typed link of an unknown site plays without asking, at 0:00',name()==O and p[0]<1 and p[1]<1 and p[3]); ok('no question about my own link',not gui.linkFrame.isVisible()); [os.kill(k,signal.SIGTERM) for k in kids()]
def a9(): ok('note about the closed video',gui.closedFrame.isVisible()); snap('-closed'); QtWidgets.QApplication.clipboard().setText(S+'1'); gui.pasteLinkButton.click()
def a10(): L(pos(),name()); ok('paste while closed opens the video again, with the new link',name()==S+'1' and len(kids())==1 and not gui.closedFrame.isVisible()); ok('title is short',gui.nowTitle.text()=='Stremio video'); ok('status',gui.nowStatus.text().startswith('Paused at 00:0')); gui.readyPushButton.click(); F('list a http://evil.example/x.mkv'); gui.showChat('<b>Sam</b>','<img src=x> & "hi"\nline 2')
def a11():
    ok('ready shows in the list',people()[1][:2]==('robin','Ready') and gui.readyPushButton.text()=="I'm not ready"); ok('names and messages from others are plain text','<b>Sam</b>' in chat() and '<img src=x> & "hi"' in chat())
    n=chat().count('Sam opened x'); c.ui.showEvent('Sam opened x'); c.ui.showEvent('Sam opened x'); ok('the same event is shown once',chat().count('Sam opened x')==n+1)
    ok('link of a friend asks first',gui.linkFrame.isVisible() and 'evil.example' in gui.linkLabel.text() and name()==S+'1'); snap('-asks'); gui.linkIgnoreButton.click(); ok('No takes it away',not gui.linkFrame.isVisible())
    gui.look.showLog(); gui.look.showRooms(); gui.look.logWindow.grab().save(out+'-log.png'); gui.look.roomsWindow.grab().save(out+'-rooms.png'); gui.look.logWindow.close(); gui.look.roomsWindow.close(); ok('extra windows close, the app stays',c._running and gui.isVisible())
    L('MENU',[a.text() for a in gui.menuButton.menu().actions()]); L('CHAT',repr(chat())); snap('-room')
def a12(): c.openNewVideo(S+'2')
def a13(): L(pos(),name()); ok('another link, at 0:00',name()==S+'2' and pos()[0]<1 and pos()[3]); F('play')
def a14(): L(pos()); p=pos(); ok('play soon after opening a link: we both go on',p[0]>1.5 and p[1]>1.5 and not p[3]); F('seek 50')
def a15(): L(pos()); p=pos(); ok('a jump soon after opening a link: nobody is pulled back',p[0]>51 and p[1]>51 and not p[3])
def end(): L('RESULT','FAIL' if bad else 'all right'); gui.close()
for when,step in ((4,a1),(7,a2),(10,a3),(12,a4),(14,a5),(18,a6),(19,a7),(24,a8),(26,a9),(31,a10),(33,a11),(34,a12),(37,a13),(40,a14),(43,a15),(44,end)): 
    def run(step=step):
        try: step()
        except BaseException as e:
            import traceback; bad.append('error'); L('FAIL',step.__name__,traceback.format_exc()); 
    reactor.callLater(when,run)
reactor.callLater(54,lambda:os._exit(3)); c.start(cfg['host'],cfg['port']); hasattr(gui,'destroyWindows') and gui.destroyWindows(); fr.kill()
