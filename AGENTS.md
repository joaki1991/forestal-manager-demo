# AGENTS.md

Guía de trabajo para agentes de IA y personas que colaboran en este repositorio.
Es de **obligado cumplimiento**. Si una instrucción de este documento entra en
conflicto con una petición puntual, se detiene la implementación y se pregunta.

Idioma de trabajo: **español** (nombres de dominio en español, coherentes con el
contrato de la API; términos técnicos estándar en inglés cuando no haya un
equivalente claro. Documentación, commits y comunicación en español).

**Restricción global: la prueba se entrega el domingo 6 de diciembre a las 23:59 y
debe completarse en 4–6 horas de trabajo efectivo.** Al llegar a 6 horas se para y
se documenta en el README lo que ha faltado, tal como exige el enunciado. Ver
sección 12.

---

## 1. Reglas de oro

Por orden de prioridad:

1. **El enunciado manda.** `docs/PRUEBA_TECNICA.md` es la única fuente de
   requisitos. Si algo no está ahí, no se implementa: se pregunta.
2. **No inventar resultados.** Ni datos del Catastro, ni geometrías, ni
   superficies. Todo número entregado procede de una ejecución real y
   reproducible. Los fixtures de test son sintéticos y están etiquetados.
3. **No reparar geometrías inválidas automáticamente.**
4. **No asumir sistemas de coordenadas.** Sin CRS declarado, se rechaza.
5. **Sprints cortos y cerrados.** Un sprint = un objetivo. Nada fuera del actual.
6. **Verificar con tests después de cada implementación** y mostrar el resultado
   real.
7. **No hacer `git commit` ni `git push` sin autorización expresa.** El enunciado
   pide historial de commits: se propone una autorización por sprint y **nunca** se
   hace push sin pedirlo.
8. **Priorizar que el resultado sea correcto y comprobable** sobre la elegancia.

---

## 2. Enunciado, entregables y alcance

Enunciado literal en **`docs/PRUEBA_TECNICA.md`** (ya incorporado). No se resume,
no se reinterpreta y no se le añaden requisitos. Si una condición es ambigua, se
pregunta antes de codificar.

La prueba tiene **dos partes** y las dos son obligatorias:

| Parte | Qué es | Entregables |
|---|---|---|
| **A** | Un comando que calcula las respuestas y las guarda con el formato exacto | `resultados.json`, `RESULTADOS.md` |
| **B** | Aplicación: API con contrato fijo + interfaz React con mapa | código, tests, `README.md` |

Documentación exigida por el enunciado:

- `README.md` — arranque, decisiones y por qué, limitaciones, qué se haría con más
  tiempo, y lo que ha faltado si se agotan las 6 h.
- `RESULTADOS.md` — cómo se obtuvieron y cómo se comprobaron los resultados.
- `resultados.json` — formato exacto del enunciado.
- `AI_LOG.md` — herramientas de IA usadas, para qué, y **al menos dos casos reales**
  en los que la IA se equivocó o se quedó corta y cómo se detectó.

Reglas sobre estos documentos:

- `AI_LOG.md` se escribe con hechos ocurridos durante el desarrollo. **Prohibido
  inventar anécdotas** para cumplir el requisito de "dos casos".
- `resultados.json` se genera ejecutando el comando, nunca escribiéndolo a mano.
- Los campos y claves de `resultados.json` son **exactamente** los del enunciado,
  incluidos los nombres y la anidación. No se renombran.
- El enunciado permite añadir campos a la finca de la API, pero no a
  `resultados.json`.

Los **opcionales** (análisis en segundo plano, Red Natura 2000, CI) no se
implementan. Solo se valorarían si sobrara tiempo tras cerrar todo lo obligatorio.

---

## 3. Stack y límites técnicos

Stack **fijado**:

| Capa | Tecnología |
|---|---|
| Backend | Python 3.11+ y FastAPI |
| Geoespacial | Shapely y PyProj |
| Base de datos | PostgreSQL y SQLAlchemy |
| Frontend | React, TypeScript y Vite |
| Mapas | Leaflet |
| Tests | Pytest |
| Infraestructura | Docker Compose |

Límites decididos (no reabrir sin aprobación):

- **PostGIS: prohibido.** La geometría se persiste como WKT y los cálculos se
  hacen en Python con Shapely y PyProj.
- **Autenticación: no se implementa.** No se solicita.
- **Alembic: no se introduce.** Esquema con `SQLAlchemy.metadata.create_all` al
  arrancar. Si cambia de forma incompatible, se recrea el volumen y se documenta.
- **Sin umbrales de cobertura.** Se exigen los tests de la sección 10, no un
  porcentaje.
- **Sin versionado de API.** Rutas literales del enunciado.
- **Sin dependencias nuevas** no justificadas por un requisito. Nada de gestor de
  estado global, librería de componentes, framework CSS ni capa de caché.
- Versiones fijadas en los manifiestos. Nada instalado globalmente en el host.

---

## 4. Contrato de API (cerrado)

Exactamente estos endpoints, **sin prefijo**:

### `POST /fincas`

Cuerpo: `{"nombre": str, "geometria": "<WKT>", "crs": "EPSG:23030" | null}`

- Valida la entrada, calcula superficie y parcelas, y guarda la finca.
- **201** con la finca completa.
- **4xx** con `{"detail": "<mensaje>"}` si la entrada no es válida.

### `GET /fincas`

- **200** con `[{"id", "nombre", "superficie_ha"}]`.

### `GET /fincas/{id}`

- **200** con la finca completa, o **404** si no existe.

### Finca

```json
{
  "id": 1,
  "nombre": "Los Pinarejos",
  "superficie_ha": 0.0,
  "parcelas": [
    {"refcat": "...", "ha_dentro": 0.0, "pct_finca": 0.0, "pct_parcela": 0.0}
  ],
  "capas": [
    {"capa": "catastro", "estado": "ok" | "vacio" | "fallida", "motivo": null}
  ]
}
```

Reglas:

- **No se usa `/api/v1`** ni ningún otro prefijo: las pruebas automáticas
  comprueban las rutas literalmente.
- `{"detail": ...}` debe ser **una cadena**, no la lista de errores por defecto de
  FastAPI. Hay que normalizar el manejador de errores de validación para cumplir
  el contrato.
- `estado` usa los valores exactos `ok`, `vacio` y `fallida` (sin acentos).
- Se pueden añadir campos a la finca, pero nunca quitar ni renombrar los exigidos.
- Toda respuesta se declara con `response_model` de Pydantic.
- Los mensajes de error deben entenderse **sin ser informático** (también los ve
  el usuario en el frontend).

---

## 5. Arquitectura y estructura

Estructura de referencia, deliberadamente mínima:

```
/
├── AGENTS.md
├── README.md
├── RESULTADOS.md
├── resultados.json
├── AI_LOG.md
├── docker-compose.yml
├── .env.example
├── docs/
│   ├── PRUEBA_TECNICA.md
│   └── sprints/
├── backend/
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── src/app/
│   │   ├── main.py            # app FastAPI, sin prefijo
│   │   ├── config.py          # incluye CATASTRO_WFS_URL
│   │   ├── db.py              # engine, sesión, create_all
│   │   ├── models.py          # SQLAlchemy 2.0 tipado
│   │   ├── schemas.py         # Pydantic v2
│   │   ├── api.py             # los 3 endpoints
│   │   ├── services.py        # alta, análisis, recorte, porcentajes
│   │   ├── catastro.py        # cliente WFS + parseo GML + tres estados
│   │   └── geo.py             # CRS, reproyección, huso, área, validez
│   ├── scripts/
│   │   └── resultados.py      # Parte A → resultados.json
│   └── tests/
│       ├── unit/
│       ├── integration/
│       └── fixtures/          # XML sintéticos del Catastro
└── frontend/
    ├── package.json
    ├── vite.config.ts
    └── src/
        ├── api.ts
        ├── map/               # único punto que importa Leaflet
        └── ...
```

Principios:

- Separación `api` (HTTP) → `services` (negocio) → `models` (persistencia).
- **Toda** la lógica geoespacial vive en `geo.py`.
- El cliente del Catastro vive en `catastro.py` y no conoce FastAPI ni SQLAlchemy.
- **La Parte A reutiliza `geo.py`, `catastro.py` y `services.py`.** Prohibido
  duplicar el cálculo en el script: si difieren, uno de los dos está mal.
- El frontend no replica reglas de dominio.
- Una sola implementación de cada regla geográfica.

---

## 6. Invariantes geoespaciales

### 6.1 CRS obligatorio

- Sin CRS declarado → **rechazo** con mensaje claro. Nunca un valor por defecto.
- CRS por código EPSG (`pyproj.CRS.from_epsg`), no por cadenas libres.
- Toda función de `geo.py` recibe el CRS como parámetro obligatorio.
- Toda reproyección deja constancia del origen y destino.

CRS presentes en la prueba (según el enunciado):

| EPSG | Qué es | Unidades |
|---|---|---|
| 23030 | ED50 / UTM 30N | metros |
| 25828–25831 | ETRS89 / UTM 28–31N | metros |
| 4258 | ETRS89 geográfico (el del Catastro) | grados |

### 6.2 ED50 → ETRS89

- La finca llega en ED50 y hay que pasarla a ETRS89 antes de cruzar con el
  Catastro. Omitirlo desplaza la finca unos **235 m** y produce cruces falsos.
- Transformación explícita con `pyproj.Transformer` (`always_xy=True`), cacheada
  por par de CRS. Se comprueba qué transformación resuelve PROJ
  (`TransformerGroup`) y se documenta la usada.
- Si la mejor transformación depende de rejillas ausentes en la imagen, se detecta
  y se documenta; no se silencia.
- Test obligatorio con coordenada conocida y tolerancia declarada.

### 6.3 Huso UTM

- El huso se **calcula a partir de la ubicación**; no se fija a mano ni se asume
  el 30. España va del huso 28 (Canarias) al 31 (Cataluña y Baleares).
- El análisis se hace en el huso ETRS89 correspondiente a la finca, reproyectando
  también las parcelas.
- Se prueba con fincas en varios husos (al menos una en Canarias y una en el este
  peninsular).

### 6.4 Orden de coordenadas

- **Catastro con `EPSG::4258` espera latitud antes que longitud**, tanto en el
  `bbox` (`LAT_MIN,LON_MIN,LAT_MAX,LON_MAX`) como en `gml:posList` (pares
  lat/lon). Hay que invertirlos al construir el polígono y al enviar el bbox.
- GeoJSON y Shapely usan `(x, y)` = `(lon, lat)`. La inversión ocurre **solo** en
  la frontera con el Catastro.
- Test obligatorio que **falle si se invierte** el orden (punto asimétrico).

### 6.5 Superficies

- Nunca en grados. Se calcula en metros sobre el huso UTM del terreno, o de forma
  geodésica con `pyproj.Geod`. El enunciado admite ambas; se elige una, se
  documenta y se usa en todo el proyecto.
- La unidad se devuelve explícita: `superficie_ha` en hectáreas, `ha_dentro` en
  hectáreas, superficies de parcela en m².
- La conversión ha/m² se hace en un único sitio.

### 6.6 Validez geométrica

- **No se repara nada automáticamente.** Prohibido `buffer(0)`, `make_valid`,
  `set_precision`, snapping o equivalentes silenciosos.
- Se valida con Shapely (`is_valid`, `explain_validity`) y se rechaza con el
  motivo en lenguaje claro.
- También se rechazan geometrías vacías, `null` y no poligonales cuando el
  análisis exija polígonos.

---

## 7. Catastro

- URL base configurable por **`CATASTRO_WFS_URL`**. Se usa para simular fallos en
  las pruebas: nunca se codifica la URL a fuego en el cliente.
- Operaciones: consulta por `bbox` y consulta por `refcat`
  (`STOREDQUERIE_ID=GetParcel`).
- De cada `cp:CadastralParcel` se extraen `cp:nationalCadastralReference`,
  `cp:areaValue` y `gml:posList`.
- **El código HTTP no basta**: el Catastro devuelve casi siempre 200, incluso al
  fallar. La clasificación es por contenido:

| Respuesta | Estado |
|---|---|
| `FeatureCollection` con parcelas | `ok` |
| `ExceptionReport` con «No records founded» | `vacio` |
| Cualquier otro `ExceptionReport`, HTTP ≠ 200, respuesta no XML o timeout | `fallida` |

- Los tres estados tienen tratamiento, test y representación propios.
- **Si el Catastro falla, la finca se guarda igualmente**, con
  `{"capa": "catastro", "estado": "fallida", "motivo": "..."}`. La persistencia
  no depende de un tercero.
- Timeout explícito y acotado; sin reintentos infinitos.
- Los tests **no** dependen del Catastro real: fixtures XML + URL apuntando a un
  stub local o transporte simulado.

---

## 8. Cálculo del análisis

- Recorte: se consulta por el `bbox` de la finca (devuelve parcelas que solo
  tocan el rectángulo), y después se **interseca cada parcela con el polígono
  exacto** de la finca. Solo cuenta la parte común no vacía.
- `pct_finca` = área común / área de la finca. **Suma ≈ 100 %** entre parcelas.
- `pct_parcela` = área común / área de la parcela entera. **No suma 100 %**.
- `ha_dentro` = área común en hectáreas.
- La comprobación de que la suma cuadra con la superficie de la finca se hace en
  `RESULTADOS.md` con los números reales.
- Precisión y redondeo se deciden una vez, se documentan y se aplican igual en
  API, script y documentación.

---

## 9. Calidad

- Python 3.11+, type hints en funciones públicas, Ruff para lint y formato.
- Pydantic v2, SQLAlchemy 2.0 tipado, `response_model` en todos los endpoints.
- Manejo de errores centralizado y contrato `{"detail": "..."}`.
- Logging con nivel configurable; sin `print` en la app.
- Frontend: TypeScript `strict`, componentes funcionales, `any` prohibido salvo
  justificación. Leaflet encapsulado en `src/map/`.
- Mensajes de error en la UI comprensibles para un usuario no técnico.
- Sin código muerto ni abstracciones para un solo uso.

---

## 10. Testing

- `tests/unit` (puro) y `tests/integration` (API + PostgreSQL real). **Prohibido
  SQLite** en integración.
- Deterministas: sin orden implícito, sin `sleep`, sin red.
- Todo bug corregido empieza por un test que lo reproduce.

Tests obligatorios:

1. Sin CRS → rechazo con mensaje.
2. Geometría inválida → rechazo con motivo, **sin reparar**.
3. ED50 → ETRS89 con coordenada conocida y tolerancia.
4. Huso UTM correcto en varios puntos de España.
5. Orden lat/lon del Catastro: test que falla si se invierte.
6. Superficie con valor esperado y unidad.
7. Catastro `ok` / `vacio` / `fallida`.
8. Finca válida con Catastro fallido → se guarda con `estado: fallida`.
9. Los tres endpoints: éxito, vacío y error, con el contrato exacto.
10. Porcentajes: `pct_finca` suma 100 %; `pct_parcela` no.

Comandos:

```bash
docker compose run --rm backend pytest
docker compose run --rm frontend npm run build
```

Ningún sprint se cierra sin suite en verde y sin pegar el resultado real.

---

## 11. Seguridad y datos

- Secretos por entorno; `.env` fuera de Git, `.env.example` con valores ficticios.
- Sin credenciales reales en código, tests o README.
- Validación de entrada con Pydantic y límites de tamaño de payload.
- CORS restringido a orígenes concretos.
- Errores sin trazas ni detalles internos al cliente.
- El repositorio será **público**: nada de datos personales, referencias reales
  masivas ni rutas locales del equipo.

---

## 12. Metodología y presupuesto

- **Máximo 6 h**, objetivo 5 h 15 min de trabajo + 45 min de colchón.
- Ningún sprint supera **75 minutos**.
- Al agotar el tiempo de un sprint: parar, reportar y renegociar alcance.
- Al llegar a 6 h: parar y documentar en el README qué faltó y cómo se haría.

Cada sprint se comunica con seis secciones, en orden:

1. **Objetivo** — qué queda funcionando.
2. **Archivos que se van a modificar** — lista cerrada.
3. **Criterios de aceptación** — comprobables, ligados a `RF-xx`.
4. **Implementación** — solo lo planificado.
5. **Tests y comprobaciones** — comandos y resultado real.
6. **Resumen** — hecho / no hecho / riesgos / siguiente paso.

Reglas:

- **No se avanza sin enseñar el resultado del sprint anterior** y recibir
  autorización.
- Lo colateral se anota en `docs/sprints/backlog.md` y no se implementa.
- No se refactoriza código ajeno al sprint.
- Un requisito ambiguo se pregunta **antes** de codificar.

---

## 13. Git

- El enunciado pide historial de commits; el usuario exige autorización expresa.
  **Se pide autorización al cerrar cada sprint** y se hace como máximo un commit
  por sprint.
- **Push solo con autorización explícita y separada.**
- Commits atómicos en español, formato `tipo(ámbito): resumen en imperativo`, con
  los `RF-xx` en el cuerpo.
- Tipos: `feat`, `fix`, `test`, `docs`, `chore`, `refactor`, `infra`.
- Sin commits con tests en rojo.
- Sin `--amend` ni `--force` sobre ramas publicadas.

---

## 14. Decisiones

Resueltas:

| # | Decisión | Resolución |
|---|---|---|
| D1 | PostGIS | No se usa |
| D2 | Autenticación | No se implementa |
| D3 | Alembic | No se introduce; `create_all` |
| D4 | Cobertura | Sin umbral |
| D5 | Prefijo de API | Sin prefijo |
| D6 | Python en el host | Todo vía Docker |
| D7 | Orden de coordenadas | Invertir en la frontera con el Catastro |
| D8 | Opcionales del enunciado | No se implementan |

Pendientes:

| # | Decisión | Estado |
|---|---|---|
| P1 | Método de superficie: UTM del huso vs. geodésica | Resuelto: UTM + comprobación geodésica |
| P2 | Precisión y redondeo de los números publicados | Resuelto: hectáreas y porcentajes con 4 decimales (Sprint 4) |
| P3 | Estrategia de simulación del Catastro en tests (stub local vs. transporte) | Resuelto: fixtures sintéticos + `httpx.MockTransport` (Sprint 3) |
| P4 | Normalizar `&amp;` → `&` en el enunciado copiado | Resuelto |
| P5 | Normalizar el `422` de validación a `{"detail": "<texto>"}` | Resuelto: manejadores de `ErrorGeoespacial` y `RequestValidationError` (Sprint 4) |

---

## 15. Entorno de desarrollo

Estado verificado del host (Windows):

- Node `v20.15.1`, npm `10.7.0`.
- Docker `29.8.0` + Compose `v5.5.1`.
- **Python no instalado** en el host; `psql` tampoco.

Consecuencias:

- Backend, Pytest y el script de la Parte A se ejecutan **siempre** en Docker.
- El frontend se ejecuta con npm en el host contra el backend en Docker, o en
  contenedor; se decide y documenta en el README.
- El contenedor necesita salida a Internet para consultar el Catastro real al
  generar `resultados.json`. Los tests no.

---

## 16. Definición de Hecho

- [ ] Cumple el objetivo del sprint y nada más.
- [ ] Tests obligatorios de la sección 10 en verde, con evidencia real.
- [ ] Lint sin errores; build del frontend correcto si se tocó.
- [ ] Sin secretos, sin datos reales inventados, sin geometrías reparadas.
- [ ] CRS explícito en todo cálculo.
- [ ] Documentación afectada actualizada.
- [ ] Resumen de seis secciones entregado.
- [ ] Autorización para commit o para el siguiente sprint.

---

## 17. Checklist del agente antes de responder

1. ¿Estoy dentro del sprint actual? Si no, parar.
2. ¿Estoy asumiendo un CRS, un dato o un requisito? Si sí, preguntar.
3. ¿Estoy reparando una geometría sin que se haya pedido? Si sí, parar.
4. ¿He ejecutado los tests y puedo mostrar el resultado real? Si no, no afirmar
   que funciona.
5. ¿Estoy añadiendo algo que el enunciado no pide? Si sí, quitar.
6. ¿He instalado algo o creado estructura no autorizada? Si sí, revertir.
7. ¿Estoy a punto de hacer commit/push? Necesito autorización expresa.
