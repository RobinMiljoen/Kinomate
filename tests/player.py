# Does a new person get the player they already use? With made-up players and menu entries. Linux only.
import sys,os,tempfile
sys.path.insert(0,sys.argv[1]); T=tempfile.mkdtemp(prefix='syncbloom-player-'); bad=0
os.makedirs(T+'/bin'); os.makedirs(T+'/data/applications'); os.makedirs(T+'/config')
for n in ('vlc','mpv','haruna','flatpak'): open(T+'/bin/'+n,'w').write('#!/bin/sh\n'); os.chmod(T+'/bin/'+n,0o755)
open(T+'/bin/xdg-mime','w').write('#!/bin/sh\ncat "%s/default-$(basename $3)" 2>/dev/null\n'%T); os.chmod(T+'/bin/xdg-mime',0o755)
os.environ.update(PATH=T+'/bin:/usr/bin:/bin',XDG_DATA_HOME=T+'/data',XDG_DATA_DIRS=T+'/none')
def entry(n,x): open(T+'/data/applications/%s.desktop'%n,'w').write('[Desktop Entry]\nName=%s\n%s\n[Desktop Action a]\nExec=other\n'%(n,x))
entry('vlc','Exec=%s/bin/vlc --started-from-file %%U'%T); entry('mpv','Exec=mpv --player-operation-mode=pseudo-gui -- %U'); entry('haruna','Exec=haruna %U'); entry('flat','Exec=flatpak run org.videolan.VLC %U'); entry('broken','Exec="mpv %U'); entry('empty','Name2=x')
from syncplay.players.playerFactory import PlayerFactory
from syncplay.ui.ConfigurationGetter import ConfigurationGetter
def default(mkv,mp4=''):
    open(T+'/default-x-matroska','w').write(mkv and mkv+'.desktop\n'); open(T+'/default-mp4','w').write(mp4 and mp4+'.desktop\n'); return PlayerFactory().getPlayerPathForNewPerson() or ''
for what,args,right in (('VLC is the default',('vlc','vlc'),'vlc'),('mpv is the default',('mpv','vlc'),'mpv'),('a player we cannot control, so mpv',('haruna','haruna'),'mpv'),('only mp4 has a default we know',('haruna','vlc'),'vlc'),
    ('VLC from Flatpak cannot be controlled, so mpv',('flat','flat'),'mpv'),('a broken menu entry',('broken','empty'),'mpv'),('an entry that is gone',('gone',''),'mpv'),('no default at all',('',''),'mpv')):
    got=os.path.basename(default(*args)); bad+=got!=right; print('ok  ' if got==right else 'FAIL','player:',what,'->',got)
from syncplay.players.mplayer import MplayerPlayer
open(T+'/bin/wmplayer.exe','w').write(''); right=not MplayerPlayer.isValidPlayerPath(T+'/bin/wmplayer.exe'); bad+=not right; print('ok  ' if right else 'FAIL','player: Windows Media Player is not MPlayer')
open(T+'/bin/mplayer','w').write('#!/bin/sh\n'); os.chmod(T+'/bin/mplayer',0o755); entry('mplayer','Exec=mplayer %U'); got=os.path.basename(default('mplayer','mplayer')); bad+=got!='mpv'; print('ok  ' if got=='mpv' else 'FAIL','player: MPlayer needs a file to start, so mpv ->',got); os.remove(T+'/bin/mplayer')
default('vlc','vlc'); os.environ['XDG_CONFIG_HOME']=T+'/config'; ini=T+'/config/syncbloom.ini'
def config():
    sys.argv=['x','--no-gui','-n','a','-r','b','--no-store','x.mkv']; return ConfigurationGetter().getConfiguration()['playerPath']
open(ini,'w').write('[client_settings]\nplayerpath = %s/bin/mpv\n'%T); right=config().endswith('/mpv'); bad+=not right; print('ok  ' if right else 'FAIL','player: a chosen player stays')
open(ini,'w').write('[client_settings]\nname = a\n'); right=config().endswith('/vlc'); bad+=not right; print('ok  ' if right else 'FAIL','player: nothing chosen yet, so the default')
os.remove(T+'/bin/xdg-mime'); os.environ['PATH']=T+'/bin'; right=(PlayerFactory().getPlayerPathForNewPerson() or '').endswith('/mpv'); bad+=not right; print('ok  ' if right else 'FAIL','player: a PC without xdg-mime')
sys.exit(bool(bad))
