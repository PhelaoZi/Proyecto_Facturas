---
name: contabilidad-basica
description: Gestiona aspectos contables básicos - IVA, libro de ventas, declaraciones mensuales. Usa para preparar F29 o consultas tributarias.
---

# Skill: Contabilidad Básica Chile

## Contexto
Este skill maneja aspectos contables y tributarios básicos para una empresa chilena.
Se enfoca en el IVA (Impuesto al Valor Agregado) y la preparación de declaraciones.

## Marco Regulatorio
- **Entidad**: SII (Servicio de Impuestos Internos)
- **Ley**: DL 825 sobre IVA
- **Tasa IVA**: 19% (estándar)
- **Declaración**: Formulario 29 (F29) mensual
- **Plazo**: Día 12 del mes siguiente

## Conceptos Clave

### IVA Débito Fiscal (Ventas)
- IVA que se cobra al vender
- Se calcula sobre el monto neto
- Fórmula: `monto_neto * 0.19`

### IVA Crédito Fiscal (Compras)
- IVA que se paga al comprar
- Derecho a rebajar del débito
- Requiere factura válida

### Posición IVA
```
Posición = IVA Débito - IVA Crédito
Si Posición > 0 → Pagar al SII
Si Posición < 0 → Remanente (acumula)
```

## Queries para IVA

### IVA Débito del Mes
```sql
SELECT
    DATE_TRUNC('month', fecha) as periodo,
    COUNT(*) as num_facturas,
    SUM(monto_neto) as base_imponible,
    SUM(iva) as iva_debito
FROM ventas
WHERE DATE_TRUNC('month', fecha) = DATE_TRUNC('month', CURRENT_DATE)
GROUP BY periodo;
```

### IVA Débito por Mes (últimos 12 meses)
```sql
SELECT
    TO_CHAR(fecha, 'YYYY-MM') as periodo,
    SUM(monto_neto) as base_imponible,
    SUM(iva) as iva_debito,
    COUNT(*) as num_facturas
FROM ventas
WHERE fecha >= CURRENT_DATE - INTERVAL '12 months'
GROUP BY TO_CHAR(fecha, 'YYYY-MM')
ORDER BY periodo DESC;
```

### Detalle para Libro de Ventas
```sql
SELECT
    fecha as fecha_emision,
    33 as tipo_dte,  -- Factura electrónica
    folio,
    c.rut_cliente as rut_receptor,
    c.razon_social,
    monto_neto,
    iva,
    monto_total
FROM ventas v
JOIN clientes c ON v.rut_cliente = c.rut_cliente
WHERE DATE_TRUNC('month', fecha) = DATE_TRUNC('month', CURRENT_DATE)
ORDER BY folio;
```

## Formulario 29 (F29)

### Estructura Básica
| Código | Descripción | Origen |
|--------|-------------|--------|
| 501 | Ventas Netas | SUM(monto_neto) facturas |
| 502 | Ventas Exentas | SUM de tipo DTE 34 |
| 538 | IVA Débito Fiscal | SUM(iva) facturas |
| 520 | IVA Crédito Fiscal | De compras (manual) |
| 547 | Total a Pagar | 538 - 520 (si positivo) |

### Query para Datos F29
```sql
SELECT
    -- Línea 501: Ventas afectas netas
    SUM(CASE WHEN tipo_dte = 33 THEN monto_neto ELSE 0 END) as linea_501,

    -- Línea 502: Ventas exentas
    SUM(CASE WHEN tipo_dte = 34 THEN monto_total ELSE 0 END) as linea_502,

    -- Línea 538: IVA Débito
    SUM(CASE WHEN tipo_dte = 33 THEN iva ELSE 0 END) as linea_538,

    -- Número de documentos
    COUNT(*) as num_documentos

FROM ventas
WHERE DATE_TRUNC('month', fecha) = '2025-01-01';  -- Ajustar período
```

## Libro de Ventas

### Columnas Requeridas
1. Fecha de emisión
2. Tipo de documento (33, 34, 61, etc.)
3. Número de folio
4. RUT del receptor
5. Razón social del receptor
6. Monto neto
7. IVA
8. Monto total

### Generar Libro de Ventas
```sql
SELECT
    TO_CHAR(v.fecha, 'DD-MM-YYYY') as fecha,
    33 as tipo_doc,
    v.folio,
    c.rut_cliente as rut,
    c.razon_social,
    v.monto_neto as neto,
    v.iva,
    v.monto_total as total
FROM ventas v
JOIN clientes c ON v.rut_cliente = c.rut_cliente
WHERE v.fecha BETWEEN '2025-01-01' AND '2025-01-31'
ORDER BY v.folio;
```

## Validaciones Tributarias

### Verificar Folios Consecutivos
```sql
WITH folios AS (
    SELECT
        folio,
        LAG(folio) OVER (ORDER BY folio) as folio_anterior
    FROM ventas
    WHERE DATE_TRUNC('month', fecha) = DATE_TRUNC('month', CURRENT_DATE)
)
SELECT *
FROM folios
WHERE folio - folio_anterior > 1;  -- Saltos en folios
```

### Verificar Cuadratura de IVA
```sql
SELECT
    SUM(monto_neto) as total_neto,
    SUM(iva) as total_iva,
    SUM(monto_total) as total_bruto,
    -- Verificar que IVA = 19% del neto
    ROUND(SUM(monto_neto) * 0.19, 0) as iva_calculado,
    SUM(iva) - ROUND(SUM(monto_neto) * 0.19, 0) as diferencia
FROM ventas
WHERE DATE_TRUNC('month', fecha) = DATE_TRUNC('month', CURRENT_DATE);
```

## Tipos de Documentos SII

| Código | Tipo | IVA |
|--------|------|-----|
| 33 | Factura Electrónica | Afecta |
| 34 | Factura Exenta | Exenta |
| 39 | Boleta Electrónica | Afecta |
| 41 | Boleta Exenta | Exenta |
| 56 | Nota de Débito | Afecta |
| 61 | Nota de Crédito | Afecta |

## Plazos Importantes

| Obligación | Plazo |
|------------|-------|
| F29 (IVA mensual) | Día 12 del mes siguiente |
| F22 (Renta anual) | Abril |
| Libros electrónicos | Mensual, junto con F29 |

## Alertas Contables

### Documentos sin IVA correcto
```sql
SELECT folio, monto_neto, iva,
       ROUND(monto_neto * 0.19, 0) as iva_esperado,
       ABS(iva - ROUND(monto_neto * 0.19, 0)) as diferencia
FROM ventas
WHERE ABS(iva - ROUND(monto_neto * 0.19, 0)) > 1;  -- Tolerancia de $1
```

### Facturas del período anterior sin declarar
```sql
SELECT COUNT(*) as pendientes, SUM(monto_total) as monto
FROM ventas
WHERE fecha < DATE_TRUNC('month', CURRENT_DATE)
  AND declarado = false;  -- Requiere campo adicional
```

## Reportes Contables

### Resumen Mensual para Contador
```markdown
# Resumen IVA - [Mes/Año]

## Ventas del Período
- Facturas emitidas: XX
- Monto neto total: $X.XXX.XXX
- IVA débito: $XXX.XXX
- Monto total: $X.XXX.XXX

## Para F29
- Línea 501 (Ventas netas): $X.XXX.XXX
- Línea 538 (IVA débito): $XXX.XXX

## Observaciones
- [Cualquier irregularidad detectada]
```

## Notas Importantes
- Siempre guardar respaldo de los XMLs originales
- Los folios no pueden repetirse ni tener saltos
- El CAF (Código de Autorización de Folios) debe estar vigente
- Conservar documentos por 6 años mínimo
