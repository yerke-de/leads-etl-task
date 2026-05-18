from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago
import sys

sys.path.insert(0, "/opt/airflow/src")

from leads_etl import fetch_leads, parse_leads, get_connection, create_tables, insert_leads, insert_contacts

import logging
log = logging.getLogger(__name__)


def run_etl(**context):
    log.info("Starting leads ETL...")

    raw = fetch_leads()
    log.info(f"Fetched {len(raw)} leads from API")

    leads, contacts = parse_leads(raw)

    conn = get_connection()
    create_tables(conn)
    insert_leads(conn, leads)
    insert_contacts(conn, contacts)
    conn.close()

    # пушим статистику в XCom — видно в Airflow UI
    context["ti"].xcom_push(key="leads_count", value=len(leads))
    context["ti"].xcom_push(key="contacts_count", value=len(contacts))
    log.info("ETL finished!")


default_args = {
    "owner": "yerke_kyz",
    "start_date": days_ago(1),
    "retries": 1,
}

dag = DAG(
    dag_id="leads_to_postgres",
    default_args=default_args,
    description="Load leads from webhook API to PostgreSQL",
    schedule="0 9 * * *",  # каждый день в 09:00
    catchup=False,
    tags=["leads", "api", "postgres"],
)

etl_task = PythonOperator(
    task_id="fetch_and_load_leads",
    python_callable=run_etl,
    dag=dag,
)