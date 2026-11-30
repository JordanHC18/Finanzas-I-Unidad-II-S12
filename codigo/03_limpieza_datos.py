# Huaroc Cardenas Jordan Jose
# Matrícula: 2024200503I
# Tema S12: Correlación dinámica entre el mercado peruano y los mercados de la Alianza del Pacífico
# Fecha de extracción: según log original por consulta; contraste 2026-11-30; nueva ejecución registrada en hora de Lima.
"""Reproduce el procesamiento original a partir de archivos archivados. No descarga datos."""

from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import argparse
import contextlib
import sys
import traceback

RAIZ = Path(__file__).resolve().parent.parent

def display(obj):
    # Sustituye display de Colab en Python convencional.
    print(obj.to_string() if hasattr(obj, 'to_string') else obj)

class SalidaDoble:
    def __init__(self, consola, archivo):
        self.consola, self.archivo = consola, archivo
    def write(self, texto):
        self.consola.write(texto)
        self.archivo.write(texto)
        return len(texto)
    def flush(self):
        self.consola.flush()
        self.archivo.flush()

def ejecutar(etapas):
    carpeta = RAIZ / 'evidencias'
    carpeta.mkdir(parents=True, exist_ok=True)
    with (carpeta / 'log_reproduccion.txt').open('a', encoding='utf-8') as registro:
        with contextlib.redirect_stdout(SalidaDoble(sys.stdout, registro)):
            for etapa in etapas:
                print(f"\n[{datetime.now(ZoneInfo('America/Lima')).isoformat()}] INICIO {etapa.__name__}")
                try:
                    etapa()
                except Exception:
                    print(traceback.format_exc())
                    raise
                finally:
                    print(f"[{datetime.now(ZoneInfo('America/Lima')).isoformat()}] FIN {etapa.__name__}")

def argumentos(red=False):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raiz', type=Path, default=RAIZ, help='Raíz de datos del proyecto')
    if red:
        parser.add_argument('--descargar', action='store_true', help='Autoriza consultas nuevas; nunca sobrescribe originales')
    return parser.parse_args()


def comprobar_originales():
    import hashlib
    esperados = {
        'colombia/inddiarios_original.xls':'d16129bfee7401bee116ecb8831b12dddda621f2ae195c07bd96ec67d102405e',
        'chile/IPSA_findic_original.zip':'2eea23031e14401a3498c01159d8ace22b455e1b923edea1a3ed30f97ebca6fb',
        'mexico/mexico_yfinance_2012_2025.csv':'54a0650930178dba2ee758bcd59065f807a69a5c06e4b67576382be04a434065',
        'colombia/datosmacro_2013_01_original.html':'e30b97307421a1c4c1147e538244e322fb89d42244b0c274abaf29135e85c70a'
    }
    for ruta, esperado in esperados.items():
        archivo = RAIZ / 'pruebas_fuentes' / ruta
        obtenido=hashlib.sha256(archivo.read_bytes()).hexdigest()
        if obtenido!=esperado: raise RuntimeError(f'Original distinto al archivado: {ruta}; no reproducir como la misma versión.')
        print('SHA-256 verificado:', ruta, obtenido)
    archivos=list((RAIZ/'datos_crudos/peru').glob('*.json'))
    if len(archivos)!=3653: raise RuntimeError('Se requieren los 3653 JSON de la extracción original.')


# Notebook adjunto: celda 45 (numeración desde cero).
def validar_peru():
    import pandas as pd
    import json
    import hashlib

    from pathlib import Path
    from tqdm.auto import tqdm

    # ============================================================
    # 1. RUTAS DEL PROYECTO
    # ============================================================

    PROYECTO = RAIZ

    CARPETA = PROYECTO / "datos_crudos/peru"
    EVIDENCIAS = PROYECTO / "evidencias"
    PRUEBAS = PROYECTO / "pruebas_fuentes/peru"

    EVIDENCIAS.mkdir(parents=True, exist_ok=True)
    PRUEBAS.mkdir(parents=True, exist_ok=True)

    FECHA_INICIO = "2012-01-01"
    FECHA_CORTE = "2025-12-31"

    CODIGOS = {
        "IGBVL",
        "SPBLPGPT",
        "MXNUAMPEGEN"
    }

    # ============================================================
    # 2. LEER LOS JSON ORIGINALES
    # ============================================================

    archivos = sorted(CARPETA.glob("*.json"))

    registros = []
    inventario = []
    errores = []

    for archivo in tqdm(archivos, desc="Validando Perú"):

        try:

            contenido = archivo.read_bytes()
            datos = json.loads(contenido)

            codigo = str(datos.get("ResponseCode"))
            mensaje = str(datos.get("Message")).strip()
            resultado = datos.get("Resultado")

            if codigo == "0" and isinstance(resultado, list):
                filas = resultado

            elif (
                codigo == "108"
                or (
                    codigo == "-2146233088"
                    and mensaje == "108"
                )
            ) and resultado in (None, []):
                filas = []

            else:
                raise ValueError(
                    f"Respuesta inesperada: {codigo} | {mensaje}"
                )

            seleccionados = [
                fila for fila in filas
                if fila.get("Tipo") in CODIGOS
            ]

            for fila in seleccionados:

                registro = fila.copy()

                registro["fecha_consultada"] = archivo.stem
                registro["archivo_origen"] = archivo.name

                registros.append(registro)

            inventario.append({
                "archivo": archivo.name,
                "fecha": archivo.stem,
                "bytes": len(contenido),
                "sha256": hashlib.sha256(contenido).hexdigest(),
                "codigo_respuesta": codigo,
                "mensaje": mensaje,
                "registros": len(seleccionados)
            })

        except Exception as error:

            errores.append({
                "archivo": archivo.name,
                "error": str(error)
            })

    # ============================================================
    # 3. CONSTRUIR BASE PRELIMINAR
    # ============================================================

    peru_preliminar = pd.DataFrame(registros)

    if peru_preliminar.empty:
        raise ValueError("No se encontraron registros bursátiles.")

    peru_preliminar["fecha_consultada"] = pd.to_datetime(
        peru_preliminar["fecha_consultada"]
    )

    peru_preliminar["fecha_reportada"] = pd.to_datetime(
        peru_preliminar["Fecha"].astype(str).str.split().str[0],
        format="%d/%m/%Y",
        errors="coerce"
    )

    variables = [
        "anterior",
        "ultimo",
        "variacion",
        "apertura",
        "maxima",
        "minima"
    ]

    for columna in variables:

        peru_preliminar[columna] = pd.to_numeric(
            peru_preliminar[columna],
            errors="coerce"
        )

    peru_preliminar["anio"] = (
        peru_preliminar["fecha_consultada"].dt.year
    )

    peru_preliminar = peru_preliminar.sort_values(
        "fecha_consultada"
    ).reset_index(drop=True)

    # ============================================================
    # 4. VALIDAR COBERTURA
    # ============================================================

    esperadas = set(
        pd.bdate_range(
            FECHA_INICIO,
            FECHA_CORTE
        ).strftime("%Y-%m-%d")
    )

    guardadas = {archivo.stem for archivo in archivos}

    faltantes = esperadas - guardadas
    fuera_periodo = guardadas - esperadas

    df_inventario = pd.DataFrame(inventario)

    # ============================================================
    # 5. RESUMEN DE VALIDACIÓN
    # ============================================================

    print("=" * 65)
    print("VALIDACIÓN DE DATOS CRUDOS - PERÚ")
    print("=" * 65)

    print("Archivos JSON:", len(archivos))
    print("Archivos con errores:", len(errores))
    print("Registros bursátiles:", len(peru_preliminar))
    print("Fechas faltantes:", len(faltantes))
    print("Archivos fuera del periodo:", len(fuera_periodo))

    print(
        "Fechas sin índice general:",
        (df_inventario["registros"] == 0).sum()
    )

    print(
        "Fechas duplicadas:",
        peru_preliminar.duplicated(
            subset=["fecha_consultada"]
        ).sum()
    )

    print(
        "Fechas reportadas inconsistentes:",
        (
            peru_preliminar["fecha_reportada"]
            != peru_preliminar["fecha_consultada"]
        ).sum()
    )

    print(
        "Cierres no positivos:",
        (peru_preliminar["ultimo"] <= 0).sum()
    )

    print("\nVALORES NULOS POR VARIABLE:")

    display(
        peru_preliminar[variables]
        .isna()
        .sum()
        .to_frame("Nulos")
    )

    print("\nOBSERVACIONES POR AÑO:")

    display(
        peru_preliminar.groupby("anio")
        .size()
        .to_frame("Observaciones")
    )

    print("\nCONTINUIDAD DE LOS ÍNDICES:")

    display(
        peru_preliminar.groupby("Tipo")
        .agg(
            observaciones=("ultimo", "size"),
            fecha_inicial=("fecha_consultada", "min"),
            fecha_final=("fecha_consultada", "max")
        )
    )

    # ============================================================
    # 6. GUARDAR ARCHIVOS DE CONTROL
    # ============================================================

    peru_preliminar.to_csv(
        PRUEBAS / "peru_preliminar_2012_2025.csv",
        index=False,
        encoding="utf-8-sig"
    )

    df_inventario.to_csv(
        EVIDENCIAS / "inventario_json_peru.csv",
        index=False,
        encoding="utf-8-sig"
    )

    pd.DataFrame(
        errores,
        columns=["archivo", "error"]
    ).to_csv(
        EVIDENCIAS / "errores_validacion_peru.csv",
        index=False,
        encoding="utf-8-sig"
    )

    df_inventario[
        df_inventario["registros"] == 0
    ].to_csv(
        EVIDENCIAS / "fechas_sin_datos_peru.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nERRORES DETECTADOS:", errores)

    print("\nArchivos de validación guardados en Drive.")
    print("No se modificaron los archivos originales.")


# Notebook adjunto: celda 49 (numeración desde cero).
def continuidad_peru():
    import pandas as pd
    import numpy as np
    from pathlib import Path

    # ============================================================
    # 1. RUTAS
    # ============================================================

    PROYECTO = RAIZ

    EVIDENCIAS = PROYECTO / "evidencias"

    EVIDENCIAS.mkdir(parents=True, exist_ok=True)

    ruta = (
        PROYECTO /
        "pruebas_fuentes/peru/peru_preliminar_2012_2025.csv"
    )

    # ============================================================
    # 2. RECUPERAR BASE PRELIMINAR
    # ============================================================

    df = pd.read_csv(
        ruta,
        parse_dates=["fecha_consultada"]
    )

    df = df.sort_values(
        "fecha_consultada"
    ).reset_index(drop=True)

    # ============================================================
    # 3. CONTROL DE CIERRES Y VARIACIONES
    # ============================================================

    df["cierre_previo_observado"] = df["ultimo"].shift(1)

    df["diferencia_cierre_previo"] = (
        df["anterior"] - df["cierre_previo_observado"]
    )

    df["variacion_calculada"] = np.where(
        df["anterior"] > 0,
        (df["ultimo"] / df["anterior"] - 1) * 100,
        np.nan
    )

    df["diferencia_variacion"] = (
        df["variacion_calculada"] - df["variacion"]
    )

    df["cambio_indice"] = (
        df["Tipo"] != df["Tipo"].shift(1)
    )

    df.loc[0, "cambio_indice"] = False

    # ============================================================
    # 4. IDENTIFICAR INCONSISTENCIAS
    # ============================================================

    diferencias_cierre = df[
        df["diferencia_cierre_previo"].abs() > 0.02
    ]

    diferencias_variacion = df[
        df["diferencia_variacion"].abs() > 0.02
    ]

    inconsistencias_precios = df[
        (df["maxima"] < df["minima"]) |
        (df["ultimo"] > df["maxima"] + 0.02) |
        (df["ultimo"] < df["minima"] - 0.02) |
        (df["anterior"] <= 0)
    ]

    # ============================================================
    # 5. RESULTADOS
    # ============================================================

    print("=" * 60)
    print("CONTROL DE CONTINUIDAD BURSÁTIL - PERÚ")
    print("=" * 60)

    print("Observaciones:", len(df))

    print(
        "Cambios de índice:",
        df["cambio_indice"].sum()
    )

    print(
        "Diferencias en cierres anteriores:",
        len(diferencias_cierre)
    )

    print(
        "Diferencias en variación porcentual:",
        len(diferencias_variacion)
    )

    print(
        "Inconsistencias en precios:",
        len(inconsistencias_precios)
    )

    columnas = [
        "fecha_consultada",
        "Tipo",
        "anterior",
        "cierre_previo_observado",
        "ultimo",
        "variacion",
        "variacion_calculada",
        "diferencia_variacion"
    ]

    print("\nCAMBIOS DE ÍNDICE:")

    display(
        df.loc[df["cambio_indice"], columnas]
    )

    print("\nMAYORES DIFERENCIAS DE VARIACIÓN:")

    display(
        df.loc[
            df["diferencia_variacion"]
            .abs()
            .nlargest(10)
            .index,
            columnas
        ]
    )

    # ============================================================
    # 6. GUARDAR EVIDENCIAS PERMANENTES
    # ============================================================

    resultados = {
        "control_continuidad_peru.csv": df,
        "diferencias_cierres_peru.csv": diferencias_cierre,
        "diferencias_variacion_peru.csv": diferencias_variacion,
        "inconsistencias_precios_peru.csv": inconsistencias_precios
    }

    for nombre, tabla in resultados.items():

        tabla.to_csv(
            EVIDENCIAS / nombre,
            index=False,
            encoding="utf-8-sig"
        )

        print("Guardado:", nombre)

    print("\nCONTROL FINALIZADO")
    print("Datos originales sin modificaciones.")


# Notebook adjunto: celda 50 (numeración desde cero).
def validar_variaciones_peru():
    import pandas as pd
    import numpy as np
    from pathlib import Path

    # 1. Rutas del proyecto

    PROYECTO = RAIZ

    EVIDENCIAS = PROYECTO / "evidencias"

    ruta = EVIDENCIAS / "control_continuidad_peru.csv"

    df = pd.read_csv(
        ruta,
        parse_dates=["fecha_consultada"]
    )

    df = df.sort_values(
        "fecha_consultada"
    ).reset_index(drop=True)

    # 2. Calcular rendimientos

    df["cierre_previo"] = df["ultimo"].shift(1)

    df["variacion_cierre_pct"] = (
        df["ultimo"] / df["cierre_previo"] - 1
    ) * 100

    df["rendimiento_log"] = np.log(
        df["ultimo"] / df["cierre_previo"]
    )

    # 3. Identificar cambios de indice

    df["cambio_indice"] = (
        df["Tipo"] != df["Tipo"].shift(1)
    )

    df.loc[0, "cambio_indice"] = False

    df.loc[
        df["cambio_indice"],
        ["variacion_cierre_pct", "rendimiento_log"]
    ] = np.nan

    # 4. Comparar variaciones

    df["diferencia_pct"] = (
        df["variacion_cierre_pct"] - df["variacion"]
    )

    TOLERANCIA = 0.02

    df["comparable"] = df["diferencia_pct"].notna()

    df["coincide"] = (
        df["comparable"] &
        (df["diferencia_pct"].abs() <= TOLERANCIA)
    )

    df["diferencia_detectada"] = (
        df["comparable"] &
        (df["diferencia_pct"].abs() > TOLERANCIA)
    )

    df["dias_entre_cierres"] = (
        df["fecha_consultada"].diff().dt.days
    )

    # 5. Resultados generales

    comparables = int(df["comparable"].sum())
    coincidentes = int(df["coincide"].sum())
    diferencias = int(df["diferencia_detectada"].sum())

    print("=" * 65)
    print("VALIDACION DE RENDIMIENTOS - PERU")
    print("=" * 65)

    print("Observaciones originales:", len(df))
    print("Comparaciones validas:", comparables)
    print("Variaciones coincidentes:", coincidentes)
    print("Variaciones diferentes:", diferencias)

    if comparables > 0:
        print(
            "Porcentaje de coincidencia:",
            round(coincidentes / comparables * 100, 2),
            "%"
        )

    print(
        "Rendimientos pendientes:",
        df["rendimiento_log"].isna().sum()
    )

    # 6. Resultados por anio

    df["anio"] = df["fecha_consultada"].dt.year

    resumen = df.groupby("anio").agg(
        observaciones=("ultimo", "size"),
        comparables=("comparable", "sum"),
        coincidencias=("coincide", "sum"),
        diferencias=("diferencia_detectada", "sum")
    )

    resumen["coincidencia_pct"] = (
        resumen["coincidencias"] /
        resumen["comparables"].replace(0, np.nan) * 100
    ).round(2)

    print("\nVALIDACION POR ANIO:")

    display(resumen)

    # 7. Mayores diferencias

    columnas = [
        "fecha_consultada",
        "Tipo",
        "cierre_previo",
        "ultimo",
        "variacion",
        "variacion_cierre_pct",
        "diferencia_pct",
        "dias_entre_cierres"
    ]

    mayores = df.loc[
        df["diferencia_pct"].abs().nlargest(15).index,
        columnas
    ]

    print("\nMAYORES DIFERENCIAS DETECTADAS:")

    display(mayores)

    # 8. Guardar resultados en Google Drive

    df.to_csv(
        EVIDENCIAS / "validacion_rendimientos_peru.csv",
        index=False,
        encoding="utf-8-sig"
    )

    resumen.to_csv(
        EVIDENCIAS / "validacion_anual_peru.csv",
        encoding="utf-8-sig"
    )

    mayores.to_csv(
        EVIDENCIAS / "mayores_diferencias_peru.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\n" + "=" * 65)
    print("VALIDACION FINALIZADA")
    print("Archivos guardados correctamente en Google Drive.")
    print("Datos originales sin modificaciones.")
    print("=" * 65)


# Notebook adjunto: celda 52 (numeración desde cero).
def extraer_excel_colombia():
    import sys
    import subprocess
    import importlib.util

    if importlib.util.find_spec("xlrd") is None:
        raise RuntimeError("Instale la dependencia xlrd antes de ejecutar.")

    import pandas as pd
    import numpy as np
    import hashlib

    from pathlib import Path

    # ============================================================
    # 1. RUTAS DEL PROYECTO
    # ============================================================

    PROYECTO = RAIZ

    CARPETA = PROYECTO / "pruebas_fuentes/colombia"
    EVIDENCIAS = PROYECTO / "evidencias"

    EVIDENCIAS.mkdir(parents=True, exist_ok=True)

    ARCHIVO = CARPETA / "inddiarios_original.xls"

    if not ARCHIVO.exists():
        raise FileNotFoundError(ARCHIVO)

    print("Archivo original recuperado:", ARCHIVO.name)

    # ============================================================
    # 2. ABRIR EXCEL ORIGINAL
    # ============================================================

    excel = pd.ExcelFile(
        ARCHIVO,
        engine="xlrd"
    )

    print("\nHOJAS DISPONIBLES:")
    print(excel.sheet_names)

    registros = []
    control = []

    # ============================================================
    # 3. EXTRAER COLCAP POR ANIO
    # ============================================================

    for anio in range(2012, 2026):

        hojas = [
            nombre for nombre in excel.sheet_names
            if nombre.strip().endswith(str(anio))
        ]

        if len(hojas) != 1:

            control.append({
                "anio": anio,
                "estado": "Hoja ausente o ambigua",
                "registros": 0
            })

            continue

        hoja = hojas[0]

        tabla = pd.read_excel(
            excel,
            sheet_name=hoja,
            header=None
        )

        etiquetas = (
            tabla.iloc[:, 0]
            .fillna("")
            .astype(str)
            .str.strip()
        )

        filas = tabla.index[
            etiquetas.str.contains(
                "COLCAP",
                case=False,
                regex=False
            )
        ].tolist()

        if len(filas) != 1:

            control.append({
                "anio": anio,
                "estado": "COLCAP ausente o ambiguo",
                "registros": 0
            })

            if anio == 2012:

                print("\nVARIABLES DISPONIBLES EN 2012:")

                display(
                    etiquetas[
                        etiquetas.ne("")
                    ].to_frame("Variable original")
                )

            continue

        fila = filas[0]

        fechas = pd.to_datetime(
            tabla.iloc[0, 1:],
            errors="coerce",
            dayfirst=True
        ).reset_index(drop=True)

        valores = (
            tabla.iloc[fila, 1:]
            .reset_index(drop=True)
        )

        parcial = pd.DataFrame({
            "fecha_reportada": fechas,
            "pais": "Colombia",
            "indice_original": etiquetas.loc[fila],
            "valor_original": valores,
            "cierre": pd.to_numeric(
                valores,
                errors="coerce"
            ),
            "hoja_origen": hoja,
            "fuente": "Banco de la Republica"
        })

        parcial = parcial[
            parcial["fecha_reportada"].dt.year == anio
        ].copy()

        parcial["valido"] = (
            np.isfinite(parcial["cierre"]) &
            (parcial["cierre"] > 0)
        )

        registros.append(parcial)

        control.append({
            "anio": anio,
            "estado": "Extraido",
            "registros": len(parcial),
            "validos": int(parcial["valido"].sum()),
            "invalidos": int((~parcial["valido"]).sum())
        })

    # ============================================================
    # 4. CONSOLIDAR BASE PRELIMINAR
    # ============================================================

    if not registros:
        raise RuntimeError("No se encontraron datos COLCAP.")

    colombia_preliminar = pd.concat(
        registros,
        ignore_index=True
    )

    colombia_preliminar = (
        colombia_preliminar
        .sort_values("fecha_reportada")
        .reset_index(drop=True)
    )

    colombia_validos = colombia_preliminar[
        colombia_preliminar["valido"]
    ].copy()

    colombia_validos["anio"] = (
        colombia_validos["fecha_reportada"].dt.year
    )

    df_control = pd.DataFrame(control)

    # ============================================================
    # 5. RESULTADOS DE VALIDACION
    # ============================================================

    print("\n" + "=" * 65)
    print("VALIDACION HISTORICA DE COLOMBIA")
    print("=" * 65)

    print(
        "Registros totales:",
        len(colombia_preliminar)
    )

    print(
        "Observaciones validas:",
        len(colombia_validos)
    )

    print(
        "Observaciones invalidas:",
        len(colombia_preliminar) - len(colombia_validos)
    )

    print(
        "Fechas duplicadas:",
        colombia_validos["fecha_reportada"]
        .duplicated().sum()
    )

    print(
        "Primera fecha valida:",
        colombia_validos["fecha_reportada"].min()
    )

    print(
        "Ultima fecha valida:",
        colombia_validos["fecha_reportada"].max()
    )

    print("\nCONTROL POR ANIO:")
    display(df_control)

    print("\nOBSERVACIONES VALIDAS POR ANIO:")

    display(
        colombia_validos.groupby("anio")
        .size()
        .to_frame("Observaciones")
    )

    print("\nINDICES IDENTIFICADOS:")

    display(
        colombia_validos.groupby("indice_original")
        .agg(
            observaciones=("cierre", "size"),
            fecha_inicial=("fecha_reportada", "min"),
            fecha_final=("fecha_reportada", "max")
        )
    )

    print("\nPRIMEROS REGISTROS:")
    display(colombia_validos.head())

    print("\nULTIMOS REGISTROS:")
    display(colombia_validos.tail())

    # ============================================================
    # 6. GUARDAR RESULTADOS PERMANENTES
    # ============================================================

    colombia_preliminar.to_csv(
        CARPETA / "colombia_preliminar_2012_2025.csv",
        index=False,
        encoding="utf-8-sig"
    )

    colombia_validos.to_csv(
        CARPETA / "colombia_validos_2012_2025.csv",
        index=False,
        encoding="utf-8-sig"
    )

    df_control.to_csv(
        EVIDENCIAS / "control_extraccion_colombia.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nSHA-256 DEL EXCEL ORIGINAL:")

    print(
        hashlib.sha256(
            ARCHIVO.read_bytes()
        ).hexdigest()
    )

    print("\nArchivos guardados correctamente.")
    print("Excel original sin modificaciones.")
    print("VALIDACION FINALIZADA")


# Notebook adjunto: celda 54 (numeración desde cero).
def contrastar_colombia_2013():
    import requests
    import pandas as pd
    import hashlib

    from pathlib import Path
    from bs4 import BeautifulSoup
    from urllib.robotparser import RobotFileParser

    # 1. Configuracion

    PROYECTO = RAIZ

    CARPETA = PROYECTO / "pruebas_fuentes/colombia"
    EVIDENCIAS = PROYECTO / "evidencias"

    BASE = "https://datosmacro.expansion.com"
    URL = BASE + "/bolsa/colombia?dr=2013-01"

    AGENTE = "InvestigacionFinanzasUNCP/1.0"

    # Reproducción local: sin consultas de red.
    # 3. Descargar una pagina de prueba

    archivo = CARPETA / "datosmacro_2013_01_original.html"

    if archivo.exists():

        contenido = archivo.read_bytes()

        print("HTML recuperado desde Drive.")

    else:

        raise FileNotFoundError(archivo)

    # 4. Identificar tabla de cotizaciones

    soup = BeautifulSoup(contenido, "html.parser")

    registros = []

    for tabla in soup.find_all("table"):

        encabezados = [
            th.get_text(strip=True).lower()
            for th in tabla.find_all("th")
        ]

        if "fecha" not in encabezados:
            continue

        if "puntos" not in encabezados:
            continue

        for fila in tabla.find_all("tr"):

            celdas = fila.find_all("td")

            if len(celdas) != 3:
                continue

            valores = [
                celda.get_text(strip=True)
                for celda in celdas
            ]

            registros.append({
                "fecha": valores[0],
                "puntos_original": valores[1],
                "variacion_original": valores[2]
            })

    if not registros:
        raise RuntimeError(
            "No se encontro la tabla de cotizaciones."
        )

    prueba = pd.DataFrame(registros)

    # 5. Convertir fechas y cotizaciones

    prueba["fecha"] = pd.to_datetime(
        prueba["fecha"],
        format="%d/%m/%Y",
        errors="coerce"
    )

    prueba["cierre_datosmacro"] = pd.to_numeric(
        prueba["puntos_original"]
        .str.replace(".", "", regex=False)
        .str.replace(",", ".", regex=False),
        errors="coerce"
    )

    prueba = prueba[
        prueba["fecha"].between(
            "2013-01-01",
            "2013-01-31"
        )
    ].copy()

    prueba = prueba.sort_values("fecha")

    if prueba.empty:
        raise RuntimeError("No hay registros de enero de 2013.")

    if prueba["fecha"].duplicated().any():
        raise RuntimeError("Fechas duplicadas en Datosmacro.")

    # 6. Recuperar datos oficiales

    oficial = pd.read_csv(
        CARPETA / "colombia_validos_2012_2025.csv",
        parse_dates=["fecha_reportada"]
    )

    oficial = oficial[
        oficial["fecha_reportada"].between(
            "2013-01-01",
            "2013-01-31"
        )
    ].copy()

    oficial = oficial.rename(columns={
        "fecha_reportada": "fecha",
        "cierre": "cierre_oficial"
    })

    # 7. Comparar ambas fuentes

    comparacion = oficial[
        ["fecha", "cierre_oficial"]
    ].merge(
        prueba[["fecha", "cierre_datosmacro"]],
        on="fecha",
        how="outer",
        indicator=True,
        validate="one_to_one"
    )

    comparacion["diferencia"] = (
        comparacion["cierre_datosmacro"] -
        comparacion["cierre_oficial"]
    )

    TOLERANCIA = 0.02

    comparacion["coincide"] = (
        comparacion["_merge"].eq("both") &
        comparacion["diferencia"].abs().le(TOLERANCIA)
    )

    comunes = int(
        comparacion["_merge"].eq("both").sum()
    )

    coincidentes = int(
        comparacion["coincide"].sum()
    )

    # 8. Mostrar resultados

    print("=" * 60)
    print("COMPARACION DE FUENTES - COLOMBIA")
    print("=" * 60)

    print("Periodo: enero de 2013")
    print("Registros oficiales:", len(oficial))
    print("Registros Datosmacro:", len(prueba))
    print("Fechas comunes:", comunes)
    print("Cierres coincidentes:", coincidentes)
    print("Cierres diferentes:", comunes - coincidentes)

    if comunes > 0:
        print(
            "Porcentaje de coincidencia:",
            round(coincidentes / comunes * 100, 2),
            "%"
        )

    print("\nCOMPARACION DETALLADA:")

    display(comparacion.sort_values("fecha"))

    # 9. Guardar evidencias

    comparacion.to_csv(
        EVIDENCIAS / "comparacion_datosmacro_colombia.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nSHA-256 DEL HTML ORIGINAL:")
    print(hashlib.sha256(contenido).hexdigest())

    print("\nPrueba finalizada.")
    print("Evidencias guardadas en Google Drive.")


# Notebook adjunto: celda 55 (numeración desde cero).
def extraer_colombia_2012():
    import requests
    import pandas as pd
    import numpy as np
    import hashlib
    import time

    from pathlib import Path
    from bs4 import BeautifulSoup
    from urllib.robotparser import RobotFileParser
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from tqdm.auto import tqdm

    # ============================================================
    # 1. CONFIGURACION
    # ============================================================

    PROYECTO = RAIZ

    CARPETA = (
        PROYECTO /
        "pruebas_fuentes/colombia/datosmacro_2012"
    )

    EVIDENCIAS = PROYECTO / "evidencias"

    CARPETA.mkdir(parents=True, exist_ok=True)
    EVIDENCIAS.mkdir(parents=True, exist_ok=True)

    BASE = "https://datosmacro.expansion.com"

    AGENTE = "InvestigacionFinanzasUNCP/1.0"

    PAUSA = 5


    # ============================================================
    # Reproducción local: sin consultas de red.
    # 3. EXTRAER TABLAS MENSUALES
    # ============================================================

    registros = []
    control = []

    LOG = EVIDENCIAS / "log_datosmacro_colombia_2012.csv"

    for mes in tqdm(range(1, 13), desc="Extrayendo COLCAP"):

        periodo = f"2012-{mes:02d}"

        url = BASE + f"/bolsa/colombia?dr={periodo}"

        archivo = CARPETA / f"COLCAP_{periodo}.html"

        evidencia = {
            "periodo": periodo,
            "url": url,
            "fecha_ejecucion": datetime.now(
                ZoneInfo("America/Lima")
            ).isoformat()
        }

        try:


            if archivo.exists():

                contenido = archivo.read_bytes()

                evidencia["estado"] = "Recuperado"

            else:

                raise FileNotFoundError(archivo)

            evidencia["sha256"] = hashlib.sha256(
                contenido
            ).hexdigest()

            soup = BeautifulSoup(
                contenido,
                "html.parser"
            )

            parcial = []

            for tabla in soup.find_all("table"):

                encabezados = [
                    th.get_text(strip=True).lower()
                    for th in tabla.find_all("th")
                ]

                if "fecha" not in encabezados:
                    continue

                if "puntos" not in encabezados:
                    continue

                for fila in tabla.find_all("tr"):

                    celdas = fila.find_all("td")

                    if len(celdas) != 3:
                        continue

                    valores = [
                        celda.get_text(strip=True)
                        for celda in celdas
                    ]

                    parcial.append({
                        "fecha_original": valores[0],
                        "puntos_original": valores[1],
                        "variacion_original": valores[2],
                        "pagina_origen": periodo,
                        "archivo_origen": archivo.name,
                        "url": url,
                        "fuente": "Datosmacro - Expansion"
                    })

            if not parcial:
                raise RuntimeError(
                    "No se encontro tabla de cotizaciones."
                )

            registros.extend(parcial)

            evidencia["registros"] = len(parcial)

        except Exception as error:

            evidencia["estado"] = "ERROR"
            evidencia["error"] = str(error)

            control.append(evidencia)

            pd.DataFrame(control).to_csv(
                LOG,
                index=False,
                encoding="utf-8-sig"
            )

            print("\nExtraccion detenida:", periodo, error)

            break

        control.append(evidencia)

        pd.DataFrame(control).to_csv(
            LOG,
            index=False,
            encoding="utf-8-sig"
        )

    # ============================================================
    # 4. CONSTRUIR BASE PRELIMINAR
    # ============================================================

    if not registros:
        raise RuntimeError("No se obtuvieron registros.")

    df = pd.DataFrame(registros)

    df["fecha"] = pd.to_datetime(
        df["fecha_original"],
        format="%d/%m/%Y",
        errors="coerce"
    )

    df["cierre"] = pd.to_numeric(
        df["puntos_original"]
        .str.replace(".", "", regex=False)
        .str.replace(",", ".", regex=False),
        errors="coerce"
    )

    df["variacion_pct"] = pd.to_numeric(
        df["variacion_original"]
        .str.replace("%", "", regex=False)
        .str.replace(",", ".", regex=False),
        errors="coerce"
    )

    df["pais"] = "Colombia"
    df["indice"] = "COLCAP"

    # Conservar todas las filas extraidas

    df.to_csv(
        CARPETA / "colcap_2012_extraccion_completa.csv",
        index=False,
        encoding="utf-8-sig"
    )

    # Filtrar exclusivamente el periodo solicitado

    df = df[
        df["fecha"].between(
            "2012-01-01",
            "2012-12-31"
        )
    ].copy()

    validos = df[
        np.isfinite(df["cierre"]) &
        (df["cierre"] > 0)
    ].copy()

    # ============================================================
    # 5. CONTROLAR DUPLICADOS
    # ============================================================

    duplicados = validos[
        validos.duplicated(
            subset=["fecha"],
            keep=False
        )
    ].copy()

    # Detectar cierres contradictorios para una misma fecha

    conflictos = (
        validos.groupby("fecha")["cierre"]
        .nunique()
    )

    conflictos = conflictos[conflictos > 1]

    if not conflictos.empty:

        duplicados.to_csv(
            EVIDENCIAS / "conflictos_colcap_2012.csv",
            index=False,
            encoding="utf-8-sig"
        )

        raise RuntimeError(
            "Existen cierres contradictorios. Revisar."
        )

    colcap_2012 = (
        validos.drop_duplicates(subset=["fecha"])
        .sort_values("fecha")
        .reset_index(drop=True)
    )

    colcap_2012["mes"] = colcap_2012["fecha"].dt.month

    # ============================================================
    # 6. VALIDAR COBERTURA
    # ============================================================

    resumen = (
        colcap_2012.groupby("mes")
        .size()
        .reindex(range(1, 13), fill_value=0)
        .to_frame("Observaciones")
    )

    meses_correctos = sum(
        fila["estado"] in ["Descargado", "Recuperado"]
        for fila in control
    )

    print("\n" + "=" * 65)
    print("EXTRACCION COMPLEMENTARIA COLCAP 2012")
    print("=" * 65)

    print("Meses procesados correctamente:", meses_correctos)
    print("Registros dentro de 2012:", len(df))
    print("Registros invalidos:", len(df) - len(validos))
    print(
        "Duplicados coincidentes eliminados:",
        len(validos) - len(colcap_2012)
    )

    print("Observaciones unicas validas:", len(colcap_2012))
    print("Primera fecha:", colcap_2012["fecha"].min())
    print("Ultima fecha:", colcap_2012["fecha"].max())

    print("\nOBSERVACIONES POR MES:")
    display(resumen)

    print("\nPRIMEROS REGISTROS:")
    display(colcap_2012.head())

    print("\nULTIMOS REGISTROS:")
    display(colcap_2012.tail())

    # ============================================================
    # 7. GUARDAR BASE Y EVIDENCIAS
    # ============================================================

    SALIDA = CARPETA / "colcap_2012_preliminar.csv"

    colcap_2012.to_csv(
        SALIDA,
        index=False,
        encoding="utf-8-sig"
    )

    resumen.to_csv(
        EVIDENCIAS / "cobertura_colcap_2012.csv",
        encoding="utf-8-sig"
    )

    duplicados.to_csv(
        EVIDENCIAS / "duplicados_colcap_2012.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nSHA-256 DEL CSV PRELIMINAR:")

    print(
        hashlib.sha256(
            SALIDA.read_bytes()
        ).hexdigest()
    )

    print("\nArchivo guardado:", SALIDA)

    if meses_correctos == 12:
        print("EXTRACCION DE LOS 12 MESES FINALIZADA")
    else:
        print("EXTRACCION PARCIAL. REVISAR INCIDENCIAS.")

    print("Cobertura de sesiones pendiente de verificar.")


# Notebook adjunto: celda 56 (numeración desde cero).
def consolidar_colombia():
    import pandas as pd
    import numpy as np
    import hashlib

    from pathlib import Path

    # ============================================================
    # 1. CONFIGURACION
    # ============================================================

    PROYECTO = RAIZ

    CARPETA = PROYECTO / "pruebas_fuentes/colombia"
    EVIDENCIAS = PROYECTO / "evidencias"

    EVIDENCIAS.mkdir(parents=True, exist_ok=True)

    # ============================================================
    # 2. RECUPERAR DATOS DE LAS DOS FUENTES
    # ============================================================

    datos_2012 = pd.read_csv(
        CARPETA /
        "datosmacro_2012/colcap_2012_preliminar.csv",
        parse_dates=["fecha"]
    )

    datos_oficiales = pd.read_csv(
        CARPETA / "colombia_validos_2012_2025.csv",
        parse_dates=["fecha_reportada"]
    )

    print("Registros Datosmacro:", len(datos_2012))
    print("Registros Banco de la Republica:", len(datos_oficiales))

    # ============================================================
    # 3. ESTANDARIZAR VARIABLES
    # ============================================================

    base_2012 = pd.DataFrame({
        "fecha": datos_2012["fecha"],
        "pais": "Colombia",
        "indice_original": "COLCAP",
        "cierre": datos_2012["cierre"],
        "variacion_reportada_pct": datos_2012["variacion_pct"],
        "fuente": "Datosmacro - Expansion",
        "archivo_origen": datos_2012["archivo_origen"],
        "referencia_origen": datos_2012["url"]
    })

    base_oficial = pd.DataFrame({
        "fecha": datos_oficiales["fecha_reportada"],
        "pais": "Colombia",
        "indice_original": datos_oficiales["indice_original"],
        "cierre": datos_oficiales["cierre"],
        "variacion_reportada_pct": np.nan,
        "fuente": "Banco de la Republica",
        "archivo_origen": "inddiarios_original.xls",
        "referencia_origen": datos_oficiales["hoja_origen"]
    })

    # ============================================================
    # 4. CONSOLIDAR DATOS
    # ============================================================

    colombia = pd.concat(
        [base_2012, base_oficial],
        ignore_index=True
    )

    colombia = colombia.sort_values(
        "fecha"
    ).reset_index(drop=True)

    colombia["anio"] = colombia["fecha"].dt.year

    colombia["cierre"] = pd.to_numeric(
        colombia["cierre"],
        errors="coerce"
    )

    # ============================================================
    # 5. VALIDACION ESTRUCTURAL
    # ============================================================

    duplicados = colombia["fecha"].duplicated().sum()

    invalidos = (
        colombia["fecha"].isna() |
        ~np.isfinite(colombia["cierre"]) |
        (colombia["cierre"] <= 0)
    ).sum()

    fuera_periodo = (
        ~colombia["fecha"].between(
            "2012-01-01", "2025-12-31"
        )
    ).sum()

    print("\n" + "=" * 65)
    print("CONSOLIDACION HISTORICA DE COLOMBIA")
    print("=" * 65)

    print("Observaciones totales:", len(colombia))
    print("Fechas duplicadas:", duplicados)
    print("Registros invalidos:", invalidos)
    print("Registros fuera del periodo:", fuera_periodo)
    print("Primera fecha:", colombia["fecha"].min())
    print("Ultima fecha:", colombia["fecha"].max())

    if duplicados or invalidos or fuera_periodo:
        raise RuntimeError(
            "Se encontraron inconsistencias estructurales."
        )

    # ============================================================
    # 6. CALCULAR VARIACIONES PARA DIAGNOSTICO
    # ============================================================

    colombia["cierre_previo_observado"] = (
        colombia["cierre"].shift(1)
    )

    colombia["variacion_calculada_pct"] = (
        colombia["cierre"] /
        colombia["cierre_previo_observado"] - 1
    ) * 100

    colombia["dias_entre_cierres"] = (
        colombia["fecha"].diff().dt.days
    )

    colombia["cambio_fuente"] = (
        colombia["fuente"] != colombia["fuente"].shift(1)
    )

    colombia.loc[0, "cambio_fuente"] = False

    colombia["diferencia_variacion"] = (
        colombia["variacion_calculada_pct"] -
        colombia["variacion_reportada_pct"]
    )

    # Comparar las variaciones disponibles de 2012

    comparables = colombia[
        colombia["diferencia_variacion"].notna()
    ].copy()

    TOLERANCIA = 0.02

    coincidencias = (
        comparables["diferencia_variacion"].abs()
        <= TOLERANCIA
    ).sum()

    print("\nCONTROL DE VARIACIONES DE 2012:")

    print("Variaciones comparables:", len(comparables))
    print("Coincidencias:", coincidencias)

    print(
        "Diferencias:",
        len(comparables) - coincidencias
    )

    if len(comparables) > 0:
        print(
            "Porcentaje de coincidencia:",
            round(
                coincidencias / len(comparables) * 100,
                2
            ),
            "%"
        )

    # ============================================================
    # 7. RESULTADOS POR ANIO Y FUENTE
    # ============================================================

    print("\nOBSERVACIONES POR ANIO:")

    resumen_anual = (
        colombia.groupby("anio")
        .size()
        .to_frame("Observaciones")
    )

    display(resumen_anual)

    print("\nOBSERVACIONES POR FUENTE:")

    display(
        colombia.groupby("fuente")
        .agg(
            observaciones=("cierre", "size"),
            fecha_inicial=("fecha", "min"),
            fecha_final=("fecha", "max")
        )
    )

    # ============================================================
    # 8. CONTROL DE TRANSICION ENTRE FUENTES
    # ============================================================

    print("\nTRANSICION 2012-2013:")

    transicion = colombia[
        colombia["fecha"].between(
            "2012-12-26",
            "2013-01-09"
        )
    ].copy()

    display(
        transicion[[
            "fecha",
            "cierre",
            "fuente",
            "variacion_calculada_pct",
            "dias_entre_cierres"
        ]]
    )

    print("\nMAYORES DIFERENCIAS DE 2012:")

    mayores = comparables.loc[
        comparables["diferencia_variacion"]
        .abs().nlargest(10).index
    ]

    display(
        mayores[[
            "fecha",
            "cierre",
            "variacion_reportada_pct",
            "variacion_calculada_pct",
            "diferencia_variacion"
        ]]
    )

    # ============================================================
    # 9. GUARDAR ARCHIVOS PERMANENTES
    # ============================================================

    SALIDA = (
        CARPETA / "colombia_consolidado_preliminar.csv"
    )

    colombia.to_csv(
        SALIDA,
        index=False,
        encoding="utf-8-sig"
    )

    resumen_anual.to_csv(
        EVIDENCIAS / "cobertura_anual_colombia.csv",
        encoding="utf-8-sig"
    )

    transicion.to_csv(
        EVIDENCIAS / "transicion_colombia_2012_2013.csv",
        index=False,
        encoding="utf-8-sig"
    )

    comparables.to_csv(
        EVIDENCIAS / "validacion_variaciones_colombia_2012.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nSHA-256 DEL ARCHIVO CONSOLIDADO:")

    print(
        hashlib.sha256(
            SALIDA.read_bytes()
        ).hexdigest()
    )

    print("\nArchivo guardado:", SALIDA)
    print("CONSOLIDACION PRELIMINAR FINALIZADA")
    print("Datos originales sin modificaciones.")


# Notebook adjunto: celda 57 (numeración desde cero).
def validar_chile():
    import pandas as pd
    import numpy as np
    import zipfile
    import hashlib

    from pathlib import Path

    # ============================================================
    # 1. CONFIGURACION
    # ============================================================

    PROYECTO = RAIZ

    CARPETA = PROYECTO / "pruebas_fuentes/chile"
    EVIDENCIAS = PROYECTO / "evidencias"

    EVIDENCIAS.mkdir(parents=True, exist_ok=True)

    ARCHIVO = CARPETA / "IPSA_findic_original.zip"

    FECHA_INICIO = "2012-01-01"
    FECHA_CORTE = "2025-12-31"

    if not ARCHIVO.exists():
        raise FileNotFoundError(ARCHIVO)

    print("ZIP original recuperado:", ARCHIVO.name)

    # ============================================================
    # 2. RECUPERAR CSV ORIGINAL
    # ============================================================

    with zipfile.ZipFile(ARCHIVO, "r") as z:

        archivos_csv = [
            nombre for nombre in z.namelist()
            if nombre.lower().endswith(".csv")
        ]

        print("Archivos CSV disponibles:", archivos_csv)

        if len(archivos_csv) != 1:
            raise RuntimeError("Contenido ZIP ambiguo.")

        with z.open(archivos_csv[0]) as archivo:

            original = pd.read_csv(
                archivo,
                sep=None,
                engine="python",
                encoding="utf-8-sig"
            )

    original.columns = (
        original.columns
        .astype(str)
        .str.strip()
        .str.lower()
    )

    print("\nCOLUMNAS ORIGINALES:")
    print(original.columns.tolist())

    print("Registros historicos originales:", len(original))

    if not {"fecha", "valor"}.issubset(original.columns):
        raise RuntimeError("Revisar columnas originales.")

    # ============================================================
    # 3. ESTANDARIZAR DATOS
    # ============================================================

    chile = pd.DataFrame({
        "fecha_original": original["fecha"],
        "valor_original": original["valor"],
        "pais": "Chile",
        "indice": "IPSA",
        "fuente": "Findic",
        "archivo_origen": ARCHIVO.name
    })

    chile["fecha"] = pd.to_datetime(
        chile["fecha_original"],
        errors="coerce"
    )

    chile["cierre"] = pd.to_numeric(
        chile["valor_original"],
        errors="coerce"
    )

    fechas_invalidas = chile[
        chile["fecha"].isna()
    ].copy()

    # ============================================================
    # 4. FILTRAR PERIODO DE INVESTIGACION
    # ============================================================

    chile = chile[
        chile["fecha"].between(
            FECHA_INICIO,
            FECHA_CORTE
        )
    ].copy()

    chile = chile.sort_values(
        "fecha"
    ).reset_index(drop=True)

    chile["anio"] = chile["fecha"].dt.year

    chile["valido"] = (
        np.isfinite(chile["cierre"]) &
        (chile["cierre"] > 0)
    )

    duplicados = chile[
        chile["fecha"].duplicated(keep=False)
    ].copy()

    chile_validos = chile[chile["valido"]].copy()

    # ============================================================
    # 5. VALIDACION ESTRUCTURAL
    # ============================================================

    print("\n" + "=" * 65)
    print("VALIDACION HISTORICA DE CHILE")
    print("=" * 65)

    print("Registros del periodo:", len(chile))
    print("Observaciones validas:", len(chile_validos))
    print("Observaciones invalidas:", int((~chile["valido"]).sum()))
    print("Fechas invalidas en archivo original:", len(fechas_invalidas))
    print("Fechas duplicadas:", chile["fecha"].duplicated().sum())
    print("Cierres nulos:", chile["cierre"].isna().sum())
    print("Cierres no positivos:", (chile["cierre"] <= 0).sum())

    print("Primera fecha:", chile_validos["fecha"].min())
    print("Ultima fecha:", chile_validos["fecha"].max())

    if not duplicados.empty:
        raise RuntimeError("Revisar fechas duplicadas.")

    # ============================================================
    # 6. COBERTURA ANUAL
    # ============================================================

    resumen = (
        chile_validos.groupby("anio")
        .size()
        .reindex(range(2012, 2026), fill_value=0)
        .to_frame("Observaciones")
    )

    print("\nOBSERVACIONES VALIDAS POR ANIO:")

    display(resumen)

    # ============================================================
    # 7. DIAGNOSTICO DE RENDIMIENTOS
    # ============================================================

    chile_validos["cierre_previo"] = (
        chile_validos["cierre"].shift(1)
    )

    chile_validos["variacion_calculada_pct"] = (
        chile_validos["cierre"] /
        chile_validos["cierre_previo"] - 1
    ) * 100

    chile_validos["rendimiento_log_preliminar"] = np.log(
        chile_validos["cierre"] /
        chile_validos["cierre_previo"]
    )

    chile_validos["dias_entre_cierres"] = (
        chile_validos["fecha"].diff().dt.days
    )

    brechas = chile_validos[
        chile_validos["dias_entre_cierres"] > 4
    ].copy()

    print("\nBRECHAS MAYORES A CUATRO DIAS:")

    print("Cantidad:", len(brechas))

    display(
        brechas[[
            "fecha",
            "cierre",
            "dias_entre_cierres"
        ]].head(20)
    )

    print("\nMAYORES VARIACIONES ABSOLUTAS:")

    mayores = chile_validos.loc[
        chile_validos["variacion_calculada_pct"]
        .abs().nlargest(10).index
    ]

    display(
        mayores[[
            "fecha",
            "cierre_previo",
            "cierre",
            "variacion_calculada_pct",
            "dias_entre_cierres"
        ]]
    )

    # ============================================================
    # 8. MUESTRA PARA CONTRASTE INSTITUCIONAL
    # ============================================================

    enero_2025 = chile_validos[
        chile_validos["fecha"].between(
            "2025-01-01",
            "2025-01-31"
        )
    ].copy()

    print("\nCOTIZACIONES DEL IPSA - ENERO 2025:")

    display(
        enero_2025[[
            "fecha",
            "cierre",
            "variacion_calculada_pct"
        ]]
    )

    # ============================================================
    # 9. GUARDAR RESULTADOS
    # ============================================================

    chile_validos.to_csv(
        CARPETA / "chile_validado_preliminar.csv",
        index=False,
        encoding="utf-8-sig"
    )

    resumen.to_csv(
        EVIDENCIAS / "cobertura_anual_chile.csv",
        encoding="utf-8-sig"
    )

    brechas.to_csv(
        EVIDENCIAS / "brechas_temporales_chile.csv",
        index=False,
        encoding="utf-8-sig"
    )

    mayores.to_csv(
        EVIDENCIAS / "mayores_variaciones_chile.csv",
        index=False,
        encoding="utf-8-sig"
    )

    enero_2025.to_csv(
        EVIDENCIAS / "muestra_chile_enero_2025.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nSHA-256 DEL ZIP ORIGINAL:")

    print(
        hashlib.sha256(
            ARCHIVO.read_bytes()
        ).hexdigest()
    )

    print("\nVALIDACION ESTRUCTURAL FINALIZADA")
    print("Archivos guardados en Google Drive.")
    print("Datos originales sin modificaciones.")


# Notebook adjunto: celda 58 (numeración desde cero).
def consolidar_region():
    import pandas as pd
    import numpy as np
    import hashlib

    from pathlib import Path

    # ============================================================
    # 1. CONFIGURACION GENERAL
    # ============================================================

    PROYECTO = RAIZ

    PRUEBAS = PROYECTO / "pruebas_fuentes"
    EVIDENCIAS = PROYECTO / "evidencias"

    EVIDENCIAS.mkdir(parents=True, exist_ok=True)

    FECHA_INICIO = "2012-01-01"
    FECHA_CORTE = "2025-12-31"

    # ============================================================
    # 2. RECUPERAR LOS CUATRO MERCADOS
    # ============================================================

    peru = pd.read_csv(
        PRUEBAS / "peru/peru_preliminar_2012_2025.csv"
    )

    chile = pd.read_csv(
        PRUEBAS / "chile/chile_validado_preliminar.csv"
    )

    colombia = pd.read_csv(
        PRUEBAS / "colombia/colombia_consolidado_preliminar.csv"
    )

    mexico = pd.read_csv(
        PRUEBAS / "mexico/mexico_yfinance_2012_2025.csv"
    )

    # ============================================================
    # 3. ESTANDARIZAR LAS VARIABLES
    # ============================================================

    base_peru = pd.DataFrame({
        "fecha": pd.to_datetime(peru["fecha_consultada"]),
        "pais": "Peru",
        "indice_original": peru["Tipo"],
        "cierre": peru["ultimo"],
        "moneda": "PEN",
        "fuente": "SMV",
        "archivo_origen": peru["archivo_origen"]
    })

    base_chile = pd.DataFrame({
        "fecha": pd.to_datetime(chile["fecha"]),
        "pais": "Chile",
        "indice_original": "IPSA",
        "cierre": chile["cierre"],
        "moneda": "CLP",
        "fuente": "Findic",
        "archivo_origen": "IPSA_findic_original.zip"
    })

    base_colombia = pd.DataFrame({
        "fecha": pd.to_datetime(colombia["fecha"]),
        "pais": "Colombia",
        "indice_original": colombia["indice_original"],
        "cierre": colombia["cierre"],
        "moneda": "COP",
        "fuente": colombia["fuente"],
        "archivo_origen": colombia["archivo_origen"]
    })

    base_mexico = pd.DataFrame({
        "fecha": pd.to_datetime(
            mexico["Date"].astype(str).str[:10]
        ),
        "pais": "Mexico",
        "indice_original": "IPC",
        "cierre": mexico["Close"],
        "moneda": "MXN",
        "fuente": "Yahoo Finance",
        "archivo_origen": "mexico_yfinance_2012_2025.csv"
    })

    # ============================================================
    # 4. INTEGRAR LAS CUATRO BASES
    # ============================================================

    base = pd.concat(
        [
            base_peru,
            base_chile,
            base_colombia,
            base_mexico
        ],
        ignore_index=True
    )

    base["cierre"] = pd.to_numeric(
        base["cierre"],
        errors="coerce"
    )

    base = base.sort_values(
        ["pais", "fecha"]
    ).reset_index(drop=True)

    base["anio"] = base["fecha"].dt.year

    # ============================================================
    # 5. AUDITORIA ESTRUCTURAL
    # ============================================================

    duplicados = base.duplicated(
        subset=["fecha", "pais"]
    ).sum()

    invalidos = (
        base["fecha"].isna() |
        ~np.isfinite(base["cierre"]) |
        (base["cierre"] <= 0)
    ).sum()

    fuera_periodo = (
        ~base["fecha"].between(
            FECHA_INICIO,
            FECHA_CORTE
        )
    ).sum()

    print("=" * 65)
    print("AUDITORIA CONJUNTA DE LOS CUATRO MERCADOS")
    print("=" * 65)

    print("Observaciones totales:", len(base))
    print("Mercados:", base["pais"].nunique())
    print("Duplicados:", duplicados)
    print("Registros invalidos:", invalidos)
    print("Fuera del periodo:", fuera_periodo)

    if duplicados or invalidos or fuera_periodo:
        raise RuntimeError("Revisar inconsistencias.")

    # ============================================================
    # 6. COBERTURA POR MERCADO
    # ============================================================

    resumen = base.groupby("pais").agg(
        observaciones=("cierre", "size"),
        fecha_inicial=("fecha", "min"),
        fecha_final=("fecha", "max"),
        fuentes=("fuente", "nunique")
    )

    print("\nCOBERTURA POR MERCADO:")

    display(resumen)

    # ============================================================
    # 7. OBSERVACIONES POR ANIO Y PAIS
    # ============================================================

    cobertura_anual = pd.crosstab(
        base["anio"],
        base["pais"]
    )

    cobertura_anual["Total"] = (
        cobertura_anual.sum(axis=1)
    )

    print("\nCOBERTURA ANUAL:")

    display(cobertura_anual)

    # ============================================================
    # 8. MATRIZ DE CIERRES BURSATILES
    # ============================================================

    matriz = base.pivot(
        index="fecha",
        columns="pais",
        values="cierre"
    ).sort_index()

    matriz_comun = matriz.dropna()

    print("\nCOINCIDENCIA TEMPORAL:")

    print(
        "Fechas con al menos un mercado:",
        len(matriz)
    )

    print(
        "Fechas comunes a los cuatro mercados:",
        len(matriz_comun)
    )

    print(
        "Fechas sin coincidencia completa:",
        len(matriz) - len(matriz_comun)
    )

    print(
        "Observaciones fecha-pais en fechas comunes:",
        len(matriz_comun) * 4
    )

    print("\nFECHAS COMUNES POR ANIO:")

    comunes_anuales = (
        matriz_comun.groupby(
            matriz_comun.index.year
        ).size().to_frame("Fechas_comunes")
    )

    display(comunes_anuales)

    # ============================================================
    # 9. COINCIDENCIAS ENTRE PARES DE MERCADOS
    # ============================================================

    paises = matriz.columns.tolist()

    pares = pd.DataFrame(
        index=paises,
        columns=paises,
        dtype=int
    )

    for pais1 in paises:
        for pais2 in paises:

            pares.loc[pais1, pais2] = (
                matriz[pais1].notna() &
                matriz[pais2].notna()
            ).sum()

    print("\nFECHAS COINCIDENTES ENTRE PARES:")

    display(pares.astype(int))

    # ============================================================
    # 10. IDENTIFICAR AUSENCIAS DE INFORMACION
    # ============================================================

    calendario = pd.bdate_range(
        FECHA_INICIO,
        FECHA_CORTE
    )

    matriz_calendario = matriz.reindex(calendario)

    ausencias = []

    for pais in paises:

        fechas_ausentes = matriz_calendario.index[
            matriz_calendario[pais].isna()
        ]

        for fecha in fechas_ausentes:

            ausencias.append({
                "fecha": fecha,
                "pais": pais,
                "estado": "Pendiente clasificar"
            })

    df_ausencias = pd.DataFrame(ausencias)

    print("\nDIAS DE LUNES A VIERNES SIN REGISTRO:")

    display(
        df_ausencias.groupby("pais")
        .size()
        .to_frame("Dias_sin_registro")
    )

    # ============================================================
    # 11. DETECTAR BRECHAS TEMPORALES
    # ============================================================

    base["fecha_previa"] = (
        base.groupby("pais")["fecha"].shift(1)
    )

    base["dias_entre_cierres"] = (
        base["fecha"] - base["fecha_previa"]
    ).dt.days

    brechas = base[
        base["dias_entre_cierres"] > 4
    ].copy()

    print("\nBRECHAS MAYORES A CUATRO DIAS:")

    display(
        brechas.groupby("pais")
        .size()
        .to_frame("Brechas")
    )

    print("\nLAS 15 MAYORES BRECHAS:")

    display(
        brechas.nlargest(
            15,
            "dias_entre_cierres"
        )[[
            "pais",
            "fecha_previa",
            "fecha",
            "dias_entre_cierres"
        ]]
    )

    # ============================================================
    # 12. GUARDAR RESULTADOS
    # ============================================================

    SALIDA = (
        PRUEBAS / "base_regional_preliminar_2012_2025.csv"
    )

    base.to_csv(
        SALIDA,
        index=False,
        encoding="utf-8-sig"
    )

    archivos = {
        "cobertura_regional.csv": resumen,
        "cobertura_anual_regional.csv": cobertura_anual,
        "matriz_cierres_preliminar.csv": matriz,
        "matriz_cierres_comunes.csv": matriz_comun,
        "fechas_comunes_anuales.csv": comunes_anuales,
        "coincidencias_entre_mercados.csv": pares
    }

    for nombre, tabla in archivos.items():

        tabla.to_csv(
            EVIDENCIAS / nombre,
            encoding="utf-8-sig"
        )

    df_ausencias.to_csv(
        EVIDENCIAS / "ausencias_regionales.csv",
        index=False,
        encoding="utf-8-sig"
    )

    brechas.to_csv(
        EVIDENCIAS / "brechas_regionales.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nSHA-256 DE LA BASE REGIONAL:")

    print(
        hashlib.sha256(
            SALIDA.read_bytes()
        ).hexdigest()
    )

    print("\nAUDITORIA FINALIZADA")
    print("Base preliminar guardada:", SALIDA)
    print("Evidencias guardadas en Google Drive.")
    print("Datos originales sin modificaciones.")


# Notebook adjunto: celda 59 (numeración desde cero).
def revisar_fechas_criticas():
    import pandas as pd
    import json

    from pathlib import Path
    from bs4 import BeautifulSoup

    # 1. Configuracion

    PROYECTO = RAIZ

    EVIDENCIAS = PROYECTO / "evidencias"
    EVIDENCIAS.mkdir(parents=True, exist_ok=True)

    # 2. Revisar archivos originales de Peru

    CARPETA_PERU = PROYECTO / "datos_crudos/peru"

    periodos = [
        ("2025-01-09", "2025-01-29"),
        ("2022-08-05", "2022-08-11"),
        ("2025-10-03", "2025-10-09")
    ]

    CODIGOS = {"IGBVL", "SPBLPGPT", "MXNUAMPEGEN"}

    revision = []

    for inicio, fin in periodos:

        for fecha in pd.bdate_range(inicio, fin):

            fecha_iso = fecha.strftime("%Y-%m-%d")

            archivo = CARPETA_PERU / f"{fecha_iso}.json"

            registro = {
                "fecha": fecha_iso,
                "archivo_existe": archivo.exists()
            }

            if archivo.exists():

                datos = json.loads(
                    archivo.read_bytes()
                )

                filas = datos.get("Resultado") or []

                generales = [
                    fila for fila in filas
                    if fila.get("Tipo") in CODIGOS
                ]

                registro.update({
                    "codigo_respuesta": datos.get("ResponseCode"),
                    "mensaje": datos.get("Message"),
                    "indices_disponibles": len(filas),
                    "codigos_disponibles": ", ".join(
                        str(fila.get("Tipo"))
                        for fila in filas
                    ),
                    "indice_general_encontrado": len(generales),
                    "cierre_general": (
                        generales[0].get("ultimo")
                        if generales else None
                    )
                })

            revision.append(registro)

    revision_peru = pd.DataFrame(revision)

    print("=" * 65)
    print("REVISION DE FECHAS CRITICAS - PERU")
    print("=" * 65)

    display(revision_peru)

    revision_peru.to_csv(
        EVIDENCIAS / "revision_fechas_criticas_peru.csv",
        index=False,
        encoding="utf-8-sig"
    )

    # 3. Revisar Colombia

    CARPETA_COLOMBIA = (
        PROYECTO /
        "pruebas_fuentes/colombia"
    )

    colombia = pd.read_csv(
        CARPETA_COLOMBIA /
        "colombia_consolidado_preliminar.csv",
        parse_dates=["fecha"]
    )

    muestra = colombia[
        colombia["fecha"].between(
            "2012-02-24", "2012-03-06"
        )
    ].copy()

    print("\n" + "=" * 65)
    print("REVISION DE FECHAS CRITICAS - COLOMBIA")
    print("=" * 65)

    display(
        muestra[[
            "fecha",
            "cierre",
            "variacion_reportada_pct",
            "variacion_calculada_pct",
            "dias_entre_cierres"
        ]]
    )

    # 4. Revisar los HTML originales

    CARPETA_HTML = (
        CARPETA_COLOMBIA / "datosmacro_2012"
    )

    hallazgos = []

    for periodo in ["2012-02", "2012-03"]:

        archivo = CARPETA_HTML / f"COLCAP_{periodo}.html"

        if not archivo.exists():

            print("Archivo no encontrado:", archivo.name)
            continue

        soup = BeautifulSoup(
            archivo.read_bytes(),
            "html.parser"
        )

        for fila in soup.find_all("tr"):

            texto = fila.get_text(" ", strip=True)

            if any(fecha in texto for fecha in [
                "28/02/2012",
                "29/02/2012",
                "01/03/2012",
                "28 feb 2012",
                "29 feb 2012",
                "1 mar 2012"
            ]):

                hallazgos.append({
                    "archivo": archivo.name,
                    "contenido": texto
                })

    df_hallazgos = pd.DataFrame(
        hallazgos,
        columns=["archivo", "contenido"]
    )

    print("\nREGISTROS EN LOS HTML ORIGINALES:")

    display(df_hallazgos)

    print(
        "\nExiste el 29/02/2012 en la base:",
        colombia["fecha"].eq(
            pd.Timestamp("2012-02-29")
        ).any()
    )

    # 5. Guardar evidencias

    muestra.to_csv(
        EVIDENCIAS / "revision_fechas_criticas_colombia.csv",
        index=False,
        encoding="utf-8-sig"
    )

    df_hallazgos.to_csv(
        EVIDENCIAS / "revision_html_colombia_2012.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nREVISION FINALIZADA")
    print("Evidencias guardadas en Google Drive.")
    print("No se realizaron nuevas descargas.")
    print("Datos originales sin modificaciones.")


# Notebook adjunto: celda 60 (numeración desde cero).
def recuperar_peru():
    import requests
    import pandas as pd
    import numpy as np
    import hashlib
    import time

    from pathlib import Path
    from bs4 import BeautifulSoup
    from urllib.robotparser import RobotFileParser
    from datetime import datetime
    from zoneinfo import ZoneInfo

    # 1. Configuracion

    PROYECTO = RAIZ

    CARPETA = PROYECTO / "pruebas_fuentes/peru/datosmacro"
    EVIDENCIAS = PROYECTO / "evidencias"

    CARPETA.mkdir(parents=True, exist_ok=True)
    EVIDENCIAS.mkdir(parents=True, exist_ok=True)

    BASE = "https://datosmacro.expansion.com"
    AGENTE = "InvestigacionFinanzasUNCP/1.0"

    PERIODOS = ["2022-08", "2025-01"]


    # Reproducción local: sin consultas de red.
    registros = []
    control = []

    # 3. Descargar paginas mensuales

    for periodo in PERIODOS:

        url = BASE + f"/bolsa/peru?dr={periodo}"


        archivo = CARPETA / f"PERU_{periodo}.html"

        if archivo.exists():

            contenido = archivo.read_bytes()
            estado = "Recuperado"
            http = None

        else:

            raise FileNotFoundError(archivo)

        soup = BeautifulSoup(contenido, "html.parser")

        parcial = []

        for tabla in soup.find_all("table"):

            encabezados = [
                th.get_text(strip=True).lower()
                for th in tabla.find_all("th")
            ]

            if "fecha" not in encabezados:
                continue

            if "puntos" not in encabezados:
                continue

            for fila in tabla.find_all("tr"):

                celdas = fila.find_all("td")

                if len(celdas) != 3:
                    continue

                valores = [
                    celda.get_text(strip=True)
                    for celda in celdas
                ]

                parcial.append({
                    "fecha_original": valores[0],
                    "puntos_original": valores[1],
                    "variacion_original": valores[2],
                    "periodo": periodo,
                    "fuente": "Datosmacro - Expansion",
                    "archivo_origen": archivo.name,
                    "url": url
                })

        if not parcial:
            raise RuntimeError(
                f"Tabla no encontrada: {periodo}"
            )

        registros.extend(parcial)

        control.append({
            "periodo": periodo,
            "url": url,
            "estado": estado,
            "http": http,
            "registros": len(parcial),
            "sha256": hashlib.sha256(
                contenido
            ).hexdigest(),
            "fecha_control": datetime.now(
                ZoneInfo("America/Lima")
            ).isoformat()
        })

        pd.DataFrame(control).to_csv(
            EVIDENCIAS / "log_complementario_peru.csv",
            index=False,
            encoding="utf-8-sig"
        )

    # 4. Estandarizar cotizaciones

    alternativo = pd.DataFrame(registros)

    alternativo["fecha"] = pd.to_datetime(
        alternativo["fecha_original"],
        format="%d/%m/%Y",
        errors="coerce"
    )

    alternativo["cierre_datosmacro"] = pd.to_numeric(
        alternativo["puntos_original"]
        .str.replace(".", "", regex=False)
        .str.replace(",", ".", regex=False),
        errors="coerce"
    )

    alternativo["variacion_pct"] = pd.to_numeric(
        alternativo["variacion_original"]
        .str.replace("%", "", regex=False)
        .str.replace(",", ".", regex=False),
        errors="coerce"
    )

    alternativo = alternativo[
        alternativo["fecha"].dt.strftime("%Y-%m")
        == alternativo["periodo"]
    ].copy()

    if (
        ~np.isfinite(alternativo["cierre_datosmacro"])
        | (alternativo["cierre_datosmacro"] <= 0)
    ).any():
        raise RuntimeError("Existen cierres invalidos.")

    if alternativo["fecha"].duplicated().any():
        raise RuntimeError("Existen fechas duplicadas.")

    # 5. Recuperar la base oficial

    oficial = pd.read_csv(
        PROYECTO /
        "pruebas_fuentes/peru/peru_preliminar_2012_2025.csv",
        parse_dates=["fecha_consultada"]
    )

    oficial = oficial.rename(columns={
        "fecha_consultada": "fecha",
        "ultimo": "cierre_smv"
    })

    oficial = oficial[
        oficial["fecha"].dt.strftime("%Y-%m")
        .isin(PERIODOS)
    ].copy()

    # 6. Comparar cotizaciones

    comparacion = oficial[
        ["fecha", "cierre_smv"]
    ].merge(
        alternativo[
            ["fecha", "cierre_datosmacro"]
        ],
        on="fecha",
        how="outer",
        indicator=True,
        validate="one_to_one"
    )

    comparacion["diferencia"] = (
        comparacion["cierre_datosmacro"]
        - comparacion["cierre_smv"]
    )

    comunes = comparacion[
        comparacion["_merge"] == "both"
    ].copy()

    coincidencias = (
        comunes["diferencia"].abs() <= 0.02
    ).sum()

    # 7. Identificar registros recuperables

    faltantes = alternativo[
        ~alternativo["fecha"].isin(oficial["fecha"])
    ].copy()

    faltantes = faltantes.sort_values("fecha")

    # 8. Mostrar resultados

    print("\n" + "=" * 65)
    print("RECUPERACION COMPLEMENTARIA DE PERU")
    print("=" * 65)

    print("Registros SMV:", len(oficial))
    print("Registros Datosmacro:", len(alternativo))
    print("Fechas comunes:", len(comunes))
    print("Cierres coincidentes:", coincidencias)
    print("Cierres diferentes:", len(comunes) - coincidencias)

    if len(comunes):
        print(
            "Porcentaje de coincidencia:",
            round(coincidencias / len(comunes) * 100, 2),
            "%"
        )

    print("Cotizaciones adicionales:", len(faltantes))

    print("\nCOMPARACION DE CIERRES:")

    display(comparacion.sort_values("fecha"))

    print("\nCOTIZACIONES RECUPERABLES:")

    display(
        faltantes[[
            "fecha",
            "cierre_datosmacro",
            "variacion_pct",
            "periodo",
            "fuente"
        ]]
    )

    # 9. Guardar resultados

    comparacion.to_csv(
        EVIDENCIAS / "comparacion_datosmacro_peru.csv",
        index=False,
        encoding="utf-8-sig"
    )

    alternativo.to_csv(
        CARPETA / "peru_datosmacro_preliminar.csv",
        index=False,
        encoding="utf-8-sig"
    )

    faltantes.to_csv(
        CARPETA / "peru_cotizaciones_recuperables.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nRECUPERACION FINALIZADA")
    print("Evidencias guardadas en Google Drive.")
    print("Datos originales SMV sin modificaciones.")
    print("Registros complementarios pendientes de aprobacion.")


# Notebook adjunto: celda 61 (numeración desde cero).
def integrar_peru():
    import pandas as pd
    import numpy as np
    import hashlib

    from pathlib import Path

    # ============================================================
    # 1. CONFIGURACION
    # ============================================================

    PROYECTO = RAIZ

    PRUEBAS = PROYECTO / "pruebas_fuentes"
    EVIDENCIAS = PROYECTO / "evidencias"

    # ============================================================
    # 2. RECUPERAR BASE REGIONAL
    # ============================================================

    base = pd.read_csv(
        PRUEBAS / "base_regional_preliminar_2012_2025.csv",
        parse_dates=["fecha"]
    )

    recuperados = pd.read_csv(
        PRUEBAS /
        "peru/datosmacro/peru_cotizaciones_recuperables.csv",
        parse_dates=["fecha"]
    )

    comparacion = pd.read_csv(
        EVIDENCIAS / "comparacion_datosmacro_peru.csv"
    )

    comunes = comparacion[
        comparacion["_merge"] == "both"
    ]

    if len(comunes) != 28:
        raise RuntimeError("Revisar cantidad de cierres comparados.")

    if not comunes["diferencia"].abs().le(0.02).all():
        raise RuntimeError("La comparacion presenta diferencias.")

    # ============================================================
    # 3. VALIDAR FECHAS RECUPERADAS
    # ============================================================

    esperadas = set(
        pd.bdate_range(
            "2022-08-08", "2022-08-10"
        )
    ).union(
        pd.bdate_range(
            "2025-01-10", "2025-01-28"
        )
    )

    if set(recuperados["fecha"]) != esperadas:
        raise RuntimeError("Revisar fechas recuperadas.")

    if recuperados["fecha"].duplicated().any():
        raise RuntimeError("Existen duplicados.")

    if (
        ~np.isfinite(recuperados["cierre_datosmacro"])
        | (recuperados["cierre_datosmacro"] <= 0)
    ).any():
        raise RuntimeError("Existen cierres invalidos.")

    # ============================================================
    # 4. ESTANDARIZAR LOS NUEVOS REGISTROS
    # ============================================================

    nuevos = pd.DataFrame({
        "fecha": recuperados["fecha"],
        "pais": "Peru",
        "indice_original": "SPBLPGPT",
        "cierre": recuperados["cierre_datosmacro"],
        "moneda": "PEN",
        "fuente": "Datosmacro - Expansion",
        "archivo_origen": recuperados["archivo_origen"],
        "referencia_origen": recuperados["url"],
        "anio": recuperados["fecha"].dt.year,
        "registro_complementario": True
    })

    base["registro_complementario"] = (
        base["fuente"].str.contains(
            "Datosmacro", case=False, na=False
        )
    )

    # ============================================================
    # 5. INTEGRAR DATOS
    # ============================================================

    regional = pd.concat(
        [base, nuevos],
        ignore_index=True
    )

    regional = regional.sort_values(
        ["pais", "fecha"]
    ).reset_index(drop=True)

    duplicados = regional.duplicated(
        subset=["pais", "fecha"]
    ).sum()

    if duplicados:
        raise RuntimeError("Existen fechas duplicadas.")

    # Recalcular fechas previas despues de la incorporacion

    regional["fecha_previa"] = (
        regional.groupby("pais")["fecha"].shift(1)
    )

    regional["dias_entre_cierres"] = (
        regional["fecha"] - regional["fecha_previa"]
    ).dt.days

    # ============================================================
    # 6. CONTROL DE RENDIMIENTOS DE PERU
    # ============================================================

    peru = regional[
        regional["pais"] == "Peru"
    ].copy().reset_index(drop=True)

    peru["cierre_previo"] = peru["cierre"].shift(1)

    peru["variacion_preliminar_pct"] = (
        peru["cierre"] / peru["cierre_previo"] - 1
    ) * 100

    peru["cambio_indice"] = (
        peru["indice_original"] !=
        peru["indice_original"].shift(1)
    )

    peru.loc[0, "cambio_indice"] = False

    # No calcular variaciones entre indices diferentes

    peru.loc[
        peru["cambio_indice"],
        "variacion_preliminar_pct"
    ] = np.nan

    # ============================================================
    # 7. MOSTRAR RESULTADOS
    # ============================================================

    print("=" * 65)
    print("CONSOLIDACION COMPLEMENTARIA DE PERU")
    print("=" * 65)

    print(
        "Observaciones anteriores de Peru:",
        len(base[base["pais"] == "Peru"])
    )

    print("Observaciones incorporadas:", len(nuevos))
    print("Observaciones actuales de Peru:", len(peru))
    print("Observaciones regionales:", len(regional))
    print("Duplicados:", duplicados)

    print("\nOBSERVACIONES POR PAIS:")

    display(
        regional.groupby("pais")
        .size()
        .to_frame("Observaciones")
    )

    print("\nCONTROL DE FECHAS CORREGIDAS:")

    display(
        peru[
            peru["fecha"].isin([
                pd.Timestamp("2022-08-11"),
                pd.Timestamp("2025-01-29")
            ])
        ][[
            "fecha",
            "fecha_previa",
            "cierre_previo",
            "cierre",
            "variacion_preliminar_pct",
            "dias_entre_cierres"
        ]]
    )

    print("\nBRECHAS RESTANTES MAYORES A CUATRO DIAS:")

    brechas = peru[
        peru["dias_entre_cierres"] > 4
    ].copy()

    display(
        brechas[[
            "fecha_previa",
            "fecha",
            "dias_entre_cierres"
        ]]
    )

    # ============================================================
    # 8. GUARDAR BASES PRELIMINARES
    # ============================================================

    SALIDA = (
        PRUEBAS /
        "base_regional_revisada_preliminar.csv"
    )

    regional.to_csv(
        SALIDA,
        index=False,
        encoding="utf-8-sig"
    )

    peru.to_csv(
        PRUEBAS /
        "peru/peru_consolidado_preliminar.csv",
        index=False,
        encoding="utf-8-sig"
    )

    brechas.to_csv(
        EVIDENCIAS / "brechas_restantes_peru.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nSHA-256 DE LA BASE REGIONAL REVISADA:")

    print(
        hashlib.sha256(
            SALIDA.read_bytes()
        ).hexdigest()
    )

    print("\nCONSOLIDACION FINALIZADA")
    print("Datos originales sin modificaciones.")
    print("Archivos guardados en Google Drive.")


# Notebook adjunto: celda 62 (numeración desde cero).
def integrar_colombia_2012():
    import requests
    import pandas as pd
    import hashlib
    import re

    from pathlib import Path
    from bs4 import BeautifulSoup
    from urllib.robotparser import RobotFileParser
    from datetime import datetime
    from zoneinfo import ZoneInfo

    # 1. Configuracion

    PROYECTO = RAIZ

    CARPETA = PROYECTO / "pruebas_fuentes/colombia"
    EVIDENCIAS = PROYECTO / "evidencias"

    BASE = "https://www.semana.com"

    URL = (
        BASE +
        "/amp/accion-ecopetrol-cierra-nuevo-maximo-historico/145787/"
    )

    AGENTE = "InvestigacionFinanzasUNCP/1.0"


    # Reproducción local: sin consultas de red.
    # 3. Recuperar articulo original

    archivo = CARPETA / "COLCAP_2012-02-29_semana.html"

    if archivo.exists():

        contenido = archivo.read_bytes()
        print("HTML recuperado desde Drive.")

    else:

        raise FileNotFoundError(archivo)

    # 4. Extraer cotizacion publicada

    soup = BeautifulSoup(contenido, "html.parser")

    texto = soup.get_text(" ", strip=True)

    patron = (
        r"Colcap\s*\)\s*cerr[oó].{0,100}?"
        r"([\d.]+,\d+)\s*unidades"
        r".{0,100}?aumento del\s*([\d,]+)\s*%"
    )

    resultado = re.search(
        patron,
        texto,
        flags=re.IGNORECASE
    )

    if resultado is None:
        raise RuntimeError("No se encontro la cotizacion.")

    if not re.search(
        r"29\s+de\s+febrero\s+de\s+2012",
        texto,
        flags=re.IGNORECASE
    ):
        raise RuntimeError("Fecha de publicacion no confirmada.")

    cierre = float(
        resultado.group(1)
        .replace(".", "")
        .replace(",", ".")
    )

    variacion = float(
        resultado.group(2)
        .replace(",", ".")
    )

    print("\nCierre extraido:", cierre)
    print("Variacion publicada:", variacion)
    print("Texto de evidencia:", resultado.group(0))

    # 5. Contrastar con Datosmacro

    if abs(cierre - 1730.46) > 0.02:
        raise RuntimeError("Diferencia con Datosmacro.")

    # 6. Recuperar base regional

    base = pd.read_csv(
        PROYECTO /
        "pruebas_fuentes/base_regional_revisada_preliminar.csv",
        parse_dates=["fecha"]
    )

    colombia = base[
        base["pais"] == "Colombia"
    ].copy()

    fecha = pd.Timestamp("2012-02-29")

    if colombia["fecha"].eq(fecha).any():
        raise RuntimeError("La fecha ya existe.")

    # 7. Calcular rendimientos para verificar continuidad

    cierre_anterior = colombia.loc[
        colombia["fecha"].eq("2012-02-28"),
        "cierre"
    ].iloc[0]

    cierre_siguiente = colombia.loc[
        colombia["fecha"].eq("2012-03-01"),
        "cierre"
    ].iloc[0]

    rendimiento_29 = (
        cierre / cierre_anterior - 1
    ) * 100

    rendimiento_01 = (
        cierre_siguiente / cierre - 1
    ) * 100

    print("\nCONTROL DE CONTINUIDAD:")

    print("Cierre 28/02/2012:", cierre_anterior)
    print("Cierre 29/02/2012:", cierre)
    print("Cierre 01/03/2012:", cierre_siguiente)

    print(
        "Variacion calculada 29/02:",
        round(rendimiento_29, 6)
    )

    print(
        "Variacion calculada 01/03:",
        round(rendimiento_01, 6)
    )

    if abs(rendimiento_29 - variacion) > 0.02:
        raise RuntimeError("Revisar variacion del 29/02.")

    if abs(rendimiento_01 - 0.59) > 0.02:
        raise RuntimeError("Revisar variacion del 01/03.")

    # 8. Incorporar registro complementario

    nuevo = pd.DataFrame([{
        "fecha": fecha,
        "pais": "Colombia",
        "indice_original": "COLCAP",
        "cierre": cierre,
        "moneda": "COP",
        "fuente": "Semana",
        "archivo_origen": archivo.name,
        "referencia_origen": URL,
        "anio": 2012,
        "registro_complementario": True
    }])

    regional = pd.concat(
        [base, nuevo],
        ignore_index=True
    )

    regional = regional.sort_values(
        ["pais", "fecha"]
    ).reset_index(drop=True)

    regional["fecha_previa"] = (
        regional.groupby("pais")["fecha"].shift(1)
    )

    regional["dias_entre_cierres"] = (
        regional["fecha"] - regional["fecha_previa"]
    ).dt.days

    duplicados = regional.duplicated(
        subset=["pais", "fecha"]
    ).sum()

    if duplicados:
        raise RuntimeError("Existen duplicados.")

    # 9. Guardar resultados

    SALIDA = (
        PROYECTO /
        "pruebas_fuentes/base_regional_revisada_v2.csv"
    )

    regional.to_csv(
        SALIDA,
        index=False,
        encoding="utf-8-sig"
    )

    nuevo["variacion_reportada_pct"] = variacion

    nuevo["fecha_control"] = datetime.now(
        ZoneInfo("America/Lima")
    ).isoformat()

    nuevo["sha256_html"] = hashlib.sha256(
        contenido
    ).hexdigest()

    nuevo.to_csv(
        EVIDENCIAS / "recuperacion_colcap_2012_02_29.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\n" + "=" * 60)
    print("RECUPERACION COMPLEMENTARIA DE COLOMBIA")
    print("=" * 60)

    print("Observaciones regionales:", len(regional))
    print("Duplicados:", duplicados)

    display(
        regional.groupby("pais")
        .size()
        .to_frame("Observaciones")
    )

    print("\nSHA-256 DE LA BASE ACTUALIZADA:")
    print(hashlib.sha256(SALIDA.read_bytes()).hexdigest())

    print("\nArchivos guardados en Google Drive.")
    print("Datos originales sin modificaciones.")
    print("Incorporacion preliminar finalizada.")


# Notebook adjunto: celda 63 (numeración desde cero).
def resolver_octubre():
    import requests
    import pandas as pd
    import numpy as np
    import hashlib
    import json
    import time

    from pathlib import Path
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from urllib.robotparser import RobotFileParser

    # 1. Configuracion

    PROYECTO = RAIZ

    PRUEBAS = PROYECTO / "pruebas_fuentes"
    EVIDENCIAS = PROYECTO / "evidencias"

    CARPETA = PRUEBAS / "peru/recuperacion_octubre_2025"

    CARPETA.mkdir(parents=True, exist_ok=True)
    EVIDENCIAS.mkdir(parents=True, exist_ok=True)

    BASE = "https://mvnet.smv.gob.pe"

    API = BASE + "/SMV.OData.Api/api/valores/Indices"

    AGENTE = "InvestigacionFinanzasUNCP/1.0"

    # Valores de referencia de los boletines oficiales BVL
    # Se utilizan para contrastar, no para rellenar la base.

    referencias = {
        "2025-10-06": 38915.31,
        "2025-10-07": 38723.52
    }


    # Reproducción local: sin consultas de red.
    # 3. Consultar exclusivamente las fechas pendientes

    recuperados = []
    control = []

    for fecha_iso, cierre_bvl in referencias.items():

        fecha = pd.Timestamp(fecha_iso)

        url = (
            API + "?sFechaIndice=" +
            fecha.strftime("%d/%m/%Y")
        )

        archivo = CARPETA / f"{fecha_iso}.json"

        evidencia = {
            "fecha": fecha_iso,
            "url": url,
            "cierre_referencia_bvl": cierre_bvl,
            "url_bvl": (
                "https://documents.bvl.com.pe/pubdif/boldia/"
                + fecha.strftime("%Y%m%d") + ".pdf"
            ),
            "fecha_consulta": datetime.now(
                ZoneInfo("America/Lima")
            ).isoformat()
        }

        detener = False

        try:


            if archivo.exists():

                contenido = archivo.read_bytes()

                print(fecha_iso, "Archivo recuperado")

            else:

                raise FileNotFoundError(archivo)

            evidencia["sha256"] = hashlib.sha256(
                contenido
            ).hexdigest()

            datos = json.loads(contenido)

            codigo = str(datos.get("ResponseCode"))
            mensaje = str(datos.get("Message"))

            evidencia["codigo_respuesta"] = codigo
            evidencia["mensaje"] = mensaje

            filas = datos.get("Resultado")

            if codigo == "0" and isinstance(filas, list):

                seleccion = [
                    fila for fila in filas
                    if fila.get("Tipo") == "MXNUAMPEGEN"
                ]

                if len(seleccion) != 1:
                    raise RuntimeError(
                        "Indice general ausente o ambiguo."
                    )

                fila = seleccion[0]

                fecha_reportada = pd.to_datetime(
                    str(fila["Fecha"]).split()[0],
                    format="%d/%m/%Y"
                )

                if fecha_reportada != fecha:
                    raise RuntimeError(
                        "Fecha reportada inconsistente."
                    )

                cierre = float(fila["ultimo"])

                diferencia = cierre - cierre_bvl

                evidencia["cierre_smv"] = cierre
                evidencia["diferencia"] = diferencia

                if (
                    np.isfinite(cierre)
                    and cierre > 0
                    and abs(diferencia) <= 0.02
                ):

                    recuperados.append({
                        "fecha": fecha,
                        "pais": "Peru",
                        "indice_original": "MXNUAMPEGEN",
                        "cierre": cierre,
                        "moneda": "PEN",
                        "fuente": "SMV",
                        "archivo_origen": archivo.name,
                        "referencia_origen": url,
                        "anio": fecha.year,
                        "registro_complementario": True
                    })

                    evidencia["estado"] = "Recuperado y contrastado"

                else:

                    evidencia["estado"] = "Diferencia con BVL"

            elif (
                codigo == "108"
                or (
                    codigo == "-2146233088"
                    and mensaje.strip() == "108"
                )
            ) and filas in (None, []):

                evidencia["estado"] = "Sin datos en SMV"

            else:

                raise RuntimeError("Respuesta inesperada.")

        except Exception as error:

            evidencia["estado"] = "Error"
            evidencia["error"] = str(error)

            detener = True

        control.append(evidencia)

        pd.DataFrame(control).to_csv(
            EVIDENCIAS / "recuperacion_peru_octubre_2025.csv",
            index=False,
            encoding="utf-8-sig"
        )

        if detener:
            print("Consulta detenida. Revisar incidencia.")
            break

    # 4. Mostrar resultados

    print("\n" + "=" * 65)
    print("RECUPERACION DE PERU - OCTUBRE 2025")
    print("=" * 65)

    display(pd.DataFrame(control))

    print("Cotizaciones recuperadas:", len(recuperados))

    # 5. Actualizar base regional preliminar

    base = pd.read_csv(
        PRUEBAS / "base_regional_revisada_v2.csv",
        parse_dates=["fecha"]
    )

    if recuperados:

        regional = pd.concat(
            [base, pd.DataFrame(recuperados)],
            ignore_index=True
        )

    else:

        regional = base.copy()

    regional = regional.sort_values(
        ["pais", "fecha"]
    ).reset_index(drop=True)

    duplicados = regional.duplicated(
        subset=["pais", "fecha"]
    ).sum()

    if duplicados:
        raise RuntimeError("Existen duplicados.")

    regional["fecha_previa"] = (
        regional.groupby("pais")["fecha"].shift(1)
    )

    regional["dias_entre_cierres"] = (
        regional["fecha"] - regional["fecha_previa"]
    ).dt.days

    SALIDA = PRUEBAS / "base_regional_revisada_v3.csv"

    regional.to_csv(
        SALIDA,
        index=False,
        encoding="utf-8-sig"
    )

    print("\nOBSERVACIONES POR PAIS:")

    display(
        regional.groupby("pais")
        .size()
        .to_frame("Observaciones")
    )

    print("Observaciones regionales:", len(regional))
    print("Duplicados:", duplicados)

    print("\nSHA-256:")
    print(hashlib.sha256(SALIDA.read_bytes()).hexdigest())

    print("\nArchivos guardados en Google Drive.")
    print("Datos originales sin modificaciones.")


# Notebook adjunto: celda 64 (numeración desde cero).
def rendimientos_antes_correccion():
    import pandas as pd
    import numpy as np
    import hashlib

    from pathlib import Path

    # ============================================================
    # 1. CONFIGURACION
    # ============================================================

    PROYECTO = RAIZ

    PRUEBAS = PROYECTO / "pruebas_fuentes"
    EVIDENCIAS = PROYECTO / "evidencias"

    EVIDENCIAS.mkdir(parents=True, exist_ok=True)

    # ============================================================
    # 2. RECUPERAR BASE REGIONAL
    # ============================================================

    base = pd.read_csv(
        PRUEBAS / "base_regional_revisada_v3.csv",
        parse_dates=["fecha"]
    )

    base = base.sort_values(
        ["pais", "fecha"]
    ).reset_index(drop=True)

    if base.duplicated(["pais", "fecha"]).any():
        raise RuntimeError("Existen duplicados.")

    if (
        ~np.isfinite(base["cierre"])
        | (base["cierre"] <= 0)
    ).any():
        raise RuntimeError("Existen cierres invalidos.")

    # ============================================================
    # 3. CALCULAR RENDIMIENTOS POR MERCADO
    # ============================================================

    base["cierre_previo"] = (
        base.groupby("pais")["cierre"].shift(1)
    )

    base["fecha_previa"] = (
        base.groupby("pais")["fecha"].shift(1)
    )

    base["dias_entre_cierres"] = (
        base["fecha"] - base["fecha_previa"]
    ).dt.days

    base["rendimiento_simple_pct"] = (
        base["cierre"] / base["cierre_previo"] - 1
    ) * 100

    base["rendimiento_log"] = np.log(
        base["cierre"] / base["cierre_previo"]
    )

    # ============================================================
    # 4. IDENTIFICAR TRANSICIONES METODOLOGICAS
    # ============================================================

    transiciones = [
        ("Peru", "2015-05-04"),
        ("Peru", "2025-09-01"),
        ("Colombia", "2021-05-28")
    ]

    base["cambio_metodologico"] = False

    for pais, fecha in transiciones:

        condicion = (
            base["pais"].eq(pais) &
            base["fecha"].eq(pd.Timestamp(fecha))
        )

        base.loc[
            condicion,
            "cambio_metodologico"
        ] = True

    # ============================================================
    # 5. IDENTIFICAR BRECHAS CONOCIDAS
    # ============================================================

    base["brecha_confirmada"] = (
        base["pais"].eq("Peru") &
        base["fecha"].eq(pd.Timestamp("2025-10-09"))
    )

    base["brecha_por_revisar"] = (
        base["dias_entre_cierres"] > 4
    )

    # ============================================================
    # 6. CONTRASTAR VARIACIONES DE PERU
    # ============================================================

    oficial = pd.read_csv(
        PRUEBAS / "peru/peru_preliminar_2012_2025.csv",
        parse_dates=["fecha_consultada"]
    )

    oficial = oficial.rename(columns={
        "fecha_consultada": "fecha",
        "variacion": "variacion_reportada_pct"
    })

    oficial["pais"] = "Peru"

    complementario = pd.read_csv(
        PRUEBAS /
        "peru/datosmacro/peru_cotizaciones_recuperables.csv",
        parse_dates=["fecha"]
    )

    complementario = complementario.rename(columns={
        "variacion_pct": "variacion_reportada_pct"
    })

    complementario["pais"] = "Peru"

    columnas = [
        "pais",
        "fecha",
        "variacion_reportada_pct"
    ]

    referencias = pd.concat([
        oficial[columnas],
        complementario[columnas]
    ], ignore_index=True)

    base = base.merge(
        referencias,
        on=["pais", "fecha"],
        how="left",
        validate="one_to_one"
    )

    base["diferencia_variacion_pct"] = (
        base["rendimiento_simple_pct"] -
        base["variacion_reportada_pct"]
    )

    base["variacion_por_revisar"] = (
        base["diferencia_variacion_pct"].abs() > 0.02
    )

    # ============================================================
    # 7. CLASIFICAR RENDIMIENTOS
    # ============================================================

    base["rendimiento_preliminar_valido"] = (
        np.isfinite(base["rendimiento_log"]) &
        ~base["cambio_metodologico"] &
        ~base["brecha_confirmada"]
    )

    base["rendimiento_conservador_valido"] = (
        base["rendimiento_preliminar_valido"] &
        ~base["brecha_por_revisar"] &
        ~base["variacion_por_revisar"]
    )

    base["rendimiento_log_preliminar"] = (
        base["rendimiento_log"].where(
            base["rendimiento_preliminar_valido"]
        )
    )

    base["rendimiento_log_conservador"] = (
        base["rendimiento_log"].where(
            base["rendimiento_conservador_valido"]
        )
    )

    # ============================================================
    # 8. RESUMEN POR MERCADO
    # ============================================================

    resumen = base.groupby("pais").agg(
        observaciones=("cierre", "size"),
        cambios_metodologicos=("cambio_metodologico", "sum"),
        brechas_confirmadas=("brecha_confirmada", "sum"),
        brechas_por_revisar=("brecha_por_revisar", "sum"),
        diferencias_variacion=("variacion_por_revisar", "sum"),
        rendimientos_preliminares=(
            "rendimiento_preliminar_valido", "sum"
        ),
        rendimientos_conservadores=(
            "rendimiento_conservador_valido", "sum"
        )
    )

    print("=" * 65)
    print("PROCESAMIENTO DE RENDIMIENTOS BURSATILES")
    print("=" * 65)

    print("Observaciones originales:", len(base))

    print("\nRESUMEN POR MERCADO:")

    display(resumen)

    # ============================================================
    # 9. SINCRONIZAR INTERVALOS DE RENDIMIENTO
    # ============================================================

    matriz = base.pivot(
        index="fecha",
        columns="pais",
        values="rendimiento_log_preliminar"
    ).sort_index()

    matriz_conservadora = base.pivot(
        index="fecha",
        columns="pais",
        values="rendimiento_log_conservador"
    ).sort_index()

    fechas_previas = base.pivot(
        index="fecha",
        columns="pais",
        values="fecha_previa"
    ).sort_index()

    # Los cuatro mercados deben tener la misma fecha
    # de inicio y final del intervalo de rendimiento.

    intervalos_iguales = (
        fechas_previas.notna().all(axis=1) &
        fechas_previas.nunique(axis=1).eq(1)
    )

    matriz_comun = matriz.loc[
        intervalos_iguales
    ].dropna()

    matriz_comun_conservadora = (
        matriz_conservadora.loc[
            intervalos_iguales
        ].dropna()
    )

    print("\nSINCRONIZACION TEMPORAL:")

    print(
        "Fechas con rendimientos en los cuatro mercados:",
        len(matriz.dropna())
    )

    print(
        "Fechas con intervalos equivalentes:",
        len(matriz_comun)
    )

    print(
        "Fechas de la muestra conservadora:",
        len(matriz_comun_conservadora)
    )

    # ============================================================
    # 10. CONTROL DE INCIDENCIAS
    # ============================================================

    incidencias = base[
        base["cambio_metodologico"] |
        base["brecha_confirmada"] |
        base["brecha_por_revisar"] |
        base["variacion_por_revisar"]
    ].copy()

    print("\nTRANSICIONES Y BRECHAS CONFIRMADAS:")

    display(
        base[
            base["cambio_metodologico"] |
            base["brecha_confirmada"]
        ][[
            "fecha",
            "pais",
            "indice_original",
            "cierre",
            "rendimiento_log",
            "rendimiento_log_preliminar"
        ]]
    )

    print("\nPRIMEROS RENDIMIENTOS SINCRONIZADOS:")

    display(matriz_comun.head(10))

    # ============================================================
    # 11. GUARDAR RESULTADOS
    # ============================================================

    SALIDA = (
        PRUEBAS /
        "base_regional_rendimientos_preliminar.csv"
    )

    base.to_csv(
        SALIDA,
        index=False,
        encoding="utf-8-sig"
    )

    resumen.to_csv(
        EVIDENCIAS / "control_rendimientos_regional.csv",
        encoding="utf-8-sig"
    )

    incidencias.to_csv(
        EVIDENCIAS / "incidencias_rendimientos.csv",
        index=False,
        encoding="utf-8-sig"
    )

    matriz_comun.to_csv(
        PRUEBAS / "rendimientos_sincronizados.csv",
        encoding="utf-8-sig"
    )

    matriz_comun_conservadora.to_csv(
        PRUEBAS / "rendimientos_sincronizados_conservadores.csv",
        encoding="utf-8-sig"
    )

    print("\nSHA-256 DE LA BASE PRELIMINAR:")

    print(
        hashlib.sha256(
            SALIDA.read_bytes()
        ).hexdigest()
    )

    print("\nPROCESAMIENTO FINALIZADO")
    print("Archivos guardados en Google Drive.")
    print("Datos originales sin modificaciones.")


# Notebook adjunto: celda 67 (numeración desde cero).
def corregir_colombia_2022():
    import requests
    import pandas as pd
    import numpy as np
    import hashlib

    from pathlib import Path
    from bs4 import BeautifulSoup
    from urllib.robotparser import RobotFileParser
    from datetime import datetime
    from zoneinfo import ZoneInfo

    # 1. Configuracion

    PROYECTO = RAIZ

    PRUEBAS = PROYECTO / "pruebas_fuentes"
    EVIDENCIAS = PROYECTO / "evidencias"

    CARPETA = PRUEBAS / "colombia/correccion_2022"

    CARPETA.mkdir(parents=True, exist_ok=True)
    EVIDENCIAS.mkdir(parents=True, exist_ok=True)

    BASE = "https://datosmacro.expansion.com"
    URL = BASE + "/bolsa/colombia?dr=2022-12"

    AGENTE = "InvestigacionFinanzasUNCP/1.0"


    # Reproducción local: sin consultas de red.
    # 3. Descargar cotizaciones

    archivo = CARPETA / "COLCAP_2022-12_original.html"

    if archivo.exists():

        contenido = archivo.read_bytes()
        print("HTML recuperado de Drive.")

    else:

        raise FileNotFoundError(archivo)

    sha_html = hashlib.sha256(contenido).hexdigest()

    # 4. Extraer tabla historica

    soup = BeautifulSoup(contenido, "html.parser")

    registros = []

    for tabla in soup.find_all("table"):

        encabezados = [
            th.get_text(strip=True).lower()
            for th in tabla.find_all("th")
        ]

        if "fecha" not in encabezados:
            continue

        if "puntos" not in encabezados:
            continue

        for fila in tabla.find_all("tr"):

            celdas = fila.find_all("td")

            if len(celdas) != 3:
                continue

            valores = [
                celda.get_text(strip=True)
                for celda in celdas
            ]

            registros.append({
                "fecha_original": valores[0],
                "puntos_original": valores[1],
                "variacion_original": valores[2]
            })

    if not registros:
        raise RuntimeError("Tabla historica no encontrada.")

    alternativo = pd.DataFrame(registros)

    alternativo["fecha"] = pd.to_datetime(
        alternativo["fecha_original"],
        format="%d/%m/%Y",
        errors="coerce"
    )

    alternativo["cierre_datosmacro"] = pd.to_numeric(
        alternativo["puntos_original"]
        .str.replace(".", "", regex=False)
        .str.replace(",", ".", regex=False),
        errors="coerce"
    )

    alternativo["variacion_reportada_pct"] = pd.to_numeric(
        alternativo["variacion_original"]
        .str.replace("%", "", regex=False)
        .str.replace(",", ".", regex=False),
        errors="coerce"
    )

    alternativo = alternativo[
        alternativo["fecha"].between(
            "2022-12-01", "2022-12-31"
        )
    ].copy()

    if alternativo["fecha"].duplicated().any():
        raise RuntimeError("Fechas duplicadas.")

    if (
        ~np.isfinite(alternativo["cierre_datosmacro"])
        | (alternativo["cierre_datosmacro"] <= 0)
    ).any():
        raise RuntimeError("Cotizaciones invalidas.")

    # 5. Recuperar base regional

    base = pd.read_csv(
        PRUEBAS / "base_regional_revisada_v3.csv",
        parse_dates=["fecha"]
    )

    oficial = base[
        base["pais"].eq("Colombia")
        & base["fecha"].between(
            "2022-12-01", "2022-12-31"
        )
    ][["fecha", "cierre"]].copy()

    oficial = oficial.rename(columns={
        "cierre": "cierre_original"
    })

    # 6. Comparar ambas fuentes

    comparacion = oficial.merge(
        alternativo[[
            "fecha",
            "cierre_datosmacro",
            "variacion_reportada_pct"
        ]],
        on="fecha",
        how="outer",
        indicator=True,
        validate="one_to_one"
    )

    comparacion["diferencia"] = (
        comparacion["cierre_datosmacro"]
        - comparacion["cierre_original"]
    )

    comparacion["proporcion_original"] = (
        comparacion["cierre_original"]
        / comparacion["cierre_datosmacro"]
    )

    comparacion["coincide"] = (
        comparacion["_merge"].eq("both")
        & comparacion["diferencia"].abs().le(0.02)
    )

    # Identificar posibles errores de escala

    comparacion["error_escala_probable"] = (
        comparacion["_merge"].eq("both")
        & comparacion["proporcion_original"].between(
            0.08, 0.12
        )
        & comparacion["diferencia"].abs().gt(0.02)
    )

    correcciones = comparacion[
        comparacion["error_escala_probable"]
    ].copy()

    coincidentes = comparacion["coincide"].sum()

    print("\nCOMPARACION DE COTIZACIONES:")

    display(comparacion.sort_values("fecha"))

    print("Cierres coincidentes:", coincidentes)
    print("Posibles errores de escala:", len(correcciones))

    print("\nCOTIZACIONES PROPUESTAS PARA CORRECCION:")

    display(correcciones[[
        "fecha",
        "cierre_original",
        "cierre_datosmacro",
        "diferencia"
    ]])

    # Guardar evidencia antes de modificar la copia

    comparacion.to_csv(
        EVIDENCIAS / "comparacion_colcap_diciembre_2022.csv",
        index=False,
        encoding="utf-8-sig"
    )

    # 7. Validar anclas de comparacion

    anclas = [
        pd.Timestamp("2022-12-12"),
        pd.Timestamp("2022-12-22")
    ]

    for fecha in anclas:

        control = comparacion[
            comparacion["fecha"].eq(fecha)
        ]

        if len(control) != 1 or not control["coincide"].all():
            raise RuntimeError("Ancla de comparacion no valida.")

    otras_diferencias = comparacion[
        comparacion["_merge"].eq("both")
        & ~comparacion["coincide"]
        & ~comparacion["error_escala_probable"]
    ]

    if not otras_diferencias.empty:
        display(otras_diferencias)
        raise RuntimeError("Existen otras diferencias por revisar.")

    if correcciones.empty:
        raise RuntimeError("No se identificaron correcciones.")

    # 8. Aplicar correcciones a una copia

    regional = base.copy()

    regional["cierre_antes_correccion"] = regional["cierre"]
    regional["fuente_antes_correccion"] = regional["fuente"]
    regional["dato_corregido"] = False

    for _, fila in correcciones.iterrows():

        condicion = (
            regional["pais"].eq("Colombia")
            & regional["fecha"].eq(fila["fecha"])
        )

        if condicion.sum() != 1:
            raise RuntimeError("Registro ambiguo.")

        regional.loc[
            condicion, "cierre"
        ] = fila["cierre_datosmacro"]

        regional.loc[
            condicion, "fuente"
        ] = "Datosmacro - Expansion"

        regional.loc[
            condicion, "archivo_origen"
        ] = archivo.name

        regional.loc[
            condicion, "referencia_origen"
        ] = URL

        regional.loc[
            condicion, "dato_corregido"
        ] = True

        regional.loc[
            condicion, "registro_complementario"
        ] = True

    # 9. Verificar continuidad

    regional = regional.sort_values(
        ["pais", "fecha"]
    ).reset_index(drop=True)

    colombia = regional[
        regional["pais"].eq("Colombia")
    ].copy()

    colombia["cierre_previo"] = (
        colombia["cierre"].shift(1)
    )

    colombia["variacion_calculada_pct"] = (
        colombia["cierre"]
        / colombia["cierre_previo"] - 1
    ) * 100

    muestra = colombia[
        colombia["fecha"].between(
            "2022-12-12", "2022-12-23"
        )
    ].copy()

    muestra = muestra.merge(
        alternativo[[
            "fecha", "variacion_reportada_pct"
        ]],
        on="fecha",
        how="left",
        validate="one_to_one"
    )

    muestra["diferencia_variacion"] = (
        muestra["variacion_calculada_pct"]
        - muestra["variacion_reportada_pct"]
    )

    print("\nCONTROL DE RENDIMIENTOS CORREGIDOS:")

    display(muestra[[
        "fecha",
        "cierre_antes_correccion",
        "cierre",
        "variacion_calculada_pct",
        "variacion_reportada_pct",
        "diferencia_variacion",
        "dato_corregido"
    ]])

    if (
        muestra["diferencia_variacion"].isna().any()
        or muestra["diferencia_variacion"].abs().gt(0.02).any()
    ):
        raise RuntimeError("Revisar continuidad de rendimientos.")

    if regional.duplicated(["pais", "fecha"]).any():
        raise RuntimeError("Existen duplicados.")

    assert len(regional) == len(base)

    # 10. Guardar resultados

    SALIDA = PRUEBAS / "base_regional_revisada_v4.csv"

    regional.to_csv(
        SALIDA,
        index=False,
        encoding="utf-8-sig"
    )

    correcciones["fuente_correctiva"] = URL
    correcciones["sha256_html"] = sha_html

    correcciones["fecha_control"] = datetime.now(
        ZoneInfo("America/Lima")
    ).isoformat()

    correcciones.to_csv(
        EVIDENCIAS / "correcciones_colcap_2022.csv",
        index=False,
        encoding="utf-8-sig"
    )

    muestra.to_csv(
        EVIDENCIAS / "control_colcap_corregido_2022.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\n" + "=" * 60)
    print("CORRECCION PRELIMINAR FINALIZADA")
    print("=" * 60)

    print("Cotizaciones corregidas:", len(correcciones))
    print("Observaciones regionales:", len(regional))
    print("Observaciones eliminadas:", 0)
    print("Duplicados:", regional.duplicated(["pais", "fecha"]).sum())

    print("\nSHA-256:")
    print(hashlib.sha256(SALIDA.read_bytes()).hexdigest())

    print("\nBase guardada:", SALIDA)
    print("Datos originales sin modificaciones.")


# Notebook adjunto: celda 68, secciones 1–4 (numeración desde cero).
def recalcular_rendimientos():
    import pandas as pd
    import numpy as np
    import hashlib

    from pathlib import Path

    # ============================================================
    # 1. CONFIGURACION
    # ============================================================

    PROYECTO = RAIZ

    PRUEBAS = PROYECTO / "pruebas_fuentes"
    EVIDENCIAS = PROYECTO / "evidencias"
    TABLAS = PROYECTO / "salidas/tablas_revisadas"

    TABLAS.mkdir(parents=True, exist_ok=True)

    VENTANAS = [30, 60, 90, 252]

    # ============================================================
    # 2. RECUPERAR BASE CORREGIDA
    # ============================================================

    base = pd.read_csv(
        PRUEBAS / "base_regional_revisada_v4.csv",
        parse_dates=["fecha"]
    )

    base = base.sort_values(
        ["pais", "fecha"]
    ).reset_index(drop=True)

    assert len(base) == 13908
    assert not base.duplicated(["pais", "fecha"]).any()
    assert np.isfinite(base["cierre"]).all()
    assert (base["cierre"] > 0).all()

    print("Observaciones recuperadas:", len(base))
    print("Cotizaciones corregidas:", base["dato_corregido"].sum())

    # ============================================================
    # 3. RECUPERAR CONTROLES ANTERIORES
    # ============================================================

    anterior = pd.read_csv(
        PRUEBAS /
        "base_regional_rendimientos_preliminar.csv",
        parse_dates=["fecha"]
    )

    controles = [
        "pais",
        "fecha",
        "cambio_metodologico",
        "brecha_confirmada",
        "variacion_reportada_pct"
    ]

    base = base.merge(
        anterior[controles],
        on=["pais", "fecha"],
        how="left",
        validate="one_to_one"
    )

    # ============================================================
    # 4. RECALCULAR RENDIMIENTOS
    # ============================================================

    base["cierre_previo"] = (
        base.groupby("pais")["cierre"].shift(1)
    )

    base["fecha_previa"] = (
        base.groupby("pais")["fecha"].shift(1)
    )

    base["dias_entre_cierres"] = (
        base["fecha"] - base["fecha_previa"]
    ).dt.days

    base["rendimiento_simple_pct"] = (
        base["cierre"] / base["cierre_previo"] - 1
    ) * 100

    base["rendimiento_log"] = np.log(
        base["cierre"] / base["cierre_previo"]
    )

    base["brecha_por_revisar"] = (
        base["dias_entre_cierres"] > 4
    )

    base["diferencia_variacion_pct"] = (
        base["rendimiento_simple_pct"] -
        base["variacion_reportada_pct"]
    )

    base["variacion_por_revisar"] = (
        base["diferencia_variacion_pct"].abs() > 0.02
    )

    base["rendimiento_preliminar_valido"] = (
        np.isfinite(base["rendimiento_log"]) &
        ~base["cambio_metodologico"] &
        ~base["brecha_confirmada"]
    )

    base["rendimiento_conservador_valido"] = (
        base["rendimiento_preliminar_valido"] &
        ~base["brecha_por_revisar"] &
        ~base["variacion_por_revisar"]
    )

    base["rendimiento_log_preliminar"] = (
        base["rendimiento_log"].where(
            base["rendimiento_preliminar_valido"]
        )
    )

    base["rendimiento_log_conservador"] = (
        base["rendimiento_log"].where(
            base["rendimiento_conservador_valido"]
        )
    )

    # ============================================================

    base.to_csv(PRUEBAS / "base_regional_rendimientos_revisada.csv", index=False, encoding="utf-8-sig")


# Notebook adjunto: celda 71 (numeración desde cero).
def auditoria_fuentes():
    import pandas as pd
    import numpy as np
    import xlrd
    import hashlib

    from pathlib import Path

    # 1. CONFIGURACION

    PROYECTO = RAIZ

    PRUEBAS = PROYECTO / "pruebas_fuentes"
    EVIDENCIAS = PROYECTO / "evidencias"

    EVIDENCIAS.mkdir(parents=True, exist_ok=True)

    # 2. AUDITORIA DEL EXCEL ORIGINAL DE COLOMBIA

    archivo = (
        PRUEBAS /
        "colombia/inddiarios_original.xls"
    )

    libro = xlrd.open_workbook(str(archivo))

    hoja = libro.sheet_by_name("Español-2022")

    filas = [
        i for i in range(hoja.nrows)
        if "COLCAP" in str(
            hoja.cell_value(i, 0)
        ).upper()
    ]

    if len(filas) != 1:
        raise RuntimeError(
            "Revisar la identificacion de la fila COLCAP."
        )

    fila = filas[0]

    registros = []

    for columna in range(1, hoja.ncols):

        celda_fecha = hoja.cell(0, columna)

        try:

            if celda_fecha.ctype == xlrd.XL_CELL_DATE:

                fecha = pd.Timestamp(
                    xlrd.xldate_as_datetime(
                        celda_fecha.value,
                        libro.datemode
                    )
                )

            elif isinstance(celda_fecha.value, (int, float)):

                if not 40000 <= celda_fecha.value <= 50000:
                    continue

                fecha = pd.Timestamp(
                    xlrd.xldate_as_datetime(
                        celda_fecha.value,
                        libro.datemode
                    )
                )

            else:

                fecha = pd.to_datetime(
                    celda_fecha.value,
                    dayfirst=True,
                    errors="coerce"
                )

        except (ValueError, TypeError, OverflowError):
            continue

        if pd.isna(fecha):
            continue

        if not (
            pd.Timestamp("2022-12-12")
            <= fecha
            <= pd.Timestamp("2022-12-23")
        ):
            continue

        celda = hoja.cell(fila, columna)

        registros.append({
            "fecha": fecha,
            "hoja": hoja.name,
            "fila_excel": fila + 1,
            "columna_excel": columna + 1,
            "valor_original_excel": celda.value,
            "tipo_celda": celda.ctype,
            "sha256_excel": hashlib.sha256(
                archivo.read_bytes()
            ).hexdigest()
        })

    if not registros:
        raise RuntimeError(
            "No se encontraron las fechas en el Excel."
        )

    auditoria_colombia = pd.DataFrame(registros)

    base = pd.read_csv(
        PRUEBAS / "base_regional_revisada_v4.csv",
        parse_dates=["fecha"]
    )

    colombia = base[
        base["pais"].eq("Colombia")
    ][[
        "fecha",
        "cierre_antes_correccion",
        "cierre",
        "dato_corregido"
    ]]

    auditoria_colombia = auditoria_colombia.merge(
        colombia,
        on="fecha",
        how="left",
        validate="one_to_one"
    )

    auditoria_colombia["valor_numerico_excel"] = (
        pd.to_numeric(
            auditoria_colombia["valor_original_excel"],
            errors="coerce"
        )
    )

    auditoria_colombia["coincide_con_extraccion"] = (
        auditoria_colombia["valor_numerico_excel"]
        .sub(
            auditoria_colombia["cierre_antes_correccion"]
        ).abs().le(0.02)
    )

    print("=" * 65)
    print("AUDITORIA DEL EXCEL ORIGINAL - COLOMBIA")
    print("=" * 65)

    display(auditoria_colombia[[
        "fecha",
        "fila_excel",
        "columna_excel",
        "valor_original_excel",
        "cierre_antes_correccion",
        "cierre",
        "coincide_con_extraccion",
        "dato_corregido"
    ]])

    print(
        "Errores corregidos presentes en el Excel:",
        (
            auditoria_colombia["dato_corregido"]
            & auditoria_colombia["coincide_con_extraccion"]
        ).sum()
    )

    # 3. RECUPERAR RENDIMIENTOS DE PERU

    regional = pd.read_csv(
        PRUEBAS /
        "base_regional_rendimientos_revisada.csv",
        parse_dates=["fecha", "fecha_previa"]
    )

    peru = regional[
        regional["pais"].eq("Peru")
    ].copy()

    oficial = pd.read_csv(
        PRUEBAS /
        "peru/peru_preliminar_2012_2025.csv",
        parse_dates=["fecha_consultada"]
    )

    oficial = oficial.rename(columns={
        "fecha_consultada": "fecha",
        "anterior": "cierre_anterior_smv",
        "maxima": "maxima_smv",
        "minima": "minima_smv"
    })

    peru = peru.merge(
        oficial[[
            "fecha",
            "cierre_anterior_smv",
            "maxima_smv",
            "minima_smv"
        ]],
        on="fecha",
        how="left",
        validate="one_to_one"
    )

    # 4. COMPARAR DIFERENTES REFERENCIAS

    anterior_smv = peru["cierre_anterior_smv"].where(
        peru["cierre_anterior_smv"] > 0
    )

    peru["variacion_segun_anterior_smv"] = (
        peru["cierre"] / anterior_smv - 1
    ) * 100

    peru["diferencia_segun_anterior_smv"] = (
        peru["variacion_segun_anterior_smv"]
        - peru["variacion_reportada_pct"]
    )

    peru["coincide_anterior_smv"] = (
        peru["diferencia_segun_anterior_smv"]
        .abs().le(0.02)
    )

    peru["cierre_fuera_de_rango"] = (
        peru["cierre"].gt(peru["maxima_smv"] + 0.02)
        | peru["cierre"].lt(peru["minima_smv"] - 0.02)
        | peru["maxima_smv"].lt(peru["minima_smv"])
    )

    # 5. IDENTIFICAR DIAS LABORABLES INTERMEDIOS
    # No equivale necesariamente a sesiones bursatiles.

    peru["dias_laborables_intermedios"] = [
        np.busday_count(
            inicio.date(),
            fin.date()
        ) - int(inicio.weekday() < 5)
        if pd.notna(inicio)
        else np.nan
        for inicio, fin in zip(
            peru["fecha_previa"],
            peru["fecha"]
        )
    ]

    # 6. CLASIFICAR DIFERENCIAS DE VARIACION

    diferencias = peru[
        peru["variacion_por_revisar"]
    ].copy()

    condiciones = [
        diferencias["cambio_metodologico"],
        diferencias["brecha_confirmada"],
        diferencias["cierre_fuera_de_rango"],
        diferencias["coincide_anterior_smv"],
        diferencias["dias_laborables_intermedios"].gt(0)
    ]

    categorias = [
        "Transicion metodologica",
        "Brecha confirmada",
        "Inconsistencia en rango de precios",
        "Coincide con anterior informado por SMV",
        "Posible ausencia de sesion o feriado"
    ]

    diferencias["clasificacion_preliminar"] = np.select(
        condiciones,
        categorias,
        default="Diferencia sin explicar"
    )

    diferencias["diferencia_absoluta_pp"] = (
        diferencias["diferencia_variacion_pct"].abs()
    )

    resumen = diferencias.groupby(
        "clasificacion_preliminar"
    ).size().reset_index(
        name="observaciones"
    )

    print("\n" + "=" * 65)
    print("AUDITORIA DE INCONSISTENCIAS - PERU")
    print("=" * 65)

    print("Diferencias detectadas:", len(diferencias))

    display(resumen)

    print("\nLAS 15 MAYORES DIFERENCIAS:")

    display(
        diferencias.nlargest(
            15,
            "diferencia_absoluta_pp"
        )[[
            "fecha",
            "cierre_previo",
            "cierre_anterior_smv",
            "cierre",
            "variacion_reportada_pct",
            "rendimiento_simple_pct",
            "diferencia_absoluta_pp",
            "clasificacion_preliminar"
        ]]
    )

    # 7. GUARDAR EVIDENCIAS

    archivos = {
        "auditoria_excel_original_colombia.csv":
            auditoria_colombia,
        "auditoria_inconsistencias_peru.csv":
            diferencias,
        "clasificacion_inconsistencias_peru.csv":
            resumen
    }

    for nombre, tabla in archivos.items():

        tabla.to_csv(
            EVIDENCIAS / nombre,
            index=False,
            encoding="utf-8-sig"
        )

        print("Guardado:", nombre)

    print("\nAUDITORIA FINALIZADA")
    print("No se realizaron nuevas descargas.")
    print("No se modificaron las cotizaciones.")


# Notebook adjunto: celda 72 (numeración desde cero).
def contraste_peru():
    import pandas as pd
    import numpy as np
    import requests
    import hashlib
    import time

    from pathlib import Path
    from bs4 import BeautifulSoup
    from urllib.robotparser import RobotFileParser
    from datetime import datetime
    from zoneinfo import ZoneInfo

    # 1. CONFIGURACION

    PROYECTO = RAIZ

    PRUEBAS = PROYECTO / "pruebas_fuentes"
    EVIDENCIAS = PROYECTO / "evidencias"
    CARPETA = PRUEBAS / "peru/datosmacro"

    CARPETA.mkdir(parents=True, exist_ok=True)

    BASE = "https://datosmacro.expansion.com"
    AGENTE = "InvestigacionFinanzasUNCP/1.0"

    # 2. IDENTIFICAR LAS MAYORES DIFERENCIAS

    auditoria = pd.read_csv(
        EVIDENCIAS / "auditoria_inconsistencias_peru.csv",
        parse_dates=["fecha", "fecha_previa"]
    )

    objetivos = auditoria.nlargest(
        15, "diferencia_absoluta_pp"
    ).copy()

    fechas = pd.concat([
        objetivos["fecha"],
        objetivos["fecha_previa"]
    ]).dropna()

    periodos = sorted(
        fechas.dt.strftime("%Y-%m").unique()
    )

    print("Diferencias seleccionadas:", len(objetivos))
    print("Meses por verificar:", len(periodos))
    print("Periodos:", periodos)

    # Reproducción local: sin consultas de red.
    # 4. RECUPERAR COTIZACIONES MENSUALES

    registros = []
    control = []

    for periodo in periodos:

        url = BASE + f"/bolsa/peru?dr={periodo}"
        archivo = CARPETA / f"PERU_{periodo}.html"

        evidencia = {
            "periodo": periodo,
            "url": url,
            "fecha_control": datetime.now(
                ZoneInfo("America/Lima")
            ).isoformat()
        }

        detener = False

        try:


            if archivo.exists():

                contenido = archivo.read_bytes()
                evidencia["estado"] = "Archivo existente"

            else:

                raise FileNotFoundError(archivo)

            evidencia["sha256"] = hashlib.sha256(
                contenido
            ).hexdigest()

            soup = BeautifulSoup(
                contenido, "html.parser"
            )

            parcial = []

            for tabla in soup.find_all("table"):

                encabezados = [
                    th.get_text(strip=True).lower()
                    for th in tabla.find_all("th")
                ]

                if not {"fecha", "puntos"}.issubset(
                    encabezados
                ):
                    continue

                for fila in tabla.find_all("tr"):

                    celdas = fila.find_all("td")

                    if len(celdas) != 3:
                        continue

                    valores = [
                        c.get_text(strip=True)
                        for c in celdas
                    ]

                    fecha = pd.to_datetime(
                        valores[0],
                        format="%d/%m/%Y",
                        errors="coerce"
                    )

                    if pd.isna(fecha):
                        continue

                    if fecha.strftime("%Y-%m") != periodo:
                        continue

                    cierre = pd.to_numeric(
                        valores[1]
                        .replace(".", "")
                        .replace(",", "."),
                        errors="coerce"
                    )

                    if pd.isna(cierre) or cierre <= 0:
                        continue

                    parcial.append({
                        "fecha": fecha,
                        "cierre_datosmacro": cierre,
                        "archivo_origen": archivo.name,
                        "url": url
                    })

            registros.extend(parcial)

            evidencia["registros"] = len(parcial)

            if not parcial:
                evidencia["estado"] = "Sin tabla historica"

            print(periodo, "|", len(parcial), "registros")

        except Exception as error:

            evidencia["estado"] = "Incidencia"
            evidencia["error"] = str(error)

            print(periodo, "|", str(error))

            detener = True

        control.append(evidencia)

        pd.DataFrame(control).to_csv(
            EVIDENCIAS / "log_contraste_final_peru.csv",
            index=False,
            encoding="utf-8-sig"
        )

        if detener:
            print("Consultas detenidas por incidencia.")
            break

    # 5. VALIDAR DATOS RECUPERADOS

    alternativo = pd.DataFrame(
        registros,
        columns=[
            "fecha",
            "cierre_datosmacro",
            "archivo_origen",
            "url"
        ]
    )

    alternativo["fecha"] = pd.to_datetime(
        alternativo["fecha"]
    )

    conflictos = alternativo.groupby("fecha")[
        "cierre_datosmacro"
    ].nunique()

    if conflictos.gt(1).any():
        raise RuntimeError(
            "Existen cotizaciones alternativas contradictorias."
        )

    alternativo = alternativo.drop_duplicates(
        subset=["fecha"]
    ).sort_values("fecha")

    # 6. CONTRASTAR LOS CIERRES

    resultado = objetivos.merge(
        alternativo[["fecha", "cierre_datosmacro"]],
        on="fecha",
        how="left",
        validate="many_to_one"
    )

    previos = alternativo[
        ["fecha", "cierre_datosmacro"]
    ].rename(columns={
        "fecha": "fecha_previa",
        "cierre_datosmacro": "cierre_previo_datosmacro"
    })

    resultado = resultado.merge(
        previos,
        on="fecha_previa",
        how="left",
        validate="many_to_one"
    )

    resultado["diferencia_cierre_actual"] = (
        resultado["cierre_datosmacro"]
        - resultado["cierre"]
    )

    resultado["diferencia_cierre_previo"] = (
        resultado["cierre_previo_datosmacro"]
        - resultado["cierre_previo"]
    )

    resultado["variacion_segun_datosmacro"] = (
        resultado["cierre_datosmacro"]
        / resultado["cierre_previo_datosmacro"] - 1
    ) * 100

    resultado["diferencia_variacion_alternativa"] = (
        resultado["variacion_segun_datosmacro"]
        - resultado["variacion_reportada_pct"]
    )

    actual = resultado[
        "diferencia_cierre_actual"
    ].abs().le(0.02)

    previo = resultado[
        "diferencia_cierre_previo"
    ].abs().le(0.02)

    sin_datos = (
        resultado["cierre_datosmacro"].isna()
        | resultado["cierre_previo_datosmacro"].isna()
    )

    resultado["diagnostico"] = np.select(
        [
            sin_datos,
            actual & previo,
            actual & ~previo,
            ~actual & previo
        ],
        [
            "Contraste incompleto",
            "Ambos cierres coinciden",
            "Diferencia en cierre previo",
            "Diferencia en cierre actual"
        ],
        default="Ambos cierres diferentes"
    )

    # 7. VALIDAR COINCIDENCIA POR MES

    base = pd.read_csv(
        PRUEBAS / "base_regional_revisada_v4.csv",
        parse_dates=["fecha"]
    )

    peru = base.loc[
        base["pais"].eq("Peru"),
        ["fecha", "cierre", "indice_original", "fuente"]
    ]

    comparacion = peru.merge(
        alternativo,
        on="fecha",
        how="inner",
        validate="one_to_one"
    )

    comparacion["periodo"] = (
        comparacion["fecha"].dt.strftime("%Y-%m")
    )

    comparacion["coincide"] = (
        comparacion["cierre"]
        .sub(comparacion["cierre_datosmacro"])
        .abs().le(0.02)
    )

    resumen_mensual = comparacion.groupby(
        "periodo"
    ).agg(
        comparados=("coincide", "size"),
        coincidentes=("coincide", "sum")
    ).reset_index()

    resumen_mensual["coincidencia_pct"] = (
        resumen_mensual["coincidentes"]
        / resumen_mensual["comparados"] * 100
    )

    # 8. MOSTRAR RESULTADOS

    print("\n" + "=" * 65)
    print("CONTRASTE FINAL DE COTIZACIONES DE PERU")
    print("=" * 65)

    print("\nCOINCIDENCIA POR MES:")

    display(resumen_mensual.round(4))

    print("\nDIAGNOSTICO DE LAS 15 MAYORES DIFERENCIAS:")

    display(resultado[[
        "fecha",
        "fecha_previa",
        "cierre",
        "cierre_datosmacro",
        "cierre_previo",
        "cierre_previo_datosmacro",
        "diagnostico"
    ]])

    print("\nCONTROL DE VARIACIONES:")

    display(resultado[[
        "fecha",
        "variacion_reportada_pct",
        "rendimiento_simple_pct",
        "variacion_segun_datosmacro",
        "diferencia_variacion_alternativa"
    ]].round(6))

    print("\nRESUMEN DEL DIAGNOSTICO:")

    display(
        resultado["diagnostico"].value_counts()
    )

    # 9. GUARDAR EVIDENCIAS

    archivos = {
        "contraste_final_peru.csv": resultado,
        "coincidencia_mensual_peru.csv": resumen_mensual,
        "comparacion_mensual_detallada_peru.csv": comparacion
    }

    for nombre, tabla in archivos.items():

        tabla.to_csv(
            EVIDENCIAS / nombre,
            index=False,
            encoding="utf-8-sig"
        )

        print("Guardado:", nombre)

    alternativo.to_csv(
        CARPETA / "cotizaciones_contraste_final.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nCONTRASTE FINALIZADO")
    print("No se modificaron las cotizaciones.")


# Notebook adjunto: celda 73, secciones 1–5 (numeración desde cero).
def clasificar_muestra_robusta():
    import pandas as pd
    import numpy as np
    import hashlib

    from pathlib import Path

    # 1. CONFIGURACION

    PROYECTO = RAIZ

    PRUEBAS = PROYECTO / "pruebas_fuentes"
    EVIDENCIAS = PROYECTO / "evidencias"
    TABLAS = PROYECTO / "salidas/tablas_revisadas"

    TABLAS.mkdir(parents=True, exist_ok=True)

    PAISES = ["Peru", "Chile", "Colombia", "Mexico"]

    # 2. RECUPERAR BASE Y EVIDENCIAS

    base = pd.read_csv(
        PRUEBAS / "base_regional_rendimientos_revisada.csv",
        parse_dates=["fecha", "fecha_previa"]
    )

    comparacion = pd.read_csv(
        EVIDENCIAS / "comparacion_mensual_detallada_peru.csv",
        parse_dates=["fecha"]
    )

    alternativo = pd.read_csv(
        PRUEBAS /
        "peru/datosmacro/cotizaciones_contraste_final.csv",
        parse_dates=["fecha"]
    )

    assert len(base) == 13908
    assert not base.duplicated(["pais", "fecha"]).any()

    base = base.sort_values(
        ["pais", "fecha"]
    ).reset_index(drop=True)

    # 3. IDENTIFICAR CIERRES DISCREPANTES

    diferencias = comparacion[
        comparacion["cierre"]
        .sub(comparacion["cierre_datosmacro"])
        .abs().gt(0.02)
    ].copy()

    fechas_discrepantes = set(
        diferencias["fecha"]
    )

    peru = base["pais"].eq("Peru")

    # Un cierre discrepante afecta tanto al
    # rendimiento actual como al siguiente.

    base["cierre_discrepante"] = (
        peru &
        base["fecha"].isin(fechas_discrepantes)
    )

    base["cierre_previo_discrepante"] = (
        peru &
        base["fecha_previa"].isin(fechas_discrepantes)
    )

    # 4. IDENTIFICAR POSIBLES SESIONES FALTANTES

    fechas_peru = set(
        base.loc[peru, "fecha"]
    )

    ausencias = sorted(
        set(alternativo["fecha"]) - fechas_peru
    )

    base["posible_sesion_faltante"] = False

    for fecha in ausencias:

        condicion = (
            peru &
            base["fecha_previa"].lt(fecha) &
            base["fecha"].gt(fecha)
        )

        base.loc[
            condicion,
            "posible_sesion_faltante"
        ] = True

    print("=" * 65)
    print("CONTROL DE INCIDENCIAS ADICIONALES")
    print("=" * 65)

    print(
        "Cierres discrepantes:",
        len(fechas_discrepantes)
    )

    print(
        "Fechas alternativas ausentes en Peru:",
        len(ausencias)
    )

    display(
        pd.DataFrame({"fecha_ausente": ausencias})
    )

    # 5. CONSTRUIR MUESTRA ROBUSTA

    base["incidencia_contraste"] = (
        base["cierre_discrepante"] |
        base["cierre_previo_discrepante"] |
        base["posible_sesion_faltante"]
    )

    base["rendimiento_log_robusto"] = (
        base["rendimiento_log_conservador"]
        .where(~base["incidencia_contraste"])
    )

    muestras = {
        "General": "rendimiento_log_preliminar",
        "Conservadora": "rendimiento_log_conservador",
        "Robusta": "rendimiento_log_robusto"
    }

    resumen = base.groupby("pais").agg(
        observaciones=("cierre", "size"),
        general=("rendimiento_log_preliminar", "count"),
        conservadora=("rendimiento_log_conservador", "count"),
        robusta=("rendimiento_log_robusto", "count")
    )

    print("\nCOBERTURA POR MUESTRA:")

    display(resumen)


    base.to_csv(PRUEBAS / "base_regional_rendimientos_v5.csv", index=False, encoding="utf-8-sig")


# Notebook adjunto: celda 74 (numeración desde cero).
def exportar_base_procesada():
    import pandas as pd
    import numpy as np
    import hashlib
    import json

    from pathlib import Path
    from datetime import datetime
    from zoneinfo import ZoneInfo

    # ============================================================
    # 1. CONFIGURACION
    # ============================================================

    PROYECTO = RAIZ

    PRUEBAS = PROYECTO / "pruebas_fuentes"
    PROCESADOS = PROYECTO / "datos_procesados"
    EVIDENCIAS = PROYECTO / "evidencias"
    DOCUMENTACION = PROYECTO / "documentacion"

    for carpeta in [
        PROCESADOS,
        EVIDENCIAS,
        DOCUMENTACION
    ]:
        carpeta.mkdir(parents=True, exist_ok=True)

    FECHA_INICIO = "2012-01-01"
    FECHA_CORTE = "2025-12-31"

    MATRICULA = "2024200503I"

    # ============================================================
    # 2. RECUPERAR BASE AUDITADA
    # ============================================================

    ORIGEN = (
        PRUEBAS /
        "base_regional_rendimientos_v5.csv"
    )

    base = pd.read_csv(
        ORIGEN,
        parse_dates=["fecha", "fecha_previa"]
    )

    base = base.sort_values(
        ["pais", "fecha"]
    ).reset_index(drop=True)

    assert len(base) == 13908
    assert base["pais"].nunique() == 4
    assert not base.duplicated(["pais", "fecha"]).any()
    assert np.isfinite(base["cierre"]).all()
    assert (base["cierre"] > 0).all()

    assert base["fecha"].between(
        FECHA_INICIO,
        FECHA_CORTE
    ).all()

    # ============================================================
    # 3. INCORPORAR VARIABLES TEMPORALES
    # ============================================================

    base["anio"] = base["fecha"].dt.year
    base["mes"] = base["fecha"].dt.month
    base["trimestre"] = base["fecha"].dt.quarter

    # Separar segmentos metodologicos

    base["segmento_metodologico"] = (
        base.groupby("pais")[
            "cambio_metodologico"
        ].cumsum() + 1
    ).astype(int)

    # ============================================================
    # 4. VARIABLES FINANCIERAS
    # ============================================================

    muestras = {
        "general": "rendimiento_log_preliminar",
        "conservadora": "rendimiento_log_conservador",
        "robusta": "rendimiento_log_robusto"
    }

    for muestra, variable in muestras.items():

        base[f"rendimiento_simple_{muestra}_pct"] = (
            np.expm1(base[variable]) * 100
        )

        base[f"valido_{muestra}"] = (
            base[variable].notna()
        )

        base[f"volatilidad_60_{muestra}_pct"] = np.nan

        base[f"media_log_60_{muestra}_pct"] = np.nan

        # Calcular sobre las ultimas 60 observaciones
        # validas dentro de cada segmento metodologico.

        for _, grupo in base.groupby([
            "pais",
            "segmento_metodologico"
        ]):

            r = grupo[variable].dropna()

            volatilidad = r.rolling(
                60,
                min_periods=60
            ).std() * 100

            media = r.rolling(
                60,
                min_periods=60
            ).mean() * 100

            base.loc[
                r.index,
                f"volatilidad_60_{muestra}_pct"
            ] = volatilidad

            base.loc[
                r.index,
                f"media_log_60_{muestra}_pct"
            ] = media

    # ============================================================
    # 5. INDICE NORMALIZADO POR SEGMENTO
    # ============================================================

    # Evitar unir automaticamente indices
    # con metodologias diferentes.

    cierre_inicial = base.groupby([
        "pais",
        "segmento_metodologico"
    ])["cierre"].transform("first")

    base["indice_base100_segmento"] = (
        base["cierre"] / cierre_inicial * 100
    )

    # ============================================================
    # 6. ESTADO DE CALIDAD
    # ============================================================

    base["estado_calidad"] = np.select(
        [
            ~base["valido_general"],
            ~base["valido_conservadora"],
            ~base["valido_robusta"]
        ],
        [
            "Excluido del analisis general",
            "Solo muestra general",
            "General y conservadora"
        ],
        default="Incluido en las tres muestras"
    )

    # ============================================================
    # 7. ORGANIZAR COLUMNAS
    # ============================================================

    principales = [
        "fecha",
        "pais",
        "indice_original",
        "moneda",
        "cierre",
        "cierre_previo",
        "rendimiento_log_preliminar",
        "rendimiento_log_conservador",
        "rendimiento_log_robusto",
        "rendimiento_simple_general_pct",
        "rendimiento_simple_conservadora_pct",
        "rendimiento_simple_robusta_pct",
        "volatilidad_60_general_pct",
        "volatilidad_60_conservadora_pct",
        "volatilidad_60_robusta_pct",
        "indice_base100_segmento",
        "segmento_metodologico",
        "anio",
        "mes",
        "trimestre",
        "fuente",
        "archivo_origen",
        "estado_calidad"
    ]

    restantes = [
        columna for columna in base.columns
        if columna not in principales
    ]

    base = base[principales + restantes]

    # ============================================================
    # 8. VALIDACION FINAL
    # ============================================================

    resumen = base.groupby("pais").agg(
        observaciones=("cierre", "size"),
        fecha_inicial=("fecha", "min"),
        fecha_final=("fecha", "max"),
        rendimientos_general=("valido_general", "sum"),
        rendimientos_conservadora=(
            "valido_conservadora", "sum"
        ),
        rendimientos_robusta=("valido_robusta", "sum")
    )

    assert base["valido_robusta"].sum() == 13466

    assert not (
        base["valido_robusta"]
        & ~base["valido_conservadora"]
    ).any()

    assert not (
        base["valido_conservadora"]
        & ~base["valido_general"]
    ).any()

    print("=" * 65)
    print("BASE DE DATOS PROCESADA")
    print("=" * 65)

    display(resumen)

    print("\nVARIABLES DE LA BASE:")

    for numero, columna in enumerate(
        base.columns, start=1
    ):
        print(numero, columna)

    print("\nESTADO DE CALIDAD:")

    display(
        base.groupby([
            "pais",
            "estado_calidad"
        ]).size().unstack(fill_value=0)
    )

    # ============================================================
    # 9. EXPORTAR BASE PROCESADA
    # ============================================================

    SALIDA = (
        PROCESADOS /
        f"datos_procesados_{MATRICULA}.csv"
    )

    base.to_csv(
        SALIDA,
        index=False,
        encoding="utf-8-sig",
        date_format="%Y-%m-%d"
    )

    sha256 = hashlib.sha256(
        SALIDA.read_bytes()
    ).hexdigest()

    resumen.to_csv(
        EVIDENCIAS / "resumen_base_procesada.csv",
        encoding="utf-8-sig"
    )

    # ============================================================
    # 10. GENERAR METADATOS
    # ============================================================

    metadatos = {
        "tema": "S12",
        "matricula": MATRICULA,
        "fecha_inicio": FECHA_INICIO,
        "fecha_corte": FECHA_CORTE,
        "fecha_procesamiento": datetime.now(
            ZoneInfo("America/Lima")
        ).isoformat(),
        "observaciones": int(len(base)),
        "variables": int(len(base.columns)),
        "mercados": int(base["pais"].nunique()),
        "duplicados": int(
            base.duplicated(["pais", "fecha"]).sum()
        ),
        "rendimientos_general": int(
            base["valido_general"].sum()
        ),
        "rendimientos_conservadora": int(
            base["valido_conservadora"].sum()
        ),
        "rendimientos_robusta": int(
            base["valido_robusta"].sum()
        ),
        "archivo": SALIDA.name,
        "sha256": sha256,
        "archivo_origen": ORIGEN.name,
        "sha256_origen": hashlib.sha256(
            ORIGEN.read_bytes()
        ).hexdigest(),
        "estado": "Base procesada para analisis en moneda local",
        "limitaciones": [
            "Comparabilidad parcial de metodologias de indices",
            "Indices de precios y de retorno total",
            "Sin conversion a moneda comun",
            "Calendarios bursatiles no certificados completamente",
            "Discrepancias de Peru tratadas mediante sensibilidad",
            "Permisos de fuentes complementarias pendientes"
        ]
    }

    with open(
        DOCUMENTACION / "metadatos_base_procesada.json",
        "w",
        encoding="utf-8"
    ) as archivo:

        json.dump(
            metadatos,
            archivo,
            indent=4,
            ensure_ascii=False
        )

    # ============================================================
    # 11. MOSTRAR RESULTADOS
    # ============================================================

    print("\n" + "=" * 65)
    print("EXPORTACION FINALIZADA")
    print("=" * 65)

    print("Observaciones:", len(base))
    print("Variables:", len(base.columns))
    print("Duplicados:", metadatos["duplicados"])
    print("Mercados:", metadatos["mercados"])

    print("\nSHA-256:")
    print(sha256)

    print("\nArchivo:", SALIDA)
    print("Metadatos guardados.")
    print("Datos originales sin modificaciones.")

    display(base[principales].head())


if __name__ == "__main__":
    args = argumentos(False)
    RAIZ = args.raiz.expanduser().resolve()
    ejecutar([comprobar_originales, validar_peru, continuidad_peru, validar_variaciones_peru, extraer_excel_colombia, contrastar_colombia_2013, extraer_colombia_2012, consolidar_colombia, validar_chile, consolidar_region, revisar_fechas_criticas, recuperar_peru, integrar_peru, integrar_colombia_2012, resolver_octubre, rendimientos_antes_correccion, corregir_colombia_2022, recalcular_rendimientos, auditoria_fuentes, contraste_peru, clasificar_muestra_robusta, exportar_base_procesada])
