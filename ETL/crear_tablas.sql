-- ============================================================
-- crear_tablas.sql : crea las tablas vacías de la bodega (datamarts de ventas)
-- Primero las dimensiones y al final los dos hechos (que dependen de ellas)
-- El programa principal lo ejecuta solo, la primera vez, si la bodega está vacía
-- ============================================================

-- Dimensión fecha: un registro por cada día del calendario (ej: 2024-03-15)
CREATE TABLE IF NOT EXISTS dim_fecha (

    -- Llave subrogada: un número que PostgreSQL pone solo (1, 2, 3...)
    key_dim_fecha SERIAL PRIMARY KEY,

    -- El día que representa la fila (ej: 2024-03-15); UNIQUE impide días repetidos
    fecha DATE UNIQUE,

    -- Año (ej: 2024)
    anio INTEGER,

    -- Semestre del año, 1 o 2 (ej: marzo -> 1)
    semestre INTEGER,

    -- Trimestre del año, 1 a 4 (ej: marzo -> 1)
    trimestre INTEGER,

    -- Mes en número, 1 a 12 (ej: marzo -> 3)
    mes INTEGER,

    -- Nombre del mes en español (ej: "Marzo")
    nombre_mes VARCHAR(20),

    -- Día del mes, 1 a 31 (ej: 15)
    dia INTEGER,

    -- Día de la semana en número (0 = lunes ... 6 = domingo)
    dia_semana INTEGER,

    -- Nombre del día en español (ej: "Viernes")
    nombre_dia VARCHAR(20),

    -- Número del día dentro del año, 1 a 366 (ej: 15 de marzo -> 75)
    dia_del_anio INTEGER,

    -- Número de la semana dentro del año, 1 a 53
    semana_del_anio INTEGER,

    -- Año fiscal de Adventure Works: empieza el 1 de julio (ej: agosto 2024 -> 2025)
    anio_fiscal INTEGER,

    -- Trimestre fiscal, 1 a 4 (ej: julio -> 1, enero -> 3)
    trimestre_fiscal INTEGER,

    -- La fecha escrita como texto dd/mm/aaaa (ej: "15/03/2024")
    fecha_texto VARCHAR(10),

    -- ¿Es sábado o domingo?
    es_fin_semana BOOLEAN,

    -- ¿Es festivo en Estados Unidos (país sede de Adventure Works)?
    es_festivo BOOLEAN,

    -- Nombre del festivo (ej: "Independence Day"); "No es festivo" si no lo es
    nombre_festivo VARCHAR(100),

    -- Columna de control: día en que se cargó el registro
    fecha_carga DATE
);

-- Dimensión territorio: la zona de ventas (ej: "Northwest", Estados Unidos, Norteamérica)
CREATE TABLE IF NOT EXISTS dim_territorio (

    -- Llave subrogada del territorio
    key_dim_territorio SERIAL PRIMARY KEY,

    -- Llave natural: el código del territorio en la base origen (ej: 1)
    id_territorio INTEGER UNIQUE,

    -- Nombre de la región (ej: "Northwest")
    region VARCHAR(50),

    -- Código del país (ej: "US")
    codigo_pais VARCHAR(3),

    -- Nombre del país (ej: "United States")
    pais VARCHAR(50),

    -- Grupo o continente en español (ej: "Norteamérica")
    grupo VARCHAR(50),

    -- Columna de control
    fecha_carga DATE
);

-- Dimensión moneda: en qué moneda se hizo la venta (ej: "USD", "EUR")
CREATE TABLE IF NOT EXISTS dim_moneda (

    -- Llave subrogada de la moneda
    key_dim_moneda SERIAL PRIMARY KEY,

    -- Llave natural: código de 3 letras (ej: "EUR")
    codigo_moneda VARCHAR(3) UNIQUE,

    -- Nombre de la moneda (ej: "Euro")
    nombre VARCHAR(50),

    -- Columna de control
    fecha_carga DATE
);

-- Dimensión promoción: el descuento que tuvo la venta (ej: "Volume Discount 11 to 14")
CREATE TABLE IF NOT EXISTS dim_promocion (

    -- Llave subrogada de la promoción
    key_dim_promocion SERIAL PRIMARY KEY,

    -- Llave natural: código de la oferta en la base origen (ej: 2)
    id_promocion INTEGER UNIQUE,

    -- Descripción de la promoción
    descripcion VARCHAR(255),

    -- Porcentaje de descuento como fracción (ej: 0.02 = 2 %)
    porcentaje_descuento NUMERIC(10,4),

    -- Tipo de promoción (ej: "Volume Discount")
    tipo VARCHAR(50),

    -- A quién va dirigida (ej: "Reseller")
    categoria VARCHAR(50),

    -- Día en que empieza la promoción
    fecha_inicio DATE,

    -- Día en que termina la promoción
    fecha_fin DATE,

    -- Cantidad mínima de unidades para tener el descuento (ej: 11)
    cantidad_minima INTEGER,

    -- Cantidad máxima de unidades (vacío si no tiene límite)
    cantidad_maxima INTEGER,

    -- Columna de control
    fecha_carga DATE
);

-- Dimensión producto: qué se vendió, con su subcategoría y categoría (ej: "Mountain-200 Black, 38")
CREATE TABLE IF NOT EXISTS dim_producto (

    -- Llave subrogada del producto
    key_dim_producto SERIAL PRIMARY KEY,

    -- Llave natural: código del producto en la base origen (ej: 771)
    id_producto INTEGER UNIQUE,

    -- Código comercial del producto (ej: "BK-M68B-38")
    numero_producto VARCHAR(25),

    -- Nombre del producto
    nombre VARCHAR(100),

    -- Color (ej: "Black"); "Sin dato" si no tiene
    color VARCHAR(20),

    -- Talla (ej: "38"); "Sin dato" si no tiene
    talla VARCHAR(10),

    -- Peso del producto
    peso NUMERIC(10,2),

    -- Línea de producto en español (ej: "M" -> "Montaña")
    linea_producto VARCHAR(30),

    -- Clase en español (ej: "H" -> "Alta")
    clase VARCHAR(30),

    -- Estilo en español (ej: "W" -> "Mujer")
    estilo VARCHAR(30),

    -- Costo estándar actual de fabricar o comprar el producto
    costo_estandar NUMERIC(19,4),

    -- Precio de lista actual
    precio_lista NUMERIC(19,4),

    -- Días que tarda en fabricarse
    dias_fabricacion INTEGER,

    -- Subcategoría (ej: "Mountain Bikes")
    subcategoria VARCHAR(50),

    -- Categoría (ej: "Bikes")
    categoria VARCHAR(50),

    -- Modelo (ej: "Mountain-200")
    modelo VARCHAR(50),

    -- Día en que se empezó a vender
    fecha_inicio_venta DATE,

    -- Día en que se dejó de vender (vacío si se sigue vendiendo)
    fecha_fin_venta DATE,

    -- "Actual" si se sigue vendiendo o "Descontinuado"
    estado VARCHAR(20),

    -- Columna de control
    fecha_carga DATE
);

-- Dimensión cliente: las personas que compran por internet (ej: "Jon Yang")
CREATE TABLE IF NOT EXISTS dim_cliente (

    -- Llave subrogada del cliente
    key_dim_cliente SERIAL PRIMARY KEY,

    -- Llave natural: código del cliente en la base origen (ej: 11000)
    id_cliente INTEGER UNIQUE,

    -- Número de cuenta del cliente (ej: "AW00011000")
    numero_cuenta VARCHAR(10),

    -- Título (ej: "Mr."); "Sin dato" si no tiene
    titulo VARCHAR(8),

    -- Primer nombre
    nombre VARCHAR(50),

    -- Segundo nombre o inicial
    segundo_nombre VARCHAR(50),

    -- Apellido
    apellido VARCHAR(50),

    -- Nombre completo armado en la transformación (ej: "Jon V Yang")
    nombre_completo VARCHAR(160),

    -- Correo electrónico
    correo VARCHAR(50),

    -- Fecha de nacimiento
    fecha_nacimiento DATE,

    -- Estado civil en español (ej: "M" -> "Casado")
    estado_civil VARCHAR(20),

    -- Género en español (ej: "F" -> "Femenino")
    genero VARCHAR(20),

    -- Rango de ingreso anual (ej: "50001-75000")
    ingreso_anual VARCHAR(30),

    -- Total de hijos
    total_hijos INTEGER,

    -- Hijos que viven en la casa
    hijos_en_casa INTEGER,

    -- Nivel de estudios en español (ej: "Bachelors" -> "Pregrado")
    educacion VARCHAR(40),

    -- Ocupación en español (ej: "Professional" -> "Profesional")
    ocupacion VARCHAR(40),

    -- ¿Es dueño de su casa?
    propietario_vivienda BOOLEAN,

    -- Número de carros que tiene
    numero_carros INTEGER,

    -- Día de la primera compra
    fecha_primera_compra DATE,

    -- Dirección de la casa
    direccion VARCHAR(120),

    -- Ciudad (ej: "Seattle")
    ciudad VARCHAR(30),

    -- Estado o provincia (ej: "Washington")
    estado_provincia VARCHAR(50),

    -- País (ej: "United States")
    pais VARCHAR(50),

    -- Código postal
    codigo_postal VARCHAR(15),

    -- Columna de control
    fecha_carga DATE
);

-- Dimensión revendedor: las tiendas que le compran a Adventure Works para revender
CREATE TABLE IF NOT EXISTS dim_revendedor (

    -- Llave subrogada del revendedor
    key_dim_revendedor SERIAL PRIMARY KEY,

    -- Llave natural: código de la tienda en la base origen (ej: 292)
    id_revendedor INTEGER UNIQUE,

    -- Nombre de la tienda (ej: "Next-Door Bike Store")
    nombre VARCHAR(50),

    -- Tipo de negocio en español (ej: "BS" -> "Tienda especializada")
    tipo_negocio VARCHAR(40),

    -- Especialidad de la tienda (ej: "Mountain")
    especialidad VARCHAR(30),

    -- Año en que abrió
    anio_apertura INTEGER,

    -- Tamaño del local en pies cuadrados
    pies_cuadrados INTEGER,

    -- Número de empleados
    numero_empleados INTEGER,

    -- Ventas anuales de la tienda
    ventas_anuales NUMERIC(19,4),

    -- Ingresos anuales de la tienda
    ingresos_anuales NUMERIC(19,4),

    -- Banco con el que trabaja
    banco VARCHAR(50),

    -- Cantidad de marcas que vende (ej: "4+")
    marcas VARCHAR(10),

    -- Tipo de conexión a internet (ej: "DSL")
    internet VARCHAR(10),

    -- Dirección de la oficina principal
    direccion VARCHAR(120),

    -- Ciudad
    ciudad VARCHAR(30),

    -- Estado o provincia
    estado_provincia VARCHAR(50),

    -- País
    pais VARCHAR(50),

    -- Código postal
    codigo_postal VARCHAR(15),

    -- Columna de control
    fecha_carga DATE
);

-- Dimensión empleado: los empleados, con los datos de vendedor para quienes venden
CREATE TABLE IF NOT EXISTS dim_empleado (

    -- Llave subrogada del empleado
    key_dim_empleado SERIAL PRIMARY KEY,

    -- Llave natural: código del empleado en la base origen (ej: 279)
    id_empleado INTEGER UNIQUE,

    -- Documento de identidad nacional
    documento VARCHAR(15),

    -- Primer nombre
    nombre VARCHAR(50),

    -- Apellido
    apellido VARCHAR(50),

    -- Nombre completo (ej: "Tsvi Reiter")
    nombre_completo VARCHAR(160),

    -- Cargo (ej: "Sales Representative")
    cargo VARCHAR(50),

    -- Fecha de nacimiento
    fecha_nacimiento DATE,

    -- Género en español
    genero VARCHAR(20),

    -- Estado civil en español
    estado_civil VARCHAR(20),

    -- Día en que fue contratado
    fecha_contratacion DATE,

    -- ¿Es vendedor? (solo los vendedores tienen ventas a revendedores)
    es_vendedor BOOLEAN,

    -- Territorio que atiende el vendedor (ej: "Southeast"); "No aplica" si no vende
    territorio VARCHAR(50),

    -- Cuota de ventas del vendedor
    cuota_ventas NUMERIC(19,4),

    -- Bono del vendedor
    bono NUMERIC(19,4),

    -- Comisión como fracción (ej: 0.015 = 1,5 %)
    porcentaje_comision NUMERIC(10,4),

    -- Columna de control
    fecha_carga DATE
);

-- Hecho ventas por internet: una fila por cada línea (producto) de un pedido hecho en línea
CREATE TABLE IF NOT EXISTS hecho_ventas_internet (

    -- Llave propia del hecho
    key_hecho_ventas_internet SERIAL PRIMARY KEY,

    -- Número del pedido (dimensión degenerada, ej: "SO43697")
    numero_pedido VARCHAR(25),

    -- Número de la línea dentro del pedido (ej: 1, 2, 3)
    linea_pedido INTEGER,

    -- Producto vendido
    key_dim_producto INTEGER REFERENCES dim_producto(key_dim_producto),

    -- Cliente que compró
    key_dim_cliente INTEGER REFERENCES dim_cliente(key_dim_cliente),

    -- Promoción aplicada
    key_dim_promocion INTEGER REFERENCES dim_promocion(key_dim_promocion),

    -- Moneda de la venta
    key_dim_moneda INTEGER REFERENCES dim_moneda(key_dim_moneda),

    -- Territorio de la venta
    key_dim_territorio INTEGER REFERENCES dim_territorio(key_dim_territorio),

    -- Día del pedido (dim_fecha usada como "fecha de pedido")
    key_fecha_pedido INTEGER REFERENCES dim_fecha(key_dim_fecha),

    -- Día de vencimiento (dim_fecha usada como "fecha de vencimiento")
    key_fecha_vencimiento INTEGER REFERENCES dim_fecha(key_dim_fecha),

    -- Día de envío (dim_fecha usada como "fecha de envío")
    key_fecha_envio INTEGER REFERENCES dim_fecha(key_dim_fecha),

    -- Medida: unidades vendidas
    cantidad INTEGER,

    -- Medida: precio de una unidad
    precio_unitario NUMERIC(19,4),

    -- Medida: descuento por unidad como fracción (ej: 0.10 = 10 %)
    porcentaje_descuento NUMERIC(10,4),

    -- Medida: valor total del descuento de la línea
    monto_descuento NUMERIC(19,4),

    -- Medida: valor vendido en la línea (precio x cantidad - descuento)
    monto_venta NUMERIC(19,4),

    -- Medida: costo estándar de una unidad el día del pedido
    costo_unitario NUMERIC(19,4),

    -- Medida: costo total de la línea (costo unitario x cantidad)
    costo_total NUMERIC(19,4),

    -- Medida: utilidad de la línea (monto venta - costo total)
    utilidad NUMERIC(19,4),

    -- Medida: parte del impuesto del pedido que le toca a la línea
    impuesto NUMERIC(19,4),

    -- Medida: parte del flete del pedido que le toca a la línea
    flete NUMERIC(19,4),

    -- Columna de control
    fecha_carga DATE,

    -- Una misma línea de un pedido no puede repetirse
    UNIQUE (numero_pedido, linea_pedido)
);

-- Hecho ventas a revendedores: una fila por cada línea (producto) de un pedido de una tienda
CREATE TABLE IF NOT EXISTS hecho_ventas_revendedor (

    -- Llave propia del hecho
    key_hecho_ventas_revendedor SERIAL PRIMARY KEY,

    -- Número del pedido (dimensión degenerada, ej: "SO43659")
    numero_pedido VARCHAR(25),

    -- Número de la línea dentro del pedido
    linea_pedido INTEGER,

    -- Producto vendido
    key_dim_producto INTEGER REFERENCES dim_producto(key_dim_producto),

    -- Tienda que compró
    key_dim_revendedor INTEGER REFERENCES dim_revendedor(key_dim_revendedor),

    -- Vendedor de Adventure Works que hizo la venta
    key_dim_empleado INTEGER REFERENCES dim_empleado(key_dim_empleado),

    -- Promoción aplicada
    key_dim_promocion INTEGER REFERENCES dim_promocion(key_dim_promocion),

    -- Moneda de la venta
    key_dim_moneda INTEGER REFERENCES dim_moneda(key_dim_moneda),

    -- Territorio de la venta
    key_dim_territorio INTEGER REFERENCES dim_territorio(key_dim_territorio),

    -- Día del pedido
    key_fecha_pedido INTEGER REFERENCES dim_fecha(key_dim_fecha),

    -- Día de vencimiento
    key_fecha_vencimiento INTEGER REFERENCES dim_fecha(key_dim_fecha),

    -- Día de envío
    key_fecha_envio INTEGER REFERENCES dim_fecha(key_dim_fecha),

    -- Medida: unidades vendidas
    cantidad INTEGER,

    -- Medida: precio de una unidad
    precio_unitario NUMERIC(19,4),

    -- Medida: descuento por unidad como fracción
    porcentaje_descuento NUMERIC(10,4),

    -- Medida: valor total del descuento de la línea
    monto_descuento NUMERIC(19,4),

    -- Medida: valor vendido en la línea
    monto_venta NUMERIC(19,4),

    -- Medida: costo estándar de una unidad el día del pedido
    costo_unitario NUMERIC(19,4),

    -- Medida: costo total de la línea
    costo_total NUMERIC(19,4),

    -- Medida: utilidad de la línea
    utilidad NUMERIC(19,4),

    -- Medida: parte del impuesto del pedido que le toca a la línea
    impuesto NUMERIC(19,4),

    -- Medida: parte del flete del pedido que le toca a la línea
    flete NUMERIC(19,4),

    -- Columna de control
    fecha_carga DATE,

    -- Una misma línea de un pedido no puede repetirse
    UNIQUE (numero_pedido, linea_pedido)
);

-- Índices para que las consultas que unen los hechos con sus dimensiones sean rápidas
-- Índice sobre el producto en ventas por internet
CREATE INDEX IF NOT EXISTS idx_internet_producto ON hecho_ventas_internet (key_dim_producto);

-- Índice sobre el cliente en ventas por internet
CREATE INDEX IF NOT EXISTS idx_internet_cliente ON hecho_ventas_internet (key_dim_cliente);

-- Índice sobre la fecha de pedido en ventas por internet
CREATE INDEX IF NOT EXISTS idx_internet_fecha ON hecho_ventas_internet (key_fecha_pedido);

-- Índice sobre el producto en ventas a revendedores
CREATE INDEX IF NOT EXISTS idx_revendedor_producto ON hecho_ventas_revendedor (key_dim_producto);

-- Índice sobre el revendedor en ventas a revendedores
CREATE INDEX IF NOT EXISTS idx_revendedor_tienda ON hecho_ventas_revendedor (key_dim_revendedor);

-- Índice sobre la fecha de pedido en ventas a revendedores
CREATE INDEX IF NOT EXISTS idx_revendedor_fecha ON hecho_ventas_revendedor (key_fecha_pedido);
