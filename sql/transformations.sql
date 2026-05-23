-- India Air Quality Intelligence Dashboard
-- Load data/aqi_cleaned.csv into SQLite as table: aqi_data

-- Query 1: State-wise average pollution ranking
SELECT state,
       ROUND(AVG(pollutant_avg), 2) AS avg_pollution,
       RANK() OVER (ORDER BY AVG(pollutant_avg) DESC) AS pollution_rank
FROM aqi_data
WHERE pollutant_avg IS NOT NULL
GROUP BY state
ORDER BY avg_pollution DESC;

-- Query 2: Most dangerous pollutant per state
WITH pollutant_state_avg AS (
    SELECT state,
           pollutant_id,
           ROUND(AVG(pollutant_avg), 2) AS avg_level,
           RANK() OVER (
               PARTITION BY state
               ORDER BY AVG(pollutant_avg) DESC
           ) AS danger_rank
    FROM aqi_data
    WHERE pollutant_avg IS NOT NULL
    GROUP BY state, pollutant_id
)
SELECT state, pollutant_id, avg_level
FROM pollutant_state_avg
WHERE danger_rank = 1
ORDER BY avg_level DESC;

-- Query 3: Cities breaching safe limits
SELECT city,
       state,
       pollutant_id,
       ROUND(AVG(pollutant_avg), 2) AS avg_level,
       CASE
           WHEN pollutant_id = 'PM2.5' AND AVG(pollutant_avg) > 30  THEN 'BREACH'
           WHEN pollutant_id = 'PM10'  AND AVG(pollutant_avg) > 60  THEN 'BREACH'
           WHEN pollutant_id = 'NO2'   AND AVG(pollutant_avg) > 40  THEN 'BREACH'
           WHEN pollutant_id = 'SO2'   AND AVG(pollutant_avg) > 50  THEN 'BREACH'
           WHEN pollutant_id = 'CO'    AND AVG(pollutant_avg) > 10  THEN 'BREACH'
           WHEN pollutant_id = 'NH3'   AND AVG(pollutant_avg) > 400 THEN 'BREACH'
           WHEN pollutant_id = 'OZONE' AND AVG(pollutant_avg) > 100 THEN 'BREACH'
           ELSE 'SAFE'
       END AS status
FROM aqi_data
WHERE pollutant_avg IS NOT NULL
GROUP BY city, state, pollutant_id
ORDER BY avg_level DESC;

-- Query 4: Pollutant spread or volatility per city
SELECT city,
       state,
       pollutant_id,
       ROUND(AVG(pollutant_max - pollutant_min), 2) AS avg_spread,
       RANK() OVER (
           PARTITION BY pollutant_id
           ORDER BY AVG(pollutant_max - pollutant_min) DESC
       ) AS volatility_rank
FROM aqi_data
WHERE pollutant_min IS NOT NULL
  AND pollutant_max IS NOT NULL
GROUP BY city, state, pollutant_id
ORDER BY pollutant_id, volatility_rank;

-- Query 5: Top 10 most polluted cities overall
WITH city_avg AS (
    SELECT city,
           state,
           ROUND(AVG(pollutant_avg), 2) AS overall_avg,
           COUNT(DISTINCT pollutant_id) AS pollutants_tracked
    FROM aqi_data
    WHERE pollutant_avg IS NOT NULL
    GROUP BY city, state
)
SELECT *,
       RANK() OVER (ORDER BY overall_avg DESC) AS rank
FROM city_avg
ORDER BY overall_avg DESC
LIMIT 10;
