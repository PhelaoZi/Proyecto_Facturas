import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import os

def setup():
    creds = {
        'host': 'localhost',
        'port': '5432',
        'user': 'postgres',
        'password': 'zigurat'
    }
    db_name = 'dte_facturas_chile'
    sql_file = r'c:\Users\Vanessa\Desktop\Proyecto_Facturas\Proyecto_Facturas\database\init_db.sql'

    try:
        # 1. Crear base de datos
        conn = psycopg2.connect(**creds, database='postgres')
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()
        cur.execute(f"CREATE DATABASE {db_name}")
        cur.close()
        conn.close()
        print(f"Base de datos '{db_name}' creada.")

        # 2. Ejecutar schema
        conn = psycopg2.connect(**creds, database=db_name)
        cur = conn.cursor()
        with open(sql_file, 'r', encoding='utf-8') as f:
            cur.execute(f.read())
        conn.commit()
        cur.close()
        conn.close()
        print("Schema ejecutado exitosamente.")

    except Exception as e:
        print("Error durante el setup:", e)

if __name__ == "__main__":
    setup()
