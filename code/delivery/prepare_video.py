"""Copy authored assets and export the authored subtitles to SRT and JSON."""
from pathlib import Path
import json
import re
import shutil

ROOT=Path(__file__).resolve().parents[2]
VIDEO=ROOT/'code/delivery/video'

def main():
    public=VIDEO/'public';public.mkdir(exist_ok=True)
    for filename in ['ui_company.jpg','venturelens_music.mp3']:
        source=ROOT/'deliverables/source'/filename
        if source.exists():shutil.copy2(source,public/filename)
    facts=json.loads((ROOT/'deliverables/source/facts.json').read_text(encoding='utf-8'))
    (VIDEO/'src/facts.ts').write_text('export const facts = '+json.dumps(facts,ensure_ascii=False,allow_nan=False)+' as const;\n',encoding='utf-8')
    source=(VIDEO/'src/Video.tsx').read_text(encoding='utf-8')
    scenes=re.findall(r'<Scene\s+name="([^"]+)"\s+from=\{([\d.]+) \* fps\}\s+durationInFrames=\{([\d.]+) \* fps\}\s+step=\{(\d+)\}\s+kind="([^"]+)"\s+title="([^"]+)"\s+subtitle="([^"]+)"',source)
    assert len(scenes)==20, f'Expected 20 authored scenes, got {len(scenes)}'
    captions=[];story=[];srt=[]
    def stamp(ms):
        h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
        return f'{h:02}:{m:02}:{s:02},{ms:03}'
    for i,(name,start,duration,step,kind,title,subtitle) in enumerate(scenes):
        a=int(float(start)*1000)+350;b=int((float(start)+float(duration))*1000)-250
        captions.append({'text':subtitle,'startMs':a,'endMs':b,'timestampMs':None,'confidence':None})
        story.append({'scene':int(step),'start_seconds':float(start),'duration_seconds':float(duration),'title':title,'subtitle':subtitle,'graphic':kind})
        srt.append(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{subtitle}\n')
    (ROOT/'deliverables/VentureLens_Project_Video.srt').write_text('\n'.join(srt),encoding='utf-8')
    (ROOT/'deliverables/source/captions.json').write_text(json.dumps(captions,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'deliverables/source/video_storyboard.json').write_text(json.dumps(story,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'scenes':len(scenes),'seconds':150,'subtitles':len(captions),'voices':0}))

if __name__=='__main__':main()
