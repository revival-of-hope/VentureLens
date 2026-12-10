"""Build one factual source for the deck and the video, using frozen project outputs."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'code'))
from venturelens.models import predict_saved
from venturelens.storage import read_csv, read_json
from venturelens.presentation import cross_section, classification_counts


def main():
    art, data = ROOT / 'artifacts', ROOT / 'data'
    panel = read_csv(data / 'processed/company_year.csv')
    current = cross_section(panel[panel.company_age.between(0, 10)], 2025)
    feasibility = read_json(art / 'model_feasibility.json')
    metrics = read_csv(art / 'model_metrics.csv')
    main_metrics = metrics[(metrics.variant == 'complete_case') & (metrics.split == 'test')]
    comparisons = read_csv(art / 'model_simplification_comparison.csv')
    coefficients = read_csv(art / 'model_coefficients.csv')
    parameters = {task: read_json(art / f'{task}_parameters.json') for task in ['regression', 'classification']}
    diagnostic = {task: read_json(art / f'{task}_diagnostics.json') for task in parameters}
    p = read_csv(art / 'classification_predictions.csv')
    counts = classification_counts(p.profitable_target, p.model_prediction, parameters['classification']['threshold'])
    counts['true_negative'] = len(p) - counts['identified'] - counts['missed'] - counts['false_positive']
    raw_or = coefficients[(coefficients.task == 'classification') & (coefficients.feature == 'profitable_t')].iloc[0]
    sd = parameters['classification']['std']['profitable_t']
    interpretation = {key: float(np.exp(raw_or[col] / sd)) for key, col in [('odds_ratio', 'coefficient'), ('lower', 'ci_lower'), ('upper', 'ci_upper')]}
    company = panel[(panel.cik == '0001706024') & (panel.period_end == '2025-12-31')].iloc[0]
    baseline = read_csv(art / 'asof_features.csv')
    baseline = baseline[(baseline.cik == company.cik) & (baseline.period_end == company.period_end)]
    estimate = {task: float(predict_saved(baseline, state)[0]) for task, state in parameters.items()}
    pairs = read_csv(data / 'processed/model_samples.csv')
    sample = pairs[(pairs.cik == company.cik) & (pairs.period_end == '2023-12-31')]
    if sample.empty:sample = pairs[pairs.split == 'test'].iloc[:1]
    positive = current.loc[current.revenue_usd > 0, 'revenue_usd']
    edges = np.linspace(0, 8, 17)
    hist, _ = np.histogram(np.log10(positive), bins=edges)
    history = panel[panel.cik == company.cik].sort_values('period_end')
    facts = {
        'freeze_date': '2026-12-02',
        'data_bytes': sum(p.stat().st_size for p in data.rglob('*') if p.is_file()),
        'download_quarters': 31, 'download_range': ['2019Q1', '2026Q3'],
        'company_years': len(panel), 'companies': int(panel.cik.nunique()),
        'startup_company_years': int(panel.company_age.between(0, 10).sum()),
        'startup_companies': int(panel.loc[panel.company_age.between(0, 10), 'cik'].nunique()),
        'flow': read_csv(art / 'sample_flow.csv').to_dict('records'),
        'coverage': [{'label': label, 'field': field, 'valid': int(panel[field].notna().sum()), 'total': len(panel)} for field, label in [('revenue_usd', '营收'), ('net_income_recent', '净利润'), ('revenue_growth', '营收同比'), ('assets_recent', '总资产')]],
        'eda_2025': {'n': len(current), 'median_revenue': float(current.revenue_usd.median()), 'zero_revenue': int(current.revenue_usd.eq(0).sum()), 'profitable': int(current.profitable.eq(1).sum()), 'profit_valid': int(current.profitable.notna().sum()), 'revenue_valid': int(current.revenue_usd.notna().sum()), 'hist_counts': hist.tolist(), 'hist_centers_log10': ((edges[:-1] + edges[1:]) / 2).tolist(), 'hist_edges_log10': edges.tolist()},
        'feasibility': feasibility,
        'metrics': main_metrics.to_dict('records'),
        'comparison': comparisons.to_dict('records'),
        'coefficients': coefficients.to_dict('records'),
        'parameters': parameters, 'diagnostics': diagnostic,
        'counts': counts, 'profitable_raw_or': interpretation,
        'company': {k: company[k] for k in ['name', 'cik', 'period_end', 'filing_date', 'revenue_usd', 'net_income_recent', 'revenue_growth', 'assets_recent', 'filing_url']},
        'company_estimate': estimate,
        'company_history': history[['period_end', 'fiscal_year', 'revenue_usd', 'net_income_recent']].to_dict('records'),
        'prediction_example': sample.iloc[0].to_dict(),
        'git_history': subprocess.check_output(['git', 'log', '-7', '--format=%h|%ad|%s', '--date=short'], cwd=ROOT, text=True, encoding='utf-8').strip().splitlines(),
        'sources': ['https://www.sec.gov/data-research/sec-markets-data/crowdfunding-offerings-data-sets', 'https://www.sec.gov/dera/data/crowdfund.pdf'],
        'source_sha256': {str(p.relative_to(ROOT)).replace('\\', '/'): hashlib.sha256(p.read_bytes()).hexdigest() for p in [data/'processed/company_year.csv', art/'model_metrics.csv', art/'model_coefficients.csv', art/'model_simplification_comparison.csv', art/'split_manifest.csv']},
    }
    def clean(value):
        if isinstance(value, dict):return {k: clean(v) for k, v in value.items()}
        if isinstance(value, list):return [clean(v) for v in value]
        if isinstance(value, (np.integer, np.floating)):value = value.item()
        if isinstance(value, float) and not np.isfinite(value):return None
        return value
    out = ROOT / 'deliverables/source'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'facts.json').write_text(json.dumps(clean(facts), ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    print(json.dumps({'company_years': len(panel), 'test_n': counts['n'], 'raw_profit_state_or': interpretation, 'data_bytes': facts['data_bytes']}, ensure_ascii=False))


if __name__ == '__main__':main()
