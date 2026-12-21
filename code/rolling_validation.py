"""Expanding-window rolling-origin validation; the frozen main model is not changed."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from venturelens.config import DATA, ARTIFACTS, DOCS
from venturelens.models import fit_task
from venturelens.storage import progress, write_csv, write_json

FEATURES = ['log_revenue', 'log_assets', 'profitable_t']
FOLD_YEARS = [2022, 2023, 2024, 2025]
KEY_METRICS = {
    'regression': ['log_r2', 'usd_mae'],
    'classification': ['roc_auc', 'brier'],
}


def fold_samples(samples, year):
    fold = samples.copy()
    fold['split'] = np.select(
        [fold['label_year'] <= year - 2, fold['label_year'] == year - 1,
         fold['label_year'] == year],
        ['train', 'validation', 'test'],
        default='purged',
    )
    return fold


def test_rows(metrics, task):
    return [m for m in metrics if m['split'] == 'test' and m['metric'] in KEY_METRICS[task]]


def summarize(records, task):
    keys = KEY_METRICS[task]
    evaluated = [f for f in records['folds'] if f['task'] == task and f['status'] == 'evaluated']
    summary = {'folds': [f['target_year'] for f in evaluated]}
    for estimator in ('model', 'baseline', 'current_state_rule'):
        for metric in keys:
            values = [r['value'] for r in records['metrics']
                      if r['task'] == task and r['estimator'] == estimator and r['metric'] == metric]
            if values:
                summary[f'{estimator}_{metric}_mean'] = float(np.mean(values))
    return summary


def main():
    samples = pd.read_csv(DATA / 'processed' / 'model_samples.csv')
    samples['label_date'] = pd.to_datetime(samples['label_date'])
    samples['label_year'] = samples['label_date'].dt.year
    records = {'design': 'expanding window by target label year: train <= y-2, validation y-1, test y',
               'features': FEATURES, 'folds': [], 'metrics': []}

    for task in ['regression', 'classification']:
        for year in FOLD_YEARS:
            fold = fold_samples(samples, year)
            try:
                metrics, coefficients, diagnostics, ci = fit_task(fold, task, FEATURES, save=False)
            except Exception as exc:
                records['folds'].append({'task': task, 'target_year': year, 'status': 'failed',
                                         'reason': str(exc)})
                continue
            rows = test_rows(metrics, task)
            n = int(rows[0]['n']); companies = int(rows[0]['companies'])
            ranges = diagnostics.get('split_ranges', {})
            records['folds'].append({'task': task, 'target_year': year, 'status': 'evaluated',
                                     'train_n': int(ranges.get('train', {}).get('n', 0)),
                                     'validation_n': int(ranges.get('validation', {}).get('n', 0)),
                                     'test_n': n, 'test_companies': companies})
            for row in rows:
                records['metrics'].append({'task': task, 'target_year': year, 'n': int(row['n']),
                                           'companies': int(row['companies']),
                                           'estimator': row['estimator'], 'metric': row['metric'],
                                           'value': float(row['value'])})

    records['summary'] = {'regression': summarize(records, 'regression'),
                          'classification': summarize(records, 'classification')}
    write_json(ARTIFACTS / 'rolling_validation.json', records)
    write_csv(ARTIFACTS / 'rolling_validation.csv', pd.DataFrame(records['metrics']))

    lines = ['# 滚动时间验证', '',
             '按目标披露年份做扩展窗口：训练集使用 y-2 及更早，验证集使用 y-1，测试集使用 y。',
             '每个折重新拟合模型；不修改冻结的主模型产物。', '',
             '| 任务 | 目标年 | 训练 | 验证 | 测试 | 状态 |',
             '| --- | ---: | ---: | ---: | ---: | --- |']
    for f in records['folds']:
        lines.append(f"| {f['task']} | {f['target_year']} | {f.get('train_n','-')} | "
                     f"{f.get('validation_n','-')} | {f.get('test_n','-')} | "
                     f"{f['status'] + ('：' + f['reason'] if f.get('reason') else '')} |")
    def metric_value(task, year, estimator, metric):
        hit = [r['value'] for r in records['metrics'] if r['task'] == task and
               r['target_year'] == year and r['estimator'] == estimator and r['metric'] == metric]
        return hit[0] if hit else None

    lines += ['', '## 关键测试结果', '', '### 回归', '',
              '| 目标年 | log R² 模型 | log R² 基准 | USD MAE 模型 | USD MAE 基准 |',
              '| ---: | ---: | ---: | ---: | ---: |']
    for year in records['summary']['regression']['folds']:
        lines.append(f"| {year} | {metric_value('regression', year, 'model', 'log_r2'):.4f} | "
                     f"{metric_value('regression', year, 'baseline', 'log_r2'):.4f} | "
                     f"{metric_value('regression', year, 'model', 'usd_mae'):,.0f} | "
                     f"{metric_value('regression', year, 'baseline', 'usd_mae'):,.0f} |")
    lines += ['', '### 分类', '',
              '| 目标年 | AUC 模型 | AUC 常数 | AUC 规则 | Brier 模型 | Brier 常数 | Brier 规则 |',
              '| ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for year in records['summary']['classification']['folds']:
        lines.append(f"| {year} | {metric_value('classification', year, 'model', 'roc_auc'):.4f} | "
                     f"{metric_value('classification', year, 'baseline', 'roc_auc'):.4f} | "
                     f"{metric_value('classification', year, 'current_state_rule', 'roc_auc'):.4f} | "
                     f"{metric_value('classification', year, 'model', 'brier'):.4f} | "
                     f"{metric_value('classification', year, 'baseline', 'brier'):.4f} | "
                     f"{metric_value('classification', year, 'current_state_rule', 'brier'):.4f} |")
    lines += ['', '## 汇总均值', '',
              '| 任务 | 指标 | 模型均值 | 对比均值 |',
              '| --- | --- | ---: | ---: |',
              f"| 回归 | log R² | {records['summary']['regression']['model_log_r2_mean']:.4f} | "
              f"{records['summary']['regression']['baseline_log_r2_mean']:.4f} |",
              f"| 回归 | USD MAE | {records['summary']['regression']['model_usd_mae_mean']:,.0f} | "
              f"{records['summary']['regression']['baseline_usd_mae_mean']:,.0f} |",
              f"| 分类 | AUC | {records['summary']['classification']['model_roc_auc_mean']:.4f} | "
              f"{records['summary']['classification']['current_state_rule_roc_auc_mean']:.4f} |",
              f"| 分类 | Brier | {records['summary']['classification']['model_brier_mean']:.4f} | "
              f"{records['summary']['classification']['current_state_rule_brier_mean']:.4f} |",
              '', '注：分类汇总的对比均值取“沿用本期盈利状态”规则；回归对比为“沿用本期营收”。']
    docs_path = DOCS / 'rolling_validation.md'
    docs_path.write_text('\n'.join(lines), encoding='utf-8')
    progress('滚动时间验证', f'目标年 {FOLD_YEARS}；已生成 artifacts/rolling_validation.csv/json 与 docs/rolling_validation.md。')
    print(json.dumps(records['summary'], ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
