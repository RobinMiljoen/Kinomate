# Reads the logs of a test run and says what is right and wrong
import re,sys
S=sys.argv[1]; bad=0
def log(n): return open(f'{S}/{n}',encoding='utf8').read()
def ok(what,right):
    global bad; bad+=not right; print('ok  ' if right else 'FAIL',what)
def places(t,word): return [(float(a),float(b)) for a,b in re.findall(word+r'.*?\| pos ([\d.]+) room ([\d.]+)',t)]
close,stress,old,new=log('closing.log'),log('stress.log'),log('messages-original.log'),log('messages-new.log')
r=places(close,'REOPENED'); ok('reopened 3 times at the place of the room',len(r)==3 and all(abs(a-b)<1 for a,b in r) and r[0][0]>60)
ok('closing the player never ended the app','running False' not in close+stress and close.count('*** closed the player')==3)
r=places(stress,' open'); ok('%d more times, quickly after each other'%len(r),len(r)>=5 and all(abs(a-b)<1 for a,b in r))
moved=[l for n in ('closing.friend','stress.friend') for l in log(n).splitlines() if 'ROOM CHANGED' in l]
ok('the friend was only moved by the pasted link',len(moved)==1 and 'position 0 ' in moved[0])
s=re.findall(r'SCREEN: (.*)',new)
ok('no "None paused"',not any(x.startswith('None') for x in s) and 'None paused' in old)
hic=new.split('own player hiccup')[1].split('ROBIN DOES')[0]; ok('own hiccup shows nothing about the friend','friend' not in hic)
ok('a pause by the friend does show',any(x.startswith('friend paused at') for x in s))
ok('status line: original %d times, ours %d'%(old.count('File diff'),new.count('File diff')),new.count('File diff')<10<old.count('File diff'))
ok('"opened a Stremio video"','friend opened a Stremio video' in s)
ok('unknown site asks first',"WINDOW BAR: True 'friend wants to play a video from localhost'" in new)
e=re.search(r'end: my place (\S+) room (\S+) .*http://localhost',new); ok('Open works and joins the room',bool(e) and abs(float(e[1])-float(e[2]))<1)
ok('unreadable link is refused and the connection stays',any(x.endswith('It was not opened.') for x in s) and new.split('list http://[abc')[1].count('Connection with server lost')<=1)
win=log('window.log')
for line in win.splitlines():
    if line[7:].startswith(('ok  ','FAIL')): ok(line[12:],line[7:].startswith('ok'))
ok('the window test ran to the end','RESULT all right' in win)
sys.exit(bool(bad))
