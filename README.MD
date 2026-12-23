# Sales Data Pipeline – Google Cloud Platform

## Descripción

Proyecto de ingeniería de datos que implementa un pipeline ETL (Extract, Transform, Load) utilizando Python, Docker y servicios de Google Cloud Platform.

El objetivo es procesar archivos CSV almacenados en Google Cloud Storage, validar y limpiar sus datos, separar los registros válidos de los rechazados y almacenar los resultados en la nube.

Los registros válidos se cargan en BigQuery, donde se utiliza una estrategia de carga intermedia y `MERGE` para insertar nuevos registros y actualizar los existentes.

La aplicación se ejecuta mediante contenedores Docker desplegados como Cloud Run Jobs.

El proyecto simula un escenario empresarial en el que se reciben archivos de ventas que necesitan ser procesados y almacenados antes de utilizarlos para análisis de datos.

## Arquitectura actual

```text
                 Google Cloud Storage
                          |
                          v
                    Archivos CSV
                    incoming/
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
                    +-----+-----+
                    |           |
                    v           v
                 Válidos    Rechazados
                    |           |
                    v           v
                 BigQuery   Cloud Storage
                    |        rejected/
                    v
              Tabla temporal
                    |
                    v
                   MERGE
                    |
                    v
              Tabla definitiva
                  ventas

             Cloud Storage:
                processed/

              Cloud Logging:
             Registro de ejecución
```

## Tecnologías utilizadas

| Tecnología | Uso en el proyecto |
|---|---|
| Python 3.12 | Lenguaje principal del procesamiento ETL. |
| Pandas | Lectura, manipulación, validación y limpieza de datos. |
| PyArrow | Compatibilidad para cargar DataFrames de Pandas en BigQuery. |
| google-cloud-storage | Biblioteca de Python para interactuar con Cloud Storage. |
| google-cloud-bigquery | Biblioteca de Python para interactuar con BigQuery. |
| Docker | Empaquetamiento de la aplicación y sus dependencias. |
| SQL | Consultas y operaciones de transformación y sincronización de datos. |
| Git y GitHub | Control de versiones y almacenamiento del código fuente. |

## Servicios de Google Cloud utilizados

En este proyecto se utilizaron los siguientes servicios de Google Cloud Platform (GCP):

| Servicio | ¿Qué es? | ¿Cómo se utilizó en el proyecto? |
|---|---|---|
| **Google Cloud Storage (GCS)** | Servicio de almacenamiento de objetos en la nube. Permite guardar archivos como CSV, imágenes y otros datos. | Almacenar los CSV originales, los archivos procesados y los registros rechazados. |
| **BigQuery** | Data Warehouse administrado y plataforma de análisis de datos que permite ejecutar consultas SQL sobre grandes volúmenes de información. | Almacenar las ventas válidas en tablas estructuradas y ejecutar operaciones `MERGE` para insertar y actualizar registros. |
| **Cloud Run Jobs** | Servicio que permite ejecutar contenedores como tareas que comienzan, realizan un trabajo y finalizan. | Ejecutar el proceso ETL empaquetado en Docker, sin necesidad de mantener un servidor encendido permanentemente. |
| **Artifact Registry** | Servicio para almacenar y administrar artefactos, como imágenes de contenedores Docker. | Guardar la imagen Docker del pipeline para que Cloud Run Jobs pueda utilizarla durante sus ejecuciones. |
| **Cloud Logging** | Servicio centralizado para recopilar, almacenar y consultar registros generados por aplicaciones y servicios de Google Cloud. | Revisar los mensajes del proceso ETL, verificar ejecuciones y diagnosticar posibles errores. |
| **Identity and Access Management (IAM)** | Sistema de administración de identidades, roles y permisos de Google Cloud. | Asignar permisos a la cuenta de servicio de Cloud Run para acceder a Cloud Storage y BigQuery. |
| **Google Cloud SDK** | Conjunto de herramientas de línea de comandos para interactuar y administrar recursos de Google Cloud. | Configurar el entorno, autenticar la cuenta y administrar recursos mediante comandos como `gcloud`. |

### Responsabilidad de cada servicio

- **Cloud Storage:** recibe y almacena los archivos.
- **Cloud Run Jobs:** ejecuta el procesamiento.
- **Artifact Registry:** almacena la imagen Docker que necesita Cloud Run.
- **BigQuery:** almacena los datos estructurados para su análisis.
- **Cloud Logging:** permite observar qué ocurrió durante las ejecuciones.
- **IAM:** controla qué servicios y cuentas pueden acceder a los recursos.
- **Google Cloud SDK:** permite administrar la infraestructura desde la terminal.

## Funcionamiento del proceso ETL

### 1. Extract – Extracción

El programa se conecta a Google Cloud Storage utilizando la biblioteca `google-cloud-storage`.

Busca archivos CSV dentro del directorio `incoming/` y descarga su contenido para procesarlo.

Posteriormente, Pandas transforma el contenido en un DataFrame, facilitando su manipulación y análisis.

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

Una vez finalizadas las validaciones, los registros se separan en dos grupos:

- Registros válidos.
- Registros rechazados.

### 3. Load – Carga

Los resultados se distribuyen entre Google Cloud Storage y BigQuery.

**Google Cloud Storage**

Los registros válidos y rechazados se convierten nuevamente a CSV y se almacenan en sus respectivas carpetas:

- `processed/`: registros válidos.
- `rejected/`: registros rechazados.

**BigQuery**

Los registros válidos se cargan en una tabla intermedia llamada `ventas_temporal`.

Posteriormente, se ejecuta una consulta SQL `MERGE` para sincronizar los registros con la tabla definitiva `ventas`.

La operación compara los registros utilizando `id_venta`:

- Si el identificador ya existe, actualiza sus datos.
- Si el identificador no existe, inserta un nuevo registro.

Esta estrategia permite implementar una operación de tipo UPSERT (INSERT + UPDATE).

La tabla intermedia utiliza `WRITE_TRUNCATE`, reemplazando su contenido en cada carga.

## Estructura de almacenamiento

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

## Configuración de BigQuery

Se creó un dataset llamado `sales_dataset`, que contiene las siguientes tablas:

| Tabla | Responsabilidad |
|---|---|
| `ventas_temporal` | Recibe los datos válidos antes de sincronizarlos. |
| `ventas` | Almacena los registros definitivos de ventas. |

### Esquema de la tabla ventas

| Campo | Tipo de dato |
|---|---|
| id_venta | INT64 |
| fecha | DATE |
| producto | STRING |
| cantidad | INT64 |
| precio | NUMERIC |

### Estrategia de carga

Se utiliza una tabla intermedia para recibir los datos antes de ejecutar el `MERGE`.

El proceso permite:

1. Cargar los registros en `ventas_temporal`.
2. Comparar los registros con la tabla definitiva utilizando `id_venta`.
3. Actualizar los registros existentes.
4. Insertar los registros nuevos.

Esto permite evitar nuevas inserciones para identificadores que ya existen en la tabla destino.

La implementación actual no mantiene un historial de modificaciones: cuando un registro existente se actualiza, sus valores anteriores son reemplazados.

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
| `conectar_bigquery()` | Establece la conexión con BigQuery. |
| `descargar_ventas()` | Descarga un archivo CSV desde el bucket. |
| `analizar_ventas()` | Examina los datos e identifica problemas de calidad. |
| `limpiar_ventas()` | Aplica las reglas de validación y separa registros válidos y rechazados. |
| `subir_csv()` | Convierte un DataFrame a CSV y lo carga en Cloud Storage. |
| `cargar_bigquery()` | Carga los registros válidos en la tabla intermedia y ejecuta el MERGE. |
| `procesar_archivo()` | Coordina el procesamiento individual de un archivo. |
| `main()` | Busca los archivos disponibles y ejecuta el proceso completo. |

## Contenerización con Docker

Se utiliza Docker para empaquetar la aplicación junto con sus dependencias.

Esto permite ejecutar el mismo entorno tanto localmente como en Google Cloud, evitando depender de las configuraciones particulares de cada máquina.

La imagen se construye a partir del archivo `Dockerfile`.

Posteriormente, se publica en Artifact Registry para que Cloud Run Jobs pueda utilizarla.

## Despliegue en Google Cloud

El proyecto utiliza los siguientes recursos:

| Recurso | Configuración |
|---|---|
| Proyecto GCP | `sales-data-pipeline-518420` |
| Región | `us-central1` |
| Bucket | `sales-pipeline-raw-em-2026` |
| Repositorio Artifact Registry | `sales-pipeline-repo` |
| Imagen Docker | `sales-data-pipeline` |
| Cloud Run Job | `sales-data-pipeline` |
| Dataset BigQuery | `sales_dataset` |
| Tabla BigQuery | `ventas` |

La cuenta de servicio utilizada por Cloud Run cuenta con permisos para acceder al bucket de Cloud Storage y al dataset de BigQuery.

La ejecución del proceso se realiza mediante Cloud Run Jobs, sin necesidad de mantener un servidor encendido permanentemente.

**Nota:** la integración con BigQuery está validada localmente. La actualización de la imagen Docker y la comprobación de esta misma versión en Cloud Run forman parte de los pasos finales de despliegue.

## Resultado de las pruebas

Se utilizaron dos archivos CSV para comprobar el funcionamiento del proceso.

| Archivo | Registros recibidos | Válidos | Rechazados |
|---|---:|---:|---:|
| ventas_correctas.csv | 5 | 5 | 0 |
| ventas_con_errores.csv | 7 | 2 | 5 |
| **Total** | **12** | **7** | **5** |

Las pruebas permitieron comprobar que el proceso identifica correctamente:

- Fechas inválidas.
- Campos obligatorios vacíos.
- Identificadores duplicados.
- Cantidades negativas o iguales a cero.
- Precios negativos o iguales a cero.

### Resultado en BigQuery

La carga de datos fue probada localmente y se verificó el contenido de la tabla definitiva mediante una consulta SQL.

Resultado obtenido:

- 7 registros cargados correctamente.
- 5 registros provenientes de `ventas_correctas.csv`.
- 2 registros provenientes de `ventas_con_errores.csv`.
- Ningún registro rechazado fue cargado en la tabla definitiva.

Consulta utilizada:

```sql
SELECT *
FROM `sales-data-pipeline-518420.sales_dataset.ventas`
ORDER BY id_venta;
```

## Posibles mejoras futuras

El proyecto cumple con el objetivo de implementar un pipeline ETL funcional. Algunas mejoras que podrían incorporarse posteriormente son:

- **Dataform:** desarrollar transformaciones SQL y organizar modelos de datos en BigQuery.
- **Looker Studio:** construir dashboards para visualizar indicadores de ventas.
- **Cloud Scheduler:** automatizar ejecuciones programadas del pipeline.
- **Eventarc:** iniciar procesos automáticamente ante eventos de Cloud Storage.
- **Cloud Monitoring:** implementar métricas, alertas y monitoreo.
- **Calidad de datos:** mejorar la trazabilidad, el control de archivos procesados y la resolución de conflictos entre registros.

Estas mejoras no forman parte de la implementación actual.

## Objetivo de aprendizaje

Este proyecto fue desarrollado para adquirir experiencia práctica en ingeniería de datos y servicios de Google Cloud Platform.

Permite comprender cómo integrar almacenamiento en la nube, procesamiento con Python, contenedores, ejecución de trabajos administrados, control de permisos y almacenamiento analítico mediante BigQuery en una arquitectura ETL.