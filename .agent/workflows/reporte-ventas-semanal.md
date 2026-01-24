---
name: reporte-ventas-semanal
description: Genera reporte semanal de ventas con métricas clave y comparativas
---

# Workflow: Reporte Semanal de Ventas

## Descripción
Genera un reporte semanal con las métricas clave de ventas, comparativas
con la semana anterior, y alertas de negocio.

## Frecuencia
- Ejecutar: Cada lunes
- Período: Lunes a domingo de la semana anterior

---

## Paso 1: Definir Período

### 1.1 Calcular fechas de la semana
```sql
SELECT
    DATE_TRUNC('week', CURRENT_DATE - INTERVAL '1 week') as inicio_semana,
    DATE_TRUNC('week', CURRENT_DATE - INTERVAL '1 week') + INTERVAL '6 days' as fin_semana;
```

### Variables
```
@inicio_semana = Lunes de la semana pasada
@fin_semana = Domingo de la semana pasada
@inicio_anterior = Lunes de hace 2 semanas
@fin_anterior = Domingo de hace 2 semanas
```

---

## Paso 2: Métricas de la Semana

### 2.1 Resumen general
```sql
SELECT
    COUNT(*) as num_facturas,
    COUNT(DISTINCT rut_cliente) as clientes_unicos,
    SUM(monto_total) as total_facturado,
    AVG(monto_total) as ticket_promedio,
    MIN(fecha) as primera_venta,
    MAX(fecha) as ultima_venta
FROM ventas
WHERE fecha BETWEEN @inicio_semana AND @fin_semana;
```

### 2.2 Ventas por día
```sql
SELECT
    fecha,
    CASE EXTRACT(DOW FROM fecha)
        WHEN 1 THEN 'Lunes'
        WHEN 2 THEN 'Martes'
        WHEN 3 THEN 'Miércoles'
        WHEN 4 THEN 'Jueves'
        WHEN 5 THEN 'Viernes'
        WHEN 6 THEN 'Sábado'
        WHEN 0 THEN 'Domingo'
    END as dia,
    COUNT(*) as facturas,
    SUM(monto_total) as total
FROM ventas
WHERE fecha BETWEEN @inicio_semana AND @fin_semana
GROUP BY fecha
ORDER BY fecha;
```

---

## Paso 3: Comparativa con Semana Anterior

### 3.1 Calcular variaciones
```sql
WITH semana_actual AS (
    SELECT
        COUNT(*) as facturas,
        SUM(monto_total) as total,
        AVG(monto_total) as ticket
    FROM ventas
    WHERE fecha BETWEEN @inicio_semana AND @fin_semana
),
semana_anterior AS (
    SELECT
        COUNT(*) as facturas,
        SUM(monto_total) as total,
        AVG(monto_total) as ticket
    FROM ventas
    WHERE fecha BETWEEN @inicio_anterior AND @fin_anterior
)
SELECT
    sa.total as total_actual,
    sp.total as total_anterior,
    sa.total - sp.total as diferencia,
    ROUND((sa.total - sp.total) / NULLIF(sp.total, 0) * 100, 1) as variacion_pct,
    sa.facturas as facturas_actual,
    sp.facturas as facturas_anterior,
    sa.ticket as ticket_actual,
    sp.ticket as ticket_anterior
FROM semana_actual sa, semana_anterior sp;
```

---

## Paso 4: Top Clientes y Productos

### 4.1 Top 5 clientes de la semana
```sql
SELECT
    c.razon_social,
    c.rut_cliente,
    COUNT(v.folio) as num_facturas,
    SUM(v.monto_total) as total_facturado
FROM ventas v
JOIN clientes c ON v.rut_cliente = c.rut_cliente
WHERE v.fecha BETWEEN @inicio_semana AND @fin_semana
GROUP BY c.rut_cliente, c.razon_social
ORDER BY total_facturado DESC
LIMIT 5;
```

### 4.2 Top 5 productos de la semana
```sql
SELECT
    p.nombre_producto,
    SUM(p.cantidad) as unidades,
    SUM(p.total_linea) as ingresos
FROM productos p
JOIN ventas v ON p.folio = v.folio
WHERE v.fecha BETWEEN @inicio_semana AND @fin_semana
GROUP BY p.nombre_producto
ORDER BY ingresos DESC
LIMIT 5;
```

---

## Paso 5: Análisis de Clientes

### 5.1 Clientes nuevos de la semana
```sql
SELECT
    c.rut_cliente,
    c.razon_social,
    MIN(v.fecha) as primera_compra,
    SUM(v.monto_total) as total_inicial
FROM clientes c
JOIN ventas v ON c.rut_cliente = v.rut_cliente
GROUP BY c.rut_cliente, c.razon_social
HAVING MIN(v.fecha) BETWEEN @inicio_semana AND @fin_semana;
```

### 5.2 Clientes recurrentes (compraron esta y semana anterior)
```sql
SELECT COUNT(DISTINCT rut_cliente) as clientes_recurrentes
FROM ventas
WHERE fecha BETWEEN @inicio_semana AND @fin_semana
  AND rut_cliente IN (
      SELECT DISTINCT rut_cliente
      FROM ventas
      WHERE fecha BETWEEN @inicio_anterior AND @fin_anterior
  );
```

---

## Paso 6: Alertas de Negocio

### 6.1 Caída significativa (>20%)
```sql
-- Si variación_pct < -20, generar alerta
```

### 6.2 Clientes premium sin actividad
```sql
SELECT c.rut_cliente, c.razon_social, MAX(v.fecha) as ultima_compra
FROM clientes c
JOIN ventas v ON c.rut_cliente = v.rut_cliente
GROUP BY c.rut_cliente, c.razon_social
HAVING SUM(v.monto_total) > 5000000  -- Clientes premium
   AND MAX(v.fecha) < @inicio_semana;  -- Sin compras esta semana
```

### 6.3 Productos sin movimiento
```sql
SELECT DISTINCT nombre_producto
FROM productos
WHERE nombre_producto NOT IN (
    SELECT DISTINCT p.nombre_producto
    FROM productos p
    JOIN ventas v ON p.folio = v.folio
    WHERE v.fecha BETWEEN @inicio_semana AND @fin_semana
)
ORDER BY nombre_producto;
```

---

## Paso 7: Generar Reporte

### Formato del reporte
Guardar en: `reports/semanal_YYYYMMDD.md`

```markdown
# Reporte Semanal de Ventas
**Período**: [Fecha inicio] - [Fecha fin]
**Generado**: [Fecha actual]

---

## Resumen Ejecutivo

| Métrica | Esta Semana | Semana Anterior | Variación |
|---------|-------------|-----------------|-----------|
| Total Facturado | $X.XXX.XXX | $X.XXX.XXX | +/-XX% |
| Facturas Emitidas | XX | XX | +/-XX% |
| Ticket Promedio | $XX.XXX | $XX.XXX | +/-XX% |
| Clientes Únicos | XX | XX | +/-XX% |

---

## Ventas por Día

| Día | Fecha | Facturas | Total |
|-----|-------|----------|-------|
| Lunes | DD-MM | X | $X.XXX |
| ... | ... | ... | ... |

---

## Top 5 Clientes

| Cliente | Facturas | Total |
|---------|----------|-------|
| [Nombre] | X | $X.XXX |
| ... | ... | ... |

---

## Top 5 Productos

| Producto | Unidades | Ingresos |
|----------|----------|----------|
| [Nombre] | XXX | $X.XXX |
| ... | ... | ... |

---

## Clientes Nuevos
- [Lista de clientes que hicieron su primera compra]

---

## Alertas

### ⚠️ Atención Requerida
- [Alertas generadas]

### ✅ Positivo
- [Logros de la semana]

---

## Recomendaciones
1. [Acciones sugeridas basadas en el análisis]

---
*Generado automáticamente por el sistema de análisis de ventas*
```

---

## Checklist Final
- [ ] Período correctamente definido
- [ ] Métricas calculadas
- [ ] Comparativa generada
- [ ] Top clientes identificados
- [ ] Top productos identificados
- [ ] Alertas verificadas
- [ ] Reporte guardado en /reports
