# Sprint 02 — Núcleo geoespacial

**Fecha:** 3 de diciembre de 2026
**Duración:** 60 min estimados / ≈70 min reales

## 1. Objetivo

Tener un módulo `geo.py` que valide una finca en WKT, exija su CRS, la reproyecte
cuando haga falta y calcule su superficie en hectáreas, con una comprobación
independiente. Todo con tests unitarios, sin base de datos ni red.

## 2. Archivos

| Archivo | Cambio |
|---|---|
| `backend/src/app/geo.py` | Nuevo: núcleo geoespacial |
| `backend/tests/unit/test_geo.py` | Nuevo: 15 tests unitarios |
| `backend/tests/integration/conftest.py` | Movido desde `tests/conftest.py` |
| `backend/tests/conftest.py` | Eliminado |
| `AGENTS.md` | Idioma del código y estado de P2 |

El `conftest.py` se movió a `tests/integration/` para que los tests unitarios no
arranquen PostgreSQL. Antes, la fixture de base de datos era autouse y global; un
test de `geo.py` habría dependido de Docker sin necesidad.

## 3. Criterios de aceptación

| Criterio | Resultado |
|---|---|
| Rechazar geometrías inválidas sin repararlas | ✔ con motivo legible |
| Exigir CRS explícito | ✔ `None`, vacío o nombre suelto se rechazan |
| ED50 → ETRS89 | ✔ desplazamiento de 235,493 m |
| Huso UTM automático 28–31 | ✔ probado en los cuatro husos |
| Superficie en hectáreas por UTM | ✔ 4 decimales |
| Comprobación geodésica independiente | ✔ GRS80, diferencia documentada |
| Test que detecta inversión lat/lon | ✔ falla si se intercambian |
| Coordenadas fuera de ámbito | ✔ rechazadas |
| Tests unitarios puros | ✔ 15 tests sin base de datos ni red |

## 4. Decisiones técnicas

### Validación del CRS

`resolver_epsg` acepta solo códigos EPSG explícitos, con o sin prefijo
(`EPSG:23030`, `epsg: 23030`, `23030`). Rechaza nombres sueltos como `WGS84`:
aceptarlos obligaría a adivinar a qué código corresponden. También rechaza
códigos inexistentes y sistemas no horizontales.

### Validación de la geometría

`cargar_poligono` usa `shapely.from_wkt` y comprueba:

1. El WKT se puede leer.
2. No está vacía.
3. Es `Polygon` o `MultiPolygon`.
4. GEOS la considera válida.
5. Tiene superficie mayor que cero.

**No se repara nada.** No se usa `buffer(0)`, `make_valid` ni ninguna heurística.
El motivo de invalidez se traduce al español cuando es uno de los casos habituales
(por ejemplo, «el límite se cruza consigo mismo») y se conserva el texto técnico
de GEOS entre paréntesis.

### Transformación

- `pyproj.Transformer.from_crs(..., always_xy=True)`, cacheado por par de EPSG.
- `always_xy=True` fija el orden `(x, y) = (longitud, latitud)` incluso para
  EPSG:4258, cuyo orden oficial es latitud, longitud.
- Se reproyecta siempre desde el CRS declarado, nunca desde una suposición.

### Huso UTM

- Se calcula con `huso = floor((lon + 180) / 6) + 1` sobre el **centroide** en
  ETRS89 geográfico.
- Se valida antes que el punto cae en un rectángulo envolvente de España
  (lon −19 a 5, lat 26 a 44,5) y que el huso resultante está entre 28 y 31.
- El EPSG de destino es `25800 + huso`.

### Superficies

- **Método principal:** área en ETRS89/UTM del huso de la finca. Es la misma
  proyección que se usará para recortar parcelas en el Sprint 4, así que no hay
  dos geometrías de trabajo.
- **Comprobación independiente:** área geodésica sobre el elipsoide GRS80 con
  `pyproj.Geod.geometry_area_perimeter`.
- Se devuelven ambas y su diferencia relativa. El redondeo público es de 4
  decimales en hectáreas, es decir, resolución de 1 m².

### Informe de transformación

`informe_transformacion` selecciona, entre las operaciones de `TransformerGroup`
cuya área de uso contiene el punto, la de menor precisión declarada. Sirve para
dejar constancia de qué hace PROJ y detectar dependencias de rejillas.

## 5. Transformación ED50 → ETRS89: justificación

Entorno: **pyproj 3.7.0 con PROJ 9.4.1**.

PROJ ofrece 6 operaciones para `EPSG:23030 → EPSG:25830`. Dos están basadas en
rejillas y **no están instaladas**; el resto son transformaciones de 7 parámetros
sin rejilla. La operación aplicable a España peninsular es:

```
Inverse of UTM zone 30N + ED50 to ETRS89 (7) + UTM zone 30N
precisión declarada: 1,5 m
usa rejilla: no
```

Detección relevante: la **primera** operación del grupo es la de Francia
(`ED50 to ETRS89 (10)`, 2,0 m), y las de 1,0 m corresponden a Noruega y Gibraltar.
Por eso el informe filtra por área de uso y no toma el primer elemento: elegir por
orden habría aplicado una transformación pensada para otro país.

Con la esquina noroeste de la finca (`577778.48, 4455865.50`):

- Desplazamiento medido: **235,493 m**.
- El enunciado cifra el error de omitir el cambio de datum en «unos 235 m»; el
  test exige 230–240 m, una horquilla del ±2 % sobre esa cifra.
- La tolerancia de 1,5 m procede de la precisión que PROJ declara para la
  operación de España, no de un valor inventado.

## 6. Resultados reales del cálculo

Finca «Los Pinarejos» del enunciado, en `EPSG:23030`:

| Dato | Valor |
|---|---|
| Huso / EPSG de destino | 30 / 25830 |
| Superficie UTM | 135.999,51 m² |
| Superficie geodésica (GRS80) | 136.088,05 m² |
| Diferencia | −88,54 m² |
| Diferencia relativa | 0,065 % |
| **Superficie publicada** | **13,6 ha** |

Cuadrado de control de 100 × 100 m construido en UTM 30N:

| Dato | Valor |
|---|---|
| Superficie UTM | 10.000,00 m² |
| Superficie geodésica | 10.007,12 m² |
| Diferencia relativa | 0,071 % |

La diferencia es coherente con el factor de escala de UTM dentro del huso. El test
exige menos del 0,2 %, un margen por encima de la distorsión teórica máxima
(~0,16 % en área) para no ser frágil.

## 7. Tests

```text
$ docker compose run --rm backend pytest tests/unit -q
...............                                                          [100%]
15 passed
```

```text
$ docker compose run --rm backend pytest
19 passed, 1 warning in 3.08s
```

| Test | Qué comprueba |
|---|---|
| `test_crs_ausente_es_rechazado` | `None`, vacío y espacios → error |
| `test_crs_desconocido_o_no_epsg_es_rechazado` | `WGS84` y `EPSG:999999` → error |
| `test_crs_epsg_valido_con_y_sin_prefijo` | formato aceptado |
| `test_geometria_invalida_se_rechaza_sin_reparar` | lazo del enunciado, motivo y aviso de no reparación |
| `test_wkt_ilegible_y_geometria_vacia_se_rechazan` | WKT roto y `POLYGON EMPTY` |
| `test_geometria_no_poligonal_se_rechaza` | `POINT` |
| `test_huso_utm_por_ubicacion` | Tenerife 28, Lugo 29, Madrid 30, Barcelona 31 |
| `test_huso_utm_fuera_de_espana` | París y latitud 55 |
| `test_epsg_utm_etrs89` | 25828 / 25830 / 25831 y rechazo del 27 |
| `test_inversion_latitud_longitud_es_detectada` | orden correcto aceptado; invertido rechazado |
| `test_superficie_en_etrs89_utm_y_comprobacion_geodesica` | 10.000 m² exactos y < 0,2 % |
| `test_finca_del_enunciado_en_ed50` | huso 30, superficie y coherencia |
| `test_ed50_a_etrs89_aplica_desplazamiento_de_datum` | 235 m y dos rutas coincidentes |
| `test_transformacion_ed50_usa_operacion_especifica_de_espana` | operación de España, 1,5 m, sin rejilla |
| `test_geometrias_resultantes_son_utiles` | geometrías válidas y en rango |

## 8. Limitaciones

- **Huso 27 excluido.** El enunciado fija el ámbito en 28–31. La franja de El
  Hierro al oeste del meridiano 18° O cae técnicamente en el huso 27 y sería
  rechazada (ver §10.2). Se documenta en lugar de ampliar el ámbito por cuenta
  propia.
- **El ámbito es un rectángulo**, no una frontera. Rechaza coordenadas fuera de
  España, pero no valida que un punto esté en tierra firme.
- **El huso se decide por el centroide.** Una finca que cruce el límite entre dos
  husos se calcula entera en el huso de su centroide. Es la práctica habitual y
  evita partir la geometría; se documenta como aproximación.
- **La precisión de la transformación ED50 es de 1,5 m**, la exactitud estimada
  que PROJ declara en los metadatos de la operación; no es un error medido ni una
  cota garantizada (ver §10.3). No se usan rejillas de alta precisión porque no
  están en la imagen y descargarlas añadiría peso y una dependencia externa. El
  test que exige `usa_rejilla is False` refleja la imagen fijada: si algún día se
  instalan rejillas, fallará y obligará a revisar la decisión, que es lo deseable.
- El área geodésica usa GRS80, el elipsoide de ETRS89. Es correcto para la prueba,
  pero no para un datum distinto.

## 9. Resumen

**Hecho:** módulo geoespacial completo, con validación estricta, reproyección,
selección de huso y doble cálculo de superficie, más 15 tests unitarios.

**No hecho:** nada de Catastro (Sprint 3) ni de API (Sprint 4).

**Riesgo para el siguiente sprint:** el cliente del Catastro debe invertir el
orden lat/lon en la frontera y no en `geo.py`; mezclar ambos órdenes es el error
más probable.

---

## 10. Verificación posterior (3 de diciembre de 2026)

Revisión pedida antes de aprobar el sprint, en tres puntos: superficie exacta,
ámbito geográfico y operación de datum. Las comprobaciones se hicieron con un
script temporal que **lee el WKT directamente de `docs/PRUEBA_TECNICA.md`**,
montado como solo lectura en el contenedor
(`-v .../docs:/docs:ro`), no de una copia. El script no se versiona.

### 10.1 Los 13,6 ha son la geometría original

| Comprobación | Resultado |
|---|---|
| WKT del test idéntico al del enunciado (tras normalizar espacios) | ✔ `True` |
| Geometría válida, 6 vértices, anillo cerrado | ✔ |
| Área en las coordenadas originales EPSG:23030 (fórmula del cordón) | 136.000,000 m² |
| Área tras pasar a ETRS89/UTM 30N | 135.999,510 m² |
| Área que devuelve `analizar()` | 135.999,510017 m² |
| Hectáreas exactas | 13,599951 → **13,6 ha** |
| Diferencia original vs ETRS89/UTM | −0,49 m² |

El área en las coordenadas originales es exactamente 136.000 m²: 450 m × 200 m en
la parte baja y 230 m × 200 m en la alta. El cambio de datum es una traslación y
no altera el área; la variación de 0,49 m² procede del factor de escala de UTM en
la nueva posición y queda muy por debajo de la resolución publicada (1 m²).

**Conclusión:** los 13,6 ha corresponden a la geometría del enunciado, no a una
copia alterada, y el redondeo a 4 decimales no oculta ninguna diferencia
significativa.

### 10.2 Ámbito: los casos de la prueba y Canarias

Se probaron los casos explícitos del enunciado y una batería de puntos canarios,
primero con `huso_utm` y después con `analizar()` completo sobre pequeños
polígonos en EPSG:4258:

| Lugar | Lon | Lat | Huso | ¿Aceptada? |
|---|---:|---:|---:|---|
| Los Pinarejos (Cuenca) | −2,09 | 40,24 | 30 | ✔ |
| Parcela Lugo `27023A14100219` | −7,55 | 43,01 | 29 | ✔ |
| Parcela Tenerife `38043A01700438` | −16,55 | 28,30 | 28 | ✔ |
| El Hierro, centro | −17,98 | 27,73 | 28 | ✔ |
| El Hierro, punta oeste (Orchilla) | −18,17 | 27,72 | 27 | ✘ |
| La Palma | −17,90 | 28,60 | 28 | ✔ |
| La Gomera | −17,25 | 28,10 | 28 | ✔ |
| Gran Canaria | −15,60 | 28,10 | 28 | ✔ |
| Fuerteventura | −14,00 | 28,30 | 28 | ✔ |
| Lanzarote | −13,60 | 29,05 | 28 | ✔ |
| Menorca | 4,10 | 39,95 | 31 | ✔ |
| Tarifa | −5,60 | 36,00 | 30 | ✔ |
| Estaca de Bares | −7,68 | 43,79 | 29 | ✔ |
| Cap de Creus | 3,32 | 42,32 | 31 | ✔ |

Los tres casos catastrales que menciona el enunciado —Cuenca (huso 30), Lugo
(huso 29) y Tenerife (huso 28)— se aceptan. Todas las islas Canarias se aceptan
salvo la franja de El Hierro al oeste del meridiano 18° O, que cae en el huso 27.

El rectángulo envolvente (lon −19 a 5, lat 26 a 44,5) **sí incluye** esa franja:
el rechazo no viene del ámbito geográfico sino del límite 28–31 fijado por el
enunciado y por `AGENTS.md` §6.3. No afecta a ningún caso de la prueba, pero es
una limitación real: una finca cuyo centroide esté al oeste de −18° sería
rechazada. Se mantiene el ámbito declarado; aceptar el huso 27 obligaría a usar
EPSG:25827 y salir del alcance fijado, así que no se hace sin autorización.

### 10.3 La operación ED50 → ETRS89 es la adecuada

Punto de la finca en EPSG:4258: **lon −2,08679491, lat 40,24776299**.

PROJ ofrece seis operaciones. Se evaluó cada una con su área de uso:

| # | Operación | Precisión declarada | ¿Área contiene el punto? | Desplazamiento |
|---:|---|---:|---|---:|
| 0 | `ED50 to ETRS89 (10)` — Francia | 2,0 m | No | 229,130 m |
| 1 | `ED50 to ETRS89 (7)` — España peninsular salvo noroeste | 1,5 m | **Sí** | **235,493 m** |
| 2 | `ED50 to ETRS89 (1)` — Noruega y Svalbard | 1,0 m | No | 231,219 m |
| 3 | `ED50 to ETRS89 (8)` — España, norte de 41°30′N y oeste de 4°30′O | 1,5 m | No | 233,478 m |
| 4 | `ED50 to ETRS89 (5)` — Gibraltar | 1,0 m | No | 240,776 m |
| 5 | *Ballpark* geográfico | sin precisión | Sí (mundial) | 76,786 m |

La operación elegida es la **(7)**, cuya área de uso («Spain - onshore mainland
except northwest») tiene bbox −7,54 / 35,26 / 3,39 / 43,56 y contiene el punto.
`Transformer.from_crs` aplica exactamente la misma operación: la diferencia entre
el resultado perezoso y la operación seleccionada es **0,000 m**.

Comprobaciones adicionales:

- La transformación elegida **no usa rejillas**; las dos operaciones basadas en
  rejillas no están instaladas en la imagen y no se recurre a ellas.
- El *ballpark* daría 76,786 m, un error de 158,7 m respecto al resultado
  correcto: descartarlo es obligatorio.
- Elegir por orden de lista habría aplicado la operación de Francia, con unos 6,4 m
  de diferencia; las de 1,0 m son de Noruega y Gibraltar. Las diferencias entre
  candidatas (2–6 m) superan la precisión declarada, así que filtrar por área de
  uso no es un detalle.

**Interpretación de la precisión:** el valor `1,5 m` es la exactitud horizontal
estimada que PROJ declara en los metadatos de la operación, no un error medido ni
una cota garantizada. Los 235,493 m no son un error: son el tamaño del
desplazamiento de datum que se aplica. El test comprueba que la operación elegida
es la de España y que su precisión declarada no supera 1,5 m; la ventana de
230–240 m del otro test es ±2 % sobre los «unos 235 m» del enunciado.

### 10.4 Conclusión de la revisión

Los tres puntos son correctos: la superficie sale de la geometría original, los
casos de la prueba —incluida Canarias— se aceptan, y la transformación es la
específica de España peninsular con la precisión declarada bien interpretada. No
se modifica código; solo se documenta. Queda pendiente la aprobación definitiva
del sprint.

