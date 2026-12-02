"""VentureLens 的三个研究入口。"""
import pandas as pd
import streamlit as st
from venturelens.config import DATA, ARTIFACTS, FREEZE_DATE
from venturelens.storage import read_csv
from venturelens.eda import cohort_groups
from venturelens.presentation import cross_section
from venturelens.views import render_overview, render_company, render_models

st.set_page_config(page_title='VentureLens · 企业经营研究',page_icon='◈',layout='wide',initial_sidebar_state='auto')
st.markdown('''<style>
  .stApp {background:#fff}
  .block-container {padding:2.1rem 2.7rem 2rem;max-width:1380px}
  h1 {font-size:2rem!important;font-weight:650!important;letter-spacing:-.6px;margin-bottom:.3rem!important}
  h3 {font-size:1.14rem!important;font-weight:600!important;padding-top:.7rem!important}
  p {line-height:1.65}
  .lead {font-size:1.16rem;color:#405671;margin:.4rem 0 1.9rem;max-width:52rem}
  .lead strong {color:#243852;font-weight:650}
  [data-testid="stSidebar"] {background:#F0F4F8;border-right:1px solid #E5EBF2}
  [data-testid="stSidebar"] h1 {font-size:1.5rem!important;letter-spacing:-.5px}
  [data-testid="stSidebar"] [data-testid="stRadio"] {margin:1.4rem 0}
  [data-testid="stMetric"] {padding:.25rem 0 .7rem}
  [data-testid="stMetricLabel"] {color:#637287;font-size:.85rem}
  [data-testid="stMetricValue"] {font-variant-numeric:tabular-nums;font-size:1.9rem;font-weight:550;color:#243852}
  [data-testid="stMetricDelta"] {font-size:.8rem}
  [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {color:#627285!important;font-size:.8rem;line-height:1.55}
  [data-testid="stExpander"] {border-color:#E5EBF2;background:transparent}
  [data-testid="stHeader"] {background:rgba(255,255,255,.94)}
  [data-testid="stDecoration"],#MainMenu,[data-testid="stAppDeployButton"] {display:none!important}
  hr {border-color:#EBEFF4;margin:1.65rem 0}
  @media(max-width:760px) {
    .block-container {padding:1.5rem 1rem}
    h1 {font-size:1.7rem!important}
    .lead {font-size:1rem;margin-bottom:1.2rem}
    [data-testid="stMetricValue"] {font-size:1.5rem}
    .st-key-overview_metrics [data-testid="stHorizontalBlock"] {flex-wrap:nowrap;gap:.7rem}
    .st-key-overview_metrics [data-testid="stColumn"] {min-width:0!important;flex:1 1 0!important}
    .st-key-overview_metrics [data-testid="stMetricValue"] {font-size:1.25rem}
  }
</style>''',unsafe_allow_html=True)

PAGES=['经营概览','企业研究','模型表现']
st.sidebar.title('VentureLens')
st.sidebar.caption('美国年轻企业经营研究')
page=st.sidebar.radio('浏览',PAGES,key='page',label_visibility='collapsed')

@st.cache_data
def load_data(file_path,stamp):
    return read_csv(file_path)

st.title(page)
path=DATA/'processed'/'company_year.csv'
if not path.exists():
    st.info('先准备本地数据，再打开经营概览。')
    with st.expander('准备数据'):
        st.code('python code/venturelens_cli.py all --offline --from-source')
        st.caption('首次使用可按 README 下载 SEC 季度数据。')
    st.stop()
panel=load_data(str(path),path.stat().st_mtime_ns)
if panel.empty:
    st.info('样本正在准备，请查看项目的数据处理记录。');st.stop()

if page=='模型表现':
    st.sidebar.caption('回归与分类 · 固定时间划分')
    render_models(ARTIFACTS)
else:
    years=sorted(panel.fiscal_year.dropna().astype(int).unique(),reverse=True)
    completed=[y for y in years if y<int(FREEZE_DATE[:4]) and panel[panel.fiscal_year==y].cik.nunique()>=30]
    default=completed[0] if completed else years[0]
    year=st.sidebar.selectbox('财年',years,index=years.index(default),key='fiscal_year')
    with st.sidebar.expander('筛选范围'):
        scope=st.selectbox('成立年限',['0–10年','0–5年','全部年龄'],key='scope')
        scale=st.selectbox('上期营收',['全部','零营收','(0,10万]','(10万,100万]','>100万'],key='scale')
    base=panel.copy()
    if scope=='0–10年':base=base[base.company_age.between(0,10)]
    elif scope=='0–5年':base=base[base.company_age.between(0,5)]
    peer_pool=base.copy()
    if scale!='全部':base=cohort_groups(base).loc[lambda d:d.size_group==scale]
    current=cross_section(base,year)
    scope_label='全部年龄' if scope=='全部年龄' else f'成立{scope}企业'
    st.sidebar.caption(f'{year}财年 · {len(current):,} 家企业')
    if year==int(FREEZE_DATE[:4]):st.sidebar.caption('当年财年持续披露中。')
    if page=='经营概览':render_overview(current,base,panel,scope_label,DATA,ARTIFACTS)
    else:render_company(panel,current,peer_pool,scope_label,DATA,ARTIFACTS)

st.write('')
st.caption(f'SEC 年度披露 · 截至 {FREEZE_DATE} · 金额为名义 USD')
