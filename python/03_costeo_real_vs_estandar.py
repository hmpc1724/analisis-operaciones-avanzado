"""Módulo 3 (Día 4) — Costeo Unitario Real vs Estándar y Costo de Merma.

Lee hechos_costos, hechos_produccion y dim_skus desde data/operaciones.db,
calcula desviaciones favorables/desfavorables por SKU y por mes, y exporta
output/costeo_sku.csv y output/costeo_mensual.csv.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
DB_PATH = DATA_DIR / "operaciones.db"


def analizar_costos(db_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Calcula desviación de costo real vs estándar por SKU y por mes."""
    with sqlite3.connect(db_path) as conn:
        skus = pd.read_sql_query("SELECT * FROM dim_skus", conn)
        costos = pd.read_sql_query("SELECT * FROM hechos_costos", conn)
        prod = pd.read_sql_query("SELECT id_sku, mes, piezas_defectuosas FROM hechos_produccion", conn)

    df = costos.merge(skus[["id_sku", "nombre_sku", "costo_std_unit"]], on="id_sku", how="left")
    df["costo_real_total"] = (
        df["costo_material_real"] + df["costo_mo_real"] + df["costo_indirecto_real"]
    ).round(2)
    df["costo_std_total"] = (df["unidades_buenas"] * df["costo_std_unit"]).round(2)
    df["desviacion_mxn"] = (df["costo_real_total"] - df["costo_std_total"]).round(2)

    scrap_sku = (
        prod.groupby("id_sku", as_index=False)["piezas_defectuosas"]
        .sum()
        .merge(skus[["id_sku", "costo_std_unit"]], on="id_sku", how="left")
    )
    scrap_sku["costo_scrap_mxn"] = (scrap_sku["piezas_defectuosas"] * scrap_sku["costo_std_unit"]).round(2)

    por_sku = (
        df.groupby(["id_sku", "nombre_sku", "costo_std_unit"], as_index=False)
        .agg(
            unidades_buenas=("unidades_buenas", "sum"),
            costo_std_total=("costo_std_total", "sum"),
            costo_real_total=("costo_real_total", "sum"),
            desviacion_mxn=("desviacion_mxn", "sum"),
        )
        .merge(scrap_sku[["id_sku", "costo_scrap_mxn"]], on="id_sku", how="left")
    )
    por_sku["costo_unit_real"] = (por_sku["costo_real_total"] / por_sku["unidades_buenas"]).round(2)
    por_sku["desviacion_pct"] = (por_sku["desviacion_mxn"] / por_sku["costo_std_total"] * 100).round(2)
    por_sku["sobrecosto_mas_scrap"] = (por_sku["desviacion_mxn"] + por_sku["costo_scrap_mxn"]).round(2)
    por_sku = por_sku.sort_values("sobrecosto_mas_scrap", ascending=False)

    por_mes = (
        df.groupby("mes", as_index=False)
        .agg(
            unidades_buenas=("unidades_buenas", "sum"),
            costo_std_total=("costo_std_total", "sum"),
            costo_real_total=("costo_real_total", "sum"),
            desviacion_mxn=("desviacion_mxn", "sum"),
        )
        .sort_values("mes")
    )
    por_mes["desviacion_pct"] = (por_mes["desviacion_mxn"] / por_mes["costo_std_total"] * 100).round(2)
    return por_sku, por_mes


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    por_sku, por_mes = analizar_costos(DB_PATH)

    por_sku.to_csv(OUTPUT_DIR / "costeo_sku.csv", index=False, encoding="utf-8")
    por_mes.to_csv(OUTPUT_DIR / "costeo_mensual.csv", index=False, encoding="utf-8")

    print("=== COSTEO REAL VS ESTÁNDAR POR SKU ===")
    print(
        por_sku[
            ["id_sku", "nombre_sku", "costo_std_unit", "costo_unit_real", "desviacion_pct", "desviacion_mxn", "costo_scrap_mxn", "sobrecosto_mas_scrap"]
        ].to_string(index=False)
    )
    print("\n=== EVOLUCIÓN MENSUAL DE DESVIACIÓN DE COSTO ===")
    print(por_mes.to_string(index=False))
    print(
        f"\nSobrecosto total vs estándar: ${por_sku['desviacion_mxn'].sum():,.2f} | "
        f"Scrap total: ${por_sku['costo_scrap_mxn'].sum():,.2f}"
    )


if __name__ == "__main__":
    main()
