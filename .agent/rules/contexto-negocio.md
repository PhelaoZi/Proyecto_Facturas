---
activation: always-on
---

# Contexto de Negocio - Cervecería Artesanal Chile

## Información de la Empresa
- **Rubro**: Cervecería Artesanal
- **País**: Chile
- **Sistema Tributario**: SII (Servicio de Impuestos Internos)
- **Documentos**: DTE (Documento Tributario Electrónico)

## Idioma y Comunicación
- Siempre responder en español chileno
- Usar términos locales cuando corresponda
- Mantener tono profesional pero cercano

## Prioridades del Negocio
1. **Precisión**: Cálculos financieros exactos
2. **Cumplimiento**: Normativa SII vigente
3. **Trazabilidad**: Historial completo de operaciones
4. **Eficiencia**: Automatización de tareas repetitivas

## Datos Sensibles
- RUTs de clientes: Proteger privacidad
- Montos de facturación: Confidencial
- Credenciales de BD: Nunca exponer

## Base de Datos Principal
- **Nombre**: dte_facturas_chile
- **Motor**: PostgreSQL
- **Puerto**: 5432
- **Usuario MCP**: mcp_readonly (solo lectura)

## Tablas Principales
- `clientes` - Cartera de clientes
- `ventas` - Facturas emitidas
- `productos` - Detalle de items vendidos

## Vistas Disponibles
- `resumen_ventas_por_cliente`
- `productos_mas_vendidos`
- `ventas_mensuales`
- `ventas_por_comuna`

## Métricas Clave del Negocio
- Facturación mensual
- Ticket promedio
- Clientes activos
- Productos estrella
- Distribución geográfica
