# The glow and the title in mpv, asked from a real mpv: glow.py <source> <port> <media> <log> <main|again|old>
# Run by glow.sh, on an invisible screen: mpv needs a real picture for this.
import sys,os,time,threading
src,port,V,out,phase=sys.argv[1:6]; sys.path.insert(0,src); W='127.0.0.1:21473'
first=V+('/clip.mkv')
sys.argv=['syncplay','-a','127.0.0.1:'+port,'-n','robin','-r','glow-'+phase,'--player-path','/usr/bin/mpv',first,'--','--ao=null']
from syncplay import constants
constants.STREMIO_LOCAL_SERVER=W
from syncplay import ui; from syncplay.ui.ConfigurationGetter import ConfigurationGetter
cfg=ConfigurationGetter().getConfiguration()
from syncplay.client import SyncplayClient
gui=ui.getUi(graphical=True,passedBar=cfg.get('menuBar')); c=SyncplayClient(cfg['playerClass'],gui,cfg); gui.addClient(c)
from twisted.internet import reactor, threads
bad=[]; t0=time.time()
def say(*a): print('%6.2f'%(time.time()-t0),*a,flush=True)
def here(f): return threads.blockingCallFromThread(reactor,f)
def mpv(*a): return c._player._listener.mpvpipe.command(*a)
def get(name): return mpv('get_property',name)
def title(): return mpv('expand-text',get('title'))
def ours(): return [os.path.basename(p) for p in get('glsl-shaders')]
def peak(): return get('glsl-shader-opts').get('peak')
def saved(): return [l.split('=')[1].strip() for l in open(os.path.join(os.environ['HOME'],'.config','syncbloom.ini'),encoding='utf-8-sig') if l.startswith('glow =')]
def settings(): return {n:get(n) for n in ('vo','hwdec','target-colorspace-hint','target-trc','target-prim','glsl-shaders','glsl-shader-opts')}
def check(what,read,want,wait=8):
    end=time.time()+wait; got=None
    while True:
        try: got=read()
        except Exception as e: got='error: %r'%e
        if got==want or time.time()>end: break
        time.sleep(0.2)
    if got!=want: bad.append(what)
    say('ok  ' if got==want else 'FAIL','glow %s: %s'%(phase,what),'' if got==want else '-> %r, wanted %r'%(got,want))
def loaded(path):
    check('open '+os.path.basename(path)[:30],lambda:get('path'),path); check('... its picture is there',lambda:get('video-params/w') is not None,True)
def show(path): here(lambda:c.openFile(path,resetPosition=True)); loaded(path)
def glowing(nits):
    check('%s nits: shader'%nits,ours,['anime-glow.glsl']); check('%s nits: how bright'%nits,peak,str(nits))
    check('%s nits: sent out as HDR'%nits,lambda:(get('target-trc'),get('target-prim'),get('current-vo')),('pq','bt.2020','gpu-next'))
def menu():
    def look():
        gui.menuButton.menu().aboutToShow.emit()
        return (gui.look.glowMenu.menuAction().isEnabled(),[n for n,a in gui.look.glowChoices if a.isChecked()])
    return here(look)
def choose(nits): menu(); here(lambda:dict(gui.look.glowChoices)[nits].trigger())
def started():
    check('player started',lambda:c._player is not None and get('path') is not None,True,20); check('... picture',lambda:get('video-params/w'),320,15)

def main():
    started(); time.sleep(2); plain=settings()
    check('new user: off, no shader, mpv untouched',lambda:(plain['glsl-shaders'],plain['glsl-shader-opts'],plain['target-trc'],plain['target-prim'],plain['target-colorspace-hint']),([],{},'auto','auto','auto'))
    check('new user: nothing of it is loaded',lambda:'syncbloom-glow' in get('script-opts'),False)
    check('menu says Off',menu,(True,[0]))
    check('title of a file',title,'clip.mkv')
    choose(360); glowing(360); check('menu says 360',menu,(True,[360])); check('remembered',saved,['360'])
    choose(700); glowing(700)
    show(V+'/clip2.mkv'); glowing(700); check('title of the next video',title,'clip2.mkv')
    show(V+'/hdr.mkv'); check('the test clip is HDR',lambda:get('video-params/gamma'),'pq')
    check('real HDR is left alone',lambda:(ours(),peak(),get('target-trc'),get('target-prim')),([],None,'auto','auto'))
    show(V+'/clip.mkv'); glowing(700)
    mpv('keypress','Ctrl+g'); check('Ctrl+G: off, mpv as before',settings,plain); check('Ctrl+G: menu says Off',menu,(True,[0])); check('Ctrl+G: remembered',saved,['0'])
    show(V+'/clip2.mkv'); time.sleep(1); check('off stays off at the next video',settings,plain)
    mpv('keypress','Ctrl+g'); glowing(700); check('Ctrl+G again: menu',menu,(True,[700]))
    old=c._player; mpv('quit'); check('player closed',lambda:c._player is None,True)
    here(lambda:gui.openPlayerButton.click()); check('opened again',lambda:c._player is not None and c._player is not old,True,20); started(); glowing(700)
    choose(0); check('menu Off: mpv as before',settings,plain)
    # Titles
    odd=V+'/a ${filename} $x }{y.mkv'; show(odd); check('odd file name stays as it is',title,os.path.basename(odd))
    check('also in the controls of mpv',lambda:mpv('expand-text',get('script-opts').get('osc-title')),os.path.basename(odd))
    show(V+'/tagged.mkv'); check('a title inside the file',title,'My ${path} film')
    stremio='http://'+W+'/0123456789abcdef0123456789abcdef01234567/0?tr=tracker%3Audp%3A%2F%2Ftracker.example.org%3A1337%2Fannounce&tr=dht%3A0123456789'
    show(stremio); check('a Stremio link',title,'Stremio video')
    mpv('set_property','options/force-media-title','Name from the site'); check('a title given by the site',title,'Name from the site')
    mpv('set_property','options/force-media-title','')
    show('http://localhost:21473/watch?v=abc&tr=announce'); check('another link: the site, not the link',title,'localhost')
    mpv('loadfile',V+'/clip.mkv'); loaded(V+'/clip.mkv'); check('a file opened in mpv itself',title,'clip.mkv')
    choose(500); glowing(500)

def again():
    started(); glowing(500); check('after a restart: menu',menu,(True,[500]))
    choose(0); check('off',lambda:(ours(),get('target-trc')),([],'auto'))
    from syncplay.players.vlc import VlcPlayer
    mine,c._playerLauncher=c._playerLauncher,VlcPlayer; check('another player: menu greyed out',lambda:menu()[0],False); c._playerLauncher=mine

def old():
    ini=os.path.join(os.environ['HOME'],'.config','syncbloom.ini')
    started(); glowing(360); check('the old line: only our shader, not twice',ours,['anime-glow.glsl'])
    check('the old line: stays on, now our own setting',saved,['360']); check('the old line: menu',menu,(True,[360]))
    check('the old line: left in the settings file',lambda:'--include=' in open(ini,encoding='utf-8-sig').read(),True)
    choose(0); check('the old line: Off is really off',lambda:(get('glsl-shaders'),get('target-trc')),([],'auto'))

def run():
    try: {'main':main,'again':again,'old':old}[phase]()
    except Exception as e:
        import traceback; traceback.print_exc(); bad.append(repr(e))
    say('RESULT', 'FAIL' if bad else 'all right'); reactor.callFromThread(gui.close)
reactor.callWhenRunning(lambda:threading.Thread(target=run,daemon=True).start()); reactor.callLater(100,lambda:os._exit(3))
c.start(cfg['host'],cfg['port']); hasattr(gui,'destroyWindows') and gui.destroyWindows()
