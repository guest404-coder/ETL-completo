# principal.py : el "director de orquesta". Ejecuta el ETL completo en orden.
# Construye los datamarts Ventas por Internet y Ventas a Revendedores desde Adventure Works OLTP

# Importamos nuestras propias piezas del paquete etl
from etl import conexion, extraer, transformar, cargar, utilidades


# Función principal que hace todo el proceso
def ejecutar_etl():

    # Mensaje de inicio en la terminal
    print("=== INICIO DEL ETL: datamarts de ventas ===")

    # ---------- 0. Preparación ----------
    # Leemos el archivo configuracion.yml
    config = conexion.leer_configuracion()

    # Creamos la conexión a la base origen (adventure works OLTP)
    origen = conexion.crear_conexion(config["origen"])

    # Si la base de la bodega no existe todavía, la creamos vacía
    conexion.crear_bodega_si_no_existe(config["bodega"])

    # Creamos la conexión a la base destino (la bodega)
    bodega = conexion.crear_conexion(config["bodega"])

    # Si la bodega está vacía, creamos sus tablas con crear_tablas.sql
    cargar.crear_tablas_si_no_existen(bodega)

    # ---------- 1. ¿Hay algo nuevo que cargar? ----------
    # Si no nos piden forzar la carga y no hay ventas nuevas, terminamos
    if not config["forzar_carga"] and not utilidades.hay_datos_nuevos(origen, bodega):

        # Avisamos que no hay nada nuevo
        print("No hay ventas nuevas desde la última carga. Fin.")

        # Salimos de la función sin hacer nada más
        return

    # Vaciamos la bodega para hacer una carga completa y limpia
    cargar.vaciar_bodega(bodega)

    # ---------- 2. Dimensiones ----------
    # Mensaje de la etapa
    print("-- Dimensiones --")

    # Territorio: extraer y transformar
    dim_territorio = transformar.transformar_territorios(extraer.extraer_territorios(origen))

    # Guardamos dim_territorio en la bodega
    cargar.cargar_tabla(dim_territorio, "dim_territorio", bodega)

    # Moneda: extraer y transformar
    dim_moneda = transformar.transformar_monedas(extraer.extraer_monedas(origen))

    # Guardamos dim_moneda en la bodega
    cargar.cargar_tabla(dim_moneda, "dim_moneda", bodega)

    # Promoción: extraer y transformar
    dim_promocion = transformar.transformar_promociones(extraer.extraer_promociones(origen))

    # Guardamos dim_promocion en la bodega
    cargar.cargar_tabla(dim_promocion, "dim_promocion", bodega)

    # Producto: extraer las 4 tablas y transformarlas en una sola
    dim_producto = transformar.transformar_productos(extraer.extraer_productos(origen))

    # Guardamos dim_producto en la bodega
    cargar.cargar_tabla(dim_producto, "dim_producto", bodega)

    # Cliente: extraer cliente, persona, correo, encuesta y direcciones, y transformarlas
    dim_cliente = transformar.transformar_clientes(extraer.extraer_clientes(origen))

    # Guardamos dim_cliente en la bodega
    cargar.cargar_tabla(dim_cliente, "dim_cliente", bodega)

    # Revendedor: extraer tiendas, encuesta y direcciones, y transformarlas
    dim_revendedor = transformar.transformar_revendedores(extraer.extraer_revendedores(origen))

    # Guardamos dim_revendedor en la bodega
    cargar.cargar_tabla(dim_revendedor, "dim_revendedor", bodega)

    # Empleado: extraer empleados, personas, vendedores y territorios, y transformarlos
    dim_empleado = transformar.transformar_empleados(extraer.extraer_empleados(origen))

    # Guardamos dim_empleado en la bodega
    cargar.cargar_tabla(dim_empleado, "dim_empleado", bodega)

    # ---------- 3. Pedidos y dimensión fecha ----------
    # Mensaje de la etapa
    print("-- Pedidos de venta --")

    # Extraemos encabezados, líneas, clientes, tasas de cambio y costos
    ventas = extraer.extraer_ventas(origen)

    # Calculamos desde qué año hasta qué año hay pedidos, vencimientos y envíos
    inicio, fin = transformar.rango_de_fechas(ventas["sales_order_header"])

    # Creamos un registro por cada día de ese rango
    dim_fecha = transformar.crear_dim_fecha(inicio, fin)

    # Guardamos dim_fecha en la bodega
    cargar.cargar_tabla(dim_fecha, "dim_fecha", bodega)

    # Unimos encabezado y detalle y calculamos las medidas de cada línea
    lineas = transformar.transformar_lineas_venta(ventas)

    # ---------- 4. Tablas de hechos ----------
    # Mensaje de la etapa
    print("-- Hechos de ventas --")

    # Leemos DE LA BODEGA las dimensiones ya cargadas (con sus llaves subrogadas)
    dimensiones = extraer.extraer_dimensiones_bodega(bodega)

    # Construimos el hecho de ventas por internet
    hecho_internet = transformar.transformar_hecho_ventas(lineas, dimensiones, "internet")

    # Guardamos el hecho de ventas por internet
    cargar.cargar_tabla(hecho_internet, "hecho_ventas_internet", bodega)

    # Construimos el hecho de ventas a revendedores
    hecho_revendedor = transformar.transformar_hecho_ventas(lineas, dimensiones, "revendedor")

    # Guardamos el hecho de ventas a revendedores
    cargar.cargar_tabla(hecho_revendedor, "hecho_ventas_revendedor", bodega)

    # ---------- 5. Verificación ----------
    # Mensaje de la etapa
    print("-- Verificación: no se debe perder ninguna venta --")

    # Filas, ventas y último pedido del origen por canal
    origen_por_canal = utilidades.resumen_origen(origen)

    # Llaves del hecho de internet (todas deben quedar llenas)
    llaves_internet = [c for c in hecho_internet.columns if c.startswith("key_")]

    # Comparamos el origen (pedidos en línea) contra el hecho de internet
    bien_internet = utilidades.verificar_hecho(origen_por_canal["internet"], bodega, "hecho_ventas_internet",

                                               # (continuación) llaves que se revisan
                                               llaves_internet)

    # Llaves del hecho de revendedores
    llaves_revendedor = [c for c in hecho_revendedor.columns if c.startswith("key_")]

    # Comparamos el origen (pedidos de tiendas) contra el hecho de revendedores
    bien_revendedor = utilidades.verificar_hecho(origen_por_canal["revendedor"], bodega,

                                                 # (continuación) nombre del hecho y sus llaves
                                                 "hecho_ventas_revendedor", llaves_revendedor)

    # Mensaje final según el resultado de la verificación
    if bien_internet and bien_revendedor:

        # Todo cuadró: filas y ventas iguales y ninguna llave vacía
        print("=== ETL TERMINADO: todas las tablas cargadas y verificadas ===")

    # Si algo no cuadró
    else:

        # Avisamos que hay que revisar las alertas de arriba
        print("=== ETL TERMINADO CON ALERTAS: revise los mensajes de arriba ===")


# Esta línea hace que el ETL corra solo cuando ejecutamos: python principal.py
if __name__ == "__main__":

    # Llamamos a la función principal
    ejecutar_etl()
