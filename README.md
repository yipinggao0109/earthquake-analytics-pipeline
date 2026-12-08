# Global Earthquake Analytics Pipeline

This project builds an end-to-end analytics pipeline for recent global earthquakes. It extracts magnitude 4.5 and larger events from the USGS Earthquake Catalog API, merges the raw events into Snowflake, transforms them with dbt, and presents the results in an interactive Streamlit dashboard. Airflow runs and monitors the full workflow.

## Architecture

```mermaid
flowchart LR
    A[USGS Earthquake API] --> B[Airflow Python extraction]
    B --> C[(Snowflake RAW)]
    C --> D[dbt staging view]
    D --> E[dbt fact table]
    E --> F[dbt daily summary]
    E --> G[Streamlit dashboard]
    F --> G
    H[Airflow] -. schedules and tests .-> B
```

## Why this project

Earthquake data works well for an end-to-end data project because it combines time, location, and measurable event characteristics. The dashboard makes it possible to explore where earthquakes occurred, how activity changed over time, and how magnitude relates to depth.

The project uses a rolling one-year snapshot. The Airflow DAG can run daily and uses the USGS event ID to update existing events or add newly reported events without creating duplicates.

## Tools

- USGS Earthquake Catalog API for extraction
- Apache Airflow for orchestration
- Snowflake for raw and analytics storage
- dbt for transformations, tests, and model documentation
- Streamlit, Altair, and PyDeck for the dashboard

## Project structure

```text
earthquake_pipeline/
├── dags/
│   └── earthquake_pipeline_dag.py
├── include/
│   ├── rsa_key.p8                    # Local only and ignored by Git
│   └── earthquake_dbt_project/
│       ├── models/staging/
│       ├── models/marts/
│       ├── dbt_project.yml
│       └── profiles.yml
├── streamlit_app/
│   └── app.py
├── tests/dags/
│   └── test_earthquake_dag.py
├── airflow_settings.yaml
├── Dockerfile
├── requirements.txt
└── requirements-streamlit.txt
```

## Airflow workflow

The DAG contains five tasks:

1. `extract_usgs_api` requests one year of magnitude 4.5+ events and saves a temporary JSON file.
2. `load_raw_to_snowflake` creates the raw table when needed and merges records by `event_id`.
3. `run_dbt_models` builds the analytics models.
4. `run_dbt_tests` runs source and model data quality tests.
5. `verify_analytics_tables` confirms the final row count, date range, and largest magnitude.

## dbt models

| Model | Materialization | Purpose |
| --- | --- | --- |
| `stg_earthquakes` | View | Cleans timestamps, text fields, nulls, and source types |
| `fct_earthquakes` | Table | Adds magnitude, depth, and hemisphere categories |
| `agg_daily_seismic_activity` | Table | Summarizes daily counts, magnitude, depth, and tsunami flags |

Tests cover unique event IDs, required fields, unique dates in the daily model, and accepted values for analysis categories.

## Dashboard

The Streamlit dashboard includes:

- KPI cards for event count, largest magnitude, average depth, and tsunami flags
- An interactive global map with magnitude-based marker sizes
- A daily earthquake activity chart
- A magnitude and depth scatter plot
- Filters for date, magnitude, depth category, and tsunami flags
- A table linking to the largest events on the USGS website

## Local setup

### 1. Snowflake key

Place the local Snowflake private key at `include/rsa_key.p8`. The file is ignored by Git and must never be committed.

The matching public key must be registered for the Snowflake user used in `airflow_settings.yaml` and `include/earthquake_dbt_project/profiles.yml`.

### 2. Start Airflow

From the project root:

```bash
astro dev start
```

Open the Airflow URL printed by the Astro CLI, enable `earthquake_analytics_pipeline`, and trigger it. A successful run shows all five tasks in green.

### 3. Run the Streamlit dashboard

Create a local environment and install the dashboard requirements:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-streamlit.txt
streamlit run streamlit_app/app.py
```

The app uses `include/rsa_key.p8` by default. The Snowflake settings can also be overridden with `SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_USER`, `SNOWFLAKE_ROLE`, `SNOWFLAKE_WAREHOUSE`, and `SNOWFLAKE_PRIVATE_KEY_PATH`.

## Data source and limitations

The source is the official [USGS Earthquake Catalog API](https://earthquake.usgs.gov/fdsnws/event/1/). Event details can change after initial publication, which is why the pipeline updates matching records during each run. The USGS significance score and tsunami flag are displayed as source attributes. The dashboard does not predict earthquake risk and should not be used for emergency decisions.

## Project documentation

- [Data dictionary](docs/data_dictionary.md)
- [Video walkthrough outline](docs/video_walkthrough.md)
- [Final submission checklist](docs/submission_checklist.md)

## Author

Yiping Gao
