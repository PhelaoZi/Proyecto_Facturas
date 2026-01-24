---
name: analisis-ventas
description: Analiza ventas, tendencias y métricas de negocio. Usa para reportes de ventas, comparativas de períodos, o análisis de clientes.
---

# Skill: Análisis de Ventas

## Contexto
Este skill proporciona capacidades de análisis de datos de ventas para una cervecería artesanal chilena.
Los datos provienen de facturas DTE procesadas y almacenadas en PostgreSQL.

## Capacidades
1. Reportes de ventas por período
2. Comparativas mes a mes / año a año
3. Análisis de clientes (top, frecuencia, LTV)
4. Tendencias de productos
5. Análisis geográfico por comuna
6. Cálculo de métricas KPI

## Conexión a Datos
```
Host: localhost
Puerto: 5432
Base de datos: dte_facturas_chile
Usuario MCP: mcp_readonly
```

## Métricas Clave (KPIs)

### Facturación
- **Total Facturado**: `SUM(monto_total)` de tabla ventas
- **Promedio por Factura (Ticket)**: `AVG(monto_total)`
- **Facturas Emitidas**: `COUNT(*)` de ventas

### Clientes
- **Clientes Únicos**: `COUNT(DISTINCT rut_cliente)`
- **Clientes Nuevos**: Primera compra en período
- **Clientes Recurrentes**: Más de 1 compra

### Productos
- **Productos por Factura**: Promedio de items por folio
- **Producto Estrella**: Mayor ingreso total
- **Diversidad**: Productos únicos vendidos

## Queries SQL Frecuentes

### Top 10 Clientes por Facturación
```sql
SELECT
    c.rut_cliente,
    c.razon_social,
    COUNT(v.folio) as num_facturas,
    SUM(v.monto_total) as total_facturado
FROM ventas v
JOIN clientes c ON v.rut_cliente = c.rut_cliente
GROUP BY c.rut_cliente, c.razon_social
ORDER BY total_facturado DESC
LIMIT 10;
```

### Ventas por Mes (último año)
```sql
SELECT
    DATE_TRUNC('month', fecha) as mes,
    COUNT(*) as num_facturas,
    SUM(monto_neto) as neto,
    SUM(iva) as iva,
    SUM(monto_total) as total
FROM ventas
WHERE fecha >= CURRENT_DATE - INTERVAL '12 months'
GROUP BY mes
ORDER BY mes DESC;
```

### Comparativa Mes Actual vs Anterior
```sql
WITH mes_actual AS (
    SELECT SUM(monto_total) as total
    FROM ventas
    WHERE DATE_TRUNC('month', fecha) = DATE_TRUNC('month', CURRENT_DATE)
),
mes_anterior AS (
    SELECT SUM(monto_total) as total
    FROM ventas
    WHERE DATE_TRUNC('month', fecha) = DATE_TRUNC('month', CURRENT_DATE - INTERVAL '1 month')
)
SELECT
    ma.total as mes_actual,
    mp.total as mes_anterior,
    ROUND(((ma.total - mp.total) / mp.total * 100), 2) as variacion_pct
FROM mes_actual ma, mes_anterior mp;
```

### Productos Más Vendidos (por unidades)
```sql
SELECT
    nombre_producto,
    SUM(cantidad) as unidades_vendidas,
    SUM(total_linea) as ingresos_totales,
    COUNT(DISTINCT folio) as facturas_con_producto
FROM productos
GROUP BY nombre_producto
ORDER BY unidades_vendidas DESC
LIMIT 20;
```

### Productos Más Rentables (por ingresos)
```sql
SELECT
    nombre_producto,
    SUM(total_linea) as ingresos_totales,
    SUM(cantidad) as unidades,
    ROUND(SUM(total_linea) / SUM(cantidad), 0) as precio_promedio
FROM productos
GROUP BY nombre_producto
ORDER BY ingresos_totales DESC
LIMIT 20;
```

### Ventas por Comuna
```sql
SELECT
    c.comuna,
    COUNT(v.folio) as num_facturas,
    SUM(v.monto_total) as total_facturado,
    COUNT(DISTINCT c.rut_cliente) as clientes
FROM ventas v
JOIN clientes c ON v.rut_cliente = c.rut_cliente
WHERE c.comuna IS NOT NULL
GROUP BY c.comuna
ORDER BY total_facturado DESC;
```

### Ventas por Día de la Semana
```sql
SELECT
    EXTRACT(DOW FROM fecha) as dia_semana,
    CASE EXTRACT(DOW FROM fecha)
        WHEN 0 THEN 'Domingo'
        WHEN 1 THEN 'Lunes'
        WHEN 2 THEN 'Martes'
        WHEN 3 THEN 'Miércoles'
        WHEN 4 THEN 'Jueves'
        WHEN 5 THEN 'Viernes'
        WHEN 6 THEN 'Sábado'
    END as nombre_dia,
    COUNT(*) as facturas,
    SUM(monto_total) as total
FROM ventas
GROUP BY dia_semana, nombre_dia
ORDER BY dia_semana;
```

## Vistas Materializadas

### resumen_ventas_por_cliente
Agregación de ventas totales por cada cliente.
```sql
SELECT * FROM resumen_ventas_por_cliente ORDER BY total_ventas DESC;
```

### productos_mas_vendidos
Ranking de productos por cantidad y monto.
```sql
SELECT * FROM productos_mas_vendidos LIMIT 10;
```

### ventas_mensuales
Resumen mensual de ventas.
```sql
SELECT * FROM ventas_mensuales ORDER BY mes DESC;
```

### ventas_por_comuna
Distribución geográfica de ventas.
```sql
SELECT * FROM ventas_por_comuna ORDER BY total DESC;
```

## Formato de Reportes

### Reporte Semanal
```markdown
# Reporte Semanal de Ventas
**Período**: [Fecha inicio] - [Fecha fin]

## Resumen Ejecutivo
- Total Facturado: $X.XXX.XXX CLP
- Facturas Emitidas: XX
- Ticket Promedio: $XX.XXX CLP
- Variación vs semana anterior: +/-XX%

## Top 5 Clientes
| Cliente | RUT | Total |
|---------|-----|-------|
| ...     | ... | ...   |

## Productos Destacados
| Producto | Unidades | Ingresos |
|----------|----------|----------|
| ...      | ...      | ...      |

## Alertas
- [Cualquier anomalía detectada]
```

## Consideraciones
- Moneda: CLP (Peso Chileno) sin decimales
- Fechas: Formato DD-MM-YYYY para visualización
- IVA: Siempre 19% sobre monto neto
- Período fiscal: Año calendario (Enero-Diciembre)
