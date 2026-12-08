# Final submission checklist

## Completed project requirements

- USGS API extraction for one year of magnitude 4.5+ earthquakes
- Raw Snowflake load with event-level merge logic
- Three dbt models, including two analytics tables
- dbt source and model tests
- Airflow orchestration with five successful tasks
- Interactive Streamlit dashboard with four filters, a map, two charts, KPI cards, and an event table
- README, data dictionary, code comments, and organized folders
- Private key excluded from Git and Docker build context
- Public GitHub repository with the complete project source
- Final walkthrough video under three minutes

## Final verification

- `include/rsa_key.p8`, `.env`, and `.venv` are not present in the repository.
- The README and Mermaid architecture diagram display in GitHub.
- The public repository is accessible to the instructor and TA.
- The final video is 2 minutes and 58.6 seconds long.

## Canvas submission

- Submit the GitHub repository link.
- Upload the final video recording.

## Useful local pages

- Airflow: `http://earthquake-pipeline.localhost:6563`
- Streamlit: `http://localhost:8501`

The Airflow and Streamlit processes need to be running for these local pages to open.
