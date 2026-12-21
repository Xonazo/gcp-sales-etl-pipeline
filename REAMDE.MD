# Sales Data Pipeline – Google Cloud Platform

## Descripción

Proyecto de ingeniería de datos que implementa un proceso ETL (Extract, Transform, Load) utilizando Python y servicios de Google Cloud Platform.

El objetivo es procesar archivos CSV almacenados en Cloud Storage, validar y limpiar sus datos, separar los registros válidos de los rechazados y almacenar los resultados nuevamente en la nube.

El procesamiento se ejecuta mediante contenedores Docker desplegados como Cloud Run Jobs.

Este proyecto busca simular un escenario real en el que una empresa recibe archivos de ventas y necesita automatizar su procesamiento antes de utilizarlos para análisis de datos.

## Arquitectura actual

```text
              Google Cloud Storage
                       |
                       |
                Archivos CSV
                       |
                       v
                 Cloud Run Jobs
                       |
                       v
                Docker Container
                       |
                       v
                 Python + Pandas
                       |
              Extracción y limpieza
                       |
              Validación de datos
                       |
                +------+------+
                |             |
                v             v
             Válidos       Rechazados
                |             |
                v             v
           processed/     rejected/
                |             |
                +------+------+
                       |
                       v
                Google Cloud
                   Storage

                 Cloud Logging
              Registro de ejecución
```

## Tecnologías utilizadas

| Tecnología | Uso en el proyecto |
|---|---|
| Python 3.12 | Lenguaje principal del procesamiento ETL. |
| Pandas | Lectura, manipulación, validación y limpieza de datos. |
| Google Cloud Storage | Almacenamiento de archivos CSV originales y procesados. |
| Google Cloud SDK | Administración y configuración de recursos de GCP desde la terminal. |
| Docker | Empaquetamiento de la aplicación y sus dependencias. |
| Artifact Registry | Almacenamiento de la imagen Docker. |
| Cloud Run Jobs | Ejecución del proceso ETL en infraestructura administrada por Google Cloud. |
| Cloud Logging | Consulta de registros y seguimiento de las ejecuciones. |
| IAM | Administración de permisos entre los servicios de Google Cloud. |

## Funcionamiento del proceso ETL

### 1. Extract – Extracción

El programa se conecta a Google Cloud Storage utilizando la biblioteca `google-cloud-storage`.

Busca archivos CSV dentro del directorio `incoming/` y descarga su contenido para procesarlo.

Posteriormente, Pandas transforma el contenido en un DataFrame para facilitar su manipulación.

### 2. Transform – Transformación

Se aplican reglas de validación para identificar registros incorrectos.

Las validaciones implementadas son:

- Identificador de venta obligatorio.
- Identificadores de venta únicos.
- Fechas válidas.
- Producto obligatorio.
- Cantidad obligatoria y mayor que cero.
- Precio obligatorio y mayor que cero.

Los identificadores duplicados provocan el rechazo de todas las filas que contienen ese identificador.

También se normalizan las fechas para aceptar distintos formatos y detectar fechas inválidas.

### 3. Load – Carga

Una vez finalizada la validación, los registros se separan en dos grupos:

- Registros válidos.
- Registros rechazados.

Ambos resultados se convierten nuevamente a CSV y se cargan en Google Cloud Storage.

La estructura de almacenamiento es:

```text
bucket/
├── incoming/
│   ├── ventas_correctas.csv
│   └── ventas_con_errores.csv
│
├── processed/
│   ├── ventas_correctas_validas.csv
│   └── ventas_con_errores_validas.csv
│
└── rejected/
    ├── ventas_correctas_rechazadas.csv
    └── ventas_con_errores_rechazadas.csv
```

## Estructura del código

```text
sales-data-pipeline/
│
├── src/
│   └── main.py
│
├── requirements.txt
├── Dockerfile
└── README.md
```

### Funciones principales

| Función | Responsabilidad |
|---|---|
| `conectar_gcp()` | Establece la conexión con Google Cloud Storage. |
| `descargar_ventas()` | Descarga un archivo CSV desde el bucket. |
| `analizar_ventas()` | Examina los datos y permite identificar problemas de calidad. |
| `limpiar_ventas()` | Aplica las reglas de validación y separa registros válidos y rechazados. |
| `subir_csv()` | Convierte un DataFrame a CSV y lo carga en Cloud Storage. |
| `procesar_archivo()` | Coordina el procesamiento individual de un archivo. |
| `main()` | Busca los archivos disponibles y ejecuta el proceso completo. |

## Contenerización con Docker

Se utiliza Docker para empaquetar la aplicación junto con sus dependencias.

Esto permite ejecutar el mismo entorno tanto localmente como en Google Cloud, evitando depender de las configuraciones particulares de cada máquina.

La imagen se construye a partir del archivo `Dockerfile`.

Posteriormente, se publica en Artifact Registry para que Cloud Run Jobs pueda utilizarla.

## Despliegue en Google Cloud

El proyecto utiliza los siguientes servicios:

1. **Cloud Storage:** almacena los archivos de entrada y salida.
2. **Artifact Registry:** almacena la imagen Docker.
3. **Cloud Run Jobs:** ejecuta el contenedor y el proceso ETL.
4. **IAM:** permite que la cuenta de servicio de Cloud Run acceda al bucket.
5. **Cloud Logging:** permite revisar los registros generados durante la ejecución.

La ejecución del proceso se realiza desde Cloud Run Jobs y no requiere mantener un servidor encendido permanentemente.

## Resultado de las pruebas

Se utilizaron dos archivos CSV para comprobar el funcionamiento del proceso.

| Archivo | Registros recibidos | Válidos | Rechazados |
|---|---:|---:|---:|
| ventas_correctas.csv | 5 | 5 | 0 |
| ventas_con_errores.csv | 7 | 2 | 5 |
| **Total** | **12** | **7** | **5** |

Los resultados permitieron comprobar que el proceso identifica correctamente registros con fechas inválidas, campos vacíos, identificadores duplicados y cantidades o precios no válidos.

## Próximas mejoras

El proyecto se encuentra en desarrollo. Las siguientes etapas contemplan:

- **BigQuery:** almacenar los registros válidos en un Data Warehouse.
- **Dataform:** desarrollar transformaciones SQL sobre los datos almacenados.
- **Looker Studio:** construir dashboards para visualizar indicadores de ventas.
- **Eventarc:** automatizar la ejecución del procesamiento cuando se reciban nuevos archivos.
- **Cloud Scheduler:** incorporar ejecuciones programadas.
- **Cloud Logging y Monitoring:** implementar monitoreo y alertas.
- **Mejoras de calidad de datos:** controlar archivos ya procesados, gestionar errores y prevenir duplicados.

## Objetivo de aprendizaje

Este proyecto tiene como objetivo aplicar conceptos de ingeniería de datos y aprender a utilizar servicios de Google Cloud Platform mediante la construcción de un pipeline ETL práctico.

La implementación se desarrolla progresivamente, incorporando nuevos servicios y funcionalidades a medida que avanza el proyecto.