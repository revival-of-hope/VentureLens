import argparse
import json
import sys
from venturelens.pipeline import run
from venturelens.config import directories, ARTIFACTS
from venturelens.storage import write_json,progress

def main():
    p=argparse.ArgumentParser(description='VentureLens SEC 数据、分析、模型和本地验证')
    p.add_argument('command',choices=['download','prepare','analyze','train','all','verify','verify-filings','report'])
    p.add_argument('--offline',action='store_true',help='只读本地ZIP，不联网')
    p.add_argument('--from-source',action='store_true',help='从提交的精简原始CSV重建，无需ZIP')
    p.add_argument('--start',default='2019Q1')
    p.add_argument('--end',default='2026Q3')
    args=p.parse_args(); directories()
    try:
        if args.command=='report':
            from venturelens.pdf_report import export_pdf
            result=export_pdf()
        elif args.command=='verify-filings':
            from venturelens.filings import verify_filings
            result=verify_filings()
        else:
            result=run(args.command,offline=args.offline,start=args.start,end=args.end,from_source=args.from_source)
        print(json.dumps(result,ensure_ascii=False,default=str,indent=2))
        if args.command=='verify' and not result['passed']: return 2
        if args.command=='all' and result['model_status']!='trained':return 2
        return 0
    except Exception as exc:
        error={'command':args.command,'type':type(exc).__name__,'error':str(exc)}
        write_json(ARTIFACTS/'last_error.json',error)
        progress('失败记录',json.dumps(error,ensure_ascii=False))
        print(json.dumps(error,ensure_ascii=False),file=sys.stderr)
        return 1

if __name__=='__main__':sys.exit(main())
