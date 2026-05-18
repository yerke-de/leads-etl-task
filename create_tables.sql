
CREATE TABLE IF NOT EXISTS leads (
    lead_id         INTEGER PRIMARY KEY,
    title           TEXT,
    first_name      TEXT,
    last_name       TEXT,
    status_id       TEXT,
    source_id       TEXT,
    client_type     TEXT,
    contact_method  TEXT
);


CREATE TABLE IF NOT EXISTS lead_contacts (
    id              SERIAL PRIMARY KEY,   
    lead_id         INTEGER REFERENCES leads(lead_id),
    contact_type    TEXT,                 
    value_type      TEXT,                
    contact_value   TEXT                 
);