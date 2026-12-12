-- ============================================================================
-- Módulo 3 (Día 2): SQL Avanzado — OEE y Productividad por Línea y Turno
-- Base de datos: data/operaciones.db
-- ============================================================================

-- 1. OEE (Disponibilidad x Rendimiento x Calidad) y Productividad por Línea y Turno
WITH base_oee AS (
    SELECT
        l.id_linea,
        l.nombre_linea,
        p.turno,
        COUNT(p.id_corrida) AS corridas,
        SUM(p.horas_programadas) AS hrs_prog,
        SUM(p.horas_programadas - p.horas_paro_no_plan) AS hrs_operativas,
        SUM(p.piezas_producidas) AS piezas_tot,
        SUM(p.piezas_producidas - p.piezas_defectuosas) AS piezas_buenas,
        SUM((p.horas_programadas - p.horas_paro_no_plan) * l.capacidad_nominal_hr) AS capacidad_teorica_operativa,
        SUM(p.horas_programadas * p.operadores) AS horas_hombre
    FROM hechos_produccion p
    JOIN dim_lineas l
        ON p.id_linea = l.id_linea
    GROUP BY l.id_linea, l.nombre_linea, p.turno
)
SELECT
    id_linea,
    turno,
    corridas,
    ROUND(100.0 * hrs_operativas / hrs_prog, 2) AS disponibilidad_pct,
    ROUND(100.0 * piezas_tot / capacidad_teorica_operativa, 2) AS rendimiento_pct,
    ROUND(100.0 * piezas_buenas / piezas_tot, 2) AS calidad_pct,
    ROUND(
        100.0 * (hrs_operativas / hrs_prog)
        * (1.0 * piezas_tot / capacidad_teorica_operativa)
        * (1.0 * piezas_buenas / piezas_tot),
        2
    ) AS oee_pct,
    ROUND(1.0 * piezas_buenas / horas_hombre, 1) AS pzas_buenas_por_hh
FROM base_oee
ORDER BY oee_pct ASC;

-- 2. Merma (Scrap) y costo estimado de desperdicio por SKU
SELECT
    s.id_sku,
    s.nombre_sku,
    SUM(p.piezas_producidas) AS producidas,
    SUM(p.piezas_defectuosas) AS defectuosas,
    ROUND(100.0 * SUM(p.piezas_defectuosas) / SUM(p.piezas_producidas), 2) AS merma_pct,
    ROUND(SUM(p.piezas_defectuosas * s.costo_std_unit), 2) AS costo_scrap_mxn
FROM hechos_produccion p
JOIN dim_skus s
    ON p.id_sku = s.id_sku
GROUP BY s.id_sku, s.nombre_sku
ORDER BY costo_scrap_mxn DESC;
