Actúa como un Ingeniero de Datos Senior y experto en Python/Streamlit.
Quiero crear una app local para procesar mis facturas de ventas (XML del SII Chile - DTE) y estructurar los datos para una futura migración a una base de datos relacional (PostgreSQL).

Tengo un archivo XML de ejemplo adjunto (DTE_DOWN...). La estructura contiene un tag raíz <SetDTE> que agrupa múltiples documentos <DTE>.

**Requerimientos de la Aplicación:**

1. **INTERFAZ DE USUARIO (Streamlit):**
   - Crea una interfaz limpia usando `streamlit`.
   - Incluye un componente "File Uploader" que permita subir múltiples archivos XML a la vez.
   - Añade un botón "Procesar Facturas" para iniciar la lectura.

2. **LÓGICA DE EXTRACCIÓN (Parsing XML):**
   Debes iterar sobre cada `<DTE>` dentro de los archivos subidos y extraer datos para poblar 3 DataFrames (tablas) relacionales:

   **A) Tabla 'ventas_cabecera' (Datos de la transacción):**
      - **ID Único (PK):** `<Folio>` (convertir a entero).
      - **Columnas:** - `Folio`
        - `Fecha` (tag: `<FchEmis>`)
        - `RUT_Cliente` (tag: `<RUTRecep>`)
        - `Razon_Social_Receptor` (tag: `<RznSocRecep>`)
        - `Monto_Neto` (tag: `<MntNeto>`)
        - `IVA` (tag: `<IVA>`)
        - `Impuesto_Adicional` (Suma todos los valores `<MontoImp>` dentro de `<ImptoReten>` si existen en el documento; si no, es 0).
        - `Monto_Total` (tag: `<MntTotal>`).

   **B) Tabla 'detalle_productos' (Items vendidos):**
      - **Link (FK):** `Folio` (debe coincidir con la cabecera para relacionar los productos).
      - **Iteración:** Debes recorrer todos los tags `<Detalle>` dentro de cada factura.
      - **Columnas:** - `Folio`
        - `Nombre_Producto` (tag: `<NmbItem>`)
        - `Cantidad` (tag: `<QtyItem>`)
        - `Precio_Unitario` (tag: `<PrcItem>`)
        - `Total_Linea` (tag: `<MontoItem>`).

   **C) Tabla 'clientes' (Maestro de Clientes):**
      - **ID Único (PK):** `RUT_Cliente` (tag: `<RUTRecep>`).
      - **Columnas:** - `RUT_Cliente`
        - `Razon_Social` (tag: `<RznSocRecep>`)
        - `Direccion` (tag: `<DirRecep>`)
        - `Comuna` (tag: `<CmnaRecep>`).

3. **PERSISTENCIA Y DEDUPLICACIÓN (Excel Local):**
   - La app debe verificar si existe un archivo local llamado `base_datos_ventas.xlsx`.
   - **Si NO existe:** Crea el archivo con 3 hojas (sheets): 'Ventas', 'Productos', 'Clientes'.
   - **Si EXISTE:** Carga los datos existentes en DataFrames.
   - **Lógica de Deduplicación:**
     - Para 'Ventas' y 'Productos': Compara los Folios nuevos con los existentes. Si un Folio ya existe en el Excel, **IGNORA** esa factura completa (no dupliques datos).
     - Para 'Clientes': Usa el `RUT_Cliente` como clave. Si el RUT ya existe, actualiza los campos de Dirección y Comuna con la información más reciente del XML. Si es nuevo, agrégalo.
   - Guarda los DataFrames actualizados sobrescribiendo el archivo Excel.

4. **FEEDBACK AL USUARIO:**
   - Muestra métricas clave al finalizar: "Facturas procesadas con éxito: X", "Facturas duplicadas omitidas: Y".
   - Muestra una vista previa ( `st.dataframe` ) de las últimas 5 ventas agregadas.

**Stack Tecnológico:**
- Usa `pandas` para el manejo de datos y Excel.
- Usa `xml.etree.ElementTree` para el parsing.
- Usa `openpyxl` como motor de escritura de Excel.

Genera el código completo en un archivo `app.py` y el `requirements.txt` necesario.
