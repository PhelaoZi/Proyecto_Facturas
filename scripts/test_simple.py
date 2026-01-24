import psycopg2
try:
    conn = psycopg2.connect(
        host='localhost',
        port='5432',
        user='postgres',
        password='zigurat',
        database='dte_facturas_chile'
    )
    cur = conn.cursor()
    cur.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
    tables = cur.fetchall()
    print("Tablas encontradas:", [t[0] for t in tables])
    conn.close()
except Exception as e:
    print("Error:", str(e))
