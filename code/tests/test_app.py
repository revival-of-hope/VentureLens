"""真实冻结数据上的简化导航、信息量与估计时点检查。"""
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest
from venturelens.storage import read_csv, read_json
from venturelens.presentation import classification_counts

ROOT=Path(__file__).resolve().parents[2]
PAGES=['看企业','看模型效果']


def open_app():
    return AppTest.from_file(str(ROOT/'code'/'app.py'),default_timeout=45).run()


@pytest.mark.parametrize('page',PAGES)
def test_two_pages_start_with_one_chart_and_no_raw_tables(page):
    app=open_app();app.sidebar.radio[0].set_value(page).run()
    assert not app.exception,[str(e) for e in app.exception]
    assert len(app.dataframe)==0 and len(app.get('json'))==0
    assert len(app.get('plotly_chart'))==1
    assert app.sidebar.radio[0].options==PAGES
    assert len(app.expander)==0 and len(app.slider)==0


def test_default_is_one_company_with_four_metrics_and_estimate_on_request():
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
    app=open_app();app.sidebar.radio[0].set_value('看模型效果').run()
    assert not app.exception and any('模型训练结果为空' in x.value for x in app.info)


def test_customer_facing_copy_has_no_defensive_contrasts():
    phrases=['不等于','不改变','不代表','不构成','不是','不会','不将','不把','不能','不提供','不得','暂时','暂缺','暂无','可能','或许','也许','仅供','参考性','不确定','准备中','待补充']
    for path in [ROOT/'code'/'app.py',ROOT/'code'/'venturelens'/'views.py',ROOT/'code'/'venturelens'/'visuals.py',ROOT/'code'/'venturelens'/'presentation.py']:
        assert not any(phrase in path.read_text(encoding='utf-8') for phrase in phrases),path.name


def test_classification_counts_agree_with_saved_predictions():
    app=open_app();app.sidebar.radio[0].set_value('看模型效果').run()
    app.radio(key='model_task').set_value('盈利判断').run()
    assert not app.exception and len(app.get('plotly_chart'))==1
    d=read_csv(ROOT/'artifacts/classification_predictions.csv')
    threshold=read_json(ROOT/'artifacts/classification_diagnostics.json')['threshold']
    counts=classification_counts(d.profitable_target,d.model_prediction,threshold)
    text=' '.join(x.value for x in app.markdown)
    assert f'正确识别了 {counts["identified"]} 条' in text
    assert f'另有 {counts["false_positive"]} 条' in text
    assert f'测试集结果：{len(d)} 条记录' in text
    assert any('模型在测试集上的表现'==item.value for item in app.title)
    assert len(app.slider)==0


def test_missing_test_predictions_has_a_status(monkeypatch,tmp_path):
    from fixtures.builders import model_view_artifacts
    model_view_artifacts(tmp_path)
    (tmp_path/'regression_predictions.csv').unlink()
    monkeypatch.setattr('venturelens.config.ARTIFACTS',tmp_path)
    app=open_app();app.sidebar.radio[0].set_value('看模型效果').run()
    assert not app.exception and any('没有测试记录' in c.value for c in app.info)


def test_missing_frozen_threshold_does_not_substitute_another_threshold(monkeypatch,tmp_path):
    from fixtures.builders import model_view_artifacts
    model_view_artifacts(tmp_path)
    (tmp_path/'classification_diagnostics.json').unlink()
    monkeypatch.setattr('venturelens.config.ARTIFACTS',tmp_path)
    app=open_app();app.sidebar.radio[0].set_value('看模型效果').run()
    app.radio(key='model_task').set_value('盈利判断').run()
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
    app.sidebar.radio[0].set_value('看模型效果').run()
    assert not app.exception and any('历史关联分析' in c.value for c in app.info)
    assert not any('下一财年' in c.value for c in app.markdown)


@pytest.mark.parametrize('choice',['营收预测','盈利判断'])
def test_model_details_open_only_after_request(choice):
    app=open_app();app.sidebar.radio[0].set_value('看模型效果').run()
    app.radio(key='model_task').set_value(choice).run()
    assert not app.exception and len(app.tabs)==0
    assert not any('滚动时间验证'==item.value for item in app.markdown)
    app.toggle(key='show_model_details').set_value(True).run()
    assert not app.exception,[str(e) for e in app.exception]
    assert [item.label for item in app.tabs]==['模型解读','优化对照','跨年验证']
    app.toggle(key='show_model_details').set_value(False).run()
    assert not app.exception and len(app.tabs)==0
