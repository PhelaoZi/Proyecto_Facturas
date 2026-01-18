-- =====================================================
-- Schema PostgreSQL para Sistema de Facturas DTE Chile
-- =====================================================
-- Descripción: Schema completo para persistencia de facturas electrónicas chilenas
-- Incluye: Tablas, índices, constraints, vistas, triggers, usuario read-only
-- Compatible con: PostgreSQL 12+
-- =====================================================

-- Limpiar schema existente (CUIDADO: Esto borra todos los datos)
DROP TABLE IF EXISTS productos CASCADE;
DROP TABLE IF EXISTS ventas CASCADE;
DROP TABLE IF EXISTS clientes CASCADE;
DROP VIEW IF EXISTS resumen_ventas_por_cliente CASCADE;
DROP VIEW IF EXISTS productos_mas_vendidos CASCADE;
DROP FUNCTION IF EXISTS update_updated_at_column() CASCADE;

-- Habilitar extensión para búsquedas de texto (índices GIN)
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- =====================================================
-- FUNCIÓN: Trigger para actualizar updated_at automáticamente
-- =====================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- TABLA: clientes
-- =====================================================
-- Descripción: Maestro de clientes con RUT como clave primaria
-- Lógica de deduplicación: UPSERT por RUT (actualiza dirección/comuna si existe)
-- =====================================================

CREATE TABLE clientes (
    -- Clave primaria
    rut_cliente VARCHAR(12) PRIMARY KEY,  -- Formato: 12345678-9 o 12345678-K

    -- Datos del cliente
    razon_social VARCHAR(255) NOT NULL,
    direccion VARCHAR(500),
    comuna VARCHAR(100),

    -- Auditoría
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,

    -- Constraint: Validar formato RUT chileno (7-8 dígitos + guión + dígito/K)
    CONSTRAINT chk_rut_format CHECK (rut_cliente ~ '^\d{7,8}-[\dkK]$')
);

-- Índices para búsquedas comunes
CREATE INDEX idx_clientes_razon_social ON clientes USING gin(razon_social gin_trgm_ops);
CREATE INDEX idx_clientes_comuna ON clientes(comuna);

-- Trigger para updated_at
CREATE TRIGGER trigger_clientes_updated_at
    BEFORE UPDATE ON clientes
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Comentarios de documentación
COMMENT ON TABLE clientes IS 'Maestro de clientes con RUT como identificador único';
COMMENT ON COLUMN clientes.rut_cliente IS 'RUT chileno formato 12345678-9 o 12345678-K';
COMMENT ON COLUMN clientes.razon_social IS 'Razón social o nombre completo del cliente';
COMMENT ON COLUMN clientes.comuna IS 'Comuna de residencia del cliente';

-- =====================================================
-- TABLA: ventas
-- =====================================================
-- Descripción: Encabezado de facturas con folio como clave primaria
-- Lógica de deduplicación: Skip si folio existe (no insertar duplicados)
-- =====================================================

CREATE TABLE ventas (
    -- Clave primaria
    folio INTEGER PRIMARY KEY,

    -- Datos de la factura
    fecha DATE NOT NULL,
    rut_cliente VARCHAR(12) NOT NULL,
    razon_social_receptor VARCHAR(255),

    -- Montos en pesos chilenos (sin decimales, pero usamos NUMERIC por precisión)
    monto_neto NUMERIC(15, 2) NOT NULL DEFAULT 0,
    iva NUMERIC(15, 2) NOT NULL DEFAULT 0,
    impuesto_adicional NUMERIC(15, 2) NOT NULL DEFAULT 0,
    monto_total NUMERIC(15, 2) NOT NULL DEFAULT 0,

    -- Auditoría
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,

    -- Clave foránea a clientes
    CONSTRAINT fk_ventas_cliente FOREIGN KEY (rut_cliente)
        REFERENCES clientes(rut_cliente)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,  -- No permitir eliminar cliente si tiene facturas

    -- Constraints de validación
    CONSTRAINT chk_folio_positive CHECK (folio > 0),
    CONSTRAINT chk_monto_neto_positive CHECK (monto_neto >= 0),
    CONSTRAINT chk_iva_positive CHECK (iva >= 0),
    CONSTRAINT chk_impuesto_adicional_positive CHECK (impuesto_adicional >= 0),
    CONSTRAINT chk_monto_total_positive CHECK (monto_total >= 0),
    CONSTRAINT chk_monto_total_coherente CHECK (monto_total >= monto_neto)
);

-- Índices para consultas comunes
CREATE INDEX idx_ventas_fecha ON ventas(fecha DESC);
CREATE INDEX idx_ventas_cliente ON ventas(rut_cliente);
CREATE INDEX idx_ventas_monto_total ON ventas(monto_total DESC);
CREATE INDEX idx_ventas_fecha_cliente ON ventas(fecha DESC, rut_cliente);

-- Comentarios de documentación
COMMENT ON TABLE ventas IS 'Encabezado de facturas electrónicas DTE con folio único';
COMMENT ON COLUMN ventas.folio IS 'Número de folio único asignado por el SII';
COMMENT ON COLUMN ventas.fecha IS 'Fecha de emisión de la factura';
COMMENT ON COLUMN ventas.monto_neto IS 'Monto neto antes de impuestos (CLP)';
COMMENT ON COLUMN ventas.iva IS 'Impuesto al Valor Agregado 19% (CLP)';
COMMENT ON COLUMN ventas.impuesto_adicional IS 'Suma de impuestos adicionales (CLP)';
COMMENT ON COLUMN ventas.monto_total IS 'Monto total de la factura (CLP)';

-- =====================================================
-- TABLA: productos
-- =====================================================
-- Descripción: Líneas de detalle de facturas (productos/servicios)
-- Lógica de deduplicación: Solo insertar si folio es nuevo en ventas
-- =====================================================

CREATE TABLE productos (
    -- Clave primaria autogenerada
    id SERIAL PRIMARY KEY,

    -- Clave foránea a ventas
    folio INTEGER NOT NULL,

    -- Datos del producto
    nombre_producto VARCHAR(500) NOT NULL,
    cantidad NUMERIC(12, 3) NOT NULL DEFAULT 0,
    precio_unitario NUMERIC(15, 2) NOT NULL DEFAULT 0,
    total_linea NUMERIC(15, 2) NOT NULL DEFAULT 0,

    -- Auditoría
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,

    -- Clave foránea a ventas con cascade delete
    CONSTRAINT fk_productos_venta FOREIGN KEY (folio)
        REFERENCES ventas(folio)
        ON UPDATE CASCADE
        ON DELETE CASCADE,  -- Si se elimina factura, eliminar productos

    -- Constraints de validación
    CONSTRAINT chk_cantidad_positive CHECK (cantidad >= 0),
    CONSTRAINT chk_precio_unitario_positive CHECK (precio_unitario >= 0),
    CONSTRAINT chk_total_linea_positive CHECK (total_linea >= 0),

    -- Constraint de unicidad: evitar duplicados exactos
    CONSTRAINT uk_productos_folio_nombre UNIQUE (folio, nombre_producto, cantidad, precio_unitario)
);

-- Índices para consultas comunes
CREATE INDEX idx_productos_folio ON productos(folio);
CREATE INDEX idx_productos_nombre ON productos USING gin(nombre_producto gin_trgm_ops);
CREATE INDEX idx_productos_total_linea ON productos(total_linea DESC);

-- Comentarios de documentación
COMMENT ON TABLE productos IS 'Líneas de detalle de facturas (productos/servicios vendidos)';
COMMENT ON COLUMN productos.folio IS 'Folio de la factura a la que pertenece';
COMMENT ON COLUMN productos.nombre_producto IS 'Descripción del producto o servicio';
COMMENT ON COLUMN productos.cantidad IS 'Cantidad vendida (puede tener decimales)';
COMMENT ON COLUMN productos.precio_unitario IS 'Precio por unidad (CLP)';
COMMENT ON COLUMN productos.total_linea IS 'Total de la línea = cantidad * precio_unitario (CLP)';

-- =====================================================
-- VISTA: resumen_ventas_por_cliente
-- =====================================================
-- Descripción: Resumen agregado de ventas por cliente
-- Uso: Reportes de top clientes, análisis de facturación
-- =====================================================

CREATE VIEW resumen_ventas_por_cliente AS
SELECT
    c.rut_cliente,
    c.razon_social,
    c.comuna,
    COUNT(DISTINCT v.folio) AS total_facturas,
    COALESCE(SUM(v.monto_neto), 0) AS total_monto_neto,
    COALESCE(SUM(v.iva), 0) AS total_iva,
    COALESCE(SUM(v.monto_total), 0) AS total_facturado,
    MIN(v.fecha) AS primera_compra,
    MAX(v.fecha) AS ultima_compra,
    COALESCE(AVG(v.monto_total), 0) AS promedio_por_factura
FROM clientes c
LEFT JOIN ventas v ON c.rut_cliente = v.rut_cliente
GROUP BY c.rut_cliente, c.razon_social, c.comuna
ORDER BY total_facturado DESC;

COMMENT ON VIEW resumen_ventas_por_cliente IS 'Resumen de ventas por cliente ordenado por facturación total';

-- =====================================================
-- VISTA: productos_mas_vendidos
-- =====================================================
-- Descripción: Productos ordenados por cantidad y monto vendido
-- Uso: Análisis de inventario, productos estrella
-- =====================================================

CREATE VIEW productos_mas_vendidos AS
SELECT
    nombre_producto,
    COUNT(DISTINCT folio) AS apariciones_en_facturas,
    SUM(cantidad) AS cantidad_total_vendida,
    SUM(total_linea) AS monto_total_vendido,
    AVG(precio_unitario) AS precio_unitario_promedio,
    MIN(precio_unitario) AS precio_minimo,
    MAX(precio_unitario) AS precio_maximo
FROM productos
GROUP BY nombre_producto
ORDER BY monto_total_vendido DESC;

COMMENT ON VIEW productos_mas_vendidos IS 'Productos ordenados por monto total vendido';

-- =====================================================
-- VISTA: ventas_mensuales
-- =====================================================
-- Descripción: Resumen de ventas agrupado por mes
-- Uso: Análisis de tendencias, reportes mensuales
-- =====================================================

CREATE VIEW ventas_mensuales AS
SELECT
    DATE_TRUNC('month', fecha) AS mes,
    COUNT(folio) AS cantidad_facturas,
    SUM(monto_neto) AS total_monto_neto,
    SUM(iva) AS total_iva,
    SUM(impuesto_adicional) AS total_impuesto_adicional,
    SUM(monto_total) AS total_facturado,
    AVG(monto_total) AS promedio_por_factura
FROM ventas
GROUP BY DATE_TRUNC('month', fecha)
ORDER BY mes DESC;

COMMENT ON VIEW ventas_mensuales IS 'Resumen de ventas agrupado por mes';

-- =====================================================
-- VISTA: ventas_por_comuna
-- =====================================================
-- Descripción: Ventas agrupadas por comuna del cliente
-- Uso: Análisis geográfico de ventas
-- =====================================================

CREATE VIEW ventas_por_comuna AS
SELECT
    c.comuna,
    COUNT(DISTINCT c.rut_cliente) AS clientes_unicos,
    COUNT(v.folio) AS cantidad_facturas,
    COALESCE(SUM(v.monto_total), 0) AS total_facturado,
    COALESCE(AVG(v.monto_total), 0) AS promedio_por_factura
FROM clientes c
LEFT JOIN ventas v ON c.rut_cliente = v.rut_cliente
WHERE c.comuna IS NOT NULL
GROUP BY c.comuna
ORDER BY total_facturado DESC;

COMMENT ON VIEW ventas_por_comuna IS 'Ventas agrupadas por comuna de los clientes';

-- =====================================================
-- USUARIO: mcp_readonly
-- =====================================================
-- Descripción: Usuario con permisos solo de lectura para MCP
-- Uso: Consultas SQL mediante agente LLM (no puede modificar datos)
-- =====================================================

-- Crear usuario si no existe (requiere permisos de superusuario)
-- Nota: Cambiar 'your_secure_password' por una contraseña fuerte
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_user WHERE usename = 'mcp_readonly') THEN
        CREATE USER mcp_readonly WITH PASSWORD 'mcp_readonly_2025';
    END IF;
END
$$;

-- Otorgar permisos de conexión
GRANT CONNECT ON DATABASE dte_facturas_chile TO mcp_readonly;

-- Otorgar uso del schema public
GRANT USAGE ON SCHEMA public TO mcp_readonly;

-- Otorgar SELECT en todas las tablas existentes
GRANT SELECT ON ALL TABLES IN SCHEMA public TO mcp_readonly;

-- Otorgar SELECT en todas las secuencias (para SERIAL)
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO mcp_readonly;

-- Otorgar SELECT en todas las tablas futuras (por defecto)
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO mcp_readonly;

-- Otorgar SELECT en todas las secuencias futuras
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON SEQUENCES TO mcp_readonly;

COMMENT ON ROLE mcp_readonly IS 'Usuario read-only para consultas SQL mediante MCP (Model Context Protocol)';

-- =====================================================
-- DATOS DE EJEMPLO (OPCIONAL)
-- =====================================================
-- Descomentar para insertar datos de prueba

/*
-- Cliente de ejemplo
INSERT INTO clientes (rut_cliente, razon_social, direccion, comuna)
VALUES ('12345678-9', 'Empresa Demo S.A.', 'Av. Providencia 123', 'Providencia')
ON CONFLICT (rut_cliente) DO NOTHING;

-- Venta de ejemplo
INSERT INTO ventas (folio, fecha, rut_cliente, razon_social_receptor, monto_neto, iva, impuesto_adicional, monto_total)
VALUES (1001, '2025-01-15', '12345678-9', 'Empresa Demo S.A.', 100000, 19000, 0, 119000)
ON CONFLICT (folio) DO NOTHING;

-- Productos de ejemplo
INSERT INTO productos (folio, nombre_producto, cantidad, precio_unitario, total_linea)
VALUES
    (1001, 'Producto A', 2, 30000, 60000),
    (1001, 'Producto B', 1, 40000, 40000)
ON CONFLICT (folio, nombre_producto, cantidad, precio_unitario) DO NOTHING;
*/

-- =====================================================
-- ESTADÍSTICAS Y VERIFICACIÓN
-- =====================================================

-- Verificar que las tablas fueron creadas
SELECT
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY tablename;

-- Verificar índices creados
SELECT
    schemaname,
    tablename,
    indexname,
    indexdef
FROM pg_indexes
WHERE schemaname = 'public'
ORDER BY tablename, indexname;

-- Verificar vistas creadas
SELECT
    schemaname,
    viewname,
    definition
FROM pg_views
WHERE schemaname = 'public'
ORDER BY viewname;

-- =====================================================
-- FIN DEL SCRIPT
-- =====================================================

-- Instrucciones de uso:
-- 1. Crear base de datos: CREATE DATABASE dte_facturas_chile;
-- 2. Conectar a la base de datos: \c dte_facturas_chile
-- 3. Ejecutar este script: \i database/init_db.sql
-- 4. Verificar tablas: \dt
-- 5. Verificar vistas: \dv
-- 6. Verificar usuario: \du mcp_readonly

-- VACUUM ANALYZE se debe ejecutar manualmente después del setup
-- (no puede ejecutarse dentro de una transacción)
-- Ejecutar con: psql -d dte_facturas_chile -c "VACUUM ANALYZE;"

SELECT 'Schema PostgreSQL creado exitosamente para Sistema de Facturas DTE Chile' AS mensaje;
