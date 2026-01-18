# Consultas SQL de Ejemplo - Sistema de Facturas DTE Chile

Este documento contiene ejemplos de consultas SQL útiles para analizar las facturas almacenadas en PostgreSQL.

**Nota:** Estas consultas también pueden ejecutarse mediante lenguaje natural con MCP (Model Context Protocol) configurado en Claude Code CLI.

---

## Tabla de Contenidos

1. [Reportes de Ventas](#reportes-de-ventas)
2. [Análisis de Clientes](#análisis-de-clientes)
3. [Análisis de Productos](#análisis-de-productos)
4. [Consultas Temporales](#consultas-temporales)
5. [Análisis Geográfico](#análisis-geográfico)
6. [Consultas Avanzadas](#consultas-avanzadas)

---

## Reportes de Ventas

### 1. Total de facturas procesadas
```sql
SELECT COUNT(*) AS total_facturas
FROM ventas;
```

### 2. Monto total facturado
```sql
SELECT
    SUM(monto_total) AS total_facturado,
    SUM(monto_neto) AS total_neto,
    SUM(iva) AS total_iva
FROM ventas;
```

### 3. Facturación por mes
```sql
SELECT
    DATE_TRUNC('month', fecha) AS mes,
    COUNT(*) AS cantidad_facturas,
    SUM(monto_total) AS total_facturado,
    AVG(monto_total) AS promedio_factura
FROM ventas
GROUP BY DATE_TRUNC('month', fecha)
ORDER BY mes DESC;
```

### 4. Facturación por año
```sql
SELECT
    EXTRACT(YEAR FROM fecha) AS año,
    COUNT(*) AS cantidad_facturas,
    SUM(monto_total) AS total_facturado,
    ROUND(AVG(monto_total), 0) AS promedio_factura
FROM ventas
GROUP BY EXTRACT(YEAR FROM fecha)
ORDER BY año DESC;
```

### 5. Top 10 facturas más grandes
```sql
SELECT
    folio,
    fecha,
    rut_cliente,
    razon_social_receptor,
    monto_total
FROM ventas
ORDER BY monto_total DESC
LIMIT 10;
```

### 6. Facturas del último mes
```sql
SELECT
    folio,
    fecha,
    rut_cliente,
    monto_total
FROM ventas
WHERE fecha >= CURRENT_DATE - INTERVAL '1 month'
ORDER BY fecha DESC;
```

---

## Análisis de Clientes

### 7. Top 10 clientes por facturación total
```sql
SELECT
    rut_cliente,
    razon_social,
    total_facturas,
    total_facturado
FROM resumen_ventas_por_cliente
ORDER BY total_facturado DESC
LIMIT 10;
```

### 8. Clientes con más de X facturas
```sql
SELECT
    c.rut_cliente,
    c.razon_social,
    COUNT(v.folio) AS cantidad_facturas,
    SUM(v.monto_total) AS total_facturado
FROM clientes c
INNER JOIN ventas v ON c.rut_cliente = v.rut_cliente
GROUP BY c.rut_cliente, c.razon_social
HAVING COUNT(v.folio) > 5
ORDER BY cantidad_facturas DESC;
```

### 9. Clientes que no han comprado en los últimos 6 meses
```sql
SELECT
    c.rut_cliente,
    c.razon_social,
    MAX(v.fecha) AS ultima_compra,
    CURRENT_DATE - MAX(v.fecha) AS dias_sin_comprar
FROM clientes c
INNER JOIN ventas v ON c.rut_cliente = v.rut_cliente
GROUP BY c.rut_cliente, c.razon_social
HAVING MAX(v.fecha) < CURRENT_DATE - INTERVAL '6 months'
ORDER BY ultima_compra ASC;
```

### 10. Clientes nuevos del último mes
```sql
SELECT
    c.rut_cliente,
    c.razon_social,
    MIN(v.fecha) AS primera_compra
FROM clientes c
INNER JOIN ventas v ON c.rut_cliente = v.rut_cliente
GROUP BY c.rut_cliente, c.razon_social
HAVING MIN(v.fecha) >= CURRENT_DATE - INTERVAL '1 month'
ORDER BY primera_compra DESC;
```

### 11. Ticket promedio por cliente
```sql
SELECT
    c.rut_cliente,
    c.razon_social,
    COUNT(v.folio) AS cantidad_facturas,
    ROUND(AVG(v.monto_total), 0) AS ticket_promedio,
    MAX(v.monto_total) AS ticket_maximo,
    MIN(v.monto_total) AS ticket_minimo
FROM clientes c
INNER JOIN ventas v ON c.rut_cliente = v.rut_cliente
GROUP BY c.rut_cliente, c.razon_social
HAVING COUNT(v.folio) >= 3
ORDER BY ticket_promedio DESC;
```

---

## Análisis de Productos

### 12. Productos más vendidos por cantidad
```sql
SELECT
    nombre_producto,
    cantidad_total_vendida,
    apariciones_en_facturas,
    monto_total_vendido
FROM productos_mas_vendidos
ORDER BY cantidad_total_vendida DESC
LIMIT 20;
```

### 13. Productos más vendidos por monto
```sql
SELECT
    nombre_producto,
    monto_total_vendido,
    cantidad_total_vendida,
    precio_unitario_promedio
FROM productos_mas_vendidos
ORDER BY monto_total_vendido DESC
LIMIT 20;
```

### 14. Productos con mayor precio unitario promedio
```sql
SELECT
    nombre_producto,
    ROUND(precio_unitario_promedio, 0) AS precio_promedio,
    cantidad_total_vendida,
    apariciones_en_facturas
FROM productos_mas_vendidos
WHERE apariciones_en_facturas >= 5
ORDER BY precio_unitario_promedio DESC
LIMIT 20;
```

### 15. Búsqueda de productos por nombre (case-insensitive)
```sql
SELECT DISTINCT
    nombre_producto,
    SUM(cantidad) AS cantidad_total,
    COUNT(DISTINCT folio) AS facturas
FROM productos
WHERE nombre_producto ILIKE '%laptop%'
GROUP BY nombre_producto
ORDER BY cantidad_total DESC;
```

### 16. Productos vendidos en el último mes
```sql
SELECT DISTINCT
    p.nombre_producto,
    SUM(p.cantidad) AS cantidad_vendida,
    SUM(p.total_linea) AS monto_total
FROM productos p
INNER JOIN ventas v ON p.folio = v.folio
WHERE v.fecha >= CURRENT_DATE - INTERVAL '1 month'
GROUP BY p.nombre_producto
ORDER BY monto_total DESC;
```

---

## Consultas Temporales

### 17. Comparación mes a mes (crecimiento)
```sql
WITH ventas_mensuales AS (
    SELECT
        DATE_TRUNC('month', fecha) AS mes,
        SUM(monto_total) AS total_mes
    FROM ventas
    GROUP BY DATE_TRUNC('month', fecha)
)
SELECT
    mes,
    total_mes,
    LAG(total_mes) OVER (ORDER BY mes) AS mes_anterior,
    total_mes - LAG(total_mes) OVER (ORDER BY mes) AS diferencia,
    ROUND(
        ((total_mes - LAG(total_mes) OVER (ORDER BY mes)) /
         NULLIF(LAG(total_mes) OVER (ORDER BY mes), 0)) * 100,
        2
    ) AS porcentaje_crecimiento
FROM ventas_mensuales
ORDER BY mes DESC;
```

### 18. Ventas por día de la semana
```sql
SELECT
    TO_CHAR(fecha, 'Day') AS dia_semana,
    EXTRACT(DOW FROM fecha) AS numero_dia,
    COUNT(*) AS cantidad_facturas,
    SUM(monto_total) AS total_facturado
FROM ventas
GROUP BY TO_CHAR(fecha, 'Day'), EXTRACT(DOW FROM fecha)
ORDER BY numero_dia;
```

### 19. Ventas por trimestre
```sql
SELECT
    EXTRACT(YEAR FROM fecha) AS año,
    EXTRACT(QUARTER FROM fecha) AS trimestre,
    COUNT(*) AS cantidad_facturas,
    SUM(monto_total) AS total_facturado
FROM ventas
GROUP BY EXTRACT(YEAR FROM fecha), EXTRACT(QUARTER FROM fecha)
ORDER BY año DESC, trimestre DESC;
```

### 20. Comparar mismo mes en años diferentes
```sql
SELECT
    EXTRACT(YEAR FROM fecha) AS año,
    EXTRACT(MONTH FROM fecha) AS mes,
    COUNT(*) AS cantidad_facturas,
    SUM(monto_total) AS total_facturado
FROM ventas
WHERE EXTRACT(MONTH FROM fecha) = 1  -- Enero
GROUP BY EXTRACT(YEAR FROM fecha), EXTRACT(MONTH FROM fecha)
ORDER BY año DESC;
```

---

## Análisis Geográfico

### 21. Ventas por comuna
```sql
SELECT * FROM ventas_por_comuna
ORDER BY total_facturado DESC
LIMIT 20;
```

### 22. Clientes por comuna
```sql
SELECT
    comuna,
    COUNT(*) AS cantidad_clientes
FROM clientes
WHERE comuna IS NOT NULL
GROUP BY comuna
ORDER BY cantidad_clientes DESC;
```

### 23. Ticket promedio por comuna
```sql
SELECT
    c.comuna,
    COUNT(v.folio) AS cantidad_facturas,
    ROUND(AVG(v.monto_total), 0) AS ticket_promedio
FROM clientes c
INNER JOIN ventas v ON c.rut_cliente = v.rut_cliente
WHERE c.comuna IS NOT NULL
GROUP BY c.comuna
HAVING COUNT(v.folio) >= 10
ORDER BY ticket_promedio DESC;
```

---

## Consultas Avanzadas

### 24. Clientes que compraron producto X pero no producto Y
```sql
SELECT DISTINCT
    c.rut_cliente,
    c.razon_social
FROM clientes c
WHERE EXISTS (
    SELECT 1
    FROM productos p
    INNER JOIN ventas v ON p.folio = v.folio
    WHERE v.rut_cliente = c.rut_cliente
    AND p.nombre_producto ILIKE '%producto_x%'
)
AND NOT EXISTS (
    SELECT 1
    FROM productos p
    INNER JOIN ventas v ON p.folio = v.folio
    WHERE v.rut_cliente = c.rut_cliente
    AND p.nombre_producto ILIKE '%producto_y%'
);
```

### 25. Análisis RFM simplificado (Recency, Frequency, Monetary)
```sql
SELECT
    c.rut_cliente,
    c.razon_social,
    -- Recency: días desde última compra
    CURRENT_DATE - MAX(v.fecha) AS dias_ultima_compra,
    -- Frequency: cantidad de compras
    COUNT(v.folio) AS cantidad_compras,
    -- Monetary: valor total de compras
    SUM(v.monto_total) AS valor_total_compras,
    -- Promedio
    ROUND(AVG(v.monto_total), 0) AS ticket_promedio
FROM clientes c
INNER JOIN ventas v ON c.rut_cliente = v.rut_cliente
GROUP BY c.rut_cliente, c.razon_social
ORDER BY valor_total_compras DESC;
```

### 26. Facturas con productos de alto valor (> promedio)
```sql
WITH precio_promedio AS (
    SELECT AVG(precio_unitario) AS promedio_global
    FROM productos
)
SELECT
    v.folio,
    v.fecha,
    v.rut_cliente,
    v.monto_total,
    COUNT(p.id) AS productos_alto_valor
FROM ventas v
INNER JOIN productos p ON v.folio = p.folio
CROSS JOIN precio_promedio pp
WHERE p.precio_unitario > pp.promedio_global
GROUP BY v.folio, v.fecha, v.rut_cliente, v.monto_total
ORDER BY productos_alto_valor DESC;
```

### 27. Crecimiento acumulado por mes
```sql
SELECT
    DATE_TRUNC('month', fecha) AS mes,
    SUM(monto_total) AS total_mes,
    SUM(SUM(monto_total)) OVER (ORDER BY DATE_TRUNC('month', fecha)) AS acumulado
FROM ventas
GROUP BY DATE_TRUNC('month', fecha)
ORDER BY mes;
```

### 28. Top productos por cliente específico
```sql
SELECT
    p.nombre_producto,
    SUM(p.cantidad) AS cantidad_total,
    SUM(p.total_linea) AS monto_total,
    COUNT(DISTINCT v.folio) AS facturas
FROM productos p
INNER JOIN ventas v ON p.folio = v.folio
WHERE v.rut_cliente = '12345678-9'
GROUP BY p.nombre_producto
ORDER BY monto_total DESC
LIMIT 10;
```

### 29. Clientes con comportamiento atípico (valores > 2 desviaciones estándar)
```sql
WITH estadisticas AS (
    SELECT
        AVG(monto_total) AS promedio,
        STDDEV(monto_total) AS desviacion
    FROM ventas
)
SELECT
    v.folio,
    v.fecha,
    v.rut_cliente,
    c.razon_social,
    v.monto_total,
    ROUND((v.monto_total - e.promedio) / e.desviacion, 2) AS z_score
FROM ventas v
INNER JOIN clientes c ON v.rut_cliente = c.rut_cliente
CROSS JOIN estadisticas e
WHERE ABS(v.monto_total - e.promedio) > 2 * e.desviacion
ORDER BY ABS(v.monto_total - e.promedio) DESC;
```

### 30. Detalle completo de una factura específica
```sql
SELECT
    v.folio,
    v.fecha,
    c.rut_cliente,
    c.razon_social,
    c.direccion,
    c.comuna,
    v.monto_neto,
    v.iva,
    v.impuesto_adicional,
    v.monto_total,
    -- Productos de la factura (agregado con string_agg)
    STRING_AGG(
        p.nombre_producto || ' (x' || p.cantidad || ') - $' || p.total_linea,
        ', '
    ) AS detalle_productos
FROM ventas v
INNER JOIN clientes c ON v.rut_cliente = c.rut_cliente
LEFT JOIN productos p ON v.folio = p.folio
WHERE v.folio = 12345
GROUP BY v.folio, v.fecha, c.rut_cliente, c.razon_social, c.direccion, c.comuna,
         v.monto_neto, v.iva, v.impuesto_adicional, v.monto_total;
```

---

## Consultas con MCP (Lenguaje Natural)

Una vez configurado el MCP server en Claude Code CLI, puedes hacer consultas en lenguaje natural que serán traducidas automáticamente a SQL:

**Ejemplos de consultas en lenguaje natural:**

- "¿Cuántas facturas procesé este mes?"
- "Muéstrame los 5 clientes con mayor facturación"
- "¿Cuál es el producto más vendido por cantidad?"
- "Dame las ventas mayores a $500,000 en enero 2025"
- "¿Qué clientes compraron en Santiago pero no en Providencia?"
- "Compara las ventas de enero 2024 vs enero 2025"
- "Muéstrame los productos con precio mayor al promedio"
- "¿Cuáles son los clientes que no han comprado en 3 meses?"

---

## Notas Técnicas

### Convenciones de Nombres
- Todas las tablas y columnas usan `snake_case`
- RUT chileno con formato: `12345678-9`
- Montos en CLP (pesos chilenos) sin decimales

### Índices Disponibles
- `clientes(rut_cliente)` - PRIMARY KEY
- `ventas(folio)` - PRIMARY KEY
- `ventas(fecha)` - Índice descendente
- `ventas(rut_cliente)` - Índice FK
- `productos(folio)` - Índice FK
- `productos(nombre_producto)` - Índice GIN (búsqueda de texto)

### Vistas Materializadas
- `resumen_ventas_por_cliente` - Agregado por cliente
- `productos_mas_vendidos` - Agregado por producto
- `ventas_mensuales` - Agregado por mes
- `ventas_por_comuna` - Agregado geográfico

Estas vistas son actualizadas automáticamente y son más rápidas que ejecutar las agregaciones manualmente.

---

**Documentación adicional:**
- [Setup PostgreSQL](setup_postgresql.md) - Guía de instalación
- [Troubleshooting](troubleshooting.md) - Solución de problemas comunes
- [CLAUDE.md](../CLAUDE.md) - Arquitectura completa del sistema

**Última actualización:** Enero 2025
