# Sprint 07 — Documentación, AI_LOG y auditoría final

**Fecha:** 4 de diciembre de 2026
**Duración:** 60 min estimados / ≈70 min reales

## 1. Objetivo

Preparar la entrega definitiva: `AI_LOG.md` transparente con errores reales,
README comprensible con dos guías de ejecución (Docker y sin Docker), revisión de
entregables y auditoría técnica final. Sin refactorizaciones grandes ni nuevas
funcionalidades.

## 2. Archivos

**Nuevos**

| Archivo | Contenido |
|---|---|
| `AI_LOG.md` | Uso de IA, supervisión, verificación y cinco errores reales documentados |
| `docs/sprints/sprint-07.md` | Este informe |
| `backend/tests/conftest.py` | Fija `DATABASE_URL` a la base de pruebas antes de importar la aplicación |

**Modificados**

| Archivo | Cambio |
|---|---|
| `README.md` | Reescritura completa: problema, tecnologías, arquitectura, variables, guía con Docker, guía sin Docker, producción, problemas habituales, endpoints, Parte A, tests, estructura, decisiones y limitaciones |
| `RESULTADOS.md` | Regenerado por el comando de la Parte A; solo cambia la fecha de ejecución. Los números son idénticos |
| `backend/tests/integration/conftest.py` | Deriva la base de pruebas de `DATABASE_URL` (o `backend/.env`) y añade un guardián que aborta antes de `drop_all`/`TRUNCATE` si el destino no termina en `_test` |

**Sin cambios**

- `resultados.json`: la nueva ejecución produjo exactamente el mismo contenido.
- Lógica de negocio y frontend: la auditoría no encontró defectos que justificaran
  un cambio. Los únicos ajustes de código fueron los `conftest.py` de tests.

## 3. Criterios de aceptación

| # | Criterio | RF | Resultado |
|---|---|---|---|
| 1 | `AI_LOG.md` existe y documenta al menos dos errores reales | RF-12 | ✔ Cinco casos con evidencia |
| 2 | README con descripción, tecnologías, arquitectura y qué haría con más tiempo | RF-12 | ✔ |
| 3 | README con guía completa de Docker Compose | RF-12 | ✔ |
| 4 | README con guía completa sin Docker (backend, frontend y PostgreSQL) | RF-12 | ✔ |
| 5 | Variables de entorno y Catastro documentados sin inventar valores | RF-12 | ✔ |
| 6 | Endpoints, tests y generación de la Parte A documentados | RF-06, RF-12 | ✔ |
| 7 | Capturas y limitaciones presentes | RF-12 | ✔ |
| 8 | Entregables obligatorios revisados | RF-12 | ✔ |
| 9 | Contrato de API, validaciones, CRS y geometrías auditados | RF-06, RF-07, RF-08 | ✔ |
| 10 | Catastro `ok`/`vacio`/`fallida` y persistencia con fallo auditados | RF-09 | ✔ |
| 11 | Suite backend, suite frontend, Ruff, TypeScript y build en verde | Calidad | ✔ |
| 12 | Parte A regenerada y JSON validado | RF-01 | ✔ |
| 13 | Docker Compose arranca desde cero sin tocar los datos reales | Infraestructura | ✔ |
| 14 | Commit en español y árbol limpio | Git | ✔ |

## 4. Implementación

### 4.1 AI_LOG

Se documentaron las tareas delegadas, las decisiones revisadas y la verificación
aplicada. Los errores reales incluidos son:

1. **Recorte en UTM** que perdía unos 5 m² entre parcelas contiguas; se pasó a
   recortar en EPSG:4258 y medir en UTM.
2. **Teselas CARTO** con «API KEY REQUIRED»; se sustituyeron por OpenStreetMap.
3. **422 con la lista de errores de FastAPI**; se normalizó a `{"detail": "<texto>"}`.
4. **Solape de la portada entre 912 y 1000 px**; se apiló la portada desde 1024 px.
5. **Tests que podían apuntar a la base de desarrollo** si un test unitario
   importaba la aplicación antes que el `conftest` de integración; se fijó la base
   de pruebas en un `conftest` global y se añadió un guardián que rechaza cualquier
   `drop_all` o `TRUNCATE` fuera de una base terminada en `_test`.

Se añadió, además, el falso supuesto del watcher de Vite en Windows, detectado al
comprobar que la captura seguía mostrando el layout antiguo tras editar el CSS.

No se inventaron conversaciones ni intervenciones: cada caso remite a un test, un
informe de sprint o una comprobación real del repositorio.

### 4.2 README con dos guías

La guía con Docker cubre requisitos, `.env`, arranque, URLs, Swagger, tests, parada
y eliminación de volúmenes con aviso de pérdida de datos. La guía sin Docker cubre
PostgreSQL 16 (rol con `CREATEDB`), entorno virtual de Python 3.11, instalación
editable, `backend/.env`, Uvicorn, Pytest y Ruff; y en el frontend, Node 20,
`npm ci`, `frontend/.env`, `npm run dev`, tests, build y `npm run preview`.

También se explican las diferencias entre desarrollo y producción: `VITE_API_URL`
se incrusta en el build, `vite preview` no es un servidor de producción y Uvicorn
no debe ir con `--reload` en despliegue. Se añadió la sección «Qué haría con más
tiempo» que pide el enunciado.

### 4.3 Auditoría

| Comprobación | Resultado |
|---|---|
| `GET /fincas`, `GET /fincas/{id}` y `POST /fincas` | Rutas literales, sin prefijo, con `response_model` |
| Sin CRS | `422` con mensaje claro y sin guardar |
| Geometría inválida | `422` con motivo; no se repara |
| ED50 → ETRS89 | Transformación explícita; 235,493 m de desplazamiento comprobado |
| Huso UTM | Calculado por ubicación; husos 28–31 |
| Orden lat/lon | Invertido solo en la frontera del Catastro |
| Superficies | UTM del huso + contraste geodésico GRS80 |
| Catastro | Tres estados por contenido; la finca se guarda si falla |
| Parte A | Reutiliza `services`, `geo` y `catastro`; sin cálculo duplicado |
| Frontend | Consume la API; no recalcula reglas de dominio |
| Secretos | No hay `.env` versionados; solo `.env.example` con valores de desarrollo |
| Docker Compose | Arranque desde cero verificado con proyecto y volumen temporales |
| Código muerto / dependencias | Sin hallazgos que justifiquen cambios |
| Tests sin Docker | `DATABASE_URL` se lee de `backend/.env` si no está en el entorno, con tolerancia a BOM |
| Aislamiento de tests | La base de pruebas se fija antes de importar la app y un guardián rechaza `drop_all`/`TRUNCATE` fuera de `*_test` |

No se detectaron defectos en la lógica de negocio. Los ajustes de código fueron los
`conftest.py` de tests, necesarios para que la guía sin Docker sea real y para que
ninguna ejecución pueda borrar datos de desarrollo. La otra escritura fue la
regeneración de `RESULTADOS.md` por el propio comando de la Parte A.

## 5. Tests y comprobaciones

### Backend

```text
$ docker compose run --rm backend pytest
72 passed, 1 warning in 6.32s

$ docker compose run --rm backend ruff check .
All checks passed!

$ docker compose run --rm backend ruff format --check .
20 files already formatted
```

### Aislamiento de la base de datos de pruebas

- `backend/tests/conftest.py` fija `DATABASE_URL` a `forestal_test` antes de que
  ningún test importe la aplicación, aunque se recolecten antes los unitarios.
- La suite pasa con los dos órdenes: `pytest` y `pytest tests/unit tests/integration`
  (**72 passed** en ambos).
- El guardián de los fixtures rechaza `forestal` y una base nula, y acepta
  `forestal_test`.
- Tras las ejecuciones, la base de desarrollo conserva sus **3 fincas** y
  `forestal_test` queda con **0 filas**.
- La ejecución sin Docker terminó con código de salida 0 y las tres fincas
  intactas.

### Frontend

```text
$ docker compose run --rm frontend npm test
Test Files  3 passed (3)
Tests       16 passed (16)

$ docker compose run --rm frontend npm run build
✓ 48 modules transformed.
dist/index.html                   0.98 kB │ gzip:   0.51 kB
dist/assets/index-*.css          35.81 kB │ gzip:  11.46 kB
dist/assets/index-*.js          337.95 kB │ gzip: 102.89 kB
✓ built in 5.25s
```

`npm run build` ejecuta `tsc --noEmit` con `strict`, `noUnusedLocals` y
`noUnusedParameters`: TypeScript en verde.

### Parte A

```text
$ docker compose run --rm backend python scripts/resultados.py
Escritos /repo/resultados.json y /repo/RESULTADOS.md
```

Validación del JSON:

```text
JSON valido: 13.6 ha, 14 parcelas, suma pct_finca 100.0006 %
```

Solo cambió la fecha de `RESULTADOS.md`; `resultados.json` quedó idéntico.

### API real

| Petición | Resultado |
|---|---|
| `GET /fincas` | `200` con 3 fincas |
| `GET /fincas/999999` | `404` con `detail` de texto |
| `POST` sin CRS | `422` con mensaje claro |
| `POST` con geometría inválida | `422` con motivo y sin guardar |
| `POST` con nombre vacío | `422` con mensaje claro |

### Docker desde cero

Se levantó un proyecto temporal (`forestal-verificacion`) con su propio volumen,
sin tocar el volumen real:

- `GET /fincas` devolvió `[]`.
- `POST /fincas` devolvió `201`, 13,6 ha, 14 parcelas y estado `ok`.
- `GET /fincas` devolvió el registro recién creado.
- Se eliminó el proyecto temporal con `down -v` y se restauró el stack real.
- Las tres fincas originales siguen intactas: 3 fincas, 29,74 ha.

### Sin Docker

- Backend: se creó un entorno virtual con Python 3.11 en un contenedor limpio, se
  ejecutó `pip install -e ".[dev]"` y la suite completa terminó con **72 tests
  pasados** y código de salida 0. `DATABASE_URL` se tomó de `backend/.env`, sin
  exportarlo en el entorno, contra el PostgreSQL del host.
- Frontend: con Node 20.15.1 en el host, `npm test` (16 tests) y `npm run build`
  terminaron correctamente.

### Navegador

- 3 fincas, 29,74 ha, detalle de Los Pinarejos con 14 parcelas.
- Sin errores en consola tras restaurar el stack.

## 6. Resumen

**Hecho:** `AI_LOG.md` con cinco errores reales; README definitivo con guías con y
sin Docker; entregables revisados; auditoría de contrato, CRS, geometrías,
superficies, Catastro, Parte A y frontend; suite completa, Ruff, TypeScript, build,
Parte A y arranque desde cero verificados; `conftest.py` corregido para leer
`backend/.env` y para que los tests nunca puedan borrar datos de desarrollo;
commit del sprint y árbol limpio.

**No hecho:** push del Sprint 7. No está autorizado todavía. Tampoco se añadieron
funcionalidades ni se refactorizó código terminado.

**Riesgos:** el Catastro y las teselas de OSM son servicios externos; la demo no es
una configuración de producción; la guía sin Docker se validó con Python 3.11 y
Node 20, pero el entorno habitual de la demo es Docker.

**Siguiente paso:** revisión del responsable y, si la aprueba, push final de `main`.
