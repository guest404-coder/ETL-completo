# extraer.py : la "E" del ETL. Solo LEE datos, no los cambia.

# Importamos pandas, la librería para trabajar tablas en Python
import pandas as pd


# Función general: lee UNA tabla completa de un esquema (ej: "customer" del esquema "sales")
def extraer_tabla(nombre_tabla, esquema, conexion):

    # read_sql_table lee toda la tabla o vista y la devuelve como DataFrame
    tabla = pd.read_sql_table(nombre_tabla, conexion, schema=esquema)

    # Mostramos cuántas filas se leyeron, para ir verificando (ej: "sales.customer: 19820 filas")
    print(f"  Extraída {esquema}.{nombre_tabla}: {len(tabla)} filas")

    # Devolvemos la tabla leída
    return tabla


# Función general: lee VARIAS tablas y las guarda en un diccionario
def extraer_tablas(lista_tablas, conexion):

    # Creamos un diccionario vacío para guardar las tablas
    tablas = {}

    # Recorremos la lista; cada elemento trae esquema y tabla (ej: ("sales", "customer"))
    for esquema, nombre in lista_tablas:

        # Leemos la tabla y la guardamos con su nombre como llave (ej: tablas["customer"])
        tablas[nombre] = extraer_tabla(nombre, esquema, conexion)

    # Devolvemos el diccionario {nombre_tabla: DataFrame}
    return tablas


# Extrae los territorios de venta y los países (para dim_territorio)
def extraer_territorios(conexion_origen):

    # Lista de las tablas que necesitamos (esquema, tabla)
    nombres = [("sales", "sales_territory"), ("person", "country_region")]

    # Leemos las tablas y devolvemos el diccionario
    return extraer_tablas(nombres, conexion_origen)


# Extrae las monedas (para dim_moneda)
def extraer_monedas(conexion_origen):

    # Solo necesitamos la tabla de monedas
    return extraer_tabla("currency", "sales", conexion_origen)


# Extrae las ofertas especiales (para dim_promocion)
def extraer_promociones(conexion_origen):

    # Solo necesitamos la tabla de ofertas
    return extraer_tabla("special_offer", "sales", conexion_origen)


# Extrae los productos con su subcategoría, categoría y modelo (para dim_producto)
def extraer_productos(conexion_origen):

    # Lista de las 4 tablas que forman la dimensión producto
    nombres = [("production", "product"), ("production", "product_subcategory"),

               # (continuación de la lista de tablas)
               ("production", "product_category"), ("production", "product_model")]

    # Leemos las tablas y devolvemos el diccionario
    return extraer_tablas(nombres, conexion_origen)


# Extrae las direcciones con su estado y país (las usan cliente y revendedor)
def extraer_direcciones(conexion_origen):

    # Tablas para saber dónde queda cada persona o tienda
    nombres = [("person", "business_entity_address"), ("person", "address"),

               # (continuación de la lista de tablas)
               ("person", "address_type"), ("person", "state_province"),

               # (continuación de la lista de tablas)
               ("person", "country_region")]

    # Leemos las tablas y devolvemos el diccionario
    return extraer_tablas(nombres, conexion_origen)


# Extrae los clientes que son personas (para dim_cliente)
def extraer_clientes(conexion_origen):

    # Clientes, personas, correos y la vista con los datos demográficos (que vienen en XML)
    nombres = [("sales", "customer"), ("person", "person"), ("person", "email_address"),

               # (continuación) la vista ya convierte el XML de la encuesta en columnas
               ("sales", "v_person_demographics")]

    # Leemos las tablas y las guardamos en un diccionario (ej: tablas["customer"])
    tablas = extraer_tablas(nombres, conexion_origen)

    # Agregamos las direcciones al mismo diccionario
    tablas.update(extraer_direcciones(conexion_origen))

    # Devolvemos el diccionario con todo
    return tablas


# Extrae las tiendas que revenden los productos (para dim_revendedor)
def extraer_revendedores(conexion_origen):

    # Tiendas y la vista con sus datos demográficos (ventas, empleados, especialidad...)
    nombres = [("sales", "store"), ("sales", "v_store_with_demographics")]

    # Leemos las tablas y las guardamos en un diccionario (ej: tablas["store"])
    tablas = extraer_tablas(nombres, conexion_origen)

    # Agregamos las direcciones al mismo diccionario
    tablas.update(extraer_direcciones(conexion_origen))

    # Devolvemos el diccionario con todo
    return tablas


# Extrae los empleados y los datos de los vendedores (para dim_empleado)
def extraer_empleados(conexion_origen):

    # Empleados, sus nombres, los vendedores y los territorios que atienden
    nombres = [("human_resources", "employee"), ("person", "person"),

               # (continuación de la lista de tablas)
               ("sales", "sales_person"), ("sales", "sales_territory")]

    # Leemos las tablas y devolvemos el diccionario
    return extraer_tablas(nombres, conexion_origen)


# Extrae los pedidos de venta y lo necesario para calcular sus medidas
def extraer_ventas(conexion_origen):

    # Encabezado del pedido, sus líneas, clientes, tasas de cambio, costos y productos
    nombres = [("sales", "sales_order_header"), ("sales", "sales_order_detail"),

               # (continuación de la lista de tablas)
               ("sales", "customer"), ("sales", "currency_rate"),

               # (continuación de la lista de tablas)
               ("production", "product_cost_history"), ("production", "product")]

    # Leemos las tablas y devolvemos el diccionario
    return extraer_tablas(nombres, conexion_origen)


# Extrae de la BODEGA las dimensiones que necesitan los hechos (ya con llaves subrogadas)
def extraer_dimensiones_bodega(conexion_bodega):

    # Dimensiones que ya cargamos (en la bodega todas están en el esquema public)
    nombres = [("public", "dim_fecha"), ("public", "dim_producto"), ("public", "dim_cliente"),

               # (continuación de la lista de dimensiones)
               ("public", "dim_revendedor"), ("public", "dim_empleado"),

               # (continuación de la lista de dimensiones)
               ("public", "dim_promocion"), ("public", "dim_moneda"), ("public", "dim_territorio")]

    # Leemos esas tablas DESDE LA BODEGA, no desde el origen
    return extraer_tablas(nombres, conexion_bodega)
