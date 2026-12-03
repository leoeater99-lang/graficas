import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

st.set_page_config(page_title="Graficador de Subestación", layout="wide")
st.title("📈 Graficador de Variables - Subestación")


def limpiar_numero(val):
    if pd.isna(val):
        return float("nan")
    s = str(val).strip()
    if s == "":
        return float("nan")
    if "," in s and "." not in s:
        s = s.replace(",", ".")
    if s.count(".") > 1:
        partes = s.split(".")
        s = partes[0] + "." + "".join(partes[1:])
    try:
        return float(s)
    except ValueError:
        return float("nan")


@st.cache_data
def cargar_datos(archivo):
    primera_linea = archivo.readline().decode("utf-8", errors="ignore")
    archivo.seek(0)
    sep = ";" if primera_linea.count(";") > primera_linea.count(",") else ","

    df = pd.read_csv(archivo, sep=sep, low_memory=False)
    df.columns = [c.strip() for c in df.columns]

    col_tiempo = df.columns[0]
    for c in df.columns:
        if any(k in c.lower() for k in ["time", "fecha", "date"]):
            col_tiempo = c
            break

    df[col_tiempo] = pd.to_datetime(df[col_tiempo], dayfirst=True, errors="coerce")
    df = df.dropna(subset=[col_tiempo]).sort_values(by=col_tiempo)
    return df, col_tiempo


archivo = st.file_uploader("Sube tu archivo CSV", type=["csv"])

if archivo is not None:
    df, col_tiempo = cargar_datos(archivo)
    variables = [c for c in df.columns if c != col_tiempo]
    dias = sorted(df[col_tiempo].dt.strftime("%Y-%m-%d").unique(), reverse=True)

    col1, col2, col3, col4 = st.columns(4)
    idx_default = variables.index("VF1(kV)") if "VF1(kV)" in variables else 0

    with col1:
        variable = st.selectbox("Variable", variables, index=idx_default)
    with col2:
        dia = st.selectbox("Día", dias)
    with col3:
        h_ini = st.text_input("Hora inicio (HH:MM)", value="00:00")
    with col4:
        h_fin = st.text_input("Hora fin (HH:MM)", value="23:59")

    try:
        t_inicio = pd.to_datetime(f"{dia} {h_ini.strip()}")
        t_fin = pd.to_datetime(f"{dia} {h_fin.strip()}")

        filtro = (df[col_tiempo] >= t_inicio) & (df[col_tiempo] <= t_fin)
        sub_df = df.loc[filtro, [col_tiempo, variable]].copy()
        sub_df["valor"] = sub_df[variable].apply(limpiar_numero)
        sub_df = sub_df.dropna(subset=["valor"])

        if sub_df.empty:
            st.warning("No hay datos válidos en ese día y rango de horas.")
        else:
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Registros", len(sub_df))
            m2.metric("Mínimo", f"{sub_df['valor'].min():.4f}")
            m3.metric("Máximo", f"{sub_df['valor'].max():.4f}")
            m4.metric("Promedio", f"{sub_df['valor'].mean():.4f}")

            fig, ax = plt.subplots(figsize=(11, 4.5))
            ax.plot(sub_df[col_tiempo], sub_df["valor"], color="#1f77b4", linewidth=1.6, marker="o", markersize=2)
            ax.set_title(f"{variable} — {dia} ({h_ini} a {h_fin})", fontweight="bold")
            ax.set_xlabel("Hora")
            ax.set_ylabel(variable)
            ax.grid(True, linestyle="--", alpha=0.6)
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
            fig.autofmt_xdate()

            st.pyplot(fig)
    except ValueError:
        st.error("Formato de hora inválido. Usa HH:MM (ejemplo: 08:00 y 18:30).")
