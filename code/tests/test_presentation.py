import numpy as np
from venturelens.presentation import money,match_baselines,annual_trend
from venturelens import visuals
from venturelens.eda import compare_company
from fixtures.builders import interface_panel

def test_zero_revenue_excluded_from_log_histogram_and_count_preserved():
    d=interface_panel();fig=visuals.revenue_distribution(d)
    assert sum(fig.data[0].y)==int(d.revenue_usd.gt(0).sum())
    assert money(0)=='$0' and money(float('nan'))=='暂缺'

def test_profit_donut_uses_only_available_net_income():
    d=interface_panel();fig=visuals.profit_share(d)
    assert sum(fig.data[0].values)==d.profitable.notna().sum()

def test_new_charts_preserve_real_values_in_hover_and_full_range():
    d=interface_panel();fig=visuals.landscape(d,'增长与盈利',full=True)
    valid=d.dropna(subset=['revenue_growth','net_margin'])
    assert list(fig.data[0].x)==valid.revenue_growth.tolist()
    assert fig.layout.xaxis.range is None

def test_peer_plot_only_contains_established_percentiles():
    d=interface_panel();peers=compare_company(d,d.iloc[0]);fig=visuals.peer_positions(peers)
    assert len(fig.data[0].x)==int(peers.percentile.notna().sum())

def test_baselines_match_company_and_fiscal_period():
    d=interface_panel();current=d.iloc[:2][['cik','period_end']]
    result=match_baselines(d,current)
    assert len(result)==2 and set(result.cik)==set(current.cik)

def test_annual_cross_section_one_per_company_year():
    d=interface_panel();trend=annual_trend(d)
    assert trend.companies.sum()==d.cik.nunique()

def test_history_estimate_chart_has_same_report_labels():
    d=interface_panel().iloc[0]
    fig=visuals.forecast_revenue(d.revenue_prior,d.revenue_recent,d.revenue_recent,retrospective=True)
    assert list(fig.data[0].y)==['上期营收','本期历史估计','本期实际']

def test_missing_curve_is_a_visible_status():
    from pandas import DataFrame
    fig=visuals.curve_chart(DataFrame(),'ROC')
    assert fig.layout.annotations[0].text=='曲线资料待补充'
