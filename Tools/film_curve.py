"""Fits the engine's film curve (FilmSlope, FilmToe, FilmShoulder, FilmWhiteClip) to the look of the scenes' films, AgX with medium high contrast: grey steps through both.  python3 Tools/film_curve.py   (needs bpy, cv2, scipy)"""
import bpy,numpy as np
s=bpy.context.scene; ev=np.arange(-6,7.01,.5); x=.18*2**ev
im=bpy.data.images.new('g',len(x),4,float_buffer=True,alpha=False); px=np.ones((4,len(x),4),np.float32); px[...,:3]=x[None,:,None]; im.colorspace_settings.name='Linear Rec.709' if 'Linear Rec.709' in [i.name for i in im.bl_rna.properties] else im.colorspace_settings.name; im.pixels.foreach_set(px.ravel())
s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'; s.render.image_settings.file_format='PNG'; s.render.image_settings.color_depth='16'; im.save_render('/tmp/agx.png',scene=s)
import cv2; q=cv2.imread('/tmp/agx.png',-1)[0,:,0]/65535.; print(im.colorspace_settings.name)
def ue(x,Slope=.88,Toe=.55,Sh=.26,Bc=0.,Wc=.04):
    Ts=1+Bc-Toe; Ss=1+Wc-Sh; bt=(.18+Bc)/Ts-1; Tm=np.log10(.18)-.5*np.log((1+bt)/(1-bt))*(Ts/Slope); St=(1-Toe)/Slope-Tm; Sm=Sh/Slope-St; L=np.log10(x)
    straight=Slope*(L+St); toe=-Bc+2*Ts/(1+np.exp(-2*Slope/Ts*(L-Tm))); sh=1+Wc-2*Ss/(1+np.exp(2*Slope/Ss*(L-Sm)))
    toe=np.where(L<Tm,toe,straight); sh=np.where(L>Sm,sh,straight); t=np.clip((L-Tm)/(Sm-Tm),0,1); t=1-t if Sm<Tm else t; t=(3-2*t)*t*t; return toe+(sh-toe)*t
srgb=lambda v:np.where(v<=.0031308,12.92*v,1.055*np.clip(v,0,1)**(1/2.4)-.055)
print('EV   AgX  UE   ',)
C=[dict(),dict(Sh=.4),dict(Slope=.8,Sh=.5),dict(Slope=.8,Sh=.4,Wc=.0)]
for i,e in enumerate(ev): print(f'{e:5.1f} {q[i]:.3f} '+' '.join(f'{float(srgb(ue(x[i],**c))):.3f}' for c in C))
from scipy.optimize import minimize
sel=(ev>=-5)&(ev<=5.5)
def cost(p): 
    gain=2**p[4]; y=srgb(ue(x*gain,p[0],p[1],p[2],0,p[3])); return ((y-q)[sel]**2).sum() if .2<p[0]<1.5 and .0<=p[1]<=.79 and 0<=p[2]<=.95 and 0<=p[3]<=.3 else 9
best=min((minimize(cost,[a,b,c,.04,g],method='Nelder-Mead',options=dict(maxiter=4000)) for a in(.7,.88) for b in(.4,.55) for c in(.26,.5) for g in(0,.5)),key=lambda r:r.fun); print(best.x.round(3),best.fun)
print([(float(e),round(float(a),3),round(float(b),3)) for e,a,b in zip(ev,q,srgb(ue(x*2**best.x[4],*best.x[:3],0,best.x[3])))])
