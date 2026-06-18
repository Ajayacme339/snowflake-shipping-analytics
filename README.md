# Snowflake Shipping Analytics

End-to-end data pipeline: CSV ingestion into Snowflake, data quality checks, transformations, and a Streamlit dashboard for order and shipping analytics.

## Project Structure

```
shipping_dashboard/
├── app.py              # Streamlit dashboard application
├── data/
│   ├── order_history.csv    # Raw order data (25 orders, ski equipment)
│   └── shipping_logs.csv    # Shipping tracking data with delivery status
```

## Snowflake Objects

| Object | Name |
|--------|------|
| Database | `SHIPPING_ANALYTICS_DB` |
| Schema | `SHIPPING_ANALYTICS_DB.ANALYTICS` |
| Table | `ORDER_HISTORY` — Cleaned order data ($ stripped, normalized columns) |
| Table | `SHIPPING_LOGS` — Carrier and delivery status tracking |
| View | `PRODUCT_ORDER_STATUS_PIVOT` — Product order counts pivoted by delivery status |

## Data Quality Checks Performed

- Zero null values across all columns in both files
- No duplicate order IDs
- Full referential integrity (all shipping records match an order)
- Price columns cleaned: `$` prefix removed, cast to numeric

## Dashboard Features

- KPI metrics: Total Orders, Delivered %, In Transit %, Processing %
- Interactive filters by Product and Delivery Status
- Stacked bar chart: Order count by product and status
- Donut chart: Overall delivery status distribution
- Pivot table with color gradient highlighting
- Carrier performance breakdown
- Expandable raw data view

## Running Locally

```bash
# Using local CSV data (default)
streamlit run shipping_dashboard/app.py

# Using live Snowflake data (requires auth)
USE_SNOWFLAKE=true streamlit run shipping_dashboard/app.py
```

## Requirements

- Python 3.11+
- streamlit
- pandas
- altair
- snowflake-connector-python (for live Snowflake mode)

## SQL Setup (Snowflake)

```sql
CREATE DATABASE IF NOT EXISTS SHIPPING_ANALYTICS_DB;
CREATE SCHEMA IF NOT EXISTS SHIPPING_ANALYTICS_DB.ANALYTICS;

-- Tables are created and loaded via COPY INTO with transformations
-- See the pipeline execution for full DDL
```

## Built With

- [Snowflake](https://www.snowflake.com/) — Cloud data platform
- [Streamlit](https://streamlit.io/) — Dashboard framework
- [Cortex Code](https://docs.snowflake.com/en/user-guide/cortex-code/cortex-code) — AI-powered IDE
