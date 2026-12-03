# Sprint 05 — Parte A: resultados

**Fecha:** 3 de diciembre de 2026
**Duración:** 20 min estimados / ≈60 min reales

## 1. Objetivo

Generar `resultados.json` y `RESULTADOS.md` con datos reales, reutilizando el
mismo código de análisis de la API. El comando calcula la superficie de «Los
Pinarejos», las parcelas que ocupa, las dos parcelas por referencia catastral y el
rechazo de la finca dudosa. Si el Catastro falla, no escribe resultados parciales.

## 2. Archivos

**Nuevos**

| Archivo | Contenido |
|---|---|
| `backend/src/app/parte_a.py` | Cálculo de los cuatro casos y redacción de los entregables |
| `backend/scripts/resultados.py` | Comando de entrada de la Parte A |
| `backend/tests/unit/test_parte_a.py` | 9 tests sin red con `httpx.MockTransport` |
| `resultados.json` | Salida real del comando |
| `RESULTADOS.md` | Salida real del comando |
| `docs/sprints/sprint-05.md` | Este informe |

**Modificados**

| Archivo | Cambio |
|---|---|
| `backend/src/app/services.py` | Expone `area_comun_m2` y el análisis geométrico ya calculado |
| `backend/Dockerfile` | Copia `scripts/` en la imagen |
| `docker-compose.yml` | Monta la raíz del repositorio en `/repo` para escribir los entregables |
| `README.md` | Estado, comando de la Parte A, estructura y limitaciones |

No se añadieron dependencias. No se tocó el frontend ni el contrato de la API.

## 3. Criterios de aceptación

| # | Criterio | RF | Resultado |
|---|---|---|---|
| 1 | `resultados.json` tiene exactamente las claves del enunciado | RF-01 | ✔ |
| 2 | Superficie de la finca en hectáreas | RF-02 | ✔ |
| 3 | Parcelas con `refcat`, `ha_dentro`, `pct_finca` y `pct_parcela` | RF-03 | ✔ |
| 4 | Dos parcelas por refcat comparadas con `cp:areaValue` | RF-04 | ✔ |
| 5 | Finca dudosa rechazada con motivo, sin reparar | RF-05 | ✔ |
| 6 | Sin CRS → rechazo, sin asumir un valor por defecto | RF-07 | ✔ |
| 7 | Mismo cálculo que la API: `services.analizar_finca` | RF-01/03 | ✔ |
| 8 | Si el Catastro falla, código 1 y ningún archivo | RF-09 | ✔ |
| 9 | Tests sin Catastro real | RF-10 | ✔ |
| 10 | `RESULTADOS.md` explica método, comprobaciones y diferencias | RF-12 | ✔ |
| 11 | Suite completa y Ruff en verde | Calidad | ✔ |

## 4. Decisiones técnicas

### Una sola implementación del cálculo

`parte_a.py` no replica ninguna regla geográfica. Llama a
`services.analizar_finca` para la finca y a `catastro.consultar_por_refcat` para
las dos parcelas sueltas. Para poder comprobar el residuo de las sumas sin volver
a medir, `services` expone dos datos que ya calculaba:

- `ParcelaAnalizada.area_comun_m2`: área común sin redondear, además de las
  hectáreas publicadas.
- `ResultadoAnalisis.analisis_geometrico`: huso, EPSG, área UTM y área geodésica
  de la finca.

Así, el JSON y el informe salen del mismo resultado que devolvería la API.

### Medida de las dos parcelas sueltas

La geometría del Catastro se mide con `geo.analizar` en su propio huso UTM
ETRS89, igual que la finca. Se compara con `cp:areaValue` y se muestra también el
área geodésica como contraste. No se ajusta ningún valor para que coincida.

### Finca dudosa

El WKT dudoso se pasa dos veces por `geo.analizar`:

1. con `EPSG:23030`, para comprobar que se rechaza por intersección consigo mismo;
2. con CRS `None`, para comprobar que se rechaza por falta de sistema de
   coordenadas.

Si alguna de las dos llamadas lo aceptara, el comando falla en lugar de publicar
un resultado falso. No se usa `buffer(0)` ni `make_valid`.

### Formato y redondeo

- Hectáreas y porcentajes: **4 decimales**, como en la API (decisión P2).
- Superficies de `otras_parcelas`: **2 decimales**, en m².
- Las claves y su anidación son las del enunciado, sin añadidos.
- `finca_dudosa.superficie_ha` es `null` y `aceptada` es `false`.

### Ejecución sin resultados parciales

El comando calcula **todo** antes de escribir nada. Si el Catastro devuelve
`vacio` o `fallida`, o si una de las dos referencias no se puede consultar, lanza
`ErrorParteA`, termina con código 1 y no crea el directorio de salida. Se
comprobó apuntando `CATASTRO_WFS_URL` a un puerto cerrado.

## 5. Resultados reales

Ejecución:

```bash
docker compose run --rm backend python scripts/resultados.py
```

```text
Escritos /repo/resultados.json y /repo/RESULTADOS.md
```

### Los Pinarejos

| Comprobación | Resultado real |
|---|---|
| Superficie publicada | **13,6 ha** |
| Área UTM `EPSG:25830` | 135.999,51 m² |
| Área geodésica (GRS80) | 136.088,05 m² |
| Parcelas con superficie dentro | **14** |
| Suma de `ha_dentro` | **13,6000 ha** |
| Suma de `pct_finca` | **100,0006 %** |
| Desviación respecto a 100 % | 0,0006 puntos |
| Suma de áreas comunes | 136.000,26 m² |
| Residuo frente al área UTM | **0,75 m²** |
| `pct_finca` mínimo / máximo | 0,1203 % / 20,3485 % |
| `pct_parcela` máximo | 100,0 % |

La suma de porcentajes **no se fuerza** a 100 %. El residuo de 0,75 m² procede de
medir la finca por ED50 → UTM y las partes comunes por ED50 → ETRS89 → UTM. Es
0,0006 % de la superficie y se documenta sin corregirlo.

### Parcelas por referencia

| Refcat | Zona | `areaValue` (m²) | Calculada UTM (m²) | Geodésica (m²) | Diferencia | % |
|---|---|---:|---:|---:|---:|---:|
| `27023A14100219` | Lugo (`EPSG:25829`) | 18.409,00 | 18.412,72 | 18.421,70 | +3,72 m² | 0,0202 % |
| `38043A01700438` | Tenerife (`EPSG:25828`) | 1.944.084,00 | 1.944.105,31 | 1.944.766,11 | +21,31 m² | 0,0011 % |

En Lugo, la medida UTM y la geodésica difieren en −8,99 m²; en Tenerife, en
−660,79 m². Esa diferencia cuantifica el distinto método de medida (proyección
frente a elipsoide). La diferencia con `areaValue` no se atribuye a ninguna causa:
el WFS no documenta cómo se obtiene el valor declarado y no se ajusta ninguno de
los tres números.

### Finca dudosa

| Intento | Resultado | Motivo real |
|---|---|---|
| Con `EPSG:23030` | Rechazada | «La geometría no es válida: el límite se cruza consigo mismo (Self-intersection[578150 4456150]). No se repara automáticamente porque cambiaría la superficie.» |
| Sin CRS | Rechazada | «Falta el sistema de coordenadas. Indica el código EPSG de la geometría, por ejemplo «EPSG:23030».» |

### Ruta de fallo

Con `CATASTRO_WFS_URL=http://127.0.0.1:9/wfs`:

```text
Error de la Parte A: El Catastro no devolvió las parcelas de Los Pinarejos (estado fallida): No se pudo conectar con el Catastro.
No se ha escrito ningún resultado.
CODIGO=1
SIN_DIRECTORIO
```

### Validación del JSON

```text
claves: ['superficie_ha', 'parcelas', 'otras_parcelas', 'finca_dudosa']
superficie_ha: 13.6 float
parcelas: 14
suma ha_dentro: 13.6
suma pct_finca: 100.0006
claves parcela: ['refcat', 'ha_dentro', 'pct_finca', 'pct_parcela']
otras: ['27023A14100219', '38043A01700438']
dudosa: False None True
JSON valido y con la estructura exacta
```

## 6. Tests y calidad

```text
$ docker compose run --rm backend pytest
67 passed, 1 warning in 4.94s

$ docker compose run --rm backend ruff check .
All checks passed!

$ docker compose run --rm backend ruff format --check .
19 files already formatted
```

El warning es el mismo de Starlette/AnyIO de sprints anteriores.

| Test unitario | Qué comprueba |
|---|---|
| `test_json_tiene_la_estructura_exacta_del_enunciado` | claves, anidación y tipos del JSON |
| `test_la_superficie_de_los_pinarejos_sale_del_mismo_calculo_que_la_api` | 13,6 ha y reutilización del análisis |
| `test_parcela_que_cubre_la_finca_da_cien_por_ciento` | porcentajes coherentes con la superficie |
| `test_otras_parcelas_comparan_area_value_y_usan_su_huso` | husos 29 y 28, áreas y `areaValue` |
| `test_la_finca_dudosa_se_rechaza_con_y_sin_crs` | motivos reales de rechazo |
| `test_catastro_caido_no_escribe_resultados_parciales` | código 1 y directorio vacío |
| `test_fallo_al_consultar_una_referencia_aborta_el_conjunto` | no se publica un conjunto incompleto |
| `test_escribe_json_valido_y_markdown_con_las_comprobaciones` | JSON legible y contenidos del informe |
| `test_ejecutar_con_datos_correctos_devuelve_cero` | camino de éxito del comando |

Los tests usan `httpx.MockTransport` y geometrías sintéticas. No dependen del WFS
real ni de PostgreSQL.

## 7. Limitaciones

- **Fotografía del Catastro:** el parcelario puede cambiar; el JSON se regenera
  ejecutando el comando.
- **Sin paginación:** si la respuesta llega truncada, la capa es `fallida` y el
  comando no publica nada.
- **Residuo de transformación** de 0,75 m² en 13,6 ha. Documentado, no corregido.
- **`areaValue` no se corrige:** se publica junto al valor geométrico.
- **La suma de porcentajes puede no ser 100 %:** huecos, solapes y diferencias de
  transformación se reflejan tal cual.
- **El comando necesita Internet**, aunque los tests no.

## 8. Resumen

**Hecho:** Parte A completa y reproducible. `resultados.json` y `RESULTADOS.md`
salen de una ejecución real contra el WFS del Catastro, reutilizando
`services.analizar_finca` sin duplicar cálculos. 9 tests nuevos, 67 en total,
Ruff limpio y comprobada la ruta de fallo sin archivos parciales.

**No hecho:** frontend, `AI_LOG.md` y cierre documental. No se ha hecho push.

**Siguiente paso:** Sprint 6, interfaz React con formulario, listado y mapa
Leaflet usando las geometrías que ya devuelve la API.
