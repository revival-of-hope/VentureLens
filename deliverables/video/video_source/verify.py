import json,subprocess as sp,re,shutil,hashlib
from pathlib import Path
from PIL import Image
from render import ff,shots,chap,names,cues
probe=shutil.which('ffprobe') or '../../../tmp/vtools/node_modules/@ffprobe-installer/win32-x64/ffprobe.exe'
meta={'source_commit':'4795981','tts':'Microsoft Kangkang (offline SAPI)','music':'Sound instrumental, 80s, crossfaded','website':'Streamlit 1920x1080 + Plotly WebGL frame sequence and selected UI states','geometry':'Perspective projection of frozen model grids and observations, software renderer','cues':len(cues),'model_reproduction':'data.py: both test predictions checked with np.allclose; 226 each','GoSun':{'original':[938878.69,0.15797048],'scenario':[1336671.33,0.42857118]},'files':{}}
for suffix,w in [('',1920),('_Small',1280)]:
 f=Path('../VentureLens_Video_Abstract'+suffix+'.mp4')
 data=json.loads(sp.check_output([probe,'-v','error','-show_streams','-show_format','-of','json',str(f)]))
 v,a=data['streams'][:2];duration=float(data['format']['duration'])
 assert v['width']==w and v['height']==w*9//16 and v['r_frame_rate']=='30/1' and v['codec_name']=='h264' and a['codec_name']=='aac' and int(v['nb_frames'])==7650 and 254.9<=duration<255.2
 cmd=[ff,'-hide_banner','-nostats','-xerror','-i',str(f),'-vf','scale=160:90,blackdetect=d=0.15:pix_th=0.04,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=luma.log','-af','silencedetect=n=-50dB:d=1.5,volumedetect','-f','null','-']
 log=sp.run(cmd,stderr=sp.PIPE,check=True).stderr.decode(errors='replace')
 luma=list(map(float,re.findall('YAVG=([0-9.]+)',Path('luma.log').read_text())))
 assert len(luma)==7650
 meta['files'][f.name]=dict(size=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),duration=duration,video=[w,v['height'],v['r_frame_rate'],v['codec_name']],audio=[a['codec_name'],a['sample_rate']],decoded_frames=len(luma),luma_range=[min(luma),max(luma)],black_intervals=log.count('black_start:'),silence_over_1_5s=log.count('silence_start:'),audio_levels=re.findall(r'(?:mean|max)_volume: [^\r\n]+',log))
 if suffix=='': 
  Path('proof').mkdir(exist_ok=True)
  for i,t in enumerate([6,27,51,72,102,126,138,161,193,212,225,232,250]):
   sp.run([ff,'-loglevel','error','-y','-ss',str(t),'-i',str(f),'-frames:v','1','-vf','scale=960:540',f'proof/{i:02}.png'],check=True)
 print(f,meta['files'][f.name],flush=True)
Path('../verification.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False),encoding='utf8')

