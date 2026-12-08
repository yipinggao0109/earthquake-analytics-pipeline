# Earthquake dbt project

This dbt project transforms raw USGS earthquake records in Snowflake into an event-level fact table and a daily activity summary used by the Streamlit dashboard.

Models:

- `stg_earthquakes`: cleans source fields and standardizes timestamps.
- `fct_earthquakes`: adds magnitude, depth, and hemisphere categories.
- `agg_daily_seismic_activity`: aggregates daily activity for trend analysis.
