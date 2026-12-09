# transformar.py : la "T" del ETL. Limpia, une y calcula los datos.

# Importamos pandas para trabajar con tablas
import pandas as pd

# Importamos holidays para saber qué días son festivos
import holidays

# Importamos date para obtener la fecha de hoy
from datetime import date

# ------------------------------------------------------------------
# Diccionarios para traducir códigos o textos en inglés al español
# ------------------------------------------------------------------

# Estado civil (ej: "M" -> "Casado")
ESTADO_CIVIL = {"M": "Casado", "S": "Soltero"}

# Género (ej: "F" -> "Femenino")
GENERO = {"M": "Masculino", "F": "Femenino"}

# Nivel de estudios (ej: "Bachelors" -> "Pregrado")
EDUCACION = {"Bachelors": "Pregrado", "Graduate Degree": "Posgrado", "High School": "Bachillerato",

             # (continuación del diccionario de estudios)
             "Partial College": "Universidad incompleta", "Partial High School": "Bachillerato incompleto"}

# Ocupación (ej: "Professional" -> "Profesional")
OCUPACION = {"Professional": "Profesional", "Management": "Gerencia", "Skilled Manual": "Técnico",

             # (continuación del diccionario de ocupaciones)
             "Clerical": "Administrativo", "Manual": "Operario"}

# Tipo de negocio de la tienda (ej: "BS" -> "Tienda especializada")
TIPO_NEGOCIO = {"BM": "Revendedor de valor agregado", "BS": "Tienda especializada", "OS": "Bodega"}

# Grupo de territorios (ej: "Europe" -> "Europa")
GRUPO = {"North America": "Norteamérica", "Europe": "Europa", "Pacific": "Pacífico"}

# Línea de producto (ej: "M" -> "Montaña")
LINEA_PRODUCTO = {"M": "Montaña", "R": "Ruta", "T": "Turismo", "S": "Estándar"}

# Clase de producto (ej: "H" -> "Alta")
CLASE = {"H": "Alta", "M": "Media", "L": "Baja"}

# Estilo de producto (ej: "W" -> "Mujer")
ESTILO = {"W": "Mujer", "M": "Hombre", "U": "Unisex"}

# Nombre de cada mes en español
MESES = {1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril", 5: "Mayo", 6: "Junio",

         # (continuación del diccionario de meses)
         7: "Julio", 8: "Agosto", 9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre"}

# Nombre de cada día en español (0 = lunes ... 6 = domingo)
DIAS = {0: "Lunes", 1: "Martes", 2: "Miércoles", 3: "Jueves", 4: "Viernes", 5: "Sábado", 6: "Domingo"}

# ------------------------------------------------------------------
# Funciones de ayuda (se usan en varias transformaciones)
# ------------------------------------------------------------------


# Quita espacios sobrantes y cambia los valores vacíos por un texto fijo (ej: "Bachelors " -> "Bachelors")
def limpiar_textos(tabla, texto_vacio):

    # Hacemos una copia para no modificar la tabla original
    tabla = tabla.copy()

    # Recorremos las columnas que pandas guarda como texto u objeto
    for columna in tabla.select_dtypes(include=["object", "string"]).columns:

        # Valores que no están vacíos en la columna
        valores = tabla[columna].dropna()

        # Si la columna tiene algo que no es texto (ej: fechas), la dejamos como está
        if not valores.map(lambda valor: isinstance(valor, str)).all():

            # Pasamos a la siguiente columna
            continue

        # Quitamos espacios al inicio y al final (ej: "M " -> "M")
        tabla[columna] = tabla[columna].str.strip()

        # Cambiamos el texto vacío "" por el texto que nos pidieron (ej: "Sin dato")
        tabla[columna] = tabla[columna].replace("", texto_vacio)

        # Cambiamos los nulos (NaN/None) por ese mismo texto
        tabla[columna] = tabla[columna].fillna(texto_vacio)

    # Devolvemos la tabla limpia
    return tabla


# Agrega la columna de control con la fecha de hoy
def agregar_fecha_carga(tabla):

    # Creamos la columna fecha_carga con la fecha del día en que corre el ETL
    tabla["fecha_carga"] = date.today()

    # Devolvemos la tabla con la nueva columna
    return tabla


# Traduce los valores de una columna con un diccionario; lo que no esté en él queda igual
def traducir(columna, diccionario):

    # map cambia cada valor (ej: "M" -> "Casado"); fillna devuelve el original si no estaba
    return columna.map(diccionario).fillna(columna)


# Convierte una columna de fecha-hora en solo fecha (ej: 2024-03-15 00:00:00 -> 2024-03-15)
def solo_fecha(columna):

    # to_datetime asegura el tipo fecha y .dt.date le quita la hora
    return pd.to_datetime(columna).dt.date


# Arma la dirección principal de cada persona o tienda (calle, ciudad, estado, país)
def direccion_principal(tablas, tipo_preferido):

    # Relación entre cada persona/tienda y sus direcciones (una puede tener varias)
    relacion = tablas["business_entity_address"][["business_entity_id", "address_id", "address_type_id"]]

    # Traemos el nombre del tipo de dirección (ej: "Home", "Main Office")
    relacion = relacion.merge(tablas["address_type"][["address_type_id", "name"]],

                              # (continuación) unimos por el código del tipo y sin perder filas
                              on="address_type_id", how="left", validate="many_to_one")

    # Marcamos con 0 la dirección del tipo que preferimos y con 1 las demás
    relacion["orden"] = (relacion["name"] != tipo_preferido).astype(int)

    # Ordenamos para que la preferida quede primero en cada persona o tienda
    relacion = relacion.sort_values(["business_entity_id", "orden", "address_id"])

    # Nos quedamos con una sola dirección por persona o tienda (la primera)
    relacion = relacion.drop_duplicates(subset="business_entity_id")

    # Traemos la calle, la ciudad, el código postal y el estado de esa dirección
    direcciones = relacion.merge(tablas["address"][["address_id", "address_line1", "city", "postal_code",

                                                    # (continuación) código del estado o provincia
                                                    "state_province_id"]],

                                 # (continuación) unimos por el código de la dirección
                                 on="address_id", how="left", validate="many_to_one")

    # Traemos el nombre del estado y el código del país (ej: "Washington", "US")
    estados = tablas["state_province"][["state_province_id", "name", "country_region_code"]]

    # Unimos con los estados; el nombre del estado se llama "estado_provincia"
    direcciones = direcciones.merge(estados.rename(columns={"name": "estado_provincia"}),

                                    # (continuación) unimos por el código del estado
                                    on="state_province_id", how="left", validate="many_to_one")

    # Tomamos el nombre de cada país (ej: "US" -> "United States")
    paises = tablas["country_region"][["country_region_code", "name"]].rename(columns={"name": "pais"})

    # Unimos con los países por su código
    direcciones = direcciones.merge(paises, on="country_region_code", how="left", validate="many_to_one")

    # Ponemos los nombres en español que tendrá la dimensión
    direcciones = direcciones.rename(columns={"address_line1": "direccion", "city": "ciudad",

                                              # (continuación) el código postal
                                              "postal_code": "codigo_postal"})

    # Devolvemos solo el código y las columnas de ubicación
    return direcciones[["business_entity_id", "direccion", "ciudad", "estado_provincia", "pais", "codigo_postal"]]


# ------------------------------------------------------------------
# Dimensiones
# ------------------------------------------------------------------


# Transforma los territorios de venta en la dimensión dim_territorio
def transformar_territorios(tablas):

    # Copia de la tabla de territorios
    territorios = tablas["sales_territory"].copy()

    # Nombres de los países con su código (ej: "US" -> "United States")
    paises = tablas["country_region"][["country_region_code", "name"]].rename(columns={"name": "pais"})

    # Traemos el nombre del país de cada territorio
    territorios = territorios.merge(paises, on="country_region_code", how="left", validate="many_to_one")

    # Ponemos los nombres en español (ej: "name" -> "region")
    territorios = territorios.rename(columns={"territory_id": "id_territorio", "name": "region",

                                              # (continuación) código del país y grupo
                                              "country_region_code": "codigo_pais", "group": "grupo"})

    # Traducimos el grupo (ej: "North America" -> "Norteamérica")
    territorios["grupo"] = traducir(territorios["grupo"], GRUPO)

    # Nos quedamos solo con las columnas de la dimensión
    dim_territorio = territorios[["id_territorio", "region", "codigo_pais", "pais", "grupo"]]

    # Limpiamos espacios y vacíos
    dim_territorio = limpiar_textos(dim_territorio, "Sin dato")

    # Agregamos la columna de control y devolvemos la dimensión
    return agregar_fecha_carga(dim_territorio)


# Transforma la tabla de monedas en la dimensión dim_moneda
def transformar_monedas(monedas):

    # Renombramos al español (ej: "currency_code" -> "codigo_moneda")
    dim_moneda = monedas.rename(columns={"currency_code": "codigo_moneda", "name": "nombre"})

    # Nos quedamos solo con el código y el nombre
    dim_moneda = dim_moneda[["codigo_moneda", "nombre"]]

    # Limpiamos espacios (ej: "USD " -> "USD")
    dim_moneda = limpiar_textos(dim_moneda, "Sin dato")

    # Agregamos la columna de control y devolvemos la dimensión
    return agregar_fecha_carga(dim_moneda)


# Transforma las ofertas especiales en la dimensión dim_promocion
def transformar_promociones(ofertas):

    # Renombramos las columnas al español
    dim_promocion = ofertas.rename(columns={

        # Código de la oferta
        "special_offer_id": "id_promocion",

        # Descripción de la oferta
        "description": "descripcion",

        # Porcentaje de descuento (ej: 0.02)
        "discount_pct": "porcentaje_descuento",

        # Tipo (ej: "Volume Discount")
        "type": "tipo",

        # A quién va dirigida la promoción (ej: "Reseller")
        "category": "categoria",

        # Cantidad mínima para el descuento
        "min_qty": "cantidad_minima",

        # Cantidad máxima para el descuento
        "max_qty": "cantidad_maxima",

        # Cerramos el diccionario y el paréntesis de rename
    })

    # Dejamos solo la fecha de inicio, sin hora
    dim_promocion["fecha_inicio"] = solo_fecha(dim_promocion["start_date"])

    # Dejamos solo la fecha de fin, sin hora
    dim_promocion["fecha_fin"] = solo_fecha(dim_promocion["end_date"])

    # La cantidad máxima puede venir vacía (sin límite): Int64 acepta enteros vacíos
    dim_promocion["cantidad_maxima"] = dim_promocion["cantidad_maxima"].astype("Int64")

    # Nos quedamos solo con las columnas de la dimensión
    dim_promocion = dim_promocion[["id_promocion", "descripcion", "porcentaje_descuento", "tipo", "categoria",

                                   # (continuación de la lista de columnas)
                                   "fecha_inicio", "fecha_fin", "cantidad_minima", "cantidad_maxima"]]

    # Limpiamos espacios y vacíos
    dim_promocion = limpiar_textos(dim_promocion, "Sin dato")

    # Agregamos la columna de control y devolvemos la dimensión
    return agregar_fecha_carga(dim_promocion)


# Une producto, subcategoría, categoría y modelo en la dimensión dim_producto
def transformar_productos(tablas):

    # Copia de la tabla de productos
    productos = tablas["product"].copy()

    # Subcategorías con su código y la categoría a la que pertenecen
    subcategorias = tablas["product_subcategory"][["product_subcategory_id", "product_category_id", "name"]]

    # Traemos la subcategoría de cada producto (left: hay productos sin subcategoría, como piezas)
    productos = productos.merge(subcategorias.rename(columns={"name": "subcategoria"}),

                                # (continuación) unimos por el código de la subcategoría
                                on="product_subcategory_id", how="left", validate="many_to_one")

    # Categorías con su código (ej: 1 -> "Bikes")
    categorias = tablas["product_category"][["product_category_id", "name"]]

    # Traemos la categoría a través de la subcategoría
    productos = productos.merge(categorias.rename(columns={"name": "categoria"}),

                                # (continuación) unimos por el código de la categoría
                                on="product_category_id", how="left", validate="many_to_one")

    # Modelos con su código (ej: 25 -> "Mountain-200")
    modelos = tablas["product_model"][["product_model_id", "name"]]

    # Traemos el modelo de cada producto
    productos = productos.merge(modelos.rename(columns={"name": "modelo"}),

                                # (continuación) unimos por el código del modelo
                                on="product_model_id", how="left", validate="many_to_one")

    # Renombramos las columnas al español
    productos = productos.rename(columns={

        # Código del producto en el origen
        "product_id": "id_producto",

        # Código comercial (ej: "BK-M68B-38")
        "product_number": "numero_producto",

        # Nombre del producto (ej: "Mountain-100 Silver, 38")
        "name": "nombre",

        # Color del producto (ej: "Silver")
        "color": "color",

        # Talla del producto (ej: "38")
        "size": "talla",

        # Peso del producto (ej: 20.35)
        "weight": "peso",

        # Línea, clase y estilo (se traducen más abajo)
        "product_line": "linea_producto", "class": "clase", "style": "estilo",

        # Costo y precio actuales
        "standard_cost": "costo_estandar", "list_price": "precio_lista",

        # Días que tarda en fabricarse (ej: 4)
        "days_to_manufacture": "dias_fabricacion",

        # Cerramos el diccionario y el paréntesis de rename
    })

    # Fecha en que se empezó a vender, sin hora
    productos["fecha_inicio_venta"] = solo_fecha(productos["sell_start_date"])

    # Fecha en que se dejó de vender, sin hora (vacía si se sigue vendiendo)
    productos["fecha_fin_venta"] = solo_fecha(productos["sell_end_date"])

    # Si no tiene fecha de fin se sigue vendiendo: "Actual"; si la tiene: "Descontinuado"
    productos["estado"] = productos["sell_end_date"].isna().map({True: "Actual", False: "Descontinuado"})

    # Nos quedamos solo con las columnas de la dimensión
    dim_producto = productos[["id_producto", "numero_producto", "nombre", "color", "talla", "peso",

                              # (continuación de la lista de columnas)
                              "linea_producto", "clase", "estilo", "costo_estandar", "precio_lista",

                              # (continuación de la lista de columnas)
                              "dias_fabricacion", "subcategoria", "categoria", "modelo",

                              # (continuación de la lista de columnas)
                              "fecha_inicio_venta", "fecha_fin_venta", "estado"]]

    # Limpiamos primero, porque los códigos traen espacios (ej: "M " -> "M")
    dim_producto = limpiar_textos(dim_producto, "Sin dato")

    # Traducimos la línea de producto (ej: "R" -> "Ruta")
    dim_producto["linea_producto"] = traducir(dim_producto["linea_producto"], LINEA_PRODUCTO)

    # Traducimos la clase (ej: "L" -> "Baja")
    dim_producto["clase"] = traducir(dim_producto["clase"], CLASE)

    # Traducimos el estilo (ej: "U" -> "Unisex")
    dim_producto["estilo"] = traducir(dim_producto["estilo"], ESTILO)

    # Agregamos la columna de control y devolvemos la dimensión
    return agregar_fecha_carga(dim_producto)


# Une cliente, persona, correo, datos demográficos y dirección en la dimensión dim_cliente
def transformar_clientes(tablas):

    # Copia de la tabla de clientes
    clientes = tablas["customer"].copy()

    # Clientes de internet = personas: tienen persona y no tienen tienda
    clientes = clientes[clientes["person_id"].notna() & clientes["store_id"].isna()].copy()

    # El código de la persona viene como decimal (ej: 1045.0): lo pasamos a entero
    clientes["person_id"] = clientes["person_id"].astype("int64")

    # Columnas de la persona que necesitamos (nombre y título)
    personas = tablas["person"][["business_entity_id", "title", "first_name", "middle_name", "last_name"]]

    # Traemos el nombre de cada cliente (person_id del cliente = business_entity_id de la persona)
    clientes = clientes.merge(personas, left_on="person_id", right_on="business_entity_id",

                              # (continuación) left = no perder ningún cliente
                              how="left", validate="one_to_one")

    # Si una persona tiene varios correos, nos quedamos con el primero
    correos = tablas["email_address"].sort_values("email_address_id").drop_duplicates("business_entity_id")

    # Traemos el correo de cada cliente
    clientes = clientes.merge(correos[["business_entity_id", "email_address"]], on="business_entity_id",

                              # (continuación) left = no perder ningún cliente
                              how="left", validate="one_to_one")

    # Traemos los datos de la encuesta (ingreso, hijos, estudios...) que la vista sacó del XML
    clientes = clientes.merge(tablas["v_person_demographics"], on="business_entity_id",

                              # (continuación) left = no perder ningún cliente
                              how="left", validate="one_to_one")

    # Traemos la dirección de la casa ("Home") de cada cliente
    clientes = clientes.merge(direccion_principal(tablas, "Home"), on="business_entity_id",

                              # (continuación) left = no perder ningún cliente
                              how="left", validate="one_to_one")

    # Renombramos las columnas al español
    clientes = clientes.rename(columns={

        # Código del cliente en el origen (ej: 11000)
        "customer_id": "id_cliente",

        # Número de cuenta (ej: "AW00011000")
        "account_number": "numero_cuenta",

        # Nombre de la persona
        "title": "titulo", "first_name": "nombre", "middle_name": "segundo_nombre", "last_name": "apellido",

        # Correo electrónico del cliente
        "email_address": "correo",

        # Datos de la encuesta
        "marital_status": "estado_civil", "gender": "genero", "yearly_income": "ingreso_anual",

        # Total de hijos e hijos que viven en la casa
        "total_children": "total_hijos", "number_children_at_home": "hijos_en_casa",

        # Nivel de estudios y ocupación (se traducen más abajo)
        "education": "educacion", "occupation": "ocupacion",

        # Si es dueño de su casa y cuántos carros tiene
        "home_owner_flag": "propietario_vivienda", "number_cars_owned": "numero_carros",

        # Cerramos el diccionario y el paréntesis de rename
    })

    # Fecha de nacimiento sin hora
    clientes["fecha_nacimiento"] = solo_fecha(clientes["birth_date"])

    # Fecha de la primera compra sin hora
    clientes["fecha_primera_compra"] = solo_fecha(clientes["date_first_purchase"])

    # Armamos el nombre completo saltando las partes vacías (ej: "Jon", "V", "Yang" -> "Jon V Yang")
    clientes["nombre_completo"] = clientes[["nombre", "segundo_nombre", "apellido"]].apply(

        # (continuación) une con un espacio solo las partes que tienen texto
        lambda fila: " ".join(parte for parte in fila if isinstance(parte, str) and parte.strip()), axis=1)

    # Los hijos y los carros pueden venir vacíos: Int64 acepta enteros vacíos
    for columna in ["total_hijos", "hijos_en_casa", "numero_carros"]:

        # Convertimos la columna a entero con vacíos
        clientes[columna] = clientes[columna].astype("Int64")

    # Nos quedamos solo con las columnas de la dimensión
    dim_cliente = clientes[["id_cliente", "numero_cuenta", "titulo", "nombre", "segundo_nombre", "apellido",

                            # (continuación de la lista de columnas)
                            "nombre_completo", "correo", "fecha_nacimiento", "estado_civil", "genero",

                            # (continuación de la lista de columnas)
                            "ingreso_anual", "total_hijos", "hijos_en_casa", "educacion", "ocupacion",

                            # (continuación de la lista de columnas)
                            "propietario_vivienda", "numero_carros", "fecha_primera_compra", "direccion",

                            # (continuación de la lista de columnas)
                            "ciudad", "estado_provincia", "pais", "codigo_postal"]]

    # Limpiamos espacios y vacíos (ej: "Bachelors " -> "Bachelors")
    dim_cliente = limpiar_textos(dim_cliente, "Sin dato")

    # Traducimos el estado civil (ej: "S" -> "Soltero")
    dim_cliente["estado_civil"] = traducir(dim_cliente["estado_civil"], ESTADO_CIVIL)

    # Traducimos el género (ej: "F" -> "Femenino")
    dim_cliente["genero"] = traducir(dim_cliente["genero"], GENERO)

    # Traducimos el nivel de estudios (ej: "High School" -> "Bachillerato")
    dim_cliente["educacion"] = traducir(dim_cliente["educacion"], EDUCACION)

    # Traducimos la ocupación (ej: "Manual" -> "Operario")
    dim_cliente["ocupacion"] = traducir(dim_cliente["ocupacion"], OCUPACION)

    # Agregamos la columna de control y devolvemos la dimensión
    return agregar_fecha_carga(dim_cliente)


# Une tienda, datos demográficos y dirección en la dimensión dim_revendedor
def transformar_revendedores(tablas):

    # Tiendas con su código y nombre
    tiendas = tablas["store"][["business_entity_id", "name"]].copy()

    # Datos de la encuesta de la tienda (sin el nombre, que ya lo tenemos)
    encuesta = tablas["v_store_with_demographics"].drop(columns=["name"])

    # Traemos los datos de la encuesta de cada tienda
    tiendas = tiendas.merge(encuesta, on="business_entity_id", how="left", validate="one_to_one")

    # Traemos la dirección de la oficina principal ("Main Office") de cada tienda
    tiendas = tiendas.merge(direccion_principal(tablas, "Main Office"), on="business_entity_id",

                            # (continuación) left = no perder ninguna tienda
                            how="left", validate="one_to_one")

    # Renombramos las columnas al español
    tiendas = tiendas.rename(columns={

        # Código de la tienda en el origen (ej: 292)
        "business_entity_id": "id_revendedor",

        # Nombre de la tienda
        "name": "nombre",

        # Tipo de negocio y especialidad
        "business_type": "tipo_negocio", "specialty": "especialidad",

        # Año de apertura, tamaño y empleados
        "year_opened": "anio_apertura", "square_feet": "pies_cuadrados", "number_employees": "numero_empleados",

        # Ventas e ingresos anuales
        "annual_sales": "ventas_anuales", "annual_revenue": "ingresos_anuales",

        # Banco, marcas e internet
        "bank_name": "banco", "brands": "marcas", "internet": "internet",

        # Cerramos el diccionario y el paréntesis de rename
    })

    # Año, tamaño y empleados pueden venir vacíos: Int64 acepta enteros vacíos
    for columna in ["anio_apertura", "pies_cuadrados", "numero_empleados"]:

        # Convertimos la columna a entero con vacíos
        tiendas[columna] = tiendas[columna].astype("Int64")

    # Nos quedamos solo con las columnas de la dimensión
    dim_revendedor = tiendas[["id_revendedor", "nombre", "tipo_negocio", "especialidad", "anio_apertura",

                              # (continuación de la lista de columnas)
                              "pies_cuadrados", "numero_empleados", "ventas_anuales", "ingresos_anuales",

                              # (continuación de la lista de columnas)
                              "banco", "marcas", "internet", "direccion", "ciudad", "estado_provincia",

                              # (continuación de la lista de columnas)
                              "pais", "codigo_postal"]]

    # Limpiamos espacios y vacíos
    dim_revendedor = limpiar_textos(dim_revendedor, "Sin dato")

    # Traducimos el tipo de negocio (ej: "OS" -> "Bodega")
    dim_revendedor["tipo_negocio"] = traducir(dim_revendedor["tipo_negocio"], TIPO_NEGOCIO)

    # Agregamos la columna de control y devolvemos la dimensión
    return agregar_fecha_carga(dim_revendedor)


# Une empleado, persona, vendedor y territorio en la dimensión dim_empleado
def transformar_empleados(tablas):

    # Copia de la tabla de empleados
    empleados = tablas["employee"].copy()

    # Nombre y apellido de cada persona
    personas = tablas["person"][["business_entity_id", "first_name", "last_name"]]

    # Traemos el nombre de cada empleado (los dos usan business_entity_id)
    empleados = empleados.merge(personas, on="business_entity_id", how="left", validate="one_to_one")

    # Datos de vendedor: territorio, cuota, bono y comisión (solo los vendedores los tienen)
    vendedores = tablas["sales_person"][["business_entity_id", "territory_id", "sales_quota", "bonus",

                                         # (continuación) porcentaje de comisión
                                         "commission_pct"]]

    # Traemos los datos de vendedor (left: la mayoría de empleados no son vendedores)
    empleados = empleados.merge(vendedores, on="business_entity_id", how="left",

                                # (continuación) indicator agrega la columna _merge para saber quién es vendedor
                                validate="one_to_one", indicator=True)

    # Es vendedor si encontró su fila en sales_person (_merge = "both")
    empleados["es_vendedor"] = empleados["_merge"] == "both"

    # Nombre de cada territorio (ej: 5 -> "Southeast")
    territorios = tablas["sales_territory"][["territory_id", "name"]].rename(columns={"name": "territorio"})

    # Traemos el nombre del territorio del vendedor
    empleados = empleados.merge(territorios, on="territory_id", how="left", validate="many_to_one")

    # Un vendedor sin territorio fijo queda "Sin territorio"; un no vendedor, "No aplica"
    empleados["territorio"] = empleados["territorio"].fillna(

        # (continuación) elegimos el texto según sea vendedor o no
        empleados["es_vendedor"].map({True: "Sin territorio", False: "No aplica"}))

    # Renombramos las columnas al español
    empleados = empleados.rename(columns={

        # Código del empleado en el origen
        "business_entity_id": "id_empleado",

        # Documento de identidad nacional del empleado
        "national_id_number": "documento",

        # Nombre, apellido y cargo
        "first_name": "nombre", "last_name": "apellido", "job_title": "cargo",

        # Género y estado civil (se traducen más abajo)
        "gender": "genero", "marital_status": "estado_civil",

        # Cuota, bono y comisión (solo los vendedores los tienen)
        "sales_quota": "cuota_ventas", "bonus": "bono", "commission_pct": "porcentaje_comision",

        # Cerramos el diccionario y el paréntesis de rename
    })

    # Nombre completo (ej: "Tsvi" + "Reiter" -> "Tsvi Reiter")
    empleados["nombre_completo"] = empleados["nombre"] + " " + empleados["apellido"]

    # Fecha de nacimiento sin hora
    empleados["fecha_nacimiento"] = solo_fecha(empleados["birth_date"])

    # Fecha de contratación sin hora
    empleados["fecha_contratacion"] = solo_fecha(empleados["hire_date"])

    # Nos quedamos solo con las columnas de la dimensión
    dim_empleado = empleados[["id_empleado", "documento", "nombre", "apellido", "nombre_completo", "cargo",

                              # (continuación de la lista de columnas)
                              "fecha_nacimiento", "genero", "estado_civil", "fecha_contratacion", "es_vendedor",

                              # (continuación de la lista de columnas)
                              "territorio", "cuota_ventas", "bono", "porcentaje_comision"]]

    # Limpiamos espacios y vacíos
    dim_empleado = limpiar_textos(dim_empleado, "Sin dato")

    # Traducimos el género (ej: "M" -> "Masculino")
    dim_empleado["genero"] = traducir(dim_empleado["genero"], GENERO)

    # Traducimos el estado civil (ej: "M" -> "Casado")
    dim_empleado["estado_civil"] = traducir(dim_empleado["estado_civil"], ESTADO_CIVIL)

    # Agregamos la columna de control y devolvemos la dimensión
    return agregar_fecha_carga(dim_empleado)


# Calcula el rango de fechas que debe cubrir dim_fecha según los pedidos
def rango_de_fechas(encabezados):

    # Juntamos en una sola lista las fechas de pedido, vencimiento y envío
    fechas = pd.concat([encabezados["order_date"], encabezados["due_date"], encabezados["ship_date"]])

    # Empezamos el 1 de enero del año del primer pedido (ej: 2022-05-30 -> 2022-01-01)
    inicio = date(fechas.min().year, 1, 1)

    # Terminamos el 31 de diciembre del año de la última fecha (ej: 2025-07-11 -> 2025-12-31)
    fin = date(fechas.max().year, 12, 31)

    # Devolvemos los dos extremos
    return inicio, fin


# Crea la dimensión dim_fecha: un registro por cada día entre dos fechas
def crear_dim_fecha(fecha_inicio, fecha_fin):

    # Generamos todos los días entre las dos fechas (freq="D" = diario)
    dias = pd.date_range(start=fecha_inicio, end=fecha_fin, freq="D")

    # Creamos la tabla con una columna "fecha"
    dim_fecha = pd.DataFrame({"fecha": dias})

    # Sacamos el año de cada fecha (ej: 2024)
    dim_fecha["anio"] = dim_fecha["fecha"].dt.year

    # Sacamos el mes, 1 a 12 (ej: 3)
    dim_fecha["mes"] = dim_fecha["fecha"].dt.month

    # Semestre: meses 1 a 6 -> 1 y meses 7 a 12 -> 2
    dim_fecha["semestre"] = (dim_fecha["mes"] > 6).astype(int) + 1

    # Sacamos el trimestre, 1 a 4
    dim_fecha["trimestre"] = dim_fecha["fecha"].dt.quarter

    # Escribimos el nombre del mes usando el diccionario (ej: 3 -> "Marzo")
    dim_fecha["nombre_mes"] = dim_fecha["mes"].map(MESES)

    # Sacamos el día del mes, 1 a 31
    dim_fecha["dia"] = dim_fecha["fecha"].dt.day

    # Sacamos el día de la semana (0 = lunes ... 6 = domingo)
    dim_fecha["dia_semana"] = dim_fecha["fecha"].dt.weekday

    # Escribimos el nombre del día usando el diccionario (ej: 4 -> "Viernes")
    dim_fecha["nombre_dia"] = dim_fecha["dia_semana"].map(DIAS)

    # Número del día dentro del año (ej: 15 de marzo -> 75)
    dim_fecha["dia_del_anio"] = dim_fecha["fecha"].dt.dayofyear

    # Número de la semana dentro del año según la norma ISO (1 a 53)
    dim_fecha["semana_del_anio"] = dim_fecha["fecha"].dt.isocalendar().week.astype(int)

    # Año fiscal: de julio en adelante cuenta para el año siguiente (ej: agosto 2024 -> 2025)
    dim_fecha["anio_fiscal"] = dim_fecha["anio"] + (dim_fecha["mes"] >= 7).astype(int)

    # Trimestre fiscal: julio a septiembre es el 1 (ej: enero -> 3)
    dim_fecha["trimestre_fiscal"] = (dim_fecha["mes"] - 7) % 12 // 3 + 1

    # Escribimos la fecha como texto día/mes/año (ej: "15/03/2024")
    dim_fecha["fecha_texto"] = dim_fecha["fecha"].dt.strftime("%d/%m/%Y")

    # Sábado (5) y domingo (6) son fin de semana
    dim_fecha["es_fin_semana"] = dim_fecha["dia_semana"] >= 5

    # Calendario de festivos de Estados Unidos para los años del rango
    festivos = holidays.country_holidays("US", years=range(fecha_inicio.year, fecha_fin.year + 1))

    # Para cada fecha preguntamos si está en el calendario de festivos
    dim_fecha["es_festivo"] = dim_fecha["fecha"].apply(lambda dia: dia in festivos)

    # Para cada fecha traemos el nombre del festivo (ej: "Independence Day") o "No es festivo"
    dim_fecha["nombre_festivo"] = dim_fecha["fecha"].apply(lambda dia: festivos.get(dia, "No es festivo"))

    # Guardamos solo la parte de la fecha (sin hora)
    dim_fecha["fecha"] = dim_fecha["fecha"].dt.date

    # Agregamos la columna de control y devolvemos la dimensión
    return agregar_fecha_carga(dim_fecha)


# ------------------------------------------------------------------
# Líneas de venta (paso previo a los dos hechos)
# ------------------------------------------------------------------


# Busca el costo estándar que tenía cada producto el día del pedido
def costo_en_fecha(lineas, historial, productos):

    # Columnas mínimas de cada línea: su código, el producto y el día del pedido
    costos = lineas[["sales_order_detail_id", "product_id", "order_date"]]

    # Unimos cada línea con todos los costos que tuvo su producto (puede tener varios)
    costos = costos.merge(historial[["product_id", "start_date", "end_date", "standard_cost"]],

                          # (continuación) unimos por el producto
                          on="product_id", how="inner")

    # Un costo sin fecha de fin sigue vigente: le ponemos una fecha muy lejana
    fin = costos["end_date"].fillna(pd.Timestamp("2100-12-31"))

    # Dejamos solo el costo vigente el día del pedido (ej: pedido en 2023 -> costo de 2023)
    costos = costos[(costos["order_date"] >= costos["start_date"]) & (costos["order_date"] <= fin)]

    # Si dos costos se cruzan, nos quedamos con uno solo por línea
    costos = costos.drop_duplicates(subset="sales_order_detail_id")

    # Traemos ese costo a cada línea (left: no perder ninguna línea)
    lineas = lineas.merge(costos[["sales_order_detail_id", "standard_cost"]], on="sales_order_detail_id",

                          # (continuación) cada línea tiene a lo sumo un costo
                          how="left", validate="one_to_one")

    # Costo actual de cada producto, para las líneas que no encontraron costo histórico
    costo_actual = productos.set_index("product_id")["standard_cost"]

    # Si no hay costo histórico usamos el costo actual del producto
    lineas["costo_unitario"] = lineas["standard_cost"].fillna(lineas["product_id"].map(costo_actual))

    # Devolvemos las líneas con su costo unitario
    return lineas.drop(columns=["standard_cost"])


# Une encabezado y detalle de los pedidos y calcula las medidas de cada línea
def transformar_lineas_venta(tablas):

    # Copia del detalle: una fila por cada producto de un pedido
    lineas = tablas["sales_order_detail"].copy()

    # Columnas del encabezado del pedido que necesitamos
    encabezado = tablas["sales_order_header"][["sales_order_id", "sales_order_number", "order_date", "due_date",

                                               # (continuación de la lista de columnas)
                                               "ship_date", "online_order_flag", "customer_id", "sales_person_id",

                                               # (continuación de la lista de columnas)
                                               "territory_id", "currency_rate_id", "tax_amt", "freight"]]

    # Cada línea trae los datos de su pedido (muchas líneas -> un pedido)
    lineas = lineas.merge(encabezado, on="sales_order_id", how="left", validate="many_to_one")

    # Tienda de cada cliente (las ventas a revendedores son de clientes que son tiendas)
    clientes = tablas["customer"][["customer_id", "store_id"]]

    # Traemos la tienda del cliente (vacía si el cliente es una persona)
    lineas = lineas.merge(clientes, on="customer_id", how="left", validate="many_to_one")

    # Moneda de destino de cada tasa de cambio (ej: tasa 5 -> "EUR")
    tasas = tablas["currency_rate"][["currency_rate_id", "to_currency_code"]]

    # Traemos la moneda del pedido
    lineas = lineas.merge(tasas, on="currency_rate_id", how="left", validate="many_to_one")

    # Si el pedido no tiene tasa de cambio, se pagó en dólares
    lineas["codigo_moneda"] = lineas["to_currency_code"].fillna("USD").str.strip()

    # Ordenamos por pedido y línea para numerar las líneas
    lineas = lineas.sort_values(["sales_order_id", "sales_order_detail_id"])

    # Número de la línea dentro del pedido (ej: 1, 2, 3...)
    lineas["linea_pedido"] = lineas.groupby("sales_order_id").cumcount() + 1

    # Canal de la venta: pedido en línea = "internet"; si no, "revendedor"
    lineas["canal"] = lineas["online_order_flag"].map({True: "internet", False: "revendedor"})

    # Traemos el costo unitario vigente el día del pedido
    lineas = costo_en_fecha(lineas, tablas["product_cost_history"], tablas["product"])

    # Renombramos las medidas al español
    lineas = lineas.rename(columns={"sales_order_number": "numero_pedido", "order_qty": "cantidad",

                                    # (continuación) precio y descuento de una unidad
                                    "unit_price": "precio_unitario", "unit_price_discount": "porcentaje_descuento",

                                    # (continuación) valor de la línea
                                    "line_total": "monto_venta"})

    # Descuento total = precio x porcentaje x cantidad (ej: 100 x 0.10 x 2 = 20)
    lineas["monto_descuento"] = lineas["precio_unitario"] * lineas["porcentaje_descuento"] * lineas["cantidad"]

    # Costo total = costo de una unidad x cantidad (ej: 60 x 2 = 120)
    lineas["costo_total"] = lineas["costo_unitario"] * lineas["cantidad"]

    # Utilidad = lo vendido - lo que costó (ej: 180 - 120 = 60)
    lineas["utilidad"] = lineas["monto_venta"] - lineas["costo_total"]

    # Suma de las líneas de cada pedido, repetida en cada línea (ej: pedido de 900)
    total_pedido = lineas.groupby("sales_order_id")["monto_venta"].transform("sum")

    # Parte de la línea en el pedido (ej: línea de 180 en un pedido de 900 -> 0.2)
    parte = lineas["monto_venta"] / total_pedido.where(total_pedido != 0)

    # El impuesto del pedido se reparte según esa parte (ej: 0.2 x 72 = 14.4)
    lineas["impuesto"] = (lineas["tax_amt"] * parte).fillna(0)

    # El flete del pedido se reparte igual (ej: 0.2 x 22.5 = 4.5)
    lineas["flete"] = (lineas["freight"] * parte).fillna(0)

    # Devolvemos las líneas con sus códigos naturales y sus medidas
    return lineas


# ------------------------------------------------------------------
# Hechos
# ------------------------------------------------------------------


# Cambia un código natural por la llave subrogada de una dimensión (ej: producto 771 -> key 315)
def traer_llave(hecho, dimension, columna_hecho, columna_dimension, llave, nombre_llave=None):

    # Tomamos de la dimensión solo la llave y el código natural
    pares = dimension[[llave, columna_dimension]].rename(columns={columna_dimension: columna_hecho})

    # Si la llave cumple un papel (ej: fecha de envío), le cambiamos el nombre
    if nombre_llave is not None:

        # Renombramos la llave (ej: key_dim_fecha -> key_fecha_envio)
        pares = pares.rename(columns={llave: nombre_llave})

    # left = no perder ninguna venta; many_to_one = avisa si la dimensión tuviera repetidos
    return hecho.merge(pares, on=columna_hecho, how="left", validate="many_to_one")


# Construye un hecho (internet o revendedor) cambiando códigos naturales por llaves subrogadas
def transformar_hecho_ventas(lineas, dimensiones, canal):

    # Tomamos solo las líneas del canal pedido (ej: "internet")
    hecho = lineas[lineas["canal"] == canal].copy()

    # Fechas de la dimensión como fecha-hora sin hora, para poder unir
    fechas = dimensiones["dim_fecha"][["key_dim_fecha", "fecha"]].copy()

    # Nos aseguramos de que la fecha de la dimensión sea de tipo fecha
    fechas["fecha"] = pd.to_datetime(fechas["fecha"]).dt.normalize()

    # Recorremos los tres papeles de la fecha: pedido, vencimiento y envío
    for columna, nombre_llave in [("order_date", "key_fecha_pedido"), ("due_date", "key_fecha_vencimiento"),

                                  # (continuación) la fecha de envío
                                  ("ship_date", "key_fecha_envio")]:

        # Quitamos la hora para unir por día (ej: 2024-03-15 00:00 -> 2024-03-15)
        hecho[columna] = pd.to_datetime(hecho[columna]).dt.normalize()

        # Traemos la llave de dim_fecha con el nombre de su papel
        hecho = traer_llave(hecho, fechas, columna, "fecha", "key_dim_fecha", nombre_llave)

    # Llave del producto (product_id -> key_dim_producto)
    hecho = traer_llave(hecho, dimensiones["dim_producto"], "product_id", "id_producto", "key_dim_producto")

    # Llave de la promoción (special_offer_id -> key_dim_promocion)
    hecho = traer_llave(hecho, dimensiones["dim_promocion"], "special_offer_id", "id_promocion",

                        # (continuación) llave que trae
                        "key_dim_promocion")

    # Llave de la moneda (codigo_moneda -> key_dim_moneda)
    hecho = traer_llave(hecho, dimensiones["dim_moneda"], "codigo_moneda", "codigo_moneda", "key_dim_moneda")

    # Llave del territorio (territory_id -> key_dim_territorio)
    hecho = traer_llave(hecho, dimensiones["dim_territorio"], "territory_id", "id_territorio",

                        # (continuación) llave que trae
                        "key_dim_territorio")

    # Llaves propias de cada canal
    if canal == "internet":

        # Llave del cliente que compró (customer_id -> key_dim_cliente)
        hecho = traer_llave(hecho, dimensiones["dim_cliente"], "customer_id", "id_cliente", "key_dim_cliente")

        # Llaves que tendrá este hecho
        llaves = ["key_dim_producto", "key_dim_cliente"]

    # Si no es internet, son ventas a revendedores
    else:

        # Llave de la tienda que compró (store_id -> key_dim_revendedor)
        hecho = traer_llave(hecho, dimensiones["dim_revendedor"], "store_id", "id_revendedor",

                            # (continuación) llave que trae
                            "key_dim_revendedor")

        # Llave del vendedor que hizo la venta (sales_person_id -> key_dim_empleado)
        hecho = traer_llave(hecho, dimensiones["dim_empleado"], "sales_person_id", "id_empleado",

                            # (continuación) llave que trae
                            "key_dim_empleado")

        # Llaves que tendrá este hecho
        llaves = ["key_dim_producto", "key_dim_revendedor", "key_dim_empleado"]

    # Llaves comunes a los dos hechos
    llaves += ["key_dim_promocion", "key_dim_moneda", "key_dim_territorio",

               # (continuación) las tres fechas
               "key_fecha_pedido", "key_fecha_vencimiento", "key_fecha_envio"]

    # Medidas del hecho: los números que se suman en los reportes
    medidas = ["cantidad", "precio_unitario", "porcentaje_descuento", "monto_descuento", "monto_venta",

               # (continuación de la lista de medidas)
               "costo_unitario", "costo_total", "utilidad", "impuesto", "flete"]

    # Nos quedamos con el número de pedido, la línea, las llaves y las medidas
    hecho = hecho[["numero_pedido", "linea_pedido"] + llaves + medidas].copy()

    # Las llaves quedan como enteros que aceptan vacíos (Int64)
    for llave in llaves:

        # Convertimos la llave a entero (ej: 315.0 -> 315)
        hecho[llave] = hecho[llave].astype("Int64")

    # Redondeamos las medidas de dinero a 4 decimales, como en la base origen
    for medida in medidas[1:]:

        # Redondeamos la medida (ej: 14.400000001 -> 14.4)
        hecho[medida] = hecho[medida].astype(float).round(4)

    # Agregamos la columna de control y devolvemos el hecho
    return agregar_fecha_carga(hecho)
