---
name: gestion-clientes
description: Gestiona información de clientes, segmentación y análisis de comportamiento. Usa para CRM básico, retención, o análisis de cartera.
---

# Skill: Gestión de Clientes

## Contexto
Este skill proporciona capacidades de CRM básico para gestionar la cartera de clientes
de la cervecería artesanal. Los clientes se identifican por su RUT chileno.

## Capacidades
1. Consultar información de clientes por RUT
2. Segmentación por facturación (LTV)
3. Análisis de frecuencia de compra
4. Detección de clientes inactivos
5. Análisis geográfico (comunas)
6. Identificación de clientes en riesgo

## Estructura de Datos de Cliente

```sql
-- Tabla clientes
rut_cliente     VARCHAR(15) PRIMARY KEY  -- Formato: 12.345.678-9
razon_social    VARCHAR(255)             -- Nombre legal
direccion       VARCHAR(500)             -- Dirección completa
comuna          VARCHAR(100)             -- Comuna/ciudad
```

## Segmentación de Clientes

### Por Valor (LTV - Lifetime Value)
| Segmento | Facturación Total | Características |
|----------|-------------------|-----------------|
| **Premium** | > $10.000.000 CLP | Clientes estrella, alta prioridad |
| **Regular** | $1.000.000 - $10.000.000 CLP | Base sólida del negocio |
| **Ocasional** | < $1.000.000 CLP | Potencial de crecimiento |

### Por Frecuencia
| Segmento | Compras/Año | Acción Sugerida |
|----------|-------------|-----------------|
| **Frecuente** | > 5 | Mantener, programa fidelidad |
| **Regular** | 2-5 | Incentivar mayor frecuencia |
| **Esporádico** | 1 | Reactivar, promociones |

### Por Recencia (días desde última compra)
| Estado | Días | Acción |
|--------|------|--------|
| **Activo** | < 30 | Normal |
| **En riesgo** | 30-60 | Seguimiento |
| **Dormido** | 60-90 | Reactivación |
| **Inactivo** | > 90 | Campaña especial |

## Queries SQL Frecuentes

### Buscar Cliente por RUT
```sql
SELECT
    c.*,
    COUNT(v.folio) as total_compras,
    SUM(v.monto_total) as total_facturado,
    MAX(v.fecha) as ultima_compra
FROM clientes c
LEFT JOIN ventas v ON c.rut_cliente = v.rut_cliente
WHERE c.rut_cliente = '12345678-9'
GROUP BY c.rut_cliente;
```

### Clientes Inactivos (sin compras en 90 días)
```sql
SELECT
    c.rut_cliente,
    c.razon_social,
    MAX(v.fecha) as ultima_compra,
    CURRENT_DATE - MAX(v.fecha) as dias_inactivo,
    SUM(v.monto_total) as total_historico
FROM clientes c
LEFT JOIN ventas v ON c.rut_cliente = v.rut_cliente
GROUP BY c.rut_cliente, c.razon_social
HAVING MAX(v.fecha) < CURRENT_DATE - INTERVAL '90 days'
ORDER BY total_historico DESC;
```

### Segmentación por LTV
```sql
SELECT
    CASE
        WHEN total > 10000000 THEN 'Premium'
        WHEN total > 1000000 THEN 'Regular'
        ELSE 'Ocasional'
    END as segmento,
    COUNT(*) as num_clientes,
    SUM(total) as facturacion_total
FROM (
    SELECT rut_cliente, SUM(monto_total) as total
    FROM ventas
    GROUP BY rut_cliente
) sub
GROUP BY segmento
ORDER BY facturacion_total DESC;
```

### Análisis RFM (Recency, Frequency, Monetary)
```sql
SELECT
    c.rut_cliente,
    c.razon_social,
    CURRENT_DATE - MAX(v.fecha) as recencia_dias,
    COUNT(v.folio) as frecuencia,
    SUM(v.monto_total) as monetario,
    -- Scoring
    CASE
        WHEN CURRENT_DATE - MAX(v.fecha) <= 30 THEN 3
        WHEN CURRENT_DATE - MAX(v.fecha) <= 60 THEN 2
        ELSE 1
    END as score_recencia,
    CASE
        WHEN COUNT(v.folio) >= 5 THEN 3
        WHEN COUNT(v.folio) >= 2 THEN 2
        ELSE 1
    END as score_frecuencia,
    CASE
        WHEN SUM(v.monto_total) >= 5000000 THEN 3
        WHEN SUM(v.monto_total) >= 1000000 THEN 2
        ELSE 1
    END as score_monetario
FROM clientes c
LEFT JOIN ventas v ON c.rut_cliente = v.rut_cliente
GROUP BY c.rut_cliente, c.razon_social
ORDER BY monetario DESC;
```

### Clientes por Comuna
```sql
SELECT
    comuna,
    COUNT(*) as num_clientes,
    SUM(total_facturado) as facturacion_total
FROM (
    SELECT
        c.comuna,
        c.rut_cliente,
        SUM(v.monto_total) as total_facturado
    FROM clientes c
    LEFT JOIN ventas v ON c.rut_cliente = v.rut_cliente
    GROUP BY c.comuna, c.rut_cliente
) sub
WHERE comuna IS NOT NULL
GROUP BY comuna
ORDER BY facturacion_total DESC;
```

### Clientes Nuevos del Mes
```sql
SELECT
    c.rut_cliente,
    c.razon_social,
    MIN(v.fecha) as primera_compra,
    SUM(v.monto_total) as total_primer_mes
FROM clientes c
JOIN ventas v ON c.rut_cliente = v.rut_cliente
GROUP BY c.rut_cliente, c.razon_social
HAVING MIN(v.fecha) >= DATE_TRUNC('month', CURRENT_DATE)
ORDER BY primera_compra;
```

### Ticket Promedio por Cliente
```sql
SELECT
    c.rut_cliente,
    c.razon_social,
    COUNT(v.folio) as num_compras,
    AVG(v.monto_total) as ticket_promedio,
    SUM(v.monto_total) as total_facturado
FROM clientes c
JOIN ventas v ON c.rut_cliente = v.rut_cliente
GROUP BY c.rut_cliente, c.razon_social
HAVING COUNT(v.folio) >= 2
ORDER BY ticket_promedio DESC;
```

## Formato RUT Chileno
- Formato completo: `12.345.678-9`
- Formato sin puntos: `12345678-9`
- Dígito verificador: 0-9 o K
- Validación: Módulo 11

### Validar RUT (Python)
```python
def validar_rut(rut: str) -> bool:
    rut = rut.replace(".", "").replace("-", "").upper()
    cuerpo = rut[:-1]
    dv = rut[-1]

    suma = 0
    multiplo = 2
    for c in reversed(cuerpo):
        suma += int(c) * multiplo
        multiplo = multiplo + 1 if multiplo < 7 else 2

    resto = suma % 11
    dv_calculado = 11 - resto
    if dv_calculado == 11:
        dv_calculado = "0"
    elif dv_calculado == 10:
        dv_calculado = "K"
    else:
        dv_calculado = str(dv_calculado)

    return dv == dv_calculado
```

## Alertas de Clientes

### Clientes en Riesgo
- Sin compras en 60+ días
- Ticket promedio decreciente
- Menor frecuencia vs período anterior

### Oportunidades
- Clientes ocasionales con alto ticket
- Clientes nuevos con buen potencial
- Clientes frecuentes para upselling

## Acciones Sugeridas por Segmento

| Segmento | Acción |
|----------|--------|
| Premium Activo | Mantener relación, beneficios exclusivos |
| Premium Dormido | Contacto personal, oferta especial |
| Regular Activo | Incentivar mayor ticket |
| Regular Dormido | Promoción de reactivación |
| Ocasional Activo | Convertir a regular |
| Ocasional Dormido | Campaña masiva de reactivación |
