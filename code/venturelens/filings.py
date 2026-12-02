"""对照官方原始申报XML；不将字段匹配宣称为财务审计。"""
import hashlib
import re
from html.parser import HTMLParser
from urllib.parse import urljoin
import xml.etree.ElementTree as ET
import pandas as pd
from .download import SECClient
from .config import DATA,ARTIFACTS,CACHE,FIELDS
from .storage import read_csv,write_json,progress

def verify_filings(count=5):
    p=read_csv(DATA/'processed'/'company_year.csv').sort_values('accession').drop_duplicates('cik').head(count)
    client=SECClient(); results=[];blocked=None
    for _,row in p.iterrows():
        item={'cik':row.cik,'accession':row.accession,'directory':row.filing_url,'status':'not_verified','checks':{},'currency':'未核验'}
        try:
            if blocked:raise RuntimeError(blocked)
            index_cache=CACHE/f'{row.accession}_index.html'
            if not index_cache.exists():index_cache.write_bytes(client.get(row.filing_url))
            html=index_cache.read_text(encoding='utf-8')
            hrefs=re.findall(r'href=["\']([^"\']+)["\']',html,re.I)
            links=list(dict.fromkeys(urljoin(row.filing_url,h) for h in hrefs if re.search(r'\.xml$',h,re.I) and '/xsl' not in h.lower()))
            if not links:raise ValueError('目录未发现可确定的原始XML链接')
            matched=None;xml_url=None;content=None
            for link in links[:3]:
                cache=CACHE/f'{row.accession}_{hashlib.sha256(link.encode()).hexdigest()[:10]}.xml'
                if not cache.exists():cache.write_bytes(client.get(link))
                blob=cache.read_bytes()
                root=ET.fromstring(blob)
                values={e.tag.rsplit('}',1)[-1].upper():(e.text or '').strip() for e in root.iter()}
                if any(v in values for v in FIELDS['revenue']):matched=values;xml_url=link;content=blob;break
            if matched is None:raise ValueError('XML未找到对应财务字段，需人工核对')
            item['xml_url']=xml_url;item['xml_sha256']=hashlib.sha256(content).hexdigest()
            for field in ['revenue','net_income','assets']:
                raw=matched.get(FIELDS[field][0])
                number=pd.to_numeric(raw,errors='coerce');actual=row[field+'_recent']
                item['checks'][field]={'xml_raw':raw,'processed':actual,'match':bool(pd.notna(number) and pd.notna(actual) and abs(float(number)-float(actual))<.01)}
            # Period in EDGAR header may not be part of form XML; explicitly separate checked fields.
            dates=[(k,v) for k,v in matched.items() if 'PERIOD' in k or 'FISCALYEAREND' in k]
            item['period_candidates']=dates
            item['period_end']=row.period_end
            item['period_verified']=any(pd.to_datetime(v,format='%m-%d-%Y',errors='coerce')==pd.Timestamp(row.period_end) for k,v in dates)
            item['currency_candidates']={k:v for k,v in matched.items() if 'CURRENCY' in k}
            attachments=[]
            # Look for explicit units in official attached financial documents, never infer from an address or '$' alone.
            for link in list(dict.fromkeys(urljoin(row.filing_url,h) for h in hrefs if h.lower().endswith('.pdf')))[:2]:
                try:
                    import pymupdf
                    cache=CACHE/f'{row.accession}_{hashlib.sha256(link.encode()).hexdigest()[:10]}.pdf'
                    if not cache.exists():cache.write_bytes(client.get(link))
                    with pymupdf.open(cache) as document:
                        hits=[]
                        for page_number,page in enumerate(document):
                            text=page.get_text()
                            for pattern in [r'(?:U\.?S\.?|United States|US)\s+[Dd]ollars',r'\bUSD\b',r'Canadian\s+[Dd]ollars',r'\bCAD\b']:
                                if re.search(pattern,text,re.I):hits.append({'page':page_number+1,'unit_pattern':pattern})
                        attachments.append({'url':link,'pages':len(document),'explicit_unit_hits':hits,'sha256':hashlib.sha256(cache.read_bytes()).hexdigest()})
                except Exception as exc:attachments.append({'url':link,'error':str(exc)})
            item['attachment_unit_checks']=attachments
            item['status']='financial_xml_fields_matched' if all(v['match'] for v in item['checks'].values()) else 'field_mismatch'
            item['note']='XML数值/财年抽查及附件明确单位检索；单位命中需人工核对上下文，未确认为完整币种核验，不代表审计。'
        except Exception as exc:
            item['error']=f'{type(exc).__name__}: {exc}'
            if '403' in str(exc):blocked='SEC403；停止后续原件网络请求，不绕过'
        results.append(item)
    output={'requested':count,'observed':len(results),'results':results,
            'fully_verified':0,'note':'未完成币种/财年/附件核对者不宣称完整核验。'}
    write_json(ARTIFACTS/'filing_verification.json',output)
    progress('A 原始申报抽查',f'命令 verify-filings；抽查 {len(results)} 家，XML字段匹配 {sum(x["status"]=="financial_xml_fields_matched" for x in results)}；完整币种/财年核验0，原因见filing_verification.json。')
    return output
