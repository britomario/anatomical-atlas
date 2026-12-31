"""Merge names, meshes, system tree and regions into work/structures.json."""
import json,re,sys,unicodedata,collections
sys.path.insert(0,'tools'); import treefile as T
M=json.load(open('work/master.json')); N=json.load(open('work/names.json')); O=T.O
def sent(s):
    s=re.sub(r'\s*[♀♂]','',s).strip()
    if s.isupper() or re.sub(r'[^A-Za-z]','',s).isupper(): s=s.lower(); s=s[0].upper()+s[1:]
    return s
def slug(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower(); return re.sub(r'[^a-z0-9]+','-',s).strip('-')
def syn(s): return [x.strip() for x in re.split(r';',re.sub(r'Endnote \d+','',s)) if x.strip()]
nodes=T.parse(); REG=T.regions(); byid={n['id']:n for n in nodes}
S=collections.OrderedDict()
def depth_match(t):
    best=None
    for n in nodes:
        if n['root']: continue
        if any(a<=t<=b for a,b in n['ranges']):
            span=min(b-a for a,b in n['ranges'] if a<=t<=b)
            if best is None or n['depth']>best['depth'] or (n['depth']==best['depth'] and span<bspan): best,bspan=n,span
    return best
OVR={'7066/foot':('g312',['foot']),'7071/foot':('g312',['foot'])}
CAPS={'temporomandibular joint':('g1622',['skull']),'acromioclavicular joint':('g1744',['shoulder']),'sternoclavicular joint':('g1750',['shoulder','chest']),'glenohumeral joint':('g1764',['shoulder']),'elbow joint':('g1772',['elbow']),'metacarpophalangeal joints':('g1835',['hand']),'proximal interphalangeal joints':('g1839',['hand']),'distal interphalangeal joints':('g1839',['hand']),'radiocarpal joint':('g1786',['hand']),'hip joint':('g1873',['hip']),'knee joint':('g1883',['knee']),'superior tibiofibular joint':('g1909',['knee']),'metatarsophalangeal joints':('g1964',['foot']),'distal interphalangeal joints of foot':('g1968',['foot']),'interphalangeal joint of great toe':('g1968',['foot']),'proximal interphalangeal joints of foot':('g1968',['foot'])}
OVR.update({'1536/'+k:v for k,v in CAPS.items()})
ROOTS={3358:'s:urinary',3384:'s:urinary',3394:'s:urinary',3401:'s:urinary',3425:'s:urinary',3862:'s:endocrine',3863:'s:endocrine',3874:'s:endocrine',3081:'s:digestive'}
# corrections to the source model, each one checked against the geometry
SM='VisceralSystem100'
M['2998']=dict(M['2987'],ta2=2998,meshes=[[SM,'Sigmoid colon','M']],fix='rectum')            # mesh labelled sigmoid runs from S3 to the anal sphincter
M['3009']=dict(M['2987'],ta2=3009,meshes=[[SM,'Sigmoid colon','M']],fix='anal')
M['2987']=dict(M['2987'],meshes=[[SM,'Descending colon','M']],fix='sigmoid')                  # pelvic loop is part of the descending colon mesh
M['2986']=dict(M['2986'],fix='descending')
M['2970']=dict(M['2982'],ta2=2970,fix='caecum'); M['2982']=dict(M['2982'],fix='ascending')    # caecum is the blind end of the ascending colon mesh
M['2959']=dict(M['2958'],ta2=2959,fix='ileum'); M['2958']=dict(M['2958'],fix='jejunum')       # one mesh for all small bowel loops
M['1624']=dict(M['1624'],meshes=[[f,m,{'L':'R','R':'L'}[x]] for f,m,x in M['1624']['meshes']])  # sides were swapped
for t,pt in ((2998,'Reto'),(3009,'Canal anal'),(2970,'Ceco'),(2959,'Íleo')):
    r=O[str(t)]; N[str(t)]=dict(ta2=t,la=sent(r['la']),en=sent(r['uk']),us=None,pt=pt,inconstant=False,derived=False,laSyn=[],enSyn=[],page=r['page'],part=r['part'])
HRA={3470:('Ovário',[['HRA','ovary_l','L'],['HRA','ovary_r','R']]),3486:('Tuba uterina',[['HRA','tube_l','L'],['HRA','tube_r','R']]),3501:('Fundo do útero',[['HRA','fundus','M']]),3502:('Corpo do útero',[['HRA','body','M']]),3510:('Istmo do útero',[['HRA','isthmus','M']]),3508:('Colo do útero',[['HRA','cervix','M']])}
for t,(pt,ms) in HRA.items():
    r=O[str(t)]; N[str(t)]=dict(ta2=t,la=sent(r['la']),en=sent(r['uk']),us=None,pt=pt,inconstant=False,derived=False,laSyn=[],enSyn=[],page=r['page'],part=r['part'])
    M[str(t)]=dict(ta2=t,num=None,derived=False,approx=None,layer='repro-f',over={},meshes=ms,models=[],paths=[],fix='hra')
for n in nodes:
    r=O[str(n['ta2'])] if n['ta2'] else None
    e=dict(ta2=n['ta2'],num=None,la=sent(r['la']) if r else None,en=sent(r['uk']) if r else n['en'],us=None,pt=n['pt'],laSyn=[],enSyn=[],inconstant=False,derived=False,approx=None,system=n['system'],parent=n['parent'],pick=n['pick'],layer=None,kind='system' if n['root'] else 'group',meshes=[],regions=[],page=r and r['page'],part=r and r['part'])
    S[n['id']]=e
un=[]
for k,m in M.items():
    x=N[k]; t=m['ta2']; g=depth_match(t); own=S.get(f'g{t}') if m['num'] is None else None
    e=dict(ta2=t,num=m['num'],la=x['la'],en=x['en'],us=x['us'],pt=x['pt'],laSyn=x['laSyn'],enSyn=x['enSyn'],inconstant=x['inconstant'],derived=x['derived'],approx=m['approx'],page=x['page'],part=x['part'],layer=m['layer'],meshes=m['meshes'],fix=m.get('fix'),kind='structure')
    if own:
        own.update({a:b for a,b in e.items() if a not in('laSyn','enSyn') or b}); own['regions']=REG.get(t) or []
        if not REG.get(t): un.append(('noreg',k,x['en']))
        continue
    par=OVR[k][0] if k in OVR else ROOTS.get(t) or (g and g['id'])
    if not par: un.append(('nogroup',k,x['en'])); continue
    e.update(system=S[par]['system'],parent=par,pick=False,regions=OVR[k][1] if k in OVR else REG.get(t) or [])
    if not e['regions']: un.append(('noreg',k,x['en']))
    S[k]=e
print('unassigned',len(un),un[:60])
# prune empty groups
kids=collections.defaultdict(list)
for i,e in S.items():
    if e['parent']: kids[e['parent']].append(i)
def alive(i): return bool(S[i]['meshes']) or any(alive(c) for c in kids[i])
dead=[i for i in S if S[i]['kind']!='structure' and not alive(i)]; print('empty groups',[S[i]['en'] for i in dead])
# whole meshes that open into parts
wm=S['g6085']['meshes']; S['g6085'].update(meshes=[],kind='group',layer=None); S['g6049'].update(meshes=wm,layer='cns',kind='structure',regions=['back'],pick=False)
for i,e in S.items():
    sd={m[2] for m in e['meshes']}
    if sd=={'M','R'} or sd=={'L','M'}: e['meshes']=[[f,m,({'L','R'}-sd).pop() if x=='M' else x] for f,m,x in e['meshes']]
    elif len(sd)==1 and sd!={'M'}: e['meshes']=[[f,m,'M'] for f,m,x in e['meshes']]
# stable public ids
used={}
for i,e in S.items():
    s=slug(re.sub(r'\([IVX+B]+\)','',e['en'])) if e['kind']!='system' else 'system-'+i[2:]
    if s in used: print('dup',s,i,used[s],S[used[s]]['en']); s+='-'+str(e['ta2'])
    used[s]=i; e['slug']=s
json.dump(S,open('work/structures.json','w'),ensure_ascii=False)
print(len(S),collections.Counter(e['kind'] for e in S.values()),collections.Counter(e['system'] for e in S.values()))
print('single-child groups',[S[i]['en']+' > '+S[c[0]]['en'] for i,c in kids.items() if len(c)==1 and S[i]['kind']=='group'][:60])
