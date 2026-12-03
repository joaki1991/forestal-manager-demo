# Sprint 01 — Esqueleto ejecutable

**Fecha:** 3 de diciembre de 2026
**Duración:** 45 min estimados / ≈55 min reales (incluye dos incidencias de entorno)

## 1. Objetivo

Dejar un proyecto que arranque con un solo comando y sirva los dos endpoints de
lectura del contrato contra un PostgreSQL real, con tests de integración en verde.

## 2. Archivos creados

```
.gitignore
.env.example
docker-compose.yml
README.md
backend/.dockerignore
backend/Dockerfile
backend/pyproject.toml
backend/src/app/__init__.py
backend/src/app/config.py
backend/src/app/db.py
backend/src/app/models.py
backend/src/app/schemas.py
backend/src/app/api.py
backend/src/app/main.py
backend/tests/conftest.py
backend/tests/integration/test_fincas.py
docs/sprints/sprint-01.md
```

## 3. Criterios de aceptación

| Criterio | Resultado |
|---|---|
| `docker compose up --build` levanta db + API desde cero | ✔ verificado con `down -v` previo |
| `GET /fincas` devuelve `200` y `[]` | ✔ |
| `GET /fincas/{id}` inexistente devuelve `404` con `{"detail": "<texto>"}` | ✔ |
| El listado solo expone `id`, `nombre`, `superficie_ha` | ✔ test |
| PostgreSQL real, sin SQLite | ✔ contenedor `postgres:16-alpine` |
| Tests de integración en verde | ✔ 4 passed |
| Lint y formato sin errores | ✔ `ruff check` y `ruff format --check` |
| Arranque reproducible según el README | ✔ probado con volumen limpio |

## 4. Implementación

- **Compose**: PostgreSQL 16 con healthcheck y volumen persistente; backend
  FastAPI con recarga en caliente y montaje de `./backend`.
- **Puerto de PostgreSQL en el host: 5439.** El 5432 y el 5433 estaban ocupados
  por otros proyectos en marcha; dentro de la red de Compose sigue siendo 5432.
- **Configuración** con `pydantic-settings`: `DATABASE_URL` y
  `CATASTRO_WFS_URL`. La URL del Catastro ya existe en este sprint porque el
  enunciado la exige, aunque todavía no se use.
- **Modelo `Finca`** con `geometria_wkt`, `crs`, `superficie_ha` y las columnas
  `JSONB` `parcelas` y `capas`, que son las que necesita el contrato a partir del
  Sprint 4.
- **Esquema** con `create_all` al arrancar (sin Alembic, por alcance).
- **Endpoints** con `Annotated[Session, Depends(get_db)]`; el listado usa
  `response_model=list[FincaResumen]`, de modo que Pydantic filtra los campos y no
  se filtra geometría ni `crs`.
- **Tests**: base de datos `forestal_test` derivada de `DATABASE_URL` y creada por
  el propio test; truncado entre casos. Cuatro casos: listado vacío, campos del
  listado, detalle existente y 404 con `detail` de tipo texto.
- Sin `POST /fincas`: corresponde al Sprint 4.

## 5. Tests y comprobaciones

```text
$ docker compose run --rm backend pytest
....                                                                     [100%]
4 passed, 1 warning in 1.83s
```

```text
$ docker compose run --rm backend ruff check .
All checks passed!
```

```text
$ docker compose run --rm backend ruff format --check .
9 files already formatted
```

```text
$ curl.exe -s -i http://localhost:8000/fincas
HTTP/1.1 200 OK
content-type: application/json

[]
```

```text
$ curl.exe -s -i http://localhost:8000/fincas/9999
HTTP/1.1 404 Not Found
content-type: application/json

{"detail":"No existe ninguna finca con ese identificador."}
```

```text
$ docker compose exec -T db psql -U forestal -d forestal -c "\dt"
 Schema |  Name  | Type  |  Owner
--------+--------+-------+----------
 public | fincas | table | forestal
```

## 6. Resumen

**Hecho**

- Infraestructura reproducible, configuración por entorno y endpoints de lectura.
- Suite de integración contra PostgreSQL real.

**No hecho (fuera de alcance)**

- `POST /fincas`, análisis geoespacial, Catastro y frontend.

**Incidencias**

- El `.dockerignore` excluía `tests/`, que el Dockerfile copia: fallo de build
  detectado al primer intento y corregido.
- Los puertos 5432 y 5433 estaban ocupados por otros contenedores del equipo; se
  movió PostgreSQL al 5439 y se documentó.

**Riesgos**

- El arranque depende de que el puerto 8000 esté libre.
- Sin healthcheck del backend: el criterio de "listo" es que `/fincas` responda.

**Siguiente paso**

Sprint 2: núcleo geoespacial (`geo.py`) con CRS obligatorio, validez, orden de
coordenadas, ED50→ETRS89, huso UTM y superficies, con sus unit tests.

---

## 7. Auditoría (4 de diciembre de 2026)

Revisión sin cambios de código. Las comprobaciones se hicieron con el stack
levantado y con una finca sintética de auditoría, eliminada al recrear el volumen.

| # | Comprobación | Resultado |
|---|---|---|
| 1 | Persistencia tras reiniciar el backend | ✔ la finca sigue en PostgreSQL (volumen `pgdata`) |
| 2 | Aislamiento de los tests | ✔ `forestal` intacta; `forestal_test` separada y vacía tras la suite |
| 3 | `.env` y credenciales | ✔ `.env` no existe, está ignorado y no aparece en el historial |
| 4 | Contrato JSON de los endpoints | ✔ claves y tipos exactos; `404` con `detail` de texto |
| 5 | Cuatro tests y warning de Pytest | ✔ 4 passed; warning de Starlette/AnyIO, ajeno al proyecto |
| 6 | Arranque desde cero y espera a PostgreSQL | ✔ `db Healthy` antes de crear el backend |

### Persistencia

Se insertó una finca sintética (`AUDITORIA sintetica`, cuadrado de 100×100 m sin
relación con el Catastro), se leyó por API, se reinició el contenedor del backend
y se volvió a leer. El listado y el detalle devolvieron el mismo registro antes y
después del reinicio: los datos viven en el volumen, no en memoria.

### Aislamiento

La fila de auditoría se usó como canaria. Antes de `pytest`: 1 fila en `forestal`.
Después: la misma fila, y `forestal_test` con 0 filas. `conftest.py` deriva
`<nombre>_test` de `DATABASE_URL` y fija la variable antes de importar la app, de
modo que el engine de test apunta a otra base. Los tests no tocan desarrollo.

### Seguridad

- `.env` no existe en el repositorio, está ignorado por `.gitignore` y no aparece
  en ningún commit del historial.
- El único fichero de entorno versionado es `.env.example`, con
  `POSTGRES_PASSWORD=forestal`, un valor de desarrollo que no da acceso a nada.
- Sin claves privadas, tokens, direcciones de correo ni cadenas de conexión
  reales en el contenido versionado.

### Contrato

| Petición | Respuesta verificada |
|---|---|
| `GET /fincas` | `200` con array y exactamente `{id, nombre, superficie_ha}` |
| `GET /fincas/{id}` | `200` con `{id, nombre, superficie_ha, parcelas, capas}` |
| `GET /fincas/9999` | `404` con `{"detail": "<texto>"}` |
| `POST /fincas` | `405` (fuera del alcance del sprint) |

`GET /fincas/abc` devuelve el `422` por defecto de FastAPI, con `detail` como
lista. No incumple el enunciado (solo exige `404` si la finca no existe), pero es
una inconsistencia con el contrato de errores. Ver mejoras pendientes.

### Tests y warning

Los cuatro tests cubren: listado vacío, claves exactas del listado, detalle de una
finca existente y `404` con `detail` de tipo texto. Todos contra PostgreSQL real.

El warning de Pytest procede de Starlette 0.41.3 con AnyIO 4.16.0: su `TestClient`
usa el alias `anyio.abc.BlockingPortal`, que AnyIO marcó como obsoleto. No afecta
a la aplicación ni a los resultados y desaparecerá al actualizar Starlette.

### Docker

Con `down -v` y `up -d --build`, el orden observado fue `db Starting`, `db
Healthy`, `backend Starting`, `backend Started`. La espera es efectiva por
`depends_on: condition: service_healthy` y el `pg_isready` del healthcheck.

---

## 8. Mejoras pendientes

| # | Mejora | Sprint |
|---|---|---|
| M1 | Normalizar el `422` de validación a `{"detail": "<texto>"}` con un manejador único | Sprint 4 |
| M2 | Exponer la geometría de la finca y de las parcelas recortadas para el mapa | Sprints 4 y 6 |
| M3 | Revisar el warning de Starlette/AnyIO al actualizar dependencias | Sin fecha (no bloquea) |

M1 es necesaria además para el contrato de `POST /fincas`, que exige `detail` como
cadena. Se implementará junto al alta, no antes.

---

## 9. Cierre

Sprint 1 auditado y aprobado. Commits publicados en `main` con el historial del
sprint; sin cambios de código en esta revisión.

