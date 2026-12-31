"""The mesh that the source model calls "Lentiform nucleus" is the internal capsule (measured in brain/capsule.py). Gives it that name and the colour of white matter in the layer of the body."""
import gzip,json,struct,sys; sys.path.insert(0,'tools'); from layers import MAT
OUT=sys.argv[1]; man=json.load(open(f'{OUT}/manifest.json')); n=next(i for i,l in enumerate(man['layers']) if l['id']=='cns')
rows=[p for p in man['parts'] if p[2]==n and p[0]=='lentiform-nucleus']; assert [p[1] for p in rows]==['L','R'],'already renamed'
for file,lod,col in (('cns','hi',3),('cns.lo','lo',4)):
    raw=bytearray(gzip.decompress(open(f'{OUT}/{file}.bin','rb').read())); nv=struct.unpack_from('<I',raw)[0]; plane=12+8*nv   # header, six planes of positions and two of normals come before the materials
    for p in rows: a,c=p[col][:2]; s=slice(plane+a,plane+a+c); assert set(raw[s])=={MAT['nucleus']}; raw[s]=bytes([MAT['white']])*c
    gz=gzip.compress(bytes(raw),9,mtime=0); open(f'{OUT}/{file}.bin','wb').write(gz); man['layers'][n][lod]['bytes']=len(gz)
for p in rows: p[0]='internal-capsule'
json.dump(man,open(f'{OUT}/manifest.json','w'),ensure_ascii=False,separators=(',',':')); print('malhas renomeadas:',[(p[0],p[1]) for p in rows])
