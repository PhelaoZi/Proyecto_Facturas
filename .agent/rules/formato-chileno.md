---
activation: always-on
---

# Formatos y Estándares Chilenos

## Moneda
- **Código**: CLP (Peso Chileno)
- **Símbolo**: $
- **Decimales**: Sin decimales (redondear)
- **Separador miles**: Punto (.)
- **Formato**: $1.234.567

### Ejemplos
```
Correcto: $1.500.000
Incorrecto: $1,500,000.00
Incorrecto: 1500000 CLP
```

## Fechas

### Visualización (para usuarios)
- **Formato**: DD-MM-YYYY
- **Ejemplo**: 23-01-2025

### Base de Datos / SQL
- **Formato**: YYYY-MM-DD
- **Ejemplo**: 2025-01-23

### Conversión SQL
```sql
-- Para mostrar a usuario
TO_CHAR(fecha, 'DD-MM-YYYY')

-- Para filtrar
WHERE fecha = '2025-01-23'
```

## RUT (Rol Único Tributario)

### Formato Completo
- **Con puntos y guión**: 12.345.678-9
- **Dígito verificador**: 0-9 o K

### Formato Simplificado
- **Sin puntos**: 12345678-9

### En Base de Datos
- Almacenar SIN puntos: `12345678-9`
- Mostrar CON puntos: `12.345.678-9`

### Validación
El dígito verificador se calcula con Módulo 11.

## IVA
- **Tasa estándar**: 19%
- **Cálculo**: Monto Neto × 0.19
- **Verificación**: Monto Total = Monto Neto + IVA

## Números de Folio
- **Formato**: Numérico entero
- **Rango**: Definido por CAF del SII
- **Ejemplo**: 12345

## Teléfonos
- **Fijo**: +56 2 1234 5678
- **Móvil**: +56 9 1234 5678
- **Formato corto**: 9 1234 5678

## Direcciones
- **Formato**: Calle Número, Comuna, Región
- **Ejemplo**: Av. Providencia 1234, Providencia, RM

## Períodos Fiscales
- **Año fiscal**: Enero - Diciembre
- **Declaración IVA**: Día 12 del mes siguiente
- **Formato período**: YYYY-MM (ej: 2025-01)
