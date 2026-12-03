# Forestal Manager

Demo de gestión forestal que cruza fincas con parcelas del Catastro. Resuelve la
prueba técnica descrita en [`docs/PRUEBA_TECNICA.md`](docs/PRUEBA_TECNICA.md).

> **Estado: Sprint 1 de 7.** La infraestructura y los endpoints de lectura
> funcionan. `POST /fincas`, el análisis geoespacial y el frontend llegan en los
> siguientes sprints. Ver [`docs/PLAN.md`](docs/PLAN.md).

## Requisitos

- Docker con Docker Compose (versión reciente).
- Puerto `8000` libre para la API y `5439` libre para PostgreSQL.
- Node.js 20+ solo si se ejecuta el frontend fuera de Docker (a partir del Sprint 6).

No hace falta Python instalado en el equipo: todo el backend se ejecuta en Docker.

## Arranque desde cero

```bash
cp .env.example .env        # opcional: los valores por defecto ya funcionan
docker compose up --build
```

La API queda en <http://localhost:8000> y la documentación interactiva en
<http://localhost:8000/docs>.

Comprobación rápida:

```bash
curl http://localhost:8000/fincas
# []
```

Para parar:

```bash
docker compose down
```

Si se quiere borrar también la base de datos:

```bash
docker compose down -v
```

## Endpoints (Sprint 1)

| Método | Ruta | Estado |
|---|---|---|
| `GET` | `/fincas` | Implementado. `200` con `[{id, nombre, superficie_ha}]` |
| `GET` | `/fincas/{id}` | Implementado. `200` con la finca o `404` |
| `POST` | `/fincas` | Pendiente (Sprint 4) |

El contrato exacto está en el enunciado y en [`AGENTS.md`](AGENTS.md) §4.

## Tests

Se ejecutan contra un PostgreSQL real (nunca SQLite). El propio test crea la base
de datos `forestal_test` a partir de `DATABASE_URL` y limpia la tabla entre casos:

```bash
docker compose run --rm backend pytest
```

Lint:

```bash
docker compose run --rm backend ruff check .
```

## Estructura

```
backend/
  src/app/
    main.py      # app FastAPI
    config.py    # configuración por entorno
    db.py        # engine, sesión y creación de esquema
    models.py    # tablas SQLAlchemy
    schemas.py   # contratos Pydantic
    api.py       # endpoints
  tests/
docs/
  PRUEBA_TECNICA.md
  PLAN.md
  sprints/
```

## Decisiones tomadas

- **PostgreSQL en el puerto 5439 del host** para no chocar con el 5432 (otros
  proyectos) ni con el 5433 (otro contenedor en marcha). Dentro de la red de
  Compose sigue siendo el 5432.
- **Sin Alembic**: el esquema se crea con `create_all` al arrancar. Para una demo
  de este tamaño, una herramienta de migraciones añade coste sin beneficio.
- **Base de datos de test separada** (`forestal_test`), creada por el propio test.
  Así los tests no ensucian los datos de desarrollo.
- **Sin SQLite**: la prueba exige PostgreSQL y SQLite no reproduce su
  comportamiento.
- **`CATASTRO_WFS_URL` como variable de entorno** desde el principio, porque el
  enunciado la usa para simular fallos.
- **Contenedor de desarrollo como root**: en Windows los bind mounts no
  conservan propietario y un usuario no root provoca errores de permisos al
  escribir cachés. Es una decisión de ergonomía para la demo, no apta para
  producción.

## Limitaciones actuales

- Solo lectura: no hay alta de fincas todavía.
- Sin análisis geoespacial ni Catastro (Sprints 2–4).
- Sin frontend (Sprint 6).
