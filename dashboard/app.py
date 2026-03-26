"""
dashboard/app.py
-----------------
Streamlit Dashboard
--------------------
Interactive UI for the Chai Point Lead Generation System.

Features:
  - Filter by city, industry, and employee count
  - View leads in a rich data table
  - See AI insights per company
  - Download results as CSV
  - Charts and statistics

To run:
  streamlit run dashboard/app.py
"""

import sys
import os
import pandas as pd
import io
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Add parent to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from models.cities import all_city_values
from models.schemas import LeadRequest, City, Industry, LeadScore
from agents.pipeline import LeadGenerationPipeline

_DASHBOARD_DIR = os.path.dirname(os.path.abspath(__file__))
_LOGO_PATH = os.path.join(_DASHBOARD_DIR, "assets", "chaipoint_wordmark.svg")
_HERO_IMAGE_PATH = os.path.join(_DASHBOARD_DIR, "assets", "chai_hero.svg")

# ─────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────

st.set_page_config(
    page_title="Chai Point Lead Generator",
    page_icon="🍵",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─────────────────────────────────────────────
# CUSTOM CSS
# ─────────────────────────────────────────────

st.markdown("""
<style>
    .main { background-color: #FAFAF8; }
    .cp-hero {
        background: linear-gradient(135deg, #FFF8F0 0%, #FDEFD8 100%);
        border: 1px solid #E8D9C8;
        border-radius: 14px;
        padding: 1.1rem 1.2rem;
        margin-bottom: 0.9rem;
    }
    .cp-hero-title {
        color: #6B3410;
        font-size: 1.35rem;
        font-weight: 800;
        margin-bottom: 0.3rem;
    }
    .cp-hero-sub {
        color: #4B5563;
        font-size: 0.98rem;
        margin-bottom: 0;
    }
    .cp-chip {
        display: inline-block;
        background: #6B3410;
        color: #FFFFFF;
        border-radius: 999px;
        padding: 0.2rem 0.65rem;
        font-size: 0.78rem;
        margin-right: 0.35rem;
        margin-top: 0.35rem;
    }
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
    /* Custom KPI cards (replaces st.metric so we can fully control colors) */
    .kpi-card {
        border-radius: 14px;
        padding: 14px 16px;
        border: 1px solid rgba(0,0,0,0.08);
        box-shadow: 0 6px 18px rgba(0,0,0,0.04);
        min-height: 92px;
    }
    .kpi-label {
        font-size: 0.95rem;
        font-weight: 800;
        color: rgba(255,255,255,0.97);
        margin-bottom: 6px;
    }
    .kpi-value {
        font-size: 2.05rem;
        font-weight: 900;
        color: #FFFFFF;
        line-height: 1.05;
    }
    .kpi-total     { background: #8B4513; border-color: #6B3410; }
    .kpi-high      { background: #15803D; border-color: #0F6B2F; }
    .kpi-employees { background: #1D4ED8; border-color: #1A3F9B; }
    .kpi-machines  { background: #7C3AED; border-color: #6D28D9; }
    .high-score { background-color: #D4EDDA; padding: 4px 10px; border-radius: 12px; color: #155724; font-weight: bold; }
    .medium-score { background-color: #FFF3CD; padding: 4px 10px; border-radius: 12px; color: #856404; font-weight: bold; }
    .low-score { background-color: #F8D7DA; padding: 4px 10px; border-radius: 12px; color: #721C24; font-weight: bold; }
    h1 { color: #8B4513 !important; }
    .sidebar .sidebar-content { background-color: #FFF8F0; }
    div[data-testid="stButton"] > button {
        border-radius: 10px !important;
        font-weight: 700 !important;
        border: 1px solid #B45309 !important;
    }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────────

st.title("🍵 Chai Point Lead Generation System")
st.markdown("*AI-powered corporate customer discovery for tea vending machines*")
st.divider()

hero_col1, hero_col2 = st.columns([3, 1.2], gap="large")
with hero_col1:
    st.markdown(
        """
        <div class="cp-hero">
            <div class="cp-hero-title">Find high-quality corporate chai leads faster</div>
            <p class="cp-hero-sub">Choose target cities, run the pipeline, and get priority leads with contacts, machine estimates, and AI sales insights.</p>
            <span class="cp-chip">Corporate Discovery</span>
            <span class="cp-chip">Lead Scoring</span>
            <span class="cp-chip">Sales Strategy</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
with hero_col2:
    st.image(_HERO_IMAGE_PATH, use_container_width=True)

# ─────────────────────────────────────────────
# SIDEBAR FILTERS
# ─────────────────────────────────────────────

with st.sidebar:
    st.image(_LOGO_PATH, use_container_width=True, caption="Chai Point")

    st.header("🔍 Search Filters")

    selected_cities = st.multiselect(
        "🏙️ Cities",
        options=all_city_values(),
        default=["Delhi", "Bangalore", "Gurgaon", "Noida", "Pune", "Indore"],
    )

    selected_industries = st.multiselect(
        "🏢 Industries (empty = all)",
        options=[i.value for i in Industry],
        default=[]
    )

    min_employees = st.slider(
        "👥 Minimum Employees",
        min_value=50,
        max_value=1000,
        value=100,
        step=50
    )

    max_leads = st.slider(
        "📋 Max Leads to Generate",
        min_value=5,
        max_value=23,
        value=15,
        step=1
    )

    st.divider()
    st.markdown("**🚫 Exclude Existing Customers**")
    st.caption("Companies already having Chai Point machines — these will be removed from results.")

    # Option 1: Manual text input
    excluded_text = st.text_area(
        "Type company names (one per line)",
        placeholder="e.g.\nInfosys\nWipro\nTCS",
        height=100,
        key="excluded_text"
    )

    # Option 2: Upload CSV / Excel
    excluded_file = st.file_uploader(
        "Or upload a CSV / Excel file",
        type=["csv", "xlsx", "xls"],
        help="File must have a column named 'company' or 'Company Name' or 'name'",
        key="excluded_file"
    )

    st.divider()
    run_button = st.button("🚀 Generate Leads", type="primary", use_container_width=True)

    st.divider()
    st.markdown("**ℹ️ How it works**")
    st.markdown("""
    1. **LeadFinder** discovers companies
    2. **Estimator** validates employee counts  
    3. **Predictor** calculates machines needed
    4. **ContactFinder** finds decision-makers
    5. **InsightAI** scores and strategizes
    """)

# ─────────────────────────────────────────────
# MAIN CONTENT
# ─────────────────────────────────────────────

# Initialize session state
if "leads_data" not in st.session_state:
    st.session_state.leads_data = None
    st.session_state.summary = ""

# Run pipeline when button clicked
if run_button:
    if not selected_cities:
        st.error("Please select at least one city.")
    else:
        with st.spinner("🤖 AI agents working... This may take 30-60 seconds..."):
            try:
                # ── Build excluded companies set ──────────────────────
                excluded_companies = set()

                # From manual text input
                if excluded_text and excluded_text.strip():
                    for line in excluded_text.strip().splitlines():
                        name = line.strip().lower()
                        if name:
                            excluded_companies.add(name)

                # From uploaded CSV / Excel file
                if excluded_file is not None:
                    try:
                        if excluded_file.name.endswith((".xlsx", ".xls")):
                            df_exc = pd.read_excel(excluded_file)
                        else:
                            df_exc = pd.read_csv(excluded_file)
                        # Auto-detect company name column
                        col = next(
                            (c for c in df_exc.columns
                             if c.strip().lower() in ["company", "company name", "name", "company_name"]),
                            df_exc.columns[0]
                        )
                        for val in df_exc[col].dropna():
                            excluded_companies.add(str(val).strip().lower())
                    except Exception as exc_err:
                        st.warning(f"⚠️ Could not read exclusion file: {exc_err}")

                # Map string selections back to enum values
                city_enums = [City(c) for c in selected_cities]
                industry_enums = [Industry(i) for i in selected_industries] if selected_industries else []

                request = LeadRequest(
                    cities=city_enums,
                    industries=industry_enums,
                    min_employees=min_employees,
                    max_leads=max_leads + len(excluded_companies)  # fetch extra to compensate
                )

                # Keep automatic mode selection (LIVE when keys/config are available).
                pipeline = LeadGenerationPipeline()
                response = pipeline.run(request)

                # ── Filter out existing customers ─────────────────────
                if excluded_companies:
                    before = len(response.leads)
                    response.leads = [
                        l for l in response.leads
                        if l.company_name.strip().lower() not in excluded_companies
                        and not any(exc in l.company_name.strip().lower() for exc in excluded_companies)
                    ]
                    response.leads = response.leads[:max_leads]
                    excluded_count = before - len(response.leads)
                    if excluded_count > 0:
                        st.info(f"🚫 Excluded **{excluded_count}** existing customer(s) from results.")

                st.session_state.leads_data = response.leads
                st.session_state.summary = response.summary
                if len(response.leads) == 0:
                    hint = ""
                    if selected_industries:
                        hint = " No companies matched the selected industries in the chosen cities. Try selecting more industries or different cities."
                    st.warning(f"⚠️ No leads found.{hint}")
                else:
                    st.success(f"✅ Found {len(response.leads)} leads!")

            except Exception as e:
                st.error(f"Error running pipeline: {e}")
                st.exception(e)

# ─────────────────────────────────────────────
# DISPLAY RESULTS
# ─────────────────────────────────────────────

if st.session_state.leads_data:
    leads = st.session_state.leads_data

    # ── AI SUMMARY ────────────────────────────────────────
    if st.session_state.summary:
        st.info(f"📊 **AI Summary:** {st.session_state.summary}")

    # ── KPI METRICS ───────────────────────────────────────
    col1, col2, col3, col4 = st.columns(4)

    high_count   = sum(1 for l in leads if l.lead_score == LeadScore.HIGH)
    medium_count = sum(1 for l in leads if l.lead_score == LeadScore.MEDIUM)
    total_employees = sum(l.estimated_employees for l in leads)
    total_machines  = sum(l.machines_required for l in leads)

    with col1:
        st.markdown(
            f"""
            <div class="kpi-card kpi-total">
              <div class="kpi-label">🏢 Total Leads</div>
              <div class="kpi-value">{len(leads)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            f"""
            <div class="kpi-card kpi-high">
              <div class="kpi-label">🔥 High Priority</div>
              <div class="kpi-value">{high_count}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            f"""
            <div class="kpi-card kpi-employees">
              <div class="kpi-label">👥 Total Employees</div>
              <div class="kpi-value">{total_employees:,}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col4:
        st.markdown(
            f"""
            <div class="kpi-card kpi-machines">
              <div class="kpi-label">☕ Machines Needed</div>
              <div class="kpi-value">{total_machines}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.divider()

    # ── CHARTS ────────────────────────────────────────────
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        # Lead score distribution
        score_counts = {
            "High": high_count,
            "Medium": medium_count,
            "Low": sum(1 for l in leads if l.lead_score == LeadScore.LOW)
        }
        fig_pie = px.pie(
            values=list(score_counts.values()),
            names=list(score_counts.keys()),
            title="Lead Score Distribution",
            color_discrete_map={"High": "#28a745", "Medium": "#ffc107", "Low": "#dc3545"},
            hole=0.4
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    with chart_col2:
        # Employees vs machines scatter
        df_chart = pd.DataFrame([{
            "Company": l.company_name,
            "Employees": l.estimated_employees,
            "Machines": l.machines_required,
            "Industry": l.industry.value,
            "Score": l.lead_score.value
        } for l in leads])

        fig_scatter = px.scatter(
            df_chart,
            x="Employees",
            y="Machines",
            color="Score",
            hover_name="Company",
            size="Machines",
            title="Employees vs. Machines Required",
            color_discrete_map={"High": "#28a745", "Medium": "#ffc107", "Low": "#dc3545"}
        )
        st.plotly_chart(fig_scatter, use_container_width=True)

    st.divider()

    # ── LEADS TABLE ───────────────────────────────────────
    st.subheader("📋 All Leads")

    # Convert to DataFrame for display
    rows = []
    for l in leads:
        primary_contact = l.contacts[0] if l.contacts else None
        rows.append({
            "Company": l.company_name,
            "Location": l.location,
            "Industry": l.industry.value,
            "Employees": l.estimated_employees,
            "Machines": l.machines_required,
            "Lead Score": l.lead_score.value,
            "Contact": f"{primary_contact.name} ({primary_contact.role})" if primary_contact else "N/A",
            "Website": l.website or "N/A"
        })

    df = pd.DataFrame(rows)

    # Color-code lead scores
    def color_score(val):
        colors = {
            "High":   "background-color: #D4EDDA; color: #155724; font-weight: 700;",
            "Medium": "background-color: #FFF3CD; color: #856404; font-weight: 700;",
            "Low":    "background-color: #F8D7DA; color: #721C24; font-weight: 700;",
        }
        return colors.get(val, "")

    styled_df = df.style.map(color_score, subset=["Lead Score"])
    st.dataframe(styled_df, use_container_width=True, height=400)

    # ── DOWNLOAD BUTTON ───────────────────────────────────
    csv = df.to_csv(index=False)
    st.download_button(
        label="📥 Download Leads as CSV",
        data=csv,
        file_name="chaipoint_leads.csv",
        mime="text/csv"
    )

    st.divider()

    # ── DETAILED LEAD CARDS ───────────────────────────────
    st.subheader("🔎 Lead Details")
    st.markdown("*Click on a company below to see full AI analysis*")

    # Filter to show only high priority by default
    show_all = st.checkbox("Show all leads (not just High priority)", value=False)
    display_leads = leads if show_all else [l for l in leads if l.lead_score == LeadScore.HIGH]

    for lead in display_leads:
        score_color = {"High": "🟢", "Medium": "🟡", "Low": "🔴"}
        icon = score_color.get(lead.lead_score.value, "⚪")

        with st.expander(f"{icon} {lead.company_name} — {lead.location} | {lead.machines_required} machine(s)"):
            col_a, col_b = st.columns(2)

            with col_a:
                st.markdown(f"**Industry:** {lead.industry.value}")
                st.markdown(f"**Employees:** ~{lead.estimated_employees:,}")
                st.markdown(f"**Machines:** {lead.machines_required}")
                st.markdown(f"**Website:** {lead.website or 'N/A'}")
                if lead.description:
                    st.markdown(f"**About:** {lead.description}")

                if lead.machine_placement:
                    st.markdown("**Suggested Placement:**")
                    for spot in lead.machine_placement:
                        st.markdown(f"  • {spot}")

            with col_b:
                st.markdown(f"**Lead Score:** {lead.lead_score.value}")
                st.markdown(f"**Reason:** {lead.lead_score_reason}")
                st.markdown(f"**Sales Approach:** {lead.sales_approach}")

                if lead.key_selling_points:
                    st.markdown("**Key Selling Points:**")
                    for point in lead.key_selling_points:
                        st.markdown(f"  ✓ {point}")

                if lead.contacts:
                    st.markdown("**Decision Makers:**")
                    for contact in lead.contacts:
                        st.markdown(f"  👤 **{contact.name}** — {contact.role}")
                        if contact.email_pattern:
                            st.markdown(f"     📧 {contact.email_pattern}")
                        if contact.linkedin_url:
                            st.markdown(f"     🔗 [LinkedIn]({contact.linkedin_url})")

else:
    # Empty state
    st.markdown("""
    <div style='text-align: center; padding: 80px 20px; color: #8B4513'>
        <h2>🍵 Ready to find your next corporate customers?</h2>
        <p style='font-size: 1.2rem; color: #666'>
            Select your target cities and click <strong>Generate Leads</strong> to start!
        </p>
    </div>
    """, unsafe_allow_html=True)
