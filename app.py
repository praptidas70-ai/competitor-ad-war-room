"""
Competitor Ad War Room - Main Streamlit Dashboard
Tracks competitor Meta ads for Bebodywise, Man Matters, and Little Joys
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json
import os

from database import (
    init_db, get_all_ads, get_filtered_ads, get_new_ads,
    get_long_running_ads, get_ad_count, clear_all_ads
)
from analysis import generate_competitor_insights, detect_creative_gaps, build_dataset_summary
from scraper import populate_sample_data

# ─── PAGE CONFIG ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Competitor Ad War Room",
    page_icon="⚔️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── STYLES ─────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Main background */
    .stApp { background-color: #0d0f14; }
    
    /* Sidebar */
    [data-testid="stSidebar"] { background-color: #12151c; border-right: 1px solid #1e2330; }
    
    /* Cards */
    .metric-card {
        background: linear-gradient(135deg, #1a1f2e 0%, #12151c 100%);
        border: 1px solid #2a3045;
        border-radius: 12px;
        padding: 20px;
        text-align: center;
    }
    .metric-number { font-size: 2.4rem; font-weight: 700; color: #7c6af7; }
    .metric-label { font-size: 0.85rem; color: #8b92a5; text-transform: uppercase; letter-spacing: 0.05em; }
    
    /* Section headers */
    .section-header {
        font-size: 1.1rem;
        font-weight: 600;
        color: #e2e8f0;
        padding: 12px 0 8px 0;
        border-bottom: 2px solid #7c6af7;
        margin-bottom: 16px;
    }
    
    /* Gap cards */
    .gap-card {
        background: linear-gradient(135deg, #1e1a2e 0%, #16121e 100%);
        border: 1px solid #3d2d6b;
        border-left: 4px solid #7c6af7;
        border-radius: 8px;
        padding: 16px;
        margin-bottom: 12px;
    }
    .gap-type { font-size: 0.75rem; color: #7c6af7; text-transform: uppercase; letter-spacing: 0.08em; font-weight: 600; }
    .gap-signal { font-size: 1rem; font-weight: 600; color: #e2e8f0; margin: 4px 0; }
    .gap-opportunity { font-size: 0.88rem; color: #10b981; margin-top: 6px; }
    .gap-detail { font-size: 0.82rem; color: #8b92a5; }
    
    /* Insight report */
    .insight-card {
        background: linear-gradient(135deg, #0f1a2e 0%, #0d1520 100%);
        border: 1px solid #1e3a5f;
        border-radius: 12px;
        padding: 24px;
        margin-bottom: 16px;
    }
    .insight-headline { font-size: 1.3rem; font-weight: 700; color: #60a5fa; line-height: 1.5; }
    .insight-section-title { font-size: 0.8rem; color: #3b82f6; text-transform: uppercase; letter-spacing: 0.08em; font-weight: 600; margin-top: 16px; }
    .insight-text { font-size: 0.92rem; color: #cbd5e1; line-height: 1.6; margin-top: 4px; }
    
    /* Monday actions */
    .action-card {
        background: linear-gradient(135deg, #0a1f14 0%, #061510 100%);
        border: 1px solid #14532d;
        border-left: 4px solid #10b981;
        border-radius: 8px;
        padding: 14px 16px;
        margin-bottom: 10px;
    }
    .action-number { font-size: 0.75rem; color: #10b981; font-weight: 700; text-transform: uppercase; }
    .action-text { font-size: 0.92rem; color: #d1fae5; margin-top: 2px; }
    
    /* Table styling */
    .stDataFrame { border-radius: 8px; overflow: hidden; }
    
    /* Buttons */
    .stButton > button {
        background: linear-gradient(135deg, #7c6af7 0%, #5b4fe0 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 12px 28px;
        font-weight: 600;
        font-size: 1rem;
        width: 100%;
        transition: all 0.2s;
    }
    .stButton > button:hover { opacity: 0.9; transform: translateY(-1px); }
    
    /* Status badges */
    .badge-active { background: #052e16; color: #4ade80; border: 1px solid #166534; padding: 2px 8px; border-radius: 12px; font-size: 0.75rem; font-weight: 600; }
    .badge-new { background: #1e3a5f; color: #60a5fa; border: 1px solid #1d4ed8; padding: 2px 8px; border-radius: 12px; font-size: 0.75rem; font-weight: 600; }
    
    h1, h2, h3 { color: #e2e8f0 !important; }
    p, li { color: #94a3b8; }
    
    /* War room header */
    .war-room-title {
        font-size: 2.2rem;
        font-weight: 800;
        background: linear-gradient(135deg, #7c6af7, #60a5fa);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    .war-room-subtitle { color: #64748b; font-size: 0.95rem; margin-top: -8px; }
</style>
""", unsafe_allow_html=True)


# ─── INIT ────────────────────────────────────────────────────────────────────────
init_db()

# Auto-populate if DB is empty
if get_ad_count() == 0:
    with st.spinner("Initializing with sample data..."):
        populate_sample_data()


# ─── HEADER ──────────────────────────────────────────────────────────────────────
col_title, col_refresh = st.columns([5, 1])
with col_title:
    st.markdown('<div class="war-room-title">⚔️ Competitor Ad War Room</div>', unsafe_allow_html=True)
    st.markdown('<div class="war-room-subtitle">Live intelligence on Bebodywise · Man Matters · Little Joys</div>', unsafe_allow_html=True)
with col_refresh:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🔄 Refresh Data"):
        with st.spinner("Collecting fresh ad data..."):
            clear_all_ads()
            populate_sample_data()
        st.rerun()

st.markdown("---")


# ─── SIDEBAR FILTERS ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🎯 Filters")

    all_df = get_all_ads()

    target_options = ["All"] + sorted(all_df["target_brand"].unique().tolist()) if not all_df.empty else ["All"]
    competitor_options = ["All"] + sorted(all_df["competitor_brand"].unique().tolist()) if not all_df.empty else ["All"]
    format_options = ["All", "Video", "Static", "Carousel"]
    theme_options = ["All", "UGC Testimonial", "Doctor Authority", "Ingredient Focus", "Before/After", "Offer/Discount", "Community Story"]

    target_filter = st.selectbox("Target Brand", target_options)
    competitor_filter = st.selectbox("Competitor Brand", competitor_options)
    format_filter = st.selectbox("Ad Format", format_options)
    theme_filter = st.selectbox("Creative Theme", theme_options)
    days_filter = st.slider("Max Days Running", 1, 150, 150)

    st.markdown("---")
    st.markdown("### 📊 Quick Stats")

    if not all_df.empty:
        st.metric("Total Ads", get_ad_count())
        st.metric("New (≤14 days)", len(all_df[all_df["days_running"] <= 14]))
        st.metric("Long Running (>60d)", len(all_df[all_df["days_running"] > 60]))
        st.metric("Evergreen (>90d)", len(all_df[all_df["days_running"] > 90]))

    st.markdown("---")
    st.markdown("### 🏢 Tracking Brands")
    for brand in ["Bebodywise", "Man Matters", "Little Joys"]:
        count = len(all_df[all_df["target_brand"] == brand]) if not all_df.empty else 0
        st.markdown(f"**{brand}** — {count} competitor ads")


# ─── FILTERED DATA ────────────────────────────────────────────────────────────────
df = get_filtered_ads(
    target_brand=target_filter,
    competitor_brand=competitor_filter,
    ad_format=format_filter,
    creative_theme=theme_filter,
    max_days=days_filter if days_filter < 150 else None
)


# ─── TOP METRICS ─────────────────────────────────────────────────────────────────
m1, m2, m3, m4, m5 = st.columns(5)

metrics = [
    ("Total Ads", len(df), "📊"),
    ("Active Brands", df["competitor_brand"].nunique() if not df.empty else 0, "🏢"),
    ("New Campaigns", len(df[df["days_running"] <= 14]) if not df.empty else 0, "🆕"),
    ("Proven Creatives", len(df[df["days_running"] > 60]) if not df.empty else 0, "🏆"),
    ("Avg Days Running", round(df["days_running"].mean(), 0) if not df.empty else 0, "📅"),
]

for col, (label, value, icon) in zip([m1, m2, m3, m4, m5], metrics):
    with col:
        st.markdown(f"""
        <div class="metric-card">
            <div style="font-size:1.5rem">{icon}</div>
            <div class="metric-number">{int(value)}</div>
            <div class="metric-label">{label}</div>
        </div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)


# ─── ROW 1: FORMAT + THEME CHARTS ─────────────────────────────────────────────
col1, col2 = st.columns(2)

with col1:
    st.markdown('<div class="section-header">📹 Creative Format Distribution</div>', unsafe_allow_html=True)
    if not df.empty:
        format_counts = df["ad_format"].value_counts().reset_index()
        format_counts.columns = ["Format", "Count"]
        colors = {"Video": "#7c6af7", "Static": "#60a5fa", "Carousel": "#10b981"}
        fig = px.bar(
            format_counts, x="Format", y="Count",
            color="Format",
            color_discrete_map=colors,
            template="plotly_dark",
        )
        fig.update_layout(
            plot_bgcolor="#1a1f2e",
            paper_bgcolor="#1a1f2e",
            showlegend=False,
            margin=dict(l=10, r=10, t=10, b=10),
            font=dict(color="#94a3b8"),
            bargap=0.3,
        )
        fig.update_traces(marker_line_color="rgba(0,0,0,0)", text=format_counts["Count"], textposition="outside")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No data available")

with col2:
    st.markdown('<div class="section-header">💬 Messaging Theme Analysis</div>', unsafe_allow_html=True)
    if not df.empty:
        theme_counts = df["creative_theme"].value_counts().reset_index()
        theme_counts.columns = ["Theme", "Count"]
        fig2 = px.bar(
            theme_counts, x="Count", y="Theme",
            orientation="h",
            color="Count",
            color_continuous_scale=["#3b82f6", "#7c6af7", "#a855f7"],
            template="plotly_dark",
        )
        fig2.update_layout(
            plot_bgcolor="#1a1f2e",
            paper_bgcolor="#1a1f2e",
            showlegend=False,
            coloraxis_showscale=False,
            margin=dict(l=10, r=10, t=10, b=10),
            font=dict(color="#94a3b8"),
            yaxis={"categoryorder": "total ascending"},
        )
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.info("No data available")


# ─── ROW 2: BRAND BREAKDOWN CHART ─────────────────────────────────────────────
st.markdown('<div class="section-header">🏢 Competitor Activity by Brand</div>', unsafe_allow_html=True)
if not df.empty:
    brand_format = df.groupby(["competitor_brand", "ad_format"]).size().reset_index(name="count")
    fig3 = px.bar(
        brand_format, x="competitor_brand", y="count",
        color="ad_format",
        barmode="stack",
        color_discrete_map={"Video": "#7c6af7", "Static": "#60a5fa", "Carousel": "#10b981"},
        template="plotly_dark",
        labels={"competitor_brand": "Brand", "count": "Ad Count", "ad_format": "Format"}
    )
    fig3.update_layout(
        plot_bgcolor="#1a1f2e",
        paper_bgcolor="#1a1f2e",
        margin=dict(l=10, r=10, t=10, b=80),
        font=dict(color="#94a3b8"),
        xaxis_tickangle=-30,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    st.plotly_chart(fig3, use_container_width=True)


# ─── ROW 3: MONITORING TABLE ───────────────────────────────────────────────────
st.markdown('<div class="section-header">📋 Competitor Monitoring Table</div>', unsafe_allow_html=True)
if not df.empty:
    display_df = df[[
        "competitor_brand", "target_brand", "ad_format",
        "creative_theme", "days_running", "status", "cta"
    ]].copy()
    display_df.columns = ["Competitor", "Target Brand", "Format", "Theme", "Days Running", "Status", "CTA"]

    # Color-code days running
    def style_days(val):
        if val > 90:
            return "background-color: #1a0a2e; color: #a855f7; font-weight: bold"
        elif val > 60:
            return "background-color: #0a1f14; color: #4ade80"
        elif val <= 14:
            return "background-color: #1e3a5f; color: #60a5fa"
        return ""

    styled = display_df.style.applymap(style_days, subset=["Days Running"])
    st.dataframe(styled, use_container_width=True, height=320)

    # Ad copy preview
    with st.expander("🔍 View Ad Copy Samples"):
        sample = df[["competitor_brand", "creative_theme", "ad_format", "ad_copy", "days_running"]].head(10)
        for _, row in sample.iterrows():
            st.markdown(f"""
            <div style="background:#1a1f2e; border:1px solid #2a3045; border-radius:8px; padding:12px; margin-bottom:8px;">
                <span style="color:#7c6af7; font-weight:600">{row['competitor_brand']}</span>
                <span style="color:#475569"> · {row['ad_format']} · {row['creative_theme']} · </span>
                <span style="color:#4ade80">{row['days_running']} days</span>
                <div style="color:#cbd5e1; margin-top:8px; font-size:0.88rem; font-style:italic">"{row['ad_copy'][:120]}..."</div>
            </div>""", unsafe_allow_html=True)


# ─── ROW 4: LONG RUNNING + NEW ADS ────────────────────────────────────────────
col_long, col_new = st.columns(2)

with col_long:
    st.markdown('<div class="section-header">🏆 Longest Running Ads (>60 days)</div>', unsafe_allow_html=True)
    long_df = df[df["days_running"] > 60] if not df.empty else pd.DataFrame()
    if not long_df.empty:
        top_long = long_df.nlargest(8, "days_running")[
            ["competitor_brand", "creative_theme", "ad_format", "days_running"]
        ]
        top_long.columns = ["Brand", "Theme", "Format", "Days Running"]
        st.dataframe(top_long, use_container_width=True, hide_index=True)
        st.caption(f"💡 {len(long_df)} proven creatives identified")
    else:
        st.info("No long-running ads in current filter")

with col_new:
    st.markdown('<div class="section-header">🆕 New Campaigns (≤14 days)</div>', unsafe_allow_html=True)
    new_df = df[df["days_running"] <= 14] if not df.empty else pd.DataFrame()
    if not new_df.empty:
        top_new = new_df.nsmallest(8, "days_running")[
            ["competitor_brand", "creative_theme", "ad_format", "days_running", "cta"]
        ]
        top_new.columns = ["Brand", "Theme", "Format", "Days", "CTA"]
        st.dataframe(top_new, use_container_width=True, hide_index=True)
        st.caption(f"🔔 {len(new_df)} fresh campaigns detected")
    else:
        st.info("No new ads in current filter")


# ─── CREATIVE GAP DETECTOR ────────────────────────────────────────────────────
st.markdown("<br>", unsafe_allow_html=True)
st.markdown('<div class="section-header">🔭 Creative Gap Detector — Market Opportunity Signals</div>', unsafe_allow_html=True)

if not df.empty:
    gaps = detect_creative_gaps(df)
    if gaps:
        gap_cols = st.columns(2)
        for i, gap in enumerate(gaps):
            with gap_cols[i % 2]:
                st.markdown(f"""
                <div class="gap-card">
                    <div class="gap-type">{gap['type']}</div>
                    <div class="gap-signal">⚡ {gap['signal']}</div>
                    <div class="gap-detail">{gap['detail']}</div>
                    <div class="gap-opportunity">→ {gap['opportunity']}</div>
                </div>""", unsafe_allow_html=True)
    else:
        st.info("No significant gaps detected with current filters.")


# ─── STRATEGY SUGGESTION ENGINE ───────────────────────────────────────────────
st.markdown("<br>", unsafe_allow_html=True)
st.markdown("---")

col_btn, col_desc = st.columns([2, 3])
with col_btn:
    generate_btn = st.button("🧠 Suggest Strategy", key="strategy_btn")
with col_desc:
    st.markdown("""
    <div style="color:#64748b; padding-top:8px; font-size:0.9rem">
        AI analyzes competitor ad patterns and generates your next week's marketing playbook.
        Based on <strong style="color:#94a3b8">real observed competitor behavior</strong> — not generic advice.
    </div>""", unsafe_allow_html=True)

if generate_btn:
    with st.spinner("🔍 Analyzing competitor patterns..."):
        insights = generate_competitor_insights(df)

    if "error" in insights:
        st.error(insights["error"])
    else:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("## 📊 Strategic Intelligence Report")

        # Headline
        st.markdown(f"""
        <div class="insight-card">
            <div style="color:#60a5fa; font-size:0.75rem; text-transform:uppercase; letter-spacing:0.1em; font-weight:600">HEADLINE INSIGHT</div>
            <div class="insight-headline" style="margin-top:8px">{insights.get('headline_insight', '')}</div>
        </div>""", unsafe_allow_html=True)

        # Key findings
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(f"""
            <div class="insight-card">
                <div class="insight-section-title">📹 Creative Trend</div>
                <div class="insight-text">{insights.get('creative_trend', '')}</div>
                <div class="insight-section-title">💬 Messaging Trend</div>
                <div class="insight-text">{insights.get('messaging_trend', '')}</div>
                <div class="insight-section-title">⏱️ Longevity Signal</div>
                <div class="insight-text">{insights.get('longevity_signal', '')}</div>
            </div>""", unsafe_allow_html=True)

        with c2:
            st.markdown(f"""
            <div class="insight-card">
                <div class="insight-section-title">🔄 Strategy Shifts</div>
                <div class="insight-text">{insights.get('strategy_shifts', '')}</div>
                <div class="insight-section-title">🏢 Competitor Positioning</div>
                <div class="insight-text">{insights.get('competitor_positioning', '')}</div>
                <div class="insight-section-title">🎯 Strategic Implication</div>
                <div class="insight-text">{insights.get('strategic_implication', '')}</div>
            </div>""", unsafe_allow_html=True)

        # Evidence
        evidence = insights.get("evidence", [])
        if evidence:
            st.markdown(f"""
            <div class="insight-card">
                <div class="insight-section-title">📌 Evidence from Ad Data</div>
                {''.join([f'<div class="insight-text" style="margin-top:6px">• {e}</div>' for e in evidence])}
                <div style="margin-top:12px; padding:12px; background:#1a2a3a; border-radius:8px; border-left: 3px solid #3b82f6;">
                    <div style="color:#60a5fa; font-weight:600; font-size:0.85rem">RECOMMENDED ACTION</div>
                    <div class="insight-text" style="margin-top:4px">{insights.get('recommended_action', '')}</div>
                </div>
            </div>""", unsafe_allow_html=True)

        # Monday Morning Actions
        st.markdown("### 📅 5 Monday Morning Actions")
        actions = insights.get("monday_morning_actions", [])
        for i, action in enumerate(actions, 1):
            st.markdown(f"""
            <div class="action-card">
                <div class="action-number">ACTION {i}</div>
                <div class="action-text">{action}</div>
            </div>""", unsafe_allow_html=True)

        # Raw data snapshot
        with st.expander("📊 View Full Dataset Summary"):
            summary = insights.get("summary", {})
            if summary:
                s1, s2, s3 = st.columns(3)
                with s1:
                    st.markdown("**Format Breakdown**")
                    for k, v in summary.get("format_distribution", {}).items():
                        st.markdown(f"- {k}: **{v}**")
                with s2:
                    st.markdown("**Theme Breakdown**")
                    for k, v in summary.get("theme_distribution", {}).items():
                        st.markdown(f"- {k}: **{v}**")
                with s3:
                    st.markdown("**Key Metrics**")
                    st.markdown(f"- Avg days running: **{summary.get('avg_days_running')}**")
                    st.markdown(f"- New ads (≤14d): **{summary.get('new_ads_count')}**")
                    st.markdown(f"- Long running (>60d): **{summary.get('long_running_count')}**")
                    st.markdown(f"- Evergreen (>90d): **{summary.get('very_long_running_count')}**")


# ─── FOOTER ───────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("""
<div style="text-align:center; color:#374151; font-size:0.8rem; padding:16px 0">
    ⚔️ Competitor Ad War Room · Built for D2C Marketing Intelligence ·
    Tracking Bebodywise · Man Matters · Little Joys
</div>""", unsafe_allow_html=True)
