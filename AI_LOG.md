# AI_LOG — Uso de inteligencia artificial

> Registro de cómo se utilizó la IA en este proyecto. Recoge hechos verificables en
> el repositorio (commits, tests, informes de sprint y comprobaciones reales), no
> conversaciones reconstruidas ni anécdotas inventadas.

## 1. Herramientas y alcance

Se utilizó un agente de codificación (**OpenCode**) apoyado en modelos de lenguaje
para escribir y revisar código, tests y documentación. El trabajo se apoyó en
herramientas deterministas para comprobar el resultado:

| Herramienta | Uso |
|---|---|
| Docker Compose | Ejecutar backend, PostgreSQL y frontend de forma reproducible |
| Pytest | Tests unitarios y de integración del backend |
| Vitest + Testing Library | Tests del frontend |
| Ruff | Lint y formato de Python |
| TypeScript (`tsc --noEmit`) y Vite | Tipos y build de producción |
| Navegador automatizado | Comprobar la interfaz real, la consola y las capturas |
| WFS del Catastro | Obtener los datos reales de la Parte A |

**La IA se usó para:** proponer la estructura del proyecto, escribir código de
backend y frontend, redactar tests, preparar comandos de Docker, generar
documentación y revisar el contrato de la API.

**La IA no se usó para:** inventar datos del Catastro, decidir el alcance de la
prueba, aprobar sus propios resultados, autorizar commits o hacer push. Esas
decisiones quedaron en manos del responsable del proyecto.

## 2. Método de trabajo y supervisión

El proyecto se desarrolló con reglas fijadas antes de escribir código en
[`AGENTS.md`](AGENTS.md): sprints cerrados, criterios de aceptación verificables,
tests obligatorios, CRS explícito, prohibición de reparar geometrías y commits solo
con autorización.

La supervisión se concretó en estos controles:

1. **Cada sprint se cerró con evidencia real**: comandos ejecutados, número de
   tests y resultados, no afirmaciones sin comprobar.
2. **Los tests fueron la puerta de entrada al commit.** No se cerró ningún sprint
   con la suite en rojo.
3. **Los datos publicados se generaron ejecutando el comando** de la Parte A. No se
   escribieron a mano ni se simularon resultados.
4. **La interfaz se comprobó en un navegador real**, incluida la consola, no solo
   con tests de componentes.
5. **El responsable del proyecto revisó y aprobó cada sprint** antes de autorizar
   el commit, y autorizó el push de forma separada.
6. **Las decisiones de alcance se fijaron en `AGENTS.md`**: sin PostGIS, sin
   autenticación, sin Alembic, sin prefijo de API y sin los opcionales del
   enunciado.

## 3. Decisiones técnicas revisadas

| Decisión | Por qué | Cómo se comprobó |
|---|---|---|
| CRS obligatorio, sin valor por defecto | Asumir un CRS desplaza la finca cientos de metros | Tests de rechazo sin CRS y con CRS no EPSG |
| No reparar geometrías inválidas | `buffer(0)` o `make_valid` cambiarían la superficie sin avisar | Test con la finca dudosa del enunciado; se rechaza con motivo |
| ED50 → ETRS89 explícito | Omitirlo desplaza unos 235 m y produce cruces falsos | Test con coordenada conocida y tolerancia de 230–240 m |
| Huso UTM calculado por ubicación | España abarca los husos 28 a 31 | Tests con Canarias, Lugo, Tarifa y el este peninsular |
| Orden lat/lon solo en la frontera del Catastro | El WFS usa `EPSG::4258` con latitud primero; Shapely usa (x, y) | Tests de `bbox` y `posList` que fallan si se invierte |
| Superficie en UTM del huso + contraste geodésico | Evita medir en grados y permite cuantificar la diferencia de método | Test con valor esperado y comparación GRS80 |
| Catastro clasificado por contenido, no por HTTP | El servicio devuelve 200 incluso al fallar | Fixtures de `ok`, `vacio`, `fallida`, XML truncado y timeout |
| Guardar la finca aunque falle el Catastro | La persistencia no debe depender de un tercero | Test de alta con Catastro caído |
| Sin PostGIS | La geometría se guarda como WKT y se calcula con Shapely/PyProj | Decisión de arquitectura en `AGENTS.md` |
| Sin Alembic | `create_all` basta para una demo de este tamaño | Documentado; el volumen se recrea si cambia el esquema |
| Teselas de OpenStreetMap | CARTO exigía clave de API | Comprobación en navegador y consola sin errores |
| `estado_catastro` en el listado | Evita que el frontend pida el detalle de cada finca | Propiedad derivada de `capas`, sin consultas N+1 |

## 4. Verificación aplicada

- **Backend:** 72 tests (unitarios e integración con PostgreSQL real, nunca SQLite).
- **Frontend:** 16 tests con Vitest y Testing Library.
- **Calidad:** Ruff check, Ruff format y TypeScript en modo estricto.
- **Build:** `npm run build` con `tsc --noEmit` y Vite.
- **API real:** listado, detalle, alta, errores 404/422 y contrato `{"detail": "..."}`.
- **Interfaz real:** listado, estadísticas, detalle, mapa, selección de parcelas,
  escritorio, móvil y consola del navegador.
- **Parte A:** ejecución real contra el WFS del Catastro y validación del JSON.
- **Docker:** arranque desde cero con un proyecto y un volumen temporales, sin tocar
  los datos de desarrollo.

## 5. Errores reales de la IA

### 5.1 El primer recorte geoespacial se hacía en UTM

**Qué propuso la IA.** La primera implementación proyectaba la finca y cada parcela
a UTM por separado y las intersecaba allí.

**Cómo se detectó.** Los tests sintéticos de recorte fallaron: dos parcelas que
cubren la finca sin solaparse sumaban **unos 5 m² menos** que la finca. Los bordes
compartidos se proyectaban dos veces y dejaban rendijas de uno o dos metros
cuadrados entre parcelas contiguas.

**Corrección.** La intersección se hace en **EPSG:4258**, el CRS común en el que
coinciden los datos, y solo la parte común se reproyecta al UTM del huso para
medirla. En «Los Pinarejos» queda un residuo de **0,76 m² sobre 136.000 m²**
(0,0006 %), que se documenta y no se corrige.

**Prueba que lo cubre.** `test_dos_parcelas_que_cubren_la_finca_suman_cien`
comprueba que la suma de `pct_finca` es 100 ± 0,001 y que la suma de hectáreas
coincide con la superficie de la finca. El detalle está en
[`docs/sprints/sprint-04.md`](docs/sprints/sprint-04.md).

### 5.2 Teselas CARTO con «API KEY REQUIRED»

**Qué propuso la IA.** Usar teselas de CARTO para el mapa Leaflet.

**Cómo se detectó.** Al abrir la interfaz en el navegador, el mapa mostraba el
mensaje **«API KEY REQUIRED»** sobre las teselas. El problema no aparecía en los
tests de componentes porque el mapa está simulado.

**Corrección.** Se cambiaron las teselas por las de **OpenStreetMap**, que no
requieren clave y permiten este uso de demostración con atribución. Se comprobó
que las teselas cargan y que la consola queda sin errores.

**Prueba que lo cubre.** Comprobación manual en navegador, reflejada en
[`docs/sprints/sprint-06.md`](docs/sprints/sprint-06.md). Los tests de frontend
siguen simulando el mapa para no depender de la red.

### 5.3 El 422 devolvía la lista de errores de FastAPI, no un texto

**Qué ocurría.** El contrato exige `{"detail": "<texto>"}` también en los errores
de validación. El comportamiento por defecto de FastAPI devuelve una lista de
objetos, que no cumple el contrato ni es legible para un usuario no técnico.

**Cómo se detectó.** Al contrastar la respuesta real de `POST /fincas` con el
contrato de `AGENTS.md` §4 y con los tests de integración.

**Corrección.** Se añadieron manejadores para `ErrorGeoespacial` y
`RequestValidationError` que devuelven un único mensaje en español. Los tests
comprueban que `detail` es una cadena en 422 y 404.

**Prueba que lo cubre.** `test_alta_sin_crs_devuelve_422_y_no_guarda`,
`test_alta_con_geometria_invalida_devuelve_422_sin_reparar` y
`test_detalle_inexistente_devuelve_404_con_detail_de_texto`, entre otros.

### 5.4 La portada se solapaba entre 912 y 1000 px

**Qué ocurría.** En la revisión visual final del Sprint 6, el titular de la
portada se montaba sobre el recuadro de resumen en anchos medios. Los tests de
componentes no detectan solapes de CSS.

**Cómo se detectó.** Con una captura real a 1000 px y midiendo los rectángulos del
titular y del resumen en el navegador.

**Corrección.** La portada se apila a partir de 1024 px (`flex-direction: column`)
y el resumen ocupa el ancho completo. Se volvió a medir: sin solape. Las capturas
se regeneraron con las tres fincas existentes.

**Prueba que lo cubre.** Comprobación en navegador y capturas de
`docs/capturas/`, documentadas en `docs/sprints/sprint-06.md`.

### 5.5 Falso supuesto operativo: el watcher de Vite en Windows

No fue un error de código, pero sí un supuesto incorrecto: tras editar el CSS se
asumió que el contenedor ya servía la versión nueva. La captura seguía mostrando
el solape. El watcher de Vite no había detectado el cambio en el bind mount de
Windows. Se reinició el contenedor `frontend` y se repitió la comprobación. Queda
documentado como problema habitual en el README.

### 5.6 Los tests podían apuntar a la base de datos de desarrollo

**Qué ocurría.** El `conftest` de integración fijaba `DATABASE_URL` a
`<nombre>_test` antes de importar la aplicación, pero solo si se ejecutaba antes
que cualquier test unitario. `app.db` crea el `engine` al importarse. Si un test
unitario importaba `app.config` o `app.db` primero, el `engine` quedaba apuntando
a la base de desarrollo y los fixtures `drop_all` y `TRUNCATE` habrían borrado
sus datos.

**Cómo se detectó.** En la revisión de seguridad previa al push se importó
`app.parte_a` y después el `conftest` de integración. La comprobación imprimió
`base configurada para la app: forestal` frente a
`base derivada para los tests: forestal_test`. El orden normal de recolección lo
ocultaba; un orden distinto de los argumentos de `pytest` lo habría destapado.

**Corrección.** Se añadió `backend/tests/conftest.py`, que fija `DATABASE_URL` a
la base de pruebas antes de importar la aplicación, y un guardián en los fixtures
que aborta si el `engine` no apunta a una base cuyo nombre termine en `_test`.
No se tocó ninguna regla de negocio.

**Prueba que lo cubre.** La suite completa pasa con los dos órdenes
(`pytest tests/unit tests/integration` y `pytest`), y las tres fincas reales
siguen intactas después. El guardián rechaza `forestal` y acepta `forestal_test`.

## 6. Qué no se delegó en la IA

- **Los datos reales**: salen del WFS del Catastro al ejecutar el comando, no de
  una invención del modelo. Los fixtures de test son sintéticos y están
  etiquetados como tales.
- **Las decisiones de alcance**: están fijadas en `AGENTS.md` y las aprobó el
  responsable del proyecto.
- **La aceptación de los sprints**: cada cierre se revisó antes de autorizar el
  commit.
- **Los commits y el push**: se hicieron solo con autorización expresa, un commit
  por sprint y sin reescribir el historial.
- **La validación final**: la revisión de la interfaz, de los números publicados y
  de la documentación no se aceptó solo porque la IA dijera que funcionaba; se
  comprobó con tests, navegador y ejecuciones reales.

## 7. Conclusión

La IA aceleró la implementación, pero no sustituyó la verificación. Los errores
anteriores aparecieron precisamente donde una comprobación automática o visual era
posible: un test sintético de superficies, una captura de navegador, el contraste
del contrato y una medición de layout. El valor del registro no es decir que se
usó IA, sino mostrar que sus propuestas se contrastaron y se corrigieron cuando
fallaron.
