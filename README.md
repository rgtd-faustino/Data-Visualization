# Data Visualization Project

An exploratory data visualization project examining how happiness, economic prosperity, and annual working hours relate across countries and over time.

The main analysis is developed in [`main.ipynb`](main.ipynb). It combines four public datasets for three indicators and uses descriptive statistics, grouped comparisons, choropleth maps, scatter plots, and line charts to communicate patterns in the data.

> This project describes statistical relationships. It does not establish that income or working hours cause changes in happiness.

---

## Research Questions

1. **Geographic happiness patterns** — Did happiness rise or fall more in some regions, and did countries in the same region evolve similarly over time?
2. **Income and happiness** — How does GDP per capita relate to happiness, and how does the relationship change across income levels?
3. **Working time and happiness** — Are countries with longer working hours less happy, does that relationship remain among countries with similar GDP per capita, and how has it changed since 2011?
4. **Country patterns** — Which country profiles emerge from working hours, happiness, and GDP per capita?
5. **Portugal over time** — How have happiness, GDP per capita, and working hours changed in Portugal compared with Spain, Europe, other continents, and the world?

---

## Datasets

| Dataset | Information used | Source |
|---|---|---|
| World Happiness Report | Date, country, rank, ladder score, and supporting factors | [Kaggle](https://www.kaggle.com/datasets/ajaypalsinghlo/world-happiness-report-2024) |
| Annual working hours per worker | Country, year, region, and annual working hours | [Our World in Data](https://ourworldindata.org/grapher/annual-working-hours-per-worker) |
| GDP per capita | Country and current US-dollar GDP per capita by year | [World Bank Open Data](https://data.worldbank.org/indicator/NY.GDP.PCAP.CD) |
| GDP per capita, PPP | Country and GDP per capita in constant 2021 international dollars, used for Q5 | [World Bank Open Data](https://data.worldbank.org/indicator/NY.GDP.PCAP.PP.KD) |

The downloaded files are stored in:

```text
Datasets/
├── World Happiness Report (Kaggle)/
├── Horas de Trabalho (Our World in Data)/
└── PIB per Capita (World Bank Open Data)/
    ├── current-USD series for Q2–Q4
    └── constant-2021 PPP series for Q5
```

ZIP copies and World Bank metadata files are also retained in `Datasets/`.

---

## Analysis Workflow

1. Load the four CSV datasets for happiness, working hours, current-dollar GDP, and PPP GDP.
2. Rename and normalize year columns.
3. Extract the happiness year from the full date.
4. Reshape the current-dollar World Bank file from one column per year to year and value columns; the PPP series is already in long form.
5. Normalize country names to ISO codes, inner-join happiness, hours, and current-dollar GDP, then left-join PPP GDP for Q5.
6. Remove missing or invalid values where a specific analysis requires it.
7. Divide countries into low, middle, and high GDP groups using median GDP and `pandas.qcut`.
8. Build summary tables and visualizations.

The merged dataset uses ISO country codes rather than names as join keys, so alternate country-name spellings do not create duplicate countries. Because the merge is an inner join, only matching country-year observations remain. The working-hours dataset ends in 2023, so the combined Q2–Q5 analyses end in 2023; Q1 uses happiness observations through 2024.

---

## Interactive Dashboard

Run the Streamlit dashboard with:

```bash
streamlit run app.py
```

The dashboard includes the Q1 happiness map and trends (2011–2024), the Q2 GDP-versus-happiness scatter plot, and the Q3–Q5 analyses from the notebook (2011–2023). The notebook and dashboard share Q3–Q5 preparation and analysis functions in `helpers.py`; only their plotting layers differ. The global country selection highlights countries across the applicable plots. Q4 uses four clusters so that the group labels remain consistent.

---

## Visualizations

- Top-10 happiest countries bar chart
- Animated world choropleth for happiness by year
- GDP per capita versus happiness scatter plot with a LOWESS trend line
- Working-hours versus happiness plots by GDP group and partial correlation
- Country clustering, cluster profiles, and summary table
- Portugal-versus-Spain, Europe, and world trends and slope graphs
- Tables summarizing descriptive statistics and country-level aggregates

---

## Project Structure

```text
.
├── main.ipynb                 # Primary notebook and complete analysis
├── README.md                  # Project documentation
└── Datasets/
    ├── World Happiness Report (Kaggle)/
    ├── Horas de Trabalho (Our World in Data)/
    ├── PIB per Capita (World Bank Open Data)/
    └── archive and source ZIP files
```

---

## Getting Started

### Requirements

- Python 3.10 or newer
- Jupyter Notebook or JupyterLab

### Installation

From the repository root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt jupyter ipython matplotlib seaborn
```

### Run the Notebook

```powershell
jupyter notebook main.ipynb
```

Run the cells from top to bottom so that the transformed datasets and merged dataframe are created before the visualizations.

### Interactive Dashboard

Install the dashboard dependencies and start the Streamlit application:

```powershell
python -m pip install -r requirements.txt
streamlit run app.py
```

The dashboard is available at `http://localhost:8501`.

---

## Notes and Limitations

- Country identifiers are normalized to ISO codes; unmatched codes are excluded from inner joins. Q5 also needs a valid PPP value for the complete country-year cohort.
- Dataset coverage and reporting years differ, so the merged sample is narrower than any individual source.
- Missing World Bank values are represented as `NaN`.
- GDP per capita for Q2–Q4 is in current US dollars and is not inflation-adjusted; Q5 uses GDP per capita at PPP in constant 2021 international dollars.
- Happiness is measured by the World Happiness Report Ladder score, a 0–10 self-reported index.
- Working hours are annual hours per worker, not weekly working hours or hours worked per person.
- Group-level averages, Pearson correlations, and LOWESS curves describe associations rather than causality.
- Region, economic, cultural, demographic, and temporal factors may influence the observed relationships.

---

## Author

Created for a data visualization course project.
