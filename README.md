# Forestal Manager

Demo de gestión forestal que cruza fincas con parcelas del Catastro. Resuelve la
prueba técnica descrita en [`docs/PRUEBA_TECNICA.md`](docs/PRUEBA_TECNICA.md).

> **Estado: Sprint 5 de 7.** La API y la Parte A funcionan: se pueden dar de alta
> fincas, analizarlas y generar `resultados.json` y `RESULTADOS.md` con datos
> reales. Faltan el frontend y el cierre documental. Ver
> [`docs/PLAN.md`](docs/PLAN.md).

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

## Endpoints

| Método | Ruta | Estado |
|---|---|---|
| `GET` | `/fincas` | Implementado. `200` con `[{id, nombre, superficie_ha}]` |
| `GET` | `/fincas/{id}` | Implementado. `200` con la finca o `404` |
| `POST` | `/fincas` | Implementado. `201` con la finca analizada; `4xx` con `{detail}` |

El alta guarda la finca **aunque el Catastro falle**, con
`capas: [{capa: "catastro", estado: "fallida", motivo: "..."}]`. Además del
contrato, la respuesta incluye `geometria_wgs84` (WKT en EPSG:4326) y
`parcelas_recortadas` (la parte de cada parcela dentro de la finca, también en
EPSG:4326) para el futuro mapa Leaflet.

El contrato exacto está en el enunciado y en [`AGENTS.md`](AGENTS.md) §4.

## Parte A: resultados

```bash
docker compose run --rm backend python scripts/resultados.py
```

Genera en la raíz del repositorio:

- **`resultados.json`**: estructura exacta del enunciado (superficie de Los
  Pinarejos, parcelas que ocupa, dos parcelas por referencia y finca dudosa).
- **`RESULTADOS.md`**: método, CRS y transformaciones, comprobación de las sumas,
  comparación con `cp:areaValue`, rechazo de la finca dudosa y limitaciones.

El comando consulta el WFS real del Catastro, así que necesita salida a Internet.
Si el Catastro falla, termina con código 1 y **no escribe resultados parciales**.
El destino se puede cambiar con `--salida` o con la variable `RESULTADOS_DIR`.

Los números publicados proceden de la ejecución real; no hay valores simulados.
Los tests de la Parte A usan `httpx.MockTransport` y fixtures sintéticos.

## Tests

Se ejecutan contra un PostgreSQL real (nunca SQLite). El propio test crea la base
de datos `forestal_test` a partir de `DATABASE_URL`, recrea su esquema y limpia la
tabla entre casos:

```bash
docker compose run --rm backend pytest
```

Lint y formato:

```bash
docker compose run --rm backend ruff check .
docker compose run --rm backend ruff format --check .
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
    geo.py       # CRS, reproyección, huso, superficies y validez
    catastro.py  # cliente WFS y parseo del GML
    services.py  # recorte, porcentajes y alta con persistencia
    parte_a.py   # cálculo y redacción de la Parte A
    api.py       # endpoints
  scripts/
    resultados.py  # comando que genera resultados.json y RESULTADOS.md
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

- Sin frontend: la API ya devuelve las geometrías para el mapa, pero no hay
  interfaz React/Leaflet (Sprint 6).
- La Parte A depende de que el WFS del Catastro esté disponible; si falla, no se
  publican resultados parciales.
- `cp:areaValue` y la geometría no tienen por qué coincidir; `RESULTADOS.md`
  publica ambos valores y no los corrige.
- La suma de `pct_finca` no se fuerza a 100 %: huecos, solapes y diferencias de
  transformación se reflejan tal cual.
- El catastro se consulta por el rectángulo de la finca y se recorta en Python;
  no se pagina ni se hacen peticiones adicionales si la respuesta llega truncada:
  en ese caso la capa queda `fallida`.
- Sin Alembic: un cambio de columnas obliga a recrear el volumen
  (`docker compose down -v`). Ya ocurrió al añadir las geometrías del mapa en el
  Sprint 4.
- Sin autenticación ni despliegue en producción: es una demo de la prueba.
