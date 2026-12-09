# conexion.py : lee la configuración y crea las conexiones a las bases de datos

# Importamos yaml para poder leer el archivo configuracion.yml
import yaml

# Importamos Path para armar rutas de archivos que sirvan en Windows, Mac y Linux
from pathlib import Path

# Importamos create_engine (crea la conexión), URL (arma la dirección) y text (escribe SQL)
from sqlalchemy import create_engine, URL, text

# Guardamos la carpeta principal del proyecto 
CARPETA_PROYECTO = Path(__file__).resolve().parent.parent


# Función que lee el archivo configuracion.yml y lo devuelve como diccionario
def leer_configuracion():

    # Armamos la ruta completa al archivo, sin importar desde dónde se ejecute
    ruta_archivo = CARPETA_PROYECTO / "configuracion.yml"

    # Abrimos el archivo en modo lectura ("r") con tildes y eñes (utf-8)
    with open(ruta_archivo, "r", encoding="utf-8") as archivo:

        # Convertimos el texto en diccionario (ej: config["origen"]["puerto"] -> 5432)
        configuracion = yaml.safe_load(archivo)
        
    # Devolvemos el diccionario con toda la configuración
    return configuracion


# Arma la dirección de una base de datos con sus partes (usuario, clave, servidor...)
def armar_direccion(datos, base_datos):

    # URL.create junta las partes y protege los espacios y símbolos (ej: "adventure works OLTP")
    return URL.create(

        # Tipo de base de datos y conector: PostgreSQL usando psycopg2
        drivername="postgresql+psycopg2",

        # Usuario de PostgreSQL (ej: "postgres")
        username=datos["usuario"],

        # Contraseña del usuario (str por si en el .yml es un número, ej: 1234)
        password=str(datos["contrasena"]),

        # Servidor donde está la base (ej: "localhost")
        host=datos["servidor"],

        # Puerto de PostgreSQL (ej: 5432)
        port=datos["puerto"],

        # Nombre de la base de datos
        database=base_datos,

        # Cerramos el paréntesis de URL.create
    )


# Función que recibe los datos de una base y devuelve una conexión lista
def crear_conexion(datos):

    # Creamos la conexión (engine) a la base que dice la configuración
    return create_engine(armar_direccion(datos, datos["base_datos"]))


# Crea la base de datos de la bodega si todavía no existe (así no hay que crearla a mano)
def crear_bodega_si_no_existe(datos):

    # Nos conectamos a la base "postgres", que siempre existe, en modo AUTOCOMMIT
    # (CREATE DATABASE no se puede ejecutar dentro de una transacción)
    administrador = create_engine(armar_direccion(datos, "postgres"), isolation_level="AUTOCOMMIT")

    # Abrimos la conexión de administrador (se cierra sola al salir del with)
    with administrador.connect() as con:

        # Preguntamos si ya existe una base con ese nombre (devuelve 1 o None)
        existe = con.execute(text("SELECT 1 FROM pg_database WHERE datname = :nombre"),

                             # (continuación) el nombre se pasa aparte para evitar errores con comillas
                             {"nombre": datos["base_datos"]}).scalar()

        # Si no existe, la creamos vacía
        if existe is None:

            # Las comillas dobles respetan mayúsculas y espacios (ej: "datamart_ventas")
            con.execute(text(f'CREATE DATABASE "{datos["base_datos"]}"'))

            # Avisamos que se creó
            print(f"  Base de datos {datos['base_datos']} creada.")

    # Cerramos todas las conexiones de administración
    administrador.dispose()
