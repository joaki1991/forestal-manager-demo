# Sprint 04 — Alta de fincas y análisis

**Fecha:** 3 de diciembre de 2026
**Duración:** 60 min estimados / ≈70 min reales

## 1. Objetivo

Dar de alta una finca de principio a fin: validar la entrada, calcular la
superficie, consultar el Catastro por el rectángulo, recortar cada parcela contra
el polígono exacto, calcular los porcentajes y guardar el resultado. Si el
Catastro falla, la finca se guarda igualmente con la capa `catastro` en estado
`fallida`.

## 2. Archivos

**Nuevos**

| Archivo | Contenido |
|---|---|
| `backend/src/app/services.py` | Análisis puro y alta con persistencia |
| `backend/tests/unit/test_servicios.py` | 9 tests de recorte y porcentajes |
| `backend/tests/integration/test_alta_finca.py` | 10 tests del contrato de `POST /fincas` |
| `docs/sprints/sprint-04.md` | Este informe |

**Modificados**

| Archivo | Cambio |
|---|---|
| `backend/src/app/schemas.py` | `FincaCreate`, `ParcelaRecortada` y campos extra del mapa |
| `backend/src/app/models.py` | Columnas `geometria_wgs84_wkt` y `parcelas_recortadas` |
| `backend/src/app/api.py` | `POST /fincas` y dependencia del cliente del Catastro |
| `backend/src/app/main.py` | Errores de dominio y de validación como `{"detail": "<texto>"}` |
| `backend/src/app/geo.py` | Constante `EPSG_WGS84` |
| `backend/tests/integration/conftest.py` | Recreación del esquema de la BD de test |
| `AGENTS.md` | Cierra **P2** y **P5** |
| `README.md` | Estado, endpoints, estructura y limitaciones |

No se añadieron dependencias, endpoints ni cambios en `catastro.py`.

## 3. Criterios de aceptación

| # | Criterio | RF | Resultado |
|---|---|---|---|
| 1 | `POST /fincas` válido → 201 con la finca completa | RF-06 | ✔ |
| 2 | Superficie con `geo.analizar`, en ha y 4 decimales | RF-02 | ✔ |
| 3 | Solo parcelas con intersección de área > 0 | RF-03 | ✔ |
| 4 | `ha_dentro`, `pct_finca` y `pct_parcela` correctos | RF-03 | ✔ |
| 5 | Las sumas cuadran cuando la cobertura es completa | RF-03 | ✔ |
| 6 | Sin CRS → 422 con `detail` de texto y sin fila | RF-07 | ✔ |
| 7 | Geometría inválida → 422, sin reparar y sin fila | RF-07 | ✔ |
| 8 | Catastro `ok` → parcelas y capa `ok` | RF-09 | ✔ |
| 9 | Catastro `vacio` → 201, sin parcelas, capa `vacio` | RF-09 | ✔ |
| 10 | Catastro `fallida` → 201, finca guardada y motivo | RF-09 | ✔ |
| 11 | Cliente inyectable y tests sin red | RF-09/10 | ✔ |
| 12 | Listado y detalle siguen el contrato tras el alta | RF-06 | ✔ |
| 13 | Errores de entrada como `{"detail": "<texto>"}` | RF-06/07 | ✔ |
| 14 | Geometrías para el mapa en campos independientes | RF-11 | ✔ |
| 15 | Suite completa y Ruff en verde | Calidad | ✔ |

## 4. Decisiones técnicas

### Recorte en EPSG:4258 y medida en UTM

La finca y las parcelas se intersecan en **EPSG:4258**, el CRS común que entrega
el Catastro, y solo después se reproyecta la parte común al UTM del huso para
medirla.

La primera implementación recortaba en UTM, proyectando la finca y cada parcela
por separado. Los tests sintéticos detectaron el problema: dos parcelas que
cubren la finca sin solaparse sumaban **5 m² menos** que la finca, porque los
bordes compartidos se proyectaban dos veces y dejaban rendijas de uno o dos
metros cuadrados. Recortar en 4258 elimina ese artefacto: la intersección es
exacta en el CRS en el que coinciden los datos.

Queda un residuo menor por los dos caminos de transformación: la superficie de la
finca se calcula ED50 → UTM directamente, mientras que las partes comunes pasan
por ED50 → ETRS89 → UTM. En «Los Pinarejos» la diferencia es de **0,76 m² sobre
136.000 m²** (0,0006 %). No se corrige ni se fuerza: se documenta.

### Porcentajes

- `pct_finca = área común / área de la finca × 100`.
- `pct_parcela = área común / área de la parcela entera reproyectada × 100`.
- Denominador de `pct_parcela`: la superficie geométrica de la parcela, **no**
  `cp:areaValue`. La comparación con `areaValue` es la pregunta 3 de la Parte A.
- Redondeo a **4 decimales**, igual que las hectáreas.
- **No se fuerza la suma a 100 %.** En tests con cobertura completa y sin solapes
  se comprueba que suma 100 ± 0,001. En producción puede haber huecos o solapes y
  se reflejan tal cual. La suma real de «Los Pinarejos» fue 100,0006 %.

### Componentes poligonales y huecos

La intersección puede ser una `GeometryCollection` con líneas o puntos. Se
conservan solo los componentes poligonales, con sus anillos interiores, y se
consolidan con `unary_union` para evitar multipolígonos inválidos. No se modifica
ninguna geometría de entrada ni se pierde superficie; la consolidación no altera
el área. Los tests cubren polígono con hueco, multipolígono de dos partes y
parcela mayor que la finca.

### Persistencia y contrato

- `parcelas` guarda **exactamente** `refcat`, `ha_dentro`, `pct_finca` y
  `pct_parcela`.
- Campos extra de primer nivel, permitidos por el enunciado:
  - `geometria_wgs84`: WKT de la finca en **EPSG:4326** para Leaflet.
  - `parcelas_recortadas`: `[{refcat, geometria_wgs84}]`, la parte de cada
    parcela dentro de la finca, también en **EPSG:4326**.
- Las geometrías de mapa no se usan para medir; las superficies salen siempre del
  UTM.
- `parcelas` se ordena por `refcat` para que la respuesta sea reproducible.
- La finca se guarda con `geometria_wkt` original y el CRS normalizado.

### Fallo del Catastro

`analizar_finca` nunca lanza una excepción por el Catastro: devuelve la capa en
`ok`, `vacio` o `fallida`. `crear_finca` persiste en los tres casos. Un error de
la finca (CRS o geometría) sí lanza `ErrorGeoespacial` y no se guarda nada.

### Errores de entrada

`ErrorGeoespacial` y `RequestValidationError` se traducen a **422** con
`{"detail": "<texto>"}`. Los mensajes de Pydantic se resumen en español y se
indica el campo. Se añadieron límites: nombre de 1 a 200 caracteres (sin espacios
sobrantes) y WKT de hasta 100.000 caracteres.

### Esquema sin Alembic

Se añadieron dos columnas, así que hubo que recrear el volumen de desarrollo. Se
comprobó antes que la base tenía **0 fincas**: no se perdió ningún dato. La base
de test se recrea desde `conftest.py` en cada sesión (`drop_all` + `create_all`),
de modo que el esquema siempre coincide con los modelos.

## 5. Prueba real de alta

`docker compose down -v` y `docker compose up -d` para aplicar el esquema. Alta de
«Los Pinarejos» por HTTP contra el WFS real:

```json
{"nombre": "Los Pinarejos", "geometria": "POLYGON ((577778.48 ...))", "crs": "EPSG:23030"}
```

| Comprobación | Resultado real |
|---|---|
| `POST /fincas` | **201** |
| `superficie_ha` | **13,6** |
| Capa | `{"capa": "catastro", "estado": "ok", "motivo": null}` |
| Parcelas con superficie dentro | **14** |
| Suma de `ha_dentro` | **13,6** (diferencia 0,0 con la superficie) |
| Suma de `pct_finca` | **100,0006 %** (no forzada) |
| `pct_finca` mínimo / máximo | 0,1203 % / 20,3485 % |
| `pct_parcela` mínimo / máximo | 0,7908 % / 100,0 % |
| `pct_parcela` > 100 % | Ninguna |
| Geometría de la finca y 14 recortes | Todos válidos |
| `GET /fincas` | `[{id: 1, nombre: "Los Pinarejos", superficie_ha: 13.6}]` |
| `GET /fincas/1` | Idéntico a la respuesta del alta |

La consulta por rectángulo devolvió **19** parcelas. Las **5** restantes tienen
0 m² de intersección: solo tocan el borde del rectángulo o quedan fuera del
polígono. La suma de las 14 áreas comunes es **136.000,27 m²** frente a
**135.999,51 m²** de la finca; de ahí el 100,0006 %.

Alta con el Catastro inaccesible (`CATASTRO_WFS_URL=http://127.0.0.1:9/wfs`):

| Comprobación | Resultado real |
|---|---|
| `POST /fincas` | **201** |
| `parcelas` | `[]` |
| Capa | `fallida`, motivo «No se pudo conectar con el Catastro.» |
| Fila en PostgreSQL | Guardada, con `superficie_ha = 13.6` |

La fila de esta prueba se borró después; la base quedó con la finca real.

## 6. Tests y calidad

```text
$ docker compose run --rm backend pytest
58 passed, 1 warning in 4.27s

$ docker compose run --rm backend ruff check .
All checks passed!

$ docker compose run --rm backend ruff format --check .
16 files already formatted
```

El warning es el mismo de Starlette/AnyIO de sprints anteriores.

| Test unitario | Qué comprueba |
|---|---|
| `test_dos_parcelas_que_cubren_la_finca_suman_cien` | suma 100 % y hectáreas cuadran |
| `test_parcela_totalmente_dentro_de_la_finca` | `pct_finca` y `pct_parcela` |
| `test_pct_parcela_usa_la_parcela_entera_no_solo_el_recorte` | denominador correcto |
| `test_parcela_que_solo_comparte_un_borde_se_excluye` | borde sin superficie |
| `test_parcela_sin_solape_se_excluye` | parcela fuera |
| `test_parcela_con_hueco_conserva_el_hueco_y_no_pierde_superficie` | anillo interior |
| `test_multipoligono_conserva_todos_los_componentes` | dos partes y área |
| `test_una_parcela_mayor_que_la_finca_no_pierde_superficie` | recorte sin pérdida |
| `test_el_orden_de_las_parcelas_es_estable` | orden por `refcat` |

| Test de integración | Qué comprueba |
|---|---|
| `test_alta_valida_devuelve_201_y_guarda` | contrato, porcentajes y fila |
| `test_alta_sin_crs_devuelve_422_y_no_guarda` | rechazo sin CRS |
| `test_alta_con_geometria_invalida_no_repara` | rechazo sin reparación |
| `test_alta_con_wkt_no_poligonal_devuelve_422` | tipo de geometría |
| `test_alta_con_nombre_vacio_devuelve_422` | validación del nombre |
| `test_cuerpo_json_malformado_devuelve_detail_de_texto` | JSON inválido |
| `test_catastro_vacio_guarda_la_finca` | capa `vacio` |
| `test_catastro_caido_guarda_la_finca_como_fallida` | HTTP 500 |
| `test_catastro_truncado_guarda_la_finca_como_fallida` | respuesta truncada |
| `test_listado_y_detalle_reflejan_el_alta` | lectura posterior |

## 7. Limitaciones

- **Los porcentajes no suman necesariamente 100 %.** Reflejan los datos reales;
  no se corrigen huecos, solapes ni diferencias de transformación.
- **Residuo de transformación** de menos de 1 m² en una finca de 13,6 ha por los
  dos caminos ED50 → UTM y ED50 → ETRS89 → UTM. Documentado, no corregido.
- **Sin paginación.** Si la respuesta llega truncada, la capa es `fallida`.
- **Una parcela inválida invalida la capa**, como en el Sprint 3.
- **`areaValue` no se usa para los porcentajes**, solo la geometría.
- **El alta es síncrona**: espera al Catastro (10 s de timeout). El análisis en
  segundo plano es opcional y no se implementa.
- **Las geometrías del mapa van en EPSG:4326** y no se usan para medir.
- **Sin Alembic**: añadir columnas exige recrear el volumen.

## 8. Resumen

**Hecho:** alta completa de fincas con validación, recorte exacto, porcentajes,
persistencia, capa `catastro` en los tres estados y errores normalizados. 19 tests
nuevos, 58 en total, Ruff limpio y alta real de «Los Pinarejos» verificada,
incluido el caso de Catastro inaccesible.

**No hecho:** Parte A (`resultados.json` y `RESULTADOS.md`), frontend y
documentación final. Tampoco se ha hecho push.

**Siguiente paso:** Sprint 5, reutilizar `services.analizar_finca` para generar
`resultados.json` sin duplicar el cálculo.
