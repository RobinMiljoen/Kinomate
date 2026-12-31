# Is it the same video? Friends' links arrive cut off at 250 characters. links.py <source>
import random,sys
sys.path.insert(0,sys.argv[1])
from syncplay import utils,constants
N=constants.MAX_FILENAME_LENGTH; bad=0
def ok(what,right):
    global bad; bad+=not right; print('ok  ' if right else 'FAIL','links:',what)
A,B='0123456789abcdef0123456789abcdef01234567','fedcba9876543210fedcba9876543210fedcba98'
T='&'.join('tr=tracker%%3Audp%%3A%%2F%%2Ftracker%d.example.org%%3A1337%%2Fannounce'%i for i in range(25))
def stremio(code,number,extra=T): return 'http://%s/%s/%s?%s&tr=dht%%3A%s'%(constants.STREMIO_LOCAL_SERVER,code,number,extra,code)
same=utils.sameFilename; long_=stremio(A,8); web='https://files.example/'+'a'*300
ok('a real one is longer than what arrives (%d)'%len(long_),len(long_)>N)
ok('the same one, cut off',same(long_,long_[:N]) and same(long_[:N],long_))
ok('the same video with other trackers',same(long_,stremio(A.upper(),8,'tr=x')))
ok('another episode of the same season',not same(long_,stremio(A,9)) and not same(long_[:N],stremio(A,9)))
ok('another video with the same number',not same(stremio(A,0,''),stremio(B,0,'')) and not same('http://%s/%s/0'%(constants.STREMIO_LOCAL_SERVER,A),'http://%s/%s/0'%(constants.STREMIO_LOCAL_SERVER,B)))
ok('a long link of another site, cut off',same(web+'/1.mkv',(web+'/1.mkv')[:N]))
ok('two whole long links that only differ at the end',not same(web+'/1.mkv',web+'/2.mkv'))
ok('a normal file name still works',same('My.Film (2020).mkv','my film 2020.mkv') and not same('a.mkv','b.mkv'))
long_name='Film '*80+'.mkv'; ok('a long file name, cut off',same(long_name,long_name[:N])); ok('no name at all',not same(None,'a.mkv') and not same(long_,None))
ok('hidden name of a friend',same(long_,constants.PRIVACY_HIDDENFILENAME))
ok('a cut Stremio link becomes a working one',utils.repairCutLink(long_[:N]).startswith('http://%s/%s/8?tr='%(constants.STREMIO_LOCAL_SERVER,A)) and long_.startswith(utils.repairCutLink(long_[:N])+'&'))
ok('a whole link stays as it is',utils.repairCutLink('https://a.example/x.mkv')=='https://a.example/x.mkv')
ok('a cut link of another site can not be opened',utils.repairCutLink((web+'/1.mkv')[:N]) is None)
fit=utils.fitPlaylist([stremio(A,i) for i in range(12)])
ok('a full list drops the oldest, the new one stays',0<len(fit)<12 and utils.playlistIsValid(fit) and fit[-1]==stremio(A,11))
ok('a short list stays whole',utils.fitPlaylist(['a','b'])==['a','b'])
ok('one link that never fits',not utils.playlistIsValid(utils.fitPlaylist(['http://a.example/'+'x'*20000])))
r=random.Random(7); odd=0
for _ in range(600):
    a=''.join(r.choice('aB0/:?&=%#[]@. \x00é漢') for _ in range(r.randrange(400))); a=r.choice(('','http://','https://','http://'+constants.STREMIO_LOCAL_SERVER+'/'))+a
    try: odd+=not same(a,a) or (len(a)>N and not same(a,a[:N])); utils.repairCutLink(a[:N])
    except Exception as e: odd+=1; print(repr(a)[:80],repr(e))
ok('600 odd ones: always the same as itself, also cut off',odd==0)
sys.exit(bool(bad))
