import numpy as np,wave
from pathlib import Path
out=Path(__file__).resolve().parents[1]/'Art/genesis/mining'
r=np.random.default_rng(814)
for k in ('water_step','rock_step','forge'):
 for i in range(3):
  t=np.arange(22050)/44100
  def noise(n):
   return np.convolve(r.normal(size=len(t)),np.ones(n)/np.sqrt(n),'same')
  def env(start,rate):
   a=np.maximum(0,t-start)
   return np.exp(-rate*a)*(1-np.exp(-1400*a))
  x=noise(90)*env(.003,26)*.45
  if k=='water_step':
   x*=.48
   x+=noise(15)*env(.015,14)*.31+noise(4)*env(.061,14)*.11
   for j in range(50):
    a=r.uniform(.01,.3)
    x+=.067*np.sin(6.283*r.uniform(420,2550)*(t-a)*(1+6*(t-a)))*env(a,85)
  elif k=='rock_step':
   x+=noise(6)*env(.006,65)*.18
   for j in range(15):x+=noise(2)*env(r.uniform(.02,.15),105)*.08
  else:
   x+=noise(4)*env(.005,92)
   for f in (440,1024,1760,3011,4100):x+=.18*np.sin(6.283*f*(1+i*.025)*t)*env(.005,11+f/400)
  with wave.open(str(out/(k+'_%03d.wav'%i)),'wb') as w:
   w.setparams((1,2,44100,0,'NONE',''))
   w.writeframes((x/max(abs(x))*17500).astype('<i2').tobytes())

