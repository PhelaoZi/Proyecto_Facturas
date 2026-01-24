import os
import psycopg2
from dotenv import load_dotenv

def check_db():
    load_dotenv()
    
    host = os.getenv('POSTGRES_HOST', 'localhost')
    port = os.getenv('POSTGRES_PORT', '5432')
    db_name = os.getenv('POSTGRES_DB', 'dte_facturas_chile')
    user = os.getenv('POSTGRES_USER', 'postgres')
    password = os.getenv('POSTGRES_PASSWORD', 'zigurat')

    print(f"--- Verificando conexión a PostgreSQL ({host}:{port}) ---")
    
    try:
        # 1. Intentar conectar a la base de datos específica
        conn = psycopg2.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=db_name
        )
        print(f"✓ Conexión exitosa a la base de datos '{db_name}'")
        
        cur = conn.cursor()
        
        # 2. Verificar tablas
        tables_to_check = ['clientes', 'ventas', 'productos']
        tables_found = []
        
        for table in tables_to_check:
            cur.execute("SELECT EXISTS (SELECT FROM pg_tables WHERE schemaname = 'public' AND tablename = %s);", (table,))
            if cur.fetchone()[0]:
                tables_found.append(table)
        
        if len(tables_found) == len(tables_to_check):
            print(f"✓ Todas las tablas necesarias existen: {', '.join(tables_found)}")
        else:
            missing = set(tables_to_check) - set(tables_found)
            print(f"✗ Faltan tablas: {', '.join(missing)}")
            
        # 3. Verificar usuario read-only
        cur.execute("SELECT 1 FROM pg_user WHERE usename = 'mcp_readonly'")
        if cur.fetchone():
            print("✓ Usuario 'mcp_readonly' existe")
        else:
            print("✗ Usuario 'mcp_readonly' no existe")

        cur.close()
        conn.close()
        
    except psycopg2.OperationalError as e:
        if f'database "{db_name}" does not exist' in str(e):
            print(f"✗ La base de datos '{db_name}' no existe en el servidor.")
        else:
            print(f"✗ Error de conexión: {e}")
    except Exception as e:
        print(f"✗ Error: {str(e).encode('ascii', 'replace').decode('ascii')}")

if __name__ == "__main__":
    check_db()
