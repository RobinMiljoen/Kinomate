# Which messages does the player show, next to what the friend really did?
import sys,os,time,subprocess,traceback
src,player,port,out,V=sys.argv[1:6]; sys.path.insert(0,src)
sys.argv=['syncplay','-a','127.0.0.1:'+port,'-n','robin','-r','room','--player-path',player,'--no-store',V+'/clip.mkv','--']+(['--vo=null','--ao=null'] if 'mpv' in player else ['--vout=dummy','--aout=dummy'])
from syncplay import constants
from syncplay import ui; from syncplay.ui.ConfigurationGetter import ConfigurationGetter
constants.STREMIO_LOCAL_SERVER='127.0.0.1:21470'
cfg=ConfigurationGetter().getConfiguration(); cfg['mediaSearchDirectories']=[V]; cfg['trustedDomains']=['youtube.com','127.0.0.1'] if 'stock' in src else ['youtube.com']
from syncplay.client import SyncplayClient
from syncplay.players.mpv import MpvPlayer; from syncplay.players.vlc import VlcPlayer
gui=ui.getUi(graphical=True,passedBar=cfg.get('menuBar')); c=SyncplayClient(cfg['playerClass'],gui,cfg); gui.addClient(c)
from twisted.internet import reactor
t0=time.time(); lg=open(out+'.log','w',buffering=1)
def L(*a): print('%6.2f'%(time.time()-t0),*a,file=lg)
for K in (MpvPlayer,VlcPlayer):
    def w(K=K,o=K.displayMessage):
        def d(self,message,*a,**k): L('   SCREEN:',str(message)[:150].replace('\n',' / ')); return o(self,message,*a,**k)
        K.displayMessage=d
    w()
fr=subprocess.Popen([sys.executable,os.path.dirname(os.path.abspath(__file__))+'/friend.py',port,'room',out+'.friend'],stdin=subprocess.PIPE,text=True)
def F(x): L('FRIEND DOES:',x); fr.stdin.write(x+'\n'); fr.stdin.flush()
def me(what,f): L('ROBIN DOES:',what); f()
U='http://127.0.0.1:21470/0123456789abcdef0123456789abcdef01234567/0'
X='http://localhost:21470/0123456789abcdef0123456789abcdef01234567/0'
def hic(): c._playerPaused=not c._playerPaused
def bar(n):
    if hasattr(gui,'linkFrame'): L('   WINDOW BAR:',gui.linkFrame.isVisible(),repr(gui.linkLabel.text())); gui.grab().save(out+n+'.png')
def click(b):
    if hasattr(gui,b): L('ROBIN DOES: click',b); getattr(gui,b).click()
def sites():
    if hasattr(c,'getSiteOfLink'):
        for u in ('https://good.example/a','http://user:pw@evil.example/x','http://[abc/x','http://*/x','http://<b>hi</b>/x','http://p\u0430ypal.com/x','http:///x'): L('   SITE',ascii(u),c.getSiteOfLink(u),c.isURITrusted(u),ascii(c.describeMedia(u)))
steps=[(3,lambda:F('play')),(6,lambda:me('own player hiccup while loading, nobody touched anything',hic)),(8,lambda:me('opens clip2 himself',lambda:c.openFile(V+'/clip2.mkv'))),(14,lambda:F('pause')),(17,lambda:me('opens clip again while paused',lambda:c.openFile(V+'/clip.mkv'))),(22,lambda:F('pos')),(23,lambda:F('list clip.mkv '+U)),(29,lambda:F('play')),(32,lambda:F('seek 60')),(35,lambda:F('list clip.mkv '+U+' '+X)),(37,lambda:bar('-bar')),(37.5,lambda:F('play')),(39,lambda:F('seek 30')),(40,lambda:click('linkOpenButton')),(46,lambda:(L('end: my place',round(c.getPlayerPosition(),1),'room',round(c.getGlobalPosition(),1),'paused',c.getPlayerPaused(),c.getGlobalPaused(),(c.userlist.currentUser.file or {}).get('name')),F('pos'),bar('-end'),sites())),(46.5,lambda:F('list http://[abc')),(48.5,lambda:(bar('-bad'),gui.close()))]
def safe(f):
    def g():
        try:f()
        except Exception: L('ERROR',traceback.format_exc())
    return g
for t,f in steps: reactor.callLater(t,safe(f))
reactor.callLater(54,lambda:os._exit(3)); c.start(cfg['host'],cfg['port']); hasattr(gui,'destroyWindows') and gui.destroyWindows(); fr.kill()
