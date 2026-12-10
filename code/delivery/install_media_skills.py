"""Restore the two upstream skills at pinned revisions, preserving existing folders."""
from pathlib import Path
import argparse
import hashlib
import io
import json
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parents[2]
SKILLS=[('sunchaokun/PPT-Design-Skill','cbf7ef1324a026b29e2b77b71e2034554ddd3e22','skill','ppt-design-skill'),
        ('remotion-dev/skills','95b307d6c8b2de01548b5c8f8a1e396c18c83bbd','skills/remotion-best-practices','remotion-best-practices')]

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--verify',action='store_true');parser.add_argument('--record-local',action='store_true');args=parser.parse_args()
    records=[]
    for repo,revision,subdir,name in SKILLS:
        url=f'https://codeload.github.com/{repo}/zip/{revision}'
        if args.record_local or ((ROOT/name/'SKILL.md').exists() and not args.verify):
            folder=ROOT/name
            hashes={str(p.relative_to(folder)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.rglob('*') if p.is_file()}
            assert 'SKILL.md' in hashes
            records.append({'name':name,'repo':repo,'revision_reference':revision,'revision_note':'下载完成后通过git ls-remote记录的main版本；本地文件逐个保留SHA256。整库ZIP在线复核未完成。','url':url,'files':len(hashes),'verified_equal':None,'differences':[],'sha256':hashes})
            continue
        archive=urllib.request.urlopen(url,timeout=90).read()
        prefix=f'{repo.split("/")[1]}-{revision}/{subdir}/'
        count=0;differences=[];hashes={}
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            for entry in z.infolist():
                if entry.is_dir() or not entry.filename.startswith(prefix):continue
                relative=Path(entry.filename[len(prefix):])
                if relative.is_absolute() or '..' in relative.parts:raise ValueError('Invalid archive path')
                dest=(ROOT/name/relative).resolve()
                if not dest.is_relative_to((ROOT/name).resolve()):raise ValueError('Invalid destination')
                content=z.read(entry);hashes[str(relative).replace('\\','/')]=hashlib.sha256(content).hexdigest()
                if args.verify:
                    if not dest.exists() or dest.read_bytes()!=content:differences.append(str(relative))
                elif not dest.exists():
                    dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(content)
                count+=1
            base=f'{repo.split("/")[1]}-{revision}/'
            extras=[('LICENSE','LICENSE')] if name=='ppt-design-skill' else [('README.md','UPSTREAM_README.md')]
            for original,local in extras:
                if base+original not in z.namelist():continue
                content=z.read(base+original);dest=ROOT/name/local
                if not args.verify and not dest.exists():dest.write_bytes(content)
        records.append({'name':name,'repo':repo,'revision':revision,'url':url,'files':count,'verified_equal':not differences,'differences':differences,'sha256':hashes})
    target=ROOT/'deliverables/source/skill_versions.json'
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps([{k:r.get(k) for k in ['name','revision','files','verified_equal','differences']} for r in records],ensure_ascii=False))
    if any(r['differences'] for r in records):raise SystemExit(1)

if __name__=='__main__':main()
