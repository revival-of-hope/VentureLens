"""串行、缓存优先 SEC 获取；不绕过 403，不猜测季度 URL。"""
import hashlib
import os
import re
import time
import zipfile
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse
import requests
from html.parser import HTMLParser
from .config import CACHE, DATA, INDEX_URL, FREEZE_DATE, directories
from .storage import read_json, write_json, progress

def user_agent():
    value = os.getenv('SEC_USER_AGENT', '').strip()
    env = CACHE.parent.parent / '.env'
    if not value and env.exists():
        for line in env.read_text(encoding='utf-8').splitlines():
            if line.startswith('SEC_USER_AGENT='): value = line.partition('=')[2].strip().strip('"\'')
    if not re.search(r'[^\s@]+@[^\s@]+\.[^\s@]+', value):
        raise RuntimeError('缺少真实联系信息。设置 SEC_USER_AGENT="VentureLens 你的联系邮箱"，或手工下载 ZIP 至 .cache/sec/ 后运行 all --offline。')
    return value

class SECClient:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers['User-Agent'] = user_agent()
        self.last = 0.0

    def get(self, url):
        if urlparse(url).hostname not in {'www.sec.gov', 'sec.gov', 'data.sec.gov'}:
            raise ValueError('仅允许 SEC 官方 URL')
        for attempt in range(4):
            time.sleep(max(0, .6 - (time.monotonic() - self.last)))
            self.last = time.monotonic()
            try:
                response = self.session.get(url, timeout=(15, 90))
            except (requests.ConnectionError, requests.Timeout):
                if attempt==3: raise
                time.sleep(2**attempt)
                continue
            if response.status_code == 403:
                raise RuntimeError('SEC HTTP 403；已停止，不切换身份或绕过。可手工下载后离线重建。')
            if response.status_code in {429, 503}:
                time.sleep(min(16, 2 ** (attempt + 1)))
                continue
            response.raise_for_status()
            return response.content
        raise RuntimeError(f'SEC 限流/服务不可用：{url}')

def quarters(start='2019Q1', end='2026Q3'):
    def num(q): return int(q[:4]) * 4 + int(q[-1]) - 1
    return [f'{n//4}Q{n%4+1}' for n in range(num(start), num(end)+1)]

def discover(html):
    class Links(HTMLParser):
        def __init__(self): super().__init__(); self.links=[]; self.href=None; self.parts=[]
        def handle_starttag(self,tag,attrs):
            if tag=='a': self.href=dict(attrs).get('href');self.parts=[]
        def handle_data(self,data):
            if self.href: self.parts.append(data)
        def handle_endtag(self,tag):
            if tag=='a' and self.href:
                self.links.append((self.href,' '.join(self.parts)));self.href=None
    parser=Links();parser.feed(html)
    found = {}
    for href,label in parser.links:
        url = urljoin(INDEX_URL, href)
        if not url.lower().endswith('.zip'): continue
        match = re.search(r'(20\d{2})\s*Q\s*([1-4])', label, re.I)
        if match: found[f'{match[1]}Q{match[2]}'] = url
    return found

def download(start='2019Q1', end='2026Q3', offline=False):
    directories()
    index = CACHE / 'index.html'
    manifest = read_json(DATA / 'manifest.json', {})
    entries = []
    client = None
    error = None
    if not offline:
        try:
            client = SECClient()
            if not index.exists(): index.write_bytes(client.get(INDEX_URL))
        except Exception as exc: error = f'{type(exc).__name__}: {exc}'
    links = discover(index.read_text(encoding='utf-8')) if index.exists() else {}
    for quarter in quarters(start, end):
        # Manual ZIP names must carry YYYYqN. The URL is only populated from the official index.
        candidates = sorted(p for p in CACHE.glob('*.zip') if re.search(quarter.replace('Q', r'[_ -]?[qQ]'), p.name))
        target = candidates[0] if len(candidates) == 1 else CACHE / f'{quarter.lower()}_cf.zip'
        item = {'quarter': quarter, 'url': links.get(quarter), 'status': 'missing', 'error': None}
        try:
            if len(candidates) > 1: raise ValueError('同季度多个 ZIP；请保留唯一官方原件')
            if not target.exists():
                if offline or error: raise RuntimeError(error or '离线缓存缺少该季度 ZIP')
                if quarter not in links: raise ValueError('官方下载页未发现该季度链接')
                content = client.get(links[quarter])
                temporary = target.with_suffix('.part')
                temporary.write_bytes(content)
                if not zipfile.is_zipfile(temporary):
                    temporary.unlink(); raise ValueError('响应不是 ZIP')
                temporary.replace(target)
                item['downloaded_at'] = datetime.now(timezone.utc).isoformat()
            with zipfile.ZipFile(target) as z:
                bad = z.testzip()
                if bad: raise ValueError(f'ZIP CRC 失败：{bad}')
                item['members'] = z.namelist()
            previous = next((x for x in manifest.get('files', []) if x['quarter'] == quarter), {})
            item.update(status='cached' if 'downloaded_at' not in item else 'downloaded',
                        path=str(target.relative_to(CACHE.parent.parent)), bytes=target.stat().st_size,
                        sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                        downloaded_at=item.get('downloaded_at', previous.get('downloaded_at')),
                        observed_at=datetime.now(timezone.utc).isoformat())
        except Exception as exc:
            item['error'] = str(exc)
            # A 403/network failure stops subsequent requests, but every missing quarter is recorded.
            if not offline: error = str(exc)
        entries.append(item)
        print(f'{quarter}: {item["status"]}',flush=True)
    result = {'source': INDEX_URL, 'freeze_date': FREEZE_DATE, 'requested_start': start,
              'requested_end': end, 'files': entries, 'missing_quarters': [e['quarter'] for e in entries if e['status']=='missing'],
              'raw_files_immutable': True, 'source_reuse': 'SEC Webmaster FAQ: EDGAR public filing content free to access and reuse; attachments not redistributed.'}
    write_json(DATA / 'manifest.json', result)
    progress('A 数据获取', f'请求范围 {start}–{end}；成功/缓存 {len(entries)-len(result["missing_quarters"])}，缺失 {len(result["missing_quarters"])}。\n\n错误：{error or "无"}；原始 ZIP 保留 .cache/sec/。')
    return result
