"""使用真实冻结数据或明确空状态检查五页；不创建模拟分析样本。"""
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest

@pytest.mark.parametrize('page',['数据概览与质量','市场经营全景','企业研究','回归与分类建模','经营潜力评估'])
def test_five_pages_start(page):
    root=Path(__file__).resolve().parents[2]
    app=AppTest.from_file(str(root/'code'/'app.py'),default_timeout=45).run()
    app.sidebar.radio[0].set_value(page).run()
    assert not app.exception, [str(e) for e in app.exception]

def test_empty_search_does_not_crash():
    root=Path(__file__).resolve().parents[2]
    app=AppTest.from_file(str(root/'code'/'app.py'),default_timeout=45).run()
    if app.sidebar.text_input:
        app.sidebar.text_input[0].set_value('NO_MATCH_EXPECTED_8f019d').run()
        for page in ['市场经营全景','企业研究','经营潜力评估']:
            app.sidebar.radio[0].set_value(page).run()
            assert not app.exception

def test_assessment_obeys_old_fiscal_year():
    root=Path(__file__).resolve().parents[2]
    app=AppTest.from_file(str(root/'code'/'app.py'),default_timeout=45).run()
    app.sidebar.selectbox[0].set_value(2020).run()
    app.sidebar.radio[0].set_value('经营潜力评估').run()
    selector=app.selectbox(key='assessment_company')
    selector.set_value('0001532978').run()
    assert not app.exception
    baseline=[c.value for c in app.caption if '基线财年期末' in c.value]
    assert len(baseline)==1 and '2020-' in baseline[0] and '2025-' not in baseline[0]

def test_missing_frozen_data_has_rebuild_instructions(monkeypatch,tmp_path):
    monkeypatch.setattr('venturelens.config.DATA',tmp_path)
    root=Path(__file__).resolve().parents[2]
    app=AppTest.from_file(str(root/'code'/'app.py'),default_timeout=45).run()
    assert not app.exception and any('真实冻结样本' in x.value for x in app.warning)

def test_blocked_model_stops_estimation(monkeypatch,tmp_path):
    from venturelens.storage import write_json
    from fixtures.builders import blocked_model_card
    write_json(tmp_path/'model_card.json',blocked_model_card())
    monkeypatch.setattr('venturelens.config.ARTIFACTS',tmp_path)
    root=Path(__file__).resolve().parents[2]
    app=AppTest.from_file(str(root/'code'/'app.py'),default_timeout=45).run()
    app.sidebar.radio[0].set_value('经营潜力评估').run()
    assert not app.exception and any('暂不输出' in x.value for x in app.warning)
