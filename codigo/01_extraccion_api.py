# Huaroc Cardenas Jordan Jose
# Matrícula: 2024200503I
# Tema S12: Correlación dinámica entre el mercado peruano y los mercados de la Alianza del Pacífico
# Fecha de extracción: según log original por consulta; contraste 2026-11-30; nueva ejecución registrada en hora de Lima.
"""Extracción API SMV y Yahoo Finance (yfinance). Sin red por defecto."""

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


# Notebook: celda 42.
def extraer_peru():

    import pandas as pd
    carpeta = RAIZ / 'datos_crudos/peru'
    fechas = pd.bdate_range('2012-01-01', '2025-12-31')
    faltan = [f for f in fechas if not (carpeta / f'{f:%Y-%m-%d}.json').exists()]
    if not faltan:
        print('JSON originales existentes:', len(fechas))
        return
    if not args.descargar:
        raise FileNotFoundError(f'Faltan {len(faltan)} JSON. Copie los originales o use --descargar si está autorizado.')
    # Huaroc Cardenas Jordan Jose
    # Matrícula: 2024200503I
    # Tema S12: Correlación dinámica - Alianza del Pacífico
    # Fecha de extracción: registrada automáticamente

    import requests
    import pandas as pd
    import time
    import json
    import hashlib
    import csv

    from pathlib import Path
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from urllib.robotparser import RobotFileParser
    from tqdm.auto import tqdm

    # ==========================================
    # 1. CONFIGURACIÓN GENERAL
    # ==========================================

    PROYECTO = RAIZ

    FECHA_INICIO = "2012-01-01"
    FECHA_CORTE = "2025-12-31"

    TAMANO_BLOQUE = 100
    MAX_FECHAS_EJECUCION = 3653

    PAUSA_SEGUNDOS = 5
    PAUSA_ENTRE_BLOQUES = 60

    BASE = "https://mvnet.smv.gob.pe"

    ENDPOINT = (
        BASE + "/SMV.OData.Api/api/valores/Indices"
    )

    CODIGOS = {
        "IGBVL",
        "SPBLPGPT",
        "MXNUAMPEGEN"
    }

    headers = {
        "User-Agent": "InvestigacionFinanzasUNCP/1.0"
    }

    # ==========================================
    # 2. ALMACENAMIENTO PERMANENTE
    # ==========================================


    CARPETA = PROYECTO / "datos_crudos/peru"
    EVIDENCIAS = PROYECTO / "evidencias"

    CARPETA.mkdir(parents=True, exist_ok=True)
    EVIDENCIAS.mkdir(parents=True, exist_ok=True)

    LOG = EVIDENCIAS / "log_extraccion_peru.csv"

    def ahora():
        return datetime.now(
            ZoneInfo("America/Lima")
        ).isoformat()

    def registrar(evento):

        evento["fecha_extraccion"] = ahora()

        columnas = [
            "fecha_consultada",
            "url",
            "http",
            "codigo_respuesta",
            "registros_totales",
            "registros_indice_general",
            "sha256",
            "estado",
            "fecha_extraccion"
        ]

        nuevo = not LOG.exists() or LOG.stat().st_size == 0

        with open(LOG, "a", encoding="utf-8", newline="") as f:

            escritor = csv.DictWriter(
                f, fieldnames=columnas
            )

            if nuevo:
                escritor.writeheader()

            escritor.writerow(evento)

    def guardar_original(ruta, contenido):

        if ruta.exists():
            return

        temporal = ruta.with_suffix(".tmp")
        temporal.write_bytes(contenido)
        temporal.replace(ruta)

    # ==========================================
    # 3. RECUPERAR LA RESPUESTA DEL 05/04/2012
    # ==========================================

    evidencia = (
        EVIDENCIAS /
        "peru_2012-04-05_respuesta.json"
    )

    destino = CARPETA / "2012-04-05.json"

    if evidencia.exists() and not destino.exists():

        contenido = evidencia.read_bytes()
        datos = json.loads(contenido)

        if (
            str(datos.get("ResponseCode")) == "-2146233088"
            and str(datos.get("Message")) == "108"
            and datos.get("Resultado") is None
        ):

            guardar_original(destino, contenido)

            print(
                "Respuesta del 05/04/2012 recuperada."
            )
            print(
                "Sin datos; pendiente de revisión."
            )

    # ==========================================
    # 4. VERIFICAR REGLAS DE ACCESO
    # ==========================================

    sesion = requests.Session()
    sesion.headers.update(headers)

    robots = sesion.get(
        BASE + "/robots.txt",
        timeout=30,
        allow_redirects=False
    )

    print("HTTP robots.txt:", robots.status_code)

    permitido = robots.status_code == 404

    if robots.status_code == 200:

        rp = RobotFileParser()
        rp.parse(robots.text.splitlines())

        permitido = rp.can_fetch(
            headers["User-Agent"],
            ENDPOINT
        )

    if not permitido:
        raise RuntimeError(
            "Reglas de acceso no verificables. "
            "Extracción detenida."
        )

    # ==========================================
    # 5. IDENTIFICAR FECHAS PENDIENTES
    # ==========================================

    fechas = pd.bdate_range(
        FECHA_INICIO,
        FECHA_CORTE
    )

    pendientes = [
        fecha for fecha in fechas
        if not (
            CARPETA / f"{fecha:%Y-%m-%d}.json"
        ).exists()
    ]

    procesadas = len(fechas) - len(pendientes)

    bloque = pendientes[:MAX_FECHAS_EJECUCION]

    print("\nFechas candidatas:", len(fechas))
    print("Fechas procesadas:", procesadas)
    print("Fechas pendientes:", len(pendientes))
    print("Fechas de esta ejecución:", len(bloque))

    # ==========================================
    # 6. EXTRACCIÓN AUTOMATIZADA
    # ==========================================

    nuevos_datos = 0
    sin_datos = 0
    detenido = False

    barra = tqdm(
        total=len(fechas),
        initial=procesadas,
        desc="Extracción Perú",
        unit="fecha"
    )

    for numero, fecha in enumerate(bloque):

        # Pausa adicional entre bloques
        if numero > 0 and numero % TAMANO_BLOQUE == 0:

            tqdm.write(
                "Bloque completado. Pausa de seguridad."
            )

            time.sleep(PAUSA_ENTRE_BLOQUES)

        time.sleep(PAUSA_SEGUNDOS)

        fecha_api = fecha.strftime("%d/%m/%Y")
        fecha_iso = fecha.strftime("%Y-%m-%d")

        evento = {
            "fecha_consultada": fecha_iso,
            "url": ENDPOINT,
            "http": None,
            "codigo_respuesta": None,
            "registros_totales": 0,
            "registros_indice_general": 0,
            "sha256": "",
            "estado": ""
        }

        try:

            respuesta = sesion.get(
                ENDPOINT,
                params={"sFechaIndice": fecha_api},
                timeout=60,
                allow_redirects=False
            )

            evento["url"] = respuesta.url
            evento["http"] = respuesta.status_code

            evento["sha256"] = hashlib.sha256(
                respuesta.content
            ).hexdigest()

            # Detener ante restricciones o errores HTTP
            if respuesta.status_code != 200:

                evento["estado"] = "HTTP no exitoso"

                guardar_original(
                    EVIDENCIAS /
                    f"peru_{fecha_iso}_HTTP_error.txt",
                    respuesta.content
                )

                registrar(evento)

                tqdm.write(
                    f"Detenido: HTTP {respuesta.status_code}"
                )

                detenido = True
                break

            datos = respuesta.json()

            codigo = str(datos.get("ResponseCode"))
            mensaje = str(datos.get("Message")).strip()
            resultado = datos.get("Resultado")

            evento["codigo_respuesta"] = codigo

            # CASO 1: RESPUESTA EXITOSA
            if codigo == "0" and isinstance(resultado, list):

                filas = resultado

            # CASO 2: RESPUESTA SIN DATOS
            elif (
                (
                    codigo == "-2146233088"
                    and mensaje == "108"
                )
                or codigo == "108"
            ) and (resultado is None or resultado == []):

                filas = []

            # CASO 3: RESPUESTA DESCONOCIDA
            else:

                evento["estado"] = (
                    f"Respuesta inesperada: {mensaje}"
                )

                guardar_original(
                    EVIDENCIAS /
                    f"peru_{fecha_iso}_inesperado.json",
                    respuesta.content
                )

                registrar(evento)

                tqdm.write(
                    f"Detenido en {fecha_iso}: "
                    f"código {codigo}, mensaje {mensaje}"
                )

                detenido = True
                break

            if not all(isinstance(f, dict) for f in filas):
                raise ValueError("Estructura inesperada")

            seleccionados = [
                fila for fila in filas
                if fila.get("Tipo") in CODIGOS
            ]

            evento["registros_totales"] = len(filas)

            evento["registros_indice_general"] = len(
                seleccionados
            )

            # Guardar respuesta original
            guardar_original(
                CARPETA / f"{fecha_iso}.json",
                respuesta.content
            )

            if seleccionados:

                nuevos_datos += len(seleccionados)
                evento["estado"] = "Datos encontrados"

            else:

                sin_datos += 1
                evento["estado"] = (
                    "Sin índice general; pendiente de revisión"
                )

            registrar(evento)

            barra.update(1)

            barra.set_postfix(
                fecha=fecha_iso,
                nuevos=nuevos_datos,
                sin_datos=sin_datos
            )

        except Exception as error:

            evento["estado"] = str(error)
            registrar(evento)

            tqdm.write(f"Incidencia: {error}")

            detenido = True
            break

    barra.close()

    # ==========================================
    # 7. RESUMEN ACUMULADO
    # ==========================================

    total_archivos = 0
    total_registros = 0
    total_sin_datos = 0

    for fecha in fechas:

        ruta = CARPETA / f"{fecha:%Y-%m-%d}.json"

        if not ruta.exists():
            continue

        datos = json.loads(ruta.read_bytes())

        filas = datos.get("Resultado") or []

        encontrados = [
            fila for fila in filas
            if fila.get("Tipo") in CODIGOS
        ]

        total_archivos += 1
        total_registros += len(encontrados)

        if not encontrados:
            total_sin_datos += 1

    print("\n" + "=" * 55)
    print("RESUMEN ACUMULADO DE PERÚ")
    print("=" * 55)

    print("Archivos JSON guardados:", total_archivos)
    print("Registros del índice general:", total_registros)
    print("Fechas sin datos:", total_sin_datos)
    print("Fechas pendientes:", len(fechas) - total_archivos)

    print(
        "Avance de extracción:",
        round(total_archivos / len(fechas) * 100, 2),
        "%"
    )

    if detenido:
        print("Estado: detenido por incidencia")
    elif total_archivos == len(fechas):
        print("Estado: extracción completa")
    else:
        print("Estado: bloque finalizado correctamente")
        print("Puedes ejecutar nuevamente esta celda.")

    if detenido or total_archivos != len(fechas):
        raise RuntimeError("Extracción incompleta; conservar archivos y revisar incidencias.")

    print("\nDatos originales:", CARPETA)
    print("Registro de ejecución:", LOG)


# Notebook adjunto: celda 51 (numeración desde cero).
def extraer_mexico():
    # Nombres y apellidos: Huaroc Cardenas Jordan Jose
    # Codigo de matricula: 2024200503I
    # Tema S12: Correlacion dinamica - Alianza del Pacifico
    # Fecha de extraccion: registrada automaticamente

    import sys
    import subprocess
    import importlib.util

    if importlib.util.find_spec("yfinance") is None:
        raise RuntimeError("Instale la dependencia yfinance antes de ejecutar.")

    import yfinance as yf
    import pandas as pd
    import numpy as np
    import hashlib
    import json

    from pathlib import Path
    from datetime import datetime
    from zoneinfo import ZoneInfo

    # 1. Configuracion

    PROYECTO = RAIZ

    if not PROYECTO.exists():
        raise RuntimeError("Google Drive no esta conectado.")

    FECHA_INICIO = "2012-01-01"
    FECHA_CORTE = "2025-12-31"

    TICKER = "^MXX"

    CARPETA = PROYECTO / "pruebas_fuentes/mexico"
    EVIDENCIAS = PROYECTO / "evidencias"

    CARPETA.mkdir(parents=True, exist_ok=True)
    EVIDENCIAS.mkdir(parents=True, exist_ok=True)

    ARCHIVO = CARPETA / "mexico_yfinance_2012_2025.csv"

    # 2. Extraccion o recuperacion

    if ARCHIVO.exists():

        print("Recuperando archivo guardado en Drive.")

        df_mexico = pd.read_csv(ARCHIVO)

    else:

        if not args.descargar:
            raise FileNotFoundError(ARCHIVO)
        print("Descargando historico de Mexico...")

        historico = yf.Ticker(TICKER).history(
            start=FECHA_INICIO,
            end="2026-01-01",
            interval="1d",
            auto_adjust=False
        )

        if historico.empty:
            raise RuntimeError("No se recibieron datos de Mexico.")

        df_mexico = historico.reset_index()

        # Guardar la tabla devuelta por yfinance
        df_mexico.to_csv(
            ARCHIVO,
            index=False,
            encoding="utf-8-sig"
        )

        metadatos = {
            "fuente": "Yahoo Finance mediante yfinance",
            "ticker": TICKER,
            "fecha_inicio": FECHA_INICIO,
            "fecha_corte": FECHA_CORTE,
            "frecuencia": "diaria",
            "auto_adjust": False,
            "fecha_extraccion": datetime.now(
                ZoneInfo("America/Lima")
            ).isoformat(),
            "version_yfinance": yf.__version__,
            "observaciones_recibidas": len(df_mexico),
            "sha256": hashlib.sha256(
                ARCHIVO.read_bytes()
            ).hexdigest()
        }

        (EVIDENCIAS / "metadatos_extraccion_mexico.json").write_text(
            json.dumps(
                metadatos,
                indent=4,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

    # 3. Validar datos

    df_mexico["fecha"] = pd.to_datetime(
        df_mexico["Date"].astype(str).str[:10],
        errors="coerce"
    )

    df_mexico["Close"] = pd.to_numeric(
        df_mexico["Close"],
        errors="coerce"
    )

    df_mexico["anio"] = df_mexico["fecha"].dt.year

    validos = (
        df_mexico["fecha"].notna()
        & df_mexico["fecha"].between(
            FECHA_INICIO, FECHA_CORTE
        )
        & np.isfinite(df_mexico["Close"])
        & (df_mexico["Close"] > 0)
    )

    # 4. Resultados

    print("=" * 60)
    print("VALIDACION HISTORICA DE MEXICO")
    print("=" * 60)

    print("Observaciones recibidas:", len(df_mexico))
    print("Observaciones validas:", int(validos.sum()))
    print("Observaciones invalidas:", int((~validos).sum()))

    print("Primera fecha:", df_mexico["fecha"].min())
    print("Ultima fecha:", df_mexico["fecha"].max())

    print(
        "Fechas duplicadas:",
        df_mexico["fecha"].duplicated().sum()
    )

    print(
        "Cierres nulos:",
        df_mexico["Close"].isna().sum()
    )

    print(
        "Cierres no positivos:",
        (df_mexico["Close"] <= 0).sum()
    )

    print("\nCOLUMNAS DISPONIBLES:")
    print(df_mexico.columns.tolist())

    print("\nOBSERVACIONES VALIDAS POR ANIO:")

    display(
        df_mexico.loc[validos]
        .groupby("anio")
        .size()
        .to_frame("Observaciones")
    )

    print("\nPRIMEROS REGISTROS:")
    display(df_mexico.head())

    print("\nULTIMOS REGISTROS:")
    display(df_mexico.tail())

    print("\nSHA-256:")
    print(hashlib.sha256(ARCHIVO.read_bytes()).hexdigest())

    print("\nArchivo guardado en:", ARCHIVO)
    print("EXTRACCION Y CONTROL FINALIZADOS")


def respuestas_octubre():
    import requests, time, hashlib, json
    from urllib.robotparser import RobotFileParser
    carpeta = RAIZ / 'pruebas_fuentes/peru/recuperacion_octubre_2025'
    carpeta.mkdir(parents=True, exist_ok=True)
    base = 'https://mvnet.smv.gob.pe'
    endpoint = base + '/SMV.OData.Api/api/valores/Indices'
    agente = 'InvestigacionFinanzasUNCP/1.0'
    for fecha in ['2025-10-06', '2025-10-07']:
        archivo = carpeta / (fecha + '.json')
        if not archivo.exists():
            if not args.descargar:
                raise FileNotFoundError(archivo)
            r = requests.get(base + '/robots.txt', headers={'User-Agent': agente}, timeout=30, allow_redirects=False)
            print('HTTP robots SMV:', r.status_code)
            if r.status_code == 200:
                robot = RobotFileParser(); robot.parse(r.text.splitlines())
                if not robot.can_fetch(agente, endpoint): raise RuntimeError('Ruta restringida')
            elif r.status_code != 404: raise RuntimeError('Acceso no verificable')
            fecha_api = datetime.fromisoformat(fecha).strftime('%d/%m/%Y')
            time.sleep(5)
            r = requests.get(endpoint, params={'sFechaIndice': fecha_api}, headers={'User-Agent': agente}, timeout=60, allow_redirects=False)
            print(fecha, 'HTTP:', r.status_code)
            if r.status_code != 200: raise RuntimeError('Descarga detenida')
            r.json()
            archivo.write_bytes(r.content)
        datos = json.loads(archivo.read_bytes())
        print(fecha, 'Código:', datos.get('ResponseCode'), 'SHA-256:', hashlib.sha256(archivo.read_bytes()).hexdigest())


if __name__ == "__main__":
    args = argumentos(True)
    RAIZ = args.raiz.expanduser().resolve()
    ejecutar([extraer_peru, extraer_mexico, respuestas_octubre])
