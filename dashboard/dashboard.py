"""
핀테크 광고 성과 대시보드 + 데이터 파이프라인 시각화
────────────────────────────────────────────────────────────
- raw_data/channel/*_channel.csv  +  raw_data/appsflyer/*_appsflyer.csv
- 조인 키: 일 / 채널 / 캠페인 / 그룹 / 소재
- ROAS = AppsFlyer 구매매출 / 채널 비용   (docs/kpi-rules.md)
- 네이버 브랜드KW 분리 (포함/제외 토글)

실행:  cd dashboard && streamlit run dashboard.py
"""

import glob
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="핀테크 광고 대시보드", layout="wide", page_icon="💳",
                   initial_sidebar_state="expanded")

# ════════════════════════════════════════════════════════════
# 디자인 토큰 (OLED Dark)
# ════════════════════════════════════════════════════════════
BG, CARD, SB        = "#0A0A14", "#111120", "#0D0D1A"
BDR, BDR2           = "rgba(255,255,255,0.06)", "rgba(255,255,255,0.11)"
CYAN, EMERALD       = "#00C2FF", "#10B981"
AMBER, INDIGO, ROSE = "#F59E0B", "#818CF8", "#FB7185"
T1, T2, T3          = "rgba(255,255,255,0.92)", "rgba(255,255,255,0.52)", "rgba(255,255,255,0.28)"

CH_COLORS = {"구글": CYAN, "메타": INDIGO, "네이버": EMERALD, "카카오": AMBER}
TYPE_COLORS = {"VID": CYAN, "IMG": INDIGO, "CRS": EMERALD, "TXT": AMBER}

MEDIA_MAP = {
    "googleadwords_int": "구글", "Google Ads": "구글",
    "Facebook Ads": "메타", "meta_int": "메타",
    "naver_search": "네이버", "naver_int": "네이버",
    "kakao_int": "카카오",
}
JOIN_KEYS = ["일", "채널", "캠페인", "그룹", "소재"]
BRAND_KW_CAMPAIGN = "NVR_CMP_01_브랜드KW"

DATA_ROOT = Path(__file__).parent.parent / "raw_data"
CH_DIR, AF_DIR = DATA_ROOT / "channel", DATA_ROOT / "appsflyer"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&family=DM+Mono:wght@400;500&display=swap');
html, body, [class*="css"] {{ font-family:'DM Sans','Pretendard',-apple-system,sans-serif !important; }}
[data-testid="stAppViewContainer"],[data-testid="stMain"],.main {{ background:{BG} !important; }}
[data-testid="stHeader"] {{ background:transparent !important; }}
.block-container {{ padding:1.5rem 2rem 3rem !important; max-width:1680px !important; }}
[data-testid="stSidebar"] {{ background:{SB} !important; border-right:1px solid {BDR} !important; }}
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3 {{
  color:{T1} !important; font-size:.95rem !important; font-weight:600 !important;
  padding-bottom:.7rem !important; border-bottom:1px solid {BDR} !important; margin-bottom:1rem !important; }}
[data-testid="stSidebar"] label {{ color:{T3} !important; font-size:.7rem !important; font-weight:600 !important;
  text-transform:uppercase !important; letter-spacing:.08em !important; }}
[data-testid="stSidebar"] p,[data-testid="stSidebar"] li {{ color:{T2} !important; font-size:.8rem !important; }}
.stTabs [data-baseweb="tab-list"] {{ border-bottom:1px solid {BDR} !important; gap:2px !important; }}
.stTabs [data-baseweb="tab"] {{ background:transparent !important; color:{T3} !important; font-size:.82rem !important;
  font-weight:500 !important; padding:.55rem .9rem !important; }}
.stTabs [aria-selected="true"][data-baseweb="tab"] {{ color:{CYAN} !important; background:rgba(0,194,255,.05) !important; }}
.stTabs [data-baseweb="tab-highlight"] {{ background:{CYAN} !important; height:2px !important; }}
.stTabs [data-baseweb="tab-border"] {{ display:none !important; }}
[data-testid="stPlotlyChart"]>div {{ background:{CARD} !important; border:1px solid {BDR} !important;
  border-radius:14px !important; overflow:hidden !important; }}
[data-testid="stDataFrame"] {{ background:{CARD} !important; border:1px solid {BDR} !important;
  border-radius:12px !important; overflow:hidden !important; }}
[data-testid="stDataFrame"] th {{ background:rgba(255,255,255,.025) !important; color:{T3} !important;
  font-size:.68rem !important; text-transform:uppercase !important; letter-spacing:.06em !important;
  border-bottom:1px solid {BDR} !important; }}
[data-testid="stDataFrame"] td {{ color:{T1} !important; font-size:.84rem !important; border-color:{BDR} !important;
  font-family:'DM Mono',monospace !important; font-variant-numeric:tabular-nums !important; }}
[data-baseweb="select"]>div:first-child,[data-testid="stDateInput"] input {{ background:{CARD} !important;
  border-color:{BDR2} !important; color:{T1} !important; border-radius:10px !important; }}
[data-baseweb="menu"] {{ background:#14142A !important; border:1px solid {BDR2} !important; }}
[data-baseweb="option"] {{ color:{T1} !important; }}
[data-baseweb="option"]:hover {{ background:rgba(0,194,255,.08) !important; }}
[data-baseweb="tag"] {{ background:rgba(0,194,255,.12) !important; color:{CYAN} !important;
  border:1px solid rgba(0,194,255,.25) !important; }}
[data-testid="stRadio"]>div {{ gap:.4rem !important; }}
[data-testid="stRadio"]>div>label {{ background:{CARD} !important; border:1px solid {BDR} !important;
  border-radius:8px !important; color:{T2} !important; padding:.3rem .8rem !important; font-size:.8rem !important; }}
[data-testid="stRadio"]>div>label:has(input:checked) {{ border-color:rgba(0,194,255,.4) !important;
  background:rgba(0,194,255,.08) !important; color:{CYAN} !important; }}
[data-testid="stExpander"] {{ background:{CARD} !important; border:1px solid {BDR} !important; border-radius:12px !important; }}
[data-testid="stExpander"] summary {{ color:{T2} !important; font-size:.84rem !important; }}
[data-testid="stDownloadButton"] button,.stButton button {{ background:rgba(0,194,255,.08) !important;
  border:1px solid rgba(0,194,255,.28) !important; color:{CYAN} !important; border-radius:10px !important;
  font-weight:600 !important; font-size:.82rem !important; }}
[data-testid="stMetricValue"] {{ font-size:1.5rem !important; font-weight:700 !important;
  font-variant-numeric:tabular-nums !important; letter-spacing:-.02em !important; }}
[data-testid="stMetricLabel"] {{ color:{T3} !important; }}
hr {{ border-color:{BDR} !important; margin:1rem 0 !important; }}
::-webkit-scrollbar {{ width:4px; height:4px; }}
::-webkit-scrollbar-thumb {{ background:rgba(255,255,255,.1); border-radius:4px; }}

.kpi-grid {{ display:grid; grid-template-columns:repeat(var(--n,5),1fr); gap:10px; margin-bottom:1.2rem; }}
.kpi-card {{ background:{CARD}; border:1px solid {BDR}; border-radius:14px; padding:16px 18px; position:relative; overflow:hidden; }}
.kpi-card::after {{ content:''; position:absolute; top:0; left:0; right:0; height:1px;
  background:linear-gradient(90deg,transparent,rgba(255,255,255,.09),transparent); }}
.kpi-dot {{ width:6px; height:6px; border-radius:9px; display:inline-block; margin-bottom:10px; }}
.kpi-label {{ font-size:.64rem; font-weight:600; letter-spacing:.1em; text-transform:uppercase; color:{T3}; margin-bottom:8px; }}
.kpi-value {{ font-size:1.45rem; font-weight:700; letter-spacing:-.03em; line-height:1; font-variant-numeric:tabular-nums; }}
.kpi-sub {{ font-size:.68rem; color:{T3}; margin-top:5px; }}
.eyebrow {{ display:inline-block; font-size:.6rem; font-weight:600; letter-spacing:.14em; text-transform:uppercase;
  color:{CYAN}; background:rgba(0,194,255,.08); border:1px solid rgba(0,194,255,.2); border-radius:9px;
  padding:2px 10px; margin-bottom:7px; }}
.sec-title {{ font-size:1.05rem; font-weight:600; color:{T1}; letter-spacing:-.02em; margin:0 0 1rem; }}
.clbl {{ font-size:.66rem; font-weight:600; letter-spacing:.1em; text-transform:uppercase; color:{T3};
  margin:0 0 4px 4px; }}
.step-card {{ background:{CARD}; border:1px solid {BDR}; border-radius:14px; padding:18px 22px; margin-bottom:14px; position:relative; }}
.step-card::before {{ content:''; position:absolute; left:0; top:14px; bottom:14px; width:3px; border-radius:3px;
  background:var(--accent,{CYAN}); }}
.step-head {{ display:flex; align-items:center; gap:10px; margin-bottom:12px; }}
.step-no {{ font-family:'DM Mono',monospace; font-size:.72rem; font-weight:600; color:var(--accent,{CYAN});
  background:rgba(0,194,255,.1); border:1px solid rgba(0,194,255,.25); border-radius:7px; padding:2px 8px; }}
.step-title {{ font-size:.95rem; font-weight:600; color:{T1}; }}
.step-desc {{ font-size:.78rem; color:{T2}; margin-bottom:10px; line-height:1.5; }}
.pill {{ display:inline-block; padding:2px 9px; border-radius:9px; font-size:.74rem; font-weight:600;
  font-variant-numeric:tabular-nums; font-family:'DM Mono',monospace; }}
.pill-ok {{ background:rgba(16,185,129,.15); color:{EMERALD}; }}
.pill-warn {{ background:rgba(245,158,11,.15); color:{AMBER}; }}
.pill-bad {{ background:rgba(251,113,133,.15); color:{ROSE}; }}
.flow {{ display:flex; align-items:center; gap:0; flex-wrap:wrap; margin:6px 0 18px; }}
.flow-node {{ background:{CARD}; border:1px solid {BDR2}; border-radius:11px; padding:9px 15px;
  font-size:.76rem; font-weight:500; color:{T1}; }}
.flow-node small {{ display:block; color:{T3}; font-size:.62rem; font-family:'DM Mono',monospace; margin-top:2px; }}
.flow-arrow {{ color:{T3}; font-size:1.1rem; padding:0 9px; }}
</style>
""", unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════
# ETL 단계별 함수 (파이프라인 탭에서 각 단계 산출물 노출)
# ════════════════════════════════════════════════════════════
@st.cache_data(ttl=300)
def step0_load_raw():
    """Step 0 — raw CSV 적재 (원본 그대로)"""
    ch_files = sorted(glob.glob(str(CH_DIR / "*_channel.csv")))
    af_files = sorted(glob.glob(str(AF_DIR / "*_appsflyer.csv")))
    if not ch_files or not af_files:
        return None, None, [], []
    ch = pd.concat([pd.read_csv(f, encoding="utf-8-sig") for f in ch_files], ignore_index=True)
    af = pd.concat([pd.read_csv(f, encoding="utf-8-sig") for f in af_files], ignore_index=True)
    ch.columns, af.columns = ch.columns.str.strip(), af.columns.str.strip()
    return ch, af, ch_files, af_files


def step1_normalize(af: pd.DataFrame):
    """Step 1 — AF 미디어소스 → 채널 한글 정규화"""
    af = af.copy()
    af["채널"] = af["미디어소스"].map(MEDIA_MAP).fillna(af["미디어소스"])
    return af


def step2_join(ch: pd.DataFrame, af: pd.DataFrame):
    """Step 2 — 5키 조인 (how=left, 채널 비용 기준)"""
    ch2 = ch.rename(columns={"클릭": "클릭_ch", "회원가입": "회원가입_ch",
                             "구매": "구매_ch", "구매매출": "구매매출_ch"})
    af2 = af.rename(columns={"클릭": "클릭_af", "회원가입": "회원가입_af",
                             "구매": "구매_af", "구매매출": "구매매출_af"}).drop(columns=["미디어소스"])
    df = pd.merge(ch2, af2, on=JOIN_KEYS, how="left")
    df["일"] = pd.to_datetime(df["일"])
    return df


def step3_quality(df: pd.DataFrame) -> dict:
    """Step 3 — 품질 체크 (docs/kpi-rules.md §5)"""
    gap = (df["클릭_ch"] - df["클릭_af"]).abs() / df["클릭_ch"].replace(0, float("nan")) * 100
    return {
        "비용0": df[df["비용"] == 0],
        "AF미매칭": df[df["구매_af"].isna()],
        "클릭괴리": df[gap > 20],
        "괴리평균": gap.mean(),
    }


def step4_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Step 4 — ROAS(AF 기준) + 보조지표"""
    df = df.copy()
    cost = df["비용"].replace(0, float("nan"))
    df["ROAS"]   = (df["구매매출_af"] / cost).round(2)            # 주력: AF 기준
    df["ROAS_ch"] = (df["구매매출_ch"] / cost).round(2)           # 비교용
    df["CTR"]    = (df["클릭_ch"] / df["노출"].replace(0, float("nan")) * 100).round(2)
    df["CVR"]    = (df["구매_af"] / df["클릭_ch"].replace(0, float("nan")) * 100).round(2)
    df["CPA"]    = (df["비용"] / df["구매_af"].replace(0, float("nan"))).round(0)
    df["가입CVR"] = (df["회원가입_af"] / df["클릭_ch"].replace(0, float("nan")) * 100).round(2)
    df["소재타입"] = df["소재"].str.extract(r"^(VID|IMG|CRS|TXT)")
    df["month"]  = df["일"].dt.to_period("M").astype(str)
    return df


# ── 파이프라인 실행 ──
ch_raw, af_raw, ch_files, af_files = step0_load_raw()
if ch_raw is None:
    st.error(f"raw 데이터 없음 → `{CH_DIR}` / `{AF_DIR}`\n파일명: `YYYY-MM-DD_channel.csv` / `YYYY-MM-DD_appsflyer.csv`")
    st.stop()

af_norm = step1_normalize(af_raw)
df_join = step2_join(ch_raw, af_norm)
qa = step3_quality(df_join)
df_full = step4_metrics(df_join)


# ════════════════════════════════════════════════════════════
# 사이드바 필터
# ════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("### 필터")
    dmin, dmax = df_full["일"].min().date(), df_full["일"].max().date()
    dr = st.date_input("날짜 범위", value=(dmin, dmax), min_value=dmin, max_value=dmax)
    if isinstance(dr, tuple) and len(dr) == 2:
        sd, ed = pd.Timestamp(dr[0]), pd.Timestamp(dr[1])
    else:
        sd, ed = pd.Timestamp(dmin), pd.Timestamp(dmax)

    chs = st.multiselect("채널", sorted(df_full["채널"].unique()), default=sorted(df_full["채널"].unique()))

    st.markdown("---")
    brand_mode = st.radio("네이버 브랜드KW", ["포함", "제외"], horizontal=True,
                          help="브랜드KW는 ROAS가 구조적으로 매우 높아(>100) 전체 성과를 왜곡합니다.")

    st.markdown("---")
    if st.button("🔄 데이터 새로고침", width="stretch"):
        st.cache_data.clear()
        st.rerun()
    st.markdown(f"<p>기간 {dmin} ~ {dmax}<br>원본 {len(df_full):,}행 · {df_full['일'].nunique()}일</p>",
                unsafe_allow_html=True)

# 필터 적용
df = df_full[(df_full["일"] >= sd) & (df_full["일"] <= ed) & (df_full["채널"].isin(chs))].copy()
if brand_mode == "제외":
    df = df[df["캠페인"] != BRAND_KW_CAMPAIGN]


# ════════════════════════════════════════════════════════════
# 공통 헬퍼
# ════════════════════════════════════════════════════════════
def fmt_won(n):
    if n >= 1e8: return f"{n/1e8:.1f}억원"
    if n >= 1e4: return f"{n/1e4:.0f}만원"
    return f"{n:,.0f}원"

def fmt_num(n):
    if n >= 1e8: return f"{n/1e8:.1f}억"
    if n >= 1e4: return f"{n/1e4:.0f}만"
    return f"{n:,.0f}"

def kpi(label, value, sub="", color=T1, dot=None):
    d = f'<div class="kpi-dot" style="background:{dot}"></div>' if dot else ""
    s = f'<div class="kpi-sub">{sub}</div>' if sub else ""
    return f'<div class="kpi-card">{d}<div class="kpi-label">{label}</div><div class="kpi-value" style="color:{color}">{value}</div>{s}</div>'

def eyebrow(tag, title):
    st.markdown(f'<div class="eyebrow">{tag}</div><p class="sec-title">{title}</p>', unsafe_allow_html=True)

def clbl(t):
    st.markdown(f'<div class="clbl">{t}</div>', unsafe_allow_html=True)

def theme(fig, h=None):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=T2, family="DM Sans,sans-serif", size=11),
        xaxis=dict(gridcolor="rgba(255,255,255,.04)", linecolor="rgba(255,255,255,.06)",
                   tickfont=dict(color=T3, size=10), title_font=dict(color=T3, size=11)),
        yaxis=dict(gridcolor="rgba(255,255,255,.04)", linecolor="rgba(255,255,255,.06)",
                   tickfont=dict(color=T3, size=10), title_font=dict(color=T3, size=11)),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=T2, size=10),
                    orientation="h", yanchor="bottom", y=1.02, x=0),
        margin=dict(l=6, r=6, t=34, b=6),
        hoverlabel=dict(bgcolor="#1A1A2E", bordercolor=BDR, font_color=T1, font_size=12),
        colorway=[CYAN, INDIGO, EMERALD, AMBER, ROSE],
    )
    if h: fig.update_layout(height=h)
    return fig

PLT = {"displayModeBar": False}


# ════════════════════════════════════════════════════════════
# 탭 본문 — 함수로 추출 (조건부 렌더링: 보이는 탭만 실행)
# ════════════════════════════════════════════════════════════

# ── 종합 대시보드 (Overview) — 핵심 지표를 한 화면에 ──────────────
def render_overview():
    eyebrow("Overview", "종합 대시보드")

    # ── KPI 행 ──
    imp, click, cost = df["노출"].sum(), df["클릭_ch"].sum(), df["비용"].sum()
    pur, rev, reg = df["구매_af"].sum(), df["구매매출_af"].sum(), df["회원가입_af"].sum()
    roas = rev / cost if cost else 0
    ctr  = click / imp * 100 if imp else 0
    cpa  = cost / pur if pur else 0
    st.markdown('<div class="kpi-grid" style="--n:6">'
        + kpi("총 광고비", fmt_won(cost), "집행 합계", AMBER, AMBER)
        + kpi("ROAS", f"{roas:.2f}", "AF매출 / 비용", EMERALD, EMERALD)
        + kpi("노출", fmt_num(imp), f"CTR {ctr:.2f}%", CYAN, CYAN)
        + kpi("회원가입", fmt_num(reg), "AF 기준", T1, T2)
        + kpi("구매(AF)", fmt_num(pur), f"CPA {cpa:,.0f}원", INDIGO, INDIGO)
        + kpi("매출(AF)", fmt_won(rev), "어트리뷰션", EMERALD, EMERALD)
        + '</div>', unsafe_allow_html=True)

    # ── 사전 집계 ──
    daily = df.groupby("일").agg(비용=("비용", "sum"), 매출=("구매매출_af", "sum")).reset_index()
    daily["ROAS"] = (daily["매출"] / daily["비용"]).round(2)
    ca = df.groupby("채널").agg(비용=("비용", "sum"), 매출=("구매매출_af", "sum"),
                              구매=("구매_af", "sum")).reset_index()
    ca["ROAS"] = (ca["매출"] / ca["비용"]).round(2)
    obj = df.groupby("캠페인목적").agg(비용=("비용", "sum"), 매출=("구매매출_af", "sum")).reset_index()
    obj["ROAS"] = (obj["매출"] / obj["비용"]).round(2)
    ty = df.groupby("소재타입").agg(비용=("비용", "sum"), 매출=("구매매출_af", "sum")).reset_index()
    ty["ROAS"] = (ty["매출"] / ty["비용"]).round(2)

    # ── Row 1: 일별 추이(넓게) + 채널 매출 비중 ──
    r1c1, r1c2 = st.columns([2, 1])
    with r1c1:
        clbl("일별 비용 · 매출(AF) 추이")
        fig = go.Figure()
        fig.add_bar(x=daily["일"], y=daily["비용"], name="비용", marker_color="rgba(245,158,11,.5)")
        fig.add_scatter(x=daily["일"], y=daily["매출"], name="매출(AF)", line=dict(color=CYAN, width=2), yaxis="y2")
        fig.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False, tickfont=dict(color=T3, size=10)))
        st.plotly_chart(theme(fig, 290), width="stretch", config=PLT)
    with r1c2:
        clbl("채널별 매출 비중")
        figp = px.pie(ca, names="채널", values="매출", hole=.55, color="채널", color_discrete_map=CH_COLORS)
        figp.update_traces(textfont_color=T1, textinfo="percent+label",
                           marker=dict(line=dict(color=BG, width=2)))
        figp.update_layout(showlegend=False)
        st.plotly_chart(theme(figp, 290), width="stretch", config=PLT)

    # ── Row 2: 채널 / 캠페인목적 / 소재타입 ROAS ──
    r2c1, r2c2, r2c3 = st.columns(3)
    with r2c1:
        clbl("채널별 ROAS")
        f1 = px.bar(ca.sort_values("ROAS"), x="채널", y="ROAS", color="채널",
                    color_discrete_map=CH_COLORS, text_auto=".1f")
        f1.update_traces(marker_line_width=0, textfont_color=T1)
        f1.update_layout(showlegend=False)
        st.plotly_chart(theme(f1, 260), width="stretch", config=PLT)
    with r2c2:
        clbl("캠페인 목적별 ROAS")
        f2 = px.bar(obj.sort_values("ROAS"), x="캠페인목적", y="ROAS",
                    text_auto=".1f", color_discrete_sequence=[INDIGO])
        f2.update_traces(marker_line_width=0, textfont_color=T1)
        f2.update_xaxes(tickangle=25)
        st.plotly_chart(theme(f2, 260), width="stretch", config=PLT)
    with r2c3:
        clbl("소재 타입별 ROAS")
        f3 = px.bar(ty.sort_values("ROAS"), x="소재타입", y="ROAS", color="소재타입",
                    color_discrete_map=TYPE_COLORS, text_auto=".1f")
        f3.update_traces(marker_line_width=0, textfont_color=T1)
        f3.update_layout(showlegend=False)
        st.plotly_chart(theme(f3, 260), width="stretch", config=PLT)

    # ── Row 3: 채널 요약 테이블 + TOP 소재 ──
    r3c1, r3c2 = st.columns(2)
    with r3c1:
        clbl("채널 요약")
        cad = ca.sort_values("ROAS", ascending=False).copy()
        cad["비용"] = cad["비용"].apply(fmt_won)
        cad["매출"] = cad["매출"].apply(fmt_won)
        cad["구매"] = cad["구매"].apply(lambda x: f"{x:,}")
        st.dataframe(cad[["채널", "비용", "매출", "구매", "ROAS"]].set_index("채널"),
                     width="stretch", height=160)
    with r3c2:
        clbl("매출 TOP 5 소재")
        top = (df.groupby(["소재타입", "소재"]).agg(매출=("구매매출_af", "sum"), 비용=("비용", "sum"))
               .reset_index())
        top["ROAS"] = (top["매출"] / top["비용"]).round(2)
        top = top.nlargest(5, "매출")[["소재", "소재타입", "매출", "ROAS"]]
        top["매출"] = top["매출"].apply(fmt_won)
        st.dataframe(top.set_index("소재"), width="stretch", height=160)

    st.caption("※ 세부 분석은 상단 탭에서 · 네이버 브랜드KW는 사이드바에서 포함/제외 토글")


# ── TAB 0 · 데이터 파이프라인 (정제 과정 시각화) ────────────────
def render_tab0():
    eyebrow("ETL Pipeline", "데이터 정제 과정")
    st.markdown(f"""
    <div class="flow">
      <div class="flow-node">Raw CSV<small>channel + appsflyer</small></div>
      <span class="flow-arrow">→</span>
      <div class="flow-node">채널 정규화<small>미디어소스 매핑</small></div>
      <span class="flow-arrow">→</span>
      <div class="flow-node">5키 조인<small>일·채널·캠페인·그룹·소재</small></div>
      <span class="flow-arrow">→</span>
      <div class="flow-node">품질 체크<small>비용0·미매칭·괴리</small></div>
      <span class="flow-arrow">→</span>
      <div class="flow-node">ROAS 산출<small>AF매출 / 비용</small></div>
      <span class="flow-arrow">→</span>
      <div class="flow-node" style="border-color:rgba(0,194,255,.4)">master<small>roas_master.xlsx</small></div>
    </div>
    """, unsafe_allow_html=True)

    # Step 0
    st.markdown(f"""<div class="step-card" style="--accent:{CYAN}">
      <div class="step-head"><span class="step-no">STEP 0</span><span class="step-title">Raw 입력 적재</span></div>
      <div class="step-desc">일별 CSV를 소스별로 읽어 결합합니다. 채널 = 매체 리포트(노출·비용 포함), AppsFlyer = 어트리뷰션(전환 기준).</div>
    </div>""", unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(kpi("채널 파일", f"{len(ch_files)}개", f"{len(ch_raw):,}행 · {len(ch_raw.columns)}열", CYAN, CYAN), unsafe_allow_html=True)
        st.caption("channel 원본 (head 5)")
        st.dataframe(ch_raw.head(5), width="stretch", height=215, hide_index=True)
    with c2:
        st.markdown(kpi("앱스플라이어 파일", f"{len(af_files)}개", f"{len(af_raw):,}행 · {len(af_raw.columns)}열", INDIGO, INDIGO), unsafe_allow_html=True)
        st.caption("appsflyer 원본 (head 5)")
        st.dataframe(af_raw.head(5), width="stretch", height=215, hide_index=True)

    # Step 1
    st.markdown(f"""<div class="step-card" style="--accent:{INDIGO}">
      <div class="step-head"><span class="step-no" style="color:{INDIGO};background:rgba(129,140,248,.1);border-color:rgba(129,140,248,.25)">STEP 1</span><span class="step-title">채널 정규화</span></div>
      <div class="step-desc">AppsFlyer 미디어소스(영문)를 채널 데이터의 한글 채널명으로 매핑해 조인 키를 맞춥니다.</div>
    </div>""", unsafe_allow_html=True)
    present = af_raw["미디어소스"].unique().tolist()
    map_rows = [{"미디어소스 (AF 원본)": k, "→ 채널 (정규화)": v, "본 데이터 존재": "✓" if k in present else "—"}
                for k, v in MEDIA_MAP.items()]
    st.dataframe(pd.DataFrame(map_rows), width="stretch", hide_index=True,
                 height=min(len(map_rows) * 35 + 38, 290))

    # Step 2
    matched = df_join["구매_af"].notna().sum()
    rate = matched / len(df_join) * 100
    st.markdown(f"""<div class="step-card" style="--accent:{EMERALD}">
      <div class="step-head"><span class="step-no" style="color:{EMERALD};background:rgba(16,185,129,.1);border-color:rgba(16,185,129,.25)">STEP 2</span><span class="step-title">5키 조인</span></div>
      <div class="step-desc">일 · 채널 · 캠페인 · 그룹 · 소재 기준으로 채널(좌) ← AppsFlyer(우)를 병합합니다. 채널 비용이 기준이므로 how=left.</div>
    </div>""", unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    with c1: st.markdown(kpi("채널 행", f"{len(ch_raw):,}", "조인 좌측", T1, T2), unsafe_allow_html=True)
    with c2: st.markdown(kpi("AF 행", f"{len(af_raw):,}", "조인 우측", T1, T2), unsafe_allow_html=True)
    with c3: st.markdown(kpi("조인 결과", f"{len(df_join):,}", "채널 기준", CYAN, CYAN), unsafe_allow_html=True)
    with c4:
        col = EMERALD if rate >= 99 else (AMBER if rate >= 90 else ROSE)
        st.markdown(kpi("AF 매칭률", f"{rate:.1f}%", f"{matched:,} / {len(df_join):,}", col, col), unsafe_allow_html=True)

    # Step 3
    n_cost0, n_null, n_gap = len(qa["비용0"]), len(qa["AF미매칭"]), len(qa["클릭괴리"])
    def qa_pill(n): return f'<span class="pill pill-ok">{n}건 정상</span>' if n == 0 else f'<span class="pill pill-warn">{n}건 검토</span>'
    st.markdown(f"""<div class="step-card" style="--accent:{AMBER}">
      <div class="step-head"><span class="step-no" style="color:{AMBER};background:rgba(245,158,11,.1);border-color:rgba(245,158,11,.25)">STEP 3</span><span class="step-title">데이터 품질 체크</span></div>
      <div class="step-desc">ROAS 신뢰도를 위한 3종 검사 (docs/kpi-rules.md §5).</div>
      <div style="display:flex;gap:22px;flex-wrap:wrap">
        <div><span class="kpi-label">비용 0 행</span><br>{qa_pill(n_cost0)} <span style="color:{T3};font-size:.72rem">ROAS 제외 대상</span></div>
        <div><span class="kpi-label">AF 미매칭</span><br>{qa_pill(n_null)} <span style="color:{T3};font-size:.72rem">채널엔 있으나 AF 없음</span></div>
        <div><span class="kpi-label">클릭 괴리 20%+</span><br>{qa_pill(n_gap)} <span style="color:{T3};font-size:.72rem">평균 {qa['괴리평균']:.1f}%</span></div>
      </div>
    </div>""", unsafe_allow_html=True)
    if n_cost0 or n_null or n_gap:
        with st.expander(f"검토 대상 행 보기 ({n_cost0+n_null+n_gap}건)"):
            issues = pd.concat([qa["비용0"], qa["AF미매칭"], qa["클릭괴리"]]).drop_duplicates()
            st.dataframe(issues[JOIN_KEYS + ["노출", "비용", "클릭_ch", "클릭_af", "구매_af"]],
                         width="stretch", hide_index=True, height=240)

    # Step 4
    st.markdown(f"""<div class="step-card" style="--accent:{ROSE}">
      <div class="step-head"><span class="step-no" style="color:{ROSE};background:rgba(251,113,133,.1);border-color:rgba(251,113,133,.25)">STEP 4</span><span class="step-title">ROAS 산출</span></div>
      <div class="step-desc"><b style="color:{T1}">ROAS = AppsFlyer 구매매출 / 채널 비용</b> · 매출은 어트리뷰션(AF) 기준, 비용은 채널 기준. 채널 매출(ROAS_ch)은 비교용.</div>
    </div>""", unsafe_allow_html=True)
    roas_ch = (df_full.groupby("채널").apply(
        lambda g: pd.Series({"비용": g["비용"].sum(), "AF매출": g["구매매출_af"].sum(),
                             "ROAS": round(g["구매매출_af"].sum() / g["비용"].sum(), 2)}), include_groups=False)
        .reset_index().sort_values("ROAS", ascending=False))
    cc1, cc2 = st.columns([1, 1])
    with cc1:
        disp = roas_ch.copy()
        disp["비용"] = disp["비용"].apply(lambda x: f"{x/1e8:.2f}억")
        disp["AF매출"] = disp["AF매출"].apply(lambda x: f"{x/1e8:.2f}억")
        st.dataframe(disp.set_index("채널"), width="stretch", height=160)
        st.caption("※ 네이버는 브랜드KW 포함 기준. 사이드바에서 제외 토글 가능")
    with cc2:
        fig = px.bar(roas_ch, x="채널", y="ROAS", color="채널", color_discrete_map=CH_COLORS, text_auto=".2f")
        fig.update_traces(marker_line_width=0, textfont_color=T1)
        st.plotly_chart(theme(fig, 200), width="stretch", config=PLT)


# ── TAB 1 · 일별 추이 ──────────────────────────────────────
def render_tab1():
    eyebrow("Daily", "일별 성과 추이")
    imp, click, cost = df["노출"].sum(), df["클릭_ch"].sum(), df["비용"].sum()
    pur, rev = df["구매_af"].sum(), df["구매매출_af"].sum()
    roas = rev / cost if cost else 0
    st.markdown('<div class="kpi-grid" style="--n:5">'
        + kpi("노출", fmt_num(imp), "Impressions", T1, T2)
        + kpi("클릭", fmt_num(click), f"CTR {click/imp*100:.2f}%" if imp else "-", CYAN, CYAN)
        + kpi("비용", fmt_won(cost), "집행 합계", AMBER, AMBER)
        + kpi("구매(AF)", fmt_num(pur), f"CPA {cost/pur:,.0f}원" if pur else "-", INDIGO, INDIGO)
        + kpi("ROAS", f"{roas:.2f}", "AF매출/비용", EMERALD, EMERALD)
        + '</div>', unsafe_allow_html=True)

    daily = df.groupby("일").agg(노출=("노출", "sum"), 비용=("비용", "sum"), 클릭=("클릭_ch", "sum"),
                               구매=("구매_af", "sum"), 매출=("구매매출_af", "sum")).reset_index()
    daily["ROAS"] = (daily["매출"] / daily["비용"]).round(2)
    daily["CPA"] = (daily["비용"] / daily["구매"]).round(0)
    daily["CTR"] = (daily["클릭"] / daily["노출"] * 100).round(2)

    c1, c2 = st.columns(2)
    with c1:
        clbl("일별 비용 · 매출(AF)")
        fig = go.Figure()
        fig.add_bar(x=daily["일"], y=daily["비용"], name="비용", marker_color="rgba(245,158,11,.55)")
        fig.add_scatter(x=daily["일"], y=daily["매출"], name="매출(AF)", line=dict(color=CYAN, width=2), yaxis="y2")
        fig.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False, tickfont=dict(color=T3, size=10)))
        st.plotly_chart(theme(fig, 320), width="stretch", config=PLT)
    with c2:
        clbl("일별 ROAS 추이")
        fig2 = px.area(daily, x="일", y="ROAS")
        fig2.update_traces(line_color=EMERALD, fillcolor="rgba(16,185,129,.12)")
        st.plotly_chart(theme(fig2, 320), width="stretch", config=PLT)

    st.dataframe(daily.sort_values("일", ascending=False), width="stretch", hide_index=True, height=240)


# ── TAB 2 · 채널 분석 ──────────────────────────────────────
def render_tab2():
    eyebrow("Channel", "채널별 성과 비교")
    ca = df.groupby("채널").agg(노출=("노출", "sum"), 비용=("비용", "sum"), 클릭=("클릭_ch", "sum"),
                              구매=("구매_af", "sum"), 매출=("구매매출_af", "sum"),
                              가입=("회원가입_af", "sum")).reset_index()
    ca["ROAS"] = (ca["매출"] / ca["비용"]).round(2)
    ca["CPA"]  = (ca["비용"] / ca["구매"]).round(0)
    ca["CTR"]  = (ca["클릭"] / ca["노출"] * 100).round(2)

    c1, c2 = st.columns(2)
    with c1:
        clbl("채널별 ROAS (AF 기준)")
        fig = px.bar(ca.sort_values("ROAS"), x="채널", y="ROAS", color="채널",
                     color_discrete_map=CH_COLORS, text_auto=".2f")
        fig.update_traces(marker_line_width=0, textfont_color=T1)
        st.plotly_chart(theme(fig, 320), width="stretch", config=PLT)
    with c2:
        clbl("비용 vs 매출 (버블=구매수)")
        fig2 = px.scatter(ca, x="비용", y="매출", size="구매", color="채널",
                          color_discrete_map=CH_COLORS, hover_name="채널", size_max=55)
        st.plotly_chart(theme(fig2, 320), width="stretch", config=PLT)

    c3, c4 = st.columns(2)
    with c3:
        clbl("채널별 매출 비중")
        fig3 = px.pie(ca, names="채널", values="매출", hole=.5, color="채널", color_discrete_map=CH_COLORS)
        fig3.update_traces(textfont_color=T1, marker=dict(line=dict(color=BG, width=2)))
        st.plotly_chart(theme(fig3, 300), width="stretch", config=PLT)
    with c4:
        clbl("채널별 CPA / CTR")
        fig4 = go.Figure()
        fig4.add_bar(x=ca["채널"], y=ca["CPA"], name="CPA(원)", marker_color=INDIGO)
        fig4.add_scatter(x=ca["채널"], y=ca["CTR"], name="CTR(%)", line=dict(color=CYAN, width=2), yaxis="y2")
        fig4.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False, tickfont=dict(color=T3, size=10)))
        st.plotly_chart(theme(fig4, 300), width="stretch", config=PLT)

    disp = ca.sort_values("ROAS", ascending=False).copy()
    disp["비용"] = disp["비용"].apply(fmt_won)
    disp["매출"] = disp["매출"].apply(fmt_won)
    st.dataframe(disp.set_index("채널"), width="stretch")


# ── TAB 3 · 캠페인 분석 ────────────────────────────────────
def render_tab3():
    eyebrow("Campaign", "캠페인 목적별 성과")
    cm = df.groupby(["채널", "캠페인목적", "캠페인"]).agg(
        비용=("비용", "sum"), 구매=("구매_af", "sum"), 매출=("구매매출_af", "sum")).reset_index()
    cm["ROAS"] = (cm["매출"] / cm["비용"]).round(2)
    cm["CPA"]  = (cm["비용"] / cm["구매"]).round(0)

    clbl("캠페인 매출 트리맵 (색 = ROAS)")
    fig = px.treemap(cm, path=[px.Constant("전체"), "채널", "캠페인목적"], values="매출",
                     color="ROAS", color_continuous_scale=["#3a1a1a", "#3a3320", EMERALD])
    fig.update_layout(margin=dict(l=4, r=4, t=4, b=4), height=380,
                      paper_bgcolor="rgba(0,0,0,0)", font=dict(color=T1, size=12))
    fig.update_traces(marker_line_color=BG, marker_line_width=2)
    st.plotly_chart(fig, width="stretch", config=PLT)

    clbl("캠페인 목적별 ROAS")
    obj = df.groupby(["채널", "캠페인목적"]).agg(비용=("비용", "sum"), 매출=("구매매출_af", "sum")).reset_index()
    obj["ROAS"] = (obj["매출"] / obj["비용"]).round(2)
    fig2 = px.bar(obj, x="캠페인목적", y="ROAS", color="채널", barmode="group", color_discrete_map=CH_COLORS)
    fig2.update_traces(marker_line_width=0)
    fig2.update_xaxes(tickangle=20)
    st.plotly_chart(theme(fig2, 320), width="stretch", config=PLT)

    st.dataframe(cm.sort_values("ROAS", ascending=False), width="stretch", hide_index=True, height=260)


# ── TAB 4 · 소재 분석 ──────────────────────────────────────
def render_tab4():
    eyebrow("Creative", "소재 타입별 성과")
    cr = df.groupby(["소재타입", "소재"]).agg(
        노출=("노출", "sum"), 비용=("비용", "sum"), 클릭=("클릭_ch", "sum"),
        구매=("구매_af", "sum"), 매출=("구매매출_af", "sum")).reset_index()
    cr["ROAS"] = (cr["매출"] / cr["비용"]).round(2)
    cr["CTR"]  = (cr["클릭"] / cr["노출"] * 100).round(2)
    cr["CPA"]  = (cr["비용"] / cr["구매"]).round(0)
    cr["참고"]  = cr["클릭"].apply(lambda x: "⚠ 참고용(클릭<30)" if x < 30 else "")

    c1, c2 = st.columns(2)
    with c1:
        clbl("소재 타입별 ROAS")
        ta = cr.groupby("소재타입").agg(비용=("비용", "sum"), 매출=("매출", "sum")).reset_index()
        ta["ROAS"] = (ta["매출"] / ta["비용"]).round(2)
        fig = px.bar(ta.sort_values("ROAS"), x="소재타입", y="ROAS", color="소재타입",
                     color_discrete_map=TYPE_COLORS, text_auto=".2f")
        fig.update_traces(marker_line_width=0, textfont_color=T1)
        st.plotly_chart(theme(fig, 320), width="stretch", config=PLT)
    with c2:
        clbl("매출 TOP 10 소재 (색 = ROAS)")
        top = cr.nlargest(10, "매출")
        fig2 = px.bar(top, x="매출", y="소재", orientation="h", color="ROAS",
                      color_continuous_scale=["#3a1a1a", AMBER, EMERALD])
        fig2.update_layout(yaxis=dict(autorange="reversed"))
        st.plotly_chart(theme(fig2, 320), width="stretch", config=PLT)

    st.caption("※ TXT는 네이버 검색 전용 — 타입 비교 시 채널 분리 유의 (docs/naming-convention.md)")
    sort_c = st.selectbox("정렬", ["ROAS", "매출", "구매", "CPA", "CTR"], key="cr_sort")
    st.dataframe(cr.sort_values(sort_c, ascending=(sort_c == "CPA")),
                 width="stretch", hide_index=True, height=300)


# ── TAB 5 · 원본 ───────────────────────────────────────────
def render_tab5():
    eyebrow("Raw", "조인 결과 원본")
    st.caption(f"필터 적용 {len(df):,}행 · 브랜드KW {brand_mode}")
    show_cols = JOIN_KEYS + ["채널분류", "캠페인목적", "노출", "클릭_ch", "클릭_af",
                             "비용", "구매_af", "구매매출_af", "ROAS", "ROAS_ch", "CTR", "CPA"]
    st.dataframe(df[show_cols].sort_values(["일", "채널", "캠페인"], ascending=[False, True, True]),
                 width="stretch", hide_index=True, height=460)
    csv = df[show_cols].to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
    st.download_button("⬇️ CSV 다운로드", csv, "roas_joined.csv", "text/csv")


# ════════════════════════════════════════════════════════════
# 탭 렌더링 — on_change="rerun"으로 보이는 탭만 실행 (성능)
# ════════════════════════════════════════════════════════════
TAB_LABELS = ["📊 종합 대시보드", "🔧 데이터 파이프라인", "📅 일별 추이", "📡 채널 분석",
              "🎯 캠페인 분석", "🖼️ 소재 분석", "🔗 원본"]
RENDERERS = [render_overview, render_tab0, render_tab1, render_tab2, render_tab3, render_tab4, render_tab5]

tabs = st.tabs(TAB_LABELS, on_change="rerun")

# 선택된 탭만 렌더 (모두 닫힘 시 첫 탭 fallback)
_any_open = any(t.open for t in tabs)
for i, (t, render) in enumerate(zip(tabs, RENDERERS)):
    should_render = t.open or (not _any_open and i == 0)
    if should_render:
        with t:
            render()
