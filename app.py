import os
import streamlit as st

from ai_insights import generate_executive_briefing, get_exception_tables
from charts import (
    plot_branch_revenue,
    plot_daily_trend,
    plot_freight_verticals,
    plot_sales_leaderboard,
    plot_tax_and_payment,
    plot_team_share,
    plot_top_charges,
    plot_top_clients,
    plot_wip_pipeline,
)
from data_processor import format_inr, load_clean_workbook

# ---------------------------------------------------------
# 1. PAGE CONFIG & THEME
# ---------------------------------------------------------
st.set_page_config(
    page_title="Prologis Freight | Revenue & AI Operations Dashboard",
    page_icon="🚢",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .main { background-color: #0E1117; }
    div[data-testid="metric-container"] {
        background: linear-gradient(135deg, #161B26 0%, #1F2636 100%);
        border: 1px solid #2D3748;
        padding: 16px 20px;
        border-radius: 12px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
    }
    div[data-testid="metric-container"] label {
        color: #A0AEC0 !important;
        font-size: 0.88rem !important;
        font-weight: 600 !important;
    }
    div[data-testid="metric-container"] div[data-testid="stMetricValue"] {
        color: #F7FAFC !important;
        font-size: 1.65rem !important;
        font-weight: 700 !important;
    }
    .insight-card {
        background-color: #161B26;
        border-left: 4px solid #38B2AC;
        padding: 16px 20px;
        border-radius: 8px;
        margin-bottom: 12px;
    }
    .alert-card {
        background-color: #1F171A;
        border-left: 4px solid #F56565;
        padding: 16px 20px;
        border-radius: 8px;
        margin-bottom: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# 2. SIDEBAR & DATA INGESTION
# ---------------------------------------------------------
st.sidebar.markdown("## 🚢 Prologis Freight India")
st.sidebar.caption("AI Operations & Revenue Intelligence")

uploaded_file = st.sidebar.file_uploader("Upload Cleaned Revenue Workbook (.xlsx)", type=["xlsx"])
default_path = "CLEANED_REVENUE_NOV_2026.xlsx"

if uploaded_file is not None:
    data_source = uploaded_file
elif os.path.exists(default_path):
    data_source = default_path
else:
    st.error("Please place `CLEANED_REVENUE_NOV_2026.xlsx` in the project folder or upload it in the sidebar.")
    st.stop()

df, wip_df, audit_stats = load_clean_workbook(data_source)

st.sidebar.markdown("---")
st.sidebar.subheader("🔍 Slice & Filter Data")

selected_branch = st.sidebar.selectbox("Branch", ["All"] + sorted(df["Branch Name"].unique().tolist()))
selected_team = st.sidebar.selectbox("Sales Team", ["All"] + sorted(df["TEAM"].unique().tolist()))
selected_vertical = st.sidebar.selectbox("Freight Vertical (A/C Name)", ["All"] + sorted(df["A/C Name"].unique().tolist()))
voucher_types = st.sidebar.multiselect(
    "Voucher Type",
    options=df["Voucher Type"].unique().tolist(),
    default=df["Voucher Type"].unique().tolist(),
)

filtered_df = df.copy()
if selected_branch != "All":
    filtered_df = filtered_df[filtered_df["Branch Name"] == selected_branch]
if selected_team != "All":
    filtered_df = filtered_df[filtered_df["TEAM"] == selected_team]
if selected_vertical != "All":
    filtered_df = filtered_df[filtered_df["A/C Name"] == selected_vertical]
if voucher_types:
    filtered_df = filtered_df[filtered_df["Voucher Type"].isin(voucher_types)]

st.sidebar.markdown("---")
gemini_key = st.sidebar.text_input("Optional: Gemini API Key (Live AI Summary)", type="password")

# ---------------------------------------------------------
# 3. HEADER & KPI CARDS
# ---------------------------------------------------------
st.title("📊 Freight Revenue & Operations Intelligence Dashboard")
st.caption(
    f"Reporting Period: **{df['Voucher Date'].min().strftime('%d %b %Y')} – {df['Voucher Date'].max().strftime('%d %b %Y')}** "
    f"| Reconciled across `Sheet1`, `Team_Mapping` & `WIP_Summary`"
)

net_revenue = filtered_df["REVENUE"].sum()
gross_revenue = filtered_df[filtered_df["Voucher Type"] == "INVOICE"]["REVENUE"].sum()
credit_notes = filtered_df[filtered_df["Voucher Type"] == "CREDIT NOTE VOUCHER"]["REVENUE"].sum()
unique_jobs = filtered_df["Job No."].nunique()
unique_clients = filtered_df["Organization Name"].nunique()
avg_aging = filtered_df["Aging"].mean() if len(filtered_df) > 0 else 0

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Net Revenue", format_inr(net_revenue), f"Gross: {format_inr(gross_revenue)}")
k2.metric(
    "Credit Note Impact",
    format_inr(credit_notes),
    f"{(abs(credit_notes) / gross_revenue * 100):.1f}% of Gross" if gross_revenue else "0%",
)
k3.metric("Active Jobs / Shipments", f"{unique_jobs}", f"{unique_clients} Clients")
k4.metric("Avg. Invoice Aging", f"{avg_aging:.1f} Days", "Range: 1–13 Days")
k5.metric(
    "Total Billed (Incl. Tax)",
    format_inr(filtered_df["Total Amount"].sum()),
    f"GST: {format_inr(filtered_df['Tax Amount'].sum())}",
)

st.markdown("---")

# ---------------------------------------------------------
# 4. MODULAR DASHBOARD TABS
# ---------------------------------------------------------
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "📈 Executive & Branch Overview",
        "👥 Sales Teams & WIP Pipeline",
        "🚢 Freight Verticals & Charges",
        "🤖 AI Automation & Anomaly Audit",
    ]
)

with tab1:
    c1, c2 = st.columns([1.15, 1])
    with c1:
        st.subheader("Branch-Wise Net Revenue")
        st.plotly_chart(plot_branch_revenue(filtered_df), use_container_width=True)
    with c2:
        st.subheader("Daily Billing Trend (Nov 2 – Nov 14)")
        st.plotly_chart(plot_daily_trend(filtered_df), use_container_width=True)

    st.subheader("🏆 Top 10 Clients by Net Revenue")
    st.plotly_chart(plot_top_clients(filtered_df), use_container_width=True)

with tab2:
    t1, t2 = st.columns(2)
    with t1:
        st.subheader("Team-Wise Revenue Share")
        st.plotly_chart(plot_team_share(filtered_df), use_container_width=True)
    with t2:
        st.subheader("Sales Owner Leaderboard")
        st.plotly_chart(plot_sales_leaderboard(filtered_df), use_container_width=True)

    st.markdown("---")
    st.subheader("📦 Booked Revenue vs. Work-In-Progress (WIP) Pipeline")
    st.plotly_chart(plot_wip_pipeline(wip_df), use_container_width=True)

with tab3:
    v1, v2 = st.columns(2)
    with v1:
        st.subheader("Revenue by Freight Mode / Vertical")
        st.plotly_chart(plot_freight_verticals(filtered_df), use_container_width=True)
    with v2:
        st.subheader("Top 10 Billing Charge Heads")
        st.plotly_chart(plot_top_charges(filtered_df), use_container_width=True)

    st.subheader("Taxable vs. Non-Taxable Split & Payment Settlement Status")
    s1, s2 = st.columns(2)
    fig_tax, fig_pay = plot_tax_and_payment(filtered_df)
    with s1:
        st.plotly_chart(fig_tax, use_container_width=True)
    with s2:
        st.plotly_chart(fig_pay, use_container_width=True)

with tab4:
    st.subheader("🤖 Automated Data Hygiene & AI Exception Detection")
    st.write(
        "Built for Prologis Freight AI Operations: validates ERP records, tracks credit note reversals, "
        "flags overdue unmatched invoices for automated follow-ups, and generates management summaries."
    )

    a1, a2, a3 = st.columns(3)
    a1.metric("Clean ERP Records", f"{audit_stats['total_rows']} Rows", "100% Reconciled to ₹4.77 Cr")
    a2.metric("Credit Note Vouchers", f"{audit_stats['credit_note_count']}", f"Reversal: {format_inr(credit_notes)}")
    a3.metric("Missing Payment Terms", f"{audit_stats['missing_payment_terms']} Rows", "Flagged for ERP validation")

    cn_orgs, overdue_df = get_exception_tables(filtered_df)

    col_left, col_right = st.columns(2)
    with col_left:
        st.markdown(
            f"""
            <div class="alert-card">
                <strong>🚨 Credit Note & Billing Reversal Watch</strong><br/>
                <b>{len(cn_orgs)} organizations</b> had credit notes totaling <b>{format_inr(credit_notes)}</b>.
                Automating pre-invoice rate-card checks via LLM can prevent repeat billing reversals.
            </div>
            """,
            unsafe_allow_html=True,
        )
        if not cn_orgs.empty:
            st.dataframe(cn_orgs, use_container_width=True, hide_index=True)

    with col_right:
        st.markdown(
            f"""
            <div class="insight-card">
                <strong>⏱️ Automated Collections Trigger (Aging ≥ 10 Days)</strong><br/>
                <b>{len(overdue_df)} line items</b> worth <b>{format_inr(overdue_df['REVENUE'].sum())}</b> are ≥10 days old and unmatched.
                Ideal trigger for an n8n / Python email reminder workflow.
            </div>
            """,
            unsafe_allow_html=True,
        )
        if not overdue_df.empty:
            st.dataframe(
                overdue_df[["Voucher No.", "Organization Name", "Branch Name", "REVENUE", "Aging"]].head(10),
                use_container_width=True,
                hide_index=True,
            )

    st.markdown("---")
    st.subheader("🧠 AI Executive Briefing")
    if st.button("Generate Management Summary"):
        status, msg = generate_executive_briefing(filtered_df, audit_stats, overdue_df, gemini_key)
        getattr(st, status)(msg)

    with st.expander("📄 Inspect Full Reconciled Dataset"):
        st.dataframe(filtered_df, use_container_width=True)