"""
Afficionado Coffee Roasters - Product Optimization & Revenue Contribution Dashboard

Run:  streamlit run app.py
Data: place Afficionado_Coffee_Roasters.xlsx next to this script,
      or upload it from the sidebar.

Expected columns:
transaction_id, year, transaction_time, transaction_qty, unit_price, store_id,
store_location, product_id, product_category, product_type, product_detail
"""

import os

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Afficionado Coffee - Product Analytics", layout="wide")

REQUIRED = [
    "transaction_id", "transaction_qty", "unit_price", "store_location",
    "product_id", "product_category", "product_type", "product_detail",
]
DEFAULT_FILES = ["Afficionado_Coffee_Roasters.xlsx", "coffee_sales.csv", "coffee_sales.xlsx"]


# ---------------------------------------------------------------- data layer
@st.cache_data(show_spinner="Loading data...")
def read_file(source) -> pd.DataFrame:
    name = getattr(source, "name", str(source)).lower()
    if name.endswith((".xlsx", ".xls")):
        return pd.read_excel(source)
    return pd.read_csv(source)


@st.cache_data(show_spinner="Cleaning data...")
def clean(df: pd.DataFrame):
    """Return cleaned frame plus a dict describing what was removed."""
    report = {"rows_in": len(df)}
    df = df.copy()

    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    df["transaction_qty"] = pd.to_numeric(df["transaction_qty"], errors="coerce")
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")

    before = len(df)
    df = df.dropna(subset=["transaction_qty", "unit_price", "product_id"])
    report["null_or_non_numeric"] = before - len(df)

    before = len(df)
    df = df[(df["transaction_qty"] > 0) & (df["unit_price"] > 0)]
    report["non_positive_qty_or_price"] = before - len(df)

    before = len(df)
    df = df.drop_duplicates(subset=["transaction_id", "product_id", "transaction_qty", "unit_price"])
    report["duplicate_lines"] = before - len(df)

    if "transaction_time" in df.columns:
        # The file stores time of day only (HH:MM:SS), no calendar date.
        parsed = pd.to_datetime(df["transaction_time"].astype(str), format="%H:%M:%S", errors="coerce")
        report["unparsed_times"] = int(parsed.isna().sum())
        df["hour"] = parsed.dt.hour

    for col in ["store_location", "product_category", "product_type", "product_detail"]:
        df[col] = df[col].astype(str).str.strip()

    df["revenue"] = df["transaction_qty"] * df["unit_price"]
    report["rows_out"] = len(df)
    return df.reset_index(drop=True), report


def product_table(df: pd.DataFrame) -> pd.DataFrame:
    """One row per product with volume, revenue, share, efficiency, pareto fields."""
    if df.empty:
        return pd.DataFrame()
    g = (
        df.groupby(["product_id", "product_detail", "product_category", "product_type"], as_index=False)
        .agg(units=("transaction_qty", "sum"), revenue=("revenue", "sum"))
    )
    total = g["revenue"].sum()
    g["share_pct"] = g["revenue"] / total * 100
    # Efficiency = revenue per unit sold (average realised price per unit)
    g["efficiency"] = g["revenue"] / g["units"]
    g = g.sort_values("revenue", ascending=False).reset_index(drop=True)
    g["rank"] = np.arange(1, len(g) + 1)
    g["cum_share_pct"] = g["share_pct"].cumsum()
    g["volume_rank"] = g["units"].rank(ascending=False, method="min").astype(int)
    return g


def classify(prod: pd.DataFrame) -> pd.DataFrame:
    """Quadrants split at the median of units and revenue."""
    u_cut, r_cut = prod["units"].median(), prod["revenue"].median()

    def label(r):
        hi_u, hi_r = r["units"] >= u_cut, r["revenue"] >= r_cut
        if hi_u and hi_r:
            return "Hero items"
        if hi_u and not hi_r:
            return "High-volume drivers"
        if not hi_u and hi_r:
            return "Niche items"
        return "Underperformers"

    out = prod.copy()
    out["quadrant"] = out.apply(label, axis=1)
    return out, u_cut, r_cut


# ------------------------------------------------------------------- charts
def ranking_chart(prod, metric, top_n):
    col, title = ("revenue", "Revenue ($)") if metric == "Revenue" else ("units", "Units sold")
    top = prod.nlargest(top_n, col).sort_values(col)
    fig = px.bar(
        top, x=col, y="product_detail", orientation="h", color="product_category",
        labels={col: title, "product_detail": "", "product_category": "Category"},
        hover_data={"units": ":,", "revenue": ":$,.0f", "share_pct": ":.2f"},
    )
    fig.update_layout(height=max(380, top_n * 26), margin=dict(l=0, r=0, t=30, b=0))
    return fig


def donut_chart(df, level):
    g = df.groupby(level, as_index=False)["revenue"].sum().sort_values("revenue", ascending=False)
    fig = px.pie(g, names=level, values="revenue", hole=0.55)
    fig.update_traces(textposition="inside", textinfo="percent+label")
    fig.update_layout(showlegend=False, margin=dict(l=0, r=0, t=10, b=0), height=420)
    return fig


def scatter_chart(prod):
    q, u_cut, r_cut = classify(prod)
    colors = {
        "Hero items": "#2a9d8f", "High-volume drivers": "#e9c46a",
        "Niche items": "#457b9d", "Underperformers": "#e76f51",
    }
    fig = px.scatter(
        q, x="units", y="revenue", color="quadrant", color_discrete_map=colors,
        hover_name="product_detail",
        hover_data={"product_category": True, "units": ":,", "revenue": ":$,.0f", "quadrant": False},
        labels={"units": "Units sold", "revenue": "Revenue ($)", "quadrant": "Quadrant"},
    )
    fig.add_vline(x=u_cut, line_dash="dash", line_color="grey")
    fig.add_hline(y=r_cut, line_dash="dash", line_color="grey")
    fig.update_layout(height=480, margin=dict(l=0, r=0, t=10, b=0))
    return q, fig


def pareto_chart(prod):
    n = len(prod)
    cut_idx = int((prod["cum_share_pct"] >= 80).idxmax()) if n else 0
    n80 = cut_idx + 1
    fig = go.Figure()
    fig.add_bar(x=prod["rank"], y=prod["share_pct"], name="Product share (%)", marker_color="#b5c9d6")
    fig.add_scatter(
        x=prod["rank"], y=prod["cum_share_pct"], name="Cumulative share (%)",
        mode="lines", line=dict(color="#c1121f", width=3), yaxis="y2",
    )
    fig.add_hline(y=80, line_dash="dash", line_color="grey", yref="y2")
    fig.add_vline(x=n80, line_dash="dash", line_color="grey")
    fig.update_layout(
        height=460, margin=dict(l=0, r=0, t=10, b=0),
        xaxis_title="Products ranked by revenue",
        yaxis=dict(title="Product share (%)"),
        yaxis2=dict(title="Cumulative share (%)", overlaying="y", side="right", range=[0, 105]),
        legend=dict(orientation="h", y=1.08),
    )
    return fig, n80, n


# ---------------------------------------------------------------------- app
def load_source():
    st.sidebar.header("Data")
    up = st.sidebar.file_uploader("Upload transactions (CSV/XLSX)", type=["csv", "xlsx", "xls"])
    if up is not None:
        return read_file(up)
    for f in DEFAULT_FILES:
        if os.path.exists(f):
            return read_file(f)
    return None


def main():
    st.title("Product Optimization & Revenue Contribution")
    st.caption("Afficionado Coffee Roasters - transaction-level analysis")

    raw = load_source()
    if raw is None:
        st.info("Upload your transaction file in the sidebar, or save Afficionado_Coffee_Roasters.xlsx next to app.py.")
        st.stop()

    try:
        df, report = clean(raw)
    except ValueError as e:
        st.error(str(e))
        st.stop()

    # ---- sidebar filters
    st.sidebar.header("Filters")
    stores = sorted(df["store_location"].unique())
    cats = sorted(df["product_category"].unique())
    sel_stores = st.sidebar.multiselect("Store location", stores, default=stores)
    sel_cats = st.sidebar.multiselect("Product category", cats, default=cats)
    top_n = st.sidebar.slider("Top-N products", 5, 25, 10)

    with st.sidebar.expander("Data quality report"):
        for k, v in report.items():
            st.write(f"**{k.replace('_', ' ')}**: {v:,}")

    f = df[df["store_location"].isin(sel_stores) & df["product_category"].isin(sel_cats)]
    if f.empty:
        st.warning("No rows match the current filters.")
        st.stop()

    prod = product_table(f)

    # ---- KPI banner
    cat_rev = f.groupby("product_category")["revenue"].sum()
    top_cat = cat_rev.idxmax()
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total revenue", f"${f['revenue'].sum():,.0f}")
    k2.metric("Units sold", f"{int(f['transaction_qty'].sum()):,}")
    k3.metric("Active SKUs", f"{f['product_id'].nunique():,}")
    k4.metric("Top category", top_cat, f"{cat_rev.max() / cat_rev.sum() * 100:.1f}% of revenue")

    st.divider()

    # ---- ranking + donut
    left, right = st.columns([3, 2])
    with left:
        st.subheader("Product ranking")
        metric = st.radio("Rank by", ["Revenue", "Volume"], horizontal=True)
        st.plotly_chart(ranking_chart(prod, metric, top_n), use_container_width=True)
    with right:
        st.subheader("Revenue distribution")
        level = st.radio("Group by", ["product_category", "product_type"], horizontal=True,
                         format_func=lambda x: x.replace("_", " ").title())
        st.plotly_chart(donut_chart(f, level), use_container_width=True)

    # ---- scatter
    st.subheader("Popularity vs. revenue")
    st.caption("Dashed lines mark the median units and median revenue across the filtered products.")
    quad_df, scat = scatter_chart(prod)
    st.plotly_chart(scat, use_container_width=True)
    counts = quad_df["quadrant"].value_counts()
    qcols = st.columns(4)
    for c, name in zip(qcols, ["Hero items", "High-volume drivers", "Niche items", "Underperformers"]):
        c.metric(name, int(counts.get(name, 0)))

    # ---- pareto
    st.subheader("Pareto concentration")
    pfig, n80, n = pareto_chart(prod)
    st.plotly_chart(pfig, use_container_width=True)
    st.write(
        f"**{n80} of {n} products ({n80 / n * 100:.0f}%)** produce 80% of filtered revenue."
    )

    # ---- table
    st.subheader("Product performance & efficiency")
    st.caption("Efficiency score = revenue per unit sold.")
    t1, t2 = st.columns([2, 1])
    q = t1.text_input("Search product name")
    tcat = t2.multiselect("Category", sorted(prod["product_category"].unique()), key="tbl_cat")

    tbl = quad_df.copy()
    if q:
        tbl = tbl[tbl["product_detail"].str.contains(q, case=False, na=False)]
    if tcat:
        tbl = tbl[tbl["product_category"].isin(tcat)]

    out = tbl[[
        "product_id", "product_detail", "product_category", "units", "revenue",
        "share_pct", "efficiency", "quadrant",
    ]].rename(columns={
        "product_id": "Product ID", "product_detail": "Product Name",
        "product_category": "Category", "units": "Volume", "revenue": "Revenue ($)",
        "share_pct": "Share (%)", "efficiency": "Efficiency Score", "quadrant": "Quadrant",
    })
    st.dataframe(
        out, use_container_width=True, hide_index=True,
        column_config={
            "Revenue ($)": st.column_config.NumberColumn(format="$%.2f"),
            "Share (%)": st.column_config.NumberColumn(format="%.2f"),
            "Efficiency Score": st.column_config.NumberColumn(format="$%.2f"),
        },
    )
    st.download_button(
        "Download CSV", out.to_csv(index=False).encode("utf-8"),
        file_name="product_performance.csv", mime="text/csv",
    )


if __name__ == "__main__":
    main()
