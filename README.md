# Forestal Manager

Demo de gestión forestal que cruza fincas con parcelas del Catastro. Resuelve la
prueba técnica descrita en [`docs/PRUEBA_TECNICA.md`](docs/PRUEBA_TECNICA.md).

> **Estado: Sprint 6 de 7.** La API, la Parte A y la interfaz React funcionan:
> se pueden dar de alta fincas, verlas en un listado, consultar su detalle con el
> mapa de parcelas y generar `resultados.json` y `RESULTADOS.md` con datos reales.
> Falta el cierre documental del Sprint 7.

![Panel principal con las fincas de prueba](docs/capturas/frontend-escritorio.jpeg)

## Requisitos

- Docker con Docker Compose (versión reciente).
- Puertos libres: `8000` (API), `5439` (PostgreSQL) y `5173` (frontend).
- Opcional: Node.js 20+ para ejecutar el frontend en el host sin Docker.

No hace falta Python instalado en el equipo: todo el backend se ejecuta en Docker.

## Arranque desde cero

```bash
cp .env.example .env        # opcional: los valores por defecto ya funcionan
docker compose up --build
```

Queda todo en marcha:

- Interfaz: <http://localhost:5173>
- API: <http://localhost:8000>
- Documentación interactiva: <http://localhost:8000/docs>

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

### Frontend en el host (alternativa)

Con el backend en Docker y Node 20 instalado:

```bash
cd frontend
cp .env.example .env        # VITE_API_URL=http://localhost:8000
npm install
npm run dev
```

El contenedor y el host comparten el mismo código y las mismas variables; se elige
uno u otro. En ambos casos el navegador llama a `localhost:8000`, por eso el
backend permite CORS desde `http://localhost:5173` (configurable con
`CORS_ORIGINS`).

## Uso de la interfaz

- **Listado:** nombre, superficie y estado de la consulta catastral (`ok`,
  `vacio` o `fallida`) de cada finca. La primera se selecciona automáticamente.
- **Alta:** nombre, WKT y CRS obligatorio, sin valor por defecto. El botón «Usar
  ejemplo» rellena «Los Pinarejos» con su WKT real en `EPSG:23030`. Mientras se
  analiza se muestra un indicador de carga; el alta puede tardar varios segundos
  porque consulta el WFS del Catastro.
- **Detalle:** superficie, número de parcelas, estado catastral, mapa y tabla con
  `ha_dentro`, `% de la finca` y `% de la parcela`. Al pulsar una referencia o una
  parcela del mapa se resalta y se muestra su información.
- **Errores:** los mensajes de la API se muestran tal cual, en lenguaje claro, sin
  trazas técnicas. Si la API no responde, se ofrece reintentar.

| Escritorio ancho | Móvil | Validación del alta |
|---|---|---|
| ![Escritorio](docs/capturas/frontend-escritorio-ancho.jpeg) | ![Móvil](docs/capturas/frontend-movil-lista.jpeg) | ![Validación](docs/capturas/frontend-alta-validacion.jpeg) |

## Endpoints

| Método | Ruta | Estado |
|---|---|---|
| `GET` | `/fincas` | Implementado. `200` con `[{id, nombre, superficie_ha, estado_catastro}]` |
| `GET` | `/fincas/{id}` | Implementado. `200` con la finca o `404` |
| `POST` | `/fincas` | Implementado. `201` con la finca analizada; `4xx` con `{detail}` |

`estado_catastro` es un campo adicional (el enunciado permite añadir campos) que
evita al frontend pedir el detalle de cada finca solo para pintar su estado.

El alta guarda la finca **aunque el Catastro falle**, con
`capas: [{capa: "catastro", estado: "fallida", motivo: "..."}]`. Además del
contrato, la respuesta incluye `geometria_wgs84` (WKT en EPSG:4326) y
`parcelas_recortadas` (la parte de cada parcela dentro de la finca, también en
EPSG:4326) para el mapa Leaflet.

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

Backend: se ejecuta contra un PostgreSQL real (nunca SQLite). El propio test crea
la base de datos `forestal_test` a partir de `DATABASE_URL`, recrea su esquema y
limpia la tabla entre casos:

```bash
docker compose run --rm backend pytest
```

Frontend (Vitest + Testing Library, con API y mapa simulados):

```bash
docker compose run --rm frontend npm test
docker compose run --rm frontend npm run build
```

También se pueden ejecutar en el host:

```bash
cd frontend && npm test && npm run build
```

Lint y formato del backend:

```bash
docker compose run --rm backend ruff check .
docker compose run --rm backend ruff format --check .
```

## Estructura

```
backend/
  src/app/
    main.py      # app FastAPI y CORS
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
frontend/
  src/
    api/         # cliente HTTP tipado y tipos de la API
    components/  # listado, alta, detalle, tabla y estados
    map/         # único punto que importa Leaflet
    util/        # formato de números y mensajes de error
  public/
docs/
  PRUEBA_TECNICA.md
  PLAN.md
  capturas/      # capturas reales de la interfaz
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
- **`estado_catastro` en el listado** como propiedad derivada de `capas` en el
  modelo, sin consultas adicionales (N+1).
- **Frontend sin framework CSS ni librería de componentes**: CSS propio, iconos
  SVG inline y estado con hooks. Menos dependencias y control total del acabado.
- **Leaflet encapsulado en `src/map/`**: el resto de componentes no importa
  Leaflet.
- **Conversión WKT → GeoJSON con `@terraformer/wkt`**: el frontend no reimplementa
  el parseo de geometrías ni las reglas de negocio.
- **Teselas de OpenStreetMap**: CARTO exige clave de API para sus teselas, así que
  se usa el mapa estándar de OSM (sin clave) con una capa de color suavizada.

## Limitaciones actuales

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
- **Teselas de OpenStreetMap**: no requieren clave, pero su política de uso es
  para tráfico moderado. Para producción habría que usar un proveedor con clave o
  teselas propias.
- La tabla de parcelas se desplaza en horizontal en pantallas muy estrechas; es
  intencionado para no perder columnas numéricas.
- No hay rutas ni enlaces profundos: el estado seleccionado vive en memoria y se
  pierde al recargar.
- Sin autenticación ni despliegue en producción: es una demo de la prueba.
