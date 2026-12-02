import json
import platform
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
from .config import DATA, DOCS

def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    def convert(x):
        if isinstance(x, (np.integer, np.floating, np.bool_)): return x.item()
        if isinstance(x, (pd.Timestamp, datetime)): return x.isoformat()
        if isinstance(x, np.ndarray): return x.tolist()
        raise TypeError(type(x).__name__)
    # NaN is not valid JSON. Round-trip removes non-finite scalars.
    raw = json.dumps(value, ensure_ascii=False, default=convert)
    clean = json.loads(raw, parse_constant=lambda _: None)
    path.write_text(json.dumps(clean, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')

def read_json(path, default=None):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default

def write_csv(path, df):
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding='utf-8', date_format='%Y-%m-%d')

def read_csv(path):
    return pd.read_csv(path, dtype={'cik': str, 'accession': str, 'label_accession': str,
                                  'ACCESSION_NUMBER': str, 'CIK': str, 'FILE_NUMBER': str})

def progress(stage, text):
    path = DOCS / 'progress.md'
    if not path.exists(): path.write_text('# 实施记录\n\n', encoding='utf-8')
    with path.open('a', encoding='utf-8') as f:
        f.write(f'\n## {stage} · {datetime.now(ZoneInfo("Asia/Shanghai")).isoformat()}\n\n{text.rstrip()}\n')

def data_size():
    files = [{'path': str(p.relative_to(DATA)), 'bytes': p.stat().st_size}
             for p in sorted(DATA.rglob('*')) if p.is_file()]
    total = sum(x['bytes'] for x in files)
    return {'bytes': total, 'limit': 10_000_000, 'passed': total < 10_000_000, 'files': files,
            'python': platform.python_version()}
