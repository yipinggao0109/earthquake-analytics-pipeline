from __future__ import annotations

import os
from pathlib import Path

import altair as alt
import pandas as pd
import pydeck as pdk
import snowflake.connector
import streamlit as st


st.set_page_config(
    page_title="Global Earthquake Explorer",
    page_icon="🌎",
    layout="wide",
)


@st.cache_data(ttl=600)
def load_earthquake_data() -> pd.DataFrame:
    project_root = Path(__file__).resolve().parents[1]
    key_path = os.getenv(
        "SNOWFLAKE_PRIVATE_KEY_PATH",
        str(project_root / "include" / "rsa_key.p8"),
    )
    connection = snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT", "wkpxmhf-cu79039"),
        user=os.getenv("SNOWFLAKE_USER", "YIPINGGAO"),
        private_key_file=key_path,
        authenticator="SNOWFLAKE_JWT",
        role=os.getenv("SNOWFLAKE_ROLE", "ACCOUNTADMIN"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"),
        database="EARTHQUAKE_DB",
        schema="ANALYTICS",
    )
    try:
        query = """
            SELECT
                EVENT_ID,
                EVENT_TIME_UTC,
                EVENT_DATE,
                LATITUDE,
                LONGITUDE,
                DEPTH_KM,
                MAGNITUDE,
                PLACE,
                HAS_TSUNAMI_FLAG,
                SIGNIFICANCE,
                FELT_REPORTS,
                ALERT_LEVEL,
                REVIEW_STATUS,
                DETAIL_URL,
                MAGNITUDE_CATEGORY,
                DEPTH_CATEGORY,
                HEMISPHERE
            FROM EARTHQUAKE_DB.ANALYTICS.FCT_EARTHQUAKES
            ORDER BY EVENT_TIME_UTC DESC
        """
        return pd.read_sql(query, connection)
    finally:
        connection.close()


def add_map_columns(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    colors = {
        "Light": [255, 196, 64, 185],
        "Moderate": [255, 132, 56, 195],
        "Strong": [239, 72, 60, 210],
        "Major": [170, 45, 75, 220],
        "Great": [95, 28, 90, 230],
    }
    result["COLOR"] = result["MAGNITUDE_CATEGORY"].map(colors)
    result["RADIUS"] = ((result["MAGNITUDE"] - 3.5).clip(lower=0.8) ** 2) * 15000
    return result


st.title("Global Earthquake Explorer")
st.caption(
    "A one-year view of magnitude 4.5+ earthquakes from the USGS Earthquake Catalog."
)

try:
    earthquakes = load_earthquake_data()
except Exception as exc:
    st.error("The dashboard could not connect to Snowflake.")
    st.exception(exc)
    st.stop()

earthquakes["EVENT_DATE"] = pd.to_datetime(earthquakes["EVENT_DATE"]).dt.date
earthquakes["EVENT_TIME_UTC"] = pd.to_datetime(earthquakes["EVENT_TIME_UTC"])

with st.sidebar:
    st.header("Filters")
    min_date = earthquakes["EVENT_DATE"].min()
    max_date = earthquakes["EVENT_DATE"].max()
    selected_dates = st.date_input(
        "Event date",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    magnitude_range = st.slider(
        "Magnitude",
        min_value=float(earthquakes["MAGNITUDE"].min()),
        max_value=float(earthquakes["MAGNITUDE"].max()),
        value=(float(earthquakes["MAGNITUDE"].min()), float(earthquakes["MAGNITUDE"].max())),
        step=0.1,
    )
    depth_options = sorted(earthquakes["DEPTH_CATEGORY"].dropna().unique())
    selected_depths = st.multiselect(
        "Depth category",
        options=depth_options,
        default=depth_options,
    )
    tsunami_only = st.checkbox("Only events with a tsunami flag")

filtered = earthquakes[
    earthquakes["MAGNITUDE"].between(*magnitude_range)
    & earthquakes["DEPTH_CATEGORY"].isin(selected_depths)
].copy()

if len(selected_dates) == 2:
    filtered = filtered[
        filtered["EVENT_DATE"].between(selected_dates[0], selected_dates[1])
    ]
if tsunami_only:
    filtered = filtered[filtered["HAS_TSUNAMI_FLAG"]]

if filtered.empty:
    st.warning("No earthquakes match the current filters.")
    st.stop()

kpi_1, kpi_2, kpi_3, kpi_4 = st.columns(4)
kpi_1.metric("Earthquakes", f"{len(filtered):,}")
kpi_2.metric("Largest magnitude", f"{filtered['MAGNITUDE'].max():.1f}")
kpi_3.metric("Average depth", f"{filtered['DEPTH_KM'].mean():.1f} km")
kpi_4.metric("Tsunami flags", f"{int(filtered['HAS_TSUNAMI_FLAG'].sum()):,}")

st.subheader("Where earthquakes occurred")
map_data = add_map_columns(filtered)
layer = pdk.Layer(
    "ScatterplotLayer",
    data=map_data,
    get_position="[LONGITUDE, LATITUDE]",
    get_radius="RADIUS",
    get_fill_color="COLOR",
    pickable=True,
    opacity=0.75,
    stroked=True,
    get_line_color=[255, 255, 255, 120],
    line_width_min_pixels=0.5,
)
view_state = pdk.ViewState(latitude=15, longitude=0, zoom=0.7)
tooltip = {
    "html": (
        "<b>{PLACE}</b><br/>Magnitude: {MAGNITUDE}<br/>"
        "Depth: {DEPTH_KM} km<br/>Date: {EVENT_DATE}"
    ),
    "style": {"backgroundColor": "#172033", "color": "white"},
}
st.pydeck_chart(
    pdk.Deck(
        layers=[layer],
        initial_view_state=view_state,
        tooltip=tooltip,
        map_style="light",
    ),
    use_container_width=True,
)

daily = (
    filtered.groupby("EVENT_DATE", as_index=False)
    .agg(EARTHQUAKE_COUNT=("EVENT_ID", "count"), LARGEST_MAGNITUDE=("MAGNITUDE", "max"))
)
daily["EVENT_DATE"] = pd.to_datetime(daily["EVENT_DATE"])

left, right = st.columns(2)
with left:
    st.subheader("Daily activity")
    activity_chart = (
        alt.Chart(daily)
        .mark_area(line={"color": "#ef6c4d"}, color="#f5b49d", opacity=0.65)
        .encode(
            x=alt.X("EVENT_DATE:T", title="Date"),
            y=alt.Y("EARTHQUAKE_COUNT:Q", title="Earthquake count"),
            tooltip=[
                alt.Tooltip("EVENT_DATE:T", title="Date"),
                alt.Tooltip("EARTHQUAKE_COUNT:Q", title="Events"),
                alt.Tooltip("LARGEST_MAGNITUDE:Q", title="Largest magnitude", format=".1f"),
            ],
        )
        .properties(height=360)
        .interactive()
    )
    st.altair_chart(activity_chart, use_container_width=True)

with right:
    st.subheader("Magnitude and depth")
    scatter = (
        alt.Chart(filtered)
        .mark_circle(opacity=0.65)
        .encode(
            x=alt.X("MAGNITUDE:Q", title="Magnitude", scale=alt.Scale(zero=False)),
            y=alt.Y("DEPTH_KM:Q", title="Depth (km)", scale=alt.Scale(reverse=True)),
            color=alt.Color("MAGNITUDE_CATEGORY:N", title="Magnitude category"),
            size=alt.Size("SIGNIFICANCE:Q", title="USGS significance", scale=alt.Scale(range=[20, 450])),
            tooltip=["PLACE:N", "EVENT_TIME_UTC:T", "MAGNITUDE:Q", "DEPTH_KM:Q"],
        )
        .properties(height=360)
        .interactive()
    )
    st.altair_chart(scatter, use_container_width=True)

st.subheader("Largest events in the selected data")
top_events = filtered.nlargest(10, "MAGNITUDE")[
    ["EVENT_TIME_UTC", "PLACE", "MAGNITUDE", "DEPTH_KM", "MAGNITUDE_CATEGORY", "DETAIL_URL"]
]
st.dataframe(
    top_events,
    hide_index=True,
    use_container_width=True,
    column_config={
        "EVENT_TIME_UTC": "Time (UTC)",
        "PLACE": "Location",
        "MAGNITUDE": st.column_config.NumberColumn("Magnitude", format="%.1f"),
        "DEPTH_KM": st.column_config.NumberColumn("Depth (km)", format="%.1f"),
        "MAGNITUDE_CATEGORY": "Category",
        "DETAIL_URL": st.column_config.LinkColumn("USGS event page", display_text="Open"),
    },
)

st.caption(
    "Source: U.S. Geological Survey Earthquake Catalog. Categories are used for exploration and are not risk predictions."
)
