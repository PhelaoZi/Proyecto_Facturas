---
name: procesar-facturas-mes
description: Procesa todas las facturas de un mes, genera reportes y actualiza base de datos
---

# Workflow: Procesamiento Mensual de Facturas

## Descripción
Este workflow guía el proceso completo de procesar las facturas DTE de un mes,
desde la carga de XMLs hasta la generación del reporte final.

## Pre-requisitos
- [ ] PostgreSQL corriendo
- [ ] Carpeta con XMLs del mes lista
- [ ] Entorno virtual Python activado

---

## Paso 1: Verificar Estado Inicial

### 1.1 Verificar conexión a PostgreSQL
```bash
python database/test_connection.py
```

### 1.2 Contar registros actuales
```sql
SELECT
    COUNT(*) as facturas_existentes,
    MAX(fecha) as ultima_fecha,
    MAX(folio) as ultimo_folio
FROM ventas;
```

### 1.3 Verificar carpeta de XMLs
- Ubicar carpeta con facturas del mes
- Contar archivos XML pendientes
- Verificar que no haya archivos corruptos

---

## Paso 2: Ejecutar Procesamiento

### 2.1 Iniciar aplicación Streamlit
```bash
streamlit run app.py
```

### 2.2 En la aplicación
1. Ir a Tab **"Procesar Facturas"**
2. Seleccionar carpeta de XMLs
3. Ejecutar procesamiento
4. Revisar log de errores si los hay

### 2.3 Verificar deduplicación
- Confirmar que no se duplicaron folios
- Revisar mensaje de "registros insertados"

---

## Paso 3: Validar Datos Insertados

### 3.1 Contar nuevos registros
```sql
SELECT
    COUNT(*) as total_facturas,
    SUM(monto_total) as total_facturado
FROM ventas
WHERE DATE_TRUNC('month', fecha) = DATE_TRUNC('month', CURRENT_DATE);
```

### 3.2 Verificar integridad referencial
```sql
-- Facturas sin cliente
SELECT COUNT(*) FROM ventas v
WHERE NOT EXISTS (SELECT 1 FROM clientes c WHERE c.rut_cliente = v.rut_cliente);

-- Productos sin factura
SELECT COUNT(*) FROM productos p
WHERE NOT EXISTS (SELECT 1 FROM ventas v WHERE v.folio = p.folio);
```

### 3.3 Verificar cuadratura IVA
```sql
SELECT
    SUM(monto_neto) as neto,
    SUM(iva) as iva,
    SUM(monto_total) as total,
    ROUND(SUM(monto_neto) * 0.19, 0) as iva_esperado,
    SUM(iva) - ROUND(SUM(monto_neto) * 0.19, 0) as diferencia
FROM ventas
WHERE DATE_TRUNC('month', fecha) = DATE_TRUNC('month', CURRENT_DATE);
```

---

## Paso 4: Generar Reporte del Mes

### 4.1 Obtener métricas principales
```sql
SELECT
    DATE_TRUNC('month', fecha) as periodo,
    COUNT(*) as num_facturas,
    COUNT(DISTINCT rut_cliente) as clientes_unicos,
    SUM(monto_neto) as total_neto,
    SUM(iva) as total_iva,
    SUM(monto_total) as total_facturado,
    AVG(monto_total) as ticket_promedio
FROM ventas
WHERE DATE_TRUNC('month', fecha) = DATE_TRUNC('month', CURRENT_DATE)
GROUP BY periodo;
```

### 4.2 Top 5 clientes del mes
```sql
SELECT
    c.razon_social,
    COUNT(v.folio) as facturas,
    SUM(v.monto_total) as total
FROM ventas v
JOIN clientes c ON v.rut_cliente = c.rut_cliente
WHERE DATE_TRUNC('month', v.fecha) = DATE_TRUNC('month', CURRENT_DATE)
GROUP BY c.razon_social
ORDER BY total DESC
LIMIT 5;
```

### 4.3 Comparativa vs mes anterior
```sql
WITH actual AS (
    SELECT SUM(monto_total) as total
    FROM ventas
    WHERE DATE_TRUNC('month', fecha) = DATE_TRUNC('month', CURRENT_DATE)
),
anterior AS (
    SELECT SUM(monto_total) as total
    FROM ventas
    WHERE DATE_TRUNC('month', fecha) = DATE_TRUNC('month', CURRENT_DATE - INTERVAL '1 month')
)
SELECT
    actual.total as mes_actual,
    anterior.total as mes_anterior,
    actual.total - anterior.total as diferencia,
    ROUND((actual.total - anterior.total) / anterior.total * 100, 1) as variacion_pct
FROM actual, anterior;
```

---

## Paso 5: Backup y Sincronización

### 5.1 Exportar Excel actualizado
- Descargar desde Tab "Visualizar Datos"
- Guardar como `base_datos_ventas_YYYYMM.xlsx`

### 5.2 Sincronizar con Google Sheets (opcional)
- Si está configurado GOOGLE_APPS_SCRIPT_URL
- Ejecutar sincronización desde la app

### 5.3 Respaldar XMLs procesados
- Mover XMLs a carpeta de respaldo
- Nombrar carpeta: `XMLs_procesados_YYYYMM`

---

## Paso 6: Documentar y Cerrar

### 6.1 Generar reporte final
Crear archivo: `reports/mensual_YYYYMM.md`

```markdown
# Reporte Mensual de Facturación
**Período**: [Mes Año]
**Fecha generación**: [Fecha actual]

## Resumen
- Facturas procesadas: XX
- Total facturado: $X.XXX.XXX
- Clientes únicos: XX
- Ticket promedio: $XX.XXX

## Comparativa
- Mes anterior: $X.XXX.XXX
- Variación: +/-XX%

## Top 5 Clientes
[Tabla]

## Observaciones
[Notas relevantes]
```

### 6.2 Actualizar vistas materializadas
```sql
REFRESH MATERIALIZED VIEW resumen_ventas_por_cliente;
REFRESH MATERIALIZED VIEW productos_mas_vendidos;
REFRESH MATERIALIZED VIEW ventas_mensuales;
REFRESH MATERIALIZED VIEW ventas_por_comuna;
```

---

## Checklist Final
- [ ] XMLs procesados sin errores
- [ ] Datos validados en PostgreSQL
- [ ] Cuadratura IVA correcta
- [ ] Reporte mensual generado
- [ ] Backup Excel creado
- [ ] XMLs respaldados
- [ ] Vistas materializadas actualizadas
