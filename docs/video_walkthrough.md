# Video walkthrough

This outline is meant for a short recording of about two and a half minutes. It is a guide rather than a script that has to be read word for word.

## 0:00 to 0:25 | Project goal

This project is a global earthquake analytics pipeline. It collects magnitude 4.5 and larger earthquakes from the USGS Earthquake Catalog for the most recent year. I chose this data because it contains time, location, magnitude, depth, and other event details that work well for both transformation and visual analysis.

## 0:25 to 1:00 | Pipeline

The Airflow DAG controls the workflow. The first task calls the USGS API with Python. The second task merges the records into a raw Snowflake table using the USGS event ID, so a later run can update an event without creating a duplicate. Airflow then runs the dbt models, runs the data tests, and verifies the final analytics table. Show the successful DAG run and the five green tasks here.

## 1:00 to 1:35 | Snowflake and dbt

The raw table keeps the fields close to the source. The staging model cleans timestamps and text values. The fact model adds magnitude, depth, and hemisphere categories. A second mart summarizes earthquake activity by day. The tests check required fields, unique event IDs, unique daily dates, and accepted category values.

## 1:35 to 2:25 | Dashboard

The Streamlit app reads the dbt tables from Snowflake. Start with the KPI cards, then show the global map, daily activity chart, magnitude and depth chart, and the table of the largest events. Change one or two filters, such as the magnitude range or the tsunami checkbox, so the viewer can see that the KPIs and charts update together.

## 2:25 to 2:45 | Closing

The finished project connects an external API, Snowflake, dbt, Airflow, and Streamlit in one repeatable workflow. It also keeps the raw and analytics layers separate, uses tests, and stores the Snowflake key only as a local ignored file.
