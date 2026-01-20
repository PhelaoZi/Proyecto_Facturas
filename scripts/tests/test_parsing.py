import pandas as pd
import xml.etree.ElementTree as ET
import os

# Import logical functions from app.py (copying here for independent test if needed, 
# but usually better to import if app.py is structured correctly)
# For simplicity, I'll copy the core logic to verify it works as expected.

def parse_dte_xml(file_path):
    # Pre-procesamiento para manejar ampersands no escapados
    import re
    if isinstance(file_path, str) and os.path.exists(file_path):
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()
    else:
        content = file_path # Assume it's content if path doesn't exist/it's a string from memory

    content = re.sub(r'&(?!(amp|lt|gt|apos|quot);)', '&amp;', content)
    
    try:
        root = ET.fromstring(content)
    except Exception as e:
        print(f"Error parsing XML: {e}")
        return None, None, None

    dtes = root.findall(".//{http://www.sii.cl/SiiDte}DTE")
    if not dtes:
        dtes = root.findall(".//DTE")

    print(f"Found {len(dtes)} DTE documents.")

    ventas_list = []
    productos_list = []
    clientes_list = []

    for dte in dtes:
        documento = dte.find(".//Documento")
        if documento is None: continue
            
        encabezado = documento.find("Encabezado")
        id_doc = encabezado.find("IdDoc")
        receptor = encabezado.find("Receptor")
        totales = encabezado.find("Totales")

        folio = int(id_doc.findtext("Folio"))
        rut_cliente = receptor.findtext("RUTRecep")
        
        # Cabecera
        ventas_list.append({
            "Folio": folio,
            "RUT_Cliente": rut_cliente,
            "Monto_Total": float(totales.findtext("MntTotal") or 0)
        })

        # Detalles
        detalles = documento.findall("Detalle")
        for det in detalles:
            productos_list.append({
                "Folio": folio,
                "Nombre_Producto": det.findtext("NmbItem"),
                "Total_Linea": float(det.findtext("MontoItem") or 0)
            })

        # Clientes
        clientes_list.append({
            "RUT_Cliente": rut_cliente,
            "Razon_Social": receptor.findtext("RznSocRecep")
        })

    return pd.DataFrame(ventas_list), pd.DataFrame(productos_list), pd.DataFrame(clientes_list)

def test():
    xml_path = r"c:\Users\Usuario\Desktop\Proyecto_Facturas\facturas.xml"
    if not os.path.exists(xml_path):
        print("XML file not found!")
        return

    v, p, c = parse_dte_xml(xml_path)
    
    if v is not None:
        print("\n--- Ventas ---")
        print(v.head())
        print("\n--- Productos ---")
        print(p.head())
        print("\n--- Clientes ---")
        print(c.head())
        
        print(f"\nTotal ventas: {len(v)}")
        print(f"Total productos: {len(p)}")
        print(f"Total clientes únicos: {c['RUT_Cliente'].nunique()}")
    else:
        print("Parsing failed.")

if __name__ == "__main__":
    test()
