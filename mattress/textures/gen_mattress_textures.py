import numpy as np
from PIL import Image
rng=np.random.default_rng(11)
N=1024
def pnoise(n,scale):
    f=np.fft.fftfreq(n)[:,None]**2+np.fft.fftfreq(n)[None,:]**2
    spec=(rng.normal(size=(n,n))+1j*rng.normal(size=(n,n)))*np.exp(-f*(scale**2))
    x=np.real(np.fft.ifft2(spec)); return (x-x.min())/(x.max()-x.min())
def blur(a,s):
    f=np.fft.fftfreq(a.shape[0])[:,None]**2+np.fft.fftfreq(a.shape[1])[None,:]**2
    return np.real(np.fft.ifft2(np.fft.fft2(a)*np.exp(-2*np.pi**2*s*s*f)))
def normal(h,strength):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*0.5*strength; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*0.5*strength
    n=np.dstack([-dx,dy,np.ones_like(h)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
    return Image.fromarray(((n*0.5+0.5)*255).astype(np.uint8))
def save(name,col,h,strength):
    Image.fromarray(np.clip(col*255,0,255).astype(np.uint8)).save(name+'_color.png')
    hh=(h-h.min())/(h.max()-h.min()); Image.fromarray((hh*255).astype(np.uint8)).save(name+'_bump.png')
    normal(hh,strength).save(name+'_normal.png')
def hexcol(s): s=s.lstrip('#'); return np.array([int(s[i:i+2],16) for i in (0,2,4)])/255.
yy,xx=np.mgrid[0:N,0:N].astype(float)

# 1. topvlak: zacht gebreid wit met fijne perforatie-gaatjes in steenverband (tegel 24 mm, pitch 3 mm)
p=N/8; row=np.floor(yy/(p/2)); xo=xx+(row%2)*p/2
u=(xo%p)/p-0.5; v=(yy%(p/2))/(p/2)-0.5
r=np.sqrt((u/0.10)**2+(v/0.20)**2)
hole=np.clip(1.6-r*1.1,0,1)**1.2
knit=pnoise(N,2.2)*0.5+pnoise(N,7)*0.3+pnoise(N,60)*0.2
h=1-hole*0.9+knit*0.12; h=blur(h,0.9)
base=hexcol('F1EEE7'); dk=hexcol('7A7266')
col=base[None,None,:]*(1-hole[...,None]*0.75)+dk[None,None,:]*hole[...,None]*0.75
col*=(0.975+0.04*knit)[...,None]
save('mb_top_knit',col,h,10)

# 2. zijband: diagonale pique-ribbels met rijen kleine gaatjes (tegel 30 mm), grijs
q=N/10
t=((xx+yy)%q)/q
s=((xx-yy)%(q/2))/(q/2)
rib=np.sin(t*2*np.pi)*0.5+0.5
holes=np.clip(1.3-np.sqrt(((t-0.5)/0.11)**2+((s-0.5)/0.24)**2),0,1)
knit=pnoise(N,2)*0.6+pnoise(N,40)*0.4
h=rib*0.6-holes*0.8+knit*0.15; h=blur(h,1.0)
base=hexcol('4F5A6E'); lt=hexcol('74809A'); dk=hexcol('323A4A')
col=base[None,None,:]*(1-rib[...,None]*0.5)+lt[None,None,:]*rib[...,None]*0.5
col=col*(1-holes[...,None]*0.6)+dk[None,None,:]*holes[...,None]*0.6
col*=(0.95+0.08*knit)[...,None]
save('mb_side_3dknit',col,h,10)

# 3. piping: gedraaid koord (tegel 8 mm)
t=((xx*1.0+yy*1.6)%64)/64; tw=np.sin(t*2*np.pi); tw=np.sign(tw)*np.abs(tw)**0.6*0.5+0.5
h=blur(tw+pnoise(N,2)*0.15,1.2); col=hexcol('F4F2ED')[None,None,:]*(0.86+0.14*tw[...,None])
save('mb_piping_twist',col,h,6)
