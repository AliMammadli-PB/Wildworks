"""Render local speech and wind/rain loops. Requires numpy and espeakng-loader."""
import ctypes as c, wave, random
from pathlib import Path
import espeakng_loader as loader
import numpy as np
out = Path(__file__).resolve().parents[1]/'Art/genesis'
lib = c.CDLL(loader.get_library_path())
rate=lib.espeak_Initialize(2,0,loader.get_data_path().encode(),0)
assert rate>0 and lib.espeak_SetVoiceByName(b'az')==0
samples=[]
@c.CFUNCTYPE(c.c_int,c.POINTER(c.c_short),c.c_int,c.c_void_p)
def callback(buf,n,event):
    if n: samples.append(c.string_at(buf,n*2))
    return 0
lib.espeak_SetSynthCallback(callback)
lib.espeak_SetParameter(1,143,0)
line='Əgər bu qeydi eşidirsənsə, müşahidə stansiyası hələ də işləyir. Atmosferdəki dəyişiklik təbii deyil. Biz onu dayandıra biləcək sistemi qurmuşduq. Amma Cenesisi işə salmağa vaxtımız çatmadı.'
msg=line.encode()
lib.espeak_Synth(msg,len(msg)+1,0,1,0,1, None,None)
lib.espeak_Synchronize()
def save(name,signal):
    with wave.open(str(out/(name+'.wav')),'wb') as w:
        w.setparams((1,2,rate,0,'NONE','NONE'))
        w.writeframes(np.clip(signal,-32000,32000).astype('<i2').tobytes())
rng=np.random.default_rng(81)
voice=np.frombuffer(b''.join(samples),dtype='<i2').astype(float)
print(len(voice)/rate)
def smooth(x,n):return np.convolve(x,np.ones(n)/n,'same')
save('StationAZ',np.tanh((smooth(voice,4)-smooth(voice,72))/6000)*24000+rng.normal(0,190,len(voice)))
x=rng.normal(0,1,rate*7)
save('Rain',smooth(x,4)*3600+smooth(x,120)*12000)
save('Wind',smooth(x,170)*15000*(1+.45*np.sin(np.arange(len(x))*6.283/len(x))))
t=np.arange(rate*3)/(3*rate)
save('Breath',smooth(x[:len(t)],18)*3500*np.sin(2*np.pi*t)**2)
