-- The report grain is team × ticket opened month, not resolution month.
CREATE VIEW IF NOT EXISTS monthly_team_metrics AS
SELECT
    d.year AS year, d.month AS month, t.team_name,
    COUNT(*) AS opened_tickets,
    SUM(CASE WHEN f.resolved_at IS NOT NULL THEN 1 ELSE 0 END) AS resolved_tickets,
    SUM(CASE WHEN f.resolved_at IS NULL THEN 1 ELSE 0 END) AS open_tickets,
    ROUND(AVG(f.resolution_seconds) / 3600.0, 2) AS avg_resolution_hours,
    SUM(CASE WHEN f.resolution_seconds > p.sla_hours * 3600 THEN 1 ELSE 0 END) AS resolved_sla_breaches,
    ROUND(100.0 * SUM(CASE WHEN f.resolution_seconds <= p.sla_hours * 3600 THEN 1 ELSE 0 END)
          / NULLIF(COUNT(f.resolution_seconds), 0), 2) AS resolved_sla_met_pct
FROM fact_ticket f
JOIN dim_team t ON t.team_key=f.team_key
JOIN dim_date d ON d.date_key=f.opened_date_key
JOIN dim_priority p ON p.priority_key=f.priority_key
GROUP BY d.year, d.month, t.team_name;

CREATE VIEW IF NOT EXISTS segment_priority_metrics AS
SELECT c.segment, p.priority_code,
       COUNT(*) AS total_tickets,
       COUNT(f.resolution_seconds) AS resolved,
       ROUND(AVG(f.resolution_seconds) / 3600.0, 2) AS avg_resolution_hours
FROM fact_ticket f
JOIN dim_customer c ON c.customer_key=f.customer_key
JOIN dim_priority p ON p.priority_key=f.priority_key
GROUP BY c.segment, p.priority_code;
