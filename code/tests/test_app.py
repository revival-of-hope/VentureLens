"""真实冻结数据上的四页导航、信息量与估计时点检查。"""
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest
from venturelens.storage import read_csv, read_json
from venturelens.presentation import classification_counts

ROOT=Path(__file__).resolve().parents[2]
PAGES=['数据探索','企业研究','统计建模','模型评估']


def open_app(page='企业研究'):
    app=AppTest.from_file(str(ROOT/'code'/'app.py'),default_timeout=45).run()
    if page!='数据探索' and app.sidebar.radio:
        app.sidebar.radio[0].set_value(page).run()
    return app


@pytest.mark.parametrize('page',PAGES)
def test_four_pages_start(page):
    app=open_app(page)
    assert not app.exception,[str(e) for e in app.exception]
    assert len(app.get('plotly_chart'))>=1
    assert app.sidebar.radio[0].options==PAGES
    assert app.title[0].value==page


def test_company_default_is_one_company_with_four_metrics_and_estimate_on_request():
    app=open_app()
    assert [m.label for m in app.metric]==['年营收','净利润','营收同比','总资产']
    assert not any('预测依据' in c.value for c in app.caption)
    app.button(key='show_estimate').click().run()
    assert not app.exception
    assert any('预测依据' in c.value for c in app.caption)
    assert len(app.get('plotly_chart'))==1


def test_estimate_keeps_selected_period_and_resets_after_change():
    app=open_app();app.selectbox(key='company_period').set_value('2020-12-31').run()
    app.button(key='show_estimate').click().run()
    captions=[c.value for c in app.caption if '预测依据' in c.value]
    assert not app.exception and len(captions)==1 and '2020-12-31' in captions[0]
    app.selectbox(key='company_period').set_value('2021-12-31').run()
    assert not any('预测依据' in c.value for c in app.caption)
    assert len(app.metric)==4
    app.selectbox(key='company_period').set_value('2020-12-31').run()
    assert not any('预测依据' in c.value for c in app.caption)


def test_company_change_does_not_retain_another_company_estimate():
    app=open_app();app.button(key='show_estimate').click().run()
    # Selectbox values are CIKs; labels are human-readable.
    app.selectbox(key='company').set_value('0001532978').run()
    assert not app.exception and len(app.metric)==4


def test_missing_frozen_data_has_preparation_help(monkeypatch,tmp_path):
    monkeypatch.setattr('venturelens.config.DATA',tmp_path)
    app=open_app()
    assert not app.exception and any('准备本地数据' in x.value for x in app.info)


def test_blocked_model_shows_preparation_status(monkeypatch,tmp_path):
    from venturelens.storage import write_json
    from fixtures.builders import blocked_model_card
    write_json(tmp_path/'model_card.json',blocked_model_card())
    monkeypatch.setattr('venturelens.config.ARTIFACTS',tmp_path)
    app=open_app();app.sidebar.radio[0].set_value('模型评估').run()
    assert not app.exception and any('模型训练结果为空' in x.value for x in app.info)


def test_customer_facing_copy_has_no_defensive_contrasts():
    phrases=['不等于','不改变','不代表','不构成','不是','不会','不将','不把','不能','不提供','不得','暂时','暂缺','暂无','可能','或许','也许','仅供','参考性','不确定','准备中','待补充']
    for path in [ROOT/'code'/'app.py',ROOT/'code'/'venturelens'/'views.py',ROOT/'code'/'venturelens'/'visuals.py',
                 ROOT/'code'/'venturelens'/'presentation.py',ROOT/'code'/'venturelens'/'evaluation.py']:
        assert not any(phrase in path.read_text(encoding='utf-8') for phrase in phrases),path.name


def test_classification_counts_agree_with_saved_predictions():
    app=open_app();app.sidebar.radio[0].set_value('模型评估').run()
    app.segmented_control(key='model_task').set_value('盈利判断').run()
    assert not app.exception and len(app.get('plotly_chart'))==2
    d=read_csv(ROOT/'artifacts/classification_predictions.csv')
    threshold=read_json(ROOT/'artifacts/classification_diagnostics.json')['threshold']
    counts=classification_counts(d.profitable_target,d.model_prediction,threshold)
    text=' '.join(x.value for x in app.markdown)
    assert f'正确识别了 {counts["identified"]} 条' in text
    assert f'另有 {counts["false_positive"]} 条' in text
    assert f'测试集结果：{len(d)} 条记录' in text
    assert any('模型评估'==item.value for item in app.title)
    assert len(app.slider)==0


def test_missing_test_predictions_has_a_status(monkeypatch,tmp_path):
    from fixtures.builders import model_view_artifacts
    model_view_artifacts(tmp_path)
    (tmp_path/'regression_predictions.csv').unlink()
    monkeypatch.setattr('venturelens.config.ARTIFACTS',tmp_path)
    app=open_app();app.sidebar.radio[0].set_value('模型评估').run()
    assert not app.exception and any('没有测试记录' in c.value for c in app.info)


@pytest.mark.parametrize('invalid_threshold',[None,1.1])
def test_missing_frozen_threshold_does_not_substitute_another_threshold(monkeypatch,tmp_path,invalid_threshold):
    from fixtures.builders import model_view_artifacts
    from venturelens.storage import write_json
    model_view_artifacts(tmp_path)
    path=tmp_path/'classification_diagnostics.json'
    if invalid_threshold is None:
        path.unlink()
    else:
        write_json(path,{**read_json(path),'threshold':invalid_threshold})
    monkeypatch.setattr('venturelens.config.ARTIFACTS',tmp_path)
    app=open_app();app.sidebar.radio[0].set_value('模型评估').run()
    app.segmented_control(key='model_task').set_value('盈利判断').run()
    assert not app.exception and any('分类阈值缺失' in c.value for c in app.info)
    assert len(app.get('plotly_chart'))==0


def test_missing_observation_file_has_a_status(monkeypatch,tmp_path):
    import shutil
    (tmp_path/'processed').mkdir()
    shutil.copyfile(ROOT/'data/processed/company_year.csv',tmp_path/'processed/company_year.csv')
    monkeypatch.setattr('venturelens.config.DATA',tmp_path)
    app=open_app();app.button(key='show_estimate').click().run()
    assert not app.exception and any('后续财年数据文件缺失' in c.value for c in app.info)


def test_retrospective_mode_uses_history_wording(monkeypatch,tmp_path):
    from fixtures.builders import model_view_artifacts
    model_view_artifacts(tmp_path,mode='retrospective')
    monkeypatch.setattr('venturelens.config.ARTIFACTS',tmp_path)
    app=open_app()
    assert app.button(key='show_estimate').label=='查看本期历史拟合'
    assert any('拟合本期营收' in item.value for item in app.caption)
    assert not any('下一财年' in item.value for item in app.caption)
    app.sidebar.radio[0].set_value('模型评估').run()
    assert not app.exception and any('历史关联分析' in c.value for c in app.info)
    assert not any('下一财年' in c.value for c in app.markdown)
    assert '滚动验证' not in app.segmented_control(key='eval_section').options


@pytest.mark.parametrize('choice',['营收预测','盈利判断'])
def test_model_details_open_only_after_request(choice):
    app=open_app('模型评估')
    app.segmented_control(key='model_task').set_value(choice).run()
    assert app.segmented_control(key='eval_section').value=='基准对照'
    assert not any('额外滚动验证' in s.value for s in app.subheader)
    app.segmented_control(key='eval_section').set_value('滚动验证').run()
    assert not app.exception and any('额外滚动验证' in s.value for s in app.subheader)
    assert any('基线年报披露' in item.value for item in app.markdown)
    app.segmented_control(key='eval_section').set_value('基准对照').run()
    assert not app.exception and not any('额外滚动验证' in s.value for s in app.subheader)


@pytest.mark.parametrize('page,key,sections',[
 ('数据探索','explore',['清洗与质量','经营分布','相关性']),
 ('企业研究','company_sub',['企业定位','经营轨迹']),
 ('统计建模','model_page',['特征工程','Logistic 概率曲面','模型实验室']),
 ('模型评估','eval_section',['模型诊断','参数解读','精简对照','滚动验证'])])
def test_switch_views(page,key,sections):
    app=open_app(page)
    for section in sections:
        app.segmented_control(key=key).set_value(section).run()
        assert not app.exception and app.get('plotly_chart')
    if page=='模型评估':
        app.segmented_control(key='model_task').set_value('盈利判断').run()
        for section in sections:
            app.segmented_control(key=key).set_value(section).run()
            assert not app.exception and app.get('plotly_chart')


def test_filters_and_empty_cross_section():
    app=open_app('数据探索')
    app.selectbox(key='fy').set_value(2013).run()
    next(w for w in app.selectbox if w.label=='净利润').set_value('盈利').run()
    assert not app.exception and any('没有匹配' in e.value for e in app.info)
    next(w for w in app.selectbox if w.label=='净利润').set_value('全部状态').run()
    app.selectbox(key='fy').set_value(2024).run()
    next(w for w in app.selectbox if w.label=='分析空间').set_value('自定义').run()
    app.selectbox(key='axis_X').set_value('net_margin').run()
    assert not app.exception and app.get('plotly_chart')
    assert len({app.selectbox(key='axis_'+k).value for k in 'XYZ'})==3


def test_lab_reset_threshold_and_saved_artifacts():
    paths=list((ROOT/'artifacts').glob('*parameters.json'))+list((ROOT/'data/processed').glob('*.csv'))
    before=[p.read_bytes() for p in paths]
    app=open_app('统计建模')
    app.toggle(key='resid').set_value(True).run()
    app.selectbox(key='regression_split').set_value('测试集').run()
    app.selectbox(key='regression_condition').set_value('本期盈利').run()
    app.segmented_control(key='unit').set_value('美元尺度').run()
    assert not app.exception
    app.segmented_control(key='model_page').set_value('Logistic 概率曲面').run()
    app.slider(key='demo_threshold').set_value(.99).run()
    assert not app.exception and any('无交线' in i.value for i in app.info)
    app.segmented_control(key='model_page').set_value('模型实验室').run()
    initial=[m.value for m in app.metric]
    app.number_input(key='scenario_rev').set_value(1000000000.).run()
    assert app.warning and initial!=[m.value for m in app.metric]
    next(w for w in app.button if '恢复企业' in w.label).click().run()
    assert not app.exception and initial==[m.value for m in app.metric]
    assert before==[p.read_bytes() for p in paths]
