from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "aqi_cleaned.csv"
DATA_CACHE_TTL_SECONDS = 60 * 60

SAFE_LIMITS = {
    "PM2.5": 30,
    "PM10": 60,
    "NO2": 40,
    "SO2": 50,
    "CO": 10,
    "NH3": 400,
    "OZONE": 100,
}

THEMES = {
    "Executive Light": {
        "plotly_template": "plotly_white",
        "background": "#f5f7f2",
        "surface": "#ffffff",
        "surface_alt": "#e9f5ef",
        "sidebar": "#eef5f0",
        "text": "#10231c",
        "muted": "#5f6f68",
        "border": "#cfddd5",
        "accent": "#0f766e",
        "accent_2": "#166534",
        "accent_soft": "#d9f1e6",
        "warning_soft": "#fff6d8",
        "danger_soft": "#ffe4e6",
        "breach": "#dc2626",
        "safe": "#15803d",
        "unknown": "#64748b",
        "shadow": "rgba(16, 35, 28, 0.10)",
        "colors": ["#0f766e", "#16a34a", "#84cc16", "#f59e0b", "#ef4444", "#7c3aed", "#64748b"],
    },
    "Command Dark": {
        "plotly_template": "plotly_dark",
        "background": "#070b12",
        "surface": "#101826",
        "surface_alt": "#172337",
        "sidebar": "#0c1320",
        "text": "#f8fafc",
        "muted": "#b8c4d6",
        "border": "#2c3d55",
        "accent": "#2dd4bf",
        "accent_2": "#a3e635",
        "accent_soft": "#123c3a",
        "warning_soft": "#352914",
        "danger_soft": "#3b1620",
        "breach": "#ff6b6b",
        "safe": "#4ade80",
        "unknown": "#cbd5e1",
        "shadow": "rgba(0, 0, 0, 0.40)",
        "colors": ["#2dd4bf", "#4ade80", "#a3e635", "#facc15", "#fb7185", "#c084fc", "#cbd5e1"],
    },
}


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace(" ", "_", regex=False)
        .str.replace("-", "_", regex=False)
    )
    df = df.rename(
        columns={
            "pollutant_minimum": "pollutant_min",
            "pollutant_maximum": "pollutant_max",
            "pollutant_average": "pollutant_avg",
            "min_value": "pollutant_min",
            "max_value": "pollutant_max",
            "avg_value": "pollutant_avg",
            "lat": "latitude",
            "long": "longitude",
            "lng": "longitude",
        }
    )
    return df


def clean_aqi_data(df: pd.DataFrame) -> pd.DataFrame:
    df = normalize_columns(df)
    df = df.replace(["NA", "N/A", "na", ""], pd.NA)
    for column in ["pollutant_min", "pollutant_max", "pollutant_avg", "latitude", "longitude"]:
        if column in df.columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")
    for column in ["country", "state", "city", "station", "pollutant_id"]:
        if column in df.columns:
            df[column] = df[column].astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
    if "last_update" in df.columns:
        df["last_update"] = pd.to_datetime(df["last_update"], errors="coerce", dayfirst=True)
    if "breach_status" not in df.columns:
        df["breach_status"] = df.apply(classify_breach, axis=1)
    return df


def apply_theme(theme_name: str) -> dict[str, str]:
    theme = THEMES[theme_name]
    st.markdown(
        f"""
        <style>
        .stApp {{
            background:
                radial-gradient(circle at top left, {theme["accent_soft"]} 0, transparent 28%),
                radial-gradient(circle at top right, {theme["surface_alt"]} 0, transparent 24%),
                {theme["background"]};
            color: {theme["text"]};
        }}
        [data-testid="stSidebar"] {{
            background: {theme["sidebar"]};
            border-right: 1px solid {theme["border"]};
        }}
        [data-testid="stSidebar"] * {{
            color: {theme["text"]};
        }}
        [data-baseweb="select"] > div,
        [data-baseweb="input"] > div,
        [data-baseweb="base-input"],
        textarea {{
            background-color: {theme["surface"]};
            border-color: {theme["border"]};
            color: {theme["text"]};
        }}
        [data-baseweb="tag"] {{
            background-color: {theme["accent"]};
        }}
        [data-baseweb="tag"] span {{
            color: #ffffff;
        }}
        .hero-panel {{
            background:
                linear-gradient(135deg, {theme["surface"]} 0%, {theme["surface_alt"]} 58%, {theme["accent_soft"]} 100%);
            border: 1px solid {theme["border"]};
            border-radius: 18px;
            padding: 28px 30px;
            margin-bottom: 20px;
            box-shadow: 0 18px 45px {theme["shadow"]};
        }}
        .hero-kicker {{
            color: {theme["accent"]};
            font-size: 0.78rem;
            font-weight: 850;
            letter-spacing: 0.10em;
            text-transform: uppercase;
            margin-bottom: 8px;
        }}
        .hero-title {{
            color: {theme["text"]};
            font-size: 2.35rem;
            font-weight: 900;
            line-height: 1.08;
            margin-bottom: 10px;
        }}
        .hero-copy {{
            color: {theme["muted"]};
            max-width: 980px;
            line-height: 1.65;
            font-size: 1.03rem;
        }}
        .status-strip {{
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 12px;
            margin: 14px 0 2px 0;
        }}
        .status-pill {{
            background: {theme["surface"]};
            border: 1px solid {theme["border"]};
            border-radius: 999px;
            padding: 9px 13px;
            color: {theme["text"]};
            font-size: 0.88rem;
            box-shadow: 0 8px 20px {theme["shadow"]};
        }}
        [data-testid="stMetric"] {{
            background: {theme["surface"]};
            border: 1px solid {theme["border"]};
            border-radius: 15px;
            padding: 18px 20px;
            box-shadow: 0 12px 30px {theme["shadow"]};
        }}
        [data-testid="stMetricLabel"] p {{
            color: {theme["muted"]};
            font-weight: 800;
        }}
        [data-testid="stMetricValue"] {{
            color: {theme["accent"]};
            font-weight: 900;
        }}
        .section-card {{
            background: {theme["surface"]};
            border: 1px solid {theme["border"]};
            border-radius: 16px;
            padding: 18px 20px;
            margin: 12px 0 18px 0;
            box-shadow: 0 12px 30px {theme["shadow"]};
        }}
        .section-card h3 {{
            color: {theme["text"]};
            margin-top: 0;
        }}
        .section-card p, .section-card li {{
            color: {theme["muted"]};
            line-height: 1.6;
        }}
        .insight-grid {{
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 14px;
            margin: 12px 0 22px 0;
        }}
        .insight-card {{
            background: {theme["surface"]};
            border: 1px solid {theme["border"]};
            border-top: 4px solid {theme["accent"]};
            border-radius: 16px;
            padding: 16px 17px;
            box-shadow: 0 12px 28px {theme["shadow"]};
        }}
        .insight-label {{
            color: {theme["muted"]};
            font-size: 0.76rem;
            font-weight: 850;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            margin-bottom: 8px;
        }}
        .insight-value {{
            color: {theme["accent"]};
            font-size: 1.25rem;
            font-weight: 900;
            line-height: 1.2;
            margin-bottom: 8px;
        }}
        .insight-note {{
            color: {theme["text"]};
            font-size: 0.91rem;
            line-height: 1.45;
        }}
        .risk-panel {{
            background: linear-gradient(135deg, {theme["danger_soft"]}, {theme["surface"]});
            border: 1px solid {theme["border"]};
            border-radius: 16px;
            padding: 18px 20px;
            margin-top: 12px;
            box-shadow: 0 12px 30px {theme["shadow"]};
        }}
        .tips-panel {{
            background: linear-gradient(135deg, {theme["warning_soft"]}, {theme["surface"]});
            border: 1px solid {theme["border"]};
            border-radius: 16px;
            padding: 18px 20px;
            margin-top: 12px;
            box-shadow: 0 12px 30px {theme["shadow"]};
        }}
        .tips-panel h3, .risk-panel h3 {{
            margin-top: 0;
            color: {theme["text"]};
        }}
        .tips-panel li, .risk-panel li {{
            margin-bottom: 8px;
            color: {theme["text"]};
        }}
        div[data-testid="stMarkdownContainer"] p,
        div[data-testid="stMarkdownContainer"] li {{
            color: {theme["text"]};
        }}
        h1, h2, h3 {{
            color: {theme["text"]};
        }}
        hr {{
            border-color: {theme["border"]};
        }}
        @media (max-width: 1000px) {{
            .insight-grid, .status-strip {{
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }}
        }}
        @media (max-width: 650px) {{
            .insight-grid, .status-strip {{
                grid-template-columns: 1fr;
            }}
            .hero-title {{
                font-size: 1.85rem;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
    return theme


@st.cache_data(ttl=DATA_CACHE_TTL_SECONDS, show_spinner="Loading AQI data...")
def load_data() -> tuple[pd.DataFrame, dict[str, str]]:
    return clean_aqi_data(pd.read_csv(DATA_PATH)), {
        "source": "Downloaded CSV",
        "status": "Ready",
        "detail": "Official AQI dataset downloaded from data.gov.in.",
    }


def classify_breach(row: pd.Series) -> str:
    avg = row.get("pollutant_avg")
    pollutant = row.get("pollutant_id")
    if pd.isna(avg) or pollutant not in SAFE_LIMITS:
        return "UNKNOWN"
    return "BREACH" if avg > SAFE_LIMITS[pollutant] else "SAFE"


def select_theme() -> dict[str, str]:
    st.sidebar.header("Display")
    selected_theme = st.sidebar.selectbox(
        "Dashboard Theme",
        ["Executive Light", "Command Dark"],
        key="sidebar_theme",
    )
    st.sidebar.caption(f"Current theme: {selected_theme}")
    return apply_theme(selected_theme)


def filter_data(df: pd.DataFrame) -> pd.DataFrame:
    st.sidebar.header("Filters")
    states = ["All"] + sorted(df["state"].dropna().unique().tolist())
    selected_state = st.sidebar.selectbox("State", states)

    city_source = df if selected_state == "All" else df[df["state"] == selected_state]
    cities = ["All"] + sorted(city_source["city"].dropna().unique().tolist())
    selected_city = st.sidebar.selectbox("City", cities)

    pollutants = sorted(df["pollutant_id"].dropna().unique().tolist())
    selected_pollutants = st.sidebar.multiselect(
        "Pollutants",
        pollutants,
        default=pollutants,
    )

    selected_status = st.sidebar.radio(
        "Risk Status",
        ["All", "BREACH", "SAFE", "UNKNOWN"],
        horizontal=True,
    )

    min_avg, max_avg = float(df["pollutant_avg"].min(skipna=True)), float(df["pollutant_avg"].max(skipna=True))
    selected_range = st.sidebar.slider(
        "Average pollutant range",
        min_value=0.0,
        max_value=max_avg,
        value=(0.0, max_avg),
    )

    filtered = df.copy()
    if selected_state != "All":
        filtered = filtered[filtered["state"] == selected_state]
    if selected_city != "All":
        filtered = filtered[filtered["city"] == selected_city]
    if selected_pollutants:
        filtered = filtered[filtered["pollutant_id"].isin(selected_pollutants)]
    if selected_status != "All":
        filtered = filtered[filtered["breach_status"] == selected_status]
    filtered = filtered[
        filtered["pollutant_avg"].isna()
        | filtered["pollutant_avg"].between(selected_range[0], selected_range[1])
    ]

    st.sidebar.divider()
    st.sidebar.download_button(
        "Download Filtered CSV",
        filtered.to_csv(index=False).encode("utf-8"),
        file_name="filtered_aqi_records.csv",
        mime="text/csv",
    )
    return filtered


def chart_layout(fig, theme: dict[str, str]):
    fig.update_layout(
        paper_bgcolor=theme["background"],
        plot_bgcolor=theme["background"],
        font={"color": theme["text"]},
        title_font={"color": theme["text"], "size": 20},
        legend_title_font={"color": theme["muted"]},
        margin={"l": 20, "r": 20, "t": 60, "b": 30},
    )
    return fig


def show_hero(df: pd.DataFrame, source_info: dict[str, str]) -> None:
    latest = df["last_update"].dropna().max()
    latest_text = latest.strftime("%d %b %Y, %I:%M %p") if pd.notna(latest) else "Not available"
    st.markdown(
        f"""
        <div class="hero-panel">
            <div class="hero-kicker">Student-Built AQI Intelligence Hub</div>
            <div class="hero-title">India Air Quality Intelligence Dashboard</div>
            <div class="hero-copy">
                A portfolio-ready analytics product that converts raw station-level AQI readings into
                executive KPIs, breach detection, pollutant rankings, geographic hotspots, data-quality checks,
                and practical intervention guidance.
            </div>
            <div class="status-strip">
                <div class="status-pill"><strong>Data source:</strong> www.data.gov.in</div>
                <div class="status-pill"><strong>Load mode:</strong> {source_info["source"]}</div>
                <div class="status-pill"><strong>Latest update:</strong> {latest_text}</div>
                <div class="status-pill"><strong>Dataset status:</strong> {source_info["detail"]}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def show_context_cards() -> None:
    st.markdown(
        """
        <div class="section-card">
            <h3>Introduction</h3>
            <p>
                Air quality data is operationally valuable only when it is cleaned, aggregated, and turned
                into decisions. This dashboard helps a stakeholder move from raw AQI records to clear answers:
                where pollution is concentrated, which pollutants are driving risk, and which cities require
                closer monitoring.
            </p>
        </div>
        <div class="section-card">
            <h3>Business Problem</h3>
            <p>
                Environmental teams and city administrators need a fast, explainable way to prioritize action.
                Raw pollutant-level rows make it hard to compare cities, detect safe-limit breaches, and separate
                real hotspots from noisy readings. This dashboard solves that by combining Python cleaning,
                SQL-style aggregation, interactive filtering, and risk-oriented visual storytelling.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def show_kpis(df: pd.DataFrame) -> None:
    valid = df.dropna(subset=["pollutant_avg"])
    total_records = len(df)
    states_covered = df["state"].nunique()
    cities_monitored = df["city"].nunique()
    breach_count = int((df["breach_status"] == "BREACH").sum())
    breach_rate = (breach_count / total_records * 100) if total_records else 0

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Total Records", f"{total_records:,}")
    col2.metric("States", states_covered)
    col3.metric("Cities", cities_monitored)
    col4.metric("Breach Count", f"{breach_count:,}")
    col5.metric("Breach Rate", f"{breach_rate:.1f}%")

    if not valid.empty:
        col6, col7, col8 = st.columns(3)
        col6.metric("Avg Pollution", f"{valid['pollutant_avg'].mean():.1f}")
        col7.metric("Max Reading", f"{valid['pollutant_avg'].max():.1f}")
        col8.metric("Pollutants Tracked", df["pollutant_id"].nunique())


def show_insight_cards(df: pd.DataFrame) -> None:
    valid = df.dropna(subset=["pollutant_avg"])
    if valid.empty:
        st.info("No numeric pollution data is available for the current filters.")
        return

    top_state = valid.groupby("state")["pollutant_avg"].mean().sort_values(ascending=False)
    top_city = valid.groupby("city")["pollutant_avg"].mean().sort_values(ascending=False)
    top_pollutant = valid.groupby("pollutant_id")["pollutant_avg"].mean().sort_values(ascending=False)
    breach_count = int((df["breach_status"] == "BREACH").sum())
    breach_share = (breach_count / len(df) * 100) if len(df) else 0

    st.markdown(
        f"""
        <div class="insight-grid">
            <div class="insight-card">
                <div class="insight-label">Highest-risk state</div>
                <div class="insight-value">{top_state.index[0]}</div>
                <div class="insight-note">Average pollutant level: {top_state.iloc[0]:.1f}</div>
            </div>
            <div class="insight-card">
                <div class="insight-label">Most polluted city</div>
                <div class="insight-value">{top_city.index[0]}</div>
                <div class="insight-note">Average pollutant level: {top_city.iloc[0]:.1f}</div>
            </div>
            <div class="insight-card">
                <div class="insight-label">Dominant pollutant</div>
                <div class="insight-value">{top_pollutant.index[0]}</div>
                <div class="insight-note">Highest average pollutant in the current view.</div>
            </div>
            <div class="insight-card">
                <div class="insight-label">Breach intensity</div>
                <div class="insight-value">{breach_share:.1f}%</div>
                <div class="insight-note">{breach_count:,} selected records breach safe limits.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def show_top_cities(df: pd.DataFrame, theme: dict[str, str]) -> None:
    city_avg = (
        df.dropna(subset=["pollutant_avg"])
        .groupby(["city", "state"], as_index=False)
        .agg(overall_avg=("pollutant_avg", "mean"), records=("pollutant_avg", "size"))
        .sort_values("overall_avg", ascending=False)
        .head(12)
    )
    if city_avg.empty:
        st.info("No city data available for the current filters.")
        return

    fig = px.bar(
        city_avg,
        x="overall_avg",
        y="city",
        color="state",
        orientation="h",
        title="Top Polluted Cities by Average Pollutant Level",
        labels={"overall_avg": "Average pollutant level", "city": "City"},
        hover_data=["records"],
        template=theme["plotly_template"],
        color_discrete_sequence=theme["colors"],
    )
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(chart_layout(fig, theme), use_container_width=True)


def show_pollutant_breakdown(df: pd.DataFrame, theme: dict[str, str]) -> None:
    pollutant_breakdown = (
        df.dropna(subset=["pollutant_avg"])
        .groupby(["pollutant_id", "breach_status"], as_index=False)
        .agg(avg_level=("pollutant_avg", "mean"), records=("pollutant_avg", "size"))
    )
    if pollutant_breakdown.empty:
        st.info("No pollutant breakdown available for the current filters.")
        return

    fig = px.bar(
        pollutant_breakdown,
        x="pollutant_id",
        y="avg_level",
        color="breach_status",
        barmode="group",
        title="Pollutant Breakdown by Risk Status",
        labels={"avg_level": "Average level", "pollutant_id": "Pollutant"},
        hover_data=["records"],
        template=theme["plotly_template"],
        color_discrete_map={
            "BREACH": theme["breach"],
            "SAFE": theme["safe"],
            "UNKNOWN": theme["unknown"],
        },
    )
    st.plotly_chart(chart_layout(fig, theme), use_container_width=True)


def show_geo_scatter(df: pd.DataFrame, theme: dict[str, str]) -> None:
    geo = df.dropna(subset=["latitude", "longitude", "pollutant_avg"]).copy()
    if geo.empty:
        st.info("No geographic data available for the current filters.")
        return

    fig = px.scatter(
        geo,
        x="longitude",
        y="latitude",
        size="pollutant_avg",
        color="breach_status",
        hover_name="city",
        hover_data=["state", "station", "pollutant_id", "pollutant_avg"],
        title="Geographic Pollution Hotspots",
        labels={"longitude": "Longitude", "latitude": "Latitude"},
        color_discrete_map={
            "BREACH": theme["breach"],
            "SAFE": theme["safe"],
            "UNKNOWN": theme["unknown"],
        },
        template=theme["plotly_template"],
    )
    fig.update_traces(marker={"sizemin": 5, "opacity": 0.68, "line": {"width": 0.4, "color": theme["border"]}})
    st.plotly_chart(chart_layout(fig, theme), use_container_width=True)


def show_state_pollutant_heatmap(df: pd.DataFrame, theme: dict[str, str]) -> None:
    heatmap_data = (
        df.dropna(subset=["pollutant_avg"])
        .groupby(["state", "pollutant_id"], as_index=False)
        .agg(avg_level=("pollutant_avg", "mean"))
    )
    if heatmap_data.empty:
        st.info("No heatmap data available for the current filters.")
        return

    fig = px.density_heatmap(
        heatmap_data,
        x="pollutant_id",
        y="state",
        z="avg_level",
        histfunc="avg",
        title="State vs Pollutant Intensity Heatmap",
        labels={"avg_level": "Average level", "pollutant_id": "Pollutant"},
        color_continuous_scale="Tealgrn" if theme["plotly_template"] == "plotly_white" else "Viridis",
        template=theme["plotly_template"],
    )
    st.plotly_chart(chart_layout(fig, theme), use_container_width=True)


def show_station_table(df: pd.DataFrame) -> None:
    valid = df.dropna(subset=["pollutant_avg"])
    if valid.empty:
        st.info("No station records available for the current filters.")
        return

    station_summary = (
        valid.groupby(["state", "city", "station"], as_index=False)
        .agg(
            avg_pollution=("pollutant_avg", "mean"),
            max_pollution=("pollutant_avg", "max"),
            breach_records=("breach_status", lambda x: int((x == "BREACH").sum())),
            pollutants_tracked=("pollutant_id", "nunique"),
        )
        .sort_values(["breach_records", "avg_pollution"], ascending=False)
        .head(25)
    )
    station_summary["avg_pollution"] = station_summary["avg_pollution"].round(2)
    station_summary["max_pollution"] = station_summary["max_pollution"].round(2)
    st.dataframe(station_summary, use_container_width=True, hide_index=True)
    st.download_button(
        "Download Station Risk Table",
        station_summary.to_csv(index=False).encode("utf-8"),
        file_name="station_risk_summary.csv",
        mime="text/csv",
    )


def show_data_quality(df: pd.DataFrame) -> None:
    missing_values = int(df["pollutant_avg"].isna().sum())
    duplicate_rows = int(df.duplicated().sum())
    latest = df["last_update"].dropna().max()
    earliest = df["last_update"].dropna().min()

    quality = pd.DataFrame(
        [
            {"Check": "Total records", "Value": f"{len(df):,}", "Status": "Tracked"},
            {"Check": "Missing pollutant_avg", "Value": f"{missing_values:,}", "Status": "Review"},
            {"Check": "Duplicate rows", "Value": f"{duplicate_rows:,}", "Status": "Clean" if duplicate_rows == 0 else "Review"},
            {"Check": "Unique states", "Value": f"{df['state'].nunique():,}", "Status": "Tracked"},
            {"Check": "Unique cities", "Value": f"{df['city'].nunique():,}", "Status": "Tracked"},
            {"Check": "Unique stations", "Value": f"{df['station'].nunique():,}", "Status": "Tracked"},
            {"Check": "Date range", "Value": f"{earliest} to {latest}", "Status": "Snapshot"},
        ]
    )
    st.dataframe(quality, use_container_width=True, hide_index=True)

    st.markdown(
        """
        <div class="section-card">
            <h3>Methodology Notes</h3>
            <ul>
                <li>Each row represents one pollutant reading for a station and city.</li>
                <li>String values such as NA are converted to missing numeric values.</li>
                <li>Safe-limit breach status is calculated using pollutant-specific thresholds.</li>
                <li>City and state rankings use average pollutant levels, so low-record cities should be interpreted as snapshot signals.</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )


def show_actions(df: pd.DataFrame) -> None:
    valid = df.dropna(subset=["pollutant_avg"])
    if valid.empty:
        st.info("No action plan can be generated for the current filters.")
        return

    top_city = valid.groupby("city")["pollutant_avg"].mean().sort_values(ascending=False).index[0]
    top_pollutant = valid.groupby("pollutant_id")["pollutant_avg"].mean().sort_values(ascending=False).index[0]
    breach_count = int((df["breach_status"] == "BREACH").sum())

    st.markdown(
        f"""
        <div class="risk-panel">
            <h3>Decision Summary</h3>
            <ul>
                <li><strong>Priority city:</strong> {top_city}</li>
                <li><strong>Priority pollutant:</strong> {top_pollutant}</li>
                <li><strong>Breach records in current view:</strong> {breach_count:,}</li>
                <li><strong>Recommended operating mode:</strong> investigate high-breach stations first, then compare pollutant drivers by city.</li>
            </ul>
        </div>
        <div class="tips-panel">
            <h3>Practical steps to reduce AQI risk</h3>
            <ul>
                <li>Introduce traffic control near hotspots: no-idling zones, public transport incentives, and truck timing restrictions.</li>
                <li>Control PM2.5 and PM10 by reducing construction dust, covering transport material, and increasing road-cleaning cycles.</li>
                <li>Use rapid-response workflows for waste burning complaints during high particulate periods.</li>
                <li>Increase public alerts during breach periods: masks, reduced outdoor exercise, school advisories, and indoor filtration.</li>
                <li>Target industrial inspections around stations with repeated SO2, NO2, or CO breaches.</li>
                <li>Publish weekly city-level summaries so teams can track whether interventions are working.</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    st.set_page_config(page_title="India AQI Intelligence Dashboard", layout="wide")
    df, source_info = load_data()
    theme = select_theme()
    filtered = filter_data(df)

    show_hero(df, source_info)
    show_context_cards()
    show_kpis(filtered)
    show_insight_cards(filtered)

    st.divider()
    overview_tab, geo_tab, pollutant_tab, station_tab, quality_tab, action_tab = st.tabs(
        [
            "Executive Overview",
            "Geographic Hotspots",
            "Pollutant Deep Dive",
            "Station Risk",
            "Data Quality",
            "Action Plan",
        ]
    )

    with overview_tab:
        left, right = st.columns([1.15, 0.85])
        with left:
            show_top_cities(filtered, theme)
        with right:
            show_pollutant_breakdown(filtered, theme)

    with geo_tab:
        show_geo_scatter(filtered, theme)

    with pollutant_tab:
        show_state_pollutant_heatmap(filtered, theme)

    with station_tab:
        show_station_table(filtered)

    with quality_tab:
        show_data_quality(filtered)

    with action_tab:
        show_actions(filtered)


if __name__ == "__main__":
    main()
