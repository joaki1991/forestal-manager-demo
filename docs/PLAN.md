# Planificación de la prueba técnica

> **Versión 0.2** — alineada con `docs/PRUEBA_TECNICA.md`.
> Cambio principal respecto a la v0.1: la Parte A (cálculo + `resultados.json`) y el
> mapa Leaflet son **obligatorios**, no recortables, y se añade `AI_LOG.md`.

## Presupuesto

| Concepto | Tiempo |
|---|---|
| Trabajo planificado | 5 h 15 min |
| Colchón | 45 min |
| **Total** | **6 h** (límite del enunciado) |

Regla: ningún sprint supera 75 minutos. Al llegar a 6 h se para y se documenta en
el README qué ha faltado, como pide el enunciado.

## Trazabilidad de requisitos

| ID | Requisito | Sprint |
|---|---|---|
| RF-01 | Comando que genera `resultados.json` con el formato exacto | S5 |
| RF-02 | Superficie de la finca en hectáreas | S2, S5 |
| RF-03 | Parcelas que ocupa: refcat, ha dentro, % finca, % parcela | S3, S4, S5 |
| RF-04 | Dos parcelas por refcat: superficie calculada vs. `areaValue` | S3, S5 |
| RF-05 | Finca dudosa: rechazo con motivo | S2, S5 |
| RF-06 | API con los tres endpoints y contrato exacto | S1, S4 |
| RF-07 | CRS obligatorio, geometría válida, sin reparación | S2, S4 |
| RF-08 | ED50→ETRS89, huso UTM, área métrica, orden lat/lon | S2, S3 |
| RF-09 | Catastro `ok`/`vacio`/`fallida` + guardar finca si falla + `CATASTRO_WFS_URL` | S3, S4 |
| RF-10 | Tests sin depender del Catastro real | S3, S4 |
| RF-11 | Frontend: alta, lista, mapa con finca y parcelas recortadas, errores claros | S6 |
| RF-12 | `README.md`, `RESULTADOS.md`, `resultados.json`, `AI_LOG.md` | S5, S7 |

## Sprints

| Sprint | Objetivo | Tiempo | Entregable verificable |
|---|---|---|---|
| **S1** | Esqueleto ejecutable con PostgreSQL real | 45 min | `docker compose up` levanta db + API; `GET /fincas` y `GET /fincas/{id}` responden con el contrato; test de integración en verde |
| **S2** | Núcleo geoespacial | 60 min | `geo.py`: CRS obligatorio, validez, orden lat/lon, ED50→ETRS89, huso UTM 28–31, superficie. Unit tests en verde |
| **S3** | Cliente del Catastro | 50 min | `catastro.py`: WFS por bbox y por refcat, parseo GML, tres estados. Tests con XML sintético, sin red |
| **S4** | `POST /fincas` y análisis | 50 min | Alta completa: validación, transformación, recorte, porcentajes, persistencia, `capas`. Tests en verde |
| **S5** | Parte A | 20 min | `scripts/resultados.py` genera `resultados.json` real y `RESULTADOS.md` con la comprobación de la suma |
| **S6** | Frontend | 60 min | React + TS + Leaflet: formulario, lista, detalle y mapa con finca y parcelas recortadas |
| **S7** | Documentación y verificación | 30 min | `README.md`, `AI_LOG.md`, suite completa en verde, e2e manual |
| | **Total** | **5 h 15 min** | |

## Dependencias

```
S1 ──► S2 ──► S3 ──► S4 ──► S5 ──┐
                     │            ├──► S7
                     └──► S6 ─────┘
```

- S2 antes de S4: el alta depende de las reglas geoespaciales.
- S3 antes de S4: el alta siempre produce una capa `catastro`, incluso `fallida`.
- S6 no empieza hasta que la API devuelve datos reales. Prohibido maquetar contra
  datos inventados.
- S5 reutiliza el código de S2–S4; no duplica cálculo.

## Qué se recorta si el tiempo aprieta

Por orden, de menos a más crítico:

1. Estilos y pulido visual del frontend.
2. Campos adicionales de la finca (el enunciado los permite, no los exige).
3. Capturas y detalle explicativo del README.
4. Red Natura 2000 / segundo plano / CI: **ya excluidos** desde el inicio.

**Nunca se recorta**: Parte A y su `resultados.json`, los tres endpoints, el mapa,
los tests obligatorios ni el README.

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| El contenedor no tiene salida a Internet hacia `ovc.catastro.meh.es` | Alto: no se pueden generar resultados reales | Verificarlo al inicio de S3; si falla, documentarlo y pedir al usuario ejecutar el comando en su equipo |
| Transformación ED50→ETRS89 sin rejillas en la imagen | Alto: precisión no verificable | Comprobar `TransformerGroup` al inicio de S2 y documentar la transformación usada |
| `resultados.json` depende de un servicio externo | Medio | El comando es reproducible; los tests usan fixtures |
| Frontend en 60 min | Medio | Alcance mínimo: formulario + lista + detalle + mapa, sin librería de UI |
| Desviación acumulada | Alto | Registro de tiempo por sprint; si dos seguidos se desvían >25 %, re-baselinar |

## Registro de tiempo

Cada sprint anota estimado vs. real en `docs/sprints/sprint-NN.md`.
