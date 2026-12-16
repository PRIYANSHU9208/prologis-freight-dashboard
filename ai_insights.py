import pandas as pd
from data_processor import format_inr


def get_exception_tables(df: pd.DataFrame):
    """Extract Credit Note reversals and overdue unmatched invoices (>=10 days)."""
    cn_orgs = (
        df[df["Voucher Type"] == "CREDIT NOTE VOUCHER"]
        .groupby("Organization Name", as_index=False)["REVENUE"]
        .sum()
        .sort_values("REVENUE")
    )

    overdue_df = df[
        (df["Aging"] >= 10)
        & (df["Payment Status"] == "Open / Unmatched")
        & (df["REVENUE"] > 0)
    ].sort_values("REVENUE", ascending=False)

    return cn_orgs, overdue_df


def generate_executive_briefing(
    df: pd.DataFrame,
    audit_stats: dict,
    overdue_df: pd.DataFrame,
    gemini_api_key: str = "",
) -> tuple[str, str]:
    """Generate management summary via Gemini API with an automatic rule-based fallback."""
    net_rev = df["REVENUE"].sum()
    gross_rev = df[df["Voucher Type"] == "INVOICE"]["REVENUE"].sum()
    credit_notes = df[df["Voucher Type"] == "CREDIT NOTE VOUCHER"]["REVENUE"].sum()

    if len(df) == 0:
        return "warning", "No records match the current filter selection."

    top_branch = df.groupby("Branch Name")["REVENUE"].sum().idxmax()
    top_branch_val = df.groupby("Branch Name")["REVENUE"].sum().max()
    top_vertical = df.groupby("A/C Name")["REVENUE"].sum().idxmax()

    if gemini_api_key.strip():
        try:
            from google import genai

            client = genai.Client(api_key=gemini_api_key.strip())
            prompt = (
                f"You are an AI Operations Analyst at Prologis Freight India. "
                f"Summarize this freight revenue dataset (Nov 2–14, 2026) in 4 concise executive bullet points:\n"
                f"- Net Revenue: {format_inr(net_rev)} (Gross: {format_inr(gross_rev)}, Credit Notes: {format_inr(credit_notes)})\n"
                f"- Top Branch: {top_branch} ({format_inr(top_branch_val)})\n"
                f"- Top Vertical: {top_vertical}\n"
                f"- Unmatched Invoices >= 10 days aging: {len(overdue_df)} items worth {format_inr(overdue_df['REVENUE'].sum())}\n"
                f"- Missing Payment Terms in ERP: {audit_stats['missing_payment_terms']} rows\n"
                f"Include 2 concrete AI/n8n workflow automation recommendations."
            )
            response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
            return "success", response.text
        except Exception as exc:
            fallback_note = f"*(Gemini API unavailable: {exc} — displaying automated rule-based summary)*\n\n"
    else:
        fallback_note = ""

    cn_pct = (abs(credit_notes) / gross_rev * 100) if gross_rev else 0
    summary = (
        f"{fallback_note}"
        f"**Executive Revenue & Operations Summary:**\n"
        f"1. **Primary Revenue Engine:** **{top_branch}** leads all branches at **{format_inr(top_branch_val)}**, driven predominantly by **{top_vertical}**.\n"
        f"2. **Billing Reversal Leakage:** Credit notes reversed **{format_inr(abs(credit_notes))}** ({cn_pct:.2f}% of gross billing) — deploying an LLM pre-invoice rate-card check can prevent repeat disputes.\n"
        f"3. **Collections Automation Trigger:** **{len(overdue_df)} unmatched invoice items** ({format_inr(overdue_df['REVENUE'].sum())}) have crossed 10 days aging; an automated n8n/Python payment reminder workflow can accelerate cash collection.\n"
        f"4. **ERP Input Hygiene:** **{audit_stats['missing_payment_terms']} records** lacked Payment Terms in ERP, highlighting the need for automated validation rules at ingestion."
    )
    return "info", summary