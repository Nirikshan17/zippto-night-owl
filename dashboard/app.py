
import streamlit as st
import pandas as pd
import plotly.express as px
import json
from pathlib import Path

# =====================================================
# 1. PAGE SETTINGS
# =====================================================

st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🌙",
    layout="wide"
)

ROOT = Path(__file__).resolve().parents[1]
LAUNCH_DATE = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

st.title("🌙 Zippto Night Owl")
st.subheader("Late-Night Order Profitability | CFO Dashboard")
st.caption(
    "Are late-night orders making or losing money? "
    "Business analysis for 00:00–04:00 IST."
)

# =====================================================
# 2. LOAD DATA
# =====================================================

@st.cache_data
def load_data():

    orders = pd.read_csv(
        ROOT / "data/processed/orders_cleaned.csv"
    )

    orders["created_at_ist"] = pd.to_datetime(
        orders["created_at_ist"],
        utc=True,
        errors="coerce"
    ).dt.tz_convert("Asia/Kolkata")

    orders["date"] = orders["created_at_ist"].dt.date
    orders["hour"] = orders["created_at_ist"].dt.hour

    orders["week"] = (
        orders["created_at_ist"]
        .dt.tz_localize(None)
        .dt.to_period("W")
        .astype(str)
    )

    assignment = pd.read_csv(
        ROOT / "data/raw/experiment_assignment.csv"
    )

    customers = pd.read_csv(
        ROOT / "data/raw/customers.csv"
    )

    rider_cost = pd.read_csv(
        ROOT / "data/raw/cost_rider_by_hour.csv"
    )

    stores = pd.read_csv(
        ROOT / "data/raw/stores.csv"
    )

    with open(ROOT / "data/raw/cost_sheet.json") as f:
        costs = json.load(f)

    return orders, assignment, customers, rider_cost, stores, costs


orders, assignment, customers, rider_cost, stores, costs = load_data()

# Attach experiment group exactly once.
orders = orders.merge(
    assignment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

GROSS_MARGIN = costs["gross_margin_on_goods"]
PACKAGING_COST = costs["packaging_cost_per_order"]
NIGHT_STORE_COST = costs["night_store_cost_per_store_per_night_inr"]

RIDER_COST_MAP = dict(
    zip(rider_cost["hour"], rider_cost["rider_cost_per_order"])
)

# =====================================================
# 3. PREPARE DELIVERED ORDERS
# =====================================================

delivered = orders[
    (orders["status"] == "DELIVERED") &
    (orders["created_at_ist"] >= LAUNCH_DATE)
].copy()

delivered["time_period"] = delivered["hour"].apply(
    lambda h: "Night" if 0 <= h <= 3 else "Day"
)

delivered["time_band"] = pd.cut(
    delivered["hour"],
    bins=[-1, 3, 7, 11, 15, 19, 23],
    labels=[
        "Night (00-03)",
        "Early Morning (04-07)",
        "Morning (08-11)",
        "Afternoon (12-15)",
        "Evening (16-19)",
        "Late Evening (20-23)"
    ]
)

delivered["net_revenue"] = (
    GROSS_MARGIN * (delivered["gmv"] - delivered["discount"])
    + delivered["delivery_fee"]
)

delivered["rider_cost"] = delivered["hour"].map(RIDER_COST_MAP)

delivered["variable_cost"] = (
    delivered["rider_cost"] + PACKAGING_COST
)

delivered["variable_contribution"] = (
    delivered["net_revenue"] - delivered["variable_cost"]
)

delivered["on_time"] = (
    delivered["delivered_minutes"] <= delivered["promised_minutes"]
)

# =====================================================
# 4. SIDEBAR FILTERS
# =====================================================

st.sidebar.title("Dashboard Filters")

cities = sorted(delivered["city"].dropna().unique())

selected_cities = st.sidebar.multiselect(
    "City",
    cities,
    default=cities
)

bands = [
    "Night (00-03)",
    "Early Morning (04-07)",
    "Morning (08-11)",
    "Afternoon (12-15)",
    "Evening (16-19)",
    "Late Evening (20-23)"
]

selected_bands = st.sidebar.multiselect(
    "Hour Band",
    bands,
    default=bands
)

weeks = sorted(delivered["week"].dropna().unique())

selected_weeks = st.sidebar.multiselect(
    "Week",
    weeks,
    default=weeks
)

selected_experiment = st.sidebar.selectbox(
    "Experiment Group",
    ["All", "control", "free_delivery"]
)

# =====================================================
# 5. FILTER ORDERS
# =====================================================

filtered = delivered[
    delivered["city"].isin(selected_cities) &
    delivered["time_band"].astype(str).isin(selected_bands) &
    delivered["week"].isin(selected_weeks)
].copy()

if selected_experiment != "All":
    filtered = filtered[
        filtered["experiment_group"] == selected_experiment
    ].copy()

if filtered.empty:
    st.warning("No orders found for the selected filters.")
    st.stop()

# =====================================================
# 6. LINK REFUNDS TO ORIGINAL DELIVERED ORDERS
# =====================================================

refunds = orders[
    orders["status"] == "REFUNDED"
].copy()

refunds["base_order_id"] = (
    refunds["order_id"]
    .astype(str)
    .str.replace(r"-R$", "", regex=True)
)

originals = filtered[
    ["order_id", "city", "date", "week", "time_period"]
].rename(
    columns={
        "order_id": "base_order_id",
        "city": "original_city",
        "date": "original_date",
        "week": "original_week",
        "time_period": "original_period"
    }
)

linked_refunds = refunds.merge(
    originals,
    on="base_order_id",
    how="inner",
    validate="many_to_one"
)

linked_refunds["refund_revenue"] = (
    GROSS_MARGIN *
    (linked_refunds["gmv"] - linked_refunds["discount"])
    + linked_refunds["delivery_fee"]
)

# =====================================================
# 7. CALENDAR AND FIXED NIGHT STORE COST
# =====================================================

analysis_end = pd.Timestamp("2026-11-23").date()

calendar = pd.DataFrame({
    "date": pd.date_range(
        start=LAUNCH_DATE.date(),
        end=analysis_end,
        freq="D"
    ).date
})

calendar["week"] = (
    pd.to_datetime(calendar["date"])
    .dt.to_period("W")
    .astype(str)
)

selected_dates = calendar[
    calendar["week"].isin(selected_weeks)
]["date"].tolist()

night_selected = "Night (00-03)" in selected_bands

night_stores = stores[
    (stores["night_enabled"] == True) &
    (stores["city"].isin(selected_cities))
].copy()

all_night_orders = delivered[
    delivered["city"].isin(selected_cities) &
    delivered["date"].isin(selected_dates) &
    (delivered["time_period"] == "Night")
].copy()

# Fixed cost is charged for every selected calendar night,
# including nights with zero orders.
fixed_cost = 0

if night_selected:
    fixed_cost = (
        57 *
        len(night_stores) *
        NIGHT_STORE_COST
    )

# Allocate shared fixed cost proportionally when one
# experiment group is selected.
if selected_experiment != "All" and fixed_cost > 0:

    group_orders = all_night_orders[
        all_night_orders["experiment_group"] == selected_experiment
    ]

    group_share = (
        len(group_orders) / len(all_night_orders)
        if len(all_night_orders) > 0 else 0
    )

    fixed_cost *= group_share

# =====================================================
# 8. MAIN KPI CALCULATIONS
# =====================================================

total_orders = len(filtered)

delivered_gmv = filtered["gmv"].sum()
refund_gmv = linked_refunds["gmv"].sum()

net_gmv = delivered_gmv + refund_gmv

aov = delivered_gmv / total_orders if total_orders else 0

net_revenue = (
    filtered["net_revenue"].sum()
    + linked_refunds["refund_revenue"].sum()
)

variable_cost = filtered["variable_cost"].sum()

contribution = net_revenue - variable_cost - fixed_cost

margin_per_order = (
    contribution / total_orders if total_orders else 0
)

customer_counts = filtered.groupby("customer_id")["order_id"].count()

repeat_rate = (
    (customer_counts >= 2).sum() / len(customer_counts) * 100
    if len(customer_counts) else 0
)

on_time_rate = filtered["on_time"].mean() * 100

# =====================================================
# 9. KPI CARDS
# =====================================================

st.markdown("## 📊 Key Performance Indicators")

c1, c2, c3 = st.columns(3)

c1.metric("Delivered Orders", f"{total_orders:,}")
c2.metric("Net GMV", f"₹{net_gmv:,.0f}")
c3.metric("Average Order Value", f"₹{aov:,.2f}")

c4, c5, c6 = st.columns(3)

c4.metric("Contribution Margin", f"₹{contribution:,.2f}")
c5.metric("Margin per Order", f"₹{margin_per_order:,.2f}")
c6.metric("Repeat Customer Rate", f"{repeat_rate:.2f}%")

c7, c8 = st.columns(2)

c7.metric("On-Time Delivery", f"{on_time_rate:.2f}%")
c8.metric("Night Store Fixed Cost", f"₹{fixed_cost:,.0f}")

st.caption(
    f"Calendar nights included: {len(selected_dates)} | "
    f"Night-enabled stores: {len(night_stores)}"
)

st.divider()

# =====================================================
# 10. DAY VS NIGHT PROFITABILITY
# =====================================================

st.markdown("## 🌙 Day vs Night Profitability")

period_summary = filtered.groupby("time_period").agg(
    orders=("order_id", "count"),
    revenue=("net_revenue", "sum"),
    variable_cost=("variable_cost", "sum")
).reset_index()

period_refunds = linked_refunds.groupby(
    "original_period"
)["refund_revenue"].sum()

period_summary["refund_revenue"] = (
    period_summary["time_period"]
    .map(period_refunds)
    .fillna(0)
)

period_summary["contribution"] = (
    period_summary["revenue"]
    + period_summary["refund_revenue"]
    - period_summary["variable_cost"]
)

if night_selected:
    period_summary.loc[
        period_summary["time_period"] == "Night",
        "contribution"
    ] -= fixed_cost

period_summary["margin_per_order"] = (
    period_summary["contribution"] / period_summary["orders"]
)

fig1 = px.bar(
    period_summary,
    x="time_period",
    y="margin_per_order",
    color="time_period",
    text_auto=".2f",
    title="Contribution Margin per Order"
)

st.plotly_chart(fig1, use_container_width=True)

# =====================================================
# 11. CITY PROFITABILITY
# =====================================================

st.markdown("## 🏙️ City Performance")

city_summary = filtered.groupby("city").agg(
    orders=("order_id", "count"),
    gmv=("gmv", "sum"),
    revenue=("net_revenue", "sum"),
    variable_cost=("variable_cost", "sum")
).reset_index()

city_refunds = linked_refunds.groupby(
    "original_city"
)["refund_revenue"].sum()

city_summary["refund_revenue"] = (
    city_summary["city"]
    .map(city_refunds)
    .fillna(0)
)

city_summary["contribution"] = (
    city_summary["revenue"]
    + city_summary["refund_revenue"]
    - city_summary["variable_cost"]
)

if night_selected:

    store_counts = night_stores.groupby("city").size().to_dict()

    for idx, row in city_summary.iterrows():

        city_fixed = (
            store_counts.get(row["city"], 0)
            * len(selected_dates)
            * NIGHT_STORE_COST
        )

        if selected_experiment != "All":

            city_orders = all_night_orders[
                all_night_orders["city"] == row["city"]
            ]

            city_group_orders = city_orders[
                city_orders["experiment_group"] == selected_experiment
            ]

            share = (
                len(city_group_orders) / len(city_orders)
                if len(city_orders) else 0
            )

            city_fixed *= share

        city_summary.loc[idx, "contribution"] -= city_fixed

city_summary["margin_per_order"] = (
    city_summary["contribution"] / city_summary["orders"]
)

fig2 = px.bar(
    city_summary.sort_values("margin_per_order"),
    x="city",
    y="margin_per_order",
    color="margin_per_order",
    text_auto=".2f",
    title="Contribution Margin per Order by City"
)

st.plotly_chart(fig2, use_container_width=True)

st.dataframe(
    city_summary.round(2),
    use_container_width=True,
    hide_index=True
)

# =====================================================
# 12. HOURLY ORDER TREND
# =====================================================

st.markdown("## ⏰ Hourly Order Trend")

hourly = filtered.groupby("hour").size().reset_index(name="orders")

fig3 = px.line(
    hourly,
    x="hour",
    y="orders",
    markers=True,
    title="Delivered Orders by Hour"
)

fig3.update_xaxes(tickmode="linear", dtick=1)

st.plotly_chart(fig3, use_container_width=True)

# =====================================================
# 13. EXPERIMENT COMPARISON
# =====================================================

st.markdown("## 🧪 Free Delivery Experiment")

if not night_selected:

    st.info("Select Night (00-03) to view the night experiment.")

else:

    experiment_users = assignment.merge(
        customers[["customer_id", "city"]],
        on="customer_id",
        how="left",
        validate="one_to_one"
    )

    experiment_users = experiment_users[
        experiment_users["city"].isin(selected_cities)
    ].copy()

    experiment_orders = delivered[
        (delivered["time_period"] == "Night") &
        (delivered["city"].isin(selected_cities)) &
        (delivered["week"].isin(selected_weeks))
    ].copy()

    order_counts = experiment_orders.groupby("customer_id").size()

    experiment_users["night_orders"] = (
        experiment_users["customer_id"]
        .map(order_counts)
        .fillna(0)
    )

    experiment_summary = experiment_users.groupby(
        "experiment_group"
    ).agg(
        assigned_users=("customer_id", "nunique"),
        users_with_night_orders=(
            "night_orders",
            lambda x: (x > 0).sum()
        ),
        total_night_orders=("night_orders", "sum")
    ).reset_index()

    experiment_summary["orders_per_assigned_user"] = (
        experiment_summary["total_night_orders"]
        / experiment_summary["assigned_users"]
    )

    experiment_summary["conversion_pct"] = (
        experiment_summary["users_with_night_orders"]
        / experiment_summary["assigned_users"] * 100
    )

    st.dataframe(
        experiment_summary.round(4),
        use_container_width=True,
        hide_index=True
    )

    fig4 = px.bar(
        experiment_summary,
        x="experiment_group",
        y="orders_per_assigned_user",
        color="experiment_group",
        text_auto=".4f",
        title="Night Orders per Assigned User"
    )

    st.plotly_chart(fig4, use_container_width=True)

# =====================================================
# 14. ORDER DETAIL
# =====================================================

st.markdown("## 🔎 Order-Level Drill Down")

display_columns = [
    "order_id",
    "customer_id",
    "city",
    "created_at_ist",
    "hour",
    "time_period",
    "gmv",
    "discount",
    "delivery_fee",
    "variable_contribution",
    "delivered_minutes",
    "promised_minutes"
]

st.dataframe(
    filtered[display_columns].sort_values(
        "created_at_ist",
        ascending=False
    ),
    use_container_width=True,
    hide_index=True
)

# =====================================================
# 15. DOWNLOAD
# =====================================================

st.download_button(
    "⬇️ Download Filtered Orders CSV",
    data=filtered.to_csv(index=False).encode("utf-8"),
    file_name="zippto_filtered_orders.csv",
    mime="text/csv"
)

st.divider()

st.caption(
    "Zippto Night Owl | CFO Analytics Dashboard | 2026"
)