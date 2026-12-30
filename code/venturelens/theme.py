"""Shared UI primitives. File mtimes invalidate cached frozen tables."""
import pandas as pd
import streamlit as st
from .storage import read_csv, read_json
from .config import FREEZE_DATE

# Plotly scales its 3D scene by height. On phones use a shorter canvas so
# that the entire cube, including axis titles, fits the available width.
_viewport = st.components.v2.component('venturelens_viewport', js="""
export default function({setStateValue, data}) {
    const query = window.matchMedia('(max-width: 650px)');
    const changed = () => setStateValue('narrow', query.matches);
    if (query.matches !== data) changed();
    query.addEventListener('change', changed);
    // Streamlit can replay the initial camera on a Plotly dragmode relayout.
    // Change only the active scene's interaction mode, leaving reset buttons native.
    function switchTool(event) {
        const button = event.target.closest?.('.modebar-btn[data-attr="scene.dragmode"]');
        const mode = button?.dataset.val;
        if (!['zoom', 'pan', 'orbit', 'turntable'].includes(mode)) return;
        const graph = button.closest('.js-plotly-plot');
        const layout = graph?._fullLayout;
        const scene = layout?.scene?._scene;
        // Fall back to Plotly's own handler if its internal API changes.
        if (!scene?.updateFx || !scene.getCamera || !scene.setViewport ||
            !scene.camera?.view?.setMode || !scene.camera.view.flush ||
            !scene.camera.view.lastT || !scene.camera.view.recalcMatrix ||
            !layout._modeBar?.updateActiveButton || !graph.layout?.scene) return;
        event.preventDefault();
        event.stopPropagation();
        const camera = scene.getCamera();
        graph.layout.scene.dragmode = layout.scene.dragmode = mode;
        if (mode === 'turntable' || mode === 'orbit') {
            // camera.mode schedules a 500 ms upright animation for turntable.
            // Switch controllers directly and keep the current pivot and roll.
            if (scene.camera.mode !== mode) {
                const view = scene.camera.view;
                view.setMode(mode);
                scene.setViewport({camera, aspectratio: layout.scene.aspectratio});
                // The next render samples a delayed timestamp. Discard frames
                // from the previously inactive controller before that sample.
                const now = view.lastT();
                view.flush(now);
                view.recalcMatrix(now);
            }
            scene.camera.keyBindingMode = 'rotate';
        } else {
            scene.updateFx(mode, layout.scene.hovermode);
        }
        layout.scene.camera = graph.layout.scene.camera = camera;
        layout._modeBar.updateActiveButton(button);
    }
    document.addEventListener('click', switchTool, true);
    return () => {
        document.removeEventListener('click', switchTool, true);
        query.removeEventListener('change', changed);
    };
}
""")

CSS = """
<style>
:root {--ink:#102d4d;--teal:#007f79;--muted:#586e86}
.stApp {background:#f6f8fb;color:var(--ink)}
[data-testid=stHeader] {background:transparent;height:2.8rem}
[data-testid=stDecoration],#MainMenu,[data-testid=stAppDeployButton] {display:none}
.block-container {max-width:1510px;padding:2.05rem 2.3rem 3rem}
[data-testid=stSidebar] {background:#fff;border-right:1px solid #e2e8f0;max-width:247px;min-width:225px}
[data-testid=stSidebarUserContent] {padding:.5rem .85rem}
[data-testid=stSidebarContent] [data-testid=stSidebarHeader] {height:2.8rem}
.st-key-page,.st-key-page [role=radiogroup]>div {width:100%!important}
.st-key-page [data-testid=stWidgetLabel]{display:none}
[data-testid=stSidebar] [role=radiogroup] {gap:6px}
.st-key-page [role=radiogroup] label {display:flex;align-items:center;width:100%;padding:11px 12px;border-radius:8px;color:#4b6179}
.st-key-page [role=radiogroup] label:hover {background:#eef4fa}
.st-key-page [role=radiogroup] label:has(:checked) {color:#163e70;background:#e9f0fa}
.st-key-page [role=radiogroup] label:has(:checked) p {font-weight:650}
.st-key-page [role=radiogroup] label>div>div:first-child {display:none}
.st-key-page [role=radiogroup] label:before {content:'01';margin-right:12px;font:600 13px monospace;color:#7890aa}
.st-key-page [role=radiogroup] >div:nth-child(2) label:before {content:'02'}
.st-key-page [role=radiogroup] >div:nth-child(3) label:before {content:'03'}
.st-key-page [role=radiogroup] >div:nth-child(4) label:before {content:'04'}
.st-key-page [role=radiogroup] label:has(:checked):before {color:#00877c}
.brand {font-size:23px;font-weight:760;letter-spacing:-.7px;display:flex;align-items:center;gap:9px;margin-bottom:4px}
.brand i {display:flex;align-items:end;gap:3px;background:#113761;padding:8px;border-radius:9px;height:34px}
.brand b {background:white;width:4px;height:8px;border-radius:1px}
.brand b:nth-child(2) {height:13px}.brand b:last-child {height:19px;background:#44d4bd}
.st-key-viewport {display:none}
h1 {font-size:1.83rem!important;font-weight:680!important;letter-spacing:-.5px;padding:0 0 .3rem!important}
h3 {font-size:1.12rem!important;padding:.2rem 0!important;font-weight:650!important}
.stApp [data-testid=stCaptionContainer],.stApp [data-testid=stCaptionContainer] p {opacity:1!important;color:#49617b!important;font-size:13px;line-height:1.6}
[data-testid=stMetricValue] {font-size:clamp(19px,1.75vw,28px);font-weight:650;font-variant-numeric:tabular-nums;letter-spacing:-.6px}
.st-key-strip_main [data-testid=stColumn]:last-child [data-testid=stMetricValue] p {font-size:clamp(14px,1.15vw,18px)!important;line-height:2.4}
div[class*=st-key-space] [data-testid=stHorizontalBlock] > [data-testid=stColumn]:last-child {background:#fff;border:1px solid #dfe7f1;padding:16px;border-radius:12px}
.st-key-estimate_panel {background:white}
[data-testid=stMetricLabel] p {color:var(--muted);font-size:13px}
[data-testid=stVerticalBlockBorderWrapper], [data-testid=stVerticalBlock][style*="border: 1px"],[data-testid=stExpander] {background:white;border-color:#dfe7f1!important;border-radius:12px}
div[class*=st-key-strip] {background:white;border:1px solid #dfe7f1;padding:13px 19px;border-radius:12px}
div[class*=st-key-strip] [data-testid=stColumn]+[data-testid=stColumn] {border-left:1px solid #e6ecf3;padding-left:1rem}
[data-testid=stPlotlyChart] {border-radius:12px;overflow:hidden;background:white}
[data-testid=stBaseButton-segmented_controlActive] {font-weight:650}
[data-testid=stSidebar] hr {margin:8px 0}
[data-testid=stMarkdownContainer] p {line-height:1.6}
@media(max-width:1140px) {
.block-container {padding:3.4rem 1rem 2rem}
div[class*=st-key-strip] [data-testid=stHorizontalBlock] {flex-wrap:wrap}
div[class*=st-key-strip] [data-testid=stColumn] {min-width:30%!important;flex:1 1 30%!important}
div[class*=st-key-space] > [data-testid=stLayoutWrapper] > [data-testid=stHorizontalBlock] {flex-direction:column}
div[class*=st-key-space] > [data-testid=stLayoutWrapper] > [data-testid=stHorizontalBlock] > [data-testid=stColumn] {width:100%!important}
}
@media(max-width:700px) {
h1 {font-size:1.45rem!important}
div[class*=st-key-strip] [data-testid=stColumn] {min-width:44%!important;flex:1 1 44%!important;border:0!important;padding:0!important}
}
</style>
"""

@st.cache_data(show_spinner=False, max_entries=48)
def _load(path, stamp):
    return read_csv(path)


def table(path):
    if not path.exists() or path.stat().st_size < 5:
        return pd.DataFrame()
    try:
        return _load(path, path.stat().st_mtime_ns)
    except pd.errors.EmptyDataError:
        return pd.DataFrame()


def navigation(data):
    st.markdown(CSS, unsafe_allow_html=True)
    with st.sidebar:
        viewport = _viewport(key='viewport',data=st.session_state.get('narrow_scene',False),
                             on_narrow_change=lambda: None)
        st.session_state['narrow_scene'] = bool(viewport.narrow)
    pages = ['数据探索', '企业研究', '统计建模', '模型评估']
    manifest = read_json(data/'manifest.json', {})
    files = sorted({r['quarter'] for r in manifest.get('files', []) if r.get('sha256')})
    with st.sidebar:
        st.markdown('<div class="brand"><i><b></b><b></b><b></b></i>VentureLens</div>', unsafe_allow_html=True)
        st.caption('美国众筹企业经营研究')
        st.divider()
        page = st.radio('浏览', pages, key='page', label_visibility='collapsed')
        st.divider()
        st.markdown('**SEC 年度披露**')
        if files:
            st.caption(f'{files[0]} – {files[-1]} · {len(files)} 季')
        st.caption(f'{manifest.get("freeze_date",FREEZE_DATE)} 冻结 · USD')
        if manifest.get('source'):
            st.link_button('查看 SEC 数据源 ↗', manifest['source'])
    st.title(page)
    return page


def strip(key, items):
    with st.container(key='strip_'+key):
        for col, (title, value) in zip(st.columns(len(items)),items):
            col.metric(title, value)


def choose(key, options, default=None, label='切换分析'):
    return st.segmented_control(label, options, default=default or options[0], required=True,
                                key=key, label_visibility='collapsed', wrap=True)


def space(key):
    with st.container(key='space_'+key):
        return st.columns([2.55,1], gap='medium')


def plot(fig, key, spatial=False):
    config = dict(displaylogo=False, displayModeBar='hover', scrollZoom=spatial,
                  responsive=True, toImageButtonOptions=dict(filename='VentureLens_'+key,scale=2))
    if spatial:
        if st.session_state.get('narrow_scene'):
            fig.update_layout(height=355,legend_font_size=10,scene_camera_center_z=-.08)
            for key_axis in ('xaxis','yaxis','zaxis'):
                fig.layout.scene[key_axis].update(tickfont_size=9,title_font_size=10)
            key += '_narrow'
        fig.update_layout(uirevision=key,scene_uirevision=key)
    st.plotly_chart(fig, width='stretch', theme=None, key=key, config=config)


def download(frame, key, label='下载当前数据 CSV'):
    st.download_button(label, frame.to_csv(index=False).encode('utf-8-sig'),
                       file_name=key+'.csv', mime='text/csv', key='csv_'+key, on_click='ignore')


def canvas(fig, key, spatial=True):
    plot(fig, key, spatial)
    if spatial:
        st.caption('拖动旋转 · 滚轮缩放 · 悬停查数 · 双击恢复视角 · 右上角全屏')


def rebuild():
    st.code('uv run --frozen python code/venturelens_cli.py all --offline --from-source')
