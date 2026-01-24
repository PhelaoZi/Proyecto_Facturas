import psycopg2
try:
    conn = psycopg2.connect(
        host='localhost',
        port='5432',
        user='postgres',
        password='zigurat',
        database='postgres'
    )
    print("Conexion a 'postgres' OK")
    cur = conn.cursor()
    cur.execute("SELECT datname FROM pg_database WHERE datname = 'dte_facturas_chile'")
    exists = cur.fetchone()
    if exists:
        print("Base de datos 'dte_facturas_chile' EXISTE")
    else:
        print("Base de datos 'dte_facturas_chile' NO EXISTE")
    conn.close()
except Exception as e:
    print("Error:", repr(e))
