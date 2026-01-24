---
name: facturas-dte
description: Procesa facturas electrónicas DTE del SII Chile. Usa cuando necesites parsear XMLs, validar folios, o gestionar documentos tributarios.
---

# Skill: Procesamiento de Facturas DTE

## Contexto
Este skill maneja facturas electrónicas del SII Chile (Servicio de Impuestos Internos).
Los documentos DTE (Documento Tributario Electrónico) son el estándar legal para facturación en Chile.

## Capacidades
1. Parsear archivos XML de DTE
2. Extraer datos: Folio, RUT, montos, productos
3. Validar estructura de documentos
4. Detectar duplicados por Folio
5. Calcular totales e impuestos
6. Almacenar en PostgreSQL con deduplicación

## Tipos de DTE Soportados
- **Tipo 33**: Factura Electrónica (afecta a IVA)
- **Tipo 34**: Factura Electrónica Exenta
- **Tipo 61**: Nota de Crédito Electrónica
- **Tipo 56**: Nota de Débito Electrónica

## Schema de Base de Datos

### Tabla: clientes
```sql
CREATE TABLE clientes (
    rut_cliente VARCHAR(15) PRIMARY KEY,  -- Formato: 12345678-9
    razon_social VARCHAR(255) NOT NULL,
    direccion VARCHAR(500),
    comuna VARCHAR(100)
);
```

### Tabla: ventas
```sql
CREATE TABLE ventas (
    folio INTEGER PRIMARY KEY,
    fecha DATE NOT NULL,
    rut_cliente VARCHAR(15) REFERENCES clientes(rut_cliente),
    monto_neto DECIMAL(15,2),
    iva DECIMAL(15,2),
    monto_total DECIMAL(15,2)
);
```

### Tabla: productos
```sql
CREATE TABLE productos (
    id SERIAL PRIMARY KEY,
    folio INTEGER REFERENCES ventas(folio),
    nombre_producto VARCHAR(255),
    cantidad DECIMAL(10,2),
    precio_unitario DECIMAL(15,2),
    total_linea DECIMAL(15,2)
);
```

## Vistas Materializadas Disponibles
- `resumen_ventas_por_cliente` - Totales por cliente
- `productos_mas_vendidos` - Ranking de productos
- `ventas_mensuales` - Agregación mensual
- `ventas_por_comuna` - Distribución geográfica

## Comandos de Aplicación

### Procesar XMLs vía Streamlit
```bash
streamlit run app.py
# Usar Tab "Procesar Facturas" para cargar XMLs
```

### Verificar datos en PostgreSQL
```bash
python database/test_connection.py
python database/test_deduplication.py
```

### Test de parsing
```bash
python test_parsing.py
```

## Estructura de XML DTE

```xml
<DTE>
  <Documento>
    <Encabezado>
      <IdDoc>
        <TipoDTE>33</TipoDTE>
        <Folio>12345</Folio>
        <FchEmis>2025-01-15</FchEmis>
      </IdDoc>
      <Emisor>
        <RUTEmisor>76123456-7</RUTEmisor>
        <RznSoc>CERVECERIA ARTESANAL LTDA</RznSoc>
      </Emisor>
      <Receptor>
        <RUTRecep>12345678-9</RUTRecep>
        <RznSocRecep>CLIENTE EJEMPLO</RznSocRecep>
      </Receptor>
      <Totales>
        <MntNeto>100000</MntNeto>
        <IVA>19000</IVA>
        <MntTotal>119000</MntTotal>
      </Totales>
    </Encabezado>
    <Detalle>
      <NmbItem>Cerveza Pale Ale 330ml</NmbItem>
      <QtyItem>24</QtyItem>
      <PrcItem>4167</PrcItem>
      <MontoItem>100000</MontoItem>
    </Detalle>
  </Documento>
</DTE>
```

## Consideraciones SII
- **Folio único**: No puede repetirse por emisor
- **IVA estándar**: 19%
- **Impuestos adicionales**: Variable según producto
- **Validación CAF**: Código de Autorización de Folios
- **Timbre electrónico**: Firma digital obligatoria

## Queries Útiles

### Verificar folio existente
```sql
SELECT * FROM ventas WHERE folio = 12345;
```

### Listar facturas de un cliente
```sql
SELECT v.*, c.razon_social
FROM ventas v
JOIN clientes c ON v.rut_cliente = c.rut_cliente
WHERE c.rut_cliente = '12345678-9'
ORDER BY v.fecha DESC;
```

### Total facturado por período
```sql
SELECT
    DATE_TRUNC('month', fecha) as mes,
    COUNT(*) as num_facturas,
    SUM(monto_total) as total
FROM ventas
WHERE fecha BETWEEN '2025-01-01' AND '2025-12-31'
GROUP BY mes
ORDER BY mes;
```

## Archivos Clave del Proyecto
- `app.py` - Aplicación principal Streamlit
- `xml_processor.py` - Parser de XMLs DTE
- `database/init_db.sql` - Schema PostgreSQL
- `database/db_manager.py` - Gestión de conexiones
