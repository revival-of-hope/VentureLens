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
chapters=Path('script.txt').read_text(encoding='utf-8-sig').strip().splitlines()
cuts=[0,18,40,65,90,112,147,175,200,235,255]
names='从年报到模型 公开披露 样本筛选 企业点云 GoSun企业研究 营收回归 盈利概率 情景实验 留出检验 研究边界'.split()
voice=np.zeros(255*rate,np.float32)
cues=[];i=0;md=[]
for k,chapter in enumerate(chapters):
 lines=chapter.split('|');clips=[]
 for line in lines:
  a=decode(f'local/{i:02}.wav');i+=1
  ix=np.flatnonzero(abs(a)>.002)
  a=a[max(0,ix[0]-960):ix[-1]+1200]
  clips.append(a)
 t=cuts[k]+.21
 length=cuts[k+1]-t-(1.65 if k==9 else .31)-.14*(len(lines)-1)
 ratio=sum(map(len,clips))/rate/length
 print(k,len(chapter),round(ratio,3))
 md.append('## '+clock(t)[3:8]+'  '+names[k]+'\n\n'+chapter.replace('|',''))
 for num,(line,a) in enumerate(zip(lines,clips)):
  a=np.frombuffer(run(['-f','f32le','-ar','24000','-ac','1','-i','-','-af',f'atempo={ratio}','-f','f32le','-'],a.tobytes()),'<f4')
  n=round(rate*t);voice[n:n+len(a)]=a*(.13/(np.sqrt(np.mean(a*a))+.0001))
  stop=t+len(a)/rate
  if len(line)>22:
   pos=min([j+1 for j,l in enumerate(line[:-1]) if l in '，、'] or [len(line)//2],key=lambda j:abs(j-len(line)/2));line=line[:pos]+'\n'+line[pos:]
  cues.append([t,stop+.075,line]);t=stop+.14
 assert t-.14<cuts[k+1]
Path('../VentureLens_Narration.md').write_text('# VentureLens · 中文旁白\n\n'+'\n\n'.join(md),encoding='utf8')
Path('cues.json').write_text(json.dumps(cues,ensure_ascii=False),encoding='utf8')
Path('../VentureLens_Subtitles.srt').write_text(''.join(f'{j+1}\n{clock(a)} --> {clock(b)}\n{s}\n\n' for j,(a,b,s) in enumerate(cues)),encoding='utf-8-sig')
music=decode(next(Path('.').glob('music*.wav')))
music=music/np.std(music)
bed=np.zeros_like(voice)
for start in [0,62,123,175]:
 s=start*rate;env=np.minimum(1,np.minimum(np.arange(len(music)),np.arange(len(music))[::-1])/(rate*7))
 bed[s:s+len(music)]+=music*env
for start in [18,65,112,147,175,200]:
 u=np.arange(12000)/rate;bed[start*rate:start*rate+12000]+=np.sin(2*np.pi*740*u)*np.exp(-12*u)*2
shifted=np.frombuffer(run(['-f','f32le','-ar','24000','-ac','1','-i','-','-af','asetrate=20800,aresample=24000,atempo=1.153846','-f','f32le','-'],voice.tobytes()),'<f4')
voice=np.pad(shifted,(0,max(0,len(voice)-len(shifted))))[:len(voice)]
wavfile.write('mix.wav',rate,(np.tanh(voice*1.48+bed*.024)*30400).astype('int16'))


