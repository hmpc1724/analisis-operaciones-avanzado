"""Módulo 3 (Día 1) — Generador de Modelo Estrella para Análisis de Operaciones.

Crea data/operaciones.db (SQLite) y CSVs en data/ con:
- Dimensiones: dim_skus, dim_lineas
- Tablas de hechos: hechos_produccion, hechos_inventario, hechos_costos
para el semestre Jul–Dic 2026.
"""

from __future__ import annotations

import csv
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "operaciones.db"

# (id_sku, nombre_sku, familia, costo_std_unit, precio_venta_unit, stock_minimo, lead_time_dias, ciclo_std_min)
DIM_SKUS = [
    ("SKU-01", "Envase PET 1L Industrial", "Envases", 4.20, 7.50, 12000, 5, 0.08),
    ("SKU-02", "Tapa Rosca Seguridad 38mm", "Cierres", 1.15, 2.30, 25000, 7, 0.04),
    ("SKU-03", "Caja Corrugada Exportación", "Embalaje", 14.50, 24.00, 4000, 4, 0.25),
    ("SKU-04", "Etiqueta Termoencogible Roll", "Etiquetado", 0.85, 1.80, 18000, 6, 0.03),
    ("SKU-05", "Bolsa Laminada 5kg", "Empaque Flexible", 6.40, 11.20, 9000, 8, 0.12),
    ("SKU-06", "Charola Termoformada #4", "Termoformado", 3.90, 6.80, 10000, 5, 0.10),
    ("SKU-07", "Película Stretch 18 Pulgadas", "Embalaje", 95.00, 148.00, 400, 3, 1.50),
    ("SKU-08", "Sello Garantía Térmico", "Cierres", 0.65, 1.45, 20000, 6, 0.02),
]

# (id_linea, nombre_linea, planta, capacidad_nominal_hr)
DIM_LINEAS = [
    ("L1", "Línea 1 - Envasado y Soplado", "Planta Norte Guaymas", 850),
    ("L2", "Línea 2 - Empaque y Embalaje", "Planta Norte Guaymas", 600),
    ("L3", "Línea 3 - Extrusión y Sellado", "Planta Sur Empalme", 720),
]

TURNOS = ["Matutino", "Vespertino", "Nocturno"]
MESES = ["2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12"]


def generar_datos() -> None:
    """Genera las 2 dimensiones y las 3 tablas de hechos en SQLite y CSV."""
    random.seed(2026)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # 1. hechos_produccion (240 corridas Jul-Dic 2026)
    fecha_base = date(2026, 7, 1)
    hechos_prod: list[dict[str, object]] = []
    for i in range(1, 241):
        fecha_corr = fecha_base + timedelta(days=random.randint(0, 180))
        linea = random.choice(DIM_LINEAS)
        turno = random.choice(TURNOS)
        sku = random.choice(DIM_SKUS)

        hrs_prog = 8.0
        # Turno Nocturno tiene más paros no planeados y mayor merma (hallazgo realista)
        if turno == "Nocturno":
            hrs_paro = round(random.uniform(0.6, 2.2), 2)
            factor_vel = random.uniform(0.76, 0.89)
            tasa_scrap = random.uniform(0.035, 0.075)
            operadores = random.choice([4, 5])
        elif turno == "Vespertino":
            hrs_paro = round(random.uniform(0.3, 1.4), 2)
            factor_vel = random.uniform(0.84, 0.95)
            tasa_scrap = random.uniform(0.018, 0.040)
            operadores = random.choice([5, 6])
        else:
            hrs_paro = round(random.uniform(0.1, 1.0), 2)
            factor_vel = random.uniform(0.89, 0.98)
            tasa_scrap = random.uniform(0.010, 0.028)
            operadores = random.choice([5, 6])

        hrs_operativas = max(hrs_prog - hrs_paro, 0.5)
        piezas_tot = int(round(hrs_operativas * linea[3] * factor_vel))
        piezas_def = int(round(piezas_tot * tasa_scrap))

        hechos_prod.append({
            "id_corrida": i,
            "fecha": fecha_corr.isoformat(),
            "mes": fecha_corr.strftime("%Y-%m"),
            "id_linea": linea[0],
            "turno": turno,
            "id_sku": sku[0],
            "horas_programadas": hrs_prog,
            "horas_paro_no_plan": hrs_paro,
            "piezas_producidas": piezas_tot,
            "piezas_defectuosas": piezas_def,
            "operadores": operadores,
        })

    # 2. hechos_inventario (48 cortes mensuales: 6 meses x 8 SKUs)
    hechos_inv: list[dict[str, object]] = []
    id_inv = 1
    for mes in MESES:
        for sku in DIM_SKUS:
            id_sku, _, _, costo_std, _, stock_min, _, _ = sku
            consumo = random.randint(int(stock_min * 1.4), int(stock_min * 2.8))

            # SKU-02 y SKU-05 sufren quiebres frecuentes; SKU-07 tiene sobreinventario
            if id_sku in {"SKU-02", "SKU-05"}:
                stock_final = random.randint(int(stock_min * 0.25), int(stock_min * 0.95))
                dias_quiebre = random.randint(2, 6)
            elif id_sku == "SKU-07":
                stock_final = random.randint(int(stock_min * 3.5), int(stock_min * 5.2))
                dias_quiebre = 0
            else:
                stock_final = random.randint(int(stock_min * 0.9), int(stock_min * 2.1))
                dias_quiebre = 1 if stock_final < stock_min else 0

            hechos_inv.append({
                "id_corte": id_inv,
                "mes": mes,
                "id_sku": id_sku,
                "stock_final": stock_final,
                "consumo_mensual": consumo,
                "costo_unitario_inv": costo_std,
                "dias_quiebre_stock": dias_quiebre,
            })
            id_inv += 1

    # 3. hechos_costos (48 cierres mensuales de costeo: 6 meses x 8 SKUs)
    hechos_costos: list[dict[str, object]] = []
    id_cos = 1
    for mes in MESES:
        for sku in DIM_SKUS:
            id_sku, _, _, costo_std, _, stock_min, _, _ = sku
            unidades_buenas = random.randint(int(stock_min * 1.2), int(stock_min * 2.5))
            costo_std_total = unidades_buenas * costo_std

            # En Nov-Dic o en SKU-03 / SKU-05 sube el costo real por merma/materia prima
            variacion = random.uniform(1.03, 1.14) if (mes in {"2026-11", "2026-12"} or id_sku in {"SKU-03", "SKU-05"}) else random.uniform(0.97, 1.05)
            costo_real_total = costo_std_total * variacion

            hechos_costos.append({
                "id_costeo": id_cos,
                "mes": mes,
                "id_sku": id_sku,
                "unidades_buenas": unidades_buenas,
                "costo_material_real": round(costo_real_total * 0.62, 2),
                "costo_mo_real": round(costo_real_total * 0.24, 2),
                "costo_indirecto_real": round(costo_real_total * 0.14, 2),
            })
            id_cos += 1

    # Exportar CSVs
    def escribir_csv(nombre: str, headers: list[str], rows: list[dict[str, object]] | list[tuple]) -> None:
        with (DATA_DIR / nombre).open("w", newline="", encoding="utf-8") as f:
            if rows and isinstance(rows[0], dict):
                w = csv.DictWriter(f, fieldnames=headers)
                w.writeheader()
                w.writerows(rows)
            else:
                w = csv.writer(f)
                w.writerow(headers)
                w.writerows(rows)

    escribir_csv("dim_skus.csv", ["id_sku", "nombre_sku", "familia", "costo_std_unit", "precio_venta_unit", "stock_minimo", "lead_time_dias", "ciclo_std_min"], DIM_SKUS)
    escribir_csv("dim_lineas.csv", ["id_linea", "nombre_linea", "planta", "capacidad_nominal_hr"], DIM_LINEAS)
    escribir_csv("hechos_produccion.csv", list(hechos_prod[0].keys()), hechos_prod)
    escribir_csv("hechos_inventario.csv", list(hechos_inv[0].keys()), hechos_inv)
    escribir_csv("hechos_costos.csv", list(hechos_costos[0].keys()), hechos_costos)

    # Crear SQLite
    if DB_PATH.exists():
        DB_PATH.unlink()

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.executescript(
            """
            CREATE TABLE dim_skus (
                id_sku TEXT PRIMARY KEY,
                nombre_sku TEXT NOT NULL,
                familia TEXT NOT NULL,
                costo_std_unit REAL NOT NULL,
                precio_venta_unit REAL NOT NULL,
                stock_minimo INTEGER NOT NULL,
                lead_time_dias INTEGER NOT NULL,
                ciclo_std_min REAL NOT NULL
            );

            CREATE TABLE dim_lineas (
                id_linea TEXT PRIMARY KEY,
                nombre_linea TEXT NOT NULL,
                planta TEXT NOT NULL,
                capacidad_nominal_hr INTEGER NOT NULL
            );

            CREATE TABLE hechos_produccion (
                id_corrida INTEGER PRIMARY KEY,
                fecha TEXT NOT NULL,
                mes TEXT NOT NULL,
                id_linea TEXT NOT NULL,
                turno TEXT NOT NULL,
                id_sku TEXT NOT NULL,
                horas_programadas REAL NOT NULL,
                horas_paro_no_plan REAL NOT NULL,
                piezas_producidas INTEGER NOT NULL,
                piezas_defectuosas INTEGER NOT NULL,
                operadores INTEGER NOT NULL
            );

            CREATE TABLE hechos_inventario (
                id_corte INTEGER PRIMARY KEY,
                mes TEXT NOT NULL,
                id_sku TEXT NOT NULL,
                stock_final INTEGER NOT NULL,
                consumo_mensual INTEGER NOT NULL,
                costo_unitario_inv REAL NOT NULL,
                dias_quiebre_stock INTEGER NOT NULL
            );

            CREATE TABLE hechos_costos (
                id_costeo INTEGER PRIMARY KEY,
                mes TEXT NOT NULL,
                id_sku TEXT NOT NULL,
                unidades_buenas INTEGER NOT NULL,
                costo_material_real REAL NOT NULL,
                costo_mo_real REAL NOT NULL,
                costo_indirecto_real REAL NOT NULL
            );
            """
        )
        cur.executemany("INSERT INTO dim_skus VALUES (?, ?, ?, ?, ?, ?, ?, ?)", DIM_SKUS)
        cur.executemany("INSERT INTO dim_lineas VALUES (?, ?, ?, ?)", DIM_LINEAS)
        cur.executemany(
            "INSERT INTO hechos_produccion VALUES (:id_corrida, :fecha, :mes, :id_linea, :turno, :id_sku, :horas_programadas, :horas_paro_no_plan, :piezas_producidas, :piezas_defectuosas, :operadores)",
            hechos_prod,
        )
        cur.executemany(
            "INSERT INTO hechos_inventario VALUES (:id_corte, :mes, :id_sku, :stock_final, :consumo_mensual, :costo_unitario_inv, :dias_quiebre_stock)",
            hechos_inv,
        )
        cur.executemany(
            "INSERT INTO hechos_costos VALUES (:id_costeo, :mes, :id_sku, :unidades_buenas, :costo_material_real, :costo_mo_real, :costo_indirecto_real)",
            hechos_costos,
        )
        conn.commit()

    print(
        f"Generado {DB_PATH}: {len(DIM_SKUS)} SKUs, {len(DIM_LINEAS)} líneas, "
        f"{len(hechos_prod)} corridas prod, {len(hechos_inv)} cortes inv, {len(hechos_costos)} costeos."
    )


if __name__ == "__main__":
    generar_datos()
