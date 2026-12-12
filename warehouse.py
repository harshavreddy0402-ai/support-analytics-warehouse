"""Build a reproducible dimensional warehouse for support ticket analytics."""
import argparse
import csv
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SLA = {"CRITICAL": 2, "HIGH": 8, "MEDIUM": 24, "LOW": 72}


def read_csv(path, columns):
    with open(path, newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        if set(reader.fieldnames or []) != set(columns):
            raise ValueError(f"Unexpected columns in {path}")
        return list(reader)


def required(row, field):
    value = row.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing required field: {field}")
    return value.strip()


def utc_timestamp(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Time zone required")
    return parsed.astimezone(timezone.utc)


def date_key(conn, dt):
    day = dt.date()
    key = int(day.strftime("%Y%m%d"))
    conn.execute("INSERT OR IGNORE INTO dim_date VALUES (?,?,?,?,?)",
                 (key, day.isoformat(), day.year, day.month, day.strftime("%A")))
    return key


def build_warehouse(database, customers=ROOT/"customers.csv", teams=ROOT/"teams.csv", tickets=ROOT/"tickets.csv"):
    cust_rows = read_csv(customers, ("customer_id", "segment"))
    team_rows = read_csv(teams, ("team_id", "team_name"))
    ticket_rows = read_csv(tickets, ("ticket_id", "customer_id", "team_id", "priority", "opened_at", "resolved_at"))
    conn = sqlite3.connect(database)
    try:
        conn.executescript((ROOT/"schema.sql").read_text())
        conn.executescript((ROOT/"reporting.sql").read_text())
        with conn:
            # Full snapshot refresh. The transaction preserves the existing warehouse on failure.
            for table in ("fact_ticket", "dim_customer", "dim_team", "dim_date", "dim_priority"):
                conn.execute(f"DELETE FROM {table}")
            conn.executemany("INSERT INTO dim_customer(customer_id,segment) VALUES(?,?)",
                             [(required(r,"customer_id"), required(r,"segment")) for r in sorted(cust_rows,key=lambda r:r["customer_id"])])
            conn.executemany("INSERT INTO dim_team(team_id,team_name) VALUES(?,?)",
                             [(required(r,"team_id"), required(r,"team_name")) for r in sorted(team_rows,key=lambda r:r["team_id"])])
            conn.executemany("INSERT INTO dim_priority(priority_code,sla_hours) VALUES(?,?)", sorted(SLA.items()))
            customer_map = dict(conn.execute("SELECT customer_id,customer_key FROM dim_customer"))
            team_map = dict(conn.execute("SELECT team_id,team_key FROM dim_team"))
            priority_map = dict(conn.execute("SELECT priority_code,priority_key FROM dim_priority"))
            for ticket in ticket_rows:
                ticket_id = required(ticket,"ticket_id")
                try:
                    customer_key = customer_map[required(ticket,"customer_id")]
                    team_key = team_map[required(ticket,"team_id")]
                    priority_key = priority_map[required(ticket,"priority").upper()]
                except KeyError as exc:
                    raise ValueError(f"Unknown dimension member for {ticket_id}: {exc}") from None
                opened = utc_timestamp(required(ticket,"opened_at"))
                resolved_value = ticket.get("resolved_at") or ""
                resolved = utc_timestamp(resolved_value.strip()) if resolved_value.strip() else None
                seconds = int((resolved-opened).total_seconds()) if resolved is not None else None
                if seconds is not None and seconds < 0:
                    raise ValueError(f"Resolution precedes opening for {ticket_id}")
                conn.execute("""
                    INSERT INTO fact_ticket VALUES(?,?,?,?,?,?,?,?,?)
                """, (ticket_id,customer_key,team_key,priority_key,date_key(conn,opened),
                      date_key(conn,resolved) if resolved is not None else None,
                      opened.isoformat(),resolved.isoformat() if resolved is not None else None,seconds))
            count = conn.execute("SELECT COUNT(*) FROM fact_ticket").fetchone()[0]
            if count != len(ticket_rows):
                raise RuntimeError("Fact/source row count mismatch")
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute("SELECT * FROM monthly_team_metrics ORDER BY year,month,team_name")]
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="support_warehouse.db")
    parser.add_argument("--output", default="monthly_team_metrics.csv")
    args = parser.parse_args()
    rows = build_warehouse(args.db)
    if rows:
        with open(args.output,"w",newline="",encoding="utf-8") as handle:
            writer=csv.DictWriter(handle,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    print(*rows, sep="\n")
