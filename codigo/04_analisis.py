# Huaroc Cardenas Jordan Jose
# Matrícula: 2024200503I
# Tema S12: Correlación dinámica entre el mercado peruano y los mercados de la Alianza del Pacífico
# Fecha de extracción: según log original por consulta; contraste 2026-11-30; nueva ejecución registrada en hora de Lima.
"""Correlaciones, riesgo, sensibilidad y figuras sobre las versiones auditadas de la base."""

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


def verificar_base():
    import pandas as pd, hashlib
    archivo=RAIZ/'datos_procesados/datos_procesados_2024200503I.csv'
    base=pd.read_csv(archivo)
    assert base.shape==(13908,50)
    assert not base.duplicated(['pais','fecha']).any()
    assert base['valido_robusta'].sum()==13466
    actual=hashlib.sha256(archivo.read_bytes()).hexdigest()
    print('SHA-256 base:',actual)
    esperado='a7c2aeedf4b64325423880492ebcbc2967383dc7c59f7bf6c7303c6913bd4527'
    if actual!=esperado: print('AVISO: hash distinto del notebook. Contrastar contenido y versiones; no declarar identidad de bytes.')


# Notebook adjunto: celda 65 (numeración desde cero).
def correlaciones_originales():
    import pandas as pd
    import numpy as np

    from pathlib import Path

    # ============================================================
    # 1. CONFIGURACION
    # ============================================================

    PROYECTO = RAIZ

    PRUEBAS = PROYECTO / "pruebas_fuentes"
    EVIDENCIAS = PROYECTO / "evidencias"
    TABLAS = PROYECTO / "salidas/tablas_preliminares"

    TABLAS.mkdir(parents=True, exist_ok=True)

    VENTANAS = [30, 60, 90, 252]

    # ============================================================
    # 2. RECUPERAR DATOS PROCESADOS
    # ============================================================

    base = pd.read_csv(
        PRUEBAS /
        "base_regional_rendimientos_preliminar.csv",
        parse_dates=["fecha", "fecha_previa"]
    )

    general = pd.read_csv(
        PRUEBAS / "rendimientos_sincronizados.csv",
        index_col="fecha",
        parse_dates=True
    ).sort_index()

    conservadora = pd.read_csv(
        PRUEBAS /
        "rendimientos_sincronizados_conservadores.csv",
        index_col="fecha",
        parse_dates=True
    ).sort_index()

    if base.duplicated(["pais", "fecha"]).any():
        raise RuntimeError("Existen registros duplicados.")

    # ============================================================
    # 3. CORRELACIONES ESTATICAS
    # ============================================================

    corr_general = general.corr(method="pearson")

    corr_conservadora = conservadora.corr(
        method="pearson"
    )

    print("=" * 65)
    print("CORRELACIONES ESTATICAS DE PEARSON")
    print("=" * 65)

    print("\nMUESTRA SINCRONIZADA GENERAL:")
    print("Observaciones:", len(general))

    display(corr_general.round(4))

    print("\nMUESTRA SINCRONIZADA CONSERVADORA:")
    print("Observaciones:", len(conservadora))

    display(corr_conservadora.round(4))

    # ============================================================
    # 4. COMPARAR PERU CON CADA MERCADO
    # ============================================================

    paises = ["Chile", "Colombia", "Mexico"]

    muestras = {
        "General": "rendimiento_log_preliminar",
        "Conservadora": "rendimiento_log_conservador"
    }

    resultados = []
    correlaciones_moviles = []

    for mercado in paises:

        for muestra, variable in muestras.items():

            peru = base.loc[
                base["pais"].eq("Peru"),
                ["fecha", "fecha_previa", variable]
            ].rename(columns={
                variable: "retorno_peru",
                "fecha_previa": "inicio_peru"
            })

            otro = base.loc[
                base["pais"].eq(mercado),
                ["fecha", "fecha_previa", variable]
            ].rename(columns={
                variable: "retorno_otro",
                "fecha_previa": "inicio_otro"
            })

            par = peru.merge(
                otro,
                on="fecha",
                how="inner",
                validate="one_to_one"
            )

            # Comparar intervalos equivalentes

            par = par[
                par["inicio_peru"].notna()
                & par["inicio_otro"].notna()
                & par["inicio_peru"].eq(
                    par["inicio_otro"]
                )
            ].copy()

            par = par.dropna(subset=[
                "retorno_peru",
                "retorno_otro"
            ])

            par = par.sort_values(
                "fecha"
            ).reset_index(drop=True)

            if par.empty:
                raise RuntimeError(
                    f"No existen datos para {mercado}"
                )

            correlacion = par[
                "retorno_peru"
            ].corr(par["retorno_otro"])

            resultados.append({
                "mercado": mercado,
                "muestra": muestra,
                "observaciones": len(par),
                "correlacion_pearson": correlacion,
                "fecha_inicial": par["fecha"].min(),
                "fecha_final": par["fecha"].max()
            })

            # ====================================================
            # 5. CORRELACIONES MOVILES
            # ====================================================

            for ventana in VENTANAS:

                movil = par[
                    "retorno_peru"
                ].rolling(
                    window=ventana,
                    min_periods=ventana
                ).corr(par["retorno_otro"])

                parcial = pd.DataFrame({
                    "fecha": par["fecha"],
                    "inicio_ventana": par[
                        "inicio_peru"
                    ].shift(ventana - 1),
                    "mercado": mercado,
                    "muestra": muestra,
                    "ventana": ventana,
                    "correlacion": movil
                })

                parcial = parcial.dropna(
                    subset=["correlacion"]
                ).copy()

                parcial["dias_calendario_ventana"] = (
                    parcial["fecha"] -
                    parcial["inicio_ventana"]
                ).dt.days

                correlaciones_moviles.append(parcial)

    # ============================================================
    # 6. RESULTADOS POR PARES
    # ============================================================

    tabla_pares = pd.DataFrame(resultados)

    dinamicas = pd.concat(
        correlaciones_moviles,
        ignore_index=True
    )

    print("\n" + "=" * 65)
    print("CORRELACIONES DE PERU CON CADA MERCADO")
    print("=" * 65)

    display(
        tabla_pares.round(4)
    )

    # ============================================================
    # 7. RESUMEN DE CORRELACIONES DINAMICAS
    # ============================================================

    resumen = dinamicas.groupby(
        ["mercado", "muestra", "ventana"]
    ).agg(
        observaciones=("correlacion", "size"),
        promedio=("correlacion", "mean"),
        mediana=("correlacion", "median"),
        minimo=("correlacion", "min"),
        maximo=("correlacion", "max"),
        desviacion=("correlacion", "std"),
        dias_promedio=(
            "dias_calendario_ventana", "mean"
        )
    ).reset_index()

    print("\nRESUMEN DE CORRELACIONES MOVILES:")

    display(resumen.round(4))

    print("\nVENTANA PRINCIPAL DE 60 OBSERVACIONES:")

    display(
        resumen[
            resumen["ventana"].eq(60)
        ].round(4)
    )

    # ============================================================
    # 8. ANALISIS DE SENSIBILIDAD
    # ============================================================

    sensibilidad = tabla_pares.pivot(
        index="mercado",
        columns="muestra",
        values="correlacion_pearson"
    )

    sensibilidad["diferencia_absoluta"] = (
        sensibilidad["General"] -
        sensibilidad["Conservadora"]
    ).abs()

    print("\nANALISIS DE SENSIBILIDAD:")

    display(sensibilidad.round(4))

    # ============================================================
    # 9. GUARDAR RESULTADOS
    # ============================================================

    corr_general.to_csv(
        TABLAS / "correlaciones_generales.csv",
        encoding="utf-8-sig"
    )

    corr_conservadora.to_csv(
        TABLAS / "correlaciones_conservadoras.csv",
        encoding="utf-8-sig"
    )

    tabla_pares.to_csv(
        TABLAS / "correlaciones_por_pares.csv",
        index=False,
        encoding="utf-8-sig"
    )

    dinamicas.to_csv(
        TABLAS / "correlaciones_dinamicas.csv",
        index=False,
        encoding="utf-8-sig"
    )

    resumen.to_csv(
        TABLAS / "resumen_correlaciones_moviles.csv",
        index=False,
        encoding="utf-8-sig"
    )

    sensibilidad.to_csv(
        TABLAS / "sensibilidad_correlaciones.csv",
        encoding="utf-8-sig"
    )

    print("\n" + "=" * 65)
    print("ANALISIS PRELIMINAR FINALIZADO")
    print("=" * 65)

    print("Resultados dinamicos:", len(dinamicas))
    print("Tablas guardadas en:", TABLAS)
    print("Datos originales sin modificaciones.")


# Notebook adjunto: celda 66 (numeración desde cero).
def auditoria_influencia():
    import pandas as pd
    import numpy as np
    from pathlib import Path

    # 1. Configuracion

    PROYECTO = RAIZ

    PRUEBAS = PROYECTO / "pruebas_fuentes"
    EVIDENCIAS = PROYECTO / "evidencias"

    base = pd.read_csv(
        PRUEBAS / "base_regional_rendimientos_preliminar.csv",
        parse_dates=["fecha", "fecha_previa"]
    )

    VARIABLE = "rendimiento_log_preliminar"

    # 2. Identificar rendimientos extremos

    extremos = []

    for pais, grupo in base.groupby("pais"):

        grupo = grupo.dropna(subset=[VARIABLE])

        mayores = grupo.loc[
            grupo[VARIABLE].abs().nlargest(10).index
        ].copy()

        extremos.append(mayores)

    extremos = pd.concat(
        extremos,
        ignore_index=True
    )

    columnas = [
        "pais",
        "fecha",
        "fecha_previa",
        "indice_original",
        "cierre_previo",
        "cierre",
        "rendimiento_simple_pct",
        "fuente"
    ]

    print("=" * 65)
    print("AUDITORIA DE RENDIMIENTOS EXTREMOS")
    print("=" * 65)

    for pais in ["Peru", "Chile", "Colombia", "Mexico"]:

        print("\nMERCADO:", pais)

        display(
            extremos.loc[
                extremos["pais"].eq(pais),
                columnas
            ]
        )

    # 3. Construir muestra sincronizada Peru-Colombia

    peru = base.loc[
        base["pais"].eq("Peru"),
        ["fecha", "fecha_previa", VARIABLE]
    ].rename(columns={
        "fecha_previa": "inicio_peru",
        VARIABLE: "retorno_peru"
    })

    colombia = base.loc[
        base["pais"].eq("Colombia"),
        ["fecha", "fecha_previa", VARIABLE]
    ].rename(columns={
        "fecha_previa": "inicio_colombia",
        VARIABLE: "retorno_colombia"
    })

    par = peru.merge(
        colombia,
        on="fecha",
        validate="one_to_one"
    )

    par = par[
        par["inicio_peru"].eq(
            par["inicio_colombia"]
        )
    ].dropna(subset=[
        "retorno_peru",
        "retorno_colombia"
    ])

    par = par.sort_values(
        "fecha"
    ).reset_index(drop=True)

    # 4. Correlacion Pearson y Spearman

    variables = [
        "retorno_peru",
        "retorno_colombia"
    ]

    pearson = par[variables].corr(
        method="pearson"
    ).iloc[0, 1]

    spearman = par[variables].corr(
        method="spearman"
    ).iloc[0, 1]

    print("\nPERU - COLOMBIA")
    print("Observaciones:", len(par))
    print("Pearson:", round(pearson, 6))
    print("Spearman:", round(spearman, 6))

    # 5. Correlaciones por anio

    par["anio"] = par["fecha"].dt.year

    resultados = []

    for anio, grupo in par.groupby("anio"):

        resultados.append({
            "anio": anio,
            "observaciones": len(grupo),
            "pearson": grupo["retorno_peru"].corr(
                grupo["retorno_colombia"]
            ),
            "spearman": grupo["retorno_peru"].corr(
                grupo["retorno_colombia"],
                method="spearman"
            ),
            "volatilidad_diaria_colombia": (
                grupo["retorno_colombia"].std()
            )
        })

    anuales = pd.DataFrame(resultados)

    print("\nCORRELACIONES ANUALES PERU-COLOMBIA:")

    display(anuales.round(6))

    # 6. Influencia de observaciones individuales

    influencia = []

    for i in par.index:

        muestra = par.drop(index=i)

        correlacion = muestra["retorno_peru"].corr(
            muestra["retorno_colombia"]
        )

        influencia.append({
            "fecha": par.loc[i, "fecha"],
            "retorno_peru": par.loc[i, "retorno_peru"],
            "retorno_colombia": par.loc[i, "retorno_colombia"],
            "pearson_sin_observacion": correlacion,
            "cambio_absoluto": abs(
                correlacion - pearson
            )
        })

    influencia = pd.DataFrame(influencia)

    influyentes = influencia.nlargest(
        15, "cambio_absoluto"
    )

    print("\nOBSERVACIONES MAS INFLUYENTES:")

    display(influyentes.round(6))

    # 7. Sensibilidad a valores extremos

    orden = par["retorno_colombia"].abs().sort_values(
        ascending=False
    ).index

    sensibilidad = []

    for cantidad in [0, 1, 2, 5, 10]:

        muestra = par.drop(
            index=orden[:cantidad]
        )

        sensibilidad.append({
            "observaciones_excluidas_prueba": cantidad,
            "observaciones_restantes": len(muestra),
            "pearson": muestra["retorno_peru"].corr(
                muestra["retorno_colombia"]
            )
        })

    sensibilidad = pd.DataFrame(sensibilidad)

    print("\nPRUEBA DE SENSIBILIDAD:")

    display(sensibilidad.round(6))

    # 8. Guardar evidencias

    archivos = {
        "rendimientos_extremos_regionales.csv": extremos,
        "correlaciones_anuales_peru_colombia.csv": anuales,
        "influencia_estadistica_peru_colombia.csv": influencia,
        "sensibilidad_extremos_colombia.csv": sensibilidad
    }

    for nombre, tabla in archivos.items():

        tabla.to_csv(
            EVIDENCIAS / nombre,
            index=False,
            encoding="utf-8-sig"
        )

        print("Guardado:", nombre)

    print("\nAUDITORIA FINALIZADA")
    print("No se eliminaron observaciones de la base.")
    print("Datos originales sin modificaciones.")


# Notebook adjunto: celda 68 (numeración desde cero).
def correlaciones_corregidas():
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
    # 5. SINCRONIZAR LOS CUATRO MERCADOS
    # ============================================================

    fechas_previas = base.pivot(
        index="fecha",
        columns="pais",
        values="fecha_previa"
    ).sort_index()

    intervalos_iguales = (
        fechas_previas.notna().all(axis=1) &
        fechas_previas.nunique(axis=1).eq(1)
    )

    general = base.pivot(
        index="fecha",
        columns="pais",
        values="rendimiento_log_preliminar"
    ).sort_index()

    general = general.loc[
        intervalos_iguales
    ].dropna()

    conservadora = base.pivot(
        index="fecha",
        columns="pais",
        values="rendimiento_log_conservador"
    ).sort_index()

    conservadora = conservadora.loc[
        intervalos_iguales
    ].dropna()

    corr_general = general.corr()
    corr_conservadora = conservadora.corr()

    print("\nMATRIZ GENERAL CORREGIDA:")
    print("Observaciones:", len(general))
    display(corr_general.round(4))

    print("\nMATRIZ CONSERVADORA CORREGIDA:")
    print("Observaciones:", len(conservadora))
    display(corr_conservadora.round(4))

    # ============================================================
    # 6. CORRELACIONES POR PARES
    # ============================================================

    resultados = []
    moviles = []

    muestras = {
        "General": "rendimiento_log_preliminar",
        "Conservadora": "rendimiento_log_conservador"
    }

    for mercado in ["Chile", "Colombia", "Mexico"]:

        for muestra, variable in muestras.items():

            peru = base.loc[
                base["pais"].eq("Peru"),
                ["fecha", "fecha_previa", variable]
            ].rename(columns={
                "fecha_previa": "inicio_peru",
                variable: "retorno_peru"
            })

            otro = base.loc[
                base["pais"].eq(mercado),
                ["fecha", "fecha_previa", variable]
            ].rename(columns={
                "fecha_previa": "inicio_otro",
                variable: "retorno_otro"
            })

            par = peru.merge(
                otro,
                on="fecha",
                validate="one_to_one"
            )

            par = par[
                par["inicio_peru"].notna() &
                par["inicio_peru"].eq(par["inicio_otro"])
            ].dropna(subset=[
                "retorno_peru",
                "retorno_otro"
            ])

            par = par.sort_values(
                "fecha"
            ).reset_index(drop=True)

            resultados.append({
                "mercado": mercado,
                "muestra": muestra,
                "observaciones": len(par),
                "correlacion_pearson": par["retorno_peru"].corr(
                    par["retorno_otro"]
                ),
                "correlacion_spearman": par["retorno_peru"].corr(
                    par["retorno_otro"],
                    method="spearman"
                ),
                "fecha_inicial": par["fecha"].min(),
                "fecha_final": par["fecha"].max()
            })

            for ventana in VENTANAS:

                correlacion = par["retorno_peru"].rolling(
                    ventana,
                    min_periods=ventana
                ).corr(par["retorno_otro"])

                parcial = pd.DataFrame({
                    "fecha": par["fecha"],
                    "inicio_ventana": par["inicio_peru"].shift(
                        ventana - 1
                    ),
                    "mercado": mercado,
                    "muestra": muestra,
                    "ventana": ventana,
                    "correlacion": correlacion
                }).dropna(subset=["correlacion"])

                parcial["dias_calendario_ventana"] = (
                    parcial["fecha"] -
                    parcial["inicio_ventana"]
                ).dt.days

                moviles.append(parcial)

    tabla_pares = pd.DataFrame(resultados)

    dinamicas = pd.concat(
        moviles,
        ignore_index=True
    )

    print("\nCORRELACIONES POR PARES CORREGIDAS:")

    display(tabla_pares.round(6))

    # ============================================================
    # 7. RESUMEN DE CORRELACIONES DINAMICAS
    # ============================================================

    resumen = dinamicas.groupby(
        ["mercado", "muestra", "ventana"]
    ).agg(
        observaciones=("correlacion", "size"),
        promedio=("correlacion", "mean"),
        mediana=("correlacion", "median"),
        minimo=("correlacion", "min"),
        maximo=("correlacion", "max"),
        desviacion=("correlacion", "std"),
        dias_promedio=("dias_calendario_ventana", "mean")
    ).reset_index()

    print("\nCORRELACIONES MOVILES DE 60 OBSERVACIONES:")

    display(
        resumen[resumen["ventana"].eq(60)].round(6)
    )

    # ============================================================
    # 8. COMPARAR RESULTADOS ANTES Y DESPUES
    # ============================================================

    pares_anteriores = pd.read_csv(
        PROYECTO /
        "salidas/tablas_preliminares/correlaciones_por_pares.csv"
    )

    comparacion = pares_anteriores[
        ["mercado", "muestra", "correlacion_pearson"]
    ].merge(
        tabla_pares[
            ["mercado", "muestra", "correlacion_pearson"]
        ],
        on=["mercado", "muestra"],
        suffixes=("_antes", "_despues"),
        validate="one_to_one"
    )

    comparacion["diferencia"] = (
        comparacion["correlacion_pearson_despues"] -
        comparacion["correlacion_pearson_antes"]
    )

    print("\nCOMPARACION ANTES Y DESPUES:")

    display(comparacion.round(6))

    # ============================================================
    # 9. AUDITORIA DE EXTREMOS CORREGIDOS
    # ============================================================

    colombia = base[
        base["pais"].eq("Colombia")
    ].copy()

    colombia["anio"] = colombia["fecha"].dt.year

    volatilidad = colombia.groupby("anio").agg(
        volatilidad_diaria=(
            "rendimiento_log_preliminar", "std"
        )
    )

    volatilidad["volatilidad_diaria_pct"] = (
        volatilidad["volatilidad_diaria"] * 100
    )

    print("\nVOLATILIDAD DIARIA DE COLOMBIA:")

    display(volatilidad.round(6))

    validos = colombia.dropna(
        subset=["rendimiento_log_preliminar"]
    )

    extremos = validos.loc[
        validos["rendimiento_log_preliminar"]
        .abs().nlargest(10).index
    ]

    print("\nMAYORES VARIACIONES DE COLOMBIA:")

    display(extremos[[
        "fecha",
        "cierre_previo",
        "cierre",
        "rendimiento_simple_pct"
    ]])

    # ============================================================
    # 10. GUARDAR RESULTADOS
    # ============================================================

    SALIDA = (
        PRUEBAS /
        "base_regional_rendimientos_revisada.csv"
    )

    base.to_csv(
        SALIDA,
        index=False,
        encoding="utf-8-sig"
    )

    general.to_csv(
        PRUEBAS / "rendimientos_sincronizados_revisados.csv",
        encoding="utf-8-sig"
    )

    conservadora.to_csv(
        PRUEBAS /
        "rendimientos_conservadores_revisados.csv",
        encoding="utf-8-sig"
    )

    archivos = {
        "correlaciones_generales.csv": corr_general,
        "correlaciones_conservadoras.csv": corr_conservadora,
        "correlaciones_por_pares.csv": tabla_pares,
        "correlaciones_dinamicas.csv": dinamicas,
        "resumen_correlaciones_moviles.csv": resumen,
        "comparacion_antes_despues.csv": comparacion,
        "volatilidad_anual_colombia.csv": volatilidad.reset_index()
    }

    for nombre, tabla in archivos.items():

        tabla.to_csv(
            TABLAS / nombre,
            index=nombre in [
                "correlaciones_generales.csv",
                "correlaciones_conservadoras.csv"
            ],
            encoding="utf-8-sig"
        )

    print("\n" + "=" * 65)
    print("REESTIMACION FINALIZADA")
    print("=" * 65)

    print("Observaciones regionales:", len(base))
    print("Resultados dinamicos:", len(dinamicas))

    print("\nSHA-256:")
    print(hashlib.sha256(SALIDA.read_bytes()).hexdigest())

    print("\nArchivos guardados en Google Drive.")
    print("Resultados anteriores conservados.")
    print("Datos originales sin modificaciones.")


# Notebook adjunto: celda 69 (numeración desde cero).
def riesgo_y_diversificacion():
    import pandas as pd
    import numpy as np
    from pathlib import Path

    # 1. CONFIGURACION

    PROYECTO = RAIZ

    PRUEBAS = PROYECTO / "pruebas_fuentes"
    TABLAS = PROYECTO / "salidas/tablas_revisadas"

    TABLAS.mkdir(parents=True, exist_ok=True)

    PAISES = ["Peru", "Chile", "Colombia", "Mexico"]

    SESIONES_ANUALES = 252

    # 2. RECUPERAR BASE CORREGIDA

    base = pd.read_csv(
        PRUEBAS / "base_regional_rendimientos_revisada.csv",
        parse_dates=["fecha", "fecha_previa"]
    )

    assert len(base) == 13908
    assert not base.duplicated(["pais", "fecha"]).any()

    general = pd.read_csv(
        PRUEBAS / "rendimientos_sincronizados_revisados.csv",
        index_col="fecha",
        parse_dates=True
    )[PAISES].sort_index()

    conservadora = pd.read_csv(
        PRUEBAS / "rendimientos_conservadores_revisados.csv",
        index_col="fecha",
        parse_dates=True
    )[PAISES].sort_index()

    # 3. ESTADISTICA DESCRIPTIVA

    resultados = []

    variables = {
        "General": "rendimiento_log_preliminar",
        "Conservadora": "rendimiento_log_conservador"
    }

    for pais in PAISES:

        for muestra, variable in variables.items():

            r = base.loc[
                base["pais"].eq(pais),
                variable
            ].dropna()

            resultados.append({
                "pais": pais,
                "muestra": muestra,
                "observaciones": len(r),
                "media_pct": r.mean() * 100,
                "mediana_pct": r.median() * 100,
                "volatilidad_diaria_pct": r.std() * 100,
                "volatilidad_anual_referencial_pct": (
                    r.std() * np.sqrt(SESIONES_ANUALES) * 100
                ),
                "minimo_pct": r.min() * 100,
                "maximo_pct": r.max() * 100,
                "asimetria": r.skew(),
                "exceso_curtosis": r.kurt(),
                "sesiones_positivas_pct": (
                    r.gt(0).mean() * 100
                )
            })

    descriptivos = pd.DataFrame(resultados)

    print("=" * 70)
    print("ESTADISTICA DESCRIPTIVA")
    print("=" * 70)

    display(descriptivos.round(4))

    # 4. VOLATILIDAD POR ANIO

    base["anio"] = base["fecha"].dt.year

    volatilidad_anual = base.groupby(
        ["pais", "anio"]
    ).agg(
        observaciones=(
            "rendimiento_log_preliminar", "count"
        ),
        volatilidad_diaria=(
            "rendimiento_log_preliminar", "std"
        )
    ).reset_index()

    volatilidad_anual["volatilidad_diaria_pct"] = (
        volatilidad_anual["volatilidad_diaria"] * 100
    )

    volatilidad_anual["volatilidad_anual_referencial_pct"] = (
        volatilidad_anual["volatilidad_diaria"]
        * np.sqrt(SESIONES_ANUALES) * 100
    )

    print("\nVOLATILIDAD ANUALIZADA REFERENCIAL:")

    display(
        volatilidad_anual.pivot(
            index="anio",
            columns="pais",
            values="volatilidad_anual_referencial_pct"
        ).round(4)
    )

    # 5. DEFINIR CARTERAS HIPOTETICAS

    carteras = {
        "Solo Peru": [1, 0, 0, 0],
        "Peru - Chile": [0.5, 0.5, 0, 0],
        "Peru - Colombia": [0.5, 0, 0.5, 0],
        "Peru - Mexico": [0.5, 0, 0, 0.5],
        "Alianza del Pacifico": [0.25, 0.25, 0.25, 0.25]
    }

    # 6. CALCULAR RIESGO DE LAS CARTERAS

    resultados_carteras = []

    for nombre_muestra, datos in {
        "General": general,
        "Conservadora": conservadora
    }.items():

        # Convertir rendimientos logaritmicos
        # a rendimientos simples para ponderarlos.

        retornos = np.expm1(datos)

        covarianza = retornos.cov().to_numpy()

        volatilidades = retornos.std().to_numpy()

        riesgo_peru = retornos["Peru"].std()

        for nombre, pesos in carteras.items():

            w = np.array(pesos, dtype=float)

            assert np.isclose(w.sum(), 1)

            retorno_cartera = retornos @ w

            varianza_cartera = w @ covarianza @ w

            riesgo_cartera = np.sqrt(
                max(varianza_cartera, 0)
            )

            riesgo_ponderado = w @ volatilidades

            beneficio_diversificacion = (
                1 - riesgo_cartera / riesgo_ponderado
            ) * 100

            reduccion_frente_peru = (
                1 - riesgo_cartera / riesgo_peru
            ) * 100

            resultados_carteras.append({
                "cartera": nombre,
                "muestra": nombre_muestra,
                "observaciones": len(retornos),
                "retorno_promedio_intervalo_pct": (
                    retorno_cartera.mean() * 100
                ),
                "riesgo_intervalo_pct": (
                    riesgo_cartera * 100
                ),
                "riesgo_ponderado_pct": (
                    riesgo_ponderado * 100
                ),
                "beneficio_diversificacion_pct": (
                    beneficio_diversificacion
                ),
                "reduccion_riesgo_frente_peru_pct": (
                    reduccion_frente_peru
                )
            })

    tabla_carteras = pd.DataFrame(resultados_carteras)

    print("\n" + "=" * 70)
    print("RIESGO Y DIVERSIFICACION")
    print("=" * 70)

    print("\nMUESTRA GENERAL:")

    display(
        tabla_carteras[
            tabla_carteras["muestra"].eq("General")
        ].round(4)
    )

    print("\nMUESTRA CONSERVADORA:")

    display(
        tabla_carteras[
            tabla_carteras["muestra"].eq("Conservadora")
        ].round(4)
    )

    # 7. IDENTIFICAR LA CARTERA DE MENOR RIESGO

    print("\nCARTERA DE MENOR RIESGO POR MUESTRA:")

    mejores = tabla_carteras.loc[
        tabla_carteras.groupby("muestra")[
            "riesgo_intervalo_pct"
        ].idxmin()
    ]

    display(mejores.round(4))

    # 8. ANALISIS POR PERIODOS

    periodos = {
        "2012-2019": ("2012-01-01", "2019-12-31"),
        "2020": ("2020-01-01", "2020-12-31"),
        "2021-2022": ("2021-01-01", "2022-12-31"),
        "2023-2025": ("2023-01-01", "2025-12-31")
    }

    resultados_periodos = []

    for periodo, (inicio, fin) in periodos.items():

        for muestra, datos in {
            "General": general,
            "Conservadora": conservadora
        }.items():

            parcial = datos.loc[inicio:fin]

            for mercado in ["Chile", "Colombia", "Mexico"]:

                resultados_periodos.append({
                    "periodo": periodo,
                    "muestra": muestra,
                    "mercado": mercado,
                    "observaciones": len(parcial),
                    "correlacion_pearson": (
                        parcial["Peru"].corr(
                            parcial[mercado]
                        )
                    )
                })

    tabla_periodos = pd.DataFrame(resultados_periodos)

    print("\nCORRELACIONES POR PERIODOS:")

    display(
        tabla_periodos[
            tabla_periodos["muestra"].eq("General")
        ].pivot(
            index="periodo",
            columns="mercado",
            values="correlacion_pearson"
        ).round(4)
    )

    # 9. GUARDAR RESULTADOS

    archivos = {
        "estadistica_descriptiva.csv": descriptivos,
        "volatilidad_anual_regional.csv": volatilidad_anual,
        "riesgo_diversificacion_carteras.csv": tabla_carteras,
        "correlaciones_por_periodos.csv": tabla_periodos,
        "carteras_menor_riesgo.csv": mejores
    }

    for nombre, tabla in archivos.items():

        tabla.to_csv(
            TABLAS / nombre,
            index=False,
            encoding="utf-8-sig"
        )

        print("Guardado:", nombre)

    print("\n" + "=" * 70)
    print("ANALISIS DE RIESGO FINALIZADO")
    print("=" * 70)

    print("Observaciones originales:", len(base))
    print("Muestra general:", len(general))
    print("Muestra conservadora:", len(conservadora))
    print("Archivos guardados en Google Drive.")
    print("Datos originales sin modificaciones.")


# Notebook adjunto: celda 73 (numeración desde cero).
def sensibilidad_tres_muestras():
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

    # 6. CORRELACIONES ESTATICAS Y MOVILES

    resultados = []

    for mercado in ["Chile", "Colombia", "Mexico"]:

        for muestra, variable in muestras.items():

            a = base.loc[
                base["pais"].eq("Peru"),
                ["fecha", "fecha_previa", variable]
            ].rename(columns={
                "fecha_previa": "inicio_peru",
                variable: "retorno_peru"
            })

            b = base.loc[
                base["pais"].eq(mercado),
                ["fecha", "fecha_previa", variable]
            ].rename(columns={
                "fecha_previa": "inicio_otro",
                variable: "retorno_otro"
            })

            par = a.merge(
                b,
                on="fecha",
                validate="one_to_one"
            )

            par = par[
                par["inicio_peru"].notna() &
                par["inicio_peru"].eq(par["inicio_otro"])
            ].dropna(subset=[
                "retorno_peru",
                "retorno_otro"
            ]).sort_values("fecha")

            movil = par["retorno_peru"].rolling(
                60,
                min_periods=60
            ).corr(par["retorno_otro"])

            resultados.append({
                "mercado": mercado,
                "muestra": muestra,
                "observaciones": len(par),
                "pearson": par["retorno_peru"].corr(
                    par["retorno_otro"]
                ),
                "spearman": par["retorno_peru"].corr(
                    par["retorno_otro"],
                    method="spearman"
                ),
                "promedio_movil_60": movil.mean(),
                "minimo_movil_60": movil.min(),
                "maximo_movil_60": movil.max()
            })

    correlaciones = pd.DataFrame(resultados)

    print("\nCORRELACIONES POR MUESTRA:")

    display(correlaciones.round(6))

    # 7. SINCRONIZACION DE LOS CUATRO MERCADOS

    fechas_previas = base.pivot(
        index="fecha",
        columns="pais",
        values="fecha_previa"
    )

    intervalos_iguales = (
        fechas_previas.notna().all(axis=1) &
        fechas_previas.nunique(axis=1).eq(1)
    )

    # 8. SENSIBILIDAD DE LA DIVERSIFICACION

    carteras = {
        "Solo Peru": [1, 0, 0, 0],
        "Peru - Chile": [0.5, 0.5, 0, 0],
        "Peru - Colombia": [0.5, 0, 0.5, 0],
        "Peru - Mexico": [0.5, 0, 0, 0.5],
        "Alianza del Pacifico": [0.25] * 4
    }

    resultados_riesgo = []

    for muestra, variable in muestras.items():

        matriz = base.pivot(
            index="fecha",
            columns="pais",
            values=variable
        )[PAISES].sort_index()

        matriz = matriz.loc[
            intervalos_iguales
        ].dropna()

        retornos = np.expm1(matriz)

        riesgo_peru = retornos["Peru"].std()

        for cartera, pesos in carteras.items():

            w = np.array(pesos)

            retorno_cartera = retornos @ w

            riesgo = retorno_cartera.std()

            resultados_riesgo.append({
                "muestra": muestra,
                "cartera": cartera,
                "observaciones": len(retornos),
                "retorno_promedio_pct": (
                    retorno_cartera.mean() * 100
                ),
                "riesgo_intervalo_pct": riesgo * 100,
                "reduccion_frente_peru_pct": (
                    1 - riesgo / riesgo_peru
                ) * 100
            })

        if muestra == "Robusta":

            matriz.to_csv(
                PRUEBAS /
                "rendimientos_sincronizados_robustos.csv",
                encoding="utf-8-sig"
            )

    riesgo = pd.DataFrame(resultados_riesgo)

    print("\nRIESGO Y DIVERSIFICACION POR MUESTRA:")

    display(riesgo.round(6))

    print("\nSENSIBILIDAD DE LA CARTERA REGIONAL:")

    display(
        riesgo[
            riesgo["cartera"].eq(
                "Alianza del Pacifico"
            )
        ].round(6)
    )

    # 9. GUARDAR EVIDENCIAS Y RESULTADOS

    correlaciones.to_csv(
        TABLAS / "sensibilidad_final_correlaciones.csv",
        index=False,
        encoding="utf-8-sig"
    )

    riesgo.to_csv(
        TABLAS / "sensibilidad_final_diversificacion.csv",
        index=False,
        encoding="utf-8-sig"
    )

    resumen.to_csv(
        EVIDENCIAS / "cobertura_muestras_finales.csv",
        encoding="utf-8-sig"
    )

    base.loc[
        base["incidencia_contraste"]
    ].to_csv(
        EVIDENCIAS / "incidencias_contraste_peru.csv",
        index=False,
        encoding="utf-8-sig"
    )

    pd.DataFrame({
        "fecha_ausente": ausencias
    }).to_csv(
        EVIDENCIAS / "posibles_sesiones_faltantes_peru.csv",
        index=False,
        encoding="utf-8-sig"
    )

    SALIDA = (
        PRUEBAS /
        "base_regional_rendimientos_v5.csv"
    )

    base.to_csv(
        SALIDA,
        index=False,
        encoding="utf-8-sig"
    )

    print("\n" + "=" * 65)
    print("PRUEBA DE ROBUSTEZ FINALIZADA")
    print("=" * 65)

    print("Observaciones historicas:", len(base))
    print("Cotizaciones eliminadas: 0")
    print("Cotizaciones modificadas: 0")

    print("\nSHA-256:")

    print(
        hashlib.sha256(
            SALIDA.read_bytes()
        ).hexdigest()
    )

    print("\nArchivos guardados en Google Drive.")
    print("Datos originales sin modificaciones.")


# Notebook adjunto: celda 70 (numeración desde cero).
def graficos():
    import pandas as pd
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates

    from pathlib import Path

    # ============================================================
    # 1. CONFIGURACION
    # ============================================================

    PROYECTO = RAIZ

    TABLAS = PROYECTO / "salidas/tablas_revisadas"
    GRAFICOS = PROYECTO / "salidas/graficos_preliminares"

    GRAFICOS.mkdir(parents=True, exist_ok=True)

    COLORES = {
        "Peru": "#153B67",
        "Chile": "#2F75B5",
        "Colombia": "#1F8A70",
        "Mexico": "#E67E22"
    }

    ETIQUETAS = {
        "Peru": "Perú",
        "Chile": "Chile",
        "Colombia": "Colombia",
        "Mexico": "México"
    }

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titlesize": 16,
        "axes.titleweight": "bold",
        "axes.labelsize": 11,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.18,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.dpi": 300
    })

    def guardar(fig, nombre, fuente):

        fig.text(
            0.02, 0.015,
            fuente,
            fontsize=8,
            color="#64748B"
        )

        fig.tight_layout(rect=[0, 0.065, 1, 1])

        ruta = GRAFICOS / nombre

        fig.savefig(
            ruta,
            dpi=300,
            bbox_inches="tight",
            facecolor="white"
        )

        print("Guardado:", nombre)

        plt.close(fig)

    # ============================================================
    # 2. FIGURA 01 - CORRELACIONES DINAMICAS
    # ============================================================

    dinamicas = pd.read_csv(
        TABLAS / "correlaciones_dinamicas.csv",
        parse_dates=["fecha"]
    )

    datos = dinamicas[
        dinamicas["muestra"].eq("General") &
        dinamicas["ventana"].eq(60)
    ].copy()

    fig, ax = plt.subplots(figsize=(13, 6))

    for pais in ["Chile", "Colombia", "Mexico"]:

        parcial = datos[
            datos["mercado"].eq(pais)
        ].sort_values("fecha")

        ax.plot(
            parcial["fecha"],
            parcial["correlacion"],
            color=COLORES[pais],
            linewidth=1.3,
            label=f"Perú – {ETIQUETAS[pais]}"
        )

    ax.axhline(
        0,
        color="#64748B",
        linewidth=0.9,
        linestyle="--"
    )

    ax.axvspan(
        pd.Timestamp("2020-01-01"),
        pd.Timestamp("2020-12-31"),
        color="#94A3B8",
        alpha=0.18,
        label="Año 2020"
    )

    ax.set_title(
        "Correlación dinámica de los mercados bursátiles",
        loc="left"
    )

    ax.set_ylabel("Correlación de Pearson")
    ax.set_xlabel("Periodo de investigación")
    ax.set_ylim(-1, 1)

    ax.xaxis.set_major_locator(
        mdates.YearLocator(2)
    )

    ax.xaxis.set_major_formatter(
        mdates.DateFormatter("%Y")
    )

    ax.legend(
        loc="upper center",
        ncol=4,
        frameon=False
    )

    guardar(
        fig,
        "figura_01_correlaciones_dinamicas.png",
        "Fuente: SMV, Banco de la República, Findic, Yahoo Finance "
        "y fuentes complementarias. Ventana: 60 observaciones sincronizadas."
    )

    # ============================================================
    # 3. FIGURA 02 - MATRIZ DE CORRELACIONES
    # ============================================================

    matriz = pd.read_csv(
        TABLAS / "correlaciones_generales.csv",
        index_col=0
    )

    orden = ["Peru", "Chile", "Colombia", "Mexico"]

    matriz = matriz.loc[orden, orden]

    fig, ax = plt.subplots(figsize=(8, 7))

    imagen = ax.imshow(
        matriz,
        cmap="RdBu_r",
        vmin=-1,
        vmax=1
    )

    ax.grid(False)

    ax.set_xticks(range(4))
    ax.set_yticks(range(4))

    ax.set_xticklabels(
        [ETIQUETAS[p] for p in orden]
    )

    ax.set_yticklabels(
        [ETIQUETAS[p] for p in orden]
    )

    for i in range(4):
        for j in range(4):

            valor = matriz.iloc[i, j]

            ax.text(
                j, i,
                f"{valor:.3f}",
                ha="center",
                va="center",
                fontsize=13,
                fontweight="bold",
                color="white" if abs(valor) > 0.65
                else "#0F172A"
            )

    fig.colorbar(
        imagen,
        ax=ax,
        shrink=0.8,
        label="Coeficiente de Pearson"
    )

    ax.set_title(
        "Integración financiera regional\n2012–2025",
        pad=20
    )

    guardar(
        fig,
        "figura_02_matriz_correlaciones.png",
        "Fuente: elaboración propia. Muestra general de "
        "2 832 intervalos sincronizados."
    )

    # ============================================================
    # 4. FIGURA 03 - VOLATILIDAD ANUAL
    # ============================================================

    volatilidad = pd.read_csv(
        TABLAS / "volatilidad_anual_regional.csv"
    )

    fig, ax = plt.subplots(figsize=(12, 6))

    for pais in orden:

        parcial = volatilidad[
            volatilidad["pais"].eq(pais)
        ].sort_values("anio")

        ax.plot(
            parcial["anio"],
            parcial["volatilidad_anual_referencial_pct"],
            color=COLORES[pais],
            linewidth=2,
            marker="o",
            markersize=4,
            label=ETIQUETAS[pais]
        )

    ax.axvspan(
        2019.65,
        2020.35,
        color="#94A3B8",
        alpha=0.18
    )

    ax.set_title(
        "Evolución del riesgo bursátil regional",
        loc="left"
    )

    ax.set_ylabel("Volatilidad anualizada referencial (%)")
    ax.set_xlabel("Año")
    ax.set_xticks(range(2012, 2026))
    ax.tick_params(axis="x", rotation=45)
    ax.set_ylim(bottom=0)

    ax.legend(
        frameon=False,
        ncol=4
    )

    guardar(
        fig,
        "figura_03_volatilidad_anual.png",
        "Fuente: elaboración propia. Anualización referencial "
        "mediante la raíz cuadrada de 252."
    )

    # ============================================================
    # 5. FIGURA 04 - BENEFICIO DE DIVERSIFICACION
    # ============================================================

    carteras = pd.read_csv(
        TABLAS / "riesgo_diversificacion_carteras.csv"
    )

    carteras = carteras[
        carteras["muestra"].eq("General")
    ].sort_values(
        "riesgo_intervalo_pct",
        ascending=True
    )

    nombres = {
        "Solo Peru": "Solo Perú",
        "Peru - Chile": "Perú – Chile",
        "Peru - Colombia": "Perú – Colombia",
        "Peru - Mexico": "Perú – México",
        "Alianza del Pacifico": "Alianza del Pacífico"
    }

    fig, ax = plt.subplots(figsize=(11, 6))

    colores = [
        "#1F8A70" if nombre == "Alianza del Pacifico"
        else "#2F75B5"
        for nombre in carteras["cartera"]
    ]

    barras = ax.barh(
        carteras["cartera"].map(nombres),
        carteras["riesgo_intervalo_pct"],
        color=colores,
        height=0.55
    )

    ax.bar_label(
        barras,
        fmt="%.4f%%",
        padding=7,
        fontweight="bold"
    )

    ax.invert_yaxis()

    ax.set_xlim(
        0,
        carteras["riesgo_intervalo_pct"].max() * 1.22
    )

    ax.set_title(
        "Reducción del riesgo mediante diversificación",
        loc="left"
    )

    ax.set_xlabel("Riesgo por intervalo sincronizado (%)")
    ax.grid(axis="y", visible=False)

    guardar(
        fig,
        "figura_04_diversificacion.png",
        "Fuente: elaboración propia. Carteras hipotéticas "
        "equiponderadas, rendimientos en moneda local."
    )

    # ============================================================
    # 6. VERIFICAR ARCHIVOS GENERADOS
    # ============================================================

    print("\n" + "=" * 60)
    print("GRAFICOS CIENTIFICOS GENERADOS")
    print("=" * 60)

    archivos = sorted(GRAFICOS.glob("figura_*.png"))

    for archivo in archivos:
        print(
            archivo.name,
            "|",
            round(archivo.stat().st_size / 1024, 2),
            "KB"
        )

    print("\nTotal de graficos:", len(archivos))
    print("Resolucion: 300 DPI")
    print("Carpeta:", GRAFICOS)
    print("PROCESO FINALIZADO")


def comprobar_resultados():
    # Comparación independiente con la base procesada y las salidas registradas en el notebook.
    import pandas as pd
    import numpy as np
    base = pd.read_csv(RAIZ/'datos_procesados/datos_procesados_2024200503I.csv', parse_dates=['fecha'])
    auditada = pd.read_csv(RAIZ/'pruebas_fuentes/base_regional_rendimientos_v5.csv', parse_dates=['fecha'])
    cols = ['cierre','rendimiento_log_preliminar','rendimiento_log_conservador','rendimiento_log_robusto']
    a=base.set_index(['pais','fecha']).sort_index()
    b=auditada.set_index(['pais','fecha']).sort_index()
    assert a.index.equals(b.index)
    for c in cols:
        assert np.allclose(a[c], b[c], rtol=1e-12, atol=1e-12, equal_nan=True), c
    tablas=RAIZ/'salidas/tablas_revisadas'
    corr=pd.read_csv(tablas/'sensibilidad_final_correlaciones.csv').set_index(['mercado','muestra'])
    riesgo=pd.read_csv(tablas/'sensibilidad_final_diversificacion.csv').set_index(['muestra','cartera'])
    dinamicas=pd.read_csv(tablas/'correlaciones_dinamicas.csv')
    assert len(dinamicas)==70896
    esperados={'Chile':(.360914,.356131,.354761),'Colombia':(.378626,.356399,.357627),'Mexico':(.383087,.378978,.380335)}
    for mercado, valores in esperados.items():
        for muestra, esperado in zip(['General','Conservadora','Robusta'],valores):
            actual=corr.loc[(mercado,muestra),'pearson']
            assert np.isclose(actual,esperado,rtol=0,atol=1e-6), (mercado,muestra,actual)
    for muestra,n,esperado in [('General',2832,28.038716),('Conservadora',2597,27.284300),('Robusta',2565,27.314945)]:
        fila=riesgo.loc[(muestra,'Alianza del Pacifico')]
        assert fila['observaciones']==n
        assert np.isclose(fila['reduccion_frente_peru_pct'],esperado,rtol=0,atol=1e-5)
    for nombre in ['figura_01_correlaciones_dinamicas.png','figura_02_matriz_correlaciones.png','figura_03_volatilidad_anual.png','figura_04_diversificacion.png']:
        assert (RAIZ/'salidas/graficos_preliminares'/nombre).stat().st_size>0
    print('CONTROLES NUMERICOS COINCIDENTES CON EL NOTEBOOK; 4 PNG generados.')


if __name__ == "__main__":
    args = argumentos(False)
    RAIZ = args.raiz.expanduser().resolve()
    ejecutar([verificar_base, correlaciones_originales, auditoria_influencia, correlaciones_corregidas, riesgo_y_diversificacion, sensibilidad_tres_muestras, graficos, comprobar_resultados])
