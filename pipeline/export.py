"""structures.json + neighbours + authored text (text/*.txt) -> project content/*.json"""
import json,re,os,sys,glob,collections
P='../content'; S=json.load(open('work/structures.json')); NB=json.load(open('work/neigh.json')); L=json.load(open('work/layer.json'))
slug={i:e['slug'] for i,e in S.items()}; bys={v:k for k,v in slug.items()}
EXTRA={}; MORE_FLAGS={}; MESH_OF={}
exec(open('tools/extra.py',encoding='utf-8').read()) if os.path.exists('tools/extra.py') else None
REL={'innervated-by','supplied-by','drained-by','articulates-with','attached-to','branch-of','continues-as','continues-from','branches','gives-passage','receives','drains-to','contains','passes-through','lymph-to','adjacent','anterior','posterior','medial','lateral','superior','inferior','contained-in','formed-by'}
ABB=[('ms','muscles'),('m','muscle'),('a','artery'),('v','vein'),('n','nerve'),('j','joint'),('l','ligament'),('b','bone'),('t','tendon'),('vs','veins'),('as','arteries'),('ns','nerves')]
def full(x):
    if x in bys or x in EXTRA: return x
    for a,b in ABB:
        y=re.sub(rf'-{a}(?=-|$)','-'+b,x)
        if y!=x and (y in bys or y in EXTRA): return y
    z=re.sub(r'-(ms|m|a|v|n|j|l|b|t|vs|as|ns)$','',x)
    return z if z in bys or z in EXTRA else x
def parse():
    T={}; cur=None; BAD=[]
    for f in sorted(glob.glob('text/*.txt')):
        for n,l in enumerate(open(f,encoding='utf-8'),1):
            l=l.rstrip('\n')
            if not l.strip() or l.startswith('#'): continue
            if l.startswith('@ '):
                s=full(l[2:].strip())
                if s not in bys and s not in EXTRA: BAD.append(f'{f}:{n} @ {s}')
                if s in T: sys.exit(f'{f}:{n} duplicate {s}')
                cur=T[s]=dict(rel=[],src=[],chk=[],file=f); continue
            k,v=l.split(' ',1); v=v.strip()
            if k=='r':
                for part in v.split('|'):
                    t,ids=part.strip().split(':',1)
                    if t.strip() not in REL: sys.exit(f'{f}:{n} relation {t}')
                    for x in ids.split(','):
                        x=full(x.strip())
                        if x not in bys and x not in EXTRA: BAD.append(f'{f}:{n} {x}')
                        cur['rel'].append(dict(type=t.strip(),to=x))
            elif k=='s': cur['src']+=[x.strip() for x in v.split(';') if x.strip()]
            elif k=='k': cur['chk']+=[x.strip() for x in v.split(';') if x.strip()]
            elif re.fullmatch(r'[a-z]+\.(pt|en)',k): cur[k]=v
            else: sys.exit(f'{f}:{n} bad line {l[:60]}')
    if BAD: sys.exit('unknown:\n'+'\n'.join(BAD))
    return T
T=parse()
REFS={'TA2':'ta2','GR':'gray1918','OS':'openstax','SP':'statpearls','ZA':'zanatomy','HRA':'hra','BP':'bodyparts3d'}
FN={'d':'description','f':'function','v':'variation','c':'clinical','m':'modelNote'}; MU={'o':'origin','i':'insertion','n':'innervation','a':'action'}
def bil(t,k): return {'pt':t[k+'.pt'],'en':t[k+'.en']} if k+'.pt' in t and k+'.en' in t else None
def record(i,e):
    r=collections.OrderedDict(id=e['slug'],kind='structure' if e['meshes'] or e['pick'] or e['kind']=='structure' else 'group')
    if e['ta2']: r['ta2']=e['ta2']
    if e['num']: r['number']=e['num']
    if e['la']: r['latin']=e['la']
    r['name']={'pt':e['pt'],'en':e['en']}
    sy={k:v for k,v in (('la',e['laSyn']),('en',([e['us']] if e['us'] else [])+e['enSyn'])) if v}
    if sy: r['synonyms']=sy
    r['parent']=slug[e['parent']]
    if e['pick']: r['composite']=True
    if e['meshes']: r['layer']=L[i]; r['regions']=e['regions']
    if e['layer']=='repro-f' or e['ta2'] in FEMALE: r['sex']='female'
    elif e['layer']=='repro' or e['ta2'] in MALE: r['sex']='male'
    fl=[f for f,c in (('atlas-group',not e['ta2'] and e['kind']=='group'),('derived-name',e['derived']),('inconstant',e['inconstant']),('approximate-geometry',bool(e['approx'])),('split-geometry',e.get('fix') in('rectum','anal','sigmoid','descending','caecum','ascending','jejunum','ileum')),('placed-geometry',e.get('fix')=='hra'),('male-form',e['ta2'] in MALE_FORM)) if c]
    if fl: r['flags']=fl
    if i in NB and NB[i]: r['neighbours']=[slug[o] for o,_ in NB[i]]
    return r
def author(r,t):
    for k,n in FN.items():
        b=bil(t,k)
        if b: r[n]=b
    m={n:bil(t,k) for k,n in MU.items() if bil(t,k)}
    if m: r['muscle']=m
    sn=bil(t,'y')
    if sn:
        for l in('pt','en'): r.setdefault('synonyms',{}).setdefault(l,[]); r['synonyms'][l]=[x.strip() for x in sn[l].split(';')]+[x for x in r['synonyms'][l] if x not in sn[l]]
    # looked up by these words, which are not names of it
    al={l:[x.strip() for x in t['q.'+l].split(';')] for l in('pt','en') if 'q.'+l in t}
    if al: r['aliases']=al
    if t['rel']: r['relations']=t['rel']
    r['sources']=ta(r.get('ta2'))
    for s in t['src']:
        a,_,b=s.partition(':'); b=b.strip(); r['sources'].append(dict(ref=REFS[a],loc=b)); USED[REFS[a]].add(b)
    r['review']='reviewed' if bil(t,'d') and bil(t,'f') and t['src'] else 'in-review'
# found in one sex only: the vessels, and the wholes and the vagina, which have no mesh of their own
MALE={4288,4350,4354,5018,5015,5044,5063,3574,3575,3661,3662}
FEMALE={3468,3469,3500,3523}
# found in both, but the model has them as they are in a man: urethra, skin of the urogenital region, vessels and nerve that reach the scrotum
MALE_FORM={279,3425,4677,5059,6530}
USED=collections.defaultdict(set); O=json.load(open('work/ta2_official.json')); PS=json.load(open('work/passages.json'))
def span(i):
    k=sorted(e['ta2'] for e in S.values() if e['parent']==i and e['ta2']); f=ta(k[0])[0]; return [{**f,'loc':f'{k[0]}-{k[-1]}'}]
def ta(i):
    o=O.get(str(i)) if i else None
    return [dict(ref='ta2',loc=str(i),part=o['part'],page=o['page'])] if o else []
def inherit(out):
    """Numbered pieces and parts of a documented whole take the text of that whole."""
    R={r['id']:r for l in out.values() for r in l}
    for r in R.values():
        if r['review']=='reviewed' or r['kind']!='structure': continue
        p=R.get(r['parent']) if r['parent'] else None
        while p and p['review']!='reviewed': p=R.get(p['parent']) if p['parent'] else None
        if p and (r.get('number') or 'derived-name' in r.get('flags',[]) or p.get('composite') or p['id'] in WHOLE): r['textFrom']=p['id']
SIDES={'anterior','posterior','medial','lateral','superior','inferior'}
# one vessel under a new name; every other "continues as" between a trunk and its branch is a division
ONWARD={('external-iliac-artery','femoral-artery'),('subclavian-artery','axillary-artery'),('axillary-artery','brachial-artery'),('radial-artery','deep-palmar-arch'),('ulnar-artery','superficial-palmar-arch'),('femoral-artery','popliteal-artery'),('anterior-tibial-artery','dorsalis-pedis-artery')}
HOLDERS='temporomandibular-joint tibial-collateral-ligament annular-ligament-of-radius lateral-meniscus liver stomach caecum transverse-colon right-atrioventricular-valve tympanic-membrane arytenoid-cartilage patella calcaneus navicular-bone medial-cuneiform-bone pisiform-bone radius ulna tibia calcaneal-tendon palmar-aponeurosis'.split()
# veins and sinuses that receive the ones listed under them; trunks and arches that give them off; openings that let them through
RECEIVES='axillary-vein azygos-vein common-iliac-vein coronary-sinus femoral-vein hepatic-portal-vein inferior-vena-cava internal-jugular-vein left-brachiocephalic-vein right-brachiocephalic-vein popliteal-vein sigmoid-sinus splenic-vein straight-sinus subclavian-vein superior-vena-cava'.split()
GIVES='axillary-artery deep-palmar-arch dorsalis-pedis-artery plantar-arch superficial-palmar-arch thyrocervical-trunk sacral-plexus'.split()
PASSAGE={('cervical-vertebrae','vertebral-artery'),('mandible','inferior-alveolar-nerve'),('occipital-bone','medulla-oblongata'),('sphenoid-bone','optic-nerve'),('temporal-bone','facial-nerve'),('temporal-bone','internal-carotid-artery')}
EXACT={('annular-ligament-of-radius','contains','radius'):('annular-ligament-of-radius','adjacent','radius'),
 ('intertarsal-joints','contains','tarsal-bones'):('intertarsal-joints','articulates-with','tarsal-bones'),
 ('spinal-nerves','contains','posterior-root-of-spinal-nerve'):('posterior-root-of-spinal-nerve','continues-as','spinal-nerves'),
 ('spinal-nerves','contains','anterior-root-of-spinal-nerve'):('anterior-root-of-spinal-nerve','continues-as','spinal-nerves'),
 ('trochlear-nerve','contains','nucleus-of-trochlear-nerve'):('nucleus-of-trochlear-nerve','continues-as','trochlear-nerve'),
 ('aorta','attached-to','left-ventricle'):('left-ventricle','continues-as','aorta'),
 ('ribs','contains','intercostal-nerves'):('ribs','inferior','intercostal-nerves'),
 ('plantar-arch','branch-of','lateral-plantar-artery'):('lateral-plantar-artery','continues-as','plantar-arch'),
 ('spinal-cord','continues-as','cauda-equina'):('spinal-cord','inferior','cauda-equina'),
 ('posterior-tibial-artery','continues-as','lateral-plantar-artery'):('lateral-plantar-artery','branch-of','posterior-tibial-artery'),
 ('posterior-tibial-artery','continues-as','medial-plantar-artery'):('medial-plantar-artery','branch-of','posterior-tibial-artery'),
 ('small-intestine','drains-to','superior-mesenteric-vein'):('small-intestine','drained-by','superior-mesenteric-vein')}
# imprecise, or already said by a better relation
IMPRECISE={('ligament-of-head-of-femur','contains','obturator-artery'),('duodenum','contains','bile-duct'),('autonomic-division-of-peripheral-nervous-system','contains','vagus-nerve'),('superficial-palmar-arch','branch-of','radial-artery'),('deep-palmar-arch','branch-of','ulnar-artery'),('aorta','continues-as','common-iliac-artery'),('tracheobronchial-tree','continues-as','left-lung'),('tracheobronchial-tree','continues-as','right-lung'),('pharyngeal-muscles','continues-as','oesophagus'),('caecum','attached-to','ileum'),('optic-chiasm','attached-to','optic-nerve'),('pulmonary-trunk','attached-to','right-ventricle'),*((x,'branch-of','aorta') for x in('ascending-aorta','aortic-arch','thoracic-aorta','abdominal-aorta'))}
# stated in the reviewed innervation text of each structure
INNERVATION={'gluteus-maximus-muscle':['inferior-gluteal-nerve'],'diaphragm':['phrenic-nerve','intercostal-nerves'],'erector-spinae':['spinal-nerves'],'multifidus-muscles':['spinal-nerves'],'semispinalis-colli-muscle':['spinal-nerves'],'temporomandibular-joint':['mandibular-nerve'],'glenohumeral-joint':['lateral-pectoral-nerve'],'radiocarpal-joint':['anterior-interosseous-nerve-of-forearm','posterior-interosseous-nerve-of-forearm','deep-branch-of-ulnar-nerve']}
def mend(out):
    """Tributaries, branches and passages are not contents."""
    R={r['id']:r for l in out.values() for r in l}; old=[(a,x['type'],x['to']) for a,r in R.items() for x in r.get('relations',[])]; new=[]; changed=0
    for a,t,b in old:
        x=(a,t,b)
        if x in IMPRECISE: x=None
        elif x in EXACT: x=EXACT[x]
        elif t=='gives-passage': x=(b,'passes-through',a)
        elif t=='contained-in': x=(b,'contains',a)
        elif t=='contains' and a in RECEIVES: x=(b,'drains-to',a)
        elif t=='contains' and a in GIVES: x=(b,'branch-of',a)
        elif t=='contains' and (a=='cavernous-sinus' or (a,b) in PASSAGE): x=(b,'passes-through',a)
        elif t=='contains' and ((b,'passes-through',a) in old or R[b]['parent']==a): x=None
        changed+=x!=(a,t,b)
        if x and x not in new: new.append(x)
    for a,l in INNERVATION.items():
        for b in l:
            if (a,'innervated-by',b) not in new: new.append((a,'innervated-by',b)); changed+=1
    # the source belongs to the reviewed end, so the relation is recorded there
    turn={'drains-to':'receives','branch-of':'branches','continues-as':'continues-from'}; new=[(b,turn[t],a) if R[a]['review']!='reviewed' and t in turn else (a,t,b) for a,t,b in new]
    for r in R.values(): r.pop('relations',None)
    for a,t,b in new: R[a].setdefault('relations',[]).append(dict(type=t,to=b))
    print('relations made exact:',changed)
def tidy(out):
    """The same fact is kept once, at the end where it reads best."""
    R={r['id']:r for l in out.values() for r in l}; rel={(a,x['type'],x['to']) for a,r in R.items() for x in r.get('relations',[])}; drop=set()
    placed={(a,b) for a,t,b in rel if t in SIDES}; placed|={(b,a) for a,b in placed}
    for a,t,b in rel:
        if t=='adjacent' and (a,b) in placed: drop.add((a,t,b))
        if t=='adjacent' and (b,t,a) in rel and a>b: drop.add((a,t,b))
        if t=='contains' and (b,'branch-of',a) in rel: drop.add((a,t,b))
        if t=='continues-as' and (b,'branch-of',a) in rel: drop.add((b,'branch-of',a) if (a,b) in ONWARD else (a,t,b))
        if t=='attached-to' and (b,t,a) in rel and (a in HOLDERS and b not in HOLDERS or (a,b) in {('vermiform-appendix','meso-appendix'),('calcaneus','calcaneal-tendon')}): drop.add((a,t,b))
    for a,r in R.items():
        if 'relations' in r:
            r['relations']=[x for x in r['relations'] if (a,x['type'],x['to']) not in drop]
            if not r['relations']: del r['relations']
    print('redundant relations dropped:',len(drop))
WHOLE=set('erector-spinae multifidus-muscles suboccipital-muscles ribs metatarsal-bones metacarpal-bones cervical-vertebrae thoracic-vertebrae pulmonary-veins inguinal-nodes axillary-nodes medial-collateral-ligament-of-ankle lateral-collateral-ligament-of-ankle sacro-iliac-joint tibiofibular-syndesmosis teeth'.split())
SERIES='ribs cervical-vertebrae thoracic-vertebrae lumbar-vertebrae metacarpal-bones metatarsal-bones'.split()
ROMAN={x:i+1 for i,x in enumerate('I II III IV V VI VII VIII IX X XI XII'.split())}
ORDINALS={x:i+1 for i,x in enumerate('first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth'.split())}|dict(atlas=1,axis=2,prominens=7,c6=6)
def ordinal(r):
    n=r.get('number') or ''; m=re.search(r'\d+',n)
    return int(m[0]) if m else ROMAN.get(n) or next((ORDINALS[w] for w in re.findall(r'\w+',r['name']['en'].lower()) if w in ORDINALS),0)
def arrange(out):
    """Parents before children, siblings in the order of the official list, numbered series by number."""
    for l in out.values():
        ids={r['id'] for r in l}; kids=collections.defaultdict(list); [kids[r['parent'] if r['parent'] in ids else None].append(r) for r in l]
        ta2=lambda r:r.get('ta2') or min(map(ta2,kids[r['id']]))
        def key(r):
            en=r['name']['en']
            if r['parent'] in SERIES: return (0,0,0,ordinal(r))
            if r['parent']=='teeth': return (en.startswith('Lower'),ta2(r),'medial' not in en,ordinal(r))
            return (0,ta2(r),'CTL'.find((r.get('number') or ' ')[0]),ordinal(r))
        done=[]
        def walk(p):
            for r in sorted(kids[p],key=key): done.append(r); walk(r['id'])
        walk(None); assert len(done)==len(l); l[:]=done
def main():
    os.makedirs(P+'/structures',exist_ok=True); [os.remove(f) for f in glob.glob(P+'/structures/*.json')]
    out=collections.defaultdict(list); sysm=[]
    for i,e in S.items():
        if e['kind']=='system':
            r=collections.OrderedDict(id=i[2:],ta2=e['ta2'],latin=e['la'],name={'pt':e['pt'],'en':e['en']}); t=T.get(e['slug'])
            if t: author(r,t)
            sysm.append(r); continue
        r=record(i,e); r['parent']=S[e['parent']]['slug'] if S[e['parent']]['kind']!='system' else None
        if e['slug'] in MORE_FLAGS: r['flags']=r.get('flags',[])+MORE_FLAGS[e['slug']]
        t=T.get(e['slug'])
        if t: author(r,t)
        else:
            r['sources']=ta(e['ta2']) or span(i); r['review']='in-review'
        out[e['system']].append(r)
    for k,x in EXTRA.items():
        r=collections.OrderedDict(id=k,kind=x.get('kind','structure'),ta2=x['ta2'],latin=x['la'],name={'pt':x['pt'],'en':x['en']},parent=x['parent'])
        if x.get('layer'): r['layer']=x['layer']
        if r['kind']=='structure': r['regions']=x['regions']
        if x.get('spans'): r['spans']=x['spans']
        if x['ta2'] in FEMALE: r['sex']='female'
        fl=x.get('flags',['no-geometry'])
        if fl: r['flags']=fl
        if x.get('anchor'): r['anchor']=x['anchor']
        if k in T: author(r,T[k])
        else: r['sources']=ta(x['ta2']); r['review']='in-review'
        out[x['system']].append(r)
    R={r['id']:r for l in out.values() for r in l}
    for named,(real,parts) in MESH_OF.items():
        R[real]['neighbours']=R[named].pop('neighbours'); R[named]['spans']=parts
        for r in R.values():
            if named in r.get('neighbours',[]): r['neighbours']=[real if x==named else x for x in r['neighbours']]
    inherit(out); mend(out); tidy(out); arrange(out); dump=lambda o:json.dumps(o,ensure_ascii=False)
    refs=json.load(open(P+'/references.json'))
    for x in refs:
        d={}
        for loc in sorted(USED[x['id']],key=lambda v:[int(n) for n in re.findall(r'\d+',v)]):
            k={'statpearls':'SP','openstax':'OS'}.get(x['id'])
            if k:
                q=PS[f'{k}:{loc}']; d[loc]=dict(title=q['title']); 
                if k=='OS': d[loc]['slug']=q['slug']
        x.pop('documents',None)
        if d: x['documents']=d
    json.dump(refs,open(P+'/references.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
    for s,l in out.items(): open(f'{P}/structures/{s}.json','w',encoding='utf-8').write('[\n'+',\n'.join(dump(r) for r in l)+'\n]\n')
    open(P+'/systems.json','w',encoding='utf-8').write('[\n'+',\n'.join(dump(r) for r in sysm)+'\n]\n')
    n=[r for l in out.values() for r in l]; print('records',len(n),'inherit',sum('textFrom' in r for r in n),'reviewed',sum(r['review']=='reviewed' for r in n),'by system',{k:sum(r['review']=='reviewed' for r in l) for k,l in out.items()})
if __name__=='__main__': main()
