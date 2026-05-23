from pathlib import Path
import sqlite3

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "aqi_cleaned.csv"
DB_PATH = ROOT / "aqi_database.db"
VISUALS_DIR = ROOT / "visuals"
SQL_RESULTS_DIR = ROOT / "data" / "sql_results"

SQL_QUERIES = {
    "01_state_pollution_ranking": """
        SELECT state,
               ROUND(AVG(pollutant_avg), 2) AS avg_pollution,
               RANK() OVER (ORDER BY AVG(pollutant_avg) DESC) AS pollution_rank
        FROM aqi_data
        WHERE pollutant_avg IS NOT NULL
        GROUP BY state
        ORDER BY avg_pollution DESC;
    """,
    "02_most_dangerous_pollutant_per_state": """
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
    """,
    "03_cities_breaching_safe_limits": """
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
    """,
    "04_pollutant_volatility_per_city": """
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
    """,
    "05_top_10_polluted_cities": """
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
    """,
}


def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH)
    for column in ["pollutant_min", "pollutant_max", "pollutant_avg", "latitude", "longitude"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    return df


def refresh_database(df: pd.DataFrame) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        df.to_sql("aqi_data", conn, if_exists="replace", index=False)


def save_sql_results() -> None:
    SQL_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        for name, query in SQL_QUERIES.items():
            result = pd.read_sql_query(query, conn)
            result.to_csv(SQL_RESULTS_DIR / f"{name}.csv", index=False)


def save_top_states(df: pd.DataFrame) -> None:
    data = (
        df.dropna(subset=["pollutant_avg"])
        .groupby("state", as_index=False)
        .agg(avg_pollution=("pollutant_avg", "mean"))
        .sort_values("avg_pollution", ascending=False)
        .head(10)
    )
    plt.figure(figsize=(10, 6))
    sns.barplot(data=data, x="avg_pollution", y="state", color="#2f6f9f")
    plt.title("Top 10 Polluted States")
    plt.xlabel("Average Pollution Level")
    plt.ylabel("State")
    plt.tight_layout()
    plt.savefig(VISUALS_DIR / "top_10_polluted_states.png", dpi=160)
    plt.close()


def save_pollutant_distribution(df: pd.DataFrame) -> None:
    data = (
        df.dropna(subset=["pollutant_avg"])
        .groupby(["state", "pollutant_id"], as_index=False)
        .agg(avg_level=("pollutant_avg", "mean"))
    )
    plt.figure(figsize=(12, 6))
    sns.barplot(data=data, x="state", y="avg_level", hue="pollutant_id")
    plt.title("Pollutant Distribution by State")
    plt.xlabel("State")
    plt.ylabel("Average Level")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(VISUALS_DIR / "pollutant_distribution.png", dpi=160)
    plt.close()


def save_safe_vs_breach(df: pd.DataFrame) -> None:
    data = (
        df.groupby(["city", "breach_status"], as_index=False)
        .size()
        .sort_values("size", ascending=False)
    )
    palette = {"BREACH": "#c0392b", "SAFE": "#2e7d32", "UNKNOWN": "#7f8c8d"}
    plt.figure(figsize=(12, 6))
    sns.barplot(data=data, x="city", y="size", hue="breach_status", palette=palette)
    plt.title("Safe vs Breach Records by City")
    plt.xlabel("City")
    plt.ylabel("Record Count")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(VISUALS_DIR / "safe_vs_breach_cities.png", dpi=160)
    plt.close()


def save_pollution_heatmap(df: pd.DataFrame) -> None:
    pivot = df.pivot_table(
        values="pollutant_avg",
        index="city",
        columns="pollutant_id",
        aggfunc="mean",
    )
    plt.figure(figsize=(10, 7))
    sns.heatmap(pivot, cmap="YlOrRd", annot=True, fmt=".1f", linewidths=0.5)
    plt.title("Pollution Spread Heatmap")
    plt.xlabel("Pollutant")
    plt.ylabel("City")
    plt.tight_layout()
    plt.savefig(VISUALS_DIR / "pollution_spread_heatmap.png", dpi=160)
    plt.close()


def save_geographic_scatter(df: pd.DataFrame) -> None:
    data = df.dropna(subset=["latitude", "longitude", "pollutant_avg"])
    plt.figure(figsize=(9, 8))
    sns.scatterplot(
        data=data,
        x="longitude",
        y="latitude",
        size="pollutant_avg",
        hue="breach_status",
        sizes=(40, 450),
        alpha=0.7,
    )
    plt.title("Geographic AQI Scatter")
    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.tight_layout()
    plt.savefig(VISUALS_DIR / "geographic_scatter.png", dpi=160)
    plt.close()


def main() -> None:
    df = load_data()
    refresh_database(df)
    save_sql_results()
    save_top_states(df)
    save_pollutant_distribution(df)
    save_safe_vs_breach(df)
    save_pollution_heatmap(df)
    save_geographic_scatter(df)
    print("Saved 5 SQL result CSVs, 5 chart images, and refreshed aqi_database.db")


if __name__ == "__main__":
    main()
