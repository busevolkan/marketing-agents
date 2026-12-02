-- Each landing page's share of sessions per month, 1 Dec 2025 to 30 Nov 2026.
-- Replace `your_project.cutsight` with the BigQuery dataset you loaded the CSVs into.
SELECT
  month,
  landing_page,
  sessions,
  ROUND(sessions / SUM(sessions) OVER (PARTITION BY month), 3) AS share_of_sessions
FROM (
  SELECT DATE_TRUNC(date, MONTH) AS month, landing_page, SUM(sessions) AS sessions
  FROM `your_project.cutsight.daily_landing_page`
  WHERE date BETWEEN '2025-12-01' AND '2026-11-30'
  GROUP BY month, landing_page
)
ORDER BY month, landing_page;
