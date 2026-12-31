# Does the app call itself SyncBloom everywhere, in every language, without breaking links?
import re,sys
sys.path.insert(0,sys.argv[1])
from syncplay import constants,messages as m
bad=[]
for lang,texts in m.messages.items():
    if lang=='CURRENT': continue
    for name,t in texts.items():
        if re.search(r'(https?://|mailto:)[!-~]*SyncBloom',str(t)) and name!='syncbloom-contact-label' and name!='contact-label': bad.append((lang,name,'broken link'))
        if 'Syncplay' in str(t) and name not in m.SYNCPLAY_TEXTS and not name.startswith('server-') and not name.startswith('syncbloom-'): bad.append((lang,name,'old name'))
        if name=='contact-label' and 'dev@syncplay' in t: bad.append((lang,name,'sends people to Syncplay'))
if 'Built on Syncplay, copyright' not in m.getMessage('syncbloom-about-text','en') or 'built on Syncplay' not in m.getMessage('contact-label','nl'): bad.append('Syncplay is not credited')
print('FAIL names %s'%bad if bad else 'ok   own name in %d languages'%(len(m.messages)-1)); assert constants.CONFIG_NAMES==['syncbloom.ini']; sys.exit(bool(bad))
