# Sprint 06 — Interfaz React con mapa

**Fecha:** 3 de diciembre de 2026
**Duración:** 75 min estimados / ≈80 min reales + revisión final

## 1. Objetivo

Interfaz React + TypeScript + Vite, con mapa Leaflet, para listar fincas, darlas de
alta y ver el detalle de sus parcelas catastrales. Consume la API existente sin
duplicar cálculos y mantiene el estado del Catastro (`ok`, `vacio`, `fallida`)
visible en todo momento.

## 2. Archivos

**Nuevos**

| Archivo | Contenido |
|---|---|
| `frontend/package.json`, `package-lock.json` | Dependencias fijadas y scripts |
| `frontend/vite.config.ts`, `tsconfig.json`, `index.html` | Configuración de Vite, TypeScript estricto y entrada |
| `frontend/Dockerfile`, `.dockerignore` | Ejecución en contenedor |
| `frontend/.env.example` | `VITE_API_URL` |
| `frontend/src/api/` | Cliente HTTP tipado, tipos y errores |
| `frontend/src/components/` | Cabecera, listado, alta, detalle, tabla, estados y avisos |
| `frontend/src/map/MapaFinca.tsx` | Leaflet, capas, selección, zoom y leyenda |
| `frontend/src/util/` | Formato de números y mensajes de error |
| `frontend/src/styles.css` | Tema visual completo y responsive |
| `frontend/src/*.test.tsx`, `src/api/*.test.ts` | 16 tests con Vitest y Testing Library |
| `docs/capturas/` | Capturas reales de escritorio, móvil y validación |
| `docs/sprints/sprint-06.md` | Este informe |

**Modificados**

| Archivo | Cambio |
|---|---|
| `backend/src/app/models.py` | Propiedad `estado_catastro` derivada de `capas` |
| `backend/src/app/schemas.py` | `estado_catastro` en `FincaResumen` |
| `backend/src/app/config.py` | `CORS_ORIGINS` y lista de orígenes permitidos |
| `backend/src/app/main.py` | Middleware CORS restringido |
| `backend/tests/integration/test_fincas.py` | Cobertura del estado y de CORS |
| `docker-compose.yml` | Servicio `frontend` y volumen de `node_modules` |
| `.env.example` | `CORS_ORIGINS` y `VITE_API_URL` |
| `README.md` | Estado, arranque, uso, tests, estructura y limitaciones |

## 3. Criterios de aceptación

| # | Criterio | RF | Resultado |
|---|---|---|---|
| 1 | Listado con nombre, superficie y estado catastral | RF-11 | ✔ |
| 2 | Estado vacío agradable y selección automática | RF-11 | ✔ |
| 3 | Alta con nombre, WKT y CRS obligatorio sin valor por defecto | RF-11, RF-07 | ✔ |
| 4 | Validación en cliente y errores de la API comprensibles | RF-11 | ✔ |
| 5 | Indicador de carga y confirmación tras el alta | RF-11 | ✔ |
| 6 | Detalle con superficie, parcelas, estado y tabla | RF-11 | ✔ |
| 7 | Mensaje claro si el Catastro falla o no hay parcelas | RF-09, RF-11 | ✔ |
| 8 | Mapa con finca y parcelas recortadas diferenciadas | RF-11 | ✔ |
| 9 | Zoom automático, leyenda y estado vacío del mapa | RF-11 | ✔ |
| 10 | Selección y resaltado de parcela con su información | RF-11 | ✔ |
| 11 | Geometrías EPSG:4326 de la API, sin recalcular | RF-11 | ✔ |
| 12 | HTTP y tipos centralizados; URL por entorno | RF-11 | ✔ |
| 13 | Escritorio y móvil revisados | RF-11 | ✔ |
| 14 | Tests de frontend, build y TypeScript estricto en verde | Calidad | ✔ |

## 4. Decisiones técnicas

### Sin dependencias de UI

No se añaden frameworks CSS ni librerías de componentes. El tema se resuelve con
variables CSS, iconos SVG inline y estados de React. Se evita el aspecto de
dashboard genérico y el peso de una librería que no aporta nada al alcance.

### Tipos y HTTP en un único sitio

`src/api/tipos.ts` replica el contrato de la API y `src/api/cliente.ts` concentra
`fetch`, timeout, errores y el contrato `{detail}`. El resto de componentes no
llama a `fetch` ni conoce códigos HTTP.

### Leaflet encapsulado

Solo `src/map/` importa Leaflet y su CSS. El componente recibe WKT ya calculado
por el backend, lo convierte a GeoJSON con `@terraformer/wkt` y dibuja:

- el límite de la finca, con trazo discontinuo y relleno tenue;
- cada parcela recortada, con una paleta diferenciada;
- la parcela seleccionada, con trazo más grueso y color cálido.

La selección se comparte con la tabla mediante el `refcat`. Al cambiar de finca se
reencuadra el mapa; al cambiar de parcela **no** se mueve el encuadre.

### `estado_catastro` en el listado

El listado necesita el estado sin pedir el detalle de cada finca. Se expone como
propiedad del modelo, derivada de `capas`, y se declara como campo adicional
permitido por el enunciado. No hay consultas N+1.

### CORS restringido

El frontend se sirve en otro origen, así que la API permite
`http://localhost:5173` y `http://127.0.0.1:5173`, configurable con
`CORS_ORIGINS`. No se abre a cualquier origen.

### Teselas del mapa

CARTO exige clave de API para sus teselas; al comprobarlo en el navegador
aparecía «API KEY REQUIRED» sobre el mapa. Se cambió a las teselas estándar de
OpenStreetMap, que no requieren clave, con atribución y un filtro suave de color
para que destaquen las capas de la finca.

## 5. Comprobaciones reales

### Suite y build

```text
$ npm test
 Test Files  3 passed (3)
      Tests  16 passed (16)

$ npm run build
✓ 48 modules transformed.
dist/assets/index-*.css   35.81 kB │ gzip: 11.46 kB
dist/assets/index-*.js   337.95 kB │ gzip: 102.89 kB
✓ built in 3.82s
```

`npm run build` ejecuta antes `tsc --noEmit` con `strict`, `noUnusedLocals` y
`noUnusedParameters`: no hay errores de tipos.

### Estado final de la base de datos

Tres fincas, conservadas durante toda la revisión (las dos últimas creadas por el
usuario para sus pruebas):

| id | Nombre | Superficie | Parcelas | Suma `pct_finca` |
|---:|---|---:|---:|---:|
| 1 | Los Pinarejos | 13,6000 ha | 14 | 100,0006 % |
| 4 | Los Pinarejos | 13,6000 ha | 14 | 100,0006 % |
| 5 | Finca dudosa | 2,5377 ha | 52 | 78,1455 % |

El listado muestra **3 fincas** y **29,74 ha** en total (13,6 + 13,6 + 2,5377),
coherente con `GET /fincas`. «Finca dudosa» se conserva tal cual: su capa es `ok`,
tiene 52 parcelas y la suma de porcentajes es 78,1455 % porque la cobertura del
parcelario no es completa; no se corrige ni se fuerza a 100 %.

### Comprobaciones finales

| Comprobación | Resultado real |
|---|---|
| Listado | 3 fincas con nombre, superficie y estado `OK` |
| Estadísticas | 3 fincas y 29,74 ha, iguales a la suma de la API |
| Detalle Los Pinarejos | 13,6000 ha, 14 parcelas, `Catastro OK` |
| Detalle Finca dudosa | 2,5377 ha, 52 parcelas, `Catastro OK` |
| Mapa | 52 parcelas más el límite de la finca; encuadre automático |
| Selección | `0139402VK4703G`: 0,0195 ha, 0,77 % de la finca, 6,52 % de la parcela; fila y mapa resaltados |
| Alta | un único registro nuevo, visible una sola vez; listado 3 → 4 y total 43,34 ha |
| Consola | sin errores ni avisos de red |
| Validación | los tres mensajes al enviar vacío; CRS sin valor por defecto |

El alta de prueba se hizo con el nombre «Verificacion Sprint 6» y se retiró
**solo ese registro** (id 6) al terminar. Las tres fincas existentes no se han
tocado.

### Incidencia corregida

En la revisión a 912–1000 px, el titular de la portada se solapaba con el recuadro
de resumen. Se apila la portada a partir de 1024 px (`flex-direction: column` y
resumen a ancho completo), con lo que el texto ya no se solapa y el resumen queda
legible. Las capturas se regeneraron con las tres fincas. También fue necesario
reiniciar el contenedor del frontend: el watcher de Vite no detectó el cambio de
CSS en el bind mount de Windows.

### Escritorio y móvil

- Escritorio: 1000 px (una columna, portada apilada) y 1300 px (dos columnas).
- Móvil: 390 px, con cabecera compacta, resumen a ancho completo, columnas
  apiladas y tabla desplazable en horizontal.
- Capturas en `docs/capturas/`: `frontend-escritorio.jpeg`,
  `frontend-escritorio-ancho.jpeg`, `frontend-movil-lista.jpeg`,
  `frontend-movil-parcelas.jpeg` y `frontend-alta-validacion.jpeg`.

## 6. Tests y calidad

Backend tras los cambios del sprint:

```text
$ docker compose run --rm backend pytest
72 passed, 1 warning

$ docker compose run --rm backend ruff check .
All checks passed!
```

Frontend:

| Test | Qué comprueba |
|---|---|
| `cliente.test.ts` | JSON correcto, `detail`, error de conexión y error sin cuerpo |
| `FormularioFinca.test.tsx` | CRS vacío, formato inválido, limpieza, error de API, carga y ejemplo |
| `App.test.tsx` | listado + detalle, selección de parcela, estado vacío, error de listado, alta y Catastro fallido |

Los tests simulan la API y el mapa: no dependen del backend ni del Catastro real.

## 7. Limitaciones

- Las teselas de OSM no requieren clave pero su política es para tráfico moderado.
- Sin rutas ni enlaces profundos: la selección se pierde al recargar.
- La tabla se desplaza en horizontal en pantallas muy estrechas.
- Sin autenticación: no se pide en el enunciado.
- El alta depende de la latencia real del Catastro (varios segundos).

## 8. Resumen

**Hecho:** interfaz completa con listado, alta validada, detalle, mapa Leaflet con
selección y leyenda, estados vacíos y de error, responsive y 16 tests. Backend
adaptado con `estado_catastro` y CORS. Verificado con «Los Pinarejos» y con un alta
real contra el Catastro. Documentación y capturas actualizadas.

**Revisión final:** las tres fincas se conservan; listado y estadísticas cuadran
con la API; detalle, mapa y selección correctos; alta sin duplicados (retirado solo
el registro de prueba); escritorio y móvil revisados; consola sin errores. Corregido
el solape de la portada entre 912 y 1000 px y regeneradas las capturas con los
datos actuales.

**No hecho:** `AI_LOG.md` y cierre documental (Sprint 7). No se ha hecho push.

**Siguiente paso:** Sprint 7, cierre documental: `AI_LOG.md` con casos reales,
revisión final del README y repaso de la suite completa.
