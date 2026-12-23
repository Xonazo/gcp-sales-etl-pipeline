
from google.cloud import storage, bigquery
import pandas as pd
from io import StringIO


# ==========================================
# CONFIGURACION
# ==========================================

PROJECT_ID = "sales-data-pipeline-518420"
BUCKET_NAME = "sales-pipeline-raw-em-2026"

DATASET_ID = "sales_dataset"
TABLA_ID = "ventas"

CARPETA_ENTRADA = "incoming/"
CARPETA_PROCESADOS = "processed/"
CARPETA_RECHAZADOS = "rejected/"


# ==========================================
# CONEXION CON GOOGLE CLOUD STORAGE
# ==========================================

def conectar_gcp():

    client = storage.Client(project=PROJECT_ID)
    bucket = client.bucket(BUCKET_NAME)

    print("Conectado con Google Cloud Storage")
    print(f"Bucket: {bucket.name}")

    return bucket


# ==========================================
# CONEXION CON BIGQUERY
# ==========================================

def conectar_bigquery():

    client = bigquery.Client(project=PROJECT_ID)

    tabla_id = f"{PROJECT_ID}.{DATASET_ID}.{TABLA_ID}"

    print("Conectado con BigQuery")
    print(f"Tabla destino: {tabla_id}")

    return client


# ==========================================
# DESCARGA DE DATOS
# ==========================================

def descargar_ventas(bucket, nombre_archivo):

    blob = bucket.blob(nombre_archivo)
    contenido = blob.download_as_text()

    df = pd.read_csv(StringIO(contenido))

    print(f"\nArchivo descargado: {nombre_archivo}")
    print(df)

    return df


# ==========================================
# ANALISIS DE DATOS
# ==========================================

def analizar_ventas(df):

    print("\nValores vacios por columna:")
    print(df.isna().sum())

    print("\nFilas completamente duplicadas:")
    print(df.duplicated().sum())

    print("\nIDs duplicados:")
    print(df["id_venta"].duplicated().sum())

    print("\nFechas invalidas:")

    fechas = pd.to_datetime(
        df["fecha"],
        format="mixed",
        dayfirst=True,
        errors="coerce"
    )

    print(fechas.isna().sum())

    print("\nCantidades menores o iguales a cero:")
    print(df[df["cantidad"] <= 0])

    print("\nPrecios menores o iguales a cero:")
    print(df[df["precio"] <= 0])


# ==========================================
# LIMPIEZA Y VALIDACION
# ==========================================

def limpiar_ventas(df):

    df_trabajo = df.copy()

    # Normalizar fechas
    df_trabajo["fecha"] = pd.to_datetime(
        df_trabajo["fecha"],
        format="mixed",
        dayfirst=True,
        errors="coerce"
    )

    # Identificar IDs duplicados
    ids_duplicados = df_trabajo["id_venta"].duplicated(
        keep=False
    )

    # Reglas para aceptar una venta
    ventas_validas = (
        df_trabajo["id_venta"].notna()
        & ~ids_duplicados
        & df_trabajo["fecha"].notna()
        & df_trabajo["producto"].notna()
        & df_trabajo["producto"].astype(str).str.strip().ne("")
        & df_trabajo["cantidad"].notna()
        & (df_trabajo["cantidad"] > 0)
        & df_trabajo["precio"].notna()
        & (df_trabajo["precio"] > 0)
    )

    # Separar registros
    df_validas = df_trabajo[ventas_validas].copy()
    df_rechazadas = df_trabajo[~ventas_validas].copy()

    print("\nVentas validas:")
    print(df_validas)

    print("\nVentas rechazadas:")
    print(df_rechazadas)

    print("\nResumen:")
    print("Total recibido:", len(df_trabajo))
    print("Ventas validas:", len(df_validas))
    print("Ventas rechazadas:", len(df_rechazadas))

    return df_validas, df_rechazadas


# ==========================================
# SUBIR CSV A GOOGLE CLOUD STORAGE
# ==========================================

def subir_csv(bucket, df, ruta_destino):

    contenido_csv = df.to_csv(index=False)

    blob = bucket.blob(ruta_destino)

    blob.upload_from_string(
        contenido_csv,
        content_type="text/csv"
    )

    print(f"Archivo subido: {ruta_destino}")


# ==========================================
# CARGAR VENTAS EN BIGQUERY
# ==========================================

def cargar_bigquery(client, df):

    if df.empty:
        print("\nNo hay ventas validas para cargar en BigQuery")
        return

    tabla_destino = f"{PROJECT_ID}.{DATASET_ID}.{TABLA_ID}"
    tabla_temporal = f"{PROJECT_ID}.{DATASET_ID}.ventas_temporal"

    df_carga = df.copy()

    # Preparar los tipos de datos para BigQuery
    df_carga["id_venta"] = df_carga["id_venta"].astype("int64")
    df_carga["fecha"] = df_carga["fecha"].dt.date
    df_carga["cantidad"] = df_carga["cantidad"].astype("int64")

    # Configurar carga a tabla temporal
    configuracion = bigquery.LoadJobConfig(
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE
    )

    # Cargar DataFrame en tabla temporal
    job = client.load_table_from_dataframe(
        df_carga,
        tabla_temporal,
        job_config=configuracion
    )

    job.result()

    print(f"\nVentas cargadas en tabla temporal: {len(df_carga)}")

    # Fusionar datos temporales con tabla definitiva
    consulta = f"""
        MERGE `{tabla_destino}` AS destino
        USING `{tabla_temporal}` AS origen
        ON destino.id_venta = origen.id_venta

        WHEN MATCHED THEN
            UPDATE SET
                fecha = origen.fecha,
                producto = origen.producto,
                cantidad = origen.cantidad,
                precio = origen.precio

        WHEN NOT MATCHED THEN
            INSERT (
                id_venta,
                fecha,
                producto,
                cantidad,
                precio
            )
            VALUES (
                origen.id_venta,
                origen.fecha,
                origen.producto,
                origen.cantidad,
                origen.precio
            )
    """

    job_merge = client.query(consulta)
    job_merge.result()

    print("Ventas sincronizadas correctamente con BigQuery")
    print(f"Tabla destino: {tabla_destino}")


# ==========================================
# PROCESAR UN ARCHIVO
# ==========================================

def procesar_archivo(bucket, bigquery_client, nombre_archivo):

    print("\n" + "=" * 50)
    print(f"Procesando: {nombre_archivo}")
    print("=" * 50)

    # Descargar
    df = descargar_ventas(bucket, nombre_archivo)

    # Analizar
    analizar_ventas(df)

    # Limpiar
    df_validas, df_rechazadas = limpiar_ventas(df)

    # Obtener nombre original sin extension
    nombre_base = nombre_archivo.split("/")[-1].rsplit(".", 1)[0]

    # Subir resultados validos
    ruta_validas = f"{CARPETA_PROCESADOS}{nombre_base}_validas.csv"

    subir_csv(
        bucket,
        df_validas,
        ruta_validas
    )

    # Subir resultados rechazados
    ruta_rechazadas = f"{CARPETA_RECHAZADOS}{nombre_base}_rechazadas.csv"

    subir_csv(
        bucket,
        df_rechazadas,
        ruta_rechazadas
    )

    # Cargar ventas validas en BigQuery
    cargar_bigquery(
        bigquery_client,
        df_validas
    )


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    print("Iniciando proceso ETL")

    # Conectar con Google Cloud Storage
    bucket = conectar_gcp()

    # Conectar con BigQuery
    bigquery_client = conectar_bigquery()

    # Buscar archivos en incoming/
    blobs = bucket.list_blobs(prefix=CARPETA_ENTRADA)

    # Obtener nombres de archivos CSV
    archivos_csv = [
        blob.name
        for blob in blobs
        if blob.name.lower().endswith(".csv")
    ]

    if not archivos_csv:
        print("\nNo se encontraron archivos CSV")
        return

    print(f"\nArchivos CSV encontrados: {len(archivos_csv)}")

    # Procesar cada archivo
    for nombre_archivo in archivos_csv:

        procesar_archivo(
            bucket,
            bigquery_client,
            nombre_archivo
        )

    print("\nProceso ETL finalizado")


# ==========================================
# EJECUCION
# ==========================================

if __name__ == "__main__":
    main()
