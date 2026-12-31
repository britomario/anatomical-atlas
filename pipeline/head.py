"""Third level of detail of the head: the same source meshes, prepared as in build.py but simplified far less.

Only what gains something that can be seen gets it: the muscles of the face and of the orbit, the vessels and nerves of
the face, the teeth, gums and nasal cartilages, and the front of the eye. The bones of the skull and the brain hardly change
and the skin has nothing more to give (measured in the delivery of v4.10). Run after final.py and skin.py.

usage: head.py <folder of the models>  ->  head.bin, head.json
"""
import sys,json; exec(open('tools/build.py').read().split("prep(1,1,'hi')")[0])
OUT=sys.argv[1]; MAN=json.load(open(f'{OUT}/manifest.json')); LAY=[l['id'] for l in MAN['layers']]; ROW={(r[0],r[1],LAY[r[2]]):r for r in MAN['parts'] if not LAY[r[2]].endswith('-in')}
lay=json.load(open('work/layer.json')); FACE={'skull','eye','mouth','nose'}
def error(i):
    """Simplification error in cm, or None for what keeps the published mesh."""
    l,r,n=lay[i],S[i]['regions'][0],S[i]['en']
    if r not in FACE: return None
    if n=='Palpebral part of orbicularis oculi': return None   # in the source the tarsus pokes through it
    if l in('muscle-s','muscle-d'): return .006
    if l=='digestive' or (l=='bone' and r in('mouth','nose')): return .006
    if l in('artery','vein','nerve') and n!='Central retinal artery': return .004
    if n=='Iris': return .0004
    if n in('Sclera','Cornea','Lens','Anterior chamber of eyeball','Lacrimal gland'): return .002
A=[]
for p in P:
    i=p['id']; l=S[i]['layer']; e=error(i)
    if e is None: continue
    ed,er,it,sm=Q[l]; assert e<er; row=ROW[(S[i]['slug'],p['side'],lay[i])]
    A.append(dict(row=row,v=p['v'],t=p['t'],m=p['m'],edge=ed,err=e,target=16,iters=it,smooth=sm,ao=AO.get(l,0)))
# in the order of the layers and, within each, of its own file: neighbours are drawn together
A.sort(key=lambda a:(a['row'][2],a['row'][3][2])); pack.run(A,'tools/meshprep','work/head'); info,ranges=pack.pack_layer(A,f'{OUT}/head.bin')
json.dump(dict(step=pack.STEP,origin=[round(x,4) for x in info['origin']],verts=info['verts'],indices=info['indices'],bytes=info['bytes'],parts=[[a['row'][0],a['row'][1],LAY[a['row'][2]],r] for a,r in zip(A,ranges)]),open(f'{OUT}/head.json','w'),separators=(',',':'))
print(len(A),'parts',sum(a['row'][3][3] for a in A)//3,'->',info['indices']//3,'triangles, KB',info['bytes']//1000)
