import pandas as pd
import plotly.express as px
from data_processor import format_inr


def _apply_clean_layout(fig, height=380, right_margin=60, x_title="", y_title=""):
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=right_margin, t=20, b=20),
        xaxis_title=x_title,
        yaxis_title=y_title,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def plot_branch_revenue(df: pd.DataFrame):
    branch_rev = (
        df.groupby("Branch Name", as_index=False)["REVENUE"]
        .sum()
        .sort_values("REVENUE", ascending=True)
    )
    fig = px.bar(
        branch_rev,
        x="REVENUE",
        y="Branch Name",
        orientation="h",
        text=branch_rev["REVENUE"].apply(format_inr),
        color="REVENUE",
        color_continuous_scale="Tealgrn",
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_coloraxes(showscale=False)
    return _apply_clean_layout(fig, height=380, right_margin=65, x_title="Net Revenue (INR)")


def plot_daily_trend(df: pd.DataFrame):
    daily_rev = (
        df.groupby(["Voucher Date", "Voucher Type"], as_index=False)["REVENUE"]
        .sum()
        .sort_values("Voucher Date")
    )
    fig = px.bar(
        daily_rev,
        x="Voucher Date",
        y="REVENUE",
        color="Voucher Type",
        barmode="relative",
        color_discrete_map={"INVOICE": "#38B2AC", "CREDIT NOTE VOUCHER": "#F56565"},
    )
    fig.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    return _apply_clean_layout(fig, height=380, right_margin=10, x_title="Voucher Date", y_title="Revenue (INR)")


def plot_top_clients(df: pd.DataFrame, top_n: int = 10):
    top_clients = (
        df.groupby(["Organization Name", "Branch Name", "TEAM"], as_index=False)
        .agg(Net_Revenue=("REVENUE", "sum"), Jobs=("Job No.", "nunique"))
        .sort_values("Net_Revenue", ascending=False)
        .head(top_n)
        .sort_values("Net_Revenue", ascending=True)
    )
    fig = px.bar(
        top_clients,
        x="Net_Revenue",
        y="Organization Name",
        color="Branch Name",
        orientation="h",
        text=top_clients["Net_Revenue"].apply(format_inr),
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    return _apply_clean_layout(fig, height=420, right_margin=70, x_title="Net Revenue (INR)")


def plot_team_share(df: pd.DataFrame):
    team_rev = (
        df[df["REVENUE"] > 0]
        .groupby("TEAM", as_index=False)["REVENUE"]
        .sum()
        .sort_values("REVENUE", ascending=False)
    )
    fig = px.pie(
        team_rev,
        names="TEAM",
        values="REVENUE",
        hole=0.48,
        color_discrete_sequence=px.colors.qualitative.Prism,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    fig.update_layout(height=400, margin=dict(l=10, r=10, t=20, b=20), showlegend=False)
    return fig


def plot_sales_leaderboard(df: pd.DataFrame):
    sales_rev = (
        df.groupby(["SALES", "TEAM"], as_index=False)["REVENUE"]
        .sum()
        .sort_values("REVENUE", ascending=True)
    )
    fig = px.bar(
        sales_rev,
        x="REVENUE",
        y="SALES",
        color="TEAM",
        orientation="h",
        text=sales_rev["REVENUE"].apply(format_inr),
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    return _apply_clean_layout(fig, height=400, right_margin=65, x_title="Net Revenue (INR)")


def plot_wip_pipeline(wip_df: pd.DataFrame):
    wip_melted = wip_df.melt(
        id_vars=["Team_Vertical"],
        value_vars=["Booked_Revenue", "WIP_Amount"],
        var_name="Stage",
        value_name="Amount",
    )
    fig = px.bar(
        wip_melted,
        x="Team_Vertical",
        y="Amount",
        color="Stage",
        barmode="group",
        color_discrete_map={"Booked_Revenue": "#3182CE", "WIP_Amount": "#ED8936"},
    )
    fig.update_layout(
        xaxis_tickangle=-30,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return _apply_clean_layout(fig, height=420, right_margin=10, y_title="Amount (INR)")


def plot_freight_verticals(df: pd.DataFrame):
    ac_rev = (
        df.groupby("A/C Name", as_index=False)["REVENUE"]
        .sum()
        .sort_values("REVENUE", ascending=True)
    )
    fig = px.bar(
        ac_rev,
        x="REVENUE",
        y="A/C Name",
        orientation="h",
        text=ac_rev["REVENUE"].apply(format_inr),
        color="REVENUE",
        color_continuous_scale="Blues",
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_coloraxes(showscale=False)
    return _apply_clean_layout(fig, height=400, right_margin=65, x_title="Revenue (INR)")


def plot_top_charges(df: pd.DataFrame, top_n: int = 10):
    charge_rev = (
        df.groupby("Charges", as_index=False)["REVENUE"]
        .sum()
        .sort_values("REVENUE", ascending=False)
        .head(top_n)
        .sort_values("REVENUE", ascending=True)
    )
    fig = px.bar(
        charge_rev,
        x="REVENUE",
        y="Charges",
        orientation="h",
        text=charge_rev["REVENUE"].apply(format_inr),
        color="REVENUE",
        color_continuous_scale="Purp",
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_coloraxes(showscale=False)
    return _apply_clean_layout(fig, height=400, right_margin=65, x_title="Revenue (INR)")


def plot_tax_and_payment(df: pd.DataFrame):
    tax_split = pd.DataFrame(
        {
            "Category": ["Taxable Services", "Non-Taxable / Reimbursements"],
            "Amount": [df["Taxable Amount"].sum(), df["Non-Taxable Amount"].sum()],
        }
    )
    fig_tax = px.pie(
        tax_split,
        names="Category",
        values="Amount",
        hole=0.5,
        color_discrete_sequence=["#38B2AC", "#ECC94B"],
    )
    fig_tax.update_layout(height=320, margin=dict(l=10, r=10, t=20, b=20))

    pay_split = df.groupby(["Payment Terms", "Payment Status"], as_index=False)["REVENUE"].sum()
    fig_pay = px.bar(pay_split, x="Payment Terms", y="REVENUE", color="Payment Status", barmode="stack")
    fig_pay.update_layout(height=320, margin=dict(l=10, r=10, t=20, b=20))

    return fig_tax, fig_pay