import sherpa_onnx as sh,numpy as np
from scipy.io import wavfile
from pathlib import Path
import json,sys
out=Path('bright');out.mkdir(exist_ok=True)
m=Path('../../../tmp/vits-melo-tts-zh_en')
config=sh.OfflineTtsVitsModelConfig(model=str(next(m.glob('*.onnx'))),lexicon=str(m/'lexicon.txt'),tokens=str(m/'tokens.txt'),noise_scale=.62,noise_scale_w=.65)
tts=sh.OfflineTts(sh.OfflineTtsConfig(model=sh.OfflineTtsModelConfig(vits=config,num_threads=4)))
for i,(start,end,line) in enumerate(json.loads(Path('cues.json').read_text('utf8'))):
 f=out/f'{i:02}.wav'
 if f.exists():continue
 s=line.replace('\n','').replace('VentureLens','Venture Lens').replace('GoSun','Go Sun')
 a=tts.generate(s,sid=0,speed=1.04 if '？' in s else 1.08)
 x=np.array(a.samples)
 assert len(x)>a.sample_rate*.45
 wavfile.write(f,a.sample_rate,(np.clip(x,-1,1)*32000).astype('int16'))
 print(i,round(len(x)/a.sample_rate,2),flush=True)
