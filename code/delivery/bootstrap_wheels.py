"""Proxy-compatible Windows wheel download, verified against the media uv.lock."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import hashlib
import re
import tomllib
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / '.cache/delivery/wheels'


def choose(package):
    for wheel in package.get('wheels', []):
        name = urllib.parse.unquote(wheel['url'].split('/')[-1])
        if re.search(r'-(py3|py2\.py3)-none-any\.whl$', name):return wheel
        if name.endswith('win_amd64.whl') and re.search(r'-cp313-cp313-', name):return wheel
    for wheel in package.get('wheels', []):
        if wheel['url'].endswith('win_amd64.whl') and '-abi3-' in wheel['url']:return wheel
    return None


def download(package):
    wheel = choose(package)
    if not wheel:
        if package.get('source', {}).get('virtual'):return None
        raise RuntimeError('No compatible wheel: ' + package['name'])
    target = DEST / urllib.parse.unquote(wheel['url'].split('/')[-1])
    expected = wheel['hash'].split(':', 1)[1]
    if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == expected:return target.name + ' cached'
    with urllib.request.urlopen(wheel['url'], timeout=90) as response:
        body = response.read()
    if hashlib.sha256(body).hexdigest() != expected:raise RuntimeError('SHA256 mismatch: ' + target.name)
    target.write_bytes(body)
    return target.name + ' verified'


if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
    lock = tomllib.loads((ROOT / 'code/delivery/uv.lock').read_text(encoding='utf-8'))
    with ThreadPoolExecutor(max_workers=4) as pool:
        for future in as_completed([pool.submit(download, p) for p in lock['package']]):
            value = future.result()
            if value:print(value, flush=True)
