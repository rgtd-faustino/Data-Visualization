"""Funções partilhadas de preparação dos dados e criação de gráficos
para o notebook e o dashboard do projeto."""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import country_converter as coco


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
        "Macedonia": "MKD",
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

    # Limitar o período de análise a 2011–2023, garantindo a coerência temporal entre as questões Q1 a Q5.
    df_Q1 = df_Q1[
        df_Q1["year"].between(2011, 2023)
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
    para a análise da Q2 em 2023.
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

    # 2023 como na Q3 e na Q4 (o último ano com horas de trabalho), mesmo que a felicidade e o PIB tenham dados de 2024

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

        title="Relação entre o PIB per capita e a felicidade ({year})"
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





