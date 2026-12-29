"""Extra rolling origins. The main split and saved parameters are read-only."""
import json
import numpy as np
import pandas as pd
from venturelens.config import DATA, ARTIFACTS, DOCS, FREEZE_DATE
from venturelens.models import fit_task
from venturelens.panel import CORE, task_gate
from venturelens.storage import read_csv, write_csv, write_json

FOLD_YEARS = range(2022, 2026)
KEY_METRICS = {'regression': ['log_r2', 'usd_mae'],
               'classification': ['roc_auc', 'brier']}
DESIGN = ('测试窗取基线年报披露自然年 y。验证窗从 y−2 年元旦起至测试前，'
          '训练使用更早披露。训练和验证的标签必须分别严格早于验证和测试起点，'
          '同日也剔除。只评价冻结日前已观察的前瞻配对。')


def fold_samples(samples, year):
    """Keep purged observations auditable but exclude them from all gates."""
    start, end = pd.Timestamp(year, 1, 1), pd.Timestamp(year+1, 1, 1)
    val = pd.Timestamp(year-2, 1, 1)
    d = samples.copy()
    f = d['filing_date'] = pd.to_datetime(d.filing_date)
    t = d['label_date'] = pd.to_datetime(d.label_date)
    if not d['mode'].eq('forward').all() or not ((t > f) & (t <= pd.Timestamp(FREEZE_DATE))).all():
        raise ValueError('需要冻结日内的有效前瞻标签')
    d['split'] = np.select([f >= end, f >= start, (f >= val) & (t < start), t < val],
                           ['future', 'test', 'validation', 'train'], default='purged')
    return d


def evaluate(samples):
    records = {'design': DESIGN, 'features': CORE, 'folds': [], 'metrics': []}
    for year in FOLD_YEARS:
        d = fold_samples(samples, year)
        active = d[d.split.isin(['train', 'validation', 'test'])]
        for task, metrics in KEY_METRICS.items():
            gate, valid = task_gate(active, task, CORE)
            train = valid[valid.split == 'train']
            reasons = gate['reasons']
            if len(train) and np.linalg.matrix_rank(np.c_[np.ones(len(train)), train[CORE]]) < len(CORE)+1:
                reasons.append('训练设计矩阵秩不足')
            fold = dict(task=task, baseline_year=year, validation_start=f'{year-2}-01-01',
                        test_start=f'{year}-01-01', purged=int(d.split.eq('purged').sum()),
                        future=int(d.split.eq('future').sum()), classes=gate['classes'],
                        companies=gate['companies'], status='insufficient', reason='、'.join(reasons))
            for part in ('train', 'validation', 'test'):
                sub = valid[valid.split == part]
                fold[part+'_n'] = len(sub)
                fold[part+'_label_max'] = sub.label_date.max().date().isoformat() if len(sub) else None
            records['folds'].append(fold)
            if reasons:
                continue
            try:
                rows, _, diagnostics, _ = fit_task(active, task, CORE, save=False)
            except (ValueError, np.linalg.LinAlgError) as exc:
                fold.update(status='failed', reason=str(exc))
                continue
            fold.update(status='evaluated', ranges=diagnostics['split_ranges'],
                        preprocessing=diagnostics['preprocessing'], threshold=diagnostics.get('threshold'))
            for row in rows:
                if (row['split'] == 'test' and row['metric'] in metrics
                        and row['estimator'] in ('model', 'baseline', 'current_state_rule')):
                    records['metrics'].append({'baseline_year': year, **{k:row[k] for k in
                        ['task', 'estimator', 'metric', 'value', 'n', 'companies']}})
    return records


def main():
    result = evaluate(read_csv(DATA/'processed'/'model_samples.csv'))
    write_json(ARTIFACTS/'rolling_validation.json', result)
    columns = ['baseline_year', 'task', 'estimator', 'metric', 'value', 'n', 'companies']
    write_csv(ARTIFACTS/'rolling_validation.csv', pd.DataFrame(result['metrics'], columns=columns))
    lines = ['# 滚动时间验证', '', DESIGN, '',
             '各折重新拟合标准化参数和模型，分类仅用当折验证集选 C 和阈值。'
             '剔除数按时间规则计算，训练、验证和测试数为任务完整案例。'
             '早期小样本窗口仍列出，未计算分数。与主测试有重叠，不作为独立外部验证。', '',
             '|任务|基线年|训练|验证|测试|时间剔除|状态或原因|', '|---|---:|---:|---:|---:|---:|---|']
    for f in result['folds']:
        lines.append('|{task}|{baseline_year}|{train_n}|{validation_n}|{test_n}|{purged}|'.format(**f)
                     + (f['reason'] or '通过') + '|')
    lines += ['', '## 留出窗口表现', '', '|基线年|任务|方法|指标|值|', '|---|---|---|---|---:|']
    lines.extend('|{baseline_year}|{task}|{estimator}|{metric}|{value:,.5f}|'.format(**m)
                 for m in result['metrics'])
    (DOCS/'rolling_validation.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    print(json.dumps([(f['baseline_year'],f['task'],f['status']) for f in result['folds']]))


if __name__ == '__main__':
    main()
