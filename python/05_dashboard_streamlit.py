"""Módulo 3 (Día 6) — Dashboard Interactivo de Operaciones en Streamlit.

Ejecutar con:
    streamlit run analisis-operaciones-avanzado/python/05_dashboard_streamlit.py
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
DB_PATH = DATA_DIR / "operaciones.db"

st.set_page_config(
    page_title="Dashboard Avanzado de Operaciones",
    page_icon="🏭",
    layout="wide",
)


@st.cache_data
def cargar_datos() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    with sqlite3.connect(DB_PATH) as conn:
        prod = pd.read_sql_query(
            """
            SELECT p.*, l.nombre_linea, l.capacidad_nominal_hr, s.nombre_sku, s.familia, s.costo_std_unit
            FROM hechos_produccion p
            JOIN dim_lineas l ON p.id_linea = l.id_linea
            JOIN dim_skus s ON p.id_sku = s.id_sku
            """,
            conn,
        )
    inv = pd.read_csv(OUTPUT_DIR / "inventarios_abc.csv")
    cost_sku = pd.read_csv(OUTPUT_DIR / "costeo_sku.csv")
    cost_mes = pd.read_csv(OUTPUT_DIR / "costeo_mensual.csv")
    return prod, inv, cost_sku, cost_mes


def main() -> None:
    st.title("🏭 Dashboard Integral de Operaciones (Jul–Dic 2026)")
    st.caption("Modelo Estrella: Producción (OEE & Productividad), Inventarios (ABC & DOH) y Costeo Real vs Estándar")

    prod, inv, cost_sku, cost_mes = cargar_datos()

    st.sidebar.header("Filtros de Producción")
    lineas = sorted(prod["id_linea"].unique())
    turnos = sorted(prod["turno"].unique())
    meses = sorted(prod["mes"].unique())

    lin_sel = st.sidebar.multiselect("Línea", lineas, default=lineas)
    tur_sel = st.sidebar.multiselect("Turno", turnos, default=turnos)
    mes_sel = st.sidebar.multiselect("Mes", meses, default=meses)

    p_filt = prod[
        prod["id_linea"].isin(lin_sel) & prod["turno"].isin(tur_sel) & prod["mes"].isin(mes_sel)
    ].copy()

    hrs_prog = float(p_filt["horas_programadas"].sum())
    hrs_oper = float((p_filt["horas_programadas"] - p_filt["horas_paro_no_plan"]).sum())
    pzas_tot = float(p_filt["piezas_producidas"].sum())
    pzas_def = float(p_filt["piezas_defectuosas"].sum())
    pzas_buenas = pzas_tot - pzas_def
    cap_teo = float(((p_filt["horas_programadas"] - p_filt["horas_paro_no_plan"]) * p_filt["capacidad_nominal_hr"]).sum())
    hh = float((p_filt["horas_programadas"] * p_filt["operadores"]).sum())

    disp = (hrs_oper / hrs_prog) if hrs_prog else 0.0
    rend = (pzas_tot / cap_teo) if cap_teo else 0.0
    cal = (pzas_buenas / pzas_tot) if pzas_tot else 0.0
    oee_global = disp * rend * cal * 100
    prod_hh = (pzas_buenas / hh) if hh else 0.0

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("OEE Global", f"{oee_global:.2f}%")
    c2.metric("Productividad", f"{prod_hh:.1f} Pzas/HH")
    c3.metric("Inventario Cierre Dic", f"${inv['valor_stock_cierre_mxn'].sum():,.0f}")
    c4.metric("Sobrecosto vs Std", f"${cost_sku['desviacion_mxn'].sum():,.0f}")
    c5.metric("Costo Scrap", f"${cost_sku['costo_scrap_mxn'].sum():,.0f}")

    tab1, tab2, tab3 = st.tabs(["🏭 Producción (OEE)", "📦 Inventarios (ABC & DOH)", "💰 Costeo Real vs Estándar"])

    with tab1:
        p_filt["hrs_oper"] = p_filt["horas_programadas"] - p_filt["horas_paro_no_plan"]
        p_filt["pzas_buenas"] = p_filt["piezas_producidas"] - p_filt["piezas_defectuosas"]
        p_filt["cap_teo"] = p_filt["hrs_oper"] * p_filt["capacidad_nominal_hr"]
        grp = p_filt.groupby(["id_linea", "turno"], as_index=False).agg(
            hrs_prog=("horas_programadas", "sum"),
            hrs_oper=("hrs_oper", "sum"),
            pzas_tot=("piezas_producidas", "sum"),
            pzas_buenas=("pzas_buenas", "sum"),
            cap_teo=("cap_teo", "sum"),
        )
        grp["oee_pct"] = (
            (grp["hrs_oper"] / grp["hrs_prog"])
            * (grp["pzas_tot"] / grp["cap_teo"])
            * (grp["pzas_buenas"] / grp["pzas_tot"])
            * 100
        ).round(2)
        grp["etiqueta"] = grp["id_linea"] + " - " + grp["turno"]
        grp = grp.sort_values("oee_pct", ascending=True)

        fig, ax = plt.subplots(figsize=(8, 4))
        colores = ["#dc2626" if v < 70 else ("#f59e0b" if v < 80 else "#16a34a") for v in grp["oee_pct"]]
        ax.barh(grp["etiqueta"], grp["oee_pct"], color=colores)
        ax.axvline(80.0, color="#1e3a8a", linestyle="--")
        ax.set_xlim(50, 95)
        ax.set_title("OEE (%) por Línea y Turno")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        fig.tight_layout()
        st.pyplot(fig)

    with tab2:
        st.subheader("Clasificación ABC, Rotación y Quiebres de Stock")
        st.dataframe(inv, use_container_width=True, hide_index=True)

    with tab3:
        col_a, col_b = st.columns(2)
        with col_a:
            fig2, ax2 = plt.subplots(figsize=(6, 3.8))
            ax2.bar(cost_mes["mes"], cost_mes["desviacion_mxn"], color="#b91c1c")
            ax2.set_title("Sobrecosto Mensual vs Estándar (MXN)")
            ax2.spines["top"].set_visible(False)
            ax2.spines["right"].set_visible(False)
            fig2.tight_layout()
            st.pyplot(fig2)
        with col_b:
            st.dataframe(cost_sku, use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
