PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS dim_customer (
  customer_key INTEGER PRIMARY KEY,
  customer_id TEXT NOT NULL UNIQUE,
  segment TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dim_team (
  team_key INTEGER PRIMARY KEY,
  team_id TEXT NOT NULL UNIQUE,
  team_name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dim_date (
  date_key INTEGER PRIMARY KEY,
  calendar_date TEXT NOT NULL UNIQUE,
  year INTEGER NOT NULL,
  month INTEGER NOT NULL,
  weekday TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dim_priority (
  priority_key INTEGER PRIMARY KEY,
  priority_code TEXT NOT NULL UNIQUE,
  sla_hours INTEGER NOT NULL CHECK(sla_hours > 0)
);
CREATE TABLE IF NOT EXISTS fact_ticket (
  ticket_id TEXT PRIMARY KEY,
  customer_key INTEGER NOT NULL REFERENCES dim_customer,
  team_key INTEGER NOT NULL REFERENCES dim_team,
  priority_key INTEGER NOT NULL REFERENCES dim_priority,
  opened_date_key INTEGER NOT NULL REFERENCES dim_date,
  resolved_date_key INTEGER REFERENCES dim_date,
  opened_at TEXT NOT NULL,
  resolved_at TEXT,
  resolution_seconds INTEGER,
  CHECK ((resolved_at IS NULL AND resolved_date_key IS NULL AND resolution_seconds IS NULL)
      OR (resolved_at IS NOT NULL AND resolved_date_key IS NOT NULL AND resolution_seconds >= 0))
);
CREATE INDEX IF NOT EXISTS idx_fact_team_open_date ON fact_ticket(team_key, opened_date_key);
CREATE INDEX IF NOT EXISTS idx_fact_customer ON fact_ticket(customer_key);
