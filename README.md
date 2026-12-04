# Forestal Manager

Demo de gestión forestal que cruza fincas con las parcelas del Catastro. Resuelve la
prueba técnica descrita en [`docs/PRUEBA_TECNICA.md`](docs/PRUEBA_TECNICA.md):
calcula la superficie de una finca, obtiene las parcelas catastrales que ocupa,
mide qué parte de cada parcela queda dentro y lo muestra en una interfaz con mapa.

> **Estado: entrega completa.** La API, la Parte A y la interfaz React funcionan.
> Se pueden dar de alta fincas, verlas en un listado, consultar su detalle con el
> mapa de parcelas y regenerar `resultados.json` y `RESULTADOS.md` con datos reales.

![Panel principal con las fincas de prueba](docs/capturas/frontend-escritorio.jpeg)

## Qué resuelve

Una finca se declara con un nombre, una geometría en WKT y un CRS explícito. El
sistema:

1. Valida el CRS y la geometría, **sin reparar** polígonos inválidos.
2. Reproyecta de ED50 a ETRS89 cuando hace falta y calcula el huso UTM real.
3. Consulta el WFS del Catastro por el rectángulo de la finca.
4. Recorta cada parcela contra el polígono exacto de la finca.
5. Calcula hectáreas dentro, porcentaje de la finca y porcentaje de la parcela.
6. Guarda la finca aunque el Catastro falle, dejando el estado de la capa visible.
7. Dibuja la finca y las parcelas recortadas en un mapa Leaflet.

## Tecnologías

| Capa | Tecnología |
|---|---|
| Backend | Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0 |
| Geoespacial | Shapely 2 y PyProj 3.7 (sin PostGIS) |
| Base de datos | PostgreSQL 16 |
| Frontend | React 18, TypeScript estricto y Vite 5 |
| Mapas | Leaflet 1.9 con teselas de OpenStreetMap |
| Tests | Pytest (backend) y Vitest + Testing Library (frontend) |
| Infraestructura | Docker Compose |

## Arquitectura general

```text
Navegador
  └─ React + Vite (:5173)
       └─ HTTP /fincas
            └─ FastAPI (:8000)
                 ├─ services.py  → recorte, porcentajes y alta
                 │    ├─ geo.py       → CRS, reproyección, huso y superficies
                 │    └─ catastro.py  → WFS del Catastro y parseo GML
                 └─ SQLAlchemy → PostgreSQL (:5439 en Docker)
Parte A: backend/scripts/resultados.py
  └─ reutiliza services.py, geo.py y catastro.py (no duplica cálculos)
```

La separación es deliberada: `api.py` solo habla HTTP, `services.py` compone el
negocio, `geo.py` concentra toda la lógica geoespacial y `catastro.py` no conoce
ni FastAPI ni SQLAlchemy. El frontend no recalcula reglas de dominio: pinta lo que
devuelve la API.

## Requisitos

**Con Docker (opción recomendada):**

- Docker con Docker Compose v2.
- Puertos libres: `8000` (API), `5439` (PostgreSQL) y `5173` (frontend).
- Salida a Internet para consultar el Catastro real y cargar las teselas del mapa.

**Sin Docker:**

- Python 3.11 o superior.
- Node.js 20 o superior y npm.
- PostgreSQL 16.
- Salida a Internet para el Catastro y las teselas.

## Variables de entorno

| Variable | Valor por defecto | Dónde se usa |
|---|---|---|
| `POSTGRES_USER` | `forestal` | Docker Compose |
| `POSTGRES_PASSWORD` | `forestal` | Docker Compose |
| `POSTGRES_DB` | `forestal` | Docker Compose |
| `POSTGRES_PORT` | `5439` | Puerto de PostgreSQL en el host (Docker) |
| `DATABASE_URL` | `postgresql+psycopg://forestal:forestal@localhost:5439/forestal` | Backend |
| `CATASTRO_WFS_URL` | `http://ovc.catastro.meh.es/INSPIRE/wfsCP.aspx` | Backend |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Backend |
| `VITE_API_URL` | `http://localhost:8000` | Frontend (se compila dentro del bundle) |
| `RESULTADOS_DIR` | raíz del repositorio | Script de la Parte A (opcional) |

El repositorio incluye `.env.example` en la raíz y `frontend/.env.example`. Los
valores por defecto son de desarrollo y no son secretos. **Nunca se publica un
`.env` real**: está excluido en `.gitignore`.

---

## Opción 1 — Ejecución con Docker Compose

Esta es la forma usada para desarrollar y verificar la demo. Levanta PostgreSQL, la
API y el frontend con un solo comando.

### 1. Requisitos previos

- Docker Desktop o Docker Engine con Compose v2 (`docker compose version`).
- Los puertos `8000`, `5439` y `5173` libres.

### 2. Configuración

Copiar el ejemplo (opcional: los valores por defecto ya funcionan):

```bash
# Linux / macOS
cp .env.example .env

# Windows PowerShell
Copy-Item .env.example .env
```

Editar `.env` solo si hace falta cambiar credenciales, puertos o la URL del
Catastro. El archivo `.env` no se versiona.

### 3. Arranque

```bash
docker compose up --build
```

Para dejarlo en segundo plano:

```bash
docker compose up --build -d
docker compose logs -f backend
```

La primera vez tarda más porque construye las imágenes e instala dependencias.

### 4. Acceso

| Servicio | URL |
|---|---|
| Interfaz | <http://localhost:5173> |
| API | <http://localhost:8000> |
| Documentación interactiva (Swagger) | <http://localhost:8000/docs> |
| Documentación alternativa (ReDoc) | <http://localhost:8000/redoc> |

Comprobación rápida:

```bash
curl http://localhost:8000/fincas
# []
```

### 5. Tests y calidad

```bash
docker compose run --rm backend pytest
docker compose run --rm backend ruff check .
docker compose run --rm backend ruff format --check .

docker compose run --rm frontend npm test
docker compose run --rm frontend npm run build
```

`npm run build` ejecuta antes `tsc --noEmit`, así que también valida TypeScript.

### 6. Parar los servicios

```bash
docker compose down
```

Los datos de PostgreSQL se conservan en el volumen `pgdata`.

### 7. Eliminar contenedores y volúmenes

```bash
docker compose down -v
```

> **Aviso:** `-v` elimina el volumen de PostgreSQL y, con él, **todas las fincas
> guardadas**. Úsalo solo si quieres empezar de cero. No hay copia de seguridad
> automática.

### 8. Problemas habituales

| Síntoma | Causa y solución |
|---|---|
| `port is already allocated` | Otro proceso ocupa `8000`, `5173` o `5439`. Para la base de datos se puede cambiar `POSTGRES_PORT` en `.env`; para la API y el frontend, edita los puertos en `docker-compose.yml` o detén el otro servicio. |
| El CSS o el código no se actualiza | En Windows el watcher de Vite a veces no detecta cambios en el bind mount. Reinicia el frontend: `docker compose restart frontend`. |
| Cambio de dependencias sin efecto | Reconstruye: `docker compose build --no-cache backend` (o `frontend`) y vuelve a levantar. |
| Error de columnas tras cambiar el modelo | No hay Alembic. Recrea el volumen con `docker compose down -v` (perderás los datos) o migra el esquema a mano. |
| La API no responde desde el navegador | Comprueba que el backend está en `http://localhost:8000` y que `CORS_ORIGINS` incluye el origen del frontend. |

---

## Opción 2 — Ejecución sin Docker

Esta guía ejecuta los mismos servicios manualmente. La aplicación y el contrato de
la API son idénticos; solo cambia cómo se arranca cada pieza.

### 1. PostgreSQL local

Instala PostgreSQL 16 y crea un usuario y una base de datos. Desde `psql` como
superusuario (`postgres`):

```sql
CREATE ROLE forestal LOGIN PASSWORD 'forestal' CREATEDB;
CREATE DATABASE forestal OWNER forestal;
```

`CREATEDB` es necesario porque los tests crean su propia base de datos
`forestal_test` a partir de `DATABASE_URL`. Si el rol ya existe:

```sql
ALTER ROLE forestal WITH LOGIN PASSWORD 'forestal' CREATEDB;
```

La conexión del backend se declara con `DATABASE_URL`. En una instalación local
normal, PostgreSQL escucha en el puerto `5432`:

```text
postgresql+psycopg://forestal:forestal@localhost:5432/forestal
```

> El valor por defecto de `config.py` usa el puerto `5439`, pensado para el
> PostgreSQL de Docker. Sin Docker hay que indicar `DATABASE_URL` de forma
> explícita.

El esquema se crea solo con `create_all` al arrancar el backend. No hay Alembic.

### 2. Backend (FastAPI)

**Requisitos:** Python 3.11 o superior (la imagen de Docker usa 3.11).

Crear y activar un entorno virtual desde `backend/`:

```bash
cd backend

# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate

# Windows PowerShell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Instalar dependencias (incluye Pytest y Ruff):

```bash
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

Crear `backend/.env` con la configuración local:

```dotenv
DATABASE_URL=postgresql+psycopg://forestal:forestal@localhost:5432/forestal
CATASTRO_WFS_URL=http://ovc.catastro.meh.es/INSPIRE/wfsCP.aspx
CORS_ORIGINS=http://localhost:5173,http://localhost:4173
```

`config.py` lee `.env` desde el directorio de trabajo, así que arranca el backend
desde `backend/`. También puedes exportar las variables en la shell en lugar de
crear el archivo.

Arrancar la API:

```bash
uvicorn app.main:app --reload --port 8000
```

Queda en <http://localhost:8000>, con Swagger en <http://localhost:8000/docs>.

Tests y lint:

```bash
pytest
ruff check .
ruff format --check .
```

### 3. Frontend (React + Vite)

**Requisitos:** Node.js 20 o superior y npm.

```bash
cd frontend
npm ci
```

`npm ci` instala exactamente las versiones de `package-lock.json`. Si vas a cambiar
dependencias, usa `npm install` y vuelve a commitear el lockfile.

Configurar la URL de la API:

```bash
# Linux / macOS
cp .env.example .env

# Windows PowerShell
Copy-Item .env.example .env
```

Contenido de `frontend/.env`:

```dotenv
VITE_API_URL=http://localhost:8000
```

Arrancar el servidor de desarrollo:

```bash
npm run dev
```

La interfaz queda en <http://localhost:5173>. Vite lee `VITE_API_URL` al arrancar;
si la cambias, reinicia el servidor.

Tests y build:

```bash
npm test
npm run build
```

### 4. Build de producción del frontend

`npm run build` genera `frontend/dist/`. La variable `VITE_API_URL` **se incrusta
en el bundle en tiempo de compilación**, no se lee al servir los archivos:

```bash
VITE_API_URL=https://api.ejemplo.com npm run build
```

Para probar el build en local:

```bash
npm run preview
# http://localhost:4173
```

`vite preview` es solo una comprobación local; para producción sirve `dist/` con un
servidor estático (Nginx, Caddy, etc.). En ese caso:

- Añade el origen real del frontend a `CORS_ORIGINS` del backend.
- Sirve la API con un servidor de producción (por ejemplo, `uvicorn` sin
  `--reload`) y una `DATABASE_URL` real.
- No uses el servidor de desarrollo de Vite ni el `--reload` de Uvicorn como
  despliegue de producción.

### 5. Catastro y servicios externos

- **Catastro:** `CATASTRO_WFS_URL` apunta por defecto al WFS público
  `http://ovc.catastro.meh.es/INSPIRE/wfsCP.aspx`. No requiere clave ni
  credenciales. Se necesita Internet para dar de alta fincas y para generar la
  Parte A.
- **Teselas del mapa:** OpenStreetMap se carga desde el navegador; también necesita
  Internet. No requiere clave.
- **Tests:** no usan red. El Catastro se simula con `httpx.MockTransport` y
  fixtures XML sintéticos.
- **PostgreSQL:** único servicio de datos propio. No hay otros servicios externos.

### 6. Problemas habituales

| Síntoma | Causa y solución |
|---|---|
| `ModuleNotFoundError: app` | No se instaló el paquete editable. Ejecuta `pip install -e ".[dev]"` desde `backend/` con el entorno virtual activo. |
| No conecta con PostgreSQL | Revisa `DATABASE_URL`: usuario, contraseña, host y puerto. Sin Docker suele ser `5432`, no `5439`. |
| Los tests no crean `forestal_test` | El rol de PostgreSQL necesita `CREATEDB`, o crea la base `forestal_test` a mano y da permisos al rol. |
| Error de CORS al usar `npm run preview` | Añade `http://localhost:4173` a `CORS_ORIGINS` y reinicia el backend. |
| El frontend llama a la URL equivocada | `VITE_API_URL` se lee al arrancar o al compilar. Cámbiala y reinicia `npm run dev` o vuelve a hacer `npm run build`. |
| `.env` ignorado | El backend lee `.env` desde el directorio de trabajo; arráncalo desde `backend/` o exporta las variables en la shell. |
| Python demasiado antiguo | Se requiere 3.11+. Comprueba `python --version`. |

---

## Uso de la interfaz

- **Listado:** nombre, superficie y estado de la consulta catastral (`ok`, `vacio` o
  `fallida`) de cada finca. La primera se selecciona automáticamente.
- **Alta:** nombre, WKT y CRS obligatorio, sin valor por defecto. El botón «Usar
  ejemplo» rellena «Los Pinarejos» con su WKT real en `EPSG:23030`. Mientras se
  analiza se muestra un indicador de carga; el alta puede tardar varios segundos
  porque consulta el WFS del Catastro.
- **Detalle:** superficie, número de parcelas, estado catastral, mapa y tabla con
  `ha_dentro`, `% de la finca` y `% de la parcela`. Al pulsar una referencia o una
  parcela del mapa se resalta y se muestra su información.
- **Errores:** los mensajes de la API se muestran tal cual, en lenguaje claro, sin
  trazas técnicas. Si la API no responde, se ofrece reintentar.

| Escritorio ancho | Móvil (lista) | Móvil (parcelas) | Validación del alta |
|---|---|---|---|
| ![Escritorio](docs/capturas/frontend-escritorio-ancho.jpeg) | ![Móvil lista](docs/capturas/frontend-movil-lista.jpeg) | ![Móvil parcelas](docs/capturas/frontend-movil-parcelas.jpeg) | ![Validación](docs/capturas/frontend-alta-validacion.jpeg) |

## Endpoints

| Método | Ruta | Respuesta |
|---|---|---|
| `GET` | `/fincas` | `200` con `[{id, nombre, superficie_ha, estado_catastro}]` |
| `GET` | `/fincas/{id}` | `200` con la finca completa o `404` con `{detail}` |
| `POST` | `/fincas` | `201` con la finca analizada; `4xx` con `{detail}` |

Cuerpo de `POST /fincas`:

```json
{
  "nombre": "Los Pinarejos",
  "geometria": "POLYGON ((...))",
  "crs": "EPSG:23030"
}
```

`crs` es obligatorio: sin CRS se rechaza con un mensaje claro. No se asume ningún
sistema de coordenadas por defecto.

`estado_catastro` es un campo adicional (el enunciado permite añadir campos) que
evita al frontend pedir el detalle de cada finca solo para pintar su estado. Además
del contrato, la respuesta incluye `geometria_wgs84` (WKT en EPSG:4326) y
`parcelas_recortadas` (la parte de cada parcela dentro de la finca, también en
EPSG:4326) para el mapa Leaflet.

El alta guarda la finca **aunque el Catastro falle**, con
`capas: [{capa: "catastro", estado: "fallida", motivo: "..."}]`. El contrato exacto
está en el enunciado y en [`AGENTS.md`](AGENTS.md) §4.

## Parte A: resultados

El comando reutiliza el mismo código que la API (no duplica el cálculo) y escribe
`resultados.json` y `RESULTADOS.md` en la raíz del repositorio.

**Con Docker:**

```bash
docker compose run --rm backend python scripts/resultados.py
```

**Sin Docker**, desde `backend/` con el entorno virtual activo:

```bash
python scripts/resultados.py
```

El destino se puede cambiar con `--salida` o con la variable `RESULTADOS_DIR`:

```bash
python scripts/resultados.py --salida /tmp/resultados
```

El comando consulta el WFS real del Catastro, así que necesita salida a Internet.
Si el Catastro falla, termina con código 1 y **no escribe resultados parciales**.

`resultados.json` contiene la estructura exacta del enunciado: superficie de Los
Pinarejos, parcelas que ocupa, dos parcelas por referencia y finca dudosa.
`RESULTADOS.md` documenta el método, el CRS y las transformaciones, la comprobación
de las sumas, la comparación con `cp:areaValue`, el rechazo de la finca dudosa y las
limitaciones. Los números publicados proceden de una ejecución real; no hay valores
simulados.

## Qué cubren los tests

- Rechazo sin CRS, con CRS no EPSG y con geometría inválida, sin repararla.
- ED50 → ETRS89 con coordenada conocida y tolerancia declarada.
- Huso UTM correcto en varios puntos de España (Canarias, Lugo, Tarifa, este).
- Orden latitud/longitud del Catastro, con un test que falla si se invierte.
- Superficie con valor esperado y unidad, y contraste geodésico.
- Catastro `ok`, `vacio` y `fallida` con fixtures sintéticos, sin red.
- Alta con Catastro fallido: la finca se guarda con `estado: fallida`.
- Los tres endpoints con éxito, vacío, 404 y errores de validación.
- Porcentajes: `pct_finca` suma 100 % cuando la cobertura es completa;
  `pct_parcela` no tiene por qué sumar 100 %.
- Frontend: listado, alta, detalle, estados vacíos/error y cliente HTTP.

## Estructura

```text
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
  sprints/       # informes de cada sprint
```

## Decisiones tomadas

- **PostgreSQL en el puerto 5439 del host (Docker)** para no chocar con el 5432
  (otros proyectos) ni con el 5433 (otro contenedor en marcha). Dentro de la red de
  Compose sigue siendo el 5432.
- **Sin Alembic**: el esquema se crea con `create_all` al arrancar. Para una demo
  de este tamaño, una herramienta de migraciones añade coste sin beneficio.
- **Base de datos de test separada** (`forestal_test`), creada por el propio test.
  Así los tests no ensucian los datos de desarrollo.
- **Sin SQLite**: la prueba exige PostgreSQL y SQLite no reproduce su
  comportamiento.
- **`CATASTRO_WFS_URL` como variable de entorno** desde el principio, porque el
  enunciado la usa para simular fallos.
- **Contenedor de desarrollo como root**: en Windows los bind mounts no conservan
  propietario y un usuario no root provoca errores de permisos al escribir cachés.
  Es una decisión de ergonomía para la demo, no apta para producción.
- **`estado_catastro` en el listado** como propiedad derivada de `capas` en el
  modelo, sin consultas adicionales (N+1).
- **Frontend sin framework CSS ni librería de componentes**: CSS propio, iconos SVG
  inline y estado con hooks. Menos dependencias y control total del acabado.
- **Leaflet encapsulado en `src/map/`**: el resto de componentes no importa Leaflet.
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
- El Catastro se consulta por el rectángulo de la finca y se recorta en Python; no
  se pagina ni se hacen peticiones adicionales si la respuesta llega truncada: en
  ese caso la capa queda `fallida`.
- Sin Alembic: un cambio de columnas obliga a recrear el volumen
  (`docker compose down -v`). Ya ocurrió al añadir las geometrías del mapa en el
  Sprint 4.
- **Teselas de OpenStreetMap**: no requieren clave, pero su política de uso es para
  tráfico moderado. Para producción habría que usar un proveedor con clave o
  teselas propias.
- La tabla de parcelas se desplaza en horizontal en pantallas muy estrechas; es
  intencionado para no perder columnas numéricas.
- No hay rutas ni enlaces profundos: el estado seleccionado vive en memoria y se
  pierde al recargar.
- Sin autenticación ni despliegue en producción: es una demo de la prueba. Docker
  Compose usa el servidor de desarrollo de Vite y `uvicorn --reload`; no es una
  configuración de producción.
- La guía sin Docker se validó con Python 3.11 y Node 20, las versiones fijadas por
  el proyecto. El entorno usado para la demo fue Docker.

## Qué haría con más tiempo

- **Paginación y reintentos del Catastro**: si `numberMatched` y `numberReturned` no
  coinciden, hoy la capa queda `fallida`. Con más tiempo se podrían pedir las
  páginas que faltan y reintentar fallos transitorios con un límite acotado.
- **Migraciones con Alembic**: sustituir `create_all` por migraciones versionadas
  para no tener que recrear el volumen cuando cambia el esquema.
- **Despliegue de producción**: build estático del frontend servido por Nginx,
  Uvicorn con varios workers, HTTPS, gestión de secretos y copias de seguridad.
- **Autenticación y multiusuario**: no se pide en la prueba, pero sería el
  siguiente paso para una aplicación real.
- **Análisis en segundo plano**: devolver el alta inmediatamente y calcular las
  parcelas en una cola, con un estado `pendiente` visible en la interfaz.
- **Red Natura 2000**: cruzar la finca con la cartografía del MITECO, uno de los
  opcionales del enunciado.
- **Integración continua**: ejecutar Pytest, Ruff, Vitest y el build en cada push.
- **Caché de consultas**: evitar repetir la misma petición al Catastro para fincas
  o parcelas ya consultadas.
- **Más cobertura geográfica**: probar con fincas reales en los husos 28 a 31 y con
  CRS geográficos distintos de `EPSG:4258`.
- **Accesibilidad y enlaces profundos**: navegación por teclado, foco visible y una
  URL por finca seleccionada.

## Documentación

- [`RESULTADOS.md`](RESULTADOS.md) — método y comprobación de los resultados.
- [`resultados.json`](resultados.json) — resultados de la Parte A en el formato del
  enunciado.
- [`AI_LOG.md`](AI_LOG.md) — uso de IA, supervisión y errores reales detectados.
- [`docs/PRUEBA_TECNICA.md`](docs/PRUEBA_TECNICA.md) — enunciado.
- [`docs/PLAN.md`](docs/PLAN.md) — planificación y trazabilidad de requisitos.
- [`docs/sprints/`](docs/sprints/) — informes de cada sprint.
