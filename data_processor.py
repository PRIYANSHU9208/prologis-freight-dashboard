import pandas as pd
import streamlit as st


def format_inr(num: float) -> str:
    """Format numeric values into Indian Lakhs or Crores."""
    abs_num = abs(num)
    sign = "-" if num < 0 else ""
    if abs_num >= 1e7:
        return f"{sign}₹{abs_num / 1e7:.2f} Cr"
    elif abs_num >= 1e5:
        return f"{sign}₹{abs_num / 1e5:.2f} L"
    return f"{sign}₹{abs_num:,.0f}"


@st.cache_data
def load_clean_workbook(file_source):
    """Load and merge Sheet1, Team_Mapping, and WIP_Summary from the cleaned Excel file."""
    xls = pd.ExcelFile(file_source)

    # 1. Load & standardize Sheet1
    df1 = pd.read_excel(xls, sheet_name="Sheet1")
    df1 = df1.dropna(subset=["Branch Name"]).copy()

    str_cols = [
        "Branch Name",
        "Organization Name",
        "Voucher Type",
        "A/C Name",
        "Charges",
        "Currency",
        "Payment Terms",
    ]
    for col in str_cols:
        if col in df1.columns:
            df1[col] = df1[col].astype(str).str.strip()
            df1.loc[df1[col].isin(["nan", "None", ""]), col] = "UNSPECIFIED"

    df1["Voucher Date"] = pd.to_datetime(df1["Voucher Date"], errors="coerce")
    df1["Payment Status"] = df1["Against/Matching date"].apply(
        lambda x: "Matched / Settled" if pd.notna(x) and str(x).strip() != "" else "Open / Unmatched"
    )

    # 2. Load & merge Team_Mapping
    team_map = pd.read_excel(xls, sheet_name="Team_Mapping")
    team_map.columns = [c.strip() for c in team_map.columns]
    team_map["Branch Name"] = team_map["Branch Name"].astype(str).str.strip()
    team_map["Organization Name"] = team_map["Organization Name"].astype(str).str.strip()
    team_map["SALES"] = team_map["SALES"].fillna("UNASSIGNED").astype(str).str.strip()
    team_map["TEAM"] = team_map["TEAM"].fillna("UNASSIGNED").astype(str).str.strip()

    merged_df = pd.merge(
        df1,
        team_map[["Branch Name", "Organization Name", "SALES", "TEAM"]].drop_duplicates(),
        on=["Branch Name", "Organization Name"],
        how="left",
    )
    merged_df["TEAM"] = merged_df["TEAM"].fillna("CANCELLED / RE-BILLED")
    merged_df["SALES"] = merged_df["SALES"].fillna("UNASSIGNED")

    # 3. Load WIP_Summary
    wip_df = pd.read_excel(xls, sheet_name="WIP_Summary")
    wip_df.columns = [c.strip() for c in wip_df.columns]
    wip_df = wip_df.rename(
        columns={
            "Team Wise": "Team_Vertical",
            "Amount": "Booked_Revenue",
            "WIP": "WIP_Amount",
            "Total Revenue+WIP": "Total_Pipeline",
        }
    )
    for col in ["Booked_Revenue", "WIP_Amount", "Total_Pipeline"]:
        if col in wip_df.columns:
            wip_df[col] = pd.to_numeric(wip_df[col], errors="coerce").fillna(0)

    # 4. Data quality & audit counters
    audit_stats = {
        "total_rows": len(merged_df),
        "missing_payment_terms": int((merged_df["Payment Terms"] == "UNSPECIFIED").sum()),
        "credit_note_count": int((merged_df["Voucher Type"] == "CREDIT NOTE VOUCHER").sum()),
        "unmapped_zero_net_rows": int((merged_df["TEAM"] == "CANCELLED / RE-BILLED").sum()),
    }

    return merged_df, wip_df, audit_stats