-- Daily sessions, trial button clicks and trial signups across all channels,
-- 1 Dec 2025 to 30 Nov 2026.
-- Replace `your_project.cutsight` with the BigQuery dataset you loaded the CSVs into.
SELECT
  date,
  SUM(sessions) AS sessions,
  SUM(trial_button_clicks) AS trial_button_clicks,
  SUM(trial_signups) AS trial_signups,
  ROUND(SUM(trial_signups) / NULLIF(SUM(trial_button_clicks), 0), 3) AS signups_per_button_click
FROM `your_project.cutsight.daily_channel`
WHERE date BETWEEN '2025-12-01' AND '2026-11-30'
GROUP BY date
ORDER BY date;
