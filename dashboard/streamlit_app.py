"""
Streamlit Dashboard for ChaiPoint Lead Generation System
---------------------------------------------------------
Interactive web dashboard to:
- View all generated leads
- Run the pipeline
- Visualize statistics with charts
- Export data to CSV

Run with: streamlit run dashboard/streamlit_app.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys
import os
import json

# Make sure modules are importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from utils.pipeline import LeadGenerationPipeline
from database.models import Company, get_engine, get_session, init_db
from models.cities import all_city_values

CITY_LABELS = all_city_values()

# ── Page Configuration ───────────────────────────────────────
st.set_page_config(
    page_title="ChaiPoint Lead Gen",
    page_icon="🍵",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Custom CSS ───────────────────────────────────────────────
st.markdown("""
<style>
    .main-header { font-size: 2.5rem; font-weight: 700; color: #B5451B; }
    .sub-header  { color: #666; margin-bottom: 2rem; }
    .metric-card { background: #FFF8F5; border-left: 4px solid #B5451B; padding: 1rem; border-radius: 8px; }
    /* Streamlit metric cards: use the real DOM selectors (CSS class names can vary) */
    div[data-testid="stMetric"] {
        background-color: #FFFFFF !important;
        border: 1px solid #D9D9D9 !important;
        border-radius: 10px !important;
    }
    div[data-testid="stMetricLabel"] {
        color: #111827 !important; /* near-black */
        font-weight: 700 !important;
    }
    div[data-testid="stMetricValue"] {
        color: #8B4513 !important; /* chai-brown */
        font-weight: 800 !important;
        font-size: 1.5rem !important;
    }
    /* Extra fallbacks: Streamlit may render labels/values with spans/classes */
    div[data-testid="stMetric"] {
        color: #111827 !important;
    }
    div[data-testid="stMetric"] .stMetricLabel,
    span[data-testid="stMetricLabel"],
    span.stMetricLabel {
        color: #111827 !important;
        font-weight: 700 !important;
    }
    div[data-testid="stMetric"] .stMetricValue,
    span[data-testid="stMetricValue"],
    span.stMetricValue {
        color: #8B4513 !important;
        font-weight: 800 !important;
    }
    .high-score  { background: #E8F5E9; color: #2E7D32; padding: 4px 8px; border-radius: 4px; font-weight: bold; }
    .med-score   { background: #FFF8E1; color: #F57F17; padding: 4px 8px; border-radius: 4px; font-weight: bold; }
    .low-score   { background: #FFEBEE; color: #C62828; padding: 4px 8px; border-radius: 4px; font-weight: bold; }
</style>
""", unsafe_allow_html=True)

# ── Database Setup ───────────────────────────────────────────
@st.cache_resource
def get_db_session():
    engine = get_engine()
    init_db(engine)
    return engine

engine = get_db_session()

_DASHBOARD_DIR = os.path.dirname(os.path.abspath(__file__))
_LOGO_PATH = os.path.join(_DASHBOARD_DIR, "assets", "chaipoint_wordmark.svg")


def load_leads():
    """Load all leads from database."""
    session = get_session(engine)
    try:
        companies = session.query(Company).order_by(Company.employee_count.desc()).all()
        return [c.to_dict() for c in companies]
    finally:
        session.close()


def run_pipeline_cached(cities, limit, use_ai):
    """Run the full pipeline and return results."""
    pipeline = LeadGenerationPipeline(
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
        use_ai=use_ai
    )
    return pipeline.run(cities=cities, limit=limit)


# ── Sidebar ──────────────────────────────────────────────────
with st.sidebar:
    st.image(_LOGO_PATH, use_container_width=True, caption="Chai Point")
    st.markdown("### 🍵 Lead Generation Control Panel")
    st.markdown("---")

    st.markdown("**Select Cities to Search**")
    selected_cities = st.multiselect(
        "Cities",
        options=CITY_LABELS,
        default=["Delhi", "Bangalore", "Gurgaon", "Noida", "Pune", "Indore"],
        label_visibility="collapsed",
    )

    st.markdown("---")
    limit  = st.slider("Max Companies to Process", 5, 20, 10)
    use_ai = st.toggle("Enable AI Insights (Claude)", value=True)
    
    st.markdown("---")
    run_btn = st.button("🚀 Run Lead Generation", type="primary", use_container_width=True)
    
    st.markdown("---")
    st.markdown("**Filters**")
    score_filter = st.selectbox("Filter by Lead Score", ["All", "High", "Medium", "Low"])
    city_filter  = st.selectbox("Filter by City", ["All"] + CITY_LABELS)


# ── Main Content ─────────────────────────────────────────────
st.markdown('<h1 class="main-header">🍵 Chai Point Lead Generation Dashboard</h1>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">AI-powered B2B lead discovery for tea vending machine deployment</p>', unsafe_allow_html=True)

# ── Run Pipeline ─────────────────────────────────────────────
if run_btn:
    if not selected_cities:
        st.error("Please select at least one city!")
    else:
        with st.spinner(f"Running AI pipeline for {selected_cities}..."):
            try:
                results = run_pipeline_cached(selected_cities, limit, use_ai)
                st.success(f"✅ Pipeline complete! Processed {len(results)} companies.")
                st.rerun()
            except Exception as e:
                st.error(f"Pipeline error: {str(e)}")

# ── Load Data ────────────────────────────────────────────────
leads = load_leads()

if not leads:
    st.info("No leads yet. Click **Run Lead Generation** in the sidebar to start!")
    st.stop()

# Apply filters
filtered = leads
if score_filter != "All":
    filtered = [l for l in filtered if l.get("lead_score") == score_filter]
if city_filter != "All":
    filtered = [l for l in filtered if l.get("city") == city_filter]

df = pd.DataFrame(filtered)

# ── KPI Metrics ──────────────────────────────────────────────
st.markdown("### 📊 Key Metrics")
col1, col2, col3, col4, col5 = st.columns(5)

total_companies = len(leads)
total_employees = sum(l.get("employee_count", 0) for l in leads)
total_machines  = sum(l.get("machines_recommended", 0) for l in leads)
high_leads      = len([l for l in leads if l.get("lead_score") == "High"])
est_revenue     = total_machines * 150 * 10 * 26  # cups/day * price * days/month

col1.metric("🏢 Total Companies", total_companies)
col2.metric("👥 Total Employees", f"{total_employees:,}")
col3.metric("🍵 Machines Needed", total_machines)
col4.metric("⭐ High-Score Leads", high_leads)
col5.metric("💰 Est. Monthly Rev", f"₹{est_revenue:,.0f}")

st.markdown("---")

# ── Charts ───────────────────────────────────────────────────
st.markdown("### 📈 Analytics")
chart1, chart2, chart3 = st.columns(3)

with chart1:
    score_counts = {}
    for l in leads:
        s = l.get("lead_score", "Unknown")
        score_counts[s] = score_counts.get(s, 0) + 1
    fig_pie = px.pie(
        names=list(score_counts.keys()),
        values=list(score_counts.values()),
        title="Lead Score Distribution",
        color_discrete_map={"High": "#4CAF50", "Medium": "#FF9800", "Low": "#F44336"}
    )
    st.plotly_chart(fig_pie, use_container_width=True)

with chart2:
    city_counts = {}
    for l in leads:
        c = l.get("city", "Unknown")
        city_counts[c] = city_counts.get(c, 0) + 1
    fig_bar = px.bar(
        x=list(city_counts.keys()),
        y=list(city_counts.values()),
        title="Companies by City",
        color_discrete_sequence=["#B5451B"]
    )
    st.plotly_chart(fig_bar, use_container_width=True)

with chart3:
    fig_scatter = px.scatter(
        df,
        x="employee_count",
        y="machines_recommended",
        color="lead_score",
        hover_data=["name", "city"],
        title="Employees vs Machines Needed",
        color_discrete_map={"High": "#4CAF50", "Medium": "#FF9800", "Low": "#F44336"}
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

st.markdown("---")

# ── Leads Table ──────────────────────────────────────────────
st.markdown(f"### 📋 Lead Pipeline ({len(filtered)} companies)")

if not filtered:
    st.warning("No companies match the current filters.")
else:
    for lead in filtered:
        score = lead.get("lead_score", "N/A")
        score_color = {"High": "🟢", "Medium": "🟡", "Low": "🔴"}.get(score, "⚪")
        
        with st.expander(
            f"{score_color} **{lead['name']}** | {lead['city']} | "
            f"{lead['employee_count']:,} employees | "
            f"{lead['machines_recommended']} machine(s) | Score: **{score}**"
        ):
            col_a, col_b = st.columns(2)
            
            with col_a:
                st.markdown("**Company Details**")
                st.write(f"🏭 Industry: {lead.get('industry', 'N/A')}")
                st.write(f"🌐 Website: {lead.get('website', 'N/A')}")
                st.write(f"👥 Employees: {lead['employee_count']:,}")
                st.write(f"🍵 Machines: {lead['machines_recommended']}")
                
                st.markdown("**Point of Contact**")
                st.write(f"👤 Name: {lead.get('contact_name', 'N/A')}")
                st.write(f"💼 Role: {lead.get('contact_role', 'N/A')}")
                if lead.get('contact_linkedin'):
                    st.write(f"🔗 [LinkedIn Profile]({lead['contact_linkedin']})")
            
            with col_b:
                st.markdown("**AI Insights**")
                st.info(f"**Why Good Target:** {lead.get('why_good_target', 'N/A')}")
                st.success(f"**Sales Approach:** {lead.get('sales_approach', 'N/A')}")

    # ── Export ───────────────────────────────────────────────
    st.markdown("---")
    csv_data = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "📥 Export to CSV",
        data=csv_data,
        file_name="chaipoint_leads.csv",
        mime="text/csv",
        type="secondary"
    )
