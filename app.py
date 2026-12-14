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
    summarize_q1_trends,
    create_happiness_map,
    create_happiness_timeline,
    prepare_data_Q2,
    calculate_q2_group_slopes,
    create_scatter_Q2,
    prepare_data_Q3,
    calculate_q3_statistics,
    create_scatter_Q3,
    create_scatter_Q3_groups,
    create_partial_correlation_Q3,
    create_correlation_trend_Q3,
    cluster_countries,
    create_cluster_scatter,
    create_cluster_profiles,
    calculate_cluster_stability,
    prepare_data_Q5,
    create_q5_trends,
    create_q5_slope,
    create_q5_key_year_table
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
    "a população utilizada nas análises globais. "
    "Cada pergunta utiliza as variáveis e os critérios de "
    "cobertura temporal adequados aos seus objetivos, "
    "evitando a exclusão desnecessária de dados. "
    "Por isso, alguns países selecionados podem não "
    "aparecer em determinadas visualizações."
    )   



# Page title
st.title("Trabalhar mais, ser mais feliz?")

st.caption(
    "Felicidade, riqueza e horas de trabalho "
    "nos países do mundo: Q1 2011–2024; Q2–Q5 2011–2023"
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
        "**A felicidade subiu ou desceu mais em certas zonas do mundo? "
        "E os países da mesma região evoluíram de forma parecida "
        "ao longo dos anos?**"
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
                "Países com observações insuficientes para calcular "
                "a tendência no período selecionado: "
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

        continent_summary, example_region, regional_examples = (
            summarize_q1_trends(
                trends_Q1,
                global_country_options,
                None if selected_continent == "Todos os continentes"
                else selected_continent
            )
        )
        st.subheader("Mediana das tendências por continente")
        st.dataframe(
            continent_summary,
            width="stretch",
            hide_index=True
        )
        if example_region is not None:
            median_row = continent_summary[
                continent_summary["Continent"] == example_region
            ].iloc[0]
            st.info(
                f"No período selecionado, {example_region} tem uma "
                f"mediana de {median_row['Mediana da tendência (pontos/ano)']:+.3f} "
                "pontos de felicidade por ano. "
                f"Exemplos próximos da mediana em {example_region}: "
                + ", ".join(
                    f"{row['País']} ({row['Tendência (pontos/ano)']:+.3f})"
                    for _, row in regional_examples.iterrows()
                )
                + ". A tendência linear resume o período e pode esconder "
                "oscilações anuais; só entram países com cobertura temporal "
                "suficiente."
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
        "**Os países mais ricos são mais felizes? Existe um nível de "
        "PIB per capita a partir do qual a felicidade quase não aumenta "
        "com a riqueza?**"
    )

    st.caption(
        "Explore a relação entre o PIB per capita e a felicidade "
        "e compare o aumento associado por cada multiplicação do PIB "
        "por dez."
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
        q2_slopes = calculate_q2_group_slopes(valid_data_Q2, year_Q2)
        if not q2_slopes.empty:
            poorest_slope = q2_slopes.iloc[0][
                "Pontos por aumento de 10x no PIB"
            ]
            richest_slope = q2_slopes.iloc[-1][
                "Pontos por aumento de 10x no PIB"
            ]
            st.info(
                f"Em {year_Q2}, a felicidade aumenta cerca de "
                f"{poorest_slope:.2f} pontos por cada aumento de dez vezes "
                f"no PIB dos países do tercil mais pobre e "
                f"{richest_slope:.2f} no mais rico. O achatamento da curva "
                "em dólares não significa que o retorno por aumento "
                "percentual seja necessariamente menor. São associações "
                "entre países, não efeitos causais."
            )
            st.dataframe(
                q2_slopes,
                width="stretch",
                hide_index=True
            )

# ============================================================
# Q3 — Relação entre horas de trabalho e felicidade
# ============================================================
with tab_Q3:

    st.divider()
    st.header("Q3 — Trabalho e felicidade")
    st.markdown(
        "**Os países onde se trabalha mais horas são menos felizes? "
        "Essa relação mantém-se quando comparamos só países com um PIB "
        "per capita parecido? E mudou entre 2011 e 2023?**"
    )

    @st.cache_data
    def cached_data_Q3(combined_datasets):
        return prepare_data_Q3(combined_datasets)

    valid_data_Q3 = cached_data_Q3(combined_datasets)
    years_Q3 = sorted(valid_data_Q3["year"].unique())

    year_Q3 = st.selectbox(
        "Ano de análise da Q3",
        options=years_Q3,
        index=len(years_Q3) - 1,
        key="q3_year"
    )

    st.plotly_chart(
        create_scatter_Q3(
            valid_data_Q3,
            year_Q3,
            selected_countries
        ),
        width="stretch",
        key="q3_scatter"
    )
    st.plotly_chart(
        create_scatter_Q3_groups(
            valid_data_Q3,
            year_Q3,
            selected_countries
        ),
        width="stretch",
        key="q3_gdp_groups"
    )
    st.plotly_chart(
        create_partial_correlation_Q3(
            valid_data_Q3,
            year_Q3,
            selected_countries
        ),
        width="stretch",
        key="q3_partial_correlation"
    )
    st.plotly_chart(
        create_correlation_trend_Q3(valid_data_Q3),
        width="stretch",
        key="q3_correlation_trend"
    )
    q3_statistics = calculate_q3_statistics(
        valid_data_Q3[valid_data_Q3["year"] == year_Q3]
    )
    st.caption(
        "Os três primeiros gráficos mostram o ano selecionado. "
        "A evolução anual compara os mesmos países com dados em todos "
        "os anos; o intervalo de 2013 fica vazio por não haver dados "
        "de felicidade nesse ano."
    )
    st.info(
        f"Em {year_Q3}, a correlação parcial controlando o logaritmo do PIB "
        f"é r = {q3_statistics['partial_r']:.3f} "
        f"(n = {q3_statistics['n']}, p = "
        f"{q3_statistics['partial_p']:.3g}). Ao controlar também o "
        f"continente, o coeficiente da felicidade é "
        f"{q3_statistics['continent_adjusted_beta']:.1f} horas por ponto "
        f"(p = {q3_statistics['continent_adjusted_p']:.3g}); os efeitos "
        f"continentais, em conjunto, têm p = "
        f"{q3_statistics['continent_p']:.3g}. A análise é observacional "
        "e não permite concluir causalidade."
    )

# ============================================================
# Q4 — Perfis de países
# ============================================================
with tab_Q4:

    st.divider()
    st.header("Q4 — Perfis de países")
    st.markdown(
        "**Que grupos de países parecidos aparecem em 2023 quando olhamos "
        "ao mesmo tempo para as horas de trabalho, a felicidade e o PIB "
        "per capita?**"
    )

    @st.cache_data
    def cached_clusters_Q4(valid_data, year):
        return cluster_countries(valid_data, k=4, year=year)

    @st.cache_data
    def cached_cluster_stability_Q4(valid_data, year):
        return calculate_cluster_stability(valid_data, year=year)

    year_Q4 = int(valid_data_Q3["year"].max())
    groups_Q4, cluster_summary_Q4 = cached_clusters_Q4(
        valid_data_Q3,
        year_Q4
    )
    stability_Q4 = cached_cluster_stability_Q4(
        valid_data_Q3,
        year_Q4
    )

    st.caption(
        f"Grupos calculados para {year_Q4}, com k=4. "
        f"Os países selecionados são destacados. Em cinco seeds alternativas, "
        f"o ARI face à seed 42 variou entre "
        f"{stability_Q4['ARI vs. seed 42'].min():.3f} e "
        f"{stability_Q4['ARI vs. seed 42'].max():.3f}; "
        "ARI=1 indica atribuições idênticas."
    )
    st.plotly_chart(
        create_cluster_scatter(
            groups_Q4,
            year_Q4,
            selected_countries
        ),
        width="stretch",
        key="q4_scatter"
    )
    st.plotly_chart(
        create_cluster_profiles(
            groups_Q4,
            cluster_summary_Q4,
            year_Q4
        ),
        width="stretch",
        key="q4_profiles"
    )
    st.subheader("Resumo dos grupos")
    st.dataframe(
        cluster_summary_Q4.rename_axis("Grupo").rename(columns={
            "países": "Países",
            "pib_per_capita_mediano": "PIB per capita mediano (US$)",
            "média_horas_trabalho": "Horas anuais médias",
            "média_felicidade": "Felicidade média"
        }),
        width="stretch",
        hide_index=False
    )
    st.info(
        "O grupo 1 reúne os países de menor PIB com menos horas e felicidade "
        "baixa; o grupo 2 também é pobre, mas trabalha mais horas e tem "
        "felicidade baixa. O grupo 3 concentra perfis intermédios, enquanto "
        "o grupo 4 é o mais rico, trabalha menos horas e tem maior felicidade. "
        "São perfis descritivos de k=4, não categorias naturais; a estabilidade "
        "foi verificada apenas nas seeds testadas."
    )

# ============================================================
# Q5 — Portugal em perspetiva
# ============================================================
with tab_Q5:

    st.divider()
    st.header("Q5 — Portugal em perspetiva")
    st.markdown(
        "**Como mudaram a felicidade, o PIB per capita e as horas de "
        "trabalho em Portugal entre 2011 e 2023? E como se compara "
        "Portugal com Espanha, a Europa, os outros continentes e o resto "
        "do mundo?**"
    )

    @st.cache_data
    def cached_data_Q5(combined_datasets):
        return prepare_data_Q5(combined_datasets)

    valid_data_Q5 = cached_data_Q5(combined_datasets)
    st.plotly_chart(
        create_q5_trends(valid_data_Q5, selected_countries),
        width="stretch",
        key="q5_trends"
    )
    st.plotly_chart(
        create_q5_slope(valid_data_Q5, selected_countries),
        width="stretch",
        key="q5_slope"
    )
    st.subheader("Anos-chave")
    st.dataframe(
        create_q5_key_year_table(valid_data_Q5), height="content",
        width="stretch",
        hide_index=True
    )
    st.caption(
        "O índice do PIB usa PIB per capita em PPC, a preços constantes de "
        "2021 (dólares internacionais), com o primeiro ano como base 100. "
        "As linhas dos países selecionados são acrescentadas aos "
        "gráficos temporais quando têm dados em todos os anos."
    )
    st.info(
        "Portugal aumentou a felicidade e o PIB real per capita no período, "
        "enquanto as horas anuais quase não mudaram. Por isso, o caso português "
        "não testa a relação entre horas e felicidade encontrada na Q3. "
        "A comparação descreve um país e não permite inferir causalidade."
    )



