# Integracion financiera y diversificacion del riesgo

## Mercados bursatiles de la Alianza del Pacifico, 2012-2025

Universidad Nacional del Centro del Peru

Facultad de Economia

| Informacion | Detalle |
|---|---|
| Estudiante | Huaroc Cardenas Jordan Jose |
| Matricula | 2024200503I |
| Docente | Ciro Ivan Machacuay Meza |
| Curso | Finanzas I |
| Unidad | II |
| Tema | S12 - Diversificacion y gestion del riesgo |

## 1. Descripcion

Esta investigacion analiza la relacion dinamica entre
el mercado bursatil peruano y los mercados de Chile,
Colombia y Mexico durante el periodo 2012-2025.

Se estudia la evolucion de las correlaciones financieras
y el beneficio potencial de la diversificacion regional.

## 2. Objetivos

### Objetivo general

Estimar las correlaciones dinamicas entre el mercado peruano
y los mercados de la Alianza del Pacifico para evaluar
su grado de integracion financiera.

### Objetivos especificos

- Construir una base historica de los cuatro mercados.
- Estimar correlaciones moviles de Pearson.
- Comparar la volatilidad de los mercados.
- Evaluar el beneficio potencial de diversificacion.
- Analizar la sensibilidad de los resultados.

## 3. Fuentes de informacion

| Pais | Indice | Fuente principal utilizada | Observaciones |
|---|---|---|---:|
| Peru | IGBVL / S&P BVL / MSCI NUAM | SMV | 3503 |
| Chile | IPSA | Findic | 3480 |
| Colombia | COLCAP / MSCI COLCAP | Banco de la Republica | 3413 |
| Mexico | IPC | Yahoo Finance | 3512 |
| Total | | | 13908 |

Fuentes complementarias: Datosmacro y Semana.

Se utilizaron consultas mediante API, extraccion de tablas
HTML y descarga programatica de archivos Excel y ZIP.

## 4. Metodologia

Investigacion cuantitativa, longitudinal, no experimental
y descriptiva-correlacional.

- Rendimientos logaritmicos.
- Correlacion de Pearson y Spearman.
- Correlaciones moviles de 30, 60, 90 y 252 observaciones.
- Ventana principal de 60 observaciones sincronizadas.
- Volatilidad anualizada referencial.
- Carteras hipoteticas equiponderadas.
- Analisis de sensibilidad mediante tres muestras.

Los rendimientos comparados corresponden a intervalos
con las mismas fechas inicial y final.

No se interpolaron cotizaciones faltantes.

## 5. Principales resultados

| Indicador | Resultado |
|---|---:|
| Observaciones historicas | 13908 |
| Variables | 50 |
| Duplicados | 0 |
| Cotizaciones recuperadas | 17 |
| Cotizaciones corregidas | 7 |
| Rendimientos individuales robustos | 13466 |
| Resultados dinamicos | 70896 |
| Graficos cientificos | 4 |

### Correlaciones por pares

| Mercado | General | Conservadora | Robusta |
|---|---:|---:|---:|
| Chile | 0.360914 | 0.356131 | 0.354761 |
| Colombia | 0.378626 | 0.356399 | 0.357627 |
| Mexico | 0.383087 | 0.378978 | 0.380335 |

Durante 2020 se observaron mayores correlaciones
entre los cuatro mercados.

### Beneficio de diversificacion

La cartera equiponderada regional presento el menor riesgo
entre las cinco carteras evaluadas.

Reduccion de riesgo frente a una cartera exclusivamente peruana:

| Muestra | Intervalos sincronizados | Reduccion |
|---|---:|---:|
| General | 2832 | 28.038716% |
| Conservadora | 2597 | 27.284300% |
| Robusta | 2565 | 27.314945% |

Los resultados corresponden a carteras hipoteticas
con rendimientos en moneda local.

## 6. Estructura del proyecto

    codigo/
        01_extraccion_api.py
        02_scraping_web.py
        03_limpieza_datos.py
        04_analisis.py
    datos_crudos/
    pruebas_fuentes/
    datos_procesados/
    salidas/
    diccionario_variables.xlsx
    requirements.txt
    .env.example
    .gitignore
    log_ejecucion.txt
    incidencias_fuente.md
    README.md

Los directorios de datos pueden mantenerse fuera del
repositorio mientras se verifican sus permisos de uso.

## 7. Reproducibilidad

Entorno validado: Python 3.13.18.

Instalar las dependencias registradas:

    pip install -r requirements.txt

Desde la raiz del proyecto, con los originales disponibles:

    python codigo/01_extraccion_api.py --raiz .
    python codigo/02_scraping_web.py --raiz .
    python codigo/03_limpieza_datos.py --raiz .
    python codigo/04_analisis.py --raiz .

La ejecucion sin --descargar utiliza los originales
previamente almacenados.

El argumento --descargar de los scripts 01 y 02
solo debe utilizarse cuando exista autorizacion de acceso.

El archivo .env.example es informativo.
La configuracion de rutas se realiza mediante --raiz.

### Archivos originales requeridos

- datos_crudos/peru/: 3653 JSON de la SMV.
- pruebas_fuentes/mexico/mexico_yfinance_2012_2025.csv
- pruebas_fuentes/colombia/inddiarios_original.xls
- pruebas_fuentes/chile/IPSA_findic_original.zip
- pruebas_fuentes/colombia/datosmacro_2013_01_original.html
- pruebas_fuentes/colombia/datosmacro_2012/: 12 HTML.
- pruebas_fuentes/colombia/COLCAP_2012-02-29_semana.html
- pruebas_fuentes/colombia/correccion_2022/COLCAP_2022-12_original.html
- pruebas_fuentes/peru/datosmacro/: 15 HTML mensuales.
- pruebas_fuentes/peru/recuperacion_octubre_2025/: 2 JSON.

## 8. Integridad de la base procesada

Archivo: datos_procesados_2024200503I.csv

Dimensiones: 13908 filas y 50 columnas.

SHA-256:

`a7c2aeedf4b64325423880492ebcbc2967383dc7c59f7bf6c7303c6913bd4527`

La reproduccion ejecutada el 30/11/2026 obtuvo
exactamente la misma huella digital que el notebook.

## 9. Limitaciones

Los indices presentan diferencias metodologicas y monetarias.

Las correlaciones no demuestran causalidad ni equivalen
por si solas a una medida completa de integracion financiera.

Las carteras analizadas no representan la rentabilidad
efectiva en soles de un inversionista peruano.

Las discrepancias restantes se documentaron y se evaluaron
mediante analisis de sensibilidad.

Los calendarios no se certificaron completamente.

## 10. Uso de datos

Proyecto academico.

Los derechos sobre los datos originales corresponden
a sus respectivos proveedores.

La redistribucion de datos queda condicionada a los
permisos aplicables.

Consultar incidencias_fuente.md para conocer los
problemas de acceso, correcciones y asuntos pendientes.

## 11. Version del repositorio

Paquete de trabajo privado. No incluye datos originales ni la base procesada, pendientes de autorizacion de redistribucion.

Las evidencias y el registro completo se conservan en el paquete academico.

La reproduccion requiere los insumos originales descritos anteriormente.
