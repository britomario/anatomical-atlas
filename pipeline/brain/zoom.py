import sys; sys.path.insert(0,'brain'); from parity import *; from PIL import ImageDraw; import time
t=time.time(); names=sorted({re.sub(r'\.(l|r)$','',a[1]) for a in raw() if a[0].startswith('Nerv')})
CX=[x for x in names if re.search(r'gyr|sulc|lobul|cuneus|insula|pole|plane',x,re.I) and not re.search(r'quadrang|semilun|vermis|central lob|biventral|gracile|floccul',x,re.I)]
CB=[x for x in names if re.search(r'quadrang|semilun|vermis|central lobule|biventral|gracile lob|lingula|culmen|declive|tonsil of c|^flocculus',x,re.I)]
order=[('cortex',CX,(207,167,155)),('white',['White matter of telencephalon'],(240,232,214)),('cb',CB,(194,154,147)),('mid',['Midbrain','Superior colliculus','Inferior colliculus'],(217,194,171)),('pons',['Pons'],(205,180,150)),('med',['Medulla oblongata'],(190,165,140)),('bp',['Base of peduncle'],(230,210,160)),('scp',['Superior cerebellar peduncle'],(250,220,120)),('cc',['Corpus callosum'],(255,250,190)),('cau',['Caudate nucleus'],(150,90,170)),('ic',['Lentiform nucleus'],(120,220,220)),('put',['Putamen'],(110,60,140)),('gp',['Globus pallidus'],(230,120,170)),('th',['Thalamus'],(240,140,60)),('hy',['Hypothalamus'],(200,60,60)),('hip',['Hippocampus'],(60,150,60)),('amy',['Amygdaloid body'],(20,90,40)),('fx',['Fornix'],(255,210,0)),('ac',['Anterior commissure'],(255,120,0)),('hc',['Hippocampal commissure'],(180,140,0)),('sp',['Septum pellucidum'],(120,200,170)),('lv',['Lateral ventricle'],(60,120,230)),('v3',['Third ventricle'],(20,60,200)),('aq',['Aqueduct of midbrain'],(0,200,255)),('v4',['Fourth ventricle'],(90,170,255)),('cp',['Choroid plexus'],(230,20,40)),('pin',['Pineal gland'],(0,0,0)),('rn',['Red nucleus'],(150,0,0)),('st',['Stria terminalis'],(120,120,0)),('ot',['Optic tract','Optic chiasm'],(255,150,150)),('mb',['Mamillary body'],(90,30,30)),('gen',['Lateral geniculate body','Medial geniculate body'],(255,90,200))]
A=np.zeros(n[::-1],np.uint8)
for i,(k,L,_) in enumerate(order,1): U=fill(L); A[U]=i; print(k,round(float(U.sum()*h**3),2),end='; ')
np.savez_compressed('brain/labels.npz',A=A,lo=lo,h=h,keys=[k for k,_,_ in order]); C=np.array([(250,250,252)]+[c for _,_,c in order],np.uint8); print('s',round(time.time()-t))
def cor(z,x=(-6.6,.4),y=(157.5,166.5),s=5):
    a=A[int(round((z-lo[2])/h)),int((y[0]-lo[1])/h):int((y[1]-lo[1])/h),int((x[0]-lo[0])/h):int((x[1]-lo[0])/h)]; I=Image.fromarray(C[a][::-1]).resize((a.shape[1]*s//1,a.shape[0]*s),0); d=ImageDraw.Draw(I); d.text((5,5),f'z={z}',fill=(0,0,0))
    for v in range(int(x[0]),1): p=(v-x[0])/h*s; d.line([(p,0),(p,6)],fill=(0,0,0)); d.text((p+2,8),str(v),fill=(0,0,0))
    for v in range(int(y[0])+1,int(y[1])+1): p=(y[1]-v)/h*s; d.line([(0,p),(6,p)],fill=(0,0,0)); d.text((8,p-5),str(v),fill=(0,0,0))
    return I
def sheet(I,c,fn,k=1):
    w,H=I[0].size; R=Image.new('RGB',(w*c,H*((len(I)+c-1)//c)),(255,255,255)); [R.paste(i,((j%c)*w,(j//c)*H)) for j,i in enumerate(I)]; R.resize((int(R.width*k),int(R.height*k))).save(fn)
sheet([cor(z) for z in (3.4,2.4,1.4,.4)],2,'brain/z1.png',.95); sheet([cor(z) for z in (-.4,-1.2,-2.2,-3.6)],2,'brain/z2.png',.95)
