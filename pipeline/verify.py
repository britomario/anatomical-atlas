"""Every anatomical term, number and relation of an authored entry must be found in the passages it cites."""
import json,re,sys,importlib.util
sys.path.insert(0,'tools')
sp=importlib.util.spec_from_file_location('export','tools/export.py'); X=importlib.util.module_from_spec(sp); sp.loader.exec_module(X)
P=X.PS; G=json.load(open('work/gray.json')); O=X.O; S=X.S
SYN=[('spina angularis of the sphenoid','spine of sphenoid'),('sinoatrial','sinu atrial'),('ganglia of the sympathetic','ganglia of the sympathetic trunk'),('pterygoideus internus','medial pterygoid'),('submaxillary gland','submandibular gland'),('lesser cornu','lesser horn'),('middle constrictor muscle','middle pharyngeal constrictor'),('internal rotation','medial rotation'),('external rotation','lateral rotation'),('interosseous crest','interosseous border'),('bifurcated ligament','bifurcate ligament'),('stellate ganglion','cervicothoracic ganglion stellate ganglion'),('tract of lissauer','posterolateral tract of lissauer'),('lissauer tract','posterolateral tract lissauer'),('fasciculus of lissauer','posterolateral tract'),('dorsal horn','posterior horn'),('posterior cornu','posterior horn'),('dorsal spinocerebellar','posterior spinocerebellar'),('ventral spinocerebellar','anterior spinocerebellar'),('dorsal motor nucleus of the vagus','posterior nucleus of vagus'),('trochlear nucleus','nucleus of trochlear nerve'),('oculomotor nucleus','nucleus of oculomotor nerve'),('abducens nucleus','nucleus of abducens nerve'),('hypoglossal nucleus','nucleus of hypoglossal nerve'),('white substance','white matter'),('deeply','deep'),('arthrodial joint','plane joint arthrodial joint'),('mesoappendix','meso appendix'),('superior transverse ligament of the scapula','superior transverse scapular ligament'),('nasal root','root nose'),('nasal tip','tip nose'),('bipenniform','bipennate'),('cecum','caecum'),('second portion of the duodenum','second part of the duodenum'),('biceps aponeurosis','bicipital aponeurosis'),('sylvian fissure','lateral sulcus'),('superior pole','upper pole'),('oral floor','floor of the mouth'),('lower extremity','lower limb'),('upper extremity','upper limb'),('mainstem bronchu','main bronchu'),('par triangularis','triangular part'),('par opercularis','opercular part'),('brain stem','brainstem'),('clinoid process','sphenoid bone clinoid process'),('upper trunk','superior trunk'),('infraorbital','infra orbital'),('auricula','auricle'),('sacroiliac','sacro iliac'),('glutaeus','gluteus'),('glutseus','gluteus'),('thyroarytenoid','thyro arytenoid'),('cricoarytenoid','crico arytenoid'),('articular disk','articular disc'),('optic foramen','optic canal'),('extraocular','extra ocular'),('cartil age','cartilage'),('constrictor pharyngi superior','superior pharyngeal constrictor'),('constrictor pharyngi mediu','middle pharyngeal constrictor'),('constrictor pharyngi inferior','inferior pharyngeal constrictor'),('constrictor superior','superior pharyngeal constrictor'),('constrictor mediu','middle pharyngeal constrictor'),('constrictor inferior','inferior pharyngeal constrictor'),('par recta','straight part'),('par obliqua','oblique part'),('greater cornu','greater horn'),('styloid process','styloid process of temporal bone'),('sternal manubrium','manubrium of sternum'),('manubrium sterni','manubrium of sternum'),('manubrium','manubrium of sternum'),('ilioinguinal','ilio inguinal'),('lumbodorsal fascia','thoracolumbar fascia'),('arcus tendineus levator ani','tendinous arch of levator ani'),('arcus tendineus of the levator ani','tendinous arch of levator ani'),('calcaneal tuberosity','tuberosity of calcaneus'),('mcfa','medial circumflex femoral artery'),('iliotibial band','iliotibial tract'),('it band','iliotibial tract'),('fibular head','head of fibula'),('posterior division of the obturator','posterior branch of the obturator'),('anterior division of the obturator','anterior branch of the obturator'),('fibularis','peroneus'),('fibular','peroneal'),('suprarenal','adrenal'),('uterine tube','fallopian tube'),('ductus deferens','vas deferens'),('anterior interventricular artery','left anterior descending artery'),('calcaneal tendon','achilles tendon'),('seminal gland','seminal vesicle'),('mitral','bicuspid'),('left atrioventricular','bicuspid'),('right atrioventricular','tricuspid'),('coeliac','celiac'),('celiac axis','celiac trunk'),('oesoph','esoph'),('foetal','fetal'),('haem','hem'),('arteria profunda','deep artery'),('profunda femoris','deep femoral'),('profunda brachii','deep brachial'),('innominate','brachiocephalic'),('hypogastric artery','internal iliac artery'),('internal mammary','internal thoracic'),('mammary artery','thoracic artery'),('collar bone','clavicle'),('gracile','gracile'),('grey','gray'),('centre','center'),('fibre','fiber'),('thymu ','thymus '),('coxal bone','hip bone'),('os coxa','hip bone'),('navicular','scaphoid') ,('triangular bone','triquetrum'),('triquetral','triquetrum'),('greater multangular','trapezium'),('lesser multangular','trapezoid'),('semilunar bone','lunate'),('dorsalis pedis artery','dorsal artery of foot'),('dorsalis pedis','dorsal artery of foot'),('peroneal artery','peroneal artery'),('spermatic cord','spermatic cord'),('pelvic splanchnic','pelvic splanchnic'),('zygomaticus','zygomaticus'),('acoustic','cochlear'),('intervertebral fibrocartilage','intervertebral disc'),('intervertebral disk','intervertebral disc'),('hypophysi','pituitary gland'),('tuberosity of the tibia','tibial tuberosity'),('ligamentum nuchae','nuchal ligament'),('ligamentum nucha','nuchal ligament'),('upper and lower subscapular','superior subscapular and inferior subscapular'),('lower subscapular','inferior subscapular'),('upper subscapular','superior subscapular'),('thoracoacromial','thoraco acromial'),('humeral surgical neck','surgical neck of humerus'),('surgical humeral neck','surgical neck of humerus'),('upper and inferior subscapular','superior subscapular inferior subscapular'),('dorsal carpal ligament','extensor retinaculum'),('transverse carpal ligament','flexor retinaculum'),('thoraco acromial trunk','thoraco acromial artery'),('radial tuberosity','tuberosity of radius'),('sacrospinalis','erector spinae'),('sacro ','sacro '),('inferior maxillary','mandibular'),('glenohumeral','shoulder'),('humeroscapular','shoulder'),('talocrural','ankle'),('tibiotalar','ankle'),('radiocarpal','wrist'),('temporalis','temporal muscle'),('musculospiral','radial')]
def stem(w):
    if w in('vertebrae','vertebral'): return 'vertebra'
    if len(w)>4 and w.endswith('ies'): return w[:-3]+'y'
    if len(w)>3 and w.endswith('ae'): return w[:-1]
    if len(w)>3 and w.endswith('s') and not w.endswith(('ss','us','is','eps')): return w[:-1]
    return w
ORD={'1st':'first','2nd':'second','3rd':'third','4th':'fourth','5th':'fifth','6th':'sixth','7th':'seventh','8th':'eighth','9th':'ninth','10th':'tenth','11th':'eleventh','12th':'twelfth'}
def norm(t):
    t=re.sub(r'\b(\d+(?:st|nd|rd|th))\b',lambda m:ORD.get(m[1],m[1]),t.lower()).replace('æ','ae').replace('œ','oe').replace('’',"'"); t=re.sub(r'[‐-–-]',' ',t); t=re.sub(r"[^a-z0-9%. ]+",' ',t); t=re.sub(r'\.(?!\d)',' ',t)
    t=' '.join(stem(w) for w in t.split())+' '
    for a,b in SYN: t=t.replace(a,b)
    return ' '.join(t.split())
DROP={'muscle','bone','the','of','a','an','and','s'}
toks=lambda t:[w for w in norm(t).split() if w not in DROP]
NAMES={}
for i,o in O.items():
    ls=lambda v:[] if not v else [v] if isinstance(v,str) else list(v)
    for n in ls(o['uk'])+ls(o['us'])+ls(o['enSyn'])+ls(o.get('other')):
        if not n: continue
        k=tuple(toks(re.sub(r'\(.*?\)','',n)))
        if k: NAMES.setdefault(k,n)
GEN=set('head body neck base apex trunk part root tail cavity surface border margin angle joint ligament artery vein nerve muscle bone region wall tendon organ gland skin fascia membrane capsule lobe septum canal foramen fossa groove crest line process branch arch plexus ganglion layer fold space floor roof hilum isthmus fundus duct valve cartilage chest arm leg hand foot face back trunk thorax abdomen pelvi system tract cord valley vertical flexion extension abduction adduction rotation circumduction opposition pronation supination'.split())
NUM={'one':'1','two':'2','three':'3','four':'4','five':'5','six':'6','seven':'7','eight':'8','nine':'9','ten':'10','eleven':'11','twelve':'12','first':'1','second':'2','third':'3','fourth':'4','fifth':'5','sixth':'6','seventh':'7','eighth':'8','ninth':'9','tenth':'10','eleventh':'11','twelfth':'12'}
def src(t):
    out=[]
    for s in t['src']:
        a,_,b=s.partition(':')
        if a=='GR':
            x,_,y=b.partition('-')
            for p in range(int(x),int(y or x)+1):
                k=max((int(q) for q in G if int(q)<=p)); 
                if G[str(k)]['to']<p: print('  !! no page',s)
                out+=G[str(k)]['paras']
        elif s in P: out+=[h+' . '+x for h,x in P[s]['secs']]
        elif a!='TA2': print('  !! no source',s)
    return toks(' '.join(out))
def has(tk,T,IDX,win=9):
    """All words of the term inside one short window."""
    if any(w not in IDX for w in tk): return False
    r=min(tk,key=lambda w:len(IDX[w])); need=set(tk)
    return any(need<=set(T[max(0,p-win):p+win]) for p in IDX[r])
def nums(t):
    t=re.sub(r'(?<=\d),(?=\d)','.',t); return sorted(re.findall(r'\d+(?:\.\d+)?',t))
def levels(t): 
    out=set()
    for a,b,c,d in re.findall(r'\b([CTLS])(\d{1,2})(?:\s*[-–]\s*([CTLS]?)(\d{1,2}))?',t): out|={a+b}|({(c or a)+d} if d else set())
    return out
def main():
    T=X.T; only=sys.argv[1:]; bad=0; n=0
    alias={}
    for i,e in S.items(): alias[e['slug']]=[e['en']]+e['enSyn']+([e['us']] if e['us'] else [])
    for k,x in X.EXTRA.items(): alias[k]=[x['en']]+x.get('syn',[])
    alias['sphenoid-bone']+=['pterygoid plate','greater wing','lesser wing','great wing','hamulus']; alias['bucinator']+=['buccinator']; alias['anterior-interosseous-nerve-of-forearm']+=['volar interosseous branch of the median nerve','anterior interosseous nerve']; alias['sympathetic-trunk']+=['sympathetic chain']; alias['autonomic-division-of-peripheral-nervous-system']+=['autonomic nervous system']; alias['iliopsoas-muscle']+=['psoas major','iliacus']; alias['sphenoid-bone']+=['optic canal','optic foramen','superior orbital fissure']; alias['left-lung']+=['lung']; alias['right-lung']+=['lung']; alias['left-common-carotid-artery']+=['common carotid artery']; alias['right-common-carotid-artery']+=['common carotid artery']; alias['hypophysis']+=['pituitary gland','pituitary']; alias['nucleus-of-trochlear-nerve']+=['trochlear nerve']; alias['triangular-part-of-inferior-frontal-gyrus']+=['pars triangularis','triangular part']; alias['opercular-part-of-inferior-frontal-gyrus']+=['pars opercularis','opercular part']; alias['ascending-aorta']+=['base of the aorta','aortic root']; alias['right-main-bronchus']+=['right bronchus']; alias['left-main-bronchus']+=['left bronchus']; alias['kidney']+=['kidneys']; alias['central-axillary-nodes']+=['central node','central group','central lymph node']; alias['apical-axillary-nodes']+=['apical node','apical group','apical lymph node']; alias['anterior-chamber-of-eyeball']+=['anterior chamber','anterior cavity','aqueous humor']; alias['hip-bone']+=['ilium','iliac','ischium','ischial','pubis','pubic','acetabulum']; alias['sternum']+=['xiphoid process','manubrium','sternal']; alias['ribs']+=['costal']; alias['femur']+=['femoral']; alias['tibia']+=['tibial']; alias['temporal-bone']+=['mastoid process','temporal']
    for s,t in T.items():
        if only and not any(o in t['file'] for o in only): continue
        n+=1; tx=src(t); I={}
        for p,w in enumerate(tx): I.setdefault(w,[]).append(p)
        raw=' '.join(tx); miss=[]
        en=' . '.join(v for k,v in t.items() if isinstance(v,str) and k.endswith('.en') and k!='y.en')
        q=toks(en); p=0
        while p<len(q):
            for L in range(min(7,len(q)-p),0,-1):
                k=tuple(q[p:p+L])
                if k in NAMES and not(L==1 and k[0] in GEN): 
                    if not has(k,tx,I): miss.append(' '.join(k))
                    p+=L-1; break
            p+=1
        for l in levels(en):
            a,b=l[0],int(l[1:]); W={'C':'cervical','T':'thoracic','L':'lumbar','S':'sacral'}[a]; o=[w for w,v in NUM.items() if v==str(b)]
            ok=l.lower() in I or any(has((w,W),tx,I,14) for w in o)
            if not ok:
                for x,y,z,w in re.findall(r'\b([ctls])(\d{1,2}) (?:to |through |and )?([ctls]?)(\d{1,2})\b',raw):
                    if x==a.lower() and int(y)<=b<=int(w): ok=True
            if not ok: miss.append(l)
        for x in set(nums(re.sub(r'\b[CTLS]\d{1,2}(\s*[-–]\s*[CTLS]?\d{1,2})?','',en))):
            if x not in I and x+'%' not in I and not any(NUM.get(w)==x for w in I) and not re.search(r'(?<![\d.])'+re.escape(x)+r'(?![\d])',raw): miss.append('#'+x)
        for r in t['rel']:
            if not any(has(tuple(toks(a)),tx,I) for a in [re.sub(r' ?[([][IVX]+[])]','',z) for z in alias[r['to']]]+[re.sub(r' of (the )?(forearm|arm|hand|foot|heart|leg|thigh|wrist|ankle|brachial plexus)$','',a) for a in alias[r['to']]] if toks(a)): miss.append(f"~{r['type']}:{r['to']}")
        for c in t['chk']:
            if not has(tuple(toks(c)),tx,I): miss.append('?'+c)
        for k in ('d','f','v','c','o','i','n','a'):
            if k+'.pt' in t or k+'.en' in t:
                a,b=t.get(k+'.pt'),t.get(k+'.en')
                if not a or not b: miss.append('!!lang '+k); continue
                if nums(a)!=nums(b): miss.append(f'!!num {k} {nums(a)}≠{nums(b)}')
        if 'd.en' not in t or 'f.en' not in t: miss.append('!!no d/f')
        if not t['src']: miss.append('!!no source')
        if miss: bad+=1; print(s,'→',', '.join(dict.fromkeys(miss)))
    print('entries',n,'with open points',bad)
if __name__=='__main__': main()
