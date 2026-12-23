"""两页：看一家企业，再了解模型效果。"""

import streamlit as st
from venturelens.config import DATA, ARTIFACTS, FREEZE_DATE
from venturelens.storage import read_csv
from venturelens.views import render_company, render_models

st.set_page_config(
    page_title="VentureLens · 看懂企业经营", layout="wide", initial_sidebar_state="auto"
)
st.markdown(
    """<style>
  .stApp {background:#fff;color:#243852}
  .block-container {padding:1.8rem 2.3rem 2rem;max-width:1040px}
  h1 {font-size:1.8rem!important;font-weight:600!important;margin-bottom:.4rem!important}
  h3 {font-size:1.15rem!important;font-weight:600!important;padding-top:.7rem!important}
  p {line-height:1.7}
  [data-testid="stSidebar"] {background:#F4F7FA;border-right:1px solid #E5EBF2;min-width:210px;max-width:250px}
  [data-testid="stSidebar"] h1 {font-size:1.35rem!important}
  [data-testid="stMetric"] {padding:.2rem 0}
  [data-testid="stMetricValue"] {font-size:1.6rem;font-weight:550;font-variant-numeric:tabular-nums;color:#243852}
  [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {color:#52647A!important;font-size:.8rem;line-height:1.5;opacity:1}
  [data-testid="stHeader"] {background:rgba(255,255,255,.95)}
  [data-testid="stDecoration"],#MainMenu,[data-testid="stAppDeployButton"] {display:none!important}
  .st-key-company_metrics {margin:.8rem 0 1.4rem}
  @media(max-width:760px) {
    .block-container {padding:1.3rem 1rem}
    h1 {font-size:1.5rem!important}
    .st-key-company_metrics [data-testid="stHorizontalBlock"] {flex-wrap:wrap;gap:.8rem}
    .st-key-company_metrics [data-testid="stColumn"] {min-width:calc(50% - .8rem)!important;flex:1 1 40%!important}
    [data-testid="stMetricValue"] {font-size:1.4rem}
  }
</style>""",
    unsafe_allow_html=True,
)

PAGES = ["看企业", "看模型效果"]
st.sidebar.title("VentureLens")
st.sidebar.caption("从一家公司开始，读懂收入和赚亏。")
page = st.sidebar.radio("浏览", PAGES, key="page", label_visibility="collapsed")
st.sidebar.caption("2 个模型：多元线性回归、逻辑回归。")


@st.cache_data
def load_data(file_path, stamp):
    return read_csv(file_path)


st.title("企业年报中的实际经营数据" if page == "看企业" else "模型在测试集上的表现")
path = DATA / "processed" / "company_year.csv"
if not path.exists():
    st.info("请先准备本地数据，再查看企业。")
    st.code(
        "uv run --frozen python code/venturelens_cli.py all --offline --from-source"
    )
    st.stop()
panel = load_data(str(path), path.stat().st_mtime_ns)
if panel.empty:
    st.info("企业数据文件为空，请重新生成分析数据。")
    st.stop()
if page == "看企业":
    render_company(panel, DATA, ARTIFACTS)
else:
    render_models(ARTIFACTS)
st.write("")
