from pathlib import Path

from airflow.models import DagBag


def test_dag_imports_without_errors():
    dags_folder = Path(__file__).resolve().parents[2] / "dags"
    dag_bag = DagBag(dag_folder=str(dags_folder), include_examples=False)
    assert dag_bag.import_errors == {}


def test_earthquake_dag_has_expected_tasks():
    dags_folder = Path(__file__).resolve().parents[2] / "dags"
    dag_bag = DagBag(dag_folder=str(dags_folder), include_examples=False)
    dag = dag_bag.dags.get("earthquake_analytics_pipeline")
    assert dag is not None
    assert set(dag.task_ids) == {
        "extract_usgs_api",
        "load_raw_to_snowflake",
        "run_dbt_models",
        "run_dbt_tests",
        "verify_analytics_tables",
    }
