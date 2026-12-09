# cargar.py : la "L" del ETL. Guarda las tablas transformadas en la bodega.

# Importamos inspect (mira qué tablas existen) y text (escribe SQL)
from sqlalchemy import inspect, text

# Importamos la carpeta del proyecto para encontrar crear_tablas.sql
from etl.conexion import CARPETA_PROYECTO

# Orden de las tablas: primero los hechos, que dependen de las dimensiones
TABLAS_BODEGA = ["hecho_ventas_internet", "hecho_ventas_revendedor", "dim_fecha", "dim_producto",

                 # (continuación de la lista de tablas)
                 "dim_cliente", "dim_revendedor", "dim_empleado", "dim_promocion", "dim_moneda", "dim_territorio"]


# Crea las tablas de la bodega si la bodega está vacía
def crear_tablas_si_no_existen(conexion_bodega):

    # Pedimos la lista de tablas que ya existen en la bodega
    tablas_existentes = inspect(conexion_bodega).get_table_names()

    # Si ya existen las dos tablas de hechos, no hay nada que crear
    if "hecho_ventas_internet" in tablas_existentes and "hecho_ventas_revendedor" in tablas_existentes:

        # Avisamos y salimos de la función
        print("  Las tablas de la bodega ya existen.")

        # return sin valor termina la función aquí
        return

    # Armamos la ruta del archivo con los CREATE TABLE
    ruta_sql = CARPETA_PROYECTO / "crear_tablas.sql"

    # Leemos todo el texto del archivo SQL
    instrucciones = ruta_sql.read_text(encoding="utf-8")

    # Abrimos una transacción (begin guarda los cambios al terminar)
    with conexion_bodega.begin() as transaccion:

        # Pedimos el cursor de psycopg2 (así el símbolo % de los comentarios no causa errores)
        cursor = transaccion.connection.driver_connection.cursor()

        # Ejecutamos todas las instrucciones del archivo de una vez
        cursor.execute(instrucciones)

    # Avisamos que se crearon las tablas
    print("  Tablas de la bodega creadas.")


# Vacía todas las tablas de la bodega antes de una carga completa
def vaciar_bodega(conexion_bodega):

    # Unimos los nombres de las tablas separados por comas (ej: "hecho_ventas_internet, dim_fecha, ...")
    lista = ", ".join(TABLAS_BODEGA)

    # TRUNCATE borra los datos; RESTART IDENTITY reinicia las llaves en 1
    orden = f"TRUNCATE TABLE {lista} RESTART IDENTITY CASCADE"

    # Abrimos una transacción que se guarda sola al terminar
    with conexion_bodega.begin() as transaccion:

        # Ejecutamos la orden de vaciado
        transaccion.execute(text(orden))

    # Avisamos que la bodega quedó vacía
    print("  Bodega vaciada (lista para una carga completa).")


# Guarda un DataFrame en una tabla de la bodega
def cargar_tabla(tabla, nombre_tabla, conexion_bodega):

    # to_sql inserta las filas; append = agregar a la tabla ya creada; de a 5000 filas por envío
    tabla.to_sql(nombre_tabla, conexion_bodega, if_exists="append", index=False, chunksize=5000)

    # Mostramos cuántas filas se cargaron (ej: "Cargada dim_cliente: 18484 filas")
    print(f"  Cargada {nombre_tabla}: {len(tabla)} filas")
