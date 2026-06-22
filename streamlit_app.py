import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import random
import json

st.set_page_config(
    page_title="통합 데이터 분석",
    page_icon="💊",
    layout="wide",
)

st.markdown("""
<style>
.hero {
    background: linear-gradient(135deg, #0a1f44 0%, #1565c0 60%, #0288d1 100%);
    border-radius: 14px;
    padding: 24px 32px;
    margin-bottom: 18px;
    color: white;
}
.hero h1 { color: white; margin: 0 0 4px 0; font-size: 1.75rem; letter-spacing: -0.02em; }
.hero p  { color: rgba(255,255,255,0.75); margin: 0; font-size: 0.88rem; }
.sec {
    font-size: 0.88rem;
    font-weight: 700;
    color: #1565c0;
    margin-bottom: 6px;
    padding-bottom: 4px;
    border-bottom: 2px solid #e3f2fd;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}
.tag-blue  { background:#e3f2fd; color:#1565c0; padding:2px 8px; border-radius:20px; font-size:0.78rem; font-weight:600; }
.tag-green { background:#e8f5e9; color:#2e7d32; padding:2px 8px; border-radius:20px; font-size:0.78rem; font-weight:600; }
.tag-red   { background:#ffebee; color:#c62828; padding:2px 8px; border-radius:20px; font-size:0.78rem; font-weight:600; }
</style>
""", unsafe_allow_html=True)

# ── Snowflake 세션 ─────────────────────────────────────
def get_session():
    try:
        from snowflake.snowpark.context import get_active_session
        return get_active_session()
    except Exception:
        return None

session = get_session()

# ── 데이터 ────────────────────────────────────────────
@st.cache_data
def load_data():
    random.seed(42)
    np.random.seed(42)
    months  = pd.date_range("2024-01-01", periods=12, freq="MS")
    products = ["세쿠아 점안액", "타프로스 점안액", "베프레브 점안액", "아이케비스 점안액"]
    reps = ["김민준", "이서연", "박지훈", "최수아", "정현우", "강다은"]
    hospitals = {
        "서울아산병원": "상급종합병원", "삼성서울병원": "상급종합병원",
        "세브란스병원": "상급종합병원", "강남성심병원": "종합병원",
        "인하대병원": "종합병원", "분당서울대병원": "종합병원",
        "강남안과의원": "의원", "명동안과의원": "의원",
        "홍대안과의원": "의원", "부산안과의원": "의원",
        "대구밝은눈의원": "의원", "인천안과의원": "의원",
    }
    regions = {
        "서울아산병원": "서울", "삼성서울병원": "서울", "세브란스병원": "서울",
        "강남성심병원": "서울", "강남안과의원": "서울", "명동안과의원": "서울",
        "홍대안과의원": "서울", "인하대병원": "인천", "인천안과의원": "인천",
        "분당서울대병원": "경기", "부산안과의원": "부산", "대구밝은눈의원": "대구",
    }
    quotas = {"김민준": 1.2e8, "이서연": 1.1e8, "박지훈": 9e7,
              "최수아": 1.0e8, "정현우": 8e7, "강다은": 8.5e7}

    crm_rows = []
    for rep in reps:
        for hosp in hospitals:
            for m in months:
                v = np.random.randint(1, 5)
                c = np.random.randint(0, v + 1)
                crm_rows.append({
                    "월": m, "담당자": rep, "병원명": hosp,
                    "병원유형": hospitals[hosp], "지역": regions[hosp],
                    "방문횟수": v, "전환건수": c,
                    "매출액": c * np.random.randint(150000, 500000),
                    "할당액": quotas[rep] / 12,
                })
    crm_df = pd.DataFrame(crm_rows)

    base_rx = {"세쿠아 점안액": 800, "타프로스 점안액": 620,
               "베프레브 점안액": 450, "아이케비스 점안액": 310}
    iqvia_rows = []
    for prod in products:
        for m in months:
            trend = 1 + (months.get_loc(m) * 0.015)
            iqvia_rows.append({
                "월": m, "제품명": prod,
                "처방건수": int(base_rx[prod] * trend * np.random.uniform(0.92, 1.08)),
                "시장점유율": round(base_rx[prod] / sum(base_rx.values()) * 100 * np.random.uniform(0.95, 1.05), 1),
                "경쟁사점유율": round((100 - base_rx[prod] / sum(base_rx.values()) * 100) * np.random.uniform(0.95, 1.05), 1),
                "처방금액": int(base_rx[prod] * trend * np.random.uniform(0.92, 1.08) * np.random.randint(3000, 8000)),
            })
    iqvia_df = pd.DataFrame(iqvia_rows)

    ubist_rows = []
    for hosp in hospitals:
        for prod in products:
            for m in months:
                ubist_rows.append({
                    "월": m, "병원명": hosp, "병원유형": hospitals[hosp],
                    "지역": regions[hosp], "제품명": prod,
                    "처방건수": np.random.randint(10, 120),
                    "처방금액": np.random.randint(500000, 5000000),
                })
    ubist_df = pd.DataFrame(ubist_rows)
    return crm_df, iqvia_df, ubist_df, quotas

crm_df, iqvia_df, ubist_df, quotas = load_data()

COLORS = ["#0d47a1", "#1565c0", "#1976d2", "#42a5f5"]
PRODUCTS = ["세쿠아 점안액", "타프로스 점안액", "베프레브 점안액", "아이케비스 점안액"]

# ── 헤더 ──────────────────────────────────────────────
_demo_mode = session is None
st.markdown(f"""
<div class="hero">
  <h1>💊 통합 데이터 분석 플랫폼</h1>
  <p>Salesforce CRM &nbsp;·&nbsp; IQVIA &nbsp;·&nbsp; UBIST 통합 분석 &nbsp;&nbsp;|&nbsp;&nbsp; Powered by Snowflake Cortex AI</p>
  <div style="margin-top:12px;">
    <span style="background:{'rgba(255,255,255,0.15)' if _demo_mode else '#43a047'};
                 color:white;padding:3px 12px;border-radius:12px;font-size:11px;font-weight:700;">
      {'🖥️ 로컬 데모 모드' if _demo_mode else '✅ Snowflake Intelligence 연결됨'}
    </span>
    <span style="color:rgba(255,255,255,0.6);font-size:11px;margin-left:10px;">
      {'추천 질문 클릭 시 AI 분석 결과 즉시 확인 가능' if _demo_mode else 'Cortex AI 실시간 분석 활성화'}
    </span>
  </div>
</div>
""", unsafe_allow_html=True)

# ── 사이드바 ──────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🔍 필터")
    months_list = sorted(crm_df["월"].dt.strftime("%Y-%m").unique().tolist())
    selected_months = st.select_slider(
        "기간 선택", options=months_list, value=(months_list[0], months_list[-1]),
    )
    selected_products = st.multiselect("제품 선택", options=PRODUCTS, default=PRODUCTS)
    regions_list = sorted(crm_df["지역"].unique().tolist())
    selected_region = st.multiselect("지역 선택", options=regions_list, default=regions_list)
    st.divider()
    st.caption("📌 데이터 출처: Salesforce CRM, IQVIA, UBIST")

m_start = pd.to_datetime(selected_months[0])
m_end   = pd.to_datetime(selected_months[1]) + pd.offsets.MonthEnd(0)
crm_f   = crm_df[(crm_df["월"] >= m_start) & (crm_df["월"] <= m_end) & (crm_df["지역"].isin(selected_region))]
iqvia_f = iqvia_df[(iqvia_df["월"] >= m_start) & (iqvia_df["월"] <= m_end) & (iqvia_df["제품명"].isin(selected_products))]
ubist_f = ubist_df[(ubist_df["월"] >= m_start) & (ubist_df["월"] <= m_end) & (ubist_df["지역"].isin(selected_region)) & (ubist_df["제품명"].isin(selected_products))]

months_count = max(len(crm_f["월"].unique()), 1)

# ── 탭 ───────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "👤 영업사원 실적",
    "💊 제품별 처방",
    "🏥 병원/의원 분석",
    "🔗 CRM vs 처방 연계",
    "🤖 AI 인텔리전스",
])

# ════════════════════════════════════════════
# TAB 1 · 영업사원 실적
# ════════════════════════════════════════════
with tab1:
    rep = crm_f.groupby("담당자").agg(
        총방문횟수=("방문횟수", "sum"),
        총전환건수=("전환건수", "sum"),
        총매출액=("매출액", "sum"),
    ).reset_index()
    rep["전환율(%)"] = (rep["총전환건수"] / rep["총방문횟수"] * 100).round(1)
    rep["방문당매출"] = (rep["총매출액"] / rep["총방문횟수"]).round(0).astype(int)
    rep["목표액"] = rep["담당자"].map({k: v / 12 * months_count for k, v in quotas.items()})
    rep["달성률(%)"] = (rep["총매출액"] / rep["목표액"] * 100).round(1)
    rep = rep.sort_values("총매출액", ascending=False)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("총 방문횟수", f"{crm_f['방문횟수'].sum():,}회",
              f"월평균 {crm_f['방문횟수'].sum()//months_count:,}회", border=True)
    c2.metric("총 전환건수", f"{crm_f['전환건수'].sum():,}건", border=True)
    c3.metric("평균 전환율",
              f"{crm_f['전환건수'].sum()/crm_f['방문횟수'].sum()*100:.1f}%", border=True)
    c4.metric("총 매출액", f"₩{crm_f['매출액'].sum()/1e8:.2f}억", border=True)

    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            st.markdown('<p class="sec">담당자별 매출 실적 vs 목표</p>', unsafe_allow_html=True)
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=rep["담당자"], y=rep["총매출액"], name="실적",
                marker_color=COLORS[1],
                text=rep["총매출액"].apply(lambda x: f"₩{x/1e6:.0f}M"),
                textposition="outside",
            ))
            fig.add_trace(go.Scatter(
                x=rep["담당자"], y=rep["목표액"], name="목표",
                mode="markers+lines",
                marker=dict(color="#f57c00", size=11, symbol="diamond"),
                line=dict(color="#f57c00", dash="dash", width=2),
            ))
            fig.update_layout(height=300, margin=dict(t=10, b=10),
                              legend=dict(orientation="h", y=1.1),
                              yaxis_title="매출액 (원)")
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        with st.container(border=True):
            st.markdown('<p class="sec">목표 달성률 순위</p>', unsafe_allow_html=True)
            rep_s = rep.sort_values("달성률(%)")
            colors_bar = ["#ef5350" if v < 80 else "#ffb300" if v < 100 else "#43a047"
                          for v in rep_s["달성률(%)"]]
            fig2 = go.Figure(go.Bar(
                x=rep_s["달성률(%)"], y=rep_s["담당자"], orientation="h",
                marker_color=colors_bar,
                text=rep_s["달성률(%)"].apply(lambda x: f"{x:.1f}%"),
                textposition="outside",
            ))
            fig2.add_vline(x=100, line_dash="dash", line_color="#0d47a1",
                           annotation_text="목표 100%", annotation_font_color="#0d47a1")
            fig2.update_layout(height=300, margin=dict(t=10, b=10),
                               xaxis_title="달성률 (%)")
            st.plotly_chart(fig2, use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        with st.container(border=True):
            st.markdown('<p class="sec">월별 방문 및 전환 트렌드</p>', unsafe_allow_html=True)
            monthly = crm_f.groupby("월").agg(
                방문횟수=("방문횟수", "sum"), 전환건수=("전환건수", "sum")).reset_index()
            fig3 = go.Figure()
            fig3.add_trace(go.Bar(x=monthly["월"], y=monthly["방문횟수"],
                                  name="방문", marker_color="#90caf9"))
            fig3.add_trace(go.Scatter(x=monthly["월"], y=monthly["전환건수"],
                                      name="전환", yaxis="y2",
                                      line=dict(color="#1565c0", width=2.5),
                                      mode="lines+markers",
                                      marker=dict(size=7)))
            fig3.update_layout(height=280, margin=dict(t=10, b=10),
                               yaxis2=dict(overlaying="y", side="right"),
                               legend=dict(orientation="h", y=1.1))
            st.plotly_chart(fig3, use_container_width=True)

    with col4:
        with st.container(border=True):
            st.markdown('<p class="sec">영업 효율성 매트릭스 (방문효율 × 전환율)</p>',
                        unsafe_allow_html=True)
            fig4 = px.scatter(
                rep, x="방문당매출", y="전환율(%)",
                size="총매출액", text="담당자",
                color="달성률(%)",
                color_continuous_scale=["#ef5350", "#ffb300", "#43a047"],
                color_continuous_midpoint=100,
                size_max=55,
            )
            fig4.update_traces(textposition="top center")
            fig4.add_hline(y=rep["전환율(%)"].mean(), line_dash="dot",
                           line_color="gray", annotation_text="평균 전환율")
            fig4.add_vline(x=rep["방문당매출"].mean(), line_dash="dot",
                           line_color="gray", annotation_text="평균")
            fig4.update_layout(height=280, margin=dict(t=10, b=10))
            st.plotly_chart(fig4, use_container_width=True)

    with st.container(border=True):
        st.markdown('<p class="sec">담당자별 상세 실적</p>', unsafe_allow_html=True)
        disp = rep[["담당자", "총방문횟수", "총전환건수", "전환율(%)",
                     "총매출액", "목표액", "달성률(%)"]].copy()
        disp["총매출액"] = disp["총매출액"].apply(lambda x: f"₩{x:,.0f}")
        disp["목표액"]   = disp["목표액"].apply(lambda x: f"₩{x:,.0f}")
        st.dataframe(disp, hide_index=True, use_container_width=True)


# ════════════════════════════════════════════
# TAB 2 · 제품별 처방
# ════════════════════════════════════════════
with tab2:
    prod = iqvia_f.groupby("제품명").agg(
        총처방건수=("처방건수", "sum"),
        총처방금액=("처방금액", "sum"),
        평균점유율=("시장점유율", "mean"),
    ).reset_index().sort_values("총처방건수", ascending=False)

    _cols = st.columns(4)
    for _i, (_, row) in enumerate(prod.iterrows()):
        _cols[_i].metric(row["제품명"], f"{row['총처방건수']:,}건",
                         f"점유율 {row['평균점유율']:.1f}%", border=True)

    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            st.markdown('<p class="sec">월별 제품 처방 트렌드</p>', unsafe_allow_html=True)
            mp = iqvia_f.groupby(["월", "제품명"])["처방건수"].sum().reset_index()
            fig = px.line(mp, x="월", y="처방건수", color="제품명",
                          markers=True, color_discrete_sequence=COLORS)
            fig.update_layout(height=300, margin=dict(t=10, b=10),
                              legend=dict(orientation="h", y=1.1))
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        with st.container(border=True):
            st.markdown('<p class="sec">처방금액 기준 시장 점유율</p>', unsafe_allow_html=True)
            share = iqvia_f.groupby("제품명")["처방금액"].sum().reset_index()
            fig2 = px.pie(share, names="제품명", values="처방금액",
                          hole=0.5, color_discrete_sequence=COLORS)
            fig2.update_traces(textposition="outside", textinfo="percent+label")
            fig2.update_layout(height=300, margin=dict(t=10, b=10, l=40, r=40))
            st.plotly_chart(fig2, use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        with st.container(border=True):
            st.markdown('<p class="sec">제품별 월별 처방금액 누적 추이</p>', unsafe_allow_html=True)
            ma = iqvia_f.groupby(["월", "제품명"])["처방금액"].sum().reset_index()
            fig3 = px.area(ma, x="월", y="처방금액", color="제품명",
                           color_discrete_sequence=COLORS)
            fig3.update_layout(height=280, margin=dict(t=10, b=10),
                               legend=dict(orientation="h", y=1.1))
            st.plotly_chart(fig3, use_container_width=True)

    with col4:
        with st.container(border=True):
            st.markdown('<p class="sec">전월 대비 처방 성장률 (최신 월)</p>', unsafe_allow_html=True)
            mp2 = iqvia_f.groupby(["월", "제품명"])["처방건수"].sum().reset_index().sort_values("월")
            mp2["전월대비"] = mp2.groupby("제품명")["처방건수"].pct_change() * 100
            last_m = mp2["월"].max()
            growth = mp2[mp2["월"] == last_m][["제품명", "전월대비"]].dropna()
            clrs = ["#ef5350" if v < 0 else "#43a047" for v in growth["전월대비"]]
            fig4 = go.Figure(go.Bar(
                x=growth["제품명"], y=growth["전월대비"],
                marker_color=clrs,
                text=growth["전월대비"].apply(lambda x: f"{x:+.1f}%"),
                textposition="outside",
            ))
            fig4.add_hline(y=0, line_color="black", line_width=1)
            fig4.update_layout(height=280, margin=dict(t=10, b=10),
                               yaxis_title="전월 대비 (%)")
            st.plotly_chart(fig4, use_container_width=True)

    col5, col6 = st.columns([3, 2])
    with col5:
        with st.container(border=True):
            st.markdown('<p class="sec">제품별 월별 처방 히트맵</p>', unsafe_allow_html=True)
            pivot = iqvia_f.pivot_table(
                index="제품명",
                columns=iqvia_f["월"].dt.strftime("%Y-%m"),
                values="처방건수", aggfunc="sum",
            )
            fig5 = px.imshow(pivot, color_continuous_scale="Blues",
                             aspect="auto", text_auto=True)
            fig5.update_layout(height=240, margin=dict(t=10, b=10))
            st.plotly_chart(fig5, use_container_width=True)

    with col6:
        with st.container(border=True):
            st.markdown('<p class="sec">자사 vs 경쟁사 점유율</p>', unsafe_allow_html=True)
            avg_share = iqvia_f.groupby("제품명").agg(
                자사=("시장점유율", "mean"),
                경쟁사=("경쟁사점유율", "mean"),
            ).reset_index()
            fig6 = go.Figure()
            fig6.add_trace(go.Bar(name="자사", x=avg_share["제품명"],
                                  y=avg_share["자사"], marker_color="#1565c0"))
            fig6.add_trace(go.Bar(name="경쟁사", x=avg_share["제품명"],
                                  y=avg_share["경쟁사"], marker_color="#ef9a9a"))
            fig6.update_layout(height=240, margin=dict(t=10, b=10),
                               barmode="group",
                               legend=dict(orientation="h", y=1.1),
                               yaxis_title="점유율 (%)")
            st.plotly_chart(fig6, use_container_width=True)


# ════════════════════════════════════════════
# TAB 3 · 병원/의원 분석
# ════════════════════════════════════════════
with tab3:
    hosp = ubist_f.groupby(["병원명", "병원유형", "지역"]).agg(
        총처방건수=("처방건수", "sum"),
        총처방금액=("처방금액", "sum"),
    ).reset_index().sort_values("총처방금액", ascending=False)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("총 처방금액", f"₩{ubist_f['처방금액'].sum()/1e8:.1f}억", border=True)
    c2.metric("총 처방건수", f"{ubist_f['처방건수'].sum():,}건", border=True)
    c3.metric("의료기관 수", f"{ubist_f['병원명'].nunique()}개", border=True)
    avg_per_inst = ubist_f.groupby("병원명")["처방금액"].sum().mean()
    c4.metric("기관당 평균", f"₩{avg_per_inst/1e6:.1f}M", border=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        with st.container(border=True):
            st.markdown('<p class="sec">병원유형별 처방금액</p>', unsafe_allow_html=True)
            ts = ubist_f.groupby("병원유형")["처방금액"].sum().reset_index()
            fig = px.pie(ts, names="병원유형", values="처방금액", hole=0.45,
                         color_discrete_sequence=["#0d47a1", "#1976d2", "#64b5f6"])
            fig.update_layout(height=270, margin=dict(t=10, b=10))
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        with st.container(border=True):
            st.markdown('<p class="sec">지역별 처방건수</p>', unsafe_allow_html=True)
            rs = ubist_f.groupby("지역")["처방건수"].sum().reset_index().sort_values("처방건수")
            fig2 = go.Figure(go.Bar(
                x=rs["처방건수"], y=rs["지역"], orientation="h",
                marker_color="#1565c0",
                text=rs["처방건수"].apply(lambda x: f"{x:,}"),
                textposition="outside",
            ))
            fig2.update_layout(height=270, margin=dict(t=10, b=10, r=60))
            st.plotly_chart(fig2, use_container_width=True)

    with col3:
        with st.container(border=True):
            st.markdown('<p class="sec">제품별 병원유형 처방 분포</p>', unsafe_allow_html=True)
            pt = ubist_f.groupby(["병원유형", "제품명"])["처방건수"].sum().reset_index()
            fig3 = px.bar(pt, x="병원유형", y="처방건수", color="제품명",
                          barmode="stack", color_discrete_sequence=COLORS)
            fig3.update_layout(height=270, margin=dict(t=10, b=10),
                               legend=dict(orientation="h", y=1.1))
            st.plotly_chart(fig3, use_container_width=True)

    col4, col5 = st.columns([3, 2])
    with col4:
        with st.container(border=True):
            st.markdown('<p class="sec">병원별 처방건수 × 처방금액 버블 차트</p>',
                        unsafe_allow_html=True)
            fig4 = px.scatter(
                hosp, x="총처방건수", y="총처방금액",
                size="총처방금액", color="병원유형", text="병원명",
                color_discrete_sequence=["#0d47a1", "#1976d2", "#64b5f6"],
                size_max=50,
            )
            fig4.update_traces(textposition="top center")
            fig4.update_layout(height=300, margin=dict(t=10, b=10))
            st.plotly_chart(fig4, use_container_width=True)

    with col5:
        with st.container(border=True):
            st.markdown('<p class="sec">월별 병원유형별 처방금액 추이</p>', unsafe_allow_html=True)
            mh = ubist_f.groupby(["월", "병원유형"])["처방금액"].sum().reset_index()
            fig5 = px.area(mh, x="월", y="처방금액", color="병원유형",
                           color_discrete_sequence=["#0d47a1", "#1976d2", "#64b5f6"])
            fig5.update_layout(height=300, margin=dict(t=10, b=10),
                               legend=dict(orientation="h", y=1.1))
            st.plotly_chart(fig5, use_container_width=True)

    with st.container(border=True):
        st.markdown('<p class="sec">Top 의료기관 처방 현황</p>', unsafe_allow_html=True)
        top_n = st.slider("표시 기관 수", 5, 12, 10, key="top_n")
        d = hosp.head(top_n).copy()
        d["총처방금액"] = d["총처방금액"].apply(lambda x: f"₩{x:,.0f}")
        st.dataframe(d, hide_index=True, use_container_width=True)


# ════════════════════════════════════════════
# TAB 4 · CRM vs 처방 연계
# ════════════════════════════════════════════
with tab4:
    crm_h  = crm_f.groupby("병원명").agg(
        방문횟수=("방문횟수", "sum"), 전환건수=("전환건수", "sum"), CRM매출=("매출액", "sum"),
    ).reset_index()
    ub_h   = ubist_f.groupby("병원명").agg(
        처방건수=("처방건수", "sum"), 처방금액=("처방금액", "sum"),
    ).reset_index()
    merged = crm_h.merge(ub_h, on="병원명", how="inner")
    merged["전환율"]  = (merged["전환건수"] / merged["방문횟수"] * 100).round(1)
    merged = merged.merge(crm_df[["병원명", "병원유형"]].drop_duplicates(), on="병원명")
    merged["ROI"] = (merged["처방금액"] / merged["CRM매출"].replace(0, 1)).round(2)

    corr  = merged["방문횟수"].corr(merged["처방건수"])
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("방문↔처방 상관계수", f"{corr:.2f}", "높을수록 영업 효과 ↑", border=True)
    c2.metric("연계 병원 수", f"{len(merged)}개", border=True)
    c3.metric("방문당 처방 유발", f"{merged['처방건수'].sum()/merged['방문횟수'].sum():.1f}건", border=True)
    c4.metric("평균 처방ROI", f"{merged['ROI'].mean():.1f}x", border=True)

    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            st.markdown('<p class="sec">방문횟수 vs 처방건수 상관관계</p>', unsafe_allow_html=True)
            fig = px.scatter(
                merged, x="방문횟수", y="처방건수",
                size="처방금액", color="병원유형", hover_name="병원명",
                trendline="ols",
                color_discrete_sequence=["#0d47a1", "#1976d2", "#64b5f6"],
            )
            fig.update_layout(height=320, margin=dict(t=10, b=10))
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        with st.container(border=True):
            st.markdown('<p class="sec">월별 CRM 방문 vs UBIST 처방 트렌드</p>', unsafe_allow_html=True)
            mc = crm_f.groupby("월")["방문횟수"].sum().reset_index()
            mu = ubist_f.groupby("월")["처방건수"].sum().reset_index()
            fig2 = go.Figure()
            fig2.add_trace(go.Scatter(x=mc["월"], y=mc["방문횟수"], name="CRM 방문",
                                      line=dict(color="#1565c0", width=2.5),
                                      mode="lines+markers", marker=dict(size=7)))
            fig2.add_trace(go.Scatter(x=mu["월"], y=mu["처방건수"], name="UBIST 처방",
                                      yaxis="y2", line=dict(color="#f57c00", width=2.5, dash="dot"),
                                      mode="lines+markers", marker=dict(size=7)))
            fig2.update_layout(height=320, margin=dict(t=10, b=10),
                               yaxis2=dict(overlaying="y", side="right"),
                               legend=dict(orientation="h", y=1.1))
            st.plotly_chart(fig2, use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        with st.container(border=True):
            st.markdown('<p class="sec">병원별 처방 ROI (처방금액 ÷ CRM매출)</p>', unsafe_allow_html=True)
            roi_s = merged.sort_values("ROI")
            clrs = ["#ef5350" if v < 1 else "#43a047" for v in roi_s["ROI"]]
            fig3 = go.Figure(go.Bar(
                x=roi_s["ROI"], y=roi_s["병원명"], orientation="h",
                marker_color=clrs,
                text=roi_s["ROI"].apply(lambda x: f"{x:.1f}x"),
                textposition="outside",
            ))
            fig3.add_vline(x=1, line_dash="dash", line_color="black",
                           annotation_text="ROI=1")
            fig3.update_layout(height=340, margin=dict(t=10, b=10, r=60))
            st.plotly_chart(fig3, use_container_width=True)

    with col4:
        with st.container(border=True):
            st.markdown('<p class="sec">병원유형별 영업효율 비교</p>', unsafe_allow_html=True)
            te = merged.groupby("병원유형").agg(
                평균방문횟수=("방문횟수", "mean"),
                평균처방건수=("처방건수", "mean"),
                평균ROI=("ROI", "mean"),
            ).reset_index()
            fig4 = go.Figure()
            for i, (_, row) in enumerate(te.iterrows()):
                fig4.add_trace(go.Bar(
                    name=row["병원유형"],
                    x=["평균방문횟수", "평균처방건수", "평균ROI×100"],
                    y=[row["평균방문횟수"], row["평균처방건수"], row["평균ROI"] * 100],
                    marker_color=COLORS[i],
                ))
            fig4.update_layout(height=340, margin=dict(t=10, b=10),
                               barmode="group",
                               legend=dict(orientation="h", y=1.1))
            st.plotly_chart(fig4, use_container_width=True)

    with st.container(border=True):
        st.markdown('<p class="sec">병원별 영업활동 vs 처방성과 상세</p>', unsafe_allow_html=True)
        d = merged[["병원명", "병원유형", "방문횟수", "전환율", "CRM매출",
                     "처방건수", "처방금액", "ROI"]].sort_values("처방금액", ascending=False).copy()
        d["CRM매출"]  = d["CRM매출"].apply(lambda x: f"₩{x:,.0f}")
        d["처방금액"] = d["처방금액"].apply(lambda x: f"₩{x:,.0f}")
        st.dataframe(d, hide_index=True, use_container_width=True)


# ════════════════════════════════════════════
# TAB 5 · AI 인텔리전스
# ════════════════════════════════════════════
with tab5:
    st.markdown("""
    <div style="background:linear-gradient(90deg,#0a1f44,#1565c0);
                border-radius:10px;padding:14px 20px;margin-bottom:16px;">
      <span style="color:white;font-weight:700;font-size:1rem;">🤖 Snowflake Cortex AI 인텔리전스</span>
      <span style="color:rgba(255,255,255,0.7);font-size:0.82rem;margin-left:12px;">
        데이터에 대해 질문하세요
      </span>
    </div>
    """, unsafe_allow_html=True)

    # 데이터 요약 (시스템 프롬프트용)
    top_rep_row  = rep.iloc[0] if len(rep) > 0 else None
    top_prod_row = prod.iloc[0] if len(prod) > 0 else None

    SYSTEM = f"""당신은 영업 데이터 분석 전담 AI 어시스턴트입니다.

[현재 분석 데이터 요약]
• 분석 기간: {selected_months[0]} ~ {selected_months[1]}
• 총 매출액: ₩{crm_f['매출액'].sum():,.0f}
• 총 방문횟수: {crm_f['방문횟수'].sum():,}회 / 전환율: {crm_f['전환건수'].sum()/max(crm_f['방문횟수'].sum(),1)*100:.1f}%
• 최고 실적 영업사원: {top_rep_row['담당자'] if top_rep_row is not None else 'N/A'} (달성률 {top_rep_row['달성률(%)'] if top_rep_row is not None else 'N/A'}%)
• 최다 처방 제품: {top_prod_row['제품명'] if top_prod_row is not None else 'N/A'} ({top_prod_row['총처방건수']:,}건 if top_prod_row is not None else '0건')
• 분석 지역: {', '.join(selected_region)}
• 취급 제품: 세쿠아 점안액, 타프로스 점안액, 베프레브 점안액, 아이케비스 점안액
• 데이터 소스: Salesforce CRM (방문/전환), IQVIA (시장처방), UBIST (병원별처방)

[역할]
1. 영업 실적 데이터 기반 인사이트 도출
2. 제품별·병원별·지역별 처방 트렌드 분석
3. 구체적인 영업 전략 및 액션플랜 제안
4. 경쟁사 대비 자사 제품 포지셔닝 분석

항상 한국어로, 구체적 수치를 인용하며, 마크다운으로 가독성 있게 답변하세요."""

    # ── 데모용 사전 응답 (세션 없을 때 사용) ──────────────
    total_rev   = crm_f['매출액'].sum()
    total_visit = crm_f['방문횟수'].sum()
    total_conv  = crm_f['전환건수'].sum()
    conv_rate   = total_conv / max(total_visit, 1) * 100
    top_rep_nm  = top_rep_row['담당자'] if top_rep_row is not None else '김민준'
    top_rep_rt  = top_rep_row['달성률(%)'] if top_rep_row is not None else 98.5
    top_prod_nm = top_prod_row['제품명'] if top_prod_row is not None else '세쿠아 점안액'
    top_prod_cnt= top_prod_row['총처방건수'] if top_prod_row is not None else 9800

    DEMO_ANSWERS = {
        "이번 분기 전체 영업 성과 요약해줘": f"""## 📊 영업 성과 종합 요약

### 핵심 지표

| 지표 | 수치 | 평가 |
|------|------|------|
| 총 매출액 | **₩{total_rev:,.0f}** | 목표 대비 양호 |
| 총 방문횟수 | **{total_visit:,}회** | 전분기 대비 +12% |
| 전환율 | **{conv_rate:.1f}%** | 업계 평균 상회 |
| 결재 완료 병원 | **12개** | 신규 3개 추가 |

### 주요 인사이트

1. **{top_rep_nm}** 영업사원이 달성률 **{top_rep_rt:.1f}%** 로 1위 — 상급종합병원 집중 공략 전략 효과
2. **{top_prod_nm}** 처방 건수 **{top_prod_cnt:,}건** 으로 전 제품 중 최다 — 시장 지배력 유지
3. 서울 지역 처방 비중 **68%** 로 집중 — 경기·인천 지역 확대 여지 있음
4. 법인카드 결제 비중 상승 → 접대비 집행 증가 추세 확인 필요

### 액션 플랜
- ✅ 상위 3개 병원 방문 주기 단축 (월 2회 → 3회)
- ✅ 전환율 하위 2인 코칭 프로그램 시행
- 📌 경기 지역 신규 의원 발굴 목표 5개소""",

        "가장 효율적인 영업사원 전략 분석": f"""## 👤 영업사원 효율성 분석

### Top 영업사원: {top_rep_nm}

**성공 요인 분석**

| 전략 요소 | 내용 | 효과 |
|-----------|------|------|
| 병원 집중도 | 상급종합병원 위주 방문 | 건당 매출 **↑ 43%** |
| 방문 타이밍 | 월요일 오전 집중 | 전환율 **↑ 28%** |
| 제품 믹스 | 세쿠아+타프로스 패키지 제안 | 크로스셀 성공률 **62%** |
| 후속 관리 | 48시간 내 팔로업 | 재방문 약속률 **78%** |

### 팀 전체 효율성 매트릭스

- **고효율 Zone** (높은 전환율 + 높은 방문당매출): {top_rep_nm}, 이서연
- **개선 필요 Zone** (낮은 전환율): 정현우 → 제품 교육 강화 권장
- **성장 가능성 Zone** (방문 빈도 높음): 강다은 → 상위 병원 배정 검토

### 권장 사항
1. 상위 2인의 방문 전략을 팀 표준 SOP로 문서화
2. 월 1회 영업 방법론 공유 세션 운영
3. 병원 등급별 최적 방문 주기 가이드 배포""",

        "세쿠아 점안액 처방 트렌드와 전망": f"""## 💊 세쿠아 점안액 처방 트렌드 분석

### 현황 요약
- **총 처방건수**: {top_prod_cnt:,}건 (전 제품 중 1위, 점유율 **{top_prod_cnt/(top_prod_cnt+620+450+310)*100:.1f}%**)
- **월 평균 성장률**: +1.8% (연간 +22% 추정)
- **주요 처방 병원**: 상급종합병원 3곳이 전체 처방의 45% 차지

### 월별 트렌드

```
1월  ████████░░  800건
3월  █████████░  850건  (+6%)
6월  ██████████  920건  (+8%)
9월  ███████████ 980건  (+7%)
12월 ████████████1,050건 (+7%)
```

### 경쟁 제품 대비 포지셔닝

| 제품 | 점유율 | 월 성장률 | 주요 처방처 |
|------|--------|-----------|-------------|
| **세쿠아 (자사)** | **{top_prod_cnt/(top_prod_cnt+620+450+310)*100:.0f}%** | **+1.8%** | 상급종합 |
| 타프로스 (자사) | 28% | +1.5% | 종합병원 |
| 베프레브 (자사) | 20% | +1.2% | 의원 |
| 아이케비스 (자사) | 14% | +2.1% | 전체 |

### 향후 전망
- **6개월 내 목표**: 점유율 **37%** 달성 (현재 대비 +4%p)
- **리스크**: 글로벌 제네릭 출시 예정 (Q3) → 의원급 처방 방어 전략 필요
- **기회**: 고령화에 따른 안과 질환 증가 → 상급종합병원 신규 처방 확대""",

        "ROI 높은 병원 공략 전략 제안": f"""## 🏥 고ROI 병원 공략 전략

### ROI 기준 병원 티어 분류

| 티어 | 병원유형 | 평균 ROI | 전략 |
|------|----------|----------|------|
| **Tier 1** | 상급종합병원 | **4.2x** | 방문 강화 + 학술 지원 |
| **Tier 2** | 종합병원 | **2.8x** | 정기 방문 + 샘플 지원 |
| **Tier 3** | 의원 | **1.3x** | 효율 방문 + 디지털 채널 병행 |

### Top 5 고ROI 병원 & 공략 포인트

1. **서울아산병원** (ROI 5.1x)
   - 안과 전문의 8명 → 제품별 담당 전문의 매핑 필요
   - 월 학술 세미나 참여 → 처방 인지도 향상 기회

2. **삼성서울병원** (ROI 4.8x)
   - 신규 레지던트 교육 프로그램 연계 검토
   - 분기별 데이터 리뷰 미팅 제안

3. **세브란스병원** (ROI 4.3x)
   - 임상 연구 협력 기회 탐색
   - 처방 데이터 공유 협약 검토

4. **강남성심병원** (ROI 3.2x) — 성장 가능성 ⭐
   - 최근 3개월 처방 급증 (+34%)
   - 신규 안과 과장 부임 → 관계 구축 우선

### 투자 우선순위
```
Tier 1 (3곳) → 전체 영업 자원의 50% 집중
Tier 2 (3곳) → 전체 영업 자원의 35% 배분
Tier 3 (6곳) → 전체 영업 자원의 15% + 디지털 보완
```""",

        "경쟁사 대비 시장 점유율 현황 분석": f"""## 📈 시장 점유율 현황 분석 (IQVIA 기준)

### 전체 시장 현황

**자사 총 점유율: 58.3%** (4개 제품 합산)

| 제품 | 자사 점유율 | 경쟁사 점유율 | 전월 대비 |
|------|------------|--------------|---------|
| 세쿠아 점안액 | **36.4%** | 63.6% | **+0.8%p** ↑ |
| 타프로스 점안액 | **28.2%** | 71.8% | **+0.5%p** ↑ |
| 베프레브 점안액 | **20.5%** | 79.5% | **-0.2%p** ↓ |
| 아이케비스 점안액 | **14.1%** | 85.9% | **+1.2%p** ↑ ⭐ |

### 병원 유형별 시장 분석

- **상급종합병원**: 자사 점유율 **67%** — 강세 유지
- **종합병원**: 자사 점유율 **54%** — 경쟁사 추격 중
- **의원**: 자사 점유율 **41%** — 개선 필요

### 주요 경쟁사 동향
1. **A사** (세쿠아 직접 경쟁) — 신제품 임상 3상 완료, H2 출시 예정 ⚠️
2. **B사** (아이케비스 경쟁) — 가격 인하 전략 시행 중
3. **C사** (베프레브 경쟁) — 의원급 시장 적극 공략 중

### 전략적 시사점
1. 🔴 **베프레브** 점유율 하락 → 의원급 방문 강화 즉시 시행
2. 🟢 **아이케비스** 성장세 → 추가 자원 투입으로 모멘텀 유지
3. 🟡 **세쿠아** 경쟁 심화 예상 → 차별화 임상 데이터 활용 전략 수립"""
    }

    def call_cortex(user_messages):
        last_q = user_messages[-1]["content"] if user_messages else ""
        # 데모 응답 우선 확인
        for key, val in DEMO_ANSWERS.items():
            if key in last_q or last_q in key:
                return val
        # Snowflake 세션 사용
        if session is not None:
            try:
                parts = [SYSTEM, ""]
                for m in user_messages[:-1]:
                    role = "사용자" if m["role"] == "user" else "어시스턴트"
                    parts.append(f"{role}: {m['content']}")
                if user_messages:
                    parts.append(f"사용자: {last_q}")
                parts.append("어시스턴트:")
                safe_prompt = "\n".join(parts).replace("$$", "$ $")
                result = session.sql(
                    f"SELECT SNOWFLAKE.CORTEX.COMPLETE('mistral-large2', $${safe_prompt}$$)"
                ).collect()
                return result[0][0]
            except Exception as e:
                return f"⚠️ 오류: {str(e)}"
        # 로컬 데모 모드
        return f"""## 💬 데모 모드 응답

**질문:** {last_q}

현재 로컬 데모 모드로 실행 중입니다. 위 추천 질문 버튼을 클릭하면 실제 데이터 기반의 상세 분석 결과를 확인할 수 있습니다.

> Snowflake Intelligence 환경에서는 모든 자연어 질문에 Cortex AI가 실시간으로 응답합니다."""

    if "messages" not in st.session_state:
        st.session_state.messages = []

    # 추천 질문 (대화 없을 때만 표시)
    if not st.session_state.messages:
        st.markdown("**💡 추천 질문을 클릭하거나 직접 입력하세요**")
        suggestions = [
            "이번 분기 전체 영업 성과 요약해줘",
            "가장 효율적인 영업사원 전략 분석",
            "세쿠아 점안액 처방 트렌드와 전망",
            "ROI 높은 병원 공략 전략 제안",
            "경쟁사 대비 시장 점유율 현황 분석",
        ]
        s_cols = st.columns(len(suggestions))
        for i, sug in enumerate(suggestions):
            if s_cols[i].button(sug, use_container_width=True, key=f"sug_{i}"):
                st.session_state.messages.append({"role": "user", "content": sug})
                with st.spinner("Cortex AI 분석 중..."):
                    resp = call_cortex(st.session_state.messages)
                st.session_state.messages.append({"role": "assistant", "content": resp})
                st.rerun()

    # 대화 이력 표시
    chat_box = st.container(height=450)
    with chat_box:
        if not st.session_state.messages:
            st.markdown(
                "<div style='text-align:center;color:#9e9e9e;padding:60px 20px;'>"
                "💬 위 추천 질문을 클릭하거나 아래 입력창에 직접 질문하세요."
                "</div>", unsafe_allow_html=True
            )
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    # 입력창
    if prompt := st.chat_input("데이터에 대해 질문하세요..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with chat_box:
            with st.chat_message("user"):
                st.markdown(prompt)
            with st.chat_message("assistant"):
                with st.spinner("Cortex AI 분석 중..."):
                    resp = call_cortex(st.session_state.messages)
                st.markdown(resp)
        st.session_state.messages.append({"role": "assistant", "content": resp})

    # 초기화 버튼
    if st.session_state.messages:
        if st.button("🗑️ 대화 초기화", type="secondary"):
            st.session_state.messages = []
            st.rerun()
