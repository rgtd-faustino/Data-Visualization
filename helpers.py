"""Funções partilhadas de preparação dos dados e criação de gráficos
para o notebook e o dashboard do projeto."""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import country_converter as coco
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score
from sklearn.preprocessing import StandardScaler
import statsmodels.api as sm


# Definir o diretório base do projeto e o diretório dos datasets
BASE_DIR = Path(__file__).resolve().parent
DATASETS_DIR = BASE_DIR / "Datasets"


# ----------------------------------------
# Configuração dos indicadores


#A utilização de configurações globais permite centralizar os nomes das colunas, os títulos dos indicadores, as unidades, os formatos numéricos e os intervalos das escalas.

#Desta forma, nas funções de visualização das questões Q1 a Q5, podemos reutilizar estas configurações, em vez de definir os mesmos parâmetros repetidamente.


# ----------------------------------------

# Definir as colunas, unidades e formatos numéricos
# dos indicadores utilizados no dashboard.
#
# column: nome da coluna no dataset
# label: designação apresentada nas visualizações
# format: formato numérico dos valores
# range: limites fixos da escala cromática, quando aplicável

INDICATORS = {

    "Happiness": {
        "column": "Ladder score",
        "label": "Happiness score",
        "format": ".2f",
        "range": [0, 10]
    },

    "GDP per capita": {
        "column": "gdp_per_capita",
        "label": "GDP per capita (current US$)",
        "format": "$,.0f",
        "range": None
    },

    "Working hours": {
        "column": "Working hours per worker",
        "label": "Annual working hours per worker",
        "format": ",.0f",
        "range": None
    }
}


# ----------------------------------------
# Códigos geográficos
# ----------------------------------------

# Obter os códigos ISO de três letras reconhecidos
# pela biblioteca country_converter.
#
# Esta lista permite excluir agregados estatísticos,
# como World, European Union e High income, que estão
# presentes em alguns dos datasets.

COUNTRY_CODES = set(
    coco.CountryConverter().data["ISO3"].dropna()
)


def load_data():


    # 1 Carregar os datasets originais

    working_hours = pd.read_csv(
        DATASETS_DIR
        / "Horas de Trabalho (Our World in Data)"
        / "annual-working-hours-per-worker.csv"
    )

    happiness = pd.read_csv(
        DATASETS_DIR
        / "World Happiness Report (Kaggle)"
        / "happy.csv",
        # O CSV utiliza ponto e vírgula como separador de colunas
        sep=";",
        # Os valores decimais utilizam vírgula como separador decimal
        decimal=","
    )

    gdp_per_capita = pd.read_csv(
        DATASETS_DIR
        / "PIB per Capita (World Bank Open Data)"
        / "API_NY.GDP.PCAP.CD_DS2_en_csv_v2_468810.csv",
        # Ignorar as primeiras quatro linhas de metadados
        skiprows=4
    )
    gdp_per_capita_ppp = pd.read_csv(
        DATASETS_DIR
        / "PIB per Capita (World Bank Open Data)"
        / "gdp-per-capita-ppp-constant-2021.csv"
    )

    # 2 Preparar os datasets

    # Criar cópias para preservar os datasets originais
    working_hours_copy = working_hours.copy()
    happiness_copy = happiness.copy()
    gdp_per_capita_copy = gdp_per_capita.copy()

    # Uniformizar o nome da coluna do ano para permitir
    # a junção dos datasets
    working_hours_copy = working_hours_copy.rename(
        columns={"Year": "year"}
    )

    # Extrair o ano a partir da data completa
    # no dataset da felicidade
    happiness_copy["year"] = pd.to_datetime(
        happiness_copy["Data"],
        # As datas estão no formato dia/mês/ano
        format="%d/%m/%Y"
    ).dt.year

    happiness_copy["Country name"] = happiness_copy[
        "Country name"
    ].replace({"Macedonia": "North Macedonia"})

    # Transformar o dataset do PIB per capita do formato
    # largo para o formato longo, de modo a obter uma
    # linha por país e por ano
    #
    # Antes:  Country Name | Country Code | 2021 | 2022
    # Depois: Country Name | Country Code | year | gdp_per_capita

    gdp_per_capita_copy = gdp_per_capita_copy.melt(
        # Colunas de identificação que permanecem inalteradas
        id_vars=[
            "Country Name",
            "Country Code",
            "Indicator Name",
            "Indicator Code"
        ],

        # Selecionar as colunas cujos nomes correspondem
        # aos anos
        value_vars=[
            column for column in gdp_per_capita_copy.columns
            if str(column).isdigit()
        ],

        # Definir os nomes das novas colunas
        var_name="year",
        value_name="gdp_per_capita"
    )

    # Converter a coluna do ano para valores inteiros,
    # garantindo a compatibilidade durante a junção
    gdp_per_capita_copy["year"] = pd.to_numeric(
        gdp_per_capita_copy["year"],
    ).astype(int)

  
    # 3 Associar os países do dataset da felicidade aos códigos ISO
  

    # O dataset da felicidade não contém códigos dos países.
    # Criar dois dicionários de correspondência entre
    # os nomes dos países e os respetivos códigos,
    # utilizando os datasets das horas de trabalho e do PIB

    working_code_mapping = (
        working_hours_copy[["Entity", "Code"]]

        # Remover os registos com valores em falta
        .dropna()

        # Remover as correspondências duplicadas
        .drop_duplicates()

        # Utilizar o nome do país como chave
        # e o código como valor
        .set_index("Entity")["Code"]

        # Converter para um dicionário
        .to_dict()
    )

    # Criar um segundo dicionário de correspondência
    # a partir do dataset do PIB per capita
    gdp_code_mapping = (
        gdp_per_capita_copy[["Country Name", "Country Code"]]
        .dropna()
        .drop_duplicates()
        .set_index("Country Name")["Country Code"]
        .to_dict()
    )

    # Criar a coluna Code no dataset da felicidade.
    # Utilizar primeiro os códigos do dataset das horas
    # de trabalho e, quando não existe correspondência,
    # utilizar os códigos do dataset do PIB
    #
    # Esta coluna permite juntar os datasets e identificar
    # os mesmos países nas questões Q1 e Q2

    happiness_copy["Code"] = (
        happiness_copy["Country name"]
        .map(working_code_mapping)
        .fillna(
            happiness_copy["Country name"].map(gdp_code_mapping)
        )
    )

    # Definir manualmente as correspondências dos países
    # cujos nomes diferem entre os datasets
    manual_mapping = {
        "Côte d’Ivoire": "CIV",
        "DR Congo": "COD",
        "Gambia": "GMB",
        "Hong Kong SAR of China": "HKG",
        "Republic of Korea": "KOR",
        "Republic of Moldova": "MDA",
        "State of Palestine": "PSE",
        "Taiwan Province of China": "TWN",
        "Türkiye": "TUR",
        "North Macedonia": "MKD",
        "Puerto Rico": "PRI",
        "Somalia": "SOM",
        "Swaziland": "SWZ"
    }

    # Preencher os códigos que continuam em falta
    # através das correspondências definidas manualmente
    happiness_copy["Code"] = (
        happiness_copy["Code"]
        .fillna(
            happiness_copy["Country name"]
            .map(manual_mapping)
        )
    )

   # 4 Juntar os datasets através dos códigos dos países

    # O dataset combinado serve de base para as questões
    # Q3 e Q5, sendo que a Q4 utiliza os dados da Q3.
    #
    # Efetuar duas junções consecutivas:
    # primeiro juntar os dados da felicidade com as horas
    # de trabalho e depois juntar o resultado com o PIB.
    #
    # Utilizar o código do país e o ano como chaves
    # de junção, em vez do nome do país.

    combined_datasets = pd.merge(

        # Excluir os países sem código, como North Cyprus
        # e Somaliland Region, para evitar correspondências
        # incorretas e erros na validação da junção
        happiness_copy.dropna(subset=["Code"]),

        # Garantir que todos os registos das horas de
        # trabalho possuem um código de país válido
        working_hours_copy.dropna(subset=["Code"]),

        # Utilizar o código do país e o ano como
        # chaves de junção em ambos os datasets
        left_on=["Code", "year"],
        right_on=["Code", "year"],

        # Manter apenas os registos que possuem
        # correspondência nos dois datasets
        how="inner",

        # Garantir que cada combinação de código e ano
        # aparece apenas uma vez em cada dataset,
        # evitando a duplicação de registos durante a junção
        validate="one_to_one"
    )

    # Juntar o resultado anterior com o dataset
    # do PIB per capita, utilizando novamente
    # o código do país e o ano

    combined_datasets = pd.merge(
        combined_datasets,

        # Selecionar apenas as colunas necessárias
        # e excluir os registos sem código de país
        gdp_per_capita_copy[
            ["Country Name", "Country Code", "year", "gdp_per_capita"]
        ].dropna(subset=["Country Code"]),

        # Os nomes das colunas dos códigos são diferentes
        # nos dois datasets: Code e Country Code
        left_on=["Code", "year"],
        right_on=["Country Code", "year"],

        # Manter apenas os registos com correspondência
        # nos dois datasets
        how="inner",

        # Validar a unicidade das chaves de junção
        validate="one_to_one"
    )

    # Remover a coluna Country Code, uma vez que
    # contém a mesma informação que a coluna Code
    combined_datasets = combined_datasets.drop(
        columns=["Country Code"]
    )

    combined_datasets = combined_datasets.merge(
        gdp_per_capita_ppp,
        on=["Code", "year"],
        how="left",
        validate="one_to_one"
    )

    # 5 Devolver os datasets preparados

    return (
        happiness_copy,
        working_hours_copy,
        gdp_per_capita_copy,
        combined_datasets
    )

# ============================================================
# Q1 — Padrões geográficos e temporais da felicidade
# ============================================================

def prepare_happiness_data(happiness):
    """
    Preparar os dados e as opções de seleção da Q1.

    Parâmetros:
        happiness: dataset da felicidade com códigos de país.

    Retorna:
        df_Q1: dados preparados para a análise.
        years_Q1: lista dos anos disponíveis.
        country_options: tabela de países e continentes.
    """

   

    # df_Q1 é a tabela que todas as funções e widgets da Q1 usam, só com a felicidade (o motivo está nas notas da Q1)
    df_Q1 = happiness[
        ["Country name", "Code", "year", "Ladder score"]
    ].dropna().copy()

    # A Q1 inclui 2024, o último ano disponível no dataset da felicidade.
    df_Q1 = df_Q1[
        df_Q1["year"].between(2011, 2024)
    ].copy()

    # ordenado por país e ano, o iloc[-1] mais abaixo precisa disto para apanhar sempre o nome do ano mais recente
    df_Q1 = df_Q1.sort_values(["Code", "year"])

    # uma só pontuação por país e ano, o pivot do gráfico de linhas dava erro se houvesse repetidos
    # com estes dados não há nenhum repetido, o assert avisa se isso mudar
    df_Q1 = df_Q1.drop_duplicates(
        subset=["Code", "year", "Ladder score"]
    )

    assert not df_Q1.duplicated(["Code", "year"]).any()

    # os anos que existem na tabela são as opções do slider do dashboard e os limites do mapa estático
    years_Q1 = sorted(df_Q1["year"].unique())


    # Preparar as opções de seleção dos países

    # uma linha por país com o nome do ano mais recente e por ordem alfabética, é daqui que saem as caixas de seleção

    country_options = (
        df_Q1.sort_values("year")
        .drop_duplicates("Code", keep="last")
        .sort_values("Country name")
        .copy()
    )

    # Criar o conversor de códigos geográficos.

    cc = coco.CountryConverter()

    # Continent_7 é a classificação em continentes do country_converter, e os códigos que ele não conhecer ficam em Other (com estes dados nenhum)

    country_options["Continent"] = country_options["Code"].map(
        lambda code: cc.convert(
            names=code,
            src="ISO3",
            to="Continent_7",
            not_found="Other"
        )
    )

    # nomes dos continentes em português, como na Q5, o dropdown e o filtro do dashboard usam esta coluna

    country_options["Continent"] = (
        country_options["Continent"].replace({
            "Africa": "África",
            "Asia": "Ásia",
            "Europe": "Europa",
            "North America": "América do Norte",
            "South America": "América do Sul",
            "Oceania": "Oceânia",
            "Other": "Outro"
        })
    )

    # Devolver os dados e as opções necessárias aos controlos.

    return df_Q1, years_Q1, country_options

# ----------------------------------------
# Q1 — Calcular as tendências da felicidade
# ----------------------------------------

def calculate_happiness_trends(
    df_Q1,
    start_year,
    end_year
):
    """
    Calcular a tendência linear da felicidade de cada país
    durante o período selecionado.

    Parâmetros:
        df_Q1: dados preparados para a Q1.
        start_year: primeiro ano do período.
        end_year: último ano do período.

    Retorna:
        DataFrame com o código, nome, declive da tendência
        e número de observações de cada país.
    """



    selected_data = df_Q1[
        df_Q1["year"].between(start_year, end_year)
    ]

    # Contar os anos distintos com observações disponíveis
    # no período selecionado.

    available_years = selected_data["year"].nunique()

    # 70% dos anos do período e no mínimo 3 anos são valores empíricos nossos
    # servem para não calcularmos a tendência de um país com poucos pontos (com 2 pontos a reta passa sempre por eles)

    min_observations = max(
        3,
        int(np.ceil(available_years * 0.7))
    )

    # Lista que irá armazenar os resultados de cada país.

    results = []

  

    for code, country_data in selected_data.groupby("Code"):

        # Excluir os países que não cumprem
        # o requisito mínimo de cobertura temporal.

        if len(country_data) < min_observations:
            continue

        
        # o [0] é o declive da reta, ou seja os pontos de felicidade que o país ganha ou perde por ano em média, e é isto que pinta o mapa

        slope = np.polyfit(
            country_data["year"],   # x: anos reais das observações.
            country_data["Ladder score"],   # y: pontuações de felicidade.
            1   # 1: grau do polinómio, correspondente a uma reta.
        )[0]

        

        results.append({
            "Code": code,
             # o mesmo código pode ter nomes diferentes ao longo dos anos (Macedonia e North Macedonia), ficamos com o mais recente
            "Country name": country_data["Country name"].iloc[-1],
            "Trend": slope,
            "Observations": len(country_data)
        })

    

    return pd.DataFrame(
        results,
        columns=[
            "Code",
            "Country name",
            "Trend",
            "Observations"
        ]
    )


def summarize_q1_trends(trends, country_options, selected_continent=None):
    """Summarize country-level happiness trends by continent."""
    data = trends.merge(
        country_options[["Code", "Continent"]].drop_duplicates("Code"),
        on="Code",
        how="left",
        validate="one_to_one"
    ).dropna(subset=["Continent"])
    summary = (
        data.groupby("Continent", observed=True)
        .agg(
            Países=("Code", "nunique"),
            **{"Mediana da tendência (pontos/ano)": ("Trend", "median")}
        )
        .reset_index()
        .sort_values("Mediana da tendência (pontos/ano)")
    )
    if data.empty:
        return summary, None, data

    if selected_continent in set(data["Continent"]):
        example_region = selected_continent
    else:
        example_region = data["Continent"].value_counts().index[0]
    regional_data = data[data["Continent"] == example_region].copy()
    regional_median = regional_data["Trend"].median()
    examples = (
        regional_data.assign(
            distância=(regional_data["Trend"] - regional_median).abs()
        )
        .sort_values(["distância", "Country name"])
        .head(3)[["Country name", "Trend"]]
        .rename(columns={
            "Country name": "País",
            "Trend": "Tendência (pontos/ano)"
        })
    )
    return summary, example_region, examples


# ----------------------------------------
# Q1 — Criar o mapa coroplético
# ----------------------------------------

def create_happiness_map(
    trends,
    start_year,
    end_year,
    countries=()
):
    """
    Representar a distribuição geográfica das tendências
    da felicidade através de um mapa coroplético.

    Parâmetros:
        trends: tendências calculadas para cada país.
        start_year: primeiro ano do período.
        end_year: último ano do período.
        countries: códigos dos países selecionados.

    Retorna:
        Figura Plotly do mapa coroplético.
    """


   # escala de cores de -máximo a +máximo, assim a cor neutra fica mesmo no 0
    # o 0.001 é um valor empírico pequeno, só para a escala nunca ficar com largura 0

    color_limit = max(
        trends["Trend"].abs().max(),
        0.001
    )


   # Criar o mapa principal

    fig = px.choropleth(
        
        trends,
        locations="Code",
        # liga pelo Code que criámos, não pelos nomes
        locationmode="ISO-3",
        color="Trend",

        hover_name="Country name",
        # Configurar a informação adicional do tooltip.
        hover_data={
            "Trend": ":.4f", 
            "Observations": True,   # Apresentar o número de observações utilizadas.
            "Code": False   # Ocultar o código do país.
        },

        # vermelho é a felicidade a descer e azul é a felicidade a subir
        color_continuous_scale="RdBu",

        # Manter o zero no centro da escala cromática.
        range_color=(-color_limit, color_limit),

        
        labels={
            "Trend": "Pontos de felicidade por ano",
            "Observations": "Observações"
        },

       
        title=(
            "Distribuição geográfica das tendências "
            f"da felicidade ({start_year}–{end_year})"
        )
    )

    # o selector=0 só mexe na primeira camada, para não apagar os contornos verdes da segunda

    fig.update_traces(

        # Utilizar contornos cinzentos claros.
        marker_line_color="lightgray",

        # Espessura dos contornos em píxeis.
        marker_line_width=0.5,
        selector=0
    )


    

    # os países selecionados no dashboard (no mapa estático não há nenhum)

    highlighted = trends[
        trends["Code"].isin(countries)
    ]

   

    if not highlighted.empty:
 # segunda camada só com os países selecionados, por cima do mapa, para ficarem com um contorno verde
        fig.add_trace(
            go.Choropleth(

                # Localização dos países selecionados.
                locations=highlighted["Code"],

                # Utilizar códigos ISO de três letras.
                locationmode="ISO-3",

                # Manter os valores originais das tendências.
                z=highlighted["Trend"],

                
                coloraxis="coloraxis",# usa a mesma escala de cores da primeira camada, para as cores não mudarem

                # o verde e a largura 2.5 são valores empíricos, para se verem bem ao lado do contorno fino (0.5) dos outros países
                marker_line_color="#00E600",
                marker_line_width=2.5,

                # sem segunda barra de cores nem segundo hover, a primeira camada já tem os dois
                showscale=False,
                hoverinfo="skip"
            )
        )


   

    fig.update_geos(

        # Apresentar o mapa à escala mundial.
        scope="world",

        # Utilizar a projeção Natural Earth.
        projection_type="natural earth",

        # Definir a ampliação inicial do mapa.
        projection_scale=1,

        # Ocultar a moldura exterior.
        showframe=False,

        # Apresentar as linhas costeiras.
        showcoastlines=True,
        coastlinecolor="lightgray",
        coastlinewidth=0.5,

        # Apresentar as fronteiras dos países.
        showcountries=True,
        countrycolor="lightgray",
        countrywidth=0.5,

        # Representar as superfícies terrestres.
        # Os países sem tendência calculada ficam a cinzento.
        showland=True,
        landcolor="#F0F0F0",

        # Definir a cor de fundo do mapa.
        bgcolor="white"
    )


    # altura e margens são valores empíricos, para o mapa ficar bem dentro do dashboard mais abaixo
    fig.update_layout(

        # Ajustar automaticamente a largura disponível.
        autosize=True,

        # Altura do mapa em píxeis.
        height=550,

        # Margens exteriores do gráfico.
        # l: esquerda, r: direita,
        # t: superior, b: inferior.
        margin=dict(l=10,r=10,t=60,b=10)
    )
    return fig

# ----------------------------------------
# Q1 — Criar o gráfico temporal
# ----------------------------------------

def create_happiness_timeline(
    df_Q1,
    start_year,
    end_year,
    countries
):
    """
    Representar a evolução temporal da felicidade
    dos países selecionados.

    Parâmetros:
        df_Q1: dados preparados para a Q1.
        start_year: primeiro ano do período.
        end_year: último ano do período.
        countries: códigos dos países selecionados.

    Retorna:
        Figura Plotly com as séries temporais.
    """


    selected_data = df_Q1[
        df_Q1["year"].between(start_year, end_year)
        & df_Q1["Code"].isin(countries)
    ]

    # uma linha por ano e uma coluna por país, o reindex mantém todos os anos e países escolhidos mesmo sem dados,
    # assim os anos sem valor ficam como falhas na linha e não desaparecem

    temporal_data = selected_data.pivot(
        index="year",
        columns="Code",
        values="Ladder score"
    ).reindex(
        # Incluir todos os anos do período selecionado.
        index=range(start_year, end_year + 1),
        # Manter todos os países selecionados.
        columns=list(countries)
    )



    #  Criar as séries temporais individuais


    fig = go.Figure()

    # Criar uma linha independente para cada país.

    for code in temporal_data.columns:

        country_names = df_Q1.loc[
            df_Q1["Code"] == code,
            "Country name"
        ].dropna()

        # o df_Q1 está ordenado por ano, por isso o iloc[-1] é o nome mais recente (ou o código se não houver nome)
        name = (
            country_names.iloc[-1]
            if not country_names.empty
            else code
        )

        fig.add_trace(
            go.Scatter(

                x=temporal_data.index,
                y=temporal_data[code],
                # Utilizar linhas e pontos.Os pontos representam observações individuais.
                mode="lines+markers",
                name=name,
               # os anos sem dados ficam como falhas, o plotly não as liga
                connectgaps=False
            )
        )



    #  Calcular a média dos países selecionados



    if len(countries) > 0:

        fig.add_trace(
            go.Scatter(
                x=temporal_data.index,
                # o skipna=False só dá média nos anos em que todos os países selecionados têm valor,
                # senão a média mudava só porque um país não tem dados nesse ano
                y=temporal_data.mean(
                    axis=1,skipna=False
                ),
                mode="lines",
                name="Média dos países selecionados",
                line=dict(color="black",dash="dash"),
                # Preservar as falhas na série temporal.
                connectgaps=False
            )
        )



    #  Configurar os eixos e a interação

    fig.update_layout(

        title=(
            "Padrões temporais da felicidade "
            "dos países selecionados"
        ),
        xaxis_title="Ano",
        yaxis_title="Pontuação de felicidade",
        height=450,
        hovermode="x unified"   #ao passar o rato mostra todos os países desse ano ao mesmo tempo
    )

   # 0 a 10 é a escala toda da felicidade, fixa para podermos comparar seleções diferentes

    fig.update_yaxes(
        range=[0, 10]
    )

    return fig

# ----------------------------------------
# Q2 — Relação entre o PIB per capita e a felicidade
# ----------------------------------------

def prepare_data_Q2(happiness, gdp_per_capita):
    """
    Preparar os dados da felicidade e do PIB per capita
    para a análise da Q2 entre 2011 e 2023.
    """

    # a Q2 só precisa da felicidade e do PIB, por isso não usa o combined_datasets, que também exige as horas de trabalho e deixava de fora países

    df_Q2 = pd.merge(
        happiness[
            ["Country name", "Code", "year", "Ladder score"]
        ].dropna(subset=["Code", "year"]),

        gdp_per_capita.rename(
            columns={"Country Code": "Code"}
        )[["Code", "year", "gdp_per_capita"]].dropna(
            subset=["Code", "year"]
        ),

        on=["Code", "year"],
        how="inner",
        validate="one_to_one"
    )

    # Limitar a análise ao período comum com os dados das horas de trabalho.

    valid_data_Q2 = df_Q2[
        df_Q2["year"].between(2011, 2023)
    ].dropna(
        subset=["gdp_per_capita", "Ladder score"]
    ).copy()

    # o PIB tem de ser maior que 0 porque a seguir usamos escalas logarítmicas e o log não existe para 0

    valid_data_Q2 = valid_data_Q2[
        valid_data_Q2["gdp_per_capita"] > 0
    ].copy()

    return valid_data_Q2


def calculate_q2_group_slopes(valid_data_Q2, year):
    """Estimate happiness change for a tenfold GDP increase by GDP tercile."""
    data = valid_data_Q2[valid_data_Q2["year"] == year].copy()
    if len(data) < 6:
        raise ValueError("São necessários pelo menos seis países para comparar os grupos de PIB.")
    data["grupo_pib"] = pd.qcut(
        data["gdp_per_capita"],
        q=3,
        labels=["PIB baixo", "PIB médio", "PIB alto"]
    )
    data["log10_gdp"] = np.log10(data["gdp_per_capita"])
    rows = []
    for group, group_data in data.groupby("grupo_pib", observed=True):
        if len(group_data) < 2:
            continue
        slope = np.polyfit(
            group_data["log10_gdp"],
            group_data["Ladder score"],
            1
        )[0]
        rows.append({
            "Grupo de PIB": group,
            "Países": len(group_data),
            "Pontos por aumento de 10x no PIB": slope
        })
    return pd.DataFrame(rows).round({
        "Pontos por aumento de 10x no PIB": 2
    })

# ----------------------------------------
# Q2 — Criar o gráfico de dispersão
# ----------------------------------------

def create_scatter_Q2(valid_data_Q2, year, countries=()):
    """
    Representar a relação entre o PIB per capita e a felicidade
    e destacar os países selecionados nos controlos globais.
    """

    # versão final, a B (PIB em escala linear), os motivos estão nas notas da Q2

    # Selecionar os dados correspondentes ao ano escolhido.

    valid_data_Q2 = valid_data_Q2[
        valid_data_Q2["year"] == year
    ]

    fig = px.scatter(
        valid_data_Q2,

        x="gdp_per_capita",
        y="Ladder score",

        log_x=False,

        # Curva de tendência suave calculada com todos os países.
        trendline="lowess",

        hover_name="Country name",

        labels={
            "gdp_per_capita": "PIB per capita (US$)",
            "Ladder score": "Pontuação de felicidade"
        },

        title=f"Relação entre o PIB per capita e a felicidade ({year})"
    )

    # Identificar os países selecionados nos controlos globais.

    highlighted = valid_data_Q2[
        valid_data_Q2["Code"].isin(countries)
    ]

    # Destacar os países selecionados sem alterar
    # os dados utilizados no cálculo da curva LOWESS.

    if not highlighted.empty:

        fig.add_trace(
            go.Scatter(

                x=highlighted["gdp_per_capita"],
                y=highlighted["Ladder score"],

                mode="markers",

                # Apresentar os nomes dos países no tooltip.
                text=highlighted["Country name"],

                name="Países selecionados",

                # Utilizar a mesma cor de destaque da Q1.
                marker=dict(
                    color="#00E600",
                    size=12
                ),

                hovertemplate=(
                    "<b>%{text}</b><br>"
                    "PIB per capita: %{x:,.0f} US$<br>"
                    "Felicidade: %{y:.2f}"
                    "<extra></extra>"
                )
            )
        )

    # Manter a escala original da felicidade.
    fig.update_yaxes(range=[0, 10])

    fig.update_layout(
        height=500,
        margin=dict(l=10, r=10, t=60, b=10)
    )

    return fig


# ============================================================
# Q3 — Horas de trabalho e felicidade
# ============================================================

Q3_GROUP_ORDER = ["PIB baixo", "PIB médio", "PIB alto"]
Q4_PROFILE_COLUMNS = [
    "log_gdp_norm",
    "working_hours_norm",
    "ladder_score_norm"
]


def prepare_data_Q3(combined_datasets):
    """Preparar os dados comuns às análises Q3 e Q4."""
    columns = [
        "Country name",
        "Code",
        "year",
        "Working hours per worker",
        "Ladder score",
        "gdp_per_capita",
        "World region according to OWID"
    ]
    valid_data = combined_datasets[columns].dropna().copy()
    valid_data = valid_data[
        (valid_data["Working hours per worker"] > 0)
        & (valid_data["Ladder score"] > 0)
        & (valid_data["gdp_per_capita"] > 0)
    ].copy()
    valid_data["log_gdp"] = np.log10(valid_data["gdp_per_capita"])

    country_gdp = (
        valid_data.groupby("Country name")["gdp_per_capita"]
        .median()
        .reset_index()
    )
    if len(country_gdp) < len(Q3_GROUP_ORDER):
        raise ValueError("A Q3 precisa de pelo menos três países válidos.")
    country_gdp["GDP_group"] = pd.qcut(
        country_gdp["gdp_per_capita"],
        q=3,
        labels=Q3_GROUP_ORDER
    )
    valid_data = valid_data.merge(
        country_gdp[["Country name", "GDP_group"]],
        on="Country name",
        validate="many_to_one"
    )
    return valid_data


def calculate_q3_partial_correlation(data):
    """Correlate residual hours and happiness after linear GDP adjustment."""
    if len(data) < 2:
        raise ValueError("São necessários pelo menos dois países para calcular a correlação.")
    log_gdp = data["log_gdp"]
    happiness_fit = np.polyfit(log_gdp, data["Ladder score"], 1)
    hours_fit = np.polyfit(log_gdp, data["Working hours per worker"], 1)
    happiness_residuals = data["Ladder score"] - np.polyval(
        happiness_fit, log_gdp
    )
    hours_residuals = data["Working hours per worker"] - np.polyval(
        hours_fit, log_gdp
    )
    r_partial = hours_residuals.corr(happiness_residuals)
    return hours_residuals, happiness_residuals, r_partial


def calculate_q3_statistics(data):
    """Test the Q3 partial association with and without continent controls."""
    columns = [
        "Working hours per worker",
        "Ladder score",
        "log_gdp",
        "World region according to OWID"
    ]
    valid = data[columns].dropna().copy()
    if len(valid) < 5:
        raise ValueError("São necessários pelo menos cinco países para a análise inferencial da Q3.")

    reduced_features = sm.add_constant(valid[["log_gdp", "Ladder score"]])
    reduced_model = sm.OLS(
        valid["Working hours per worker"],
        reduced_features
    ).fit()

    region_dummies = pd.get_dummies(
        valid["World region according to OWID"],
        prefix="continente",
        drop_first=True,
        dtype=float
    )
    full_features = sm.add_constant(pd.concat(
        [valid[["log_gdp", "Ladder score"]], region_dummies],
        axis=1
    ))
    full_model = sm.OLS(
        valid["Working hours per worker"],
        full_features
    ).fit()
    continent_f, continent_p, _ = full_model.compare_f_test(reduced_model)
    _, _, partial_r = calculate_q3_partial_correlation(valid)
    return {
        "n": len(valid),
        "partial_r": partial_r,
        "partial_p": reduced_model.pvalues["Ladder score"],
        "continent_adjusted_beta": full_model.params["Ladder score"],
        "continent_adjusted_p": full_model.pvalues["Ladder score"],
        "continent_f": continent_f,
        "continent_p": continent_p,
        "continents": valid["World region according to OWID"].nunique()
    }


def create_scatter_Q3(valid_data_Q3, year, countries=()):
    data = valid_data_Q3[valid_data_Q3["year"] == year]
    r = data["Working hours per worker"].corr(data["Ladder score"])
    fig = px.scatter(
        data,
        x="Working hours per worker",
        y="Ladder score",
        color="log_gdp",
        color_continuous_scale="Blues",
        hover_name="Country name",
        hover_data={"gdp_per_capita": ":,.0f", "log_gdp": False},
        labels={
            "Working hours per worker": "Horas de trabalho por trabalhador (horas/ano)",
            "Ladder score": "Pontuação de felicidade (0 a 10)",
            "log_gdp": "log10 do PIB per capita",
            "gdp_per_capita": "PIB per capita (US$)"
        },
        title=(
            f"Horas de trabalho e felicidade em {year} "
            f"(r = {r:.3f})"
        )
    )
    fig.update_traces(
        marker=dict(line=dict(color="white", width=0.6)),
        selector={"type": "scatter", "mode": "markers"}
    )
    highlighted = data[data["Code"].isin(countries)]
    if not highlighted.empty:
        fig.add_trace(go.Scatter(
            x=highlighted["Working hours per worker"],
            y=highlighted["Ladder score"],
            mode="markers",
            text=highlighted["Country name"],
            name="Países selecionados",
            marker=dict(color="#00E600", size=12, line=dict(color="black", width=1)),
            hovertemplate=(
                "<b>%{text}</b><br>Horas: %{x:,.0f}<br>"
                "Felicidade: %{y:.2f}<extra></extra>"
            )
        ))
    fig.update_yaxes(range=[0, 10])
    fig.update_layout(
        height=500,
        margin=dict(l=10, r=80, t=100, b=20),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0
        )
    )
    return fig


def create_scatter_Q3_groups(valid_data_Q3, year, countries=()):
    data = valid_data_Q3[valid_data_Q3["year"] == year]
    fig = make_subplots(
        rows=1,
        cols=3,
        subplot_titles=Q3_GROUP_ORDER,
        shared_xaxes=True,
        shared_yaxes=True
    )
    for column, group_name in enumerate(Q3_GROUP_ORDER, start=1):
        group_data = data[data["GDP_group"] == group_name]
        r = group_data["Working hours per worker"].corr(
            group_data["Ladder score"]
        )
        fig.add_trace(go.Scatter(
            x=group_data["Working hours per worker"],
            y=group_data["Ladder score"],
            mode="markers",
            text=group_data["Country name"],
            name=group_name,
            showlegend=False,
            marker=dict(color="#4C78A8", size=8, opacity=0.8),
            hovertemplate=(
                "<b>%{text}</b><br>Horas: %{x:,.0f}<br>"
                "Felicidade: %{y:.2f}<extra></extra>"
            )
        ), row=1, col=column)
        highlighted = group_data[group_data["Code"].isin(countries)]
        if not highlighted.empty:
            fig.add_trace(go.Scatter(
                x=highlighted["Working hours per worker"],
                y=highlighted["Ladder score"],
                mode="markers",
                text=highlighted["Country name"],
                name="Países selecionados",
                showlegend=(column == 1),
                marker=dict(
                    color="#00E600",
                    size=12,
                    line=dict(color="black", width=1)
                ),
                hovertemplate=(
                    "<b>%{text}</b><br>Horas: %{x:,.0f}<br>"
                    "Felicidade: %{y:.2f}<extra></extra>"
                )
            ), row=1, col=column)
        fig.layout.annotations[column - 1].text = (
            f"{group_name}: {len(group_data)} países, r = {r:.3f}"
        )
    fig.update_xaxes(matches="x")
    fig.update_yaxes(title_text=None, range=[0, 10])
    fig.update_layout(
        title=f"Horas de trabalho e felicidade por grupo de PIB em {year}",
        height=500,
        margin=dict(l=90, r=25, t=85, b=80)
    )
    fig.add_annotation(
        x=0.5,
        y=-0.18,
        xref="paper",
        yref="paper",
        text="Horas de trabalho por trabalhador (horas/ano)",
        showarrow=False
    )
    fig.add_annotation(
        x=-0.09,
        y=0.5,
        xref="paper",
        yref="paper",
        text="Pontuação de felicidade (0 a 10)",
        textangle=-90,
        showarrow=False
    )
    return fig


def create_partial_correlation_Q3(valid_data_Q3, year, countries=()):
    data = valid_data_Q3[
        valid_data_Q3["year"] == year
    ].copy()
    hours_residuals, happiness_residuals, r_partial = (
        calculate_q3_partial_correlation(data)
    )
    data["hours_residuals"] = hours_residuals
    data["happiness_residuals"] = happiness_residuals

    fig = px.scatter(
        data,
        x="hours_residuals",
        y="happiness_residuals",
        hover_name="Country name",
        labels={
            "hours_residuals": "Resíduos das horas de trabalho",
            "happiness_residuals": "Resíduos da felicidade"
        },
        title=(
            f"Relação sem o efeito do PIB em {year} "
            f"(r parcial = {r_partial:.3f})"
        )
    )
    highlighted = data[data["Code"].isin(countries)]
    if not highlighted.empty:
        fig.add_trace(go.Scatter(
            x=highlighted["hours_residuals"],
            y=highlighted["happiness_residuals"],
            mode="markers+text",
            text=highlighted["Country name"],
            textposition="top center",
            name="Países selecionados",
            marker=dict(color="#00E600", size=12, line=dict(color="black", width=1)),
            hovertemplate=(
                "<b>%{text}</b><br>Horas residuais: %{x:.2f}<br>"
                "Felicidade residual: %{y:.2f}<extra></extra>"
            )
        ))
    fig.add_hline(y=0, line_color="gray", line_width=1)
    fig.add_vline(x=0, line_color="gray", line_width=1)
    fig.update_layout(height=500)
    return fig


def create_correlation_trend_Q3(valid_data_Q3):
    years = sorted(valid_data_Q3["year"].unique())
    years_per_country = valid_data_Q3.groupby("Code")["year"].nunique()
    common_codes = years_per_country[
        years_per_country == len(years)
    ].index
    common_data = valid_data_Q3[
        valid_data_Q3["Code"].isin(common_codes)
    ]

    rows = []
    for year in years:
        data_year = common_data[common_data["year"] == year]
        hours_residuals, happiness_residuals, r_partial = (
            calculate_q3_partial_correlation(data_year)
        )
        rows.append({
            "year": year,
            "r": data_year["Working hours per worker"].corr(
                data_year["Ladder score"]
            ),
            "r_partial": r_partial
        })

    correlations = (
        pd.DataFrame(rows)
        .set_index("year")
        .reindex(range(min(years), max(years) + 1))
    )
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=correlations.index,
        y=correlations["r"],
        mode="lines+markers",
        name="Sem controlo do PIB"
    ))
    fig.add_trace(go.Scatter(
        x=correlations.index,
        y=correlations["r_partial"],
        mode="lines+markers",
        name="Com controlo do PIB"
    ))
    fig.add_hline(y=0, line_color="gray", line_width=1)
    fig.update_layout(
        title=(
            "Correlação entre horas de trabalho e felicidade "
            "(mesmos países em todos os anos)"
        ),
        xaxis_title="Ano",
        yaxis_title="r de Pearson",
        height=450,
        hovermode="x unified"
    )
    return fig


# ============================================================
# Q4 — Perfis de países
# ============================================================

def cluster_countries(data, k=4, year=None, seed=42):
    """Cluster countries on standardized log GDP, working hours, and happiness.

    With k=4, labels are ordered by median GDP so the dashboard's group
    names remain consistent across runs. Other k values keep raw labels.
    """
    if year is None:
        year = data["year"].max()
    features = [
        "gdp_per_capita",
        "Working hours per worker",
        "Ladder score"
    ]
    countries = data[data["year"] == year].dropna(
        subset=features
    ).copy()
    countries = countries[countries["gdp_per_capita"] > 0].copy()
    if len(countries) < k:
        raise ValueError(f"A Q4 precisa de pelo menos {k} países válidos.")
    countries["log_gdp"] = np.log10(countries["gdp_per_capita"])
    scaled_features = countries[
        ["log_gdp", "Working hours per worker", "Ladder score"]
    ]
    countries[Q4_PROFILE_COLUMNS] = StandardScaler().fit_transform(
        scaled_features
    )
    model = KMeans(n_clusters=k, n_init=10, random_state=seed)
    countries["cluster"] = model.fit_predict(
        countries[Q4_PROFILE_COLUMNS]
    )

    if k == 4:
        gdp_order = (
            countries.groupby("cluster")["gdp_per_capita"]
            .median()
            .sort_values()
            .index
        )
        group_names = {
            cluster: f"Grupo {position}"
            for position, cluster in enumerate(gdp_order, start=1)
        }
        countries["cluster"] = countries["cluster"].map(group_names)
        countries["cluster"] = pd.Categorical(
            countries["cluster"],
            categories=[f"Grupo {i}" for i in range(1, 5)],
            ordered=True
        )

    summary = countries.groupby("cluster", observed=True).agg(
        países=("Country name", "count"),
        pib_per_capita_mediano=("gdp_per_capita", "median"),
        média_horas_trabalho=("Working hours per worker", "mean"),
        média_felicidade=("Ladder score", "mean")
    ).round(1)
    return countries, summary


def calculate_cluster_stability(
    data,
    year=None,
    reference_seed=42,
    seeds=(0, 1, 7, 21, 100)
):
    """Compare k=4 assignments across seeds using adjusted Rand index."""
    reference, _ = cluster_countries(
        data,
        k=4,
        year=year,
        seed=reference_seed
    )
    reference_labels = reference.set_index("Code")["cluster"]
    rows = []
    for seed in seeds:
        candidate, _ = cluster_countries(
            data,
            k=4,
            year=year,
            seed=seed
        )
        candidate_labels = candidate.set_index("Code")["cluster"]
        common_codes = reference_labels.index.intersection(
            candidate_labels.index
        )
        rows.append({
            "Seed": seed,
            "ARI vs. seed 42": adjusted_rand_score(
                reference_labels.loc[common_codes],
                candidate_labels.loc[common_codes]
            )
        })
    return pd.DataFrame(rows)


def prepare_cluster_profiles(groups_Q4, summary_Q4):
    """Calcular os perfis normalizados e os tamanhos dos grupos da Q4."""
    profiles = groups_Q4.groupby(
        "cluster", observed=True
    )[Q4_PROFILE_COLUMNS].mean()
    profiles.columns = [
        "PIB per capita (log)",
        "Horas de trabalho",
        "Felicidade"
    ]
    profiles.index = [
        f"{group} ({int(summary_Q4.loc[group, 'países'])} países)"
        for group in profiles.index
    ]
    return profiles


def create_cluster_scatter(groups_Q4, year, countries=()):
    fig = px.scatter(
        groups_Q4.sort_values("cluster"),
        x="Working hours per worker",
        y="Ladder score",
        color="cluster",
        hover_name="Country name",
        hover_data={"gdp_per_capita": ":,.0f"},
        labels={
            "Working hours per worker": "Horas de trabalho por trabalhador (horas/ano)",
            "Ladder score": "Pontuação de felicidade (0 a 10)",
            "gdp_per_capita": "PIB per capita (US$)",
            "cluster": "Grupo"
        },
        title=f"Perfis de países em {year} (k = 4)"
    )
    fig.update_traces(marker_size=9)
    highlighted = groups_Q4[groups_Q4["Code"].isin(countries)]
    if not highlighted.empty:
        fig.add_trace(go.Scatter(
            x=highlighted["Working hours per worker"],
            y=highlighted["Ladder score"],
            mode="markers",
            text=highlighted["Country name"],
            name="Países selecionados",
            marker=dict(
                color="#00E600",
                size=13,
                line=dict(color="black", width=1)
            ),
            hovertemplate=(
                "<b>%{text}</b><br>Horas: %{x:,.0f}<br>"
                "Felicidade: %{y:.2f}<extra></extra>"
            )
        ))
    fig.update_yaxes(range=[0, 10])
    fig.update_layout(height=500)
    return fig


def create_cluster_profiles(groups_Q4, summary_Q4, year):
    profiles = prepare_cluster_profiles(groups_Q4, summary_Q4).iloc[::-1]
    fig = go.Figure(go.Heatmap(
        z=profiles.values,
        x=profiles.columns,
        y=profiles.index,
        colorscale="RdBu_r",
        zmin=-1.5,
        zmax=1.5,
        zmid=0,
        text=np.round(profiles.values, 2),
        texttemplate="%{text:.2f}",
        colorbar=dict(title="Desvios padrão")
    ))
    fig.update_layout(
        title=f"Perfil médio de cada grupo em {year}",
        height=350
    )
    fig.update_yaxes(autorange="reversed")
    return fig


# ============================================================
# Q5 — Portugal em perspetiva
# ============================================================

Q5_METRICS = [
    "Ladder score",
    "gdp_index",
    "Working hours per worker"
]
Q5_REGION_COLORS = {
    "África": "brown",
    "Ásia": "green",
    "Europa": "blue",
    "América do Norte": "purple",
    "Oceânia": "cyan",
    "América do Sul": "olive"
}


def q5_labels(first_year):
    return [
        "Pontuação de felicidade (0 a 10)",
        f"PIB per capita PPC real (índice, {first_year} = 100)",
        "Horas de trabalho por trabalhador (horas/ano)"
    ]


def prepare_q5_analysis_data(combined_datasets):
    """Prepare Q5 data using constant-2021 PPP GDP and a balanced cohort.

    A country is retained in the trend cohort only when happiness, working
    hours, and PPP GDP are available in every observed year.
    """
    columns = [
        "Country name",
        "Code",
        "year",
        "Ladder score",
        "lowerwhisker",
        "upperwhisker",
        "gdp_per_capita_ppp",
        "Working hours per worker",
        "World region according to OWID"
    ]
    data = combined_datasets[columns].copy()
    data = data.rename(
        columns={"World region according to OWID": "region"}
    )
    data["region"] = data["region"].replace({
        "Africa": "África",
        "Asia": "Ásia",
        "Europe": "Europa",
        "North America": "América do Norte",
        "Oceania": "Oceânia",
        "South America": "América do Sul"
    })
    first_whisker_year = data.dropna(
        subset=["lowerwhisker", "upperwhisker"]
    )["year"].min()
    data = data.dropna(subset=[
        "Code",
        "year",
        "Ladder score",
        "gdp_per_capita_ppp",
        "Working hours per worker"
    ])
    data = data[
        (data["Working hours per worker"] > 0)
        & (data["Ladder score"] > 0)
        & (data["gdp_per_capita_ppp"] > 0)
    ].copy()

    number_of_years = data["year"].nunique()
    years_per_country = data.groupby("Country name")["year"].nunique()
    balanced = data[
        data["Country name"].isin(years_per_country[
            years_per_country == number_of_years
        ].index)
    ].copy()
    first_year = balanced["year"].min()
    base_gdp = (
        balanced[balanced["year"] == first_year][
            ["Country name", "gdp_per_capita_ppp"]
        ]
        .rename(columns={"gdp_per_capita_ppp": "gdp_ppp_first_year"})
    )
    balanced = balanced.merge(
        base_gdp,
        on="Country name",
        validate="many_to_one"
    )
    balanced["gdp_index"] = (
        balanced["gdp_per_capita_ppp"]
        / balanced["gdp_ppp_first_year"]
        * 100
    )
    return data, balanced, first_whisker_year


def prepare_data_Q5(combined_datasets):
    """Preparar os países com cobertura anual completa para a Q5."""
    _, balanced, _ = prepare_q5_analysis_data(combined_datasets)
    return balanced


def prepare_q5_trend_series(data_Q5):
    """Calculate annual Portugal, Spain, Europe, and world Q5 series.

    Europe and world statistics use the same complete-country cohort in
    every year so their medians do not change just because coverage changes.
    """
    years = list(
        range(int(data_Q5["year"].min()), int(data_Q5["year"].max()) + 1)
    )
    portugal = data_Q5[data_Q5["Country name"] == "Portugal"]
    spain = data_Q5[data_Q5["Country name"] == "Spain"]
    others = data_Q5[data_Q5["Country name"] != "Portugal"]
    europe = others[others["region"] == "Europa"]
    return {
        "years": years,
        "portugal": portugal,
        "spain": spain,
        "others": others,
        "europe": europe,
        "portugal_by_year": portugal.set_index("year")[Q5_METRICS].reindex(years),
        "spain_by_year": spain.set_index("year")[Q5_METRICS].reindex(years),
        "europe_median": europe.groupby("year")[Q5_METRICS].median().reindex(years),
        "europe_p25": europe.groupby("year")[Q5_METRICS].quantile(0.25).reindex(years),
        "europe_p75": europe.groupby("year")[Q5_METRICS].quantile(0.75).reindex(years),
        "world_median": others.groupby("year")[Q5_METRICS].median().reindex(years),
        "europe_count": europe["Country name"].nunique(),
        "world_count": others["Country name"].nunique()
    }


def prepare_q5_slope_data(data_Q5):
    """Calculate continental medians for the first and last Q5 years."""
    first_year = data_Q5["year"].min()
    last_year = data_Q5["year"].max()
    others = data_Q5[data_Q5["Country name"] != "Portugal"]
    first_and_last = others[others["year"].isin([first_year, last_year])]
    regions = (
        first_and_last.groupby(["region", "year"])[Q5_METRICS]
        .median()
        .reset_index()
    )
    portugal = data_Q5[
        (data_Q5["Country name"] == "Portugal")
        & data_Q5["year"].isin([first_year, last_year])
    ]
    region_counts = others.groupby("region")["Country name"].nunique()
    return first_year, last_year, regions, portugal, region_counts


def create_q5_trends(data_Q5, countries=()):
    series = prepare_q5_trend_series(data_Q5)
    years = series["years"]
    portugal = series["portugal"]
    spain = series["spain"]
    europe_median = series["europe_median"]
    europe_p25 = series["europe_p25"]
    europe_p75 = series["europe_p75"]
    world_median = series["world_median"]
    europe_count = series["europe_count"]
    world_count = series["world_count"]
    labels = q5_labels(years[0])

    fig = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        subplot_titles=labels,
        vertical_spacing=0.12
    )
    selected_codes = sorted({
        code for code in countries
        if code not in portugal["Code"].values
        and code not in spain["Code"].values
    })
    selected_data = data_Q5[data_Q5["Code"].isin(selected_codes)]

    for row, metric in enumerate(Q5_METRICS, start=1):
        band_segment = []
        valid_band_years = [
            year for year in years
            if pd.notna(europe_p25[metric].loc[year])
            and pd.notna(europe_p75[metric].loc[year])
        ]
        band_segments = []
        for year in valid_band_years:
            if band_segment and year != band_segment[-1] + 1:
                band_segments.append(band_segment)
                band_segment = []
            band_segment.append(year)
        if band_segment:
            band_segments.append(band_segment)
        for segment_index, segment in enumerate(band_segments):
            if len(segment) < 2:
                continue
            fig.add_trace(go.Scatter(
                x=segment,
                y=europe_p25[metric].loc[segment],
                mode="lines",
                line=dict(width=0),
                showlegend=False,
                hoverinfo="skip"
            ), row=row, col=1)
            fig.add_trace(go.Scatter(
                x=segment,
                y=europe_p75[metric].loc[segment],
                mode="lines",
                line=dict(width=0),
                fill="tonexty",
                fillcolor="rgba(76, 120, 168, 0.15)",
                name="Europa: 50% central",
                showlegend=(row == 1 and segment_index == 0)
            ), row=row, col=1)

        for frame, original_frame, name, color, width in [
            (series["portugal_by_year"], portugal, "Portugal", "red", 3),
            (series["spain_by_year"], spain, "Espanha", "orange", 2),
        ]:
            values = frame[metric]
            trace = go.Scatter(
                x=years,
                y=values,
                mode="lines+markers",
                name=name,
                legendgroup=name,
                line=dict(color=color, width=width),
                showlegend=(row == 1)
            )
            if metric == "Ladder score":
                whiskers = original_frame.set_index("year").reindex(years)
                trace.error_y = dict(
                    type="data",
                    symmetric=False,
                    array=(whiskers["upperwhisker"] - values).clip(lower=0),
                    arrayminus=(values - whiskers["lowerwhisker"]).clip(lower=0),
                    visible=True,
                    color="black",
                    thickness=1.5
                )
            fig.add_trace(trace, row=row, col=1)

        for frame, name, color in [
            (europe_median, f"Europa (mediana de {europe_count})", "blue"),
            (world_median, f"Mundo (mediana de {world_count})", "dimgray")
        ]:
            fig.add_trace(go.Scatter(
                x=years,
                y=frame[metric],
                mode="lines+markers",
                name=name,
                legendgroup=name,
                showlegend=(row == 1),
                line=dict(color=color)
            ), row=row, col=1)

        for selected_index, (_, selected) in enumerate(
            selected_data.groupby("Code", sort=True)
        ):
            country_name = selected["Country name"].iloc[0]
            palette = px.colors.qualitative.Dark24
            dashes = ["solid", "dash", "dot", "dashdot", "longdash", "longdashdot"]
            fig.add_trace(go.Scatter(
                x=years,
                y=selected.set_index("year")[metric].reindex(years),
                mode="lines+markers",
                name=country_name,
                legendgroup=country_name,
                showlegend=(row == 1),
                line=dict(
                    color=palette[selected_index % len(palette)],
                    dash=dashes[selected_index % len(dashes)],
                    width=2
                )
            ), row=row, col=1)

        fig.add_vline(
            x=2020,
            line_dash="dash",
            line_color="gray",
            row=row,
            col=1
        )
        fig.add_vrect(
            x0=2012,
            x1=2014,
            fillcolor="gray",
            opacity=0.1,
            line_width=0,
            row=row,
            col=1
        )
        fig.update_yaxes(title_text=labels[row - 1], row=row, col=1)

    fig.update_xaxes(title_text="Ano", tickmode="linear", dtick=1, row=3, col=1)
    fig.update_layout(
        title="Portugal, Espanha, Europa e Mundo ao longo do tempo",
        height=950,
        hovermode="x unified"
    )
    return fig


def create_q5_slope(data_Q5, countries=()):
    first_year, last_year, region_values, portugal, _ = prepare_q5_slope_data(
        data_Q5
    )
    selected_codes = sorted({
        code for code in countries
        if code not in data_Q5.loc[
            data_Q5["Country name"].isin(["Portugal", "Spain"]), "Code"
        ].values
    })
    selected_data = data_Q5[
        data_Q5["Code"].isin(selected_codes)
        & data_Q5["year"].isin([first_year, last_year])
    ]

    fig = make_subplots(
        rows=1,
        cols=3,
        subplot_titles=q5_labels(first_year)
    )
    for column, metric in enumerate(Q5_METRICS, start=1):
        for region, color in Q5_REGION_COLORS.items():
            values = region_values[region_values["region"] == region].set_index(
                "year"
            )[metric]
            if first_year not in values.index or last_year not in values.index:
                continue
            fig.add_trace(go.Scatter(
                x=[first_year, last_year],
                y=[values[first_year], values[last_year]],
                mode="lines+markers",
                name=region,
                legendgroup=region,
                showlegend=(column == 1),
                line=dict(color=color)
            ), row=1, col=column)

        portugal_values = portugal.set_index("year")[metric]
        fig.add_trace(go.Scatter(
            x=[first_year, last_year],
            y=[portugal_values.loc[first_year], portugal_values.loc[last_year]],
            mode="lines+markers",
            name="Portugal",
            legendgroup="Portugal",
            showlegend=(column == 1),
            line=dict(color="red", width=3)
        ), row=1, col=column)

        for selected_index, (_, selected) in enumerate(
            selected_data.groupby("Code", sort=True)
        ):
            if len(selected) != 2:
                continue
            country_name = selected["Country name"].iloc[0]
            values = selected.set_index("year")[metric]
            palette = px.colors.qualitative.Dark24
            dashes = ["solid", "dash", "dot", "dashdot", "longdash", "longdashdot"]
            fig.add_trace(go.Scatter(
                x=[first_year, last_year],
                y=[values.loc[first_year], values.loc[last_year]],
                mode="lines+markers",
                name=country_name,
                legendgroup=country_name,
                showlegend=(column == 1),
                line=dict(
                    color=palette[selected_index % len(palette)],
                    dash=dashes[selected_index % len(dashes)],
                    width=2
                )
            ), row=1, col=column)
        fig.update_xaxes(
            tickvals=[first_year, last_year],
            range=[first_year - 1, last_year + 1],
            row=1,
            col=column
        )
    fig.update_layout(
        title="Evolução por continente: primeiro e último ano",
        height=500
    )
    return fig


def create_q5_key_year_table(data_Q5):
    first_year = int(data_Q5["year"].min())
    last_year = int(data_Q5["year"].max())
    series = prepare_q5_trend_series(data_Q5)
    labels = q5_labels(first_year)
    key_years = list(dict.fromkeys(
        year for year in [first_year, 2019, 2020, last_year]
        if first_year <= year <= last_year
    ))
    rows = []
    for metric, label in zip(Q5_METRICS, labels):
        for year in key_years:
            row = {
                "Indicador": label,
                "Ano": year,
                "Portugal": series["portugal_by_year"].loc[year, metric],
                "Espanha": series["spain_by_year"].loc[year, metric],
                "Europa": series["europe_median"].loc[year, metric],
                "Mundo": series["world_median"].loc[year, metric]
            }
            rows.append(row)
    return pd.DataFrame(rows).round(2)
