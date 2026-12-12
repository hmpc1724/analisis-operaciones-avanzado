"""Módulo 3 (Día 5) — Gráficas PNG ejecutivas y Reporte Excel de Operaciones.

Genera:
- 3 gráficas ejecutivas PNG en output/
- Libro Excel multi-hoja (output/reporte_operaciones.xlsx) con fórmulas dinámicas.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
DB_PATH = DATA_DIR / "operaciones.db"


def calcular_oee(db_path: Path) -> pd.DataFrame:
    """Calcula OEE y productividad por línea y turno desde SQLite."""
    with sqlite3.connect(db_path) as conn:
        prod = pd.read_sql_query("SELECT * FROM hechos_produccion", conn)
        lineas = pd.read_sql_query("SELECT * FROM dim_lineas", conn)

    df = prod.merge(lineas, on="id_linea", how="left")
    df["hrs_operativas"] = df["horas_programadas"] - df["horas_paro_no_plan"]
    df["piezas_buenas"] = df["piezas_producidas"] - df["piezas_defectuosas"]
    df["cap_teorica"] = df["hrs_operativas"] * df["capacidad_nominal_hr"]
    df["horas_hombre"] = df["horas_programadas"] * df["operadores"]

    agg = (
        df.groupby(["id_linea", "nombre_linea", "turno"], as_index=False)
        .agg(
            corridas=("id_corrida", "count"),
            hrs_prog=("horas_programadas", "sum"),
            hrs_oper=("hrs_operativas", "sum"),
            piezas_tot=("piezas_producidas", "sum"),
            piezas_buenas=("piezas_buenas", "sum"),
            cap_teorica=("cap_teorica", "sum"),
            horas_hombre=("horas_hombre", "sum"),
        )
    )
    agg["disponibilidad_pct"] = (agg["hrs_oper"] / agg["hrs_prog"] * 100).round(2)
    agg["rendimiento_pct"] = (agg["piezas_tot"] / agg["cap_teorica"] * 100).round(2)
    agg["calidad_pct"] = (agg["piezas_buenas"] / agg["piezas_tot"] * 100).round(2)
    agg["oee_pct"] = (
        (agg["disponibilidad_pct"] / 100)
        * (agg["rendimiento_pct"] / 100)
        * (agg["calidad_pct"] / 100)
        * 100
    ).round(2)
    agg["pzas_por_hh"] = (agg["piezas_buenas"] / agg["horas_hombre"]).round(1)
    agg["etiqueta"] = agg["id_linea"] + " - " + agg["turno"]
    return agg.sort_values("oee_pct", ascending=True)


def generar_graficas(oee: pd.DataFrame, inv: pd.DataFrame, cost_mes: pd.DataFrame) -> None:
    """Genera las 3 gráficas ejecutivas PNG en output/."""
    plt.rcParams["axes.spines.top"] = False
    plt.rcParams["axes.spines.right"] = False

    # 1. OEE por Línea y Turno
    fig, ax = plt.subplots(figsize=(9, 4.8))
    colores = ["#dc2626" if v < 70 else ("#f59e0b" if v < 80 else "#16a34a") for v in oee["oee_pct"]]
    bars = ax.barh(oee["etiqueta"], oee["oee_pct"], color=colores)
    ax.axvline(80.0, color="#1e3a8a", linestyle="--", linewidth=1.4, label="Meta 80% OEE")
    ax.set_xlim(50, 95)
    ax.set_title("OEE (%) por Línea y Turno — Meta 80%", fontweight="bold")
    ax.set_xlabel("OEE (%)")
    for bar, val in zip(bars, oee["oee_pct"]):
        ax.text(val + 0.6, bar.get_y() + bar.get_height() / 2, f"{val:.1f}%", va="center", fontsize=8.5)
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "01_oee_por_linea_turno.png", dpi=150)
    plt.close(fig)

    # 2. Días de Inventario (DOH) por SKU
    inv_ord = inv.sort_values("doh_dias", ascending=True)
    fig, ax = plt.subplots(figsize=(9, 4.8))
    col_inv = ["#dc2626" if s == "Quiebre Crítico" else "#2563eb" for s in inv_ord["estado_inventario"]]
    bars = ax.barh(inv_ord["nombre_sku"], inv_ord["doh_dias"], color=col_inv)
    ax.set_title("Días de Inventario (DOH) al Cierre — Rojo: Quiebre Crítico", fontweight="bold")
    ax.set_xlabel("Días de Inventario (DOH)")
    for bar, (_, r) in zip(bars, inv_ord.iterrows()):
        ax.text(
            r["doh_dias"] + 0.8,
            bar.get_y() + bar.get_height() / 2,
            f"{r['doh_dias']:.1f}d (Quiebres: {int(r['dias_quiebre_totales'])}d)",
            va="center",
            fontsize=8,
        )
    ax.set_xlim(0, inv_ord["doh_dias"].max() * 1.32)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "02_inventarios_doh_quiebres.png", dpi=150)
    plt.close(fig)

    # 3. Sobrecosto Mensual vs Estándar
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    bars = ax.bar(cost_mes["mes"], cost_mes["desviacion_mxn"], color="#b91c1c")
    ax.set_title("Evolución Mensual de Sobrecosto Real vs Estándar (MXN)", fontweight="bold")
    ax.set_ylabel("Sobrecosto (MXN)")
    for bar, (_, r) in zip(bars, cost_mes.iterrows()):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            r["desviacion_mxn"] + 900,
            f"+{r['desviacion_pct']:.1f}%",
            ha="center",
            fontsize=8.5,
        )
    ax.set_ylim(0, cost_mes["desviacion_mxn"].max() * 1.18)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "03_desviacion_costos_mensual.png", dpi=150)
    plt.close(fig)


def generar_excel(oee: pd.DataFrame, inv: pd.DataFrame, cost_sku: pd.DataFrame, cost_mes: pd.DataFrame) -> Path:
    """Genera reporte_operaciones.xlsx con 5 hojas y fórmulas dinámicas."""
    ruta_xlsx = OUTPUT_DIR / "reporte_operaciones.xlsx"

    with pd.ExcelWriter(ruta_xlsx, engine="openpyxl") as writer:
        pd.DataFrame({"Indicador": [], "Valor": []}).to_excel(
            writer, sheet_name="Resumen_Ejecutivo", index=False
        )
        oee.to_excel(writer, sheet_name="OEE_Produccion", index=False)
        inv.to_excel(writer, sheet_name="Inventarios_ABC", index=False)
        cost_sku.to_excel(writer, sheet_name="Costeo_SKU", index=False)
        cost_mes.to_excel(writer, sheet_name="Costeo_Mensual", index=False)

    wb = load_workbook(ruta_xlsx)
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    ws_res = wb["Resumen_Ejecutivo"]
    ws_res["A1"] = "REPORTE EJECUTIVO DE OPERACIONES (JUL–DIC 2026)"
    ws_res["A1"].font = Font(size=13, bold=True, color="1E3A8A")
    ws_res["A3"] = "Indicador"
    ws_res["B3"] = "Valor"
    for cell in (ws_res["A3"], ws_res["B3"]):
        cell.fill = header_fill
        cell.font = header_font

    kpis = [
        ("OEE Promedio Planta (%)", f"=AVERAGE(OEE_Produccion!N2:N{len(oee)+1})/100", "0.00%"),
        ("Productividad Promedio (Pzas/HH)", f"=AVERAGE(OEE_Produccion!O2:O{len(oee)+1})", "#,##0.0"),
        ("Valor Inventario Cierre Dic (MXN)", f"=SUM(Inventarios_ABC!L2:L{len(inv)+1})", "$#,##0.00"),
        ("Días Totales de Quiebre Stock", f"=SUM(Inventarios_ABC!J2:J{len(inv)+1})", "#,##0"),
        ("Sobrecosto Total vs Estándar (MXN)", f"=SUM(Costeo_SKU!G2:G{len(cost_sku)+1})", "$#,##0.00"),
        ("Costo Total de Scrap/Merma (MXN)", f"=SUM(Costeo_SKU!H2:H{len(cost_sku)+1})", "$#,##0.00"),
        ("Fuga Operativa Total (Sobrecosto + Scrap)", "=B8+B9", "$#,##0.00"),
    ]
    for idx, (nombre, formula, num_fmt) in enumerate(kpis, start=4):
        ws_res[f"A{idx}"] = nombre
        ws_res[f"B{idx}"] = formula
        ws_res[f"B{idx}"].number_format = num_fmt

    ws_res.column_dimensions["A"].width = 40
    ws_res.column_dimensions["B"].width = 22

    for hoja in ["OEE_Produccion", "Inventarios_ABC", "Costeo_SKU", "Costeo_Mensual"]:
        ws = wb[hoja]
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")
        for col in ws.columns:
            col_letter = col[0].column_letter
            max_len = max((len(str(c.value or "")) for c in col), default=10)
            ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 34)

    wb.save(ruta_xlsx)
    return ruta_xlsx


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    oee = calcular_oee(DB_PATH)
    inv = pd.read_csv(OUTPUT_DIR / "inventarios_abc.csv")
    cost_sku = pd.read_csv(OUTPUT_DIR / "costeo_sku.csv")
    cost_mes = pd.read_csv(OUTPUT_DIR / "costeo_mensual.csv")

    generar_graficas(oee, inv, cost_mes)
    ruta_xlsx = generar_excel(oee, inv, cost_sku, cost_mes)
    print(f"Gráficas PNG y Excel generados en: {OUTPUT_DIR}")
    print(f"Libro Excel: {ruta_xlsx}")


if __name__ == "__main__":
    main()
