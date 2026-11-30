# Huaroc Cardenas Jordan Jose
# Matrícula: 2024200503I
# Tema S12: Correlación dinámica entre el mercado peruano y los mercados de la Alianza del Pacífico
# Fecha de extracción: según log original por consulta; contraste 2026-11-30; nueva ejecución registrada en hora de Lima.
"""Descarga y extracción web. Fuentes originales del notebook; no consulta servidores bloqueados."""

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


def extraer_web():
    import requests, time, hashlib, json, io, zipfile, re
    import pandas as pd
    from bs4 import BeautifulSoup
    from urllib.parse import urlsplit
    from urllib.robotparser import RobotFileParser
    agente = 'InvestigacionFinanzasUNCP/1.0'
    fuentes = [
        ('https://d1b4gd4m8561gs.cloudfront.net/sites/default/files/paginas/inddiarios_new.xls','colombia/inddiarios_original.xls','xls'),
        ('https://findic.cl/csv/ipsa.zip','chile/IPSA_findic_original.zip','zip'),
        ('https://datosmacro.expansion.com/bolsa/colombia?dr=2013-01','colombia/datosmacro_2013_01_original.html','tabla'),
        ('https://datosmacro.expansion.com/bolsa/colombia?dr=2022-12','colombia/correccion_2022/COLCAP_2022-12_original.html','tabla'),
        ('https://www.semana.com/amp/accion-ecopetrol-cierra-nuevo-maximo-historico/145787/','colombia/COLCAP_2012-02-29_semana.html','articulo')
    ]
    for mes in range(1,13):
        p = f'2012-{mes:02d}'
        fuentes.append((f'https://datosmacro.expansion.com/bolsa/colombia?dr={p}',f'colombia/datosmacro_2012/COLCAP_{p}.html','tabla'))
    # Meses exactos seleccionados por las auditorías 60 y 72.
    for p in ['2022-08','2025-01','2012-05','2013-11','2014-02','2014-03','2017-12','2018-01','2020-06','2020-11','2021-04','2021-12','2022-12','2024-04','2024-09']:
        fuentes.append((f'https://datosmacro.expansion.com/bolsa/peru?dr={p}',f'peru/datosmacro/PERU_{p}.html','tabla'))
    evidencias = RAIZ / 'evidencias'; evidencias.mkdir(parents=True, exist_ok=True)
    sesion = requests.Session(); sesion.headers.update({'User-Agent': agente})
    robots = {}; inventario = []; filas = []
    for url, relativo, tipo in fuentes:
        archivo = RAIZ / 'pruebas_fuentes' / relativo
        archivo.parent.mkdir(parents=True, exist_ok=True)
        registro = {'url':url,'archivo':relativo,'fecha_control':datetime.now(ZoneInfo('America/Lima')).isoformat(),'http':None,'estado':'archivo existente'}
        try:
            if archivo.exists():
                contenido = archivo.read_bytes()
            else:
                if not args.descargar: raise FileNotFoundError(archivo)
                u=urlsplit(url); origen=f'{u.scheme}://{u.netloc}'
                if origen not in robots:
                    r=sesion.get(origen+'/robots.txt',timeout=30,allow_redirects=False)
                    registro['http_robots']=r.status_code
                    (evidencias / f'robots_reproduccion_{u.netloc}.txt').write_bytes(r.content)
                    if r.status_code != 200: raise RuntimeError('Reglas de acceso no verificables; detener')
                    robot=RobotFileParser(); robot.parse(r.text.splitlines()); robots[origen]=robot
                if not robots[origen].can_fetch(agente,url): raise RuntimeError('Ruta restringida')
                time.sleep(5)
                r=sesion.get(url,timeout=120,allow_redirects=False); registro['http']=r.status_code
                if r.status_code != 200: raise RuntimeError(f'HTTP {r.status_code}; detener')
                contenido=r.content; registro['estado']='descargado'
            registro['sha256']=hashlib.sha256(contenido).hexdigest()
            if tipo=='xls':
                xls=pd.ExcelFile(io.BytesIO(contenido),engine='xlrd'); registro['registros']=len(xls.sheet_names)
            elif tipo=='zip':
                with zipfile.ZipFile(io.BytesIO(contenido)) as z:
                    nombres=[n for n in z.namelist() if n.lower().endswith('.csv')]
                    if len(nombres)!=1: raise RuntimeError('ZIP ambiguo')
                    with z.open(nombres[0]) as f:
                        tabla=pd.read_csv(f,sep=None,engine='python',encoding='utf-8-sig')
                    registro['registros']=len(tabla)
            elif tipo=='tabla':
                soup=BeautifulSoup(contenido,'html.parser'); parcial=[]
                for tabla in soup.find_all('table'):
                    encabezados={th.get_text(strip=True).lower() for th in tabla.find_all('th')}
                    if not {'fecha','puntos'}.issubset(encabezados): continue
                    for tr in tabla.find_all('tr'):
                        celdas=tr.find_all('td')
                        if len(celdas)==3:
                            fecha,puntos,variacion=[c.get_text(strip=True) for c in celdas]
                            parcial.append({'archivo':relativo,'url':url,'fecha_original':fecha,'puntos_original':puntos,'variacion_original':variacion})
                if not parcial: raise RuntimeError('No se encontró tabla histórica')
                filas.extend(parcial); registro['registros']=len(parcial)
            else:
                soup=BeautifulSoup(contenido,'html.parser'); texto=soup.get_text(' ',strip=True)
                patron=r'Colcap\s*\)\s*cerr[oó].{0,100}?([\d.]+,\d+)\s*unidades.{0,100}?aumento del\s*([\d,]+)\s*%'
                m=re.search(patron,texto,flags=re.I)
                if not m or not re.search(r'29\s+de\s+febrero\s+de\s+2012',texto,flags=re.I): raise RuntimeError('Cotización o fecha no encontrada')
                filas.append({'archivo':relativo,'url':url,'fecha_original':'29/02/2012','puntos_original':m.group(1),'variacion_original':m.group(2)})
                registro['registros']=1
            if not archivo.exists(): archivo.write_bytes(contenido)
            print(relativo,registro['estado'],registro['registros'],registro['sha256'])
        except Exception as error:
            registro['estado']='incidencia'; registro['error']=str(error)
            raise
        finally:
            inventario.append(registro)
            pd.DataFrame(inventario).to_csv(evidencias/'inventario_web_reproduccion.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(filas).to_csv(evidencias/'extraccion_web_reproduccion.csv',index=False,encoding='utf-8-sig')


if __name__ == "__main__":
    args = argumentos(True)
    RAIZ = args.raiz.expanduser().resolve()
    ejecutar([extraer_web])
