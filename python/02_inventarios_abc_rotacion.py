"""Módulo 3 (Día 3) — Inventarios: Clasificación ABC, Rotación, DOH y Quiebres.

Lee hechos_inventario y dim_skus desde data/operaciones.db, calcula KPIs de
abastecimiento y exporta output/inventarios_abc.csv.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
DB_PATH = DATA_DIR / "operaciones.db"


def analizar_inventarios(db_path: Path) -> pd.DataFrame:
    """Calcula ABC, rotación semestral, DOH y alertas de inventario por SKU."""
    with sqlite3.connect(db_path) as conn:
        skus = pd.read_sql_query("SELECT * FROM dim_skus", conn)
        inv = pd.read_sql_query("SELECT * FROM hechos_inventario", conn)

    cierre_dic = inv[inv["mes"] == "2026-12"][["id_sku", "stock_final"]].rename(
        columns={"stock_final": "stock_cierre_dic"}
    )

    agg = (
        inv.groupby("id_sku", as_index=False)
        .agg(
            consumo_semestre=("consumo_mensual", "sum"),
            consumo_prom_mes=("consumo_mensual", "mean"),
            stock_promedio=("stock_final", "mean"),
            dias_quiebre_totales=("dias_quiebre_stock", "sum"),
        )
    )

    df = (
        skus[["id_sku", "nombre_sku", "familia", "costo_std_unit", "stock_minimo", "lead_time_dias"]]
        .merge(agg, on="id_sku", how="left")
        .merge(cierre_dic, on="id_sku", how="left")
    )

    df["valor_consumo_mxn"] = (df["consumo_semestre"] * df["costo_std_unit"]).round(2)
    df["valor_stock_cierre_mxn"] = (df["stock_cierre_dic"] * df["costo_std_unit"]).round(2)
    df["rotacion_semestral"] = (df["consumo_semestre"] / df["stock_promedio"]).round(2)
    df["doh_dias"] = (df["stock_cierre_dic"] / (df["consumo_prom_mes"] / 30.0)).round(1)

    # Clasificación ABC por valor de consumo
    df = df.sort_values("valor_consumo_mxn", ascending=False).reset_index(drop=True)
    total_valor = df["valor_consumo_mxn"].sum()
    df["pct_valor_acum"] = (df["valor_consumo_mxn"].cumsum() / total_valor * 100).round(2)

    def asignar_abc(pct: float) -> str:
        if pct <= 80.0:
            return "A"
        if pct <= 95.0:
            return "B"
        return "C"

    df["clase_abc"] = df["pct_valor_acum"].apply(asignar_abc)

    def estado_stock(row: pd.Series) -> str:
        if row["dias_quiebre_totales"] >= 10 or row["doh_dias"] < row["lead_time_dias"]:
            return "Quiebre Crítico"
        if row["doh_dias"] > 60:
            return "Sobreinventario"
        return "Saludable"

    df["estado_inventario"] = df.apply(estado_stock, axis=1)
    return df


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    tabla = analizar_inventarios(DB_PATH)
    ruta_out = OUTPUT_DIR / "inventarios_abc.csv"
    tabla.to_csv(ruta_out, index=False, encoding="utf-8")

    print("=== ANÁLISIS DE INVENTARIOS (ABC, ROTACIÓN Y DOH) ===")
    print(
        tabla[
            ["id_sku", "nombre_sku", "clase_abc", "valor_consumo_mxn", "rotacion_semestral", "doh_dias", "dias_quiebre_totales", "estado_inventario"]
        ].to_string(index=False)
    )
    print(f"\nValor total de inventario al cierre (Dic): ${tabla['valor_stock_cierre_mxn'].sum():,.2f}")
    print(f"Exportado en: {ruta_out}")


if __name__ == "__main__":
    main()
