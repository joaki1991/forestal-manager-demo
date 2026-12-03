# Sprint 03 — Cliente del Catastro

**Fecha:** 3 de diciembre de 2026
**Duración:** 50 min estimados / ≈55 min reales

## 1. Objetivo

Tener `catastro.py` como cliente puro del WFS del Catastro: consultar parcelas por
`bbox` y por `refcat`, interpretar el GML y devolver siempre uno de los tres
estados (`ok`, `vacio`, `fallida`) con un motivo legible. Sin FastAPI, sin
SQLAlchemy y sin red en los tests.

## 2. Archivos

| Archivo | Cambio |
|---|---|
| `backend/src/app/catastro.py` | Nuevo: cliente WFS, parseo GML y clasificación |
| `backend/tests/unit/test_catastro.py` | Nuevo: 20 tests unitarios |
| `backend/tests/fixtures/catastro_ok.xml` | 3 parcelas sintéticas: simple, con hueco y multiparte |
| `backend/tests/fixtures/catastro_vacio.xml` | `ExceptionReport` con «No records founded» |
| `backend/tests/fixtures/catastro_error.xml` | `ExceptionReport` distinto |
| `backend/tests/fixtures/catastro_featurecollection_vacia.xml` | Colección sin parcelas |
| `backend/tests/fixtures/catastro_incompleto.xml` | Primera parcela válida y segunda sin geometría |
| `backend/tests/fixtures/catastro_geometria_invalida.xml` | Primera válida y segunda autointersectada |
| `backend/tests/fixtures/catastro_prefijos.xml` | Mismos namespaces con prefijos distintos |
| `backend/tests/fixtures/catastro_malformado.xml` | XML truncado |
| `AGENTS.md` | Cierra **P3** |

`config.py` no se toca: `CATASTRO_WFS_URL` ya existía. Tampoco se añaden
dependencias: `httpx` ya estaba en el proyecto.

## 3. Criterios de aceptación

| # | Criterio | RF | Resultado |
|---|---|---|---|
| 1 | `bbox` en orden `LAT_MIN,LON_MIN,LAT_MAX,LON_MAX` | RF-08 | ✔ |
| 2 | `posList` invertido a `(lon, lat)` solo en la frontera | RF-08 | ✔ |
| 3 | Consulta por `refcat` con `STOREDQUERIE_ID=GetParcel` | RF-09 | ✔ |
| 4 | `FeatureCollection` con parcelas → `ok` | RF-09 | ✔ |
| 5 | «No records founded» → `vacio` | RF-09 | ✔ |
| 6 | Otro error, HTTP ≠ 200, no XML o timeout → `fallida` | RF-09 | ✔ |
| 7 | El estado no se deduce del código HTTP | RF-09 | ✔ |
| 8 | URL configurable, sin URL a fuego en el cliente | RF-09 | ✔ |
| 9 | Timeout acotado y sin reintentos | RF-09 | ✔ |
| 10 | Tests sin red ni Catastro real | RF-10 | ✔ |
| 11 | Sin dependencias de FastAPI ni SQLAlchemy | Arquitectura | ✔ |
| 12 | Sin reparar geometrías de parcela | §6.6 | ✔ |
| 13 | `numberMatched` y `numberReturned` distintos → `fallida` | RF-09 | ✔ |

## 4. Decisiones técnicas

### Transporte y tests (cierra P3)

Se usa `httpx` con un `httpx.Client` inyectable. En producción, si no se inyecta
cliente, el módulo crea uno con `timeout=10 s`. En los tests se inyecta un cliente
con `httpx.MockTransport`, de modo que se ejercita la construcción real de la
petición —URL, parámetros y codificación— sin abrir puertos ni tocar la red.
Queda cerrada la decisión **P3** a favor del transporte simulado.

### Estructura real del GML

El servicio real devuelve:

```text
wfs:FeatureCollection
└── wfs:member
    └── cp:CadastralParcel
        ├── cp:areaValue (uom="m2")
        ├── cp:nationalCadastralReference
        └── cp:geometry
            └── gml:MultiSurface
                └── gml:surfaceMember > gml:Surface > gml:patches
                    └── gml:PolygonPatch
                        ├── gml:exterior > gml:LinearRing > gml:posList
                        └── gml:interior > gml:LinearRing > gml:posList
```

El parser recorre `PolygonPatch` (y admite `gml:Polygon` como alternativa),
construye un `Polygon` por parche con sus huecos y devuelve `MultiPolygon` cuando
hay varios. Los namespaces se resuelven por **nombre local**, no por prefijo, así
que `cp:`/`cp2:` o el namespace por defecto dan igual.

### Frontera lat/lon

- El `bbox` se construye con `(miny, minx, maxy, maxx)`: latitud antes que longitud.
- Cada `posList` se lee como pares `(lat, lon)` y se invierte a `(lon, lat)`.
- El resto del proyecto —Shapely, `geo.py`, el futuro mapa— sigue usando `(lon, lat)`.

La inversión está concentrada en `_leer_anillo` y en `consultar_por_bbox`.

### Clasificación por contenido

| Respuesta | Estado | `motivo` |
|---|---|---|
| `FeatureCollection` con ≥ 1 parcela válida | `ok` | `None` |
| `FeatureCollection` sin parcelas | `vacio` | `None` |
| `FeatureCollection` con recuentos declarados distintos | `fallida` | respuesta incompleta |
| `ExceptionReport` con «No records founded» (sin distinguir mayúsculas) | `vacio` | `None` |
| Cualquier otro `ExceptionReport` | `fallida` | texto del servicio, recortado |
| HTTP ≠ 200 | `fallida` | código HTTP |
| Cuerpo no XML o XML mal formado | `fallida` | mensaje claro |
| Timeout o error de conexión | `fallida` | mensaje claro |
| Parcela incompleta o geometría inválida | `fallida` | motivo concreto |

Si una parcela falla, se descarta **toda** la respuesta: `parcelas` queda vacía.
No se devuelven resultados parciales.

### Detección de truncamiento

El WFS publica `numberMatched` y `numberReturned` en la raíz de la
`FeatureCollection`. Si ambos están presentes y no coinciden, la respuesta se
clasifica como `fallida` y el motivo indica cuántas parcelas esperaba el servicio y
cuántas entregó. No se pagina ni se reintenta: se prefiere una capa `fallida` a
analizar la finca sobre datos incompletos. Si falta alguno de los dos atributos, no
se puede comprobar y se mantiene el comportamiento anterior.

### Validación de datos

- `nationalCadastralReference` obligatoria y no vacía.
- `areaValue` obligatoria, numérica, finita y mayor que cero.
- `uom` debe ser `m2` (o estar ausente); otra unidad se rechaza.
- `posList` debe tener al menos tres pares y un número par de valores.
- Solo se admite `srsDimension="2"`; la dimensión 3 se rechaza con motivo.
- El polígono debe ser válido y tener área positiva. **No se repara**: se usa
  `explain_validity` para explicar el problema.

### Detalles de implementación

- Se parsea desde `respuesta.content` (bytes), no desde `.text`, para que
  `ElementTree` respete la declaración `ISO-8859-1` del XML real.
- El timeout es una constante de módulo (`10 s`); no hay reintentos ni caché.
- La URL por defecto es `settings.catastro_wfs_url`; se puede inyectar otra para
  pruebas o para apuntar a un stub.
- El cliente no importa FastAPI ni SQLAlchemy.

## 5. Contraste con el servicio real

El contenedor tiene salida a Internet y el servicio respondió, así que **no fue
necesario** el plan alternativo con fixtures basados solo en el enunciado. Las
comprobaciones se hicieron contra el WFS real y no se versionó ningún dato real.

Finca «Los Pinarejos» reproyectada a EPSG:4258; bbox
`(-2,086795, 40,247721, -2,081480, 40,251366)`:

| Comprobación | Resultado real |
|---|---|
| Respuesta HTTP | 200, 43.340 bytes |
| `numberMatched` / `numberReturned` | 19 / 19 |
| Parcelas interpretadas | 19 de 19 |
| Referencias únicas | ✔ |
| Geometrías válidas y con área > 0 | ✔ |
| Tipos de geometría | `Polygon` |
| Primer `areaValue` | 27.170 m² |
| Primer vértice en `(lon, lat)` | (−2,081975, 40,247075) |
| Ruta de producción sin cliente inyectado | `ok`, 19 parcelas, timeout de 10 s suficiente |

Consulta por referencia del enunciado (`27023A14100219`, Lugo):

| Comprobación | Resultado real |
|---|---|
| Estado | `ok` |
| Parcelas | 1 |
| `areaValue` | 18.409 m² |
| Geometría | `Polygon` válido |
| Bounds | (−7,620538, 42,928836, −7,618714, 42,931002) |

Consulta sin registros (rectángulo en el Atlántico):

| Comprobación | Resultado real |
|---|---|
| Estado | `vacio` |
| Parcelas | 0 |
| `motivo` | `None` |

Esto confirma la estructura del GML, el orden lat/lon del `posList`, la
clasificación por contenido y el parseo de una respuesta de 43 KB con 19 parcelas.

## 6. Tests y calidad

```text
$ docker compose run --rm backend pytest tests/unit/test_catastro.py -q
....................                                                     [100%]
20 passed
```

```text
$ docker compose run --rm backend pytest
39 passed, 1 warning in 3.19s
```

```text
$ docker compose run --rm backend ruff check .
All checks passed!

$ docker compose run --rm backend ruff format --check .
13 files already formatted
```

El warning es el mismo de Starlette/AnyIO documentado en sprints anteriores.

| Test | Qué comprueba |
|---|---|
| `test_bbox_se_envia_en_orden_latitud_longitud` | `bbox` exacto `lat,lon,lat,lon` |
| `test_poslist_se_invierte_a_longitud_latitud` | bounds en `(lon, lat)`, falla si se invierte |
| `test_varias_parcelas_se_interpretan_todas` | 3 parcelas, áreas y tipos |
| `test_featurecollection_vacia_es_vacio` | colección sin miembros → `vacio` |
| `test_respuesta_truncada_es_fallida` | `numberMatched=2` y `numberReturned=1` → `fallida` |
| `test_sin_recuentos_se_mantiene_el_comportamiento` | sin atributos de recuento → `ok` |
| `test_exceptionreport_sin_registros_es_vacio` | «No records founded» → `vacio` |
| `test_exceptionreport_distinto_es_fallida` | otro error → `fallida` |
| `test_http_no_200_es_fallida` | 500 con XML válido → `fallida` |
| `test_xml_malformado_es_fallida` | XML truncado |
| `test_respuesta_no_xml_es_fallida` | texto plano |
| `test_timeout_es_fallida` | `TimeoutException` simulada |
| `test_error_de_conexion_es_fallida` | `ConnectError` simulado |
| `test_consulta_por_refcat_usa_storedquerie` | `STOREDQUERIE_ID=GetParcel` y `refcat` |
| `test_parcela_incompleta_deja_la_respuesta_en_fallida` | sin geometría y sin resultados parciales |
| `test_geometria_invalida_deja_la_respuesta_en_fallida` | lazo, sin reparación y sin parciales |
| `test_los_namespaces_no_dependen_del_prefijo` | prefijos `wfs2`/`cp2`/`gml2` |
| `test_poslist_de_dimension_3_es_fallida` | dimensión 3 rechazada |
| `test_area_no_numerica_es_fallida` | `areaValue` no numérico |
| `test_unidad_de_superficie_distinta_de_m2_es_fallida` | `uom="km2"` rechazada |

## 7. Limitaciones

- **Solo `posList` 2D.** El servicio real devuelve dimensión 2; una respuesta 3D se
  rechaza en lugar de interpretarse a medias.
- **Sin paginación, con detección de truncamiento.** Si el WFS publica
  `numberMatched` y `numberReturned` y no coinciden, la respuesta es `fallida`.
  Si falta alguno de los dos atributos, no se puede comprobar y se interpreta lo
  recibido. No se hacen peticiones adicionales para completar la respuesta.
- **Cualquier parcela inválida invalida la capa.** Es deliberado: se prefiere
  `fallida` a analizar una finca con parcelas descartadas en silencio.
- **`uom` distinto de `m2` se rechaza**, para no mezclar unidades.
- **Timeout de 10 s sin reintentos.** Un servicio lento produce `fallida`; es
  preferible a bloquear el alta.
- **La estructura del GML puede cambiar.** Los tests usan fixtures sintéticos con
  la estructura observada el 3 de diciembre de 2026; el contraste real está
  documentado, pero no se ejecuta en la suite.
- **El recorte exacto todavía no existe.** La consulta por bbox devuelve parcelas
  que solo tocan el rectángulo; la intersección con el polígono de la finca y los
  porcentajes son del Sprint 4.

## 8. Resumen

**Hecho:** cliente WFS completo, con consulta por bbox y por referencia, parseo de
GML 3.2 con huecos y multiparte, tres estados, motivos legibles y 20 tests sin
red. P3 cerrado.

**No hecho:** intersección con la finca, porcentajes, persistencia de la capa y API
de alta (Sprint 4). Tampoco se ha tocado el frontend.

**Siguiente paso:** `POST /fincas` en el Sprint 4, reutilizando `geo.analizar` y
este cliente, con la capa `catastro` guardada aunque el servicio falle.
