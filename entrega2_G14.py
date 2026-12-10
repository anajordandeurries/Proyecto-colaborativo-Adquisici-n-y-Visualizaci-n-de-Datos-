# PROYECTO MUNDIAL 2026 - BLOQUE 2 (GRUPO 14)
# Análisis visual con Plotly y Streamlit

import pandas as pd
import streamlit as st
import plotly.express as px

st.set_page_config(page_title="Mundial 2026", layout="wide")
st.title("Mundial 2026 · Bloque 2")

# CARGA DE DATOS (Excel limpios del Bloque 1)
partidos = pd.read_excel("partidosWC26.xlsx")
eventos = pd.read_excel("eventosWC26.xlsx")
jugadores = pd.read_excel("jugadoresWC26.xlsx")

partidos["ronda"] = partidos["ronda"].str.strip()
partidos["arbitro_partido"] = partidos["arbitro_partido"].str.strip()
eventos["tipo_evento"] = eventos["tipo_evento"].str.strip()

# Nombre del partido para los selectores
partidos["partido"] = (partidos["index_partido"].astype(str) + " - "
                       + partidos["seleccion_local"] + " vs "
                       + partidos["seleccion_visitante"])

# Unimos eventos y patridos para tener la ronda, la prórroga y el árbitro
eventos_partidos = pd.merge(eventos, partidos, on="index_partido", how="left")

rondas = ["Group Stage", "Round of 32", "Round of 16", "Quarter-finals",
          "Semi-finals", "Third-place match", "Final"]
selecciones = sorted(jugadores["seleccion_nacional"].unique())
posiciones = sorted(jugadores["posicion"].unique())
etiquetas = {
    "valor_mercado": "Valor de mercado (M€)",
    "calificacion_media": "Calificación media (0–10)",
    "minutos_jugados": "Minutos jugados",
    "posicion": "Posición",
    "minuto_evento": "Minuto",
    "tipo_evento": "Tipo de evento",
    "nombre_jugador": "Jugador",
}

# Menú lateral para elegir el análisis
st.sidebar.header("Menú")
analisis = st.sidebar.radio("Análisis", ["1 · Ventanas de partidos",
                                         "2 · Rendimiento de jugadores",
                                         "3 · Impacto arbitral"])


# ANÁLISIS 1. VENTANAS DE PARTIDOS
if analisis == "1 · Ventanas de partidos":

    # --- Ejercicio 1: eventos de un partido ---------------------------------
    st.header("1 · Eventos de un partido")
    partido = st.selectbox("Partido", partidos["partido"], index=len(partidos) - 1)

    datos = eventos_partidos[eventos_partidos["partido"] == partido].copy()
    datos["eventos"] = 1   # cada fila es un evento -> barra de altura 1

    fig = px.bar(datos, x="minuto_evento", y="eventos", color="tipo_evento",
                 hover_data=["nombre_jugador", "minuto_evento", "seleccion_evento"],
                 labels=etiquetas, title=f"Eventos del partido {partido}")
    fig.update_xaxes(range=[0, 125], dtick=15)
    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # Ejercicio 2: mapa de calor de eventos por minuto
    st.header("2 · Densidad de eventos a lo largo del partido")
    c1, c2 = st.columns(2)
    tipos = c1.multiselect("Tipo de evento", sorted(eventos["tipo_evento"].unique()),
                           default=["Goal", "Assist", "Yellow Card", "Red Card", "VAR Review"])
    ronda = c2.multiselect("Ronda", rondas, default=rondas)

    datos = eventos_partidos[eventos_partidos["tipo_evento"].isin(tipos)
                             & eventos_partidos["ronda"].isin(ronda)].copy()

    # Intervalos de 15 minutos (los dos últimos son la prórroga)
    tramos = ["0-15", "16-30", "31-45", "46-60", "61-75", "76-90", "91-105", "106-120"]
    datos["intervalo"] = pd.cut(datos["minuto_evento"],
                                bins=[0, 15, 30, 45, 60, 75, 90, 105, 125],
                                labels=tramos, include_lowest=True)

    fig = px.density_heatmap(datos, x="intervalo", y="tipo_evento", text_auto=True,
                             category_orders={"intervalo": tramos},
                             color_continuous_scale="Greens",
                             labels={"intervalo": "Minuto", "tipo_evento": "Tipo de evento"},
                             title="Nº de eventos por intervalo de minutos")
    st.plotly_chart(fig, use_container_width=True)

    # Primera parte, segunda parte y prórroga
    datos["parte"] = "2ª parte"
    datos.loc[datos["minuto_evento"] <= 45, "parte"] = "1ª parte"
    datos.loc[(datos["minuto_evento"] > 90) & (datos["prorroga"] == 1), "parte"] = "Prórroga"

    goles = datos[datos["tipo_evento"] == "Goal"]
    m1, m2, m3 = st.columns(3)
    m1.metric("Goles 1ª parte", (goles["parte"] == "1ª parte").sum())
    m2.metric("Goles 2ª parte", (goles["parte"] == "2ª parte").sum())
    m3.metric("Goles en prórroga", (goles["parte"] == "Prórroga").sum())
    st.write("Eventos por parte del partido:")
    st.dataframe(datos.groupby(["parte", "tipo_evento"]).size().unstack(fill_value=0))

    st.divider()

    # Ejercicio 3: eventos a favor y en contra de una selección 
    st.header("3 · Eventos a favor y en contra de una selección")
    seleccion = st.selectbox("Selección", selecciones, index=selecciones.index("Spain"))

    datos = eventos_partidos[(eventos_partidos["seleccion_local"] == seleccion)
                             | (eventos_partidos["seleccion_visitante"] == seleccion)].copy()

    # A favor: lo bueno de la selección y lo malo del rival
    propio = datos["seleccion_evento"] == seleccion
    buenos = ["Goal", "Assist", "Penalty Shootout Goal"]
    malos_rival = ["Yellow Card", "Red Card", "Penalty Shootout Miss"]
    datos["sentido"] = "En contra"
    datos.loc[propio & datos["tipo_evento"].isin(buenos), "sentido"] = "A favor"
    datos.loc[~propio & datos["tipo_evento"].isin(malos_rival), "sentido"] = "A favor"
    datos.loc[datos["tipo_evento"] == "VAR Review", "sentido"] = "Neutral"

    datos["categoria"] = datos["tipo_evento"] + " (" + datos["sentido"] + ")"
    resumen = datos["categoria"].value_counts().reset_index()
    resumen.columns = ["categoria", "eventos"]

    fig = px.pie(resumen, names="categoria", values="eventos",
                 title=f"Eventos de {seleccion} en el Mundial")
    fig.update_traces(textinfo="label+value")
    st.plotly_chart(fig, use_container_width=True)
    st.write(datos["sentido"].value_counts())


# ANÁLISIS 2. RENDIMIENTO DE JUGADORES CLAVE
elif analisis == "2 · Rendimiento de jugadores":

    # Ejercicio 4: valor de mercado vs calificación 
    st.header("4 · Valor de mercado y calificación")
    datos = jugadores[jugadores["minutos_jugados"] >= 180]
    seleccion = st.selectbox("Selección", ["Todas"] + selecciones, key="seleccion_4")
    posicion = st.selectbox("Posición", ["Todas"] + posiciones, key="posicion_4")
    jugados = st.selectbox("Partidos jugados", ["Todos"] + sorted(datos["partidos_jugados"].unique()))

    if seleccion != "Todas":
        datos = datos[datos["seleccion_nacional"] == seleccion]
    if posicion != "Todas":
        datos = datos[datos["posicion"] == posicion]
    if jugados != "Todos":
        datos = datos[datos["partidos_jugados"] == jugados]

    if datos.empty:
        st.info("No hay jugadores con al menos 180 minutos para estos filtros.")
    else:
        fig = px.scatter(datos, x="valor_mercado", y="calificacion_media", color="posicion",
                         template="ggplot2", opacity=0.7,
                         color_discrete_sequence=["#146b3a", "#43a047", "#82b83d", "#b08100"],
                         hover_name="nombre_jugador", hover_data=["seleccion_nacional", "minutos_jugados"],
                         labels=etiquetas)
        st.plotly_chart(fig, theme=None)
        if datos["valor_mercado"].nunique() > 1 and datos["calificacion_media"].nunique() > 1:
            r = datos["valor_mercado"].corr(datos["calificacion_media"])
            st.write(f"{len(datos)} jugadores · Correlación de Pearson: {r:+.2f}")
        else:
            st.write("La muestra tiene poca variación para calcular la correlación.")

    st.divider()

    # Ejercicio 5: métricas por minuto y top 15 
    st.header("5 · Top 15 por rendimiento")
    jugadores["Puesto en valor"] = jugadores["valor_mercado"].rank(ascending=False, method="min").astype(int)
    minimo = st.slider("Mínimo de minutos", 1, int(jugadores["minutos_jugados"].max()), 180)
    datos = jugadores[jugadores["minutos_jugados"] >= minimo].copy()
    minutos = datos["minutos_jugados"]
    datos["Goles/min"] = datos["goles"] / minutos
    datos["Asistencias/min"] = datos["asistencias"] / minutos
    datos["(Goles + asistencias)/min"] = datos["Goles/min"] + datos["Asistencias/min"]
    datos["Goles concedidos/min"] = datos["goles_concedidos"] / minutos
    datos["Amarillas/min"] = datos["tarjetas_amarillas"] / minutos
    datos["Rojas/min"] = datos["tarjetas_rojas"] / minutos
    # Métrica agregada (por 90 minutos): suman las buenas y restan las malas
    datos["Índice"] = 90 * (
        0.25 * datos["Goles/min"] + 0.10 * datos["Asistencias/min"]
        + 0.25 * datos["(Goles + asistencias)/min"] - 0.15 * datos["Goles concedidos/min"]
        - 0.05 * datos["Amarillas/min"] - 0.20 * datos["Rojas/min"]
    )

    metrica = st.selectbox("Métrica", [
        "Goles/min", "Asistencias/min", "(Goles + asistencias)/min",
        "Goles concedidos/min", "Amarillas/min", "Rojas/min", "Índice",
    ])
    if metrica == "Goles concedidos/min":
        datos = datos[datos["posicion"] == "Portero"]
    menor_es_mejor = metrica in ["Goles concedidos/min", "Amarillas/min", "Rojas/min"]
    top = datos.sort_values([metrica, "minutos_jugados"], ascending=[menor_es_mejor, False]).head(15).copy()

    if top.empty:
        st.info("No hay jugadores para ese mínimo de minutos.")
    else:
        top["Jugador"] = [f"{i}. {nombre}" for i, nombre in enumerate(top["nombre_jugador"], 1)]
        top["Ranking de mercado"] = top["Puesto en valor"].astype(str) + "º"
        fig = px.bar(top, x=metrica, y="Jugador", orientation="h", text="Ranking de mercado",
                     template="ggplot2", color_discrete_sequence=["#23834c"],
                     hover_data=["seleccion_nacional", "minutos_jugados", "valor_mercado"],
                     labels=etiquetas)
        fig.update_yaxes(autorange="reversed")
        fig.update_traces(textposition="outside", cliponaxis=False)
        st.plotly_chart(fig, theme=None)
        coincidencias = (top["Puesto en valor"] <= 15).sum()
        st.write(f"{coincidencias} de {len(top)} también están entre los 15 primeros por valor de mercado.")
    st.caption("Índice por 90 minutos: 25 % goles, 10 % asistencias y 25 % goles + asistencias. "
               "Se restan 15 % goles concedidos, 5 % amarillas y 20 % rojas. "
               "En tarjetas y goles concedidos se ordena de menor a mayor.")

    st.divider()

    # Ejercicio 6: burbujas minutos - calificación - valor 
    st.header("6 · Minutos, calificación y valor de mercado")
    seleccion = st.selectbox("Selección", ["Todas"] + selecciones, key="seleccion_6")
    posicion = st.selectbox("Posición", ["Todas"] + posiciones, key="posicion_6")
    datos = jugadores[jugadores["minutos_jugados"] > 0].copy()
    datos["Marcó"] = (datos["goles"] > 0).map({True: "Sí", False: "No"})

    if seleccion != "Todas":
        datos = datos[datos["seleccion_nacional"] == seleccion]
    if posicion != "Todas":
        datos = datos[datos["posicion"] == posicion]

    if datos.empty:
        st.info("No hay jugadores con minutos para estos filtros.")
    else:
        fig = px.scatter(datos, x="minutos_jugados", y="calificacion_media", size="valor_mercado",
                         color="Marcó", hover_name="nombre_jugador", size_max=45,
                         template="ggplot2", opacity=0.7,
                         color_discrete_map={"Sí": "#b08100", "No": "#23834c"},
                         hover_data=["seleccion_nacional", "posicion", "goles", "valor_mercado"],
                         labels=etiquetas)
        st.plotly_chart(fig, theme=None)
        comparables = datos[(datos["minutos_jugados"] >= 180) & (datos["calificacion_media"] > 0)]
        if not comparables.empty:
            st.write("**Notas más altas y más bajas entre quienes jugaron al menos 180 minutos**")
            extremos = pd.concat([
                comparables.nlargest(2, "calificacion_media"),
                comparables.nsmallest(2, "calificacion_media"),
            ]).drop_duplicates()
            st.dataframe(extremos[["nombre_jugador", "posicion", "minutos_jugados",
                                   "valor_mercado", "calificacion_media"]], hide_index=True)



# ANÁLISIS 3. IMPACTO ARBITRAL
else:

    #  Ejercicio 7: tarjetas por partido según la ronda 
    st.header("7 · Tarjetas por partido según la ronda")
    tarjetas = eventos[eventos["tipo_evento"].isin(["Yellow Card", "Red Card"])]
    tarjetas = tarjetas.groupby("index_partido").size().reset_index(name="tarjetas")

    datos = pd.merge(partidos, tarjetas, on="index_partido", how="left")
    datos["tarjetas"] = datos["tarjetas"].fillna(0)   # partidos sin tarjetas

    fig = px.box(datos, x="ronda", y="tarjetas", points="all",
                 category_orders={"ronda": rondas},
                 hover_data=["partido", "arbitro_partido"],
                 labels={"ronda": "Ronda", "tarjetas": "Tarjetas por partido"},
                 title="Tarjetas por partido en cada ronda")
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(datos.groupby("ronda")["tarjetas"].agg(["count", "mean", "median", "max"])
                 .reindex(rondas).round(2))

    st.divider()

    #  Ejercicio 8: índice de intervención arbitral 
    st.header("8 · Índice de Intervención Arbitral")
    puntos = {"Yellow Card": 1, "Red Card": 3, "VAR Review": 1, "Goal": 0.2}
    eventos["puntos"] = eventos["tipo_evento"].map(puntos).fillna(0)
    indice = eventos.groupby("index_partido")["puntos"].sum().reset_index(name="indice")

    datos = pd.merge(partidos, indice, on="index_partido", how="left")
    datos["indice"] = datos["indice"].fillna(0)

    c1, c2 = st.columns(2)
    ronda = c1.multiselect("Ronda ", rondas, default=rondas)
    seleccion = c2.selectbox("Selección ", ["Todas"] + selecciones)
    filtrado = datos[datos["ronda"].isin(ronda)]
    if seleccion != "Todas":
        filtrado = filtrado[(filtrado["seleccion_local"] == seleccion)
                            | (filtrado["seleccion_visitante"] == seleccion)]

    # Puntos: un punto por partido + la media de cada árbitro
    por_partido = filtrado[["arbitro_partido", "indice", "partido"]].copy()
    por_partido["tipo"] = "Partido"
    medias = filtrado.groupby("arbitro_partido")["indice"].mean().reset_index()
    medias["partido"] = "Media del árbitro"
    medias["tipo"] = "Media"
    grafico = pd.concat([por_partido, medias])

    orden = medias.sort_values("indice", ascending=False)["arbitro_partido"]
    fig = px.scatter(grafico, x="indice", y="arbitro_partido", color="tipo", symbol="tipo",
                     hover_data=["partido"], category_orders={"arbitro_partido": list(orden)},
                     color_discrete_map={"Partido": "#82b83d", "Media": "#102c28"},
                     labels={"indice": "Índice de intervención", "arbitro_partido": "Árbitro", "tipo": ""},
                     title="Índice por partido y media de cada árbitro",
                     height=max(500, 22 * len(orden)))
    st.plotly_chart(fig, use_container_width=True)

    # Árbitro más y menos severo de cada selección
    local = datos[["seleccion_local", "arbitro_partido", "indice"]]
    local.columns = ["seleccion", "arbitro", "indice"]
    visitante = datos[["seleccion_visitante", "arbitro_partido", "indice"]]
    visitante.columns = ["seleccion", "arbitro", "indice"]
    por_seleccion = pd.concat([local, visitante])
    por_seleccion = por_seleccion.groupby(["seleccion", "arbitro"])["indice"].mean().reset_index()

    mas_severo = por_seleccion.sort_values("indice", ascending=False).drop_duplicates("seleccion")
    menos_severo = por_seleccion.sort_values("indice").drop_duplicates("seleccion")
    tabla = pd.merge(mas_severo, menos_severo, on="seleccion",
                     suffixes=(" más severo", " menos severo")).sort_values("seleccion")
    if seleccion != "Todas":
        tabla = tabla[tabla["seleccion"] == seleccion]
    st.write("**Árbitro más y menos severo de cada selección**")
    st.dataframe(tabla.round(2), hide_index=True)

    c1, c2 = st.columns(2)
    c1.write("Árbitros que más se repiten como **más severos**")
    c1.dataframe(mas_severo["arbitro"].value_counts().head(5))
    c2.write("Árbitros que más se repiten como **menos severos**")
    c2.dataframe(menos_severo["arbitro"].value_counts().head(5))
