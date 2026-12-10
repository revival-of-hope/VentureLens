"""Acceptance checks for the actual PPT/PDF/MP4 and their frozen sources."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import xml.etree.ElementTree as ET
import zipfile
from pptx import Presentation

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'deliverables'

def run(args):
    return subprocess.run(args,cwd=ROOT,check=True,capture_output=True,text=True,encoding='utf-8',errors='replace')

def main():
    facts=json.loads((OUT/'source/facts.json').read_text(encoding='utf-8'))
    checked={}
    for name,expected in facts['source_sha256'].items():
        checked[name]=hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected
    assert all(checked.values()),checked
    data_bytes=sum(p.stat().st_size for p in (ROOT/'data').rglob('*') if p.is_file())
    assert data_bytes==facts['data_bytes']<10000000
    deck=OUT/'VentureLens_Defense_20slides.pptx'
    ppt=Presentation(deck);assert len(ppt.slides)==20
    assert abs(ppt.slide_width/ppt.slide_height-16/9)<.001
    text='\n'.join(s.text for slide in ppt.slides for s in slide.shapes if s.has_text_frame)
    assert '成员一' in text and '成员二' in text and '[姓名]' in text and '[学号]' in text
    assert '测试集' in text and '219' in text and '220' in text
    charts=sum(shape.has_chart for slide in ppt.slides for shape in slide.shapes)
    assert charts==5
    outside=[]
    for i,slide in enumerate(ppt.slides,1):
        for shape in slide.shapes:
            if shape.left< -1000 or shape.top< -1000 or shape.left+shape.width>ppt.slide_width+1000 or shape.top+shape.height>ppt.slide_height+1000:
                outside.append({'slide':i,'shape':shape.name})
    assert not outside,outside
    with zipfile.ZipFile(deck) as z:
        notes=[n for n in z.namelist() if re.fullmatch(r'ppt/notesSlides/notesSlide\d+\.xml',n)]
        assert len(notes)==20
    pdf=OUT/'VentureLens_Defense_20slides.pdf'
    pdf_info=run(['pdfinfo',str(pdf)]).stdout
    pages=int(re.search(r'Pages:\s+(\d+)',pdf_info).group(1));assert pages==20
    assert len(list((OUT/'ppt_preview/pdf').glob('slide-*.png')))==20
    video=OUT/'VentureLens_Project_Video.mp4'
    probe=json.loads(run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(video)]).stdout)
    v=[s for s in probe['streams'] if s['codec_type']=='video'];a=[s for s in probe['streams'] if s['codec_type']=='audio']
    assert len(v)==len(a)==1
    assert v[0]['codec_name']=='h264' and (v[0]['width'],v[0]['height'])==(1920,1080) and v[0]['r_frame_rate']=='30/1'
    assert int(v[0]['nb_frames'])==4500
    duration=float(probe['format']['duration']);assert abs(duration-150)<.05
    assert a[0]['codec_name']=='aac' and a[0]['channels']==2
    sound=run(['ffmpeg','-hide_banner','-nostats','-i',str(video),'-map','0:a:0','-af','loudnorm=I=-18:TP=-1.5:LRA=8:print_format=json','-f','null','-']).stderr
    loudness=json.loads(re.search(r'\{\s*"input_i".*?\}',sound,re.S).group(0))
    assert -20<float(loudness['input_i'])<-16 and float(loudness['input_tp'])<0
    run(['ffmpeg','-v','error','-i',str(video),'-f','null','-'])
    captions=json.loads((OUT/'source/captions.json').read_text(encoding='utf-8'))
    assert len(captions)==20
    assert all(0<=c['startMs']<c['endMs']<=150000 for c in captions)
    assert all(captions[i]['endMs']<=captions[i+1]['startMs'] for i in range(19))
    assert len(list((OUT/'video_preview').glob('element-*.png')))==20
    skills=json.loads((OUT/'source/skill_versions.json').read_text(encoding='utf-8'))
    assert len(skills)==2
    for skill in skills:
        for file,sha in skill['sha256'].items():
            assert hashlib.sha256((ROOT/skill['name']/file).read_bytes()).hexdigest()==sha
    report={'status':'passed','source_hash_checks':checked,'data_bytes':data_bytes,'pptx':{'slides':20,'native_charts':charts,'speaker_notes':len(notes),'shapes_outside_canvas':outside,'editable_member_placeholders':2},'pdf_pages':pages,'pdf_preview_pages':20,'video':{'duration_seconds':duration,'frames':4500,'width':1920,'height':1080,'fps':30,'codec':'h264','audio':'aac stereo','full_decode':'passed','loudness_lufs':float(loudness['input_i']),'true_peak_dbtp':float(loudness['input_tp']),'narration':False},'captions':20,'video_review_frames':20,'skill_local_hashes_verified':True,'skill_remote_archive_comparison':'not_completed','versions':{'ffmpeg':run(['ffmpeg','-version']).stdout.splitlines()[0],'node':run(['node','--version']).stdout.strip()},'artifacts':{p.name:{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [deck,pdf,video,OUT/'VentureLens_Project_Video.srt']}}
    (OUT/'source/verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ['status','data_bytes','pdf_pages','video','captions']},ensure_ascii=False))

if __name__=='__main__':main()
