import json,subprocess as sp,hashlib,re
from pathlib import Path
ff='../../../tmp/vtools/node_modules/@ffmpeg-installer/win32-x64/ffmpeg.exe'
fp='../../../tmp/vtools/node_modules/@ffprobe-installer/win32-x64/ffprobe.exe'
out={}
for suffix in ('','_Small'):
 a='../VentureLens_Video_Abstract'+suffix+'.mp4'
 b='../VentureLens_Bright'+suffix+'.mp4'
 def digest(f):return hashlib.sha256(sp.check_output([ff,'-v','error','-i',f,'-map','0:v','-c','copy','-f','h264','-'])).hexdigest()
 assert digest(a)==digest(b)
 d=json.loads(sp.check_output([fp,'-v','error','-of','json','-show_entries','stream=codec_name,width,height,nb_frames,duration',b]))
 log=sp.run([ff,'-hide_banner','-nostats','-xerror','-i',b,'-vn','-af','volumedetect,silencedetect=n=-50dB:d=1.5','-f','null','-'],stderr=sp.PIPE,check=True).stderr.decode(errors='replace')
 d.update(video_stream_unchanged=True,levels=re.findall('(?:mean|max)_volume: [^\\r\\n]+',log),silence=log.count('silence_start'))
 out[b]=d
print(out)
Path('../bright_verification.json').write_text(json.dumps(out,indent=2))
