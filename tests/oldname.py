# People who come from Kinomate, our old name: are their settings copied once, safely, and do both link words work?
import os,shutil,sys,tempfile
W=tempfile.mkdtemp(prefix='syncbloom-oldname-'); C=W+'/.config'; D=W+'/.local/share'; os.makedirs(C)
os.environ.update(HOME=W,XDG_CONFIG_HOME=C,XDG_DATA_HOME=D,QT_QPA_PLATFORM='offscreen'); sys.path.insert(0,sys.argv[1]); bad=[]
from syncplay import constants,oldname,openlink,utils
from syncplay.ui.ConfigurationGetter import ConfigurationGetter
def ok(what,right):
    print('ok  ' if right else 'FAIL','old name:',what)
    if not right: bad.append(what)
def write(path,text):
    os.makedirs(os.path.dirname(path),exist_ok=True); open(path,'w',encoding='utf-8').write(text)
def read(path): return open(path,encoding='utf-8').read() if os.path.exists(path) else None
def go(): ConfigurationGetter()._takeOverOldSettings()
INI='[client_settings]\nname = Zoë\nroom = film night\n'; old,new=C+'/kinomate.ini',C+'/syncbloom.ini'
go(); ok('a new person: nothing is made',os.listdir(C)==[] and not os.path.exists(D))
write(old,INI); write(C+'/Kinomate/MainWindow.conf','[MainWindow]\nshowChat=true\nplaces=a, b\n'); write(D+'/kinomate/programs/yt-dlp','program')
real=os.replace
def full(a,b): raise OSError(28,'No space left on device')
os.replace=full; go(); os.replace=real
ok('it goes wrong halfway: nothing lost, and it starts',read(old)==INI and not os.path.exists(new) and read(D+'/kinomate/programs/yt-dlp')=='program')
go(); ok('the next start does it after all',read(new)==INI and read(old)==INI)
ok('the window looks the same',read(C+'/SyncBloom/MainWindow.conf') is not None and 'showChat=true' in read(C+'/SyncBloom/MainWindow.conf') and 'places=a, b' in read(C+'/SyncBloom/MainWindow.conf') and os.path.exists(C+'/Kinomate/MainWindow.conf'))
ok('yt-dlp came along',read(D+'/syncbloom/programs/yt-dlp')=='program' and not os.path.exists(D+'/kinomate/programs'))
ok('and those settings are used',ConfigurationGetter()._getConfigurationFilePath()==new)
write(new,'mine'); write(old,'changed later'); go(); ok('later starts never write over ours',read(new)=='mine')
link='https://a.example/1'
for word in ('syncbloom','kinomate'):
    address=word+'://play?link=https%3A%2F%2Fa.example%2F1'; a=['x',address,'--evil']
    ok('%s:// opens a video'%word,openlink.getLink(address)==link and utils.takeLinkAddress(a)==address and a==['x'])
ok('another word does not',openlink.getLink('kinomat://play?link=https%3A%2F%2Fa.example%2F1')=='' and utils.takeLinkAddress(['x','kinomat://play'])is None)
shutil.rmtree(W); sys.exit(bool(bad))
