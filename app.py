from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


BASE_DIR = Path(__file__).resolve().parent
DATASETS_DIR = BASE_DIR / "Datasets"


@st.cache_data
def load_data() -> pd.DataFrame:
    working_hours = pd.read_csv(
        DATASETS_DIR
        / "Horas de Trabalho (Our World in Data)"
        / "annual-working-hours-per-worker.csv"
    ).rename(columns={"Year": "year"})

    happiness = pd.read_csv(
        DATASETS_DIR
        / "World Happiness Report (Kaggle)"
        / "happy.csv",
        sep=";",
        decimal=",",
    )
    happiness["year"] = pd.to_datetime(
        happiness["Data"], format="%d/%m/%Y", errors="coerce"
    ).dt.year

    gdp = pd.read_csv(
        DATASETS_DIR
        / "PIB per Capita (World Bank Open Data)"
        / "API_NY.GDP.PCAP.CD_DS2_en_csv_v2_468810.csv",
        skiprows=4,
    )
    year_columns = [column for column in gdp.columns if str(column).isdigit()]
    gdp = gdp.melt(
        id_vars=[
            "Country Name",
            "Country Code",
            "Indicator Name",
            "Indicator Code",
        ],
        value_vars=year_columns,
        var_name="year",
        value_name="gdp_per_capita",
    )
    gdp["year"] = pd.to_numeric(gdp["year"], errors="coerce").astype("Int64")

    combined = happiness.merge(
        working_hours,
        left_on=["Country name", "year"],
        right_on=["Entity", "year"],
        how="inner",
    )
    combined = combined.merge(
        gdp[["Country Name", "year", "gdp_per_capita"]],
        left_on=["Country name", "year"],
        right_on=["Country Name", "year"],
        how="inner",
    )

    numeric_columns = [
        "Ladder score",
        "Working hours per worker",
        "gdp_per_capita",
    ]
    combined[numeric_columns] = combined[numeric_columns].apply(
        pd.to_numeric, errors="coerce"
    )
    combined = combined.dropna(subset=numeric_columns)
    combined = combined[
        (combined["Ladder score"] > 0)
        & (combined["Working hours per worker"] > 0)
        & (combined["gdp_per_capita"] > 0)
    ].copy()

    country_gdp = (
        combined.groupby("Country name", as_index=False)["gdp_per_capita"]
        .median()
        .rename(columns={"gdp_per_capita": "median_gdp"})
    )
    country_gdp["GDP_group"] = pd.qcut(
        country_gdp["median_gdp"].rank(method="first"),
        q=3,
        labels=["Low GDP", "Middle GDP", "High GDP"],
    )
    combined = combined.merge(
        country_gdp[["Country name", "GDP_group", "median_gdp"]],
        on="Country name",
        how="left",
    )

    combined["year"] = combined["year"].astype(int)
    combined["Region"] = combined["World region according to OWID"].fillna("Other")
    return combined


st.set_page_config(
    page_title="Global Wellbeing Dashboard",
    page_icon="🌍",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
    [data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #E8EDF3;
        border-radius: 12px;
        padding: 16px;
        box-shadow: 0 2px 10px rgba(34, 52, 84, 0.04);
    }
    [data-testid="stMetricLabel"] {color: #667085;}
    [data-testid="stMetricValue"] {color: #1D3557;}
    .section-caption {color: #667085; font-size: 0.86rem; margin-bottom: 0.3rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

combined = load_data()

if combined.empty:
    st.error("No matching records were found across the three datasets.")
    st.stop()

with st.sidebar:
    st.title("Data controls")
    st.caption("Explore the relationship between happiness, income, and working time.")

    year_options = sorted(combined["year"].unique())
    selected_year = st.selectbox(
        "Analysis year",
        options=year_options,
        index=len(year_options) - 1,
    )
    regions = sorted(combined["Region"].dropna().unique())
    selected_regions = st.multiselect(
        "Regions",
        options=regions,
        default=regions,
    )
    selected_country = st.selectbox(
        "Country time-series",
        options=sorted(combined["Country name"].unique()),
        index=(
            sorted(combined["Country name"].unique()).index("Portugal")
            if "Portugal" in combined["Country name"].unique()
            else 0
        ),
    )

    st.divider()
    st.markdown("**Data coverage**")
    st.caption(
        f"{combined['Country name'].nunique()} countries · "
        f"{combined['year'].min()}–{combined['year'].max()}"
    )

filtered = combined[
    combined["Region"].isin(selected_regions)
].copy()
year_data = filtered[filtered["year"] == selected_year].copy()

st.title("Global Wellbeing Dashboard")
st.markdown(
    '<div class="section-caption">Happiness, GDP per capita and annual working hours</div>',
    unsafe_allow_html=True,
)

if year_data.empty:
    st.warning("No records are available for this year and region selection.")
    st.stop()

top_country = year_data.sort_values("Ladder score", ascending=False).iloc[0]
bottom_country = year_data.sort_values("Ladder score", ascending=True).iloc[0]

kpi1, kpi2, kpi3, kpi4 = st.columns(4)
kpi1.metric("Average happiness", f"{year_data['Ladder score'].mean():.2f}/10")
kpi2.metric(
    "Highest score",
    top_country["Country name"],
    f"{top_country['Ladder score']:.2f}",
)
kpi3.metric(
    "Average GDP per capita",
    f"${year_data['gdp_per_capita'].mean():,.0f}",
)
kpi4.metric(
    "Average annual hours",
    f"{year_data['Working hours per worker'].mean():,.0f}",
)

overview_tab, relationship_tab, trends_tab = st.tabs(
    ["Overview", "Relationships", "Country trends"]
)

with overview_tab:
    left, right = st.columns([1.55, 1])

    with left:
        st.subheader("Global happiness")
        map_fig = px.choropleth(
            year_data,
            locations="Country name",
            locationmode="country names",
            color="Ladder score",
            hover_name="Country name",
            hover_data={
                "Ladder score": ":.2f",
                "gdp_per_capita": "$,.0f",
                "Working hours per worker": ":,.0f",
                "Region": True,
            },
            color_continuous_scale=[
                [0.0, "#DCEAF7"],
                [0.5, "#73A6D8"],
                [1.0, "#1D3557"],
            ],
            range_color=[0, 10],
            labels={"Ladder score": "Ladder score"},
        )
        map_fig.update_layout(
            height=480,
            margin=dict(l=0, r=0, t=20, b=0),
            coloraxis_colorbar=dict(title="Score", ticksuffix="/10"),
        )
        map_fig.update_geos(showocean=True, oceancolor="#F6F8FB")
        st.plotly_chart(map_fig, width="stretch")

    with right:
        st.subheader("Highest and lowest")
        ranking = year_data.sort_values("Ladder score", ascending=True).tail(10)
        rank_fig = px.bar(
            ranking,
            x="Ladder score",
            y="Country name",
            orientation="h",
            color="Ladder score",
            color_continuous_scale=["#A9C7E8", "#1D3557"],
            range_color=[0, 10],
            text="Ladder score",
        )
        rank_fig.update_traces(
            texttemplate="%{text:.2f}",
            textposition="outside",
            cliponaxis=False,
        )
        rank_fig.update_layout(
            height=480,
            margin=dict(l=0, r=20, t=20, b=20),
            xaxis=dict(range=[0, 10], title="Ladder score"),
            yaxis=dict(title=None),
            coloraxis_showscale=False,
        )
        st.plotly_chart(rank_fig, width="stretch")

    st.subheader("Country summary")
    summary = year_data[
        [
            "Country name",
            "Region",
            "Ladder score",
            "gdp_per_capita",
            "Working hours per worker",
            "GDP_group",
        ]
    ].sort_values("Ladder score", ascending=False)
    summary.columns = [
        "Country",
        "Region",
        "Happiness",
        "GDP per capita",
        "Annual working hours",
        "GDP group",
    ]
    st.dataframe(
        summary,
        width="stretch",
        hide_index=True,
        column_config={
            "Happiness": st.column_config.NumberColumn(format="%.2f"),
            "GDP per capita": st.column_config.NumberColumn(format="$%,.0f"),
            "Annual working hours": st.column_config.NumberColumn(format="%,.0f"),
        },
    )

with relationship_tab:
    scatter1, scatter2 = st.columns(2)

    with scatter1:
        st.subheader("Income and happiness")
        income_fig = px.scatter(
            year_data,
            x="gdp_per_capita",
            y="Ladder score",
            color="GDP_group",
            hover_name="Country name",
            hover_data={
                "gdp_per_capita": "$,.0f",
                "Ladder score": ":.2f",
                "Working hours per worker": ":,.0f",
            },
            log_x=True,
            trendline="lowess",
            trendline_scope="overall",
            trendline_color_override="#1D3557",
            category_orders={
                "GDP_group": ["Low GDP", "Middle GDP", "High GDP"]
            },
            color_discrete_map={
                "Low GDP": "#A7C7E7",
                "Middle GDP": "#6698C7",
                "High GDP": "#1D3557",
            },
        )
        income_fig.update_layout(
            height=420,
            margin=dict(l=0, r=10, t=20, b=0),
            yaxis=dict(range=[0, 10], title="Happiness ladder score"),
            xaxis=dict(title="GDP per capita (log scale)"),
            legend=dict(orientation="h", y=-0.18),
        )
        st.plotly_chart(income_fig, width="stretch")

    with scatter2:
        st.subheader("Working hours and happiness")
        hours_fig = px.scatter(
            year_data,
            x="Working hours per worker",
            y="Ladder score",
            color="GDP_group",
            size="gdp_per_capita",
            size_max=18,
            hover_name="Country name",
            hover_data={
                "gdp_per_capita": "$,.0f",
                "Ladder score": ":.2f",
                "Working hours per worker": ":,.0f",
            },
            category_orders={
                "GDP_group": ["Low GDP", "Middle GDP", "High GDP"]
            },
            color_discrete_map={
                "Low GDP": "#A7C7E7",
                "Middle GDP": "#6698C7",
                "High GDP": "#1D3557",
            },
        )
        hours_fig.update_layout(
            height=420,
            margin=dict(l=0, r=10, t=20, b=0),
            yaxis=dict(range=[0, 10], title="Happiness ladder score"),
            xaxis=dict(title="Annual working hours per worker"),
            legend=dict(orientation="h", y=-0.18),
        )
        st.plotly_chart(hours_fig, width="stretch")

    correlation_columns = st.columns(3)
    for column, label in zip(
        correlation_columns,
        ["Low GDP", "Middle GDP", "High GDP"],
    ):
        subset = year_data[year_data["GDP_group"] == label]
        if len(subset) >= 2:
            correlation = subset[
                "Working hours per worker"
            ].corr(subset["Ladder score"])
            column.metric(
                f"{label} correlation",
                f"r = {correlation:.2f}",
                f"{len(subset)} countries",
            )
        else:
            column.metric(f"{label} correlation", "N/A")

with trends_tab:
    country_data = filtered[
        filtered["Country name"] == selected_country
    ].sort_values("year")

    if country_data.empty:
        st.info("The selected country is not available in the merged dataset.")
    else:
        global_average = (
            filtered.groupby("year", as_index=False)
            .agg(
                average_happiness=("Ladder score", "mean"),
                average_gdp=("gdp_per_capita", "mean"),
                average_hours=("Working hours per worker", "mean"),
            )
        )

        metric = st.selectbox(
            "Trend metric",
            ["Happiness ladder score", "GDP per capita", "Working hours"],
        )
        metric_map = {
            "Happiness ladder score": (
                "Ladder score",
                "average_happiness",
                "Happiness ladder score",
            ),
            "GDP per capita": (
                "gdp_per_capita",
                "average_gdp",
                "GDP per capita (current US$)",
            ),
            "Working hours": (
                "Working hours per worker",
                "average_hours",
                "Annual working hours per worker",
            ),
        }
        country_column, average_column, y_title = metric_map[metric]

        trend_fig = go.Figure()
        trend_fig.add_trace(
            go.Scatter(
                x=country_data["year"],
                y=country_data[country_column],
                mode="lines+markers",
                name=selected_country,
                line=dict(color="#1D3557", width=3),
            )
        )
        trend_fig.add_trace(
            go.Scatter(
                x=global_average["year"],
                y=global_average[average_column],
                mode="lines+markers",
                name="Global average",
                line=dict(color="#A7C7E7", width=2, dash="dash"),
            )
        )
        trend_fig.update_layout(
            height=470,
            margin=dict(l=0, r=10, t=20, b=20),
            xaxis=dict(title="Year", dtick=1),
            yaxis=dict(title=y_title),
            legend=dict(orientation="h", y=1.02),
            hovermode="x unified",
        )
        st.plotly_chart(trend_fig, width="stretch")

        latest_country = country_data[country_data["year"] == country_data["year"].max()]
        if not latest_country.empty:
            row = latest_country.iloc[0]
            trend1, trend2, trend3 = st.columns(3)
            trend1.metric(
                "Latest happiness",
                f"{row['Ladder score']:.2f}",
                f"{row['year']}·{selected_country}",
            )
            trend2.metric(
                "Latest GDP per capita",
                f"${row['gdp_per_capita']:,.0f}",
            )
            trend3.metric(
                "Latest annual hours",
                f"{row['Working hours per worker']:,.0f}",
            )
