"""Run with: python -m streamlit run app.py"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
# Importar as funções de preparação dos dados
# e de criação das visualizações.

from helpers import (
    load_data,
    prepare_happiness_data,
    calculate_happiness_trends,
    create_happiness_map,
    create_happiness_timeline,
    prepare_data_Q2,
    create_scatter_Q2
)


@st.cache_data
def cached_data():
    return load_data()


st.set_page_config(
    page_title="Trabalhar mais, ser mais feliz?",
    layout="wide"
)

(
    happiness,
    working_hours,
    gdp_per_capita,
    combined_datasets
) = cached_data()


# ========================================
# Preparação dos dados comuns
# ========================================

# Utilizar apenas o dataset da felicidade. Obter também os anos e as opções de seleção dos países.

@st.cache_data
def cached_happiness_data(happiness):
    return prepare_happiness_data(happiness)


happiness_data, happiness_years, global_country_options = (
    cached_happiness_data(happiness)
)

# ========================================
# Controlos globais do dashboard
# ========================================

# Repor os controlos globais para os valores iniciais.
def reset_global_selection():

    st.session_state["global_continent"] = "Todos os continentes"
    st.session_state["global_countries"] = []


# Limpar os países selecionados quando o continente muda.
def clear_global_countries():

    st.session_state["global_countries"] = []


with st.sidebar:

    st.header("Controlos globais")

    st.caption(
        "Selecione os países que pretende comparar "
        "nas diferentes visualizações."
    )

    # ----------------------------------------
    # Selecionar o continente
    # ----------------------------------------

    selected_continent = st.selectbox(

        # Designação do controlo.
        "Continente",

        # Permitir selecionar todos os continentes
        # ou um continente específico.
        options=[
            "Todos os continentes"
        ] + sorted(
            global_country_options["Continent"].unique().tolist()
        ),

        # Selecionar inicialmente todos os continentes.
        index=0,

        # Identificador único do controlo.
        key="global_continent",

        # Limpar a seleção anterior quando o continente muda.
        on_change=clear_global_countries
    )


    # ----------------------------------------
    # Filtrar as opções dos países
    # ----------------------------------------

    # Se todos os continentes estiverem selecionados,
    # manter a lista completa dos países.

    if selected_continent == "Todos os continentes":

        filtered_countries = global_country_options.copy()

    else:

        # Manter apenas os países do continente selecionado.

        filtered_countries = global_country_options[
            global_country_options["Continent"] == selected_continent
        ].copy()


    # Criar uma lista dos códigos de país disponíveis.
    # Os códigos são utilizados internamente para a seleção.

    country_codes = filtered_countries["Code"].tolist()


    # Criar um dicionário para apresentar os nomes dos países
    # em vez dos códigos no controlo de seleção.

    country_names = (
        filtered_countries
        .set_index("Code")["Country name"]
        .to_dict()
    )


    # ----------------------------------------
    # Selecionar vários países
    # ----------------------------------------

    selected_countries = st.multiselect(

        # Designação do controlo.
        "Países",

        # Utilizar os códigos como valores internos.
        options=country_codes,

        # Apresentar os nomes dos países ao utilizador.
        format_func=lambda code: country_names.get(code, code),

        # Identificador utilizado para guardar a seleção.
        key="global_countries",

        # Texto apresentado quando não existem seleções.
        placeholder="Selecione um ou mais países"
    )


    # ----------------------------------------
    # Repor a seleção global
    # ----------------------------------------

    st.button(
        "Repor seleção",
        key="reset_global_selection",
        on_click=reset_global_selection,
        width="stretch"
    )

    # Apresentar o número de países selecionados.

    st.caption(
        f"{len(selected_countries)} países selecionados."
    )

    st.divider()

    # Explicar o efeito da seleção nas visualizações.

    st.caption(
        "A seleção permite destacar os países sem alterar "
        "a população utilizada nas análises globais."
    )



# Page title
st.title("Trabalhar mais, ser mais feliz?")

st.caption(
    "Felicidade, riqueza e horas de trabalho "
    "nos países do mundo entre 2011 e 2023"
)

# ========================================
# Navegação entre as questões de investigação
# ========================================

tab_Q1, tab_Q2, tab_Q3, tab_Q4, tab_Q5 = st.tabs([
    "Q1 — Padrões geográficos",
    "Q2 — Riqueza e felicidade",
    "Q3 — Trabalho e felicidade",
    "Q4 — Perfis de países",
    "Q5 — Portugal em perspetiva"
])



# ============================================================
# Q1 — Padrões geográficos e temporais da felicidade
# ============================================================
with tab_Q1:

    st.divider()

    st.header(
        "Q1 — Padrões geográficos e temporais da felicidade"
    )

    # Apresentar a pergunta de investigação original do notebook.

    st.markdown(
        "**As alterações nos níveis de felicidade apresentam "
        "padrões de agrupamento geográfico, e os países da "
        "mesma região apresentam padrões temporais semelhantes?**"
    )

    # Explicar o objetivo das duas vistas complementares.

    st.caption(
        "Explore a distribuição geográfica das tendências "
        "da felicidade e compare a evolução temporal "
        "dos países selecionados."
    )



    # ----------------------------------------
    # Controlos interativos da Q1
    # ----------------------------------------

    # ----------------------------------------
    # Selecionar o intervalo temporal
    # ----------------------------------------

    period_Q1 = st.select_slider(

        # Designação do controlo.
        "Período de análise",

        # Utilizar apenas os anos disponíveis no dataset.
        options=happiness_years,

        # Selecionar inicialmente todo o período.
        value=(
            min(happiness_years),
            max(happiness_years)
        ),

        # Identificador único do controlo.
        key="q1_period"
    )

    # Separar os limites do intervalo temporal.

    start_year_Q1, end_year_Q1 = period_Q1

    # ----------------------------------------
    # Calcular as tendências da felicidade
    # ----------------------------------------

    # Calcular as tendências de todos os países
    # com dados suficientes no período selecionado.
    #
    # O continente e os países selecionados não limitam
    # a população do mapa, que mantém o contexto mundial.


    @st.cache_data
    def cached_trends_Q1(happiness_data, start_year, end_year):
        return calculate_happiness_trends(
            happiness_data,
            start_year,
            end_year
        )


    trends_Q1 = cached_trends_Q1(
        happiness_data,
        start_year_Q1,
        end_year_Q1
    )


    # Validar a existência de tendências

    if trends_Q1.empty:

        # acontece se o período for tão curto que nenhum país passa a regra dos 70% e dos 3 anos

        st.warning(
            "Dados insuficientes para o período selecionado. "
        )

    else:

        # só ficam os países selecionados que têm tendência neste período, assim o mapa e o gráfico de linhas mostram sempre os mesmos países

        selected_codes_Q1 = [
            code for code in selected_countries
            if code in trends_Q1["Code"].values
        ]

        # Identificar os países excluídos devido à cobertura temporal insuficiente.

        excluded_codes_Q1 = set(selected_countries) - set(selected_codes_Q1)

        # Informar o utilizador sobre os países excluídos.

        if excluded_codes_Q1:

            st.warning(
                "Países com observações insuficientes: "
                + ", ".join(
                    country_names.get(code, code)
                    for code in sorted(excluded_codes_Q1)
                )
            )


        # Vista espacial

        # Criar o mapa com as tendências calculadas
        # e destacar os países selecionados.

        # Apresentar o mapa no dashboard.

        st.plotly_chart(

            create_happiness_map(
                trends_Q1,
                start_year_Q1,
                end_year_Q1,
                selected_codes_Q1
            ),

            # Ajustar à largura disponível.
            width="stretch",

            # Identificador único da visualização.
            key="q1_map"
        )

        # Apresentar informação sobre a população analisada
        # e a interpretação da escala cromática.

        st.caption(
            f"{len(trends_Q1)} países com tendência calculada. "
            "Vermelho representa uma tendência decrescente, "
            "azul representa uma tendência crescente e "
            "cinzento representa áreas sem tendência calculada. "
            "A escala cromática ajusta-se ao período selecionado."
        )


        # Vista temporal

        # Criar o gráfico temporal apenas quando existem
        # países selecionados com dados suficientes.

        if selected_codes_Q1:

            # Apresentar o gráfico temporal.

            st.plotly_chart(

                create_happiness_timeline(
                    happiness_data,
                    start_year_Q1,
                    end_year_Q1,
                    selected_codes_Q1
                ),

                # Ajustar à largura disponível.
                width="stretch",

                # Identificador único da visualização.
                key="q1_timeline"
            )

            # Explicar as falhas e o cálculo da média.

            st.caption(
                "As falhas nas linhas representam anos sem dados. "
                "A média dos países selecionados é calculada "
                "apenas nos anos em que todos possuem observações."
            )

        else:

            # Orientar o utilizador quando ainda não existe
            # uma seleção válida de países.

            st.info(
                "Selecione um ou mais países para investigar "
                "os seus padrões temporais."
            )

# ============================================================
# Q2 — Relação entre o PIB per capita e a felicidade
# ============================================================
with tab_Q2:

    st.divider()

    st.header(
        "Q2 — Relação entre o PIB per capita e a felicidade"
    )

    # Apresentar a pergunta de investigação original do notebook.

    st.markdown(
        "**Os países mais ricos são mais felizes? "
        "Existe um nível de PIB per capita a partir do qual "
        "o aumento da riqueza deixa de estar associado a "
        "um aumento significativo da felicidade?**"
    )

    st.caption(
        "Explore a relação entre o PIB per capita e a felicidade "
        "e observe um possível padrão de retornos decrescentes."
    )


    # ----------------------------------------
    # Preparar os dados da Q2
    # ----------------------------------------

    # Guardar em cache os dados preparados para a Q2.

    @st.cache_data
    def cached_data_Q2(happiness, gdp_per_capita):
        return prepare_data_Q2(
            happiness,
            gdp_per_capita
        )


    valid_data_Q2 = cached_data_Q2(
        happiness,
        gdp_per_capita
    )


    # ----------------------------------------
    # Controlos interativos da Q2
    # ----------------------------------------

    # Obter os anos com dados válidos da felicidade e do PIB.

    years_Q2 = sorted(
        valid_data_Q2["year"].unique()
    )

    # Selecionar o ano de análise.

    year_Q2 = st.selectbox(

        # Designação do controlo.
        "Ano de análise",

        # Utilizar apenas os anos disponíveis.
        options=years_Q2,

        # Selecionar inicialmente o ano mais recente.
        index=len(years_Q2) - 1,

        # Identificador único do controlo.
        key="q2_year"
    )

    # ----------------------------------------
    # Apresentar o gráfico de dispersão
    # ----------------------------------------

    # Selecionar os dados do ano escolhido.

    year_data_Q2 = valid_data_Q2[
        valid_data_Q2["year"] == year_Q2
    ]

    if year_data_Q2.empty:

        st.warning(
            "Não existem dados válidos para o ano selecionado."
        )

    else:

        st.plotly_chart(

            create_scatter_Q2(
                valid_data_Q2,
                year_Q2,
                selected_countries
            ),

            # Ajustar à largura disponível.
            width="stretch",

            # Identificador único da visualização.
            key="q2_scatter"
        )

        st.caption(
            f"{year_data_Q2['Code'].nunique()} países analisados em {year_Q2}. "
            "A curva LOWESS representa a tendência global. "
            "Os países selecionados são destacados a verde."
        )












