import sys; sys.path.insert(0,'brain'); from parity import *; from PIL import ImageDraw
PAL=np.array([(250,250,252),(207,167,155),(240,232,214),(194,154,147),(217,194,171),(205,180,150),(190,165,140),(230,210,160),(250,220,120),(255,250,190),(150,90,170),(120,220,220),(110,60,140),(230,120,170),(240,140,60),(200,60,60),(60,150,60),(20,90,40),(255,210,0),(255,120,0),(180,140,0),(120,200,170),(60,120,230),(20,60,200),(0,200,255),(90,170,255),(230,20,40),(0,0,0),(150,0,0),(120,120,0),(255,150,150),(90,30,30),(255,90,200),(255,0,255),(0,160,120),(200,120,80),(140,140,150),(120,60,20),(30,200,90),(255,60,120),(100,200,20),(250,170,30)],np.uint8)
def ticks(I,x,y,s,t,step=1):
    d=ImageDraw.Draw(I); d.text((14,14),t,fill=(0,0,0))
    a,b=x; r=1 if b>a else -1
    for v in range(int(np.ceil(min(x))),int(max(x))+1,step): p=abs(v-a)/h*s; d.line([(p,0),(p,5)],fill=(0,0,0)); d.text((p+2,1),str(v),fill=(90,90,90))
    for v in range(int(np.ceil(y[0])),int(y[1])+1,step): p=(y[1]-v)/h*s; d.line([(0,p),(5,p)],fill=(0,0,0)); d.text((7,p-5),str(v),fill=(90,90,90))
    return I
ix=lambda v,a:int(round((v-lo[a])/h))
def sag(B,v,zr=(8.4,-10),y=(154,170),s=3):
    a=B[ix(zr[1],2):ix(zr[0],2),ix(y[0],1):ix(y[1],1),ix(v,0)].T[::-1,::-1]; return ticks(Image.fromarray(PAL[a]).resize((a.shape[1]*s,a.shape[0]*s),0),zr,y,s,f'x={v}')
def cor(B,v,x=(-6.6,.4),y=(157.5,166.5),s=4):
    a=B[ix(v,2),ix(y[0],1):ix(y[1],1),ix(x[0],0):ix(x[1],0)][::-1]; return ticks(Image.fromarray(PAL[a]).resize((a.shape[1]*s,a.shape[0]*s),0),x,y,s,f'z={v}')
def axi(B,v,x=(-7,.4),z=(-8,6),s=3):
    a=B[ix(z[0],2):ix(z[1],2),ix(v,1),ix(x[0],0):ix(x[1],0)][::-1]; return ticks(Image.fromarray(PAL[a]).resize((a.shape[1]*s,a.shape[0]*s),0),x,z,s,f'y={v}')
def sheet(I,c,fn,k=1):
    w=max(i.width for i in I); H=max(i.height for i in I); R=Image.new('RGB',(w*c,H*((len(I)+c-1)//c)),(255,255,255)); [R.paste(i,((j%c)*w,(j//c)*H)) for j,i in enumerate(I)]; R.resize((int(R.width*k),int(R.height*k))).save(fn)
