-- Monthly engagement rate and trial button click rate per landing page and device,
-- 1 Dec 2025 to 30 Nov 2026.
-- Replace `your_project.cutsight` with the BigQuery dataset you loaded the CSVs into.
SELECT
  DATE_TRUNC(date, MONTH) AS month,
  landing_page,
  device,
  SUM(sessions) AS sessions,
  ROUND(SUM(engaged_sessions) / NULLIF(SUM(sessions), 0), 3) AS engagement_rate,
  ROUND(SUM(trial_button_clicks) / NULLIF(SUM(sessions), 0), 4) AS trial_button_click_rate
FROM `your_project.cutsight.daily_landing_page`
WHERE date BETWEEN '2025-12-01' AND '2026-11-30'
GROUP BY month, landing_page, device
ORDER BY month, landing_page, device;
