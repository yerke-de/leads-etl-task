import requests
import psycopg2
import os
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

API_URL = "https://run.mob-edu.ru/webhook/da-test-sample"


# ── 1. Получение данных из API 

def fetch_leads():
    """Забираем данные из API."""
    try:
        response = requests.get(API_URL, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        raise RuntimeError(f"Failed to fetch leads: {e}")
    return response.json()


# ── 2. Нормализация

def parse_leads(raw):
    """
    Две таблицы:
    - leads: основные поля лида
    - lead_contacts: телефоны и email лида
    """
    leads = []
    contacts = []

    for item in raw:
        lead_id = int(item["ID"])

        leads.append((
            lead_id,
            item.get("TITLE"),
            item.get("NAME"),
            item.get("LAST_NAME"),
            item.get("STATUS_ID"),
            item.get("SOURCE_ID"),
            item.get("UF_CLIENT_TYPE"),   
            item.get("UF_CONTACT_METHOD"),
        ))

        for phone in item.get("PHONE", []):
            contacts.append((
                lead_id,
                "PHONE",                  
                phone.get("VALUE_TYPE"),   
                phone.get("VALUE"),       
            ))

        for email in item.get("EMAIL", []):
            contacts.append((
                lead_id,
                "EMAIL",                  
                email.get("VALUE_TYPE"),  
                email.get("VALUE"),     
            ))

    return leads, contacts


# ── 3. Подключение к БД

def get_connection():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", 5432),
        dbname=os.getenv("POSTGRES_DB"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD"),
    )


# ── 4. Создание таблиц 

def create_tables(conn):
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS leads (
                lead_id         INTEGER PRIMARY KEY,
                title           TEXT,
                first_name      TEXT,
                last_name       TEXT,
                status_id       TEXT,
                source_id       TEXT,
                client_type     TEXT,
                contact_method  TEXT
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS lead_contacts (
                id              SERIAL PRIMARY KEY,
                lead_id         INTEGER REFERENCES leads(lead_id),
                contact_type    TEXT,
                value_type      TEXT,
                contact_value   TEXT
            )
        """)
    conn.commit()
    log.info("Tables ready")


# ── 5. Загрузка данных

def insert_leads(conn, leads):
    query = """
        INSERT INTO leads (lead_id, title, first_name, last_name,
                           status_id, source_id, client_type, contact_method)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (lead_id) DO NOTHING
    """
    with conn.cursor() as cur:
        cur.executemany(query, leads)
    conn.commit()
    log.info(f"Inserted {len(leads)} leads")


def insert_contacts(conn, contacts):
   
    lead_ids = list({c[0] for c in contacts})
    with conn.cursor() as cur:
        cur.execute(
            "DELETE FROM lead_contacts WHERE lead_id = ANY(%s)",
            (lead_ids,)
        )
        cur.executemany("""
            INSERT INTO lead_contacts (lead_id, contact_type, value_type, contact_value)
            VALUES (%s, %s, %s, %s)
        """, contacts)
    conn.commit()
    log.info(f"Inserted {len(contacts)} contacts")



def main():
    log.info("Starting ETL...")

    raw = fetch_leads()
    log.info(f"Fetched {len(raw)} leads from API")

    leads, contacts = parse_leads(raw)

    conn = get_connection()
    create_tables(conn)
    insert_leads(conn, leads)
    insert_contacts(conn, contacts)
    conn.close()

    log.info("ETL finished successfully!")


if __name__ == "__main__":
    main()