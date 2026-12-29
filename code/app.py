"""VentureLens reads the local snapshot only."""
import streamlit as st
from venturelens.config import DATA, ARTIFACTS, FREEZE_DATE
from venturelens.theme import navigation, table, rebuild
from venturelens.storage import read_json

st.set_page_config(page_title='VentureLens · 企业经营研究', layout='wide', initial_sidebar_state='auto')
page = navigation(DATA)
path = DATA/'processed'/'company_year.csv'
panel = table(path)
if panel.empty:
    st.info('企业数据文件为空，请重新生成分析数据。' if path.exists() else '请先准备本地数据，再查看企业。')
    rebuild()
    st.stop()

card = read_json(ARTIFACTS/'model_card.json', {})
if page == '数据探索':
    from venturelens.exploration import render_exploration
    render_exploration(panel, DATA, ARTIFACTS)
elif page == '企业研究':
    from venturelens.views import render_company
    render_company(panel, DATA, ARTIFACTS)
elif card.get('status') != 'trained':
    st.info('模型训练结果为空，请检查建模可行性与训练产物。')
    rebuild()
elif page == '统计建模':
    from venturelens.modeling import render_modeling
    if card.get('mode') != 'forward':
        st.info('当前为报告内历史关联分析，已停用前瞻曲面与实验室。')
    else:
        render_modeling(panel, DATA, ARTIFACTS)
else:
    from venturelens.evaluation import render_evaluation
    render_evaluation(DATA, ARTIFACTS, card)

st.caption(f'SEC · Regulation Crowdfunding　/　冻结日 {FREEZE_DATE}　/　名义 USD　/　研究范围限公开申报企业。')
