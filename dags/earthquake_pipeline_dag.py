from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests
from airflow import DAG
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator
from airflow.providers.snowflake.hooks.snowflake import SnowflakeHook
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.python import PythonOperator


USGS_ENDPOINT = "https://earthquake.usgs.gov/fdsnws/event/1/query"
RAW_TABLE = "EARTHQUAKE_DB.RAW.USGS_EARTHQUAKES"


def extract_usgs_data() -> str:
    """Download one year of magnitude 4.5+ earthquakes from the USGS API."""
    end_date = date.today()
    start_date = end_date - timedelta(days=365)
    params = {
        "format": "geojson",
        "starttime": start_date.isoformat(),
        "endtime": end_date.isoformat(),
        "minmagnitude": 4.5,
        "eventtype": "earthquake",
        "orderby": "time-asc",
        "limit": 20000,
    }

    response = requests.get(USGS_ENDPOINT, params=params, timeout=90)
    response.raise_for_status()
    payload = response.json()

    records = []
    for feature in payload.get("features", []):
        properties = feature.get("properties", {})
        coordinates = feature.get("geometry", {}).get("coordinates", [None, None, None])
        event_time = properties.get("time")
        updated_time = properties.get("updated")
        records.append(
            {
                "event_id": feature.get("id"),
                "event_time": (
                    datetime.fromtimestamp(event_time / 1000, tz=timezone.utc).isoformat()
                    if event_time
                    else None
                ),
                "updated_at": (
                    datetime.fromtimestamp(updated_time / 1000, tz=timezone.utc).isoformat()
                    if updated_time
                    else None
                ),
                "longitude": coordinates[0],
                "latitude": coordinates[1],
                "depth_km": coordinates[2],
                "magnitude": properties.get("mag"),
                "magnitude_type": properties.get("magType"),
                "place": properties.get("place"),
                "tsunami": bool(properties.get("tsunami", 0)),
                "significance": properties.get("sig"),
                "felt_reports": properties.get("felt"),
                "alert_level": properties.get("alert"),
                "review_status": properties.get("status"),
                "detail_url": properties.get("url"),
                "source_network": properties.get("net"),
            }
        )

    output_path = Path(f"/tmp/usgs_earthquakes_{datetime.now():%Y%m%d_%H%M%S}.json")
    output_path.write_text(json.dumps(records), encoding="utf-8")
    print(f"Extracted {len(records):,} earthquakes to {output_path}")
    return str(output_path)


def load_raw_to_snowflake(**context) -> int:
    """Merge the extracted records into the Snowflake raw table."""
    input_path = context["ti"].xcom_pull(task_ids="extract_usgs_api")
    records = json.loads(Path(input_path).read_text(encoding="utf-8"))

    hook = SnowflakeHook(snowflake_conn_id="snowflake_default")
    connection = hook.get_conn()
    cursor = connection.cursor()

    try:
        cursor.execute("CREATE DATABASE IF NOT EXISTS EARTHQUAKE_DB")
        cursor.execute("CREATE SCHEMA IF NOT EXISTS EARTHQUAKE_DB.RAW")
        cursor.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {RAW_TABLE} (
                EVENT_ID VARCHAR PRIMARY KEY,
                EVENT_TIME TIMESTAMP_TZ,
                UPDATED_AT TIMESTAMP_TZ,
                LONGITUDE FLOAT,
                LATITUDE FLOAT,
                DEPTH_KM FLOAT,
                MAGNITUDE FLOAT,
                MAGNITUDE_TYPE VARCHAR,
                PLACE VARCHAR,
                TSUNAMI BOOLEAN,
                SIGNIFICANCE INTEGER,
                FELT_REPORTS INTEGER,
                ALERT_LEVEL VARCHAR,
                REVIEW_STATUS VARCHAR,
                DETAIL_URL VARCHAR,
                SOURCE_NETWORK VARCHAR,
                LOADED_AT TIMESTAMP_TZ DEFAULT CURRENT_TIMESTAMP()
            )
            """
        )
        cursor.execute(
            """
            CREATE OR REPLACE TEMPORARY TABLE USGS_EARTHQUAKES_STAGE
            LIKE EARTHQUAKE_DB.RAW.USGS_EARTHQUAKES
            """
        )

        rows = [
            (
                record["event_id"],
                record["event_time"],
                record["updated_at"],
                record["longitude"],
                record["latitude"],
                record["depth_km"],
                record["magnitude"],
                record["magnitude_type"],
                record["place"],
                record["tsunami"],
                record["significance"],
                record["felt_reports"],
                record["alert_level"],
                record["review_status"],
                record["detail_url"],
                record["source_network"],
            )
            for record in records
        ]
        cursor.executemany(
            """
            INSERT INTO USGS_EARTHQUAKES_STAGE (
                EVENT_ID, EVENT_TIME, UPDATED_AT, LONGITUDE, LATITUDE, DEPTH_KM,
                MAGNITUDE, MAGNITUDE_TYPE, PLACE, TSUNAMI, SIGNIFICANCE,
                FELT_REPORTS, ALERT_LEVEL, REVIEW_STATUS, DETAIL_URL, SOURCE_NETWORK
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            rows,
        )
        cursor.execute(
            f"""
            MERGE INTO {RAW_TABLE} AS target
            USING USGS_EARTHQUAKES_STAGE AS source
                ON target.EVENT_ID = source.EVENT_ID
            WHEN MATCHED THEN UPDATE SET
                EVENT_TIME = source.EVENT_TIME,
                UPDATED_AT = source.UPDATED_AT,
                LONGITUDE = source.LONGITUDE,
                LATITUDE = source.LATITUDE,
                DEPTH_KM = source.DEPTH_KM,
                MAGNITUDE = source.MAGNITUDE,
                MAGNITUDE_TYPE = source.MAGNITUDE_TYPE,
                PLACE = source.PLACE,
                TSUNAMI = source.TSUNAMI,
                SIGNIFICANCE = source.SIGNIFICANCE,
                FELT_REPORTS = source.FELT_REPORTS,
                ALERT_LEVEL = source.ALERT_LEVEL,
                REVIEW_STATUS = source.REVIEW_STATUS,
                DETAIL_URL = source.DETAIL_URL,
                SOURCE_NETWORK = source.SOURCE_NETWORK,
                LOADED_AT = CURRENT_TIMESTAMP()
            WHEN NOT MATCHED THEN INSERT (
                EVENT_ID, EVENT_TIME, UPDATED_AT, LONGITUDE, LATITUDE, DEPTH_KM,
                MAGNITUDE, MAGNITUDE_TYPE, PLACE, TSUNAMI, SIGNIFICANCE,
                FELT_REPORTS, ALERT_LEVEL, REVIEW_STATUS, DETAIL_URL,
                SOURCE_NETWORK, LOADED_AT
            ) VALUES (
                source.EVENT_ID, source.EVENT_TIME, source.UPDATED_AT,
                source.LONGITUDE, source.LATITUDE, source.DEPTH_KM,
                source.MAGNITUDE, source.MAGNITUDE_TYPE, source.PLACE,
                source.TSUNAMI, source.SIGNIFICANCE, source.FELT_REPORTS,
                source.ALERT_LEVEL, source.REVIEW_STATUS, source.DETAIL_URL,
                source.SOURCE_NETWORK, CURRENT_TIMESTAMP()
            )
            """
        )
        connection.commit()
        cursor.execute(f"SELECT COUNT(*) FROM {RAW_TABLE}")
        total_rows = cursor.fetchone()[0]
        print(f"Raw table now contains {total_rows:,} earthquakes")
        return total_rows
    finally:
        cursor.close()
        connection.close()


default_args = {
    "owner": "Yiping Gao",
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}


with DAG(
    dag_id="earthquake_analytics_pipeline",
    description="USGS API to Snowflake, dbt, and analytics verification",
    schedule="@daily",
    start_date=datetime(2026, 12, 1),
    catchup=False,
    default_args=default_args,
    tags=["earthquake", "usgs", "snowflake", "dbt"],
) as dag:
    extract = PythonOperator(
        task_id="extract_usgs_api",
        python_callable=extract_usgs_data,
    )

    load = PythonOperator(
        task_id="load_raw_to_snowflake",
        python_callable=load_raw_to_snowflake,
    )

    run_dbt = BashOperator(
        task_id="run_dbt_models",
        bash_command=(
            "cd ${AIRFLOW_HOME}/include/earthquake_dbt_project "
            "&& dbt run --profiles-dir ."
        ),
    )

    test_dbt = BashOperator(
        task_id="run_dbt_tests",
        bash_command=(
            "cd ${AIRFLOW_HOME}/include/earthquake_dbt_project "
            "&& dbt test --profiles-dir ."
        ),
    )

    verify = SQLExecuteQueryOperator(
        task_id="verify_analytics_tables",
        conn_id="snowflake_default",
        sql="""
            SELECT
                COUNT(*) AS total_earthquakes,
                MIN(event_date) AS earliest_date,
                MAX(event_date) AS latest_date,
                MAX(magnitude) AS largest_magnitude
            FROM EARTHQUAKE_DB.ANALYTICS.FCT_EARTHQUAKES;
        """,
        do_xcom_push=True,
    )

    extract >> load >> run_dbt >> test_dbt >> verify
