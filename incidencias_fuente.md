# Registro de incidencias de fuentes

## Informacion general

- Estudiante: Huaroc Cardenas Jordan Jose
- Matricula: 2024200503I
- Curso: Finanzas I
- Docente: Ciro Ivan Machacuay Meza
- Tema: S12 - Diversificacion y gestion del riesgo
- Periodo: 2012-2025
- Fecha de documentacion: 2026-11-30T11:27:13.193297-05:00

## 1. Yahoo Finance

Fuente: https://finance.yahoo.com/

Incidencia:
- Peru (^SPBLPGPT): HTTP 404.
- Chile (^IPSA): serie no disponible.
- Colombia (^COLCAP): serie no disponible.

Solucion:
Se utilizaron otras fuentes para estos mercados.
El indice mexicano (^MXX) se obtuvo mediante yfinance.

Estado: resuelto tecnicamente.
Autorizaciones de sustitucion: pendientes de acreditar.

## 2. Banco Central de Reserva del Peru

Fuente:
https://estadisticas.bcrp.gob.pe/

Serie consultada: PD38026MD.

Incidencia:
La API devolvio HTTP 403.

Tratamiento:
Se suspendieron las consultas a la ruta restringida.
Se utilizo la API de datos abiertos de la SMV.

No se eludieron las restricciones de acceso.

## 3. Bolsa de Valores de Lima

Fuente:
https://documents.bvl.com.pe/robots.txt

Incidencia:
HTTP 403 durante la verificacion de acceso.

Tratamiento:
Se suspendio la descarga automatizada desde ese servidor.

## 4. Superintendencia del Mercado de Valores

Fuente:
https://mvnet.smv.gob.pe/SMV.OData.Api/api/valores/Indices

Incidencia:
Algunas consultas devolvieron HTTP 200 sin cotizaciones,
con codigo -2146233088 y mensaje 108.

Tratamiento:
Se conservaron las respuestas originales.
Se recuperaron 16 cotizaciones mediante Datosmacro,
con 28 de 28 cierres coincidentes en el contraste inicial.

Los dias 6 y 7 de octubre de 2025 continuaron sin datos.
Se excluyo el rendimiento peruano del 9 de octubre de 2025.

## 5. Banco de la Republica de Colombia

Fuente:
https://www.banrep.gov.co/en/node/50428

Incidencias:
- Error de verificacion del certificado SSL en SUAMECA.
- Una descarga alternativa devolvio una pagina de mantenimiento.
- El Excel institucional no contenia COLCAP para 2012.

Tratamiento:
Se mantuvo activa la verificacion SSL.
Se obtuvo el Excel desde el servidor institucional alternativo.
Se complemento 2012 mediante Datosmacro.

## 6. Cotizacion faltante de Colombia

Fecha: 29/02/2012.

Incidencia:
Ausencia de la cotizacion en los archivos de Datosmacro.

Solucion:
Extraccion programatica de una publicacion de Semana.

Cierre recuperado: 1730.46 puntos.
Variacion publicada: 1.86%.

Se verifico la continuidad con los cierres anterior y posterior.

## 7. Cotizaciones incorrectas de Colombia

Periodo: 13/12/2022 al 21/12/2022.

Incidencia:
Siete cotizaciones anomalas presentes en el Excel original.

Evidencia:
Hoja Espanol-2022, fila 5, columnas 235 a 241.

Tratamiento:
Contraste con Datosmacro y correccion de siete cierres.
No se modifico el Excel institucional original.

Impacto:
- Pearson Peru-Colombia antes: 0.085424.
- Pearson Peru-Colombia despues: 0.378626.

## 8. Bolsa de Santiago

Fuente:
https://servicioscms.bolsadesantiago.com/

Incidencias:
Algunos boletines historicos devolvieron HTTP 404.
Posteriormente se obtuvo HTTP 403 al verificar robots.txt.

Tratamiento:
Se suspendieron las consultas restringidas.
Se utilizo el archivo historico de Findic.

Fuente complementaria:
https://findic.cl/csv/ipsa.zip

Se contrastaron las 22 cotizaciones de enero de 2025
con los valores previamente extraidos del boletin oficial.

El PDF original de esa prueba no se conservo tras
el reinicio del entorno de Colab.

## 9. Inconsistencias restantes de Peru

Se identificaron 313 diferencias entre las variaciones
publicadas y las calculadas mediante cierres consecutivos.

Se contrastaron 265 cierres de 13 meses:
- Coincidentes: 211.
- Discrepantes: 54.
- Fechas adicionales ausentes en la base: 6.

No se sustituyeron automaticamente los cierres.

Se definieron tres muestras:
general, conservadora y robusta.

## 10. Validacion de reproducibilidad

Los cuatro scripts se ejecutaron en una carpeta temporal
independiente, utilizando los originales almacenados.

Fecha de validacion: 30/11/2026.

Respaldo:
validaciones_scripts/20261130_111836_209414

Resultados:
- Cuatro scripts con codigo de salida 0.
- Observaciones: 13908.
- Variables: 50.
- Duplicados: 0.
- Rendimientos robustos: 13466.
- SHA-256 identico al notebook.

SHA-256:
a7c2aeedf4b64325423880492ebcbc2967383dc7c59f7bf6c7303c6913bd4527

La validacion no incluyo nuevas descargas desde Internet.

## 11. Limitaciones y asuntos pendientes

- Comparabilidad parcial de indices de precios y retorno total.
- Rendimientos expresados en moneda local.
- Calendarios bursatiles no certificados completamente.
- Discrepancias de Peru tratadas mediante sensibilidad.
- Autorizacion docente de fuentes sustitutas pendiente de acreditar.
- Permisos de redistribucion de fuentes complementarias pendientes.

El acceso HTTP exitoso no implica permiso de redistribucion.
No publicar archivos originales ni bases de terceros sin
verificar las condiciones correspondientes.

## 12. Inventario de evidencias

- `evidencias/log_extraccion_peru.csv`
  - SHA-256: `8837336d5610c44c585c40bb2fa5375edde8a3e18f1256c45b9ba060e3aae74a`
- `evidencias/log_datosmacro_colombia_2012.csv`
  - SHA-256: `7794d67312b90967e72507feaca4b9fb88664864dd4c11f3464c1450869ab127`
- `evidencias/log_complementario_peru.csv`
  - SHA-256: `b9379f0a37d211207e653f63e82ab6e3a8f822dc73c8c89ee5d6639f3dd32421`
- `evidencias/recuperacion_peru_octubre_2025.csv`
  - SHA-256: `0728fb547f79d8bc42b4717b0c926ac77873e82dfd7dd017bf6ad4aa072b92d8`
- `evidencias/comparacion_colcap_diciembre_2022.csv`
  - SHA-256: `49e2668cf30b8cfcd93179784544146b496167122b2186c31572cdf7e22d970b`
- `evidencias/correcciones_colcap_2022.csv`
  - SHA-256: `be30512f6d12604013c9f1bb0486ab2ab40eb92da9475dee906d20293f886524`
- `evidencias/auditoria_excel_original_colombia.csv`
  - SHA-256: `205998b2598292556ae8aa3d997aab813807eed61f4b1dd7427d1c9f846b18cf`
- `evidencias/auditoria_inconsistencias_peru.csv`
  - SHA-256: `e143c08c623cf2a1250f56ac89c969d24d9d890e8637b7c79b2b532292efa4c4`
- `evidencias/contraste_final_peru.csv`
  - SHA-256: `0b3f483dc1db07ce9d90249ef13cfcb7770082ae09ec415709868dc3f16960a6`
- `evidencias/coincidencia_mensual_peru.csv`
  - SHA-256: `2c44eefaae0bc9d20010a2782a454b4b385621c660ca0a5bf1fbad969ca1004e`
- `evidencias/cobertura_muestras_finales.csv`
  - SHA-256: `5a63e61e4272e6f4abcee4fc23a5062115303ed1dc3be537326408b0fe27d15a`
- `evidencias/inventario_scripts_validados.csv`
  - SHA-256: `9f28ff103d5dc5ad4f86fb43c327d4bb0bec0720a5c0d295eaa3e7a0a94a621d`
