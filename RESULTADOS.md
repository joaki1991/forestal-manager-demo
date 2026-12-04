# Resultados de la Parte A

> Documento generado por `backend/scripts/resultados.py` el 04/12/2026 a las 21:08 UTC.
> Todos los números proceden de una ejecución real contra el WFS del Catastro.
> No se edita a mano: se regenera al ejecutar el comando.

## 1. Cómo se han obtenido

| Elemento | Decisión |
|---|---|
| Finca «Los Pinarejos» | WKT del enunciado en `EPSG:23030` (ED50 / UTM 30N) |
| Reproyección para el Catastro | `EPSG:23030` → `EPSG:4258` con `pyproj` y `always_xy=True` |
| Transformación ED50 → ETRS89 | Inverse of UTM zone 30N + ED50 to ETRS89 (7) + axis order change (2D); precisión declarada 1,5 m; sin rejillas |
| Huso de la finca | 30 → `EPSG:25830` |
| Medida de superficies | Área en el UTM ETRS89 del huso, contrastada con el área geodésica (GRS80) |
| Recorte | Consulta por el rectángulo de la finca; después, intersección exacta con el polígono en `EPSG:4258` y medida en `EPSG:25830` |

El Catastro entrega las geometrías en `EPSG:4258` con orden latitud/longitud; la inversión a longitud/latitud se hace solo en la frontera con el servicio.

## 2. Superficie de la finca

| Concepto | Valor |
|---|---:|
| Área en `EPSG:25830` | 135.999,51 m² |
| Área geodésica (GRS80) | 136.088,05 m² |
| Diferencia UTM − geodésica | -88,54 m² (0,0651 %) |
| **Superficie publicada** | **13,6000 ha** |

La superficie publicada es el área UTM redondeada a cuatro decimales de hectárea. La diferencia con el área geodésica cuantifica el distinto método de medida (proyección frente a elipsoide) y se muestra como contraste, no se corrige.

## 3. Parcelas catastrales que ocupa la finca

Se consultaron por el rectángulo de la finca y se recortaron contra el polígono exacto. Quedan **14 parcelas** con superficie común mayor que cero:

| Referencia catastral | Hectáreas dentro | % de la finca | % de la parcela |
|---|---:|---:|---:|
| `16255A50900025` | 0,3671 | 2,6991 | 13,5148 |
| `16255A50900026` | 1,0908 | 8,0207 | 52,0611 |
| `16255A50900027` | 1,9430 | 14,2866 | 39,6586 |
| `16255A50900041` | 2,7674 | 20,3485 | 56,3074 |
| `16255A50900042` | 0,6885 | 5,0628 | 100,0000 |
| `16255A50900043` | 1,3144 | 9,6651 | 100,0000 |
| `16255A50900048` | 1,4594 | 10,7312 | 99,6679 |
| `16255A50900049` | 1,3257 | 9,7475 | 92,1040 |
| `16255A50900050` | 0,5918 | 4,3513 | 36,1724 |
| `16255A50900051` | 0,0208 | 0,1533 | 1,0227 |
| `16255A50909011` | 1,6939 | 12,4554 | 17,3576 |
| `16255A50909015` | 0,3021 | 2,2212 | 11,3265 |
| `16255A51000079` | 0,0187 | 0,1376 | 1,8081 |
| `16255A51000080` | 0,0164 | 0,1203 | 0,7908 |

### Comprobación de las sumas

| Comprobación | Valor |
|---|---:|
| Suma de `ha_dentro` | 13,6000 ha |
| `superficie_ha` de la finca | 13,6000 ha |
| Diferencia de hectáreas | 0,0000 ha |
| Suma de `pct_finca` | 100,0006 % |
| Desviación respecto a 100 % | 0,0006 puntos |
| Suma de áreas comunes | 136.000,26 m² |
| Área UTM de la finca | 135.999,51 m² |
| Diferencia de área | 0,75 m² |

La suma de porcentajes **no se fuerza** a 100 %. La desviación puede proceder de huecos o solapes en el parcelario o de medir la finca y los recortes por caminos de transformación distintos: la finca se mide ED50 → UTM y las partes comunes ED50 → ETRS89 → UTM. Se publica el valor real y se documenta el residuo, sin corregirlo.

## 4. Otras parcelas por referencia catastral

| Refcat | Zona | `areaValue` (m²) | Calculada UTM (m²) | Geodésica (m²) | Dif. calculada − `areaValue` | Dif. % |
|---|---|---:|---:|---:|---:|---:|
| `27023A14100219` | Lugo (`EPSG:25829`) | 18.409,00 | 18.412,72 | 18.421,70 | 3,72 | 0,0202 % |
| `38043A01700438` | Tenerife (`EPSG:25828`) | 1.944.084,00 | 1.944.105,31 | 1.944.766,11 | 21,31 | 0,0011 % |

- **Lugo**: la diferencia con `areaValue` es de 3,72 m² (0,0202 %). Medir en UTM y medir sobre el elipsoide da una diferencia de -8,99 m²; se muestran ambas medidas y no se corrige ninguna.
- **Tenerife**: la diferencia con `areaValue` es de 21,31 m² (0,0011 %). Medir en UTM y medir sobre el elipsoide da una diferencia de -660,79 m²; se muestran ambas medidas y no se corrige ninguna.

`cp:areaValue` es el valor declarado por el Catastro; el WFS no documenta cómo se obtiene. La superficie calculada sale del polígono GML del WFS, medido en el UTM ETRS89 del huso. No se ha determinado la causa de la diferencia y no se corrige ninguno de los dos valores. La medida UTM y la geodésica se muestran por separado para que la diferencia de método sea visible.

## 5. Finca dudosa

| Intento | Resultado | Motivo |
|---|---|---|
| Con `EPSG:23030` | Rechazada | La geometría no es válida: el límite se cruza consigo mismo (Self-intersection[578150 4456150]). No se repara automáticamente porque cambiaría la superficie. |
| Sin CRS | Rechazada | Falta el sistema de coordenadas. Indica el código EPSG de la geometría, por ejemplo «EPSG:23030». |

El WKT tiene el límite cruzado consigo mismo. Se rechaza tal cual: no se aplica `buffer(0)`, `make_valid` ni ninguna otra reparación, porque cambiaría la superficie sin avisar. Sin CRS tampoco se asume ninguno.

## 6. Comprobaciones

- Geometrías recortadas válidas: **14 de 14**.
- Porcentajes de parcela menores o iguales que 100: **sí**.
- El JSON tiene exactamente las claves del enunciado y se puede leer con `json.loads`.
- Los tests automatizados usan `httpx.MockTransport` y fixtures sintéticos: no dependen del Catastro real.
- La ejecución real de este documento se hizo contra el WFS del Catastro; si el servicio falla, el comando termina con error y no escribe resultados parciales.

## 7. Limitaciones

- Los resultados son una fotografía del Catastro en la fecha de ejecución; el parcelario puede cambiar.
- `areaValue` y la geometría no tienen por qué coincidir; se publican ambos valores sin corregirlos.
- La suma de porcentajes puede no ser exactamente 100 % por huecos, solapes o diferencias de transformación.
- No se pagina la consulta al Catastro: si la respuesta llega truncada, el comando falla en lugar de publicar datos incompletos.

## 8. Reproducción

```bash
docker compose run --rm backend python scripts/resultados.py
```

El comando escribe `resultados.json` y `RESULTADOS.md` en la raíz del repositorio. Se puede cambiar el destino con `--salida` o con la variable `RESULTADOS_DIR`.
