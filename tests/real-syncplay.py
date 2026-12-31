# One of two real programs in the same room: the original Syncplay (sam) and SyncBloom (robin). Started by real-syncplay.sh.
import sys,os,time
src,port,name,out,V=sys.argv[1:6]; sys.path.insert(0,src); new=name=='robin'
sys.argv=['syncplay','-a','127.0.0.1:'+port,'-n',name,'-r','room','--player-path','/usr/bin/mpv','--no-store',V+'/clip.mkv','--','--vo=null','--ao=null']
from syncplay import constants
constants.STREMIO_LOCAL_SERVER='127.0.0.1:21470'
from syncplay import ui; from syncplay.ui.ConfigurationGetter import ConfigurationGetter
cfg=ConfigurationGetter().getConfiguration(); cfg['mediaSearchDirectories']=[V]; cfg['trustedDomains']=['youtube.com'] if new else ['127.0.0.1','localhost']
from syncplay.client import SyncplayClient
gui=ui.getUi(graphical=True,passedBar=cfg.get('menuBar')); c=SyncplayClient(cfg['playerClass'],gui,cfg); gui.addClient(c)
from twisted.internet import reactor
START=float(os.environ['START']); lg=open(out,'w',buffering=1)
def T(): return time.time()-START
def st(tag=''): print('%5.1f %-5s %-6s pos %5.1f  %s  %s'%(T(),name,'paused' if c.getPlayerPaused() else 'plays',c.getPlayerPosition(),(c.userlist.currentUser.file or {}).get('path','-')[-34:],tag),file=lg)
def at(t,f):
    def g():
        try: f()
        except Exception:
            import traceback; print('FAIL',traceback.format_exc(),file=lg)
    reactor.callLater(max(0,t-T()),g)
U='http://127.0.0.1:21470/0123456789abcdef0123456789abcdef01234567/'; X='http://localhost:21470/0123456789abcdef0123456789abcdef01234567/0'
def share(link): st('SHARES '+link[:22]); gui.addFileToPlaylist(link); reactor.callLater(.5,lambda:c.playlist.changeToPlaylistIndex(gui.playlist.count()-1,resetPosition=True))
def bar(): st('QUESTION: %s %r'%(gui.linkFrame.isVisible(),gui.linkLabel.text()))
for t in (10,13,15,18,24,27,30,36,39,45): at(t,st)
at(8,lambda:c.changeReadyState(True))
if new:
    at(14,lambda:c.sendChat('hello from SyncBloom')); at(29,lambda:(bar(),gui.grab().save(out+'.png'))); at(33,lambda:gui.linkAlwaysButton.click()); at(38,lambda:c._player.setPaused(True)); at(44,bar); at(46,lambda:gui.playLink(U+'1')); at(51,st)
else:
    at(11,lambda:c._player.setPaused(False)); at(14.3,lambda:c.sendChat('hello from Syncplay')); at(16,lambda:c._player.setPosition(80)); at(19,lambda:share(U+'0')); at(25,lambda:c._player.setPaused(False)); at(26.5,lambda:share(X)); at(28.5,lambda:c._player.setPaused(False)); at(41,lambda:share(X+'?ep=2')); at(51,st)
def end():
    if new: print('CHAT\n'+gui.chatBox.toPlainText(),file=lg)
    gui.close()
at(52,end); at(57,lambda:os._exit(3)); c.start(cfg['host'],cfg['port'])
