"""Official Latin/English plus curated Portuguese names. Output: work/names.json (by master key)."""
import json, re, glob
S=json.load(open('work/master.json')); O=json.load(open('work/ta2_official.json')); P={}; F={}
for line in open('raw/ta2/TA2.csv',encoding='utf-8-sig'):
    f=line.strip().strip('"').split(';')
    if f[0].isdigit(): P[f[0]]=re.sub(r'\s+',' ',f[5]).strip() if len(f)>5 else ''
for g in glob.glob('names/pt_*.txt'):
    for l in open(g):
        if '|' in l: i,t=l.rstrip('\n').split('|',1); F[i]=t.strip()
F.update({'5480':'Lobo occipital','5471':'Lóbulo parietal inferior','5419':'Polo frontal','6072':'Zona intermédia da medula espinal','264':'Regiões do dorso'})
def auto(t):
    t=re.sub(r'\bNódulos\b|\bNós\b|\bGânglios\b(?! do tronco)','Linfonodos',t); t=re.sub(r'\bNódulo\b(?! do verme)|\bNó\b','Linfonodo',t)
    t=t.replace('espinhal','espinal').replace('espinhais','espinais'); t=re.sub(r'óide(s?)\b',r'oide\1',t)
    t=re.sub(r'\bintra-renais','intrarrenais',t); t=t.replace('antero-inferior','anteroinferior'); return re.sub(r'(\w)\((B[IVX])',r'\1 (\2',t)
ROMAN={'6181':'I','6183':'II','6187':'III','6191':'IV','6192':'V','6283':'VI','6284':'VII','6307':'VIII','6320':'IX','6332':'X','6352':'XI','6357':'XII'}
low=lambda s: s if not s.isupper() and not re.match(r'^[A-Z]{3,}',s) else s[0]+s[1:].lower()
clean=lambda s: re.sub(r'\s*[♂♀]','',re.sub(r'-\s+','-',s)).strip()
out={}; vocab=set(w.lower() for r in O.values() for w in re.findall(r'\w+',r['la']+' '+r['uk']+' '+r['us']))
def syn(s):
    # the PDF columns split the first word of some synonyms ("Arteri a genus"): join it back when the result is a known word
    r=[]
    for t in s.split(';'):
        t=t.strip(); w=t.split(' ')
        while len(w)>1 and w[0].lower() not in vocab and (w[0]+w[1]).lower() in vocab: w=[w[0]+w[1]]+w[2:]
        if t: r.append(' '.join(w))
    return [x for x in r if all(q.lower() in vocab or not q.isalpha() or q[0].isupper() for q in x.split(' '))]
for k,s in S.items():
    i=str(s['ta2']); r=O[i]; v=s['over']
    en=clean(low(v.get('en') or r['uk'])); us=clean(low(v.get('en') or r['us'])); la=clean(low(v.get('la') or r['la'])); pt=v.get('pt') or F.get(i) or auto(P.get(i,''))
    if i in ROMAN and 'en' not in v: en+=f' ({ROMAN[i]})'; us+=f' ({ROMAN[i]})'; pt=re.sub(r'\s*\([IVX]+\)','',pt)+f' ({ROMAN[i]})'
    # liver segments and bronchi keep their conventional numbering in both languages
    n=re.search(r'\((B?[IVX+B]+)\)$',pt)
    if n and i not in ROMAN and i not in('3073',): en+=f' ({n[1]})'; us+=f' ({n[1]})'
    if i=='3073': en+=' (I)'; us+=' (I)'
    opt = la.startswith('(')
    out[k]=dict(ta2=s['ta2'],la=la.strip('()') if opt else la,en=en.strip('()') if opt else en,us=(us.strip('()') if opt else us) if us!=en else None,pt=pt.strip('()') if pt.startswith('(') else pt,inconstant=opt,derived=s['derived'],laSyn=[] if v else syn(r['laSyn']),enSyn=[] if v else syn(r['enSyn']),page=r['page'],part=r['part'])
json.dump(out,open('work/names.json','w'),ensure_ascii=False)
bad=[(k,o['en'],o['pt']) for k,o in out.items() if not o['pt'] or re.search(r'\b(longus|brevis|major|minor|of|the|muscle|Nodi|digitorum|carpi|dorsalis)\b|  |óide\b|espinhal',o['pt'])]
print(len(out),'names; suspicious:',bad)
print([ (o['la'],o['en'],o['pt']) for k,o in out.items() if k in('4022','6192','3073','3068','1168','2045','4288','2681','1118/IV','906/Upper medial incisor','3247')])
