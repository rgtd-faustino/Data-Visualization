# Data Visualization Project

An exploratory data visualization project examining how happiness, economic prosperity, and annual working hours relate across countries and over time.

The main analysis is developed in [`main.ipynb`](main.ipynb). It combines three public datasets and uses descriptive statistics, grouped comparisons, choropleth maps, scatter plots, and line charts to communicate patterns in the data.

> This project describes statistical relationships. It does not establish that income or working hours cause changes in happiness.

---

## Research Questions

1. **Happiness leaders** — Which countries have the highest happiness ladder scores in the latest year available in the merged dataset?
2. **Income and happiness** — How does GDP per capita relate to happiness, and how does the relationship change across income levels?
3. **Working time and happiness** — Is there a relationship between annual working hours and happiness after grouping countries by low, middle, or high median GDP?
4. **Country patterns** — How do working hours and happiness compare among countries in the latest year?
5. **Portugal over time** — How have Portugal's happiness score, GDP per capita, and annual working hours evolved relative to the combined dataset average?

---

## Datasets

| Dataset | Information used | Source |
|---|---|---|
| World Happiness Report | Date, country, rank, ladder score, and supporting factors | [Kaggle](https://www.kaggle.com/datasets/ajaypalsinghlo/world-happiness-report-2024) |
| Annual working hours per worker | Country, year, region, and annual working hours | [Our World in Data](https://ourworldindata.org/grapher/annual-working-hours-per-worker) |
| GDP per capita | Country and current US-dollar GDP per capita by year | [World Bank Open Data](https://data.worldbank.org/indicator/NY.GDP.PCAP.CD) |

The downloaded files are stored in:

```text
Datasets/
├── World Happiness Report (Kaggle)/
├── Horas de Trabalho (Our World in Data)/
└── PIB per Capita (World Bank Open Data)/
```

ZIP copies and World Bank metadata files are also retained in `Datasets/`.

---

## Analysis Workflow

1. Load the three CSV datasets.
2. Rename and normalize year columns.
3. Extract the happiness year from the full date.
4. Reshape the World Bank file from one column per year to year and value columns.
5. Normalize country names where needed and merge the datasets by country code and year using an inner join.
6. Remove missing or invalid values where a specific analysis requires it.
7. Divide countries into low, middle, and high GDP groups using median GDP and `pandas.qcut`.
8. Build summary tables and visualizations.

The merged dataset uses ISO country codes rather than names as join keys, so alternate country-name spellings do not create duplicate countries. Because the merge is an inner join, only matching country-year observations remain. The working-hours dataset ends in 2023, so the combined Q3–Q5 analyses end in 2023; Q1 uses happiness observations through 2024.

---

## Interactive Dashboard

Run the Streamlit dashboard with:

```bash
streamlit run app.py
```

The dashboard includes the Q1 happiness map and trends (2011–2024), the Q2 GDP-versus-happiness scatter plot, and the Q3–Q5 analyses from the notebook. The notebook and dashboard share Q3–Q5 preparation and analysis functions in `helpers.py`; only their plotting layers differ. The global country selection highlights countries across the applicable plots. Q4 uses four clusters so that the group labels remain consistent.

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
├── main.py                    # Lightweight exploratory Python script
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

The analysis uses:

- `pandas`
- `numpy`
- `matplotlib`
- `seaborn`
- `plotly`
- `statsmodels`
- `IPython`

### Installation

From the repository root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install pandas numpy matplotlib seaborn plotly statsmodels jupyter ipython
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

- Country names must match exactly across the three sources; unmatched names are lost in inner joins.
- Dataset coverage and reporting years differ, so the merged sample is narrower than any individual source.
- Missing World Bank values are represented as `NaN`.
- GDP values are current US dollars and are not inflation-adjusted for a fixed base year.
- Happiness is measured by the World Happiness Report Ladder score, a 0–10 self-reported index.
- Working hours are annual hours per worker, not weekly working hours or hours worked per person.
- Group-level averages, Pearson correlations, and LOWESS curves describe associations rather than causality.
- Region, economic, cultural, demographic, and temporal factors may influence the observed relationships.

---

## Author

Created for a data visualization course project.
