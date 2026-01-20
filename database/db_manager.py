"""
PostgreSQL Database Manager - Sistema de Facturas DTE Chile
============================================================

Módulo para gestión de conexiones y operaciones transaccionales con PostgreSQL.

Clases:
    PostgreSQLManager: Gestor principal de base de datos

Funciones:
    create_db_manager_from_config: Factory para crear instancia desde configuración

Uso típico:
    db = PostgreSQLManager(host='localhost', port=5432, ...)
    if db.connect():
        resultado = db.save_to_postgresql(df_ventas, df_productos, df_clientes)
        db.disconnect()
"""

import logging
from typing import Dict, Any, Optional, Tuple
import psycopg2
from psycopg2 import sql, extras
import pandas as pd
from datetime import datetime


# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class PostgreSQLManager:
    """
    Gestor de conexiones y operaciones con PostgreSQL.

    Implementa lógica de deduplicación compatible con Excel:
    - Clientes: UPSERT por RUT (actualiza si existe)
    - Ventas: Skip duplicados por Folio (no inserta si existe)
    - Productos: Solo inserta si Folio es nuevo en ventas

    Atributos:
        host (str): Host de PostgreSQL
        port (int): Puerto de PostgreSQL
        database (str): Nombre de la base de datos
        user (str): Usuario de PostgreSQL
        password (str): Contraseña del usuario
        conn: Conexión activa (None si no está conectado)
    """

    def __init__(self, host: str, port: int, database: str, user: str, password: str):
        """
        Inicializa el gestor de base de datos.

        Args:
            host: Host de PostgreSQL (ej: 'localhost')
            port: Puerto de PostgreSQL (ej: 5432)
            database: Nombre de la base de datos (ej: 'dte_facturas_chile')
            user: Usuario de PostgreSQL
            password: Contraseña del usuario
        """
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password
        self.conn: Optional[psycopg2.extensions.connection] = None

        logger.info(f"PostgreSQLManager inicializado para {database}@{host}:{port}")

    def connect(self) -> bool:
        """
        Establece conexión con PostgreSQL.

        Returns:
            True si la conexión fue exitosa, False en caso contrario
        """
        try:
            self.conn = psycopg2.connect(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password
            )
            logger.info("Conexión a PostgreSQL establecida exitosamente")
            return True
        except psycopg2.OperationalError as e:
            logger.error(f"Error al conectar a PostgreSQL: {e}")
            self.conn = None
            return False
        except Exception as e:
            logger.error(f"Error inesperado al conectar: {e}")
            self.conn = None
            return False

    def disconnect(self) -> None:
        """Cierra la conexión con PostgreSQL."""
        if self.conn:
            self.conn.close()
            self.conn = None
            logger.info("Conexión a PostgreSQL cerrada")

    def test_connection(self) -> Tuple[bool, str]:
        """
        Prueba la conexión a PostgreSQL.

        Returns:
            Tupla (éxito: bool, mensaje: str)
        """
        try:
            if not self.conn:
                if not self.connect():
                    return False, "No se pudo establecer conexión"

            cur = self.conn.cursor()
            cur.execute("SELECT version();")
            version = cur.fetchone()[0]
            cur.close()

            logger.info(f"Test de conexión exitoso: {version}")
            return True, f"Conexión exitosa: {version}"
        except Exception as e:
            error_msg = f"Error en test de conexión: {e}"
            logger.error(error_msg)
            return False, error_msg

    def get_stats(self) -> Dict[str, Any]:
        """
        Obtiene estadísticas de la base de datos.

        Returns:
            Diccionario con estadísticas (cantidad de registros por tabla)
        """
        stats = {
            'clientes': 0,
            'ventas': 0,
            'productos': 0,
            'ultima_actualizacion': None
        }

        try:
            if not self.conn:
                if not self.connect():
                    return stats

            cur = self.conn.cursor()

            # Contar clientes
            cur.execute("SELECT COUNT(*) FROM clientes;")
            stats['clientes'] = cur.fetchone()[0]

            # Contar ventas
            cur.execute("SELECT COUNT(*) FROM ventas;")
            stats['ventas'] = cur.fetchone()[0]

            # Contar productos
            cur.execute("SELECT COUNT(*) FROM productos;")
            stats['productos'] = cur.fetchone()[0]

            # Fecha de última venta
            cur.execute("SELECT MAX(fecha) FROM ventas;")
            ultima_fecha = cur.fetchone()[0]
            if ultima_fecha:
                stats['ultima_actualizacion'] = ultima_fecha.strftime('%Y-%m-%d')

            cur.close()
            logger.info(f"Estadísticas obtenidas: {stats}")
            return stats
        except Exception as e:
            logger.error(f"Error al obtener estadísticas: {e}")
            return stats

    def save_to_postgresql(
        self,
        df_ventas: pd.DataFrame,
        df_productos: pd.DataFrame,
        df_clientes: pd.DataFrame
    ) -> Dict[str, Any]:
        """
        Guarda datos en PostgreSQL con lógica de deduplicación.

        Lógica de deduplicación (replica Excel):
        - Clientes: UPSERT por RUT (actualiza dirección/comuna si existe)
        - Ventas: Skip si Folio existe (no insertar duplicados)
        - Productos: Solo insertar si Folio es nuevo en ventas

        Args:
            df_ventas: DataFrame con columnas [Folio, Fecha, RUT_Cliente, Razon_Social_Receptor,
                                                Monto_Neto, IVA, Impuesto_Adicional, Monto_Total]
            df_productos: DataFrame con columnas [Folio, Nombre_Producto, Cantidad,
                                                   Precio_Unitario, Total_Linea]
            df_clientes: DataFrame con columnas [RUT_Cliente, Razon_Social, Direccion, Comuna]

        Returns:
            Diccionario con resultado:
            {
                'success': bool,
                'clientes_insertados': int,
                'clientes_actualizados': int,
                'ventas_insertadas': int,
                'ventas_duplicadas': int,
                'productos_insertados': int,
                'error': str (opcional)
            }
        """
        resultado = {
            'success': False,
            'clientes_insertados': 0,
            'clientes_actualizados': 0,
            'ventas_insertadas': 0,
            'ventas_duplicadas': 0,
            'productos_insertados': 0,
            'error': None
        }

        try:
            if not self.conn:
                if not self.connect():
                    resultado['error'] = "No se pudo conectar a PostgreSQL"
                    return resultado

            cur = self.conn.cursor()

            # Iniciar transacción
            logger.info("Iniciando transacción PostgreSQL")

            # ===== PASO 1: Guardar Clientes (UPSERT) =====
            logger.info(f"Guardando {len(df_clientes)} clientes (UPSERT por RUT)...")

            for _, cliente in df_clientes.iterrows():
                rut = str(cliente['RUT_Cliente']).strip()
                razon_social = str(cliente['Razon_Social']).strip()
                direccion = str(cliente.get('Direccion', '')).strip() or None
                comuna = str(cliente.get('Comuna', '')).strip() or None

                # UPSERT: INSERT ... ON CONFLICT DO UPDATE
                cur.execute("""
                    INSERT INTO clientes (rut_cliente, razon_social, direccion, comuna)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (rut_cliente)
                    DO UPDATE SET
                        razon_social = EXCLUDED.razon_social,
                        direccion = EXCLUDED.direccion,
                        comuna = EXCLUDED.comuna,
                        updated_at = CURRENT_TIMESTAMP
                    RETURNING (xmax = 0) AS inserted;
                """, (rut, razon_social, direccion, comuna))

                # xmax = 0 indica INSERT nuevo, xmax != 0 indica UPDATE
                inserted = cur.fetchone()[0]
                if inserted:
                    resultado['clientes_insertados'] += 1
                else:
                    resultado['clientes_actualizados'] += 1

            logger.info(f"Clientes procesados: {resultado['clientes_insertados']} insertados, "
                       f"{resultado['clientes_actualizados']} actualizados")

            # ===== PASO 2: Obtener Folios Existentes =====
            logger.info("Consultando folios existentes en ventas...")
            cur.execute("SELECT folio FROM ventas;")
            folios_existentes = set(row[0] for row in cur.fetchall())
            logger.info(f"Folios existentes en DB: {len(folios_existentes)}")

            # ===== PASO 3: Insertar Ventas (con ON CONFLICT para duplicados) =====
            folios_nuevos = []
            for _, venta in df_ventas.iterrows():
                folio = int(venta['Folio'])

                # Insertar venta (ignorar si ya existe)
                fecha = pd.to_datetime(venta['Fecha']).date()
                rut_cliente = str(venta['RUT_Cliente']).strip()
                razon_social_receptor = str(venta.get('Razon_Social_Receptor', '')).strip() or None
                monto_neto = float(venta.get('Monto_Neto', 0))
                iva = float(venta.get('IVA', 0))
                impuesto_adicional = float(venta.get('Impuesto_Adicional', 0))
                monto_total = float(venta.get('Monto_Total', 0))

                try:
                    cur.execute("""
                        INSERT INTO ventas (
                            folio, fecha, rut_cliente, razon_social_receptor,
                            monto_neto, iva, impuesto_adicional, monto_total
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (folio) DO NOTHING
                        RETURNING folio;
                    """, (folio, fecha, rut_cliente, razon_social_receptor,
                          monto_neto, iva, impuesto_adicional, monto_total))

                    # Si retorna algo, significa que se insertó (no había conflicto)
                    result = cur.fetchone()
                    if result:
                        resultado['ventas_insertadas'] += 1
                        folios_nuevos.append(folio)
                    else:
                        # Folio ya existía, se ignoró
                        resultado['ventas_duplicadas'] += 1
                except psycopg2.IntegrityError as e:
                    # Foreign key violation (RUT_Cliente no existe en clientes) - esto no debería pasar
                    logger.warning(f"Error al insertar venta {folio}: {e}")
                    resultado['ventas_duplicadas'] += 1
                    continue

            logger.info(f"Ventas procesadas: {resultado['ventas_insertadas']} insertadas, "
                       f"{resultado['ventas_duplicadas']} duplicadas (omitidas)")

            # ===== PASO 4: Guardar Productos (Solo de Folios Nuevos) =====
            logger.info(f"Guardando productos de {len(folios_nuevos)} facturas nuevas...")

            for _, producto in df_productos.iterrows():
                folio = int(producto['Folio'])

                # Solo insertar productos de ventas nuevas
                if folio not in folios_nuevos:
                    continue

                nombre_producto = str(producto['Nombre_Producto']).strip()
                cantidad = float(producto.get('Cantidad', 0))
                precio_unitario = float(producto.get('Precio_Unitario', 0))
                total_linea = float(producto.get('Total_Linea', 0))

                try:
                    cur.execute("""
                        INSERT INTO productos (
                            folio, nombre_producto, cantidad, precio_unitario, total_linea
                        )
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (folio, nombre_producto, cantidad, precio_unitario)
                        DO NOTHING;
                    """, (folio, nombre_producto, cantidad, precio_unitario, total_linea))

                    if cur.rowcount > 0:
                        resultado['productos_insertados'] += 1
                except Exception as e:
                    logger.warning(f"Error al insertar producto {nombre_producto} (folio {folio}): {e}")

            logger.info(f"Productos insertados: {resultado['productos_insertados']}")

            # ===== COMMIT =====
            self.conn.commit()
            logger.info("Transacción confirmada (COMMIT)")

            resultado['success'] = True
            cur.close()

            return resultado

        except Exception as e:
            # ROLLBACK en caso de error
            if self.conn:
                self.conn.rollback()
                logger.error("Transacción revertida (ROLLBACK)")

            error_msg = f"Error al guardar en PostgreSQL: {e}"
            logger.error(error_msg)
            resultado['error'] = error_msg
            return resultado

    def __enter__(self):
        """Context manager: conectar automáticamente."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager: desconectar automáticamente."""
        self.disconnect()

    def __repr__(self):
        """Representación del objeto."""
        status = "conectado" if self.conn else "desconectado"
        return f"<PostgreSQLManager {self.database}@{self.host}:{self.port} ({status})>"


def create_db_manager_from_config(config: Dict[str, Any]) -> PostgreSQLManager:
    """
    Factory para crear instancia de PostgreSQLManager desde configuración.

    Args:
        config: Diccionario con claves:
            - host (str)
            - port (int)
            - database (str)
            - user (str)
            - password (str)

    Returns:
        Instancia de PostgreSQLManager

    Raises:
        KeyError: Si falta alguna clave requerida en config
        ValueError: Si algún valor es inválido

    Ejemplo:
        config = {
            'host': 'localhost',
            'port': 5432,
            'database': 'dte_facturas_chile',
            'user': 'postgres',
            'password': 'password123'
        }
        db = create_db_manager_from_config(config)
    """
    required_keys = ['host', 'port', 'database', 'user', 'password']
    missing_keys = [key for key in required_keys if key not in config]

    if missing_keys:
        raise KeyError(f"Faltan claves requeridas en config: {missing_keys}")

    # Validar tipos
    if not isinstance(config['port'], int):
        try:
            config['port'] = int(config['port'])
        except ValueError:
            raise ValueError(f"Puerto debe ser un entero, recibido: {config['port']}")

    return PostgreSQLManager(
        host=config['host'],
        port=config['port'],
        database=config['database'],
        user=config['user'],
        password=config['password']
    )


# Ejemplo de uso
if __name__ == "__main__":
    print("Este módulo no está diseñado para ejecución directa.")
    print("Importar: from database.db_manager import PostgreSQLManager")
