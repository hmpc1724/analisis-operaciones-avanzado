# Módulo 3 — Analista de Operaciones (Proyecto Avanzado: Modelo Estrella)

Proyecto integrador de nivel avanzado que cruza **Producción (OEE), Inventarios (ABC / Rotación / DOH), Productividad por Turno y Costeo Real vs. Estándar** sobre un Modelo Estrella en SQLite y Python (`pandas` + `matplotlib` + `openpyxl` + `Streamlit`).

## Plan de 7 Días (Módulo 3)

- [x] **Día 1:** Diseño de Modelo Estrella (`operaciones.db` + CSVs) con dimensiones (`dim_skus`, `dim_lineas`) y 3 tablas de hechos (`hechos_produccion`, `hechos_inventario`, `hechos_costos`).
- [x] **Día 2:** SQL Avanzado: cálculo de **OEE (Disponibilidad × Rendimiento × Calidad)** y productividad por línea/turno.
- [x] **Día 3:** Python (`pandas`): **Clasificación ABC**, **Rotación de Inventario**, **Días de Inventario (DOH)** y quiebres de stock.
- [x] **Día 4:** Análisis de **Costo Unitario Real vs. Estándar**, variaciones de eficiencia y costo de merma/scrap.
- [x] **Día 5:** Gráficas PNG ejecutivas + Reporte Excel automático multi-hoja.
- [x] **Día 6:** Dashboard Interactivo en **Streamlit** (Producción OEE, Inventarios ABC y Costeo).
- [x] **Día 7:** `README.md` final, Git, simulacro ejecutivo y **Acreditación Completa (Comercial + Mantenimiento + Operaciones)**.

## Hallazgos Clave (Jul–Dic 2026)

1. **Producción (OEE):** Turno **Matutino** opera en `85.01%–86.13%` (sobre meta `80%`), pero **Nocturno** cae a `63.38%–65.29%` (punto crítico: **L3 Nocturno**).
2. **Inventarios:** `SKU-05` (Clase A) y `SKU-02` (Clase B) acumulan **27 días de quiebre** (`DOH` de `11.6` y `5.5` días), mientras `SKU-07` inmoviliza capital (`50.9` días `DOH`, rotación `3.38x`).
3. **Costeo y Scrap:** Fuga operativa de **`$645,603.25 MXN`** (`$147,202.10` sobrecosto vs. estándar + `$498,401.15` scrap), con repunte crítico en **Noviembre (`+6.93%`)** y **Diciembre (`+8.07%`)**.
4. **Foco de Acción:** Estabilizar turno Nocturno (`L3`), reabastecer `SKU-05`/`SKU-02`, controlar scrap de `SKU-07` (`$324,995.00`) y auditar costos de fin de año.

## Cómo ejecutarlo

```bash
python3 python/01_generar_modelo_estrella.py
sqlite3 -header -column data/operaciones.db < sql/01_oee_y_productividad.sql
python3 python/02_inventarios_abc_rotacion.py
python3 python/03_costeo_real_vs_estandar.py
python3 python/04_reporte_excel_y_graficas.py
streamlit run python/05_dashboard_streamlit.py
```
