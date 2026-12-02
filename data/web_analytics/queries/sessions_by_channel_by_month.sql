-- Sessions per channel per month, 1 Dec 2025 to 30 Nov 2026.
-- Replace `your_project.cutsight` with the BigQuery dataset you loaded the CSVs into.
SELECT
  DATE_TRUNC(date, MONTH) AS month,
  channel,
  SUM(sessions) AS sessions
FROM `your_project.cutsight.daily_channel`
WHERE date BETWEEN '2025-12-01' AND '2026-11-30'
GROUP BY month, channel
ORDER BY month, channel;
