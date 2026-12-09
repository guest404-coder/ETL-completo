# utilidades.py : funciones para revisar que el ETL quedó bien y saber si hay datos nuevos

# Importamos text para escribir consultas SQL
from sqlalchemy import text

# Consulta que cuenta las líneas de venta del ORIGEN por canal (true = internet, false = revendedor)
SQL_LINEAS_ORIGEN = text("""
    -- Por canal: cuántas líneas hay, cuánto suman las ventas y cuál es el último pedido
    SELECT h.online_order_flag AS en_linea, COUNT(*) AS lineas, SUM(d.line_total) AS ventas,
           -- (continuación) fecha del pedido más reciente
           MAX(h.order_date) AS ultimo_pedido
    -- Desde las líneas de los pedidos
    FROM sales.sales_order_detail d
    -- Unidas con el encabezado de su pedido para saber el canal y la fecha
    JOIN sales.sales_order_header h ON h.sales_order_id = d.sales_order_id
    -- Un resultado por canal (en línea o no)
    GROUP BY h.online_order_flag""")


# Devuelve lo que hay en el origen por canal (ej: {"internet": (60398, 29358677.22, fecha), ...})
def resumen_origen(conexion_origen):

    # Abrimos una conexión de solo lectura
    with conexion_origen.connect() as con:

        # Ejecutamos la consulta y tomamos todas sus filas
        filas = con.execute(SQL_LINEAS_ORIGEN).all()

    # Armamos el diccionario: en línea -> "internet"; si no -> "revendedor"
    return {("internet" if fila.en_linea else "revendedor"): (fila.lineas, float(fila.ventas), fila.ultimo_pedido)

            # (continuación) una entrada por cada fila de la consulta
            for fila in filas}


# Ejecuta una consulta que devuelve un solo valor (ej: un COUNT) y lo devuelve
def un_valor(conexion, consulta):

    # Abrimos una conexión de solo lectura
    with conexion.connect() as con:

        # .scalar() devuelve directamente el valor (no la fila)
        return con.execute(text(consulta)).scalar()


# Compara filas y ventas del origen contra un hecho de la bodega (no se debe perder ni duplicar nada)
def verificar_hecho(origen, conexion_bodega, nombre_hecho, llaves):

    # Filas y suma de ventas que quedaron en el hecho
    filas = un_valor(conexion_bodega, f"SELECT COUNT(*) FROM {nombre_hecho}")

    # Suma de las ventas del hecho (0 si está vacío)
    ventas = float(un_valor(conexion_bodega, f"SELECT COALESCE(SUM(monto_venta), 0) FROM {nombre_hecho}"))

    # Las filas deben ser iguales y las ventas casi iguales (diferencia menor a 1 por redondeos)
    bien = filas == origen[0] and abs(ventas - origen[1]) < 1

    # Mostramos el resultado con OK o ALERTA
    print(f"  {'OK' if bien else 'ALERTA'} {nombre_hecho}: filas origen={origen[0]} bodega={filas} | "

          # (continuación) la suma de ventas de los dos lados
          f"ventas origen={origen[1]:,.2f} bodega={ventas:,.2f}")

    # Recorremos las llaves del hecho para ver si alguna quedó vacía
    for llave in llaves:

        # Contamos las filas que no encontraron su dimensión
        vacias = un_valor(conexion_bodega, f"SELECT COUNT(*) FROM {nombre_hecho} WHERE {llave} IS NULL")

        # Solo avisamos si hay llaves vacías (lo ideal es que no haya ninguna)
        if vacias:

            # Mostramos la alerta con la cantidad
            print(f"  ALERTA {nombre_hecho}: {vacias} filas sin {llave}")

            # Si hay llaves vacías el hecho no quedó bien
            bien = False

    # Devolvemos True si todo coincide y False si no
    return bien


# Revisa si en el origen hay ventas que todavía no están en la bodega
def hay_datos_nuevos(conexion_origen, conexion_bodega):

    # Resumen del origen por canal
    origen = resumen_origen(conexion_origen)

    # Total de líneas de venta en el origen (internet + revendedor)
    lineas_origen = sum(datos[0] for datos in origen.values())

    # Último pedido del origen
    ultimo_origen = max(datos[2] for datos in origen.values())

    # Total de líneas que ya están en los dos hechos de la bodega
    lineas_bodega = un_valor(conexion_bodega, "SELECT (SELECT COUNT(*) FROM hecho_ventas_internet) + "

                                              # (continuación) más las del hecho de revendedores
                                              "(SELECT COUNT(*) FROM hecho_ventas_revendedor)")

    # Si la bodega está vacía, sí hay que cargar
    if lineas_bodega == 0:

        # Devolvemos True: hay datos por cargar
        return True

    # Mostramos el último pedido del origen para que se entienda la decisión
    print(f"  Último pedido en origen: {ultimo_origen} | líneas en origen: {lineas_origen}")

    # Mostramos cuántas líneas hay ya en la bodega
    print(f"  Líneas ya cargadas en la bodega: {lineas_bodega}")

    # Hay datos nuevos si el origen tiene más (o distintas) líneas que la bodega
    return lineas_origen != lineas_bodega
