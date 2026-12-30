import sys,os,time,subprocess,signal,traceback
src,player,port,room,video,url,out=sys.argv[1:8]; patched='proto' in src
sys.path.insert(0,src); vargs=['--vo=null','--ao=null'] if 'mpv' in player else ['--vout=dummy','--aout=dummy']
sys.argv=['syncplay','-a','127.0.0.1:'+port,'-n','robin','-r',room,'--player-path',player,'--no-store',video,'--']+vargs
from syncplay import constants
if patched: constants.STREMIO_LOCAL_SERVER='127.0.0.1:21470'
from syncplay import ui; from syncplay.ui.ConfigurationGetter import ConfigurationGetter
cfg=ConfigurationGetter().getConfiguration()
from syncplay.client import SyncplayClient
gui=ui.getUi(graphical=True,passedBar=cfg.get('menuBar')); c=SyncplayClient(cfg['playerClass'],gui,cfg); gui.addClient(c)
from twisted.internet import reactor
t0=time.time(); lg=open(out+'.log','w',buffering=1)
def L(*a): print('%6.2f'%(time.time()-t0),*a,file=lg)
fr=subprocess.Popen([sys.executable,os.path.dirname(os.path.abspath(__file__))+'/friend.py',port,room,out+'.friend'],stdin=subprocess.PIPE,text=True)
def F(x): fr.stdin.write(x+'\n'); fr.stdin.flush()
def kids(): 
    o=subprocess.run(['ps','-o','pid=,stat=,comm=','--ppid',str(os.getpid())],capture_output=True,text=True).stdout
    return [int(l.split()[0]) for l in o.splitlines() if l.split()[2] in('mpv','vlc') and l.split()[1][0]!='Z']
def st(tag):
    fl=c.userlist.currentUser.file; p=c._player
    L(tag,'| player',bool(p),'procs',len(kids()),'| pos',round(c.getPlayerPosition(),1),'room',round(c.getGlobalPosition(),1),'paused',c.getPlayerPaused(),'/',c.getGlobalPaused(),'| file',fl and fl['name'][-70:],'| ready',c.userlist.currentUser.isReady(),'| running',c._running)
def close(): [os.kill(p,signal.SIGTERM) for p in kids()]; L('*** closed the player')
def click(b): L('*** click',b); getattr(gui,b).click()
def paste():
    from PySide6 import QtWidgets; QtWidgets.QApplication.clipboard().setText(url); click('pasteLinkButton')
steps=[(5,lambda:st('started')),(6,lambda:F('play')),(9,lambda:st('playing')),(10,close),(13,lambda:st('after close')),(14,lambda:F('seek 90')),(17,lambda:(st('friend jumped to 90'),F('pos')))]
def trust():
    for u in (url,'http://127.0.0.1:21470/settings','http://127.0.0.1:8080/0123456789abcdef0123456789abcdef01234567/0','http://evil.example/0123456789abcdef0123456789abcdef01234567/0','http://a@127.0.0.1:21470/0123456789abcdef0123456789abcdef01234567/0'): L('trusted',c.isURITrusted(u),u)
if patched: steps=[(3,lambda:F('play')),(5,lambda:st('playing')),(5.5,close),(7,lambda:F('seek 60')),(9,lambda:(st('friend jumped to 60'),F('pos'),gui.grab().save(out+'.png'))),
 (9.5,lambda:click('openPlayerButton')),(17,lambda:(st('REOPENED WHILE PLAYING'),F('pos'))),(17.5,lambda:F('pause')),(19,close),(20.5,lambda:click('openPlayerButton')),(27,lambda:(st('REOPENED WHILE PAUSED'),F('pos'))),
 (27.5,paste),(32,lambda:(st('LINK PASTED'),F('pos'))),(32.5,close),(34,lambda:F('list '+url+' '+url+'?ep=2')),(36,lambda:st('friend chose episode 2')),(36.5,lambda:click('openPlayerButton')),(43,lambda:(st('REOPENED'),F('pos'))),(43.5,trust),(44,lambda:(L('*** close window'),gui.close()))]
if 'stress' in out:
    import random; steps=[(3,lambda:F('play'))]; x=4.0
    for i in range(6):
        steps+=[(x,close),(x+1+random.random()*.3,lambda:click('openPlayerButton')),(x+6.2+random.random(),lambda:(st('open'),F('pos')))]; x+=7.4+random.random()*.2
    steps+=[(x,lambda:(L('*** close window'),gui.close()))]
def safe(f):
    def g():
        try:f()
        except Exception: L('ERROR',traceback.format_exc())
    return g
for t,f in steps: reactor.callLater(t,safe(f))
reactor.callLater(55,lambda:(L('TIMEOUT still running'),os._exit(3)))
c.start(cfg['host'],cfg['port']); hasattr(gui,'destroyWindows') and gui.destroyWindows()
L('Syncplay ended'); fr.kill()
