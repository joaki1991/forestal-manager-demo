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
