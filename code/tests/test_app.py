"""真实冻结数据上的导航、文案和企业时点检查。"""
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[2]
PAGES=['经营概览','企业研究','模型表现']

def open_app():
    return AppTest.from_file(str(ROOT/'code'/'app.py'),default_timeout=45).run()

@pytest.mark.parametrize('page',PAGES)
def test_three_pages_start_with_charts_and_no_raw_tables(page):
    app=open_app();app.sidebar.radio[0].set_value(page).run()
    assert not app.exception,[str(e) for e in app.exception]
    assert len(app.dataframe)==0
    assert len(app.get('json'))==0
    assert len(app.get('plotly_chart'))>=2
    assert app.sidebar.radio[0].options==PAGES

def test_empty_company_search_does_not_crash():
    app=open_app();app.sidebar.radio[0].set_value('企业研究').run()
    app.text_input(key='company_search').set_value('NO_MATCH_EXPECTED_8f019d').run()
    assert not app.exception and any('匹配结果' in item.value for item in app.info)

def test_estimate_keeps_selected_fiscal_year():
    app=open_app();app.sidebar.selectbox[0].set_value(2020).run()
    app.sidebar.radio[0].set_value('企业研究').run()
    app.selectbox(key='company').set_value('0001532978').run()
    assert not app.exception
    captions=[c.value for c in app.caption if '估计依据' in c.value]
    assert len(captions)==1 and '2020-' in captions[0] and '2025-' not in captions[0]

def test_missing_frozen_data_has_preparation_help(monkeypatch,tmp_path):
    monkeypatch.setattr('venturelens.config.DATA',tmp_path)
    app=open_app()
    assert not app.exception and any('准备本地数据' in x.value for x in app.info)

def test_blocked_model_shows_preparation_status(monkeypatch,tmp_path):
    from venturelens.storage import write_json
    from fixtures.builders import blocked_model_card
    write_json(tmp_path/'model_card.json',blocked_model_card())
    monkeypatch.setattr('venturelens.config.ARTIFACTS',tmp_path)
    app=open_app();app.sidebar.radio[0].set_value('模型表现').run()
    assert not app.exception and any('准备中' in x.value for x in app.info)

def test_customer_facing_copy_has_no_defensive_contrasts():
    phrases=['不等于','不改变','不代表','不构成','不是','不会','不将','不把','不能','不提供','不得']
    for path in [ROOT/'code'/'app.py',ROOT/'code'/'venturelens'/'views.py',ROOT/'code'/'venturelens'/'visuals.py']:
        source=path.read_text(encoding='utf-8')
        assert not any(phrase in source for phrase in phrases),path.name

def test_classification_view_and_threshold_interaction():
    app=open_app();app.sidebar.radio[0].set_value('模型表现').run()
    app.session_state['model_task']='盈利判断';app.run()
    assert not app.exception
    app.slider(key='threshold').set_value(.5).run()
    assert not app.exception and len(app.dataframe)==0
    assert any('50%' in c.value and '正式评估分界' in c.value for c in app.caption)

def test_partial_model_files_keep_threshold_view_available(monkeypatch,tmp_path):
    from fixtures.builders import model_view_artifacts
    model_view_artifacts(tmp_path)
    monkeypatch.setattr('venturelens.config.ARTIFACTS',tmp_path)
    app=open_app();app.sidebar.radio[0].set_value('模型表现').run()
    app.session_state['model_task']='盈利判断';app.run()
    assert not app.exception
    assert any('曲线资料待补充' in c.value for c in app.caption)

def test_retrospective_mode_is_named_as_history(monkeypatch,tmp_path):
    from fixtures.builders import model_view_artifacts
    model_view_artifacts(tmp_path,mode='retrospective')
    monkeypatch.setattr('venturelens.config.ARTIFACTS',tmp_path)
    app=open_app();app.sidebar.radio[0].set_value('模型表现').run()
    assert not app.exception
    assert any('历史关联分析' in c.value for c in app.caption)

def test_unavailable_parameter_intervals_have_a_status(monkeypatch,tmp_path):
    from fixtures.builders import model_view_artifacts
    model_view_artifacts(tmp_path,inference=False)
    monkeypatch.setattr('venturelens.config.ARTIFACTS',tmp_path)
    app=open_app();app.sidebar.radio[0].set_value('模型表现').run()
    assert not app.exception
    assert any('参数区间暂缺' in c.value for c in app.caption)
    assert not any('横线为95%' in c.value for c in app.caption)
