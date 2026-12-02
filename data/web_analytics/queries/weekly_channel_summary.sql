-- Weekly sessions, engagement and signups per channel, 1 Dec 2025 to 30 Nov 2026.
-- Replace `your_project.cutsight` with the BigQuery dataset you loaded the CSVs into.
SELECT
  DATE_TRUNC(date, WEEK(MONDAY)) AS week_start,
  channel,
  SUM(sessions) AS sessions,
  ROUND(SUM(engaged_sessions) / NULLIF(SUM(sessions), 0), 3) AS engagement_rate,
  SUM(trial_signups) AS trial_signups,
  SUM(demo_requests) AS demo_requests
FROM `your_project.cutsight.daily_channel`
WHERE date BETWEEN '2025-12-01' AND '2026-11-30'
GROUP BY week_start, channel
ORDER BY week_start, channel;
