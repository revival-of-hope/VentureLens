from pathlib import Path
import subprocess as sp, numpy as np,json,shutil,sys
from scipy.io import wavfile
ff=shutil.which('ffmpeg') or '../../../tmp/vtools/node_modules/@ffmpeg-installer/win32-x64/ffmpeg.exe'
def run(args,buf=None):
 return sp.run([ff,'-v','error']+args,input=buf,stdout=sp.PIPE,check=True).stdout
rate=24000
def decode(f):
 return np.frombuffer(run(['-i',str(f),'-ar',str(rate),'-ac','1','-f','f32le','-']),'<f4')
def clock(t):
 m,s=divmod(round(t*1000),60000)
 return f'00:{m:02}:{s//1000:02},{s%1000:03}'

from concurrent.futures import ThreadPoolExecutor
edge='xiaoxiao' in sys.argv
cues=json.loads(Path('cues.json').read_text(encoding='utf8'))
def render(pair):
 i,(start,end,line)=pair
 path=f'xiaoxiao/{i:02}.mp3' if edge else f'expressive/{i:02}.wav'
 a=decode(path)
 ix=np.flatnonzero(abs(a)>.002)
 a=a[max(0,ix[0]-720):ix[-1]+840]
 n=int((end-start-.04)*rate)
 pitch=1.025 if '？' in line else (1.005 if i%3 else 1.015)
 ratio=max(.83,len(a)/(n*pitch))
 buf=run(['-f','f32le','-ar','24000','-ac','1','-i','-','-af',f'asetrate={round(24000*pitch)},aresample=24000,atempo={ratio},highpass=f=75','-f','f32le','-'],a.tobytes())
 a=np.frombuffer(buf,'<f4').copy()
 assert len(a)<=n+1200,(i,len(a)-n)
 a[-240:]*=np.linspace(1,0,240)
 return round(start*rate),a*.13/(np.sqrt(np.mean(a*a))+.00001)
voice=np.zeros(255*rate,np.float32)
with ThreadPoolExecutor(5) as pool:
 for n,a in pool.map(render,enumerate(cues)):
  voice[n:n+len(a)]=a
music=decode(next(Path('.').glob('music*.wav')))
music=music/np.std(music)
bed=np.zeros_like(voice)
for start in [0,62,123,175]:
 s=start*rate;env=np.minimum(1,np.minimum(np.arange(len(music)),np.arange(len(music))[::-1])/(rate*7))
 bed[s:s+len(music)]+=music*env
for start in [18,65,112,147,175,200]:
 u=np.arange(12000)/rate;bed[start*rate:start*rate+12000]+=np.sin(2*np.pi*740*u)*np.exp(-12*u)*2

wavfile.write('bright_mix.wav',rate,(np.tanh(voice*1.45+bed*.021)*30000).astype('int16'))
for suffix in ['','_Small']:
 src='../VentureLens_Video_Abstract'+suffix+'.mp4'
 dst='../VentureLens_Bright'+suffix+'.mp4'
 run(['-y','-i',src,'-i','bright_mix.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-ar','48000','-b:a','160k' if not suffix else '112k','-movflags','+faststart',dst])

