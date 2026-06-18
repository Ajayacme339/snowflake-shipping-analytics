import streamlit as st
import pandas as pd
import os

st.set_page_config(
    page_title="Shipping Analytics Dashboard",
    page_icon="📦",
    layout="wide"
)

st.title("Shipping Analytics Dashboard")
st.markdown("Order history and delivery status analysis")

CSV_DIR = os.path.join(os.path.dirname(__file__), "data")


@st.cache_data(ttl=60)
def load_data():
    use_snowflake = os.getenv("USE_SNOWFLAKE", "false").lower() == "true"

    if use_snowflake:
        import snowflake.connector
        connection_name = os.getenv("SNOWFLAKE_DEFAULT_CONNECTION_NAME") or "hdcegab-bq94399"
        conn = snowflake.connector.connect(
            connection_name=connection_name,
            database="SHIPPING_ANALYTICS_DB",
            schema="ANALYTICS"
        )
        cur = conn.cursor()
        cur.execute("SELECT * FROM ORDER_HISTORY")
        orders = pd.DataFrame(cur.fetchall(), columns=[col[0] for col in cur.description])
        cur.execute("SELECT * FROM SHIPPING_LOGS")
        shipping = pd.DataFrame(cur.fetchall(), columns=[col[0] for col in cur.description])
        cur.execute("SELECT * FROM PRODUCT_ORDER_STATUS_PIVOT ORDER BY PRODUCT_NAME")
        pivot = pd.DataFrame(cur.fetchall(), columns=[col[0] for col in cur.description])
        cur.close()
        conn.close()
        source = "Snowflake (SHIPPING_ANALYTICS_DB.ANALYTICS)"
    else:
        orders = pd.read_csv(os.path.join(CSV_DIR, "order_history.csv"))
        orders.columns = ["ORDER_ID", "CUSTOMER_ID", "PRODUCT_ID", "PRODUCT_NAME",
                          "QUANTITY_ORDERED", "PRICE", "TOTAL_PRICE", "ORDER_DATE"]
        orders["PRICE"] = orders["PRICE"].astype(str).str.replace("$", "", regex=False).astype(float)
        orders["TOTAL_PRICE"] = orders["TOTAL_PRICE"].astype(str).str.replace("$", "", regex=False).astype(float)

        shipping = pd.read_csv(os.path.join(CSV_DIR, "shipping_logs.csv"))
        shipping.columns = ["ORDER_ID", "SHIPPING_DATE", "CARRIER",
                            "TRACKING_NUMBER", "LATITUDE", "LONGITUDE", "STATUS"]
        pivot = None
        source = "Local CSV (set USE_SNOWFLAKE=true for live data)"

    combined = orders.merge(shipping[["ORDER_ID", "SHIPPING_DATE", "CARRIER", "STATUS"]],
                            on="ORDER_ID", how="inner")

    if pivot is None:
        pivot = combined.pivot_table(
            index="PRODUCT_NAME", columns="STATUS",
            values="ORDER_ID", aggfunc="count", fill_value=0
        ).reset_index()
        pivot.columns.name = None
        col_rename = {"Delivered": "DELIVERED", "In Transit": "IN_TRANSIT", "Processing": "PROCESSING"}
        pivot = pivot.rename(columns=col_rename)
        for col in ["DELIVERED", "IN_TRANSIT", "PROCESSING"]:
            if col not in pivot.columns:
                pivot[col] = 0

    return orders, shipping, pivot, combined, source


orders, shipping, pivot, combined, data_source = load_data()

st.caption(f"Data source: **{data_source}**")

# --- KPI Row ---
total_orders = len(combined)
delivered = len(combined[combined["STATUS"] == "Delivered"])
in_transit = len(combined[combined["STATUS"] == "In Transit"])
processing = len(combined[combined["STATUS"] == "Processing"])

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Orders", total_orders)
col2.metric("Delivered", f"{delivered} ({delivered*100//total_orders}%)")
col3.metric("In Transit", f"{in_transit} ({in_transit*100//total_orders}%)")
col4.metric("Processing", f"{processing} ({processing*100//total_orders}%)")

st.divider()

# --- Filters ---
col_filter1, col_filter2 = st.columns(2)
with col_filter1:
    selected_products = st.multiselect(
        "Filter by Product",
        options=sorted(combined["PRODUCT_NAME"].unique()),
        default=sorted(combined["PRODUCT_NAME"].unique())
    )
with col_filter2:
    selected_status = st.multiselect(
        "Filter by Status",
        options=["Delivered", "In Transit", "Processing"],
        default=["Delivered", "In Transit", "Processing"]
    )

filtered = combined[
    (combined["PRODUCT_NAME"].isin(selected_products)) &
    (combined["STATUS"].isin(selected_status))
]

st.divider()

# --- Charts ---
import altair as alt

left_col, right_col = st.columns(2)

with left_col:
    st.subheader("Order Count by Product & Status")
    chart_data = (
        filtered.groupby(["PRODUCT_NAME", "STATUS"])
        .size()
        .reset_index(name="ORDER_COUNT")
    )
    if not chart_data.empty:
        chart = alt.Chart(chart_data).mark_bar().encode(
            x=alt.X("PRODUCT_NAME:N", title="Product", sort="-y"),
            y=alt.Y("ORDER_COUNT:Q", title="Order Count"),
            color=alt.Color("STATUS:N", scale=alt.Scale(
                domain=["Delivered", "In Transit", "Processing"],
                range=["#2ecc71", "#f39c12", "#9b59b6"]
            )),
            tooltip=["PRODUCT_NAME", "STATUS", "ORDER_COUNT"]
        ).properties(height=400)
        st.altair_chart(chart, use_container_width=True)

with right_col:
    st.subheader("Delivery Status Distribution")
    status_counts = filtered["STATUS"].value_counts().reset_index()
    status_counts.columns = ["STATUS", "COUNT"]
    pie_chart = alt.Chart(status_counts).mark_arc(innerRadius=50).encode(
        theta=alt.Theta("COUNT:Q"),
        color=alt.Color("STATUS:N", scale=alt.Scale(
            domain=["Delivered", "In Transit", "Processing"],
            range=["#2ecc71", "#f39c12", "#9b59b6"]
        )),
        tooltip=["STATUS", "COUNT"]
    ).properties(height=400)
    st.altair_chart(pie_chart, use_container_width=True)

st.divider()

# --- Pivot Table ---
st.subheader("Product Order Status Pivot Table")
filtered_pivot = pivot[pivot["PRODUCT_NAME"].isin(selected_products)]
st.dataframe(
    filtered_pivot.style.background_gradient(
        subset=["DELIVERED", "IN_TRANSIT", "PROCESSING"],
        cmap="YlGnBu"
    ),
    use_container_width=True,
    hide_index=True
)

st.divider()

# --- Carrier Performance ---
st.subheader("Carrier Performance")
carrier_data = (
    filtered.groupby(["CARRIER", "STATUS"])
    .size()
    .reset_index(name="COUNT")
)
if not carrier_data.empty:
    carrier_chart = alt.Chart(carrier_data).mark_bar().encode(
        x=alt.X("CARRIER:N", title="Carrier"),
        y=alt.Y("COUNT:Q", title="Orders"),
        color=alt.Color("STATUS:N", scale=alt.Scale(
            domain=["Delivered", "In Transit", "Processing"],
            range=["#2ecc71", "#f39c12", "#9b59b6"]
        )),
        tooltip=["CARRIER", "STATUS", "COUNT"]
    ).properties(height=300)
    st.altair_chart(carrier_chart, use_container_width=True)

# --- Raw Data ---
with st.expander("View Raw Order Data"):
    st.dataframe(filtered, use_container_width=True, hide_index=True)
