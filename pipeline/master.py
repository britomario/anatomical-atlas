"""Links every usable mesh to one official TA2 term. Output: work/master.json."""
import sys, json, re, collections, csv, unicodedata
sys.path.insert(0, 'tools'); import layers
C = json.load(open('work/candidates.json')); O = json.load(open('work/ta2_official.json'))
ORD = ['first','second','third','fourth','fifth','sixth','seventh','eighth','ninth','tenth','eleventh','twelfth']
ROM = ['I','II','III','IV','V','VI','VII','VIII','IX','X','XI','XII']
LAF = ['prima','secunda','tertia','quarta','quinta','sexta','septima','octava','nona','decima','undecima','duodecima']
LAG = ['primae','secundae','tertiae','quartae','quintae','sextae','septimae','octavae','nonae','decimae','undecimae','duodecimae']
LAN = ['primum','secundum','tertium','quartum','quintum']
PTF = ['Primeira','Segunda','Terceira','Quarta','Quinta','Sexta','Sétima','Oitava','Nona','Décima','Décima primeira','Décima segunda']
PTM = ['Primeiro','Segundo','Terceiro','Quarto','Quinto']
FH = [('pollicis','thumb','polegar'),('indicis','index finger','dedo indicador'),('digiti medii','middle finger','dedo médio'),('digiti anularis','ring finger','dedo anular'),('digiti minimi','little finger','dedo mínimo')]
FF = [('hallucis','great toe','hálux'),('digiti secundi pedis','second toe','segundo dedo do pé'),('digiti tertii pedis','third toe','terceiro dedo do pé'),('digiti quarti pedis','fourth toe','quarto dedo do pé'),('digiti minimi pedis','little toe','dedo mínimo do pé')]
norm = lambda s: re.sub(r'\s+', ' ', unicodedata.normalize('NFKD', s).encode('ascii','ignore').decode().lower().replace('-', ' ').strip(' ()*.\''))
idx = collections.defaultdict(list)
for i, r in O.items():
    for f in ('uk','us','enSyn'):
        for t in re.split(r';', r[f]):
            if t.strip(): idx[norm(t)].append((f == 'enSyn', int(i)))
# name -> dict(ta2=..., en/la/pt overrides, derived, note)
M = {}
def m(name, ta2, **k): M[name] = dict(ta2=ta2, **k)
for i, o in enumerate(ORD):
    N = o.capitalize()
    if i > 1: m(f'{N} rib', 1118, en=f'{N} rib', la=f'Costa {LAF[i]}', pt=f'{PTF[i]} costela', num=ROM[i], derived=True)
    m(f'Costal cartilage of {o} rib', 1140, en=f'Costal cartilage of {o} rib', la=f'Cartilago costalis {ROM[i]}', pt=f'Cartilagem costal da {PTF[i].lower()} costela', num=ROM[i], derived=True)
for i in range(5):
    o, N = ORD[i], ORD[i].capitalize()
    if i != 2: m(f'{N} metacarpal bone', 1265, en=f'{N} metacarpal bone', la=f'Os {LAN[i]} metacarpi', pt=f'{PTM[i]} metacarpal', num=ROM[i], derived=True)
    if i in (1,2,3): m(f'{N} metatarsal bone', 1496, en=f'{N} metatarsal bone', la=f'Os {LAN[i]} metatarsi', pt=f'{PTM[i]} metatarsal', num=ROM[i], derived=True)
    for k,(p,la,pt,h,f) in enumerate([('Proximal','proximalis','proximal',1277,1510),('Middle','media','média',1278,1511),('Distal','distalis','distal',1279,1512)]):
        for w, t, F, art in (('hand',h,FH,'manus'),('foot',f,FF,'pedis')):
            l,e,q = F[i]
            m(f'{p} phalanx of {o} finger of {w}', t, en=f'{p} phalanx of {e}', la=f'Phalanx {la} {l}', pt=f'Falange {pt} do {q}', num=ROM[i], derived=True)
for reg,ab,rng,ta,la,pt in (('Cervical','C',(3,4,5),1032,'cervicalis','cervical'),('Thoracic','T',range(2,13),1059,'thoracica','torácica'),('Lumbar','L',range(1,6),1068,'lumbalis','lombar')):
    for n in rng: m(f'Vertebra {ab}{n}', ta, en=f'Vertebra {ab}{n}', la=f'Vertebra {la} {ROM[n-1]}', pt=f'Vértebra {ab}{n}', num=f'{ab}{n}', derived=True)
m('Vertebra T1', 1063); m('Vertebra C7', 1057)
for a,b in [('C2','C3'),('C3','C4'),('C4','C5'),('C5','C6'),('C6','C7'),('C7','T1')]+[(f'T{i}',f'T{i+1}') for i in range(1,12)]+[('T12','L1')]+[(f'L{i}',f'L{i+1}') for i in range(1,5)]+[('L5','S1')]:
    m(f'Intervertebral disc {a}-{b}', 1684, en=f'Intervertebral disc {a}–{b}', la=f'Discus intervertebralis {a}–{b}', pt=f'Disco intervertebral {a}–{b}', num=f'{a}–{b}', derived=True)
TE = {'medial incisor':(906,'Dens incisivus medialis','incisor','Dente incisivo medial'),'lateral incisor':(906,'Dens incisivus lateralis','incisor','Dente incisivo lateral'),'canine':(907,'Dens caninus','canine','Dente canino'),'first premolar':(909,'Dens premolaris primus','premolar','Primeiro dente pré-molar'),'second premolar':(909,'Dens premolaris secundus','premolar','Segundo dente pré-molar'),'first molar tooth':(910,'Dens molaris primus','molar','Primeiro dente molar'),'second molar tooth':(910,'Dens molaris secundus','molar','Segundo dente molar')}
for u,lu,pu in (('Upper','superior','superior'),('Lower','inferior','inferior')):
    for t,(ta,la,_,pt) in TE.items():
        en = f'{u} {t}'.replace(' tooth','') + ' tooth'
        m(f'{u} {t}', ta, en=en, la=f'{la} {lu}', pt=f'{pt} {pu}', num=f'{u} {t}', derived=True)
# cortical parcels named after a non-TA2 scheme: merged into the official gyrus or sulcus
for n in ['Cingulate gyrus and sulcus (Middle anterior part)','Cingulate gyrus and sulcus (Middle posterior part)','Cingulate gyrus and sulcus (Posterior dorsal part)','Cingulate gyrus (Posteroventral part*)']: m(n, 5513, approx='sulcus')
m('Cingulate sulcus (Marginal part*)', 5478); m('Inferior occipital gyrus and sulcus*', 5482, approx='parcel'); m('Lateral occipital gyrus (Middle occipital gyrus*)', 5482)
m('Insula (Subcentral gyrus and ant. and post. sulci*)', 5468, approx='parcel'); m('Lat_Fis-ant-Horizont', 5449); m('Lat_Fis-ant-Vertical', 5451); m('Lat_Fis-post', 5474)
m('Medial occipitotemporal gyrus (Parahippocampal*)', 5515); m('Occipitotemporal sulcus (Lateral part*)', 5498); m('Orbital gyri (Frontomarginal gyrus and sulcus*)', 5464, approx='parcel')
m('Orbital sulci (H-shaped orbital sulci*)', 5465); m('Orbital sulci (Lateral Orbital sulcus*)', 5465); m('Paracentral gyrus and sulcus*', 5466, approx='sulcus'); m('Posterior transverse collateral sulcus', 5442)
m('Precentral sulcus (Superior part)*', 5457); m('Precentral sulcus (inferior part)*', 5457); m('Straight gyrus (Gyrus rectus)', 5462); m('Superior temporal gyrus (Lateral part)', 5489)
m('Anterior occipital sulcus*', 5480, approx='parcel'); m('Sulcus interm_prim-Jensen', 5471, approx='parcel'); m('Transverse frontopolar gyrus and sulcus*', 5419, approx='parcel')
m("Central canal'", 6127); m('Intermediomedial nucleus', 6072, approx='parcel')
for n in ['Middle cerebral artery (M1-segment)','Middle cerebral artery (M3 segment)','Middle cerebral artery (M3-segment)','Artery of central sulcus']: m(n, 4509)
m('Insular branches of middle cerebral artery (M2-segment)', 4512); m('Insular branches of middle cerebral artery (M2)', 4512)
for n in ['Anterior temporal branch','Posterior temporal branch','Temporo-occipital branch']: m(n, 4513)
for n in ['Prefrontal artery','Artery of precentral sulcus']: m(n, 4514)
m('Lateral frontobasal artery', 4511)
for n in ['Branch to angular gyrus','Posterior parietal artery','Postcentral arterial branch']: m(n, 4515)
for n in ['Distal lateral striate branches','Proximal lateral striate branches']: m(n, 4510)
m('Left renal artery', 4269, side='L'); m('Right renal artery', 4269, side='R'); m('Intrarenal arteries of left kidney', 4280, side='L'); m('Intrarenal arteries of right kidney', 4280, side='R')
m('Left testicular artery', 4288, side='L'); m('Right testicular artery', 4288, side='R'); m('Middle genicular artery', 4702); m('Posterior lateral nasal branches of sphenopalatine artery.', 4461)
m('Inferior vena cava (abdominal part)', 4991); m('Inferior vena cava (thoracic part)', 4991); m('Left subclavian vein', 4953, side='L'); m('Right subclavian vein', 4953, side='R')
m('Left subclavian artery', 4537, side='L'); m('Right subclavian artery', 4537, side='R')
m('Anterior meniscotibial ligament (Lateral meniscus)', 1901); m('Posterior meniscotibial ligament (Lateral meniscus)', 1901); m('Anterior meniscotibial ligament (Medial meniscus)', 1902); m('Posterior meniscotibial ligament (Medial meniscus)', 1902)
CAP = [('acromioclavicular joint','articulationis acromioclavicularis','da articulação acromioclavicular'),('elbow joint','articulationis cubiti','da articulação do cotovelo'),('glenohumeral joint','articulationis glenohumeralis','da articulação do ombro'),('hip joint','articulationis coxae','da articulação do quadril'),('interphalangeal joint of great toe','articulationis interphalangeae hallucis','da articulação interfalângica do hálux'),('knee joint','articulationis genus','da articulação do joelho'),('radiocarpal joint','articulationis radiocarpeae','da articulação radiocarpal'),('sternoclavicular joint','articulationis sternoclavicularis','da articulação esternoclavicular'),('superior tibiofibular joint','articulationis tibiofibularis superioris','da articulação tibiofibular superior'),('temporomandibular joint','articulationis temporomandibularis','da articulação temporomandibular')]
for e,l,p in CAP: m(f'Articular capsule of {e}', 1536, en=f'Articular capsule of {e}', la=f'Capsula articularis {l}', pt=f'Cápsula articular {p}', num=e, derived=True)
CAPS = [('distal interphalangeal joints','articulationum interphalangearum distalium manus','das articulações interfalângicas distais da mão'),('distal interphalangeal joints of foot','articulationum interphalangearum distalium pedis','das articulações interfalângicas distais do pé'),('metacarpophalangeal joints','articulationum metacarpophalangearum','das articulações metacarpofalângicas'),('metatarsophalangeal joints','articulationum metatarsophalangearum','das articulações metatarsofalângicas'),('proximal interphalangeal joints','articulationum interphalangearum proximalium manus','das articulações interfalângicas proximais da mão'),('proximal interphalangeal joints of foot','articulationum interphalangearum proximalium pedis','das articulações interfalângicas proximais do pé')]
for e,l,p in CAPS: m(f'Articular capsules of {e}', 1536, en=f'Articular capsules of {e}' + (' of hand' if 'interphal' in e and 'foot' not in e else ''), la=f'Capsulae articulares {l}', pt=f'Cápsulas articulares {p}', num=e, derived=True)
m('Sacrococcygeal symphysis', 1688); m('Left lobe of thymus', 5153, en='Left lobe of thymus', la='Lobus sinister thymi', pt='Lobo esquerdo do timo', num='L', derived=True); m('Right lobe of thymus', 5153, en='Right lobe of thymus', la='Lobus dexter thymi', pt='Lobo direito do timo', num='R', derived=True)
m('Tendon of extensor digitorum longus', 2645); m('Interscapular region', 264, approx='parcel'); m('Nail plate (foot)', 7066, num='foot', en='Nail plates of foot', la='Laminae unguium pedis', pt='Lâminas ungueais do pé', derived=True); m('Perionyx (foot)', 7071, num='foot', en='Perionyx of toes', la='Perionyx digitorum pedis', pt='Perioníquio dos dedos do pé', derived=True)
# this mesh runs in front of the interosseous membrane beside the anterior interosseous nerve
m('Posterior interosseous artery', 4662)
S, issues = {}, []
for k, r in C.items():
    l = layers.classify(k, r)
    if not l: continue
    n = r['name']; o = M.get(n)
    if 'ronch' in n: l = 'respiratory'
    if 'brachial plexus' in n: l = 'nerve'
    if o is None:
        h = sorted(set(idx.get(norm(n), []))); ids = [i for _, i in h]
        t2 = [i for i in r['ta2'] if str(i) in O]
        best = next((i for i in ids if i in t2), ids[0] if ids else (t2[0] if t2 else None))
        if best is None: issues.append(('none', l, n)); continue
        if not ids: issues.append(('name-differs', l, n, best, O[str(best)]['uk']))
        elif len(set(ids)) > 1 and best not in t2: issues.append(('ambiguous', l, n, ids))
        o = dict(ta2=best)
    if o['ta2'] is None: issues.append(('no-TA2', l, n)); continue
    key = f"{o['ta2']}{'/'+o['num'] if o.get('num') else ''}"
    s = S.setdefault(key, dict(ta2=o['ta2'], num=o.get('num'), derived=bool(o.get('derived')), approx=None, layer=l, over={x:o[x] for x in ('en','la','pt') if x in o}, meshes=[], models=[], paths=[]))
    if o.get('approx'): s['approx'] = o['approx']
    if s['layer'] != l: issues.append(('layer-mix', s['layer'], l, n, key))
    s['models'].append(n); s['paths'].append(r['path'])
    for mn in r['meshes']:
        sd = o.get('side') or (re.search(r'\.([lr])(\.\d+)?$', mn) or [None,'M'])[1].upper()
        s['meshes'].append([r['file'], mn, sd])
json.dump(S, open('work/master.json','w'), ensure_ascii=False)
print(len(S), 'structures;', sum(len(s['meshes']) for s in S.values()), 'meshes')
for i in issues: print(*i, sep=' | ')
