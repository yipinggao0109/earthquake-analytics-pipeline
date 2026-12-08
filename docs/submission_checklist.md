# Final submission checklist

## Already complete locally

- USGS API extraction for one year of magnitude 4.5+ earthquakes
- Raw Snowflake load with event-level merge logic
- Three dbt models, including two analytics tables
- dbt source and model tests
- Airflow orchestration with five successful tasks
- Interactive Streamlit dashboard with four filters, a map, two charts, KPI cards, and an event table
- README, data dictionary, code comments, and organized folders
- Private key excluded from Git and Docker build context

## Before submitting

- Record a 2 to 3 minute walkthrough. Keep it under 3 minutes.
- Create the GitHub repository only when ready.
- Confirm that `include/rsa_key.p8`, `.env`, and `.venv` are not present in the repository.
- Push the project files and verify that the README displays correctly.
- Give repository access to `adashofdata` and `Hibb-bb`.
- Submit the GitHub repository link and the video recording in Canvas.

## Useful local pages

- Airflow: `http://earthquake-pipeline.localhost:6563`
- Streamlit: `http://localhost:8501`

The Airflow and Streamlit processes need to be running for these local pages to open.
