"""Parte A del enunciado: cálculo de resultados y documento de apoyo.

Este módulo compone ``geo``, ``catastro`` y ``services``. No vuelve a implementar
ningún cálculo geoespacial: la superficie de la finca, el recorte de parcelas y
los porcentajes salen del mismo código que usa la API.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import httpx
from shapely import from_wkt

from app import catastro, geo, services

WKT_LOS_PINAREJOS = (
    "POLYGON ((577778.48 4455865.50, 578228.48 4455865.50, 578228.48 4456065.50, "
    "578008.48 4456065.50, 578008.48 4456265.50, 577778.48 4456265.50, "
    "577778.48 4455865.50))"
)
WKT_DUDOSA = (
    "POLYGON ((578000 4456000, 578300 4456300, 578300 4456000, " "578000 4456300, 578000 4456000))"
)
CRS_FINCA = "EPSG:23030"
EPSG_FINCA = 23030
REFCATS_OTRAS = ("27023A14100219", "38043A01700438")
DESCRIPCIONES = {
    "27023A14100219": "Lugo",
    "38043A01700438": "Tenerife",
}
DECIMALES_M2 = 2
DECIMALES_HA = 4
DECIMALES_PCT = 4


class ErrorParteA(RuntimeError):
    """No hay datos reales completos para publicar la Parte A."""


@dataclass(frozen=True)
class OtraParcela:
    refcat: str
    descripcion: str
    area_catastro_m2: float
    area_utm_m2: float
    area_geodesica_m2: float
    huso: int
    epsg_utm: int

    @property
    def diferencia_m2(self) -> float:
        return self.area_utm_m2 - self.area_catastro_m2

    @property
    def diferencia_pct(self) -> float:
        if self.area_catastro_m2 == 0:
            return 0.0
        return self.diferencia_m2 / self.area_catastro_m2 * 100

    @property
    def diferencia_utm_geodesica_m2(self) -> float:
        return self.area_utm_m2 - self.area_geodesica_m2


@dataclass(frozen=True)
class AnalisisParteA:
    finca: services.ResultadoAnalisis
    otras: tuple[OtraParcela, ...]
    motivo_dudosa: str
    motivo_sin_crs: str
    informe_ed50: geo.InformeTransformacion
    fecha: datetime


def calcular(cliente: httpx.Client | None = None) -> AnalisisParteA:
    """Ejecuta los cuatro casos de la Parte A con datos reales."""
    finca = services.analizar_finca(WKT_LOS_PINAREJOS, CRS_FINCA, cliente=cliente)
    _exigir_capa_ok(finca, "Los Pinarejos")

    otras = tuple(_medir_otra_parcela(refcat, cliente=cliente) for refcat in REFCATS_OTRAS)

    motivo_dudosa = _motivo_rechazo(WKT_DUDOSA, CRS_FINCA)
    if motivo_dudosa is None:
        raise ErrorParteA("La geometría dudosa se ha aceptado; revisa la validación.")

    motivo_sin_crs = _motivo_rechazo(WKT_DUDOSA, None)
    if motivo_sin_crs is None:
        raise ErrorParteA("La geometría sin CRS se ha aceptado; revisa la validación.")

    centroide = finca.analisis_geometrico.geometria_etrs89.centroid
    informe = geo.informe_transformacion(
        EPSG_FINCA, geo.EPSG_ETRS89_GEOGRAFICO, centroide.x, centroide.y
    )

    return AnalisisParteA(
        finca=finca,
        otras=otras,
        motivo_dudosa=motivo_dudosa,
        motivo_sin_crs=motivo_sin_crs,
        informe_ed50=informe,
        fecha=datetime.now(UTC),
    )


def _exigir_capa_ok(finca: services.ResultadoAnalisis, nombre: str) -> None:
    if finca.capa.estado == "ok":
        return
    motivo = finca.capa.motivo or "sin motivo"
    raise ErrorParteA(
        f"El Catastro no devolvió las parcelas de {nombre} "
        f"(estado {finca.capa.estado}): {motivo}"
    )


def _medir_otra_parcela(refcat: str, *, cliente: httpx.Client | None) -> OtraParcela:
    respuesta = catastro.consultar_por_refcat(refcat, cliente=cliente)
    if respuesta.estado != "ok":
        motivo = respuesta.motivo or "sin motivo"
        raise ErrorParteA(
            f"No se pudo consultar la parcela {refcat} " f"(estado {respuesta.estado}): {motivo}"
        )
    if len(respuesta.parcelas) != 1:
        raise ErrorParteA(
            f"El Catastro devolvió {len(respuesta.parcelas)} parcelas para {refcat}; "
            "se esperaba exactamente una."
        )

    parcela = respuesta.parcelas[0]
    # Misma regla que en el alta: UTM del huso de la geometría y contraste geodésico.
    medida = geo.analizar(parcela.geometria.wkt, f"EPSG:{geo.EPSG_ETRS89_GEOGRAFICO}")

    return OtraParcela(
        refcat=refcat,
        descripcion=DESCRIPCIONES.get(refcat, refcat),
        area_catastro_m2=parcela.area_value_m2,
        area_utm_m2=medida.superficie_m2_utm,
        area_geodesica_m2=medida.superficie_m2_geodesica,
        huso=medida.huso,
        epsg_utm=medida.epsg_utm,
    )


def _motivo_rechazo(wkt: str, crs: str | None) -> str | None:
    try:
        geo.analizar(wkt, crs)
    except geo.ErrorGeoespacial as error:
        return str(error)
    return None


def construir_json(analisis: AnalisisParteA) -> dict:
    """Devuelve exactamente la estructura de ``resultados.json`` del enunciado."""
    finca = analisis.finca
    return {
        "superficie_ha": round(finca.superficie_ha, DECIMALES_HA),
        "parcelas": [
            {
                "refcat": parcela.refcat,
                "ha_dentro": parcela.ha_dentro,
                "pct_finca": parcela.pct_finca,
                "pct_parcela": parcela.pct_parcela,
            }
            for parcela in finca.parcelas
        ],
        "otras_parcelas": {
            otra.refcat: {
                "superficie_calculada_m2": round(otra.area_utm_m2, DECIMALES_M2),
                "superficie_catastro_m2": round(otra.area_catastro_m2, DECIMALES_M2),
            }
            for otra in analisis.otras
        },
        "finca_dudosa": {
            "aceptada": False,
            "superficie_ha": None,
            "motivo": analisis.motivo_dudosa,
        },
    }


def construir_markdown(analisis: AnalisisParteA, datos: dict) -> str:
    finca = analisis.finca
    detalle = finca.analisis_geometrico
    suma_ha = sum(parcela.ha_dentro for parcela in finca.parcelas)
    suma_pct = sum(parcela.pct_finca for parcela in finca.parcelas)
    suma_area = sum(parcela.area_comun_m2 for parcela in finca.parcelas)
    residuo_m2 = suma_area - detalle.superficie_m2_utm
    validas = sum(1 for parcela in finca.parcelas if from_wkt(parcela.geometria_wgs84).is_valid)
    pct_parcela_ok = all(parcela.pct_parcela <= 100.0 for parcela in finca.parcelas)

    lineas = [
        "# Resultados de la Parte A",
        "",
        "> Documento generado por `backend/scripts/resultados.py` el "
        f"{analisis.fecha.strftime('%d/%m/%Y a las %H:%M UTC')}.",
        "> Todos los números proceden de una ejecución real contra el WFS del Catastro.",
        "> No se edita a mano: se regenera al ejecutar el comando.",
        "",
        "## 1. Cómo se han obtenido",
        "",
        "| Elemento | Decisión |",
        "|---|---|",
        f"| Finca «Los Pinarejos» | WKT del enunciado en `{CRS_FINCA}` (ED50 / UTM 30N) |",
        f"| Reproyección para el Catastro | `{CRS_FINCA}` → "
        f"`EPSG:{geo.EPSG_ETRS89_GEOGRAFICO}` con `pyproj` y `always_xy=True` |",
        "| Transformación ED50 → ETRS89 | "
        f"{analisis.informe_ed50.descripcion}; precisión declarada "
        f"{_numero(analisis.informe_ed50.precision_m, 1)} m; "
        f"{'usa rejillas' if analisis.informe_ed50.usa_rejilla else 'sin rejillas'} |",
        f"| Huso de la finca | {detalle.huso} → `EPSG:{detalle.epsg_utm}` |",
        "| Medida de superficies | Área en el UTM ETRS89 del huso, contrastada con el "
        "área geodésica (GRS80) |",
        "| Recorte | Consulta por el rectángulo de la finca; después, intersección "
        "exacta con el polígono en "
        f"`EPSG:{geo.EPSG_ETRS89_GEOGRAFICO}` y medida en `EPSG:{detalle.epsg_utm}` |",
        "",
        "El Catastro entrega las geometrías en `EPSG:4258` con orden latitud/longitud;"
        " la inversión a longitud/latitud se hace solo en la frontera con el servicio.",
        "",
        "## 2. Superficie de la finca",
        "",
        "| Concepto | Valor |",
        "|---|---:|",
        f"| Área en `EPSG:{detalle.epsg_utm}` | {_numero(detalle.superficie_m2_utm)} m² |",
        f"| Área geodésica (GRS80) | {_numero(detalle.superficie_m2_geodesica)} m² |",
        f"| Diferencia UTM − geodésica | {_numero(detalle.diferencia_m2)} m² "
        f"({_numero(detalle.diferencia_relativa * 100, 4)} %) |",
        f"| **Superficie publicada** | **{_numero(datos['superficie_ha'], DECIMALES_HA)} ha** |",
        "",
        "La superficie publicada es el área UTM redondeada a cuatro decimales de"
        " hectárea. La diferencia con el área geodésica cuantifica el distinto método"
        " de medida (proyección frente a elipsoide) y se muestra como contraste, no se"
        " corrige.",
        "",
        "## 3. Parcelas catastrales que ocupa la finca",
        "",
        f"Se consultaron por el rectángulo de la finca y se recortaron contra el polígono"
        f" exacto. Quedan **{len(finca.parcelas)} parcelas** con superficie común mayor que cero:",
        "",
        "| Referencia catastral | Hectáreas dentro | % de la finca | % de la parcela |",
        "|---|---:|---:|---:|",
    ]

    lineas.extend(
        f"| `{parcela.refcat}` | {_numero(parcela.ha_dentro, DECIMALES_HA)} | "
        f"{_numero(parcela.pct_finca, DECIMALES_PCT)} | "
        f"{_numero(parcela.pct_parcela, DECIMALES_PCT)} |"
        for parcela in finca.parcelas
    )

    lineas.extend(
        [
            "",
            "### Comprobación de las sumas",
            "",
            "| Comprobación | Valor |",
            "|---|---:|",
            f"| Suma de `ha_dentro` | {_numero(suma_ha, DECIMALES_HA)} ha |",
            f"| `superficie_ha` de la finca | {_numero(datos['superficie_ha'], DECIMALES_HA)} ha |",
            "| Diferencia de hectáreas | "
            f"{_numero(suma_ha - datos['superficie_ha'], DECIMALES_HA)} ha |",
            f"| Suma de `pct_finca` | {_numero(suma_pct, DECIMALES_PCT)} % |",
            f"| Desviación respecto a 100 % | {_numero(suma_pct - 100, DECIMALES_PCT)} puntos |",
            f"| Suma de áreas comunes | {_numero(suma_area)} m² |",
            f"| Área UTM de la finca | {_numero(detalle.superficie_m2_utm)} m² |",
            f"| Diferencia de área | {_numero(residuo_m2)} m² |",
            "",
            "La suma de porcentajes **no se fuerza** a 100 %. La desviación puede"
            " proceder de huecos o solapes en el parcelario o de medir la finca y los"
            " recortes por caminos de transformación distintos: la finca se mide"
            " ED50 → UTM y las partes comunes ED50 → ETRS89 → UTM. Se publica el valor"
            " real y se documenta el residuo, sin corregirlo.",
            "",
            "## 4. Otras parcelas por referencia catastral",
            "",
            "| Refcat | Zona | `areaValue` (m²) | Calculada UTM (m²) | Geodésica (m²) | "
            "Dif. calculada − `areaValue` | Dif. % |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
    )

    lineas.extend(
        f"| `{otra.refcat}` | {otra.descripcion} "
        f"(`EPSG:{otra.epsg_utm}`) | {_numero(otra.area_catastro_m2)} | "
        f"{_numero(otra.area_utm_m2)} | {_numero(otra.area_geodesica_m2)} | "
        f"{_numero(otra.diferencia_m2)} | {_numero(otra.diferencia_pct, 4)} % |"
        for otra in analisis.otras
    )

    lineas.extend(
        [
            "",
            *[
                f"- **{otra.descripcion}**: la diferencia con `areaValue` es de "
                f"{_numero(otra.diferencia_m2)} m² ({_numero(otra.diferencia_pct, 4)} %). "
                "Medir en UTM y medir sobre el elipsoide da una diferencia de "
                f"{_numero(otra.diferencia_utm_geodesica_m2)} m²; se muestran ambas "
                "medidas y no se corrige ninguna."
                for otra in analisis.otras
            ],
            "",
            "`cp:areaValue` es el valor declarado por el Catastro; el WFS no documenta"
            " cómo se obtiene. La superficie calculada sale del polígono GML del WFS,"
            " medido en el UTM ETRS89 del huso. No se ha determinado la causa de la"
            " diferencia y no se corrige ninguno de los dos valores. La medida UTM y la"
            " geodésica se muestran por separado para que la diferencia de método sea"
            " visible.",
            "",
            "## 5. Finca dudosa",
            "",
            "| Intento | Resultado | Motivo |",
            "|---|---|---|",
            f"| Con `{CRS_FINCA}` | Rechazada | {analisis.motivo_dudosa} |",
            "| Sin CRS | Rechazada | " + analisis.motivo_sin_crs + " |",
            "",
            "El WKT tiene el límite cruzado consigo mismo. Se rechaza tal cual: no se"
            " aplica `buffer(0)`, `make_valid` ni ninguna otra reparación, porque"
            " cambiaría la superficie sin avisar. Sin CRS tampoco se asume ninguno.",
            "",
            "## 6. Comprobaciones",
            "",
            f"- Geometrías recortadas válidas: **{validas} de {len(finca.parcelas)}**.",
            "- Porcentajes de parcela menores o iguales que 100: "
            f"**{'sí' if pct_parcela_ok else 'no'}**.",
            "- El JSON tiene exactamente las claves del enunciado y se puede leer con"
            " `json.loads`.",
            "- Los tests automatizados usan `httpx.MockTransport` y fixtures sintéticos:"
            " no dependen del Catastro real.",
            "- La ejecución real de este documento se hizo contra el WFS del Catastro;"
            " si el servicio falla, el comando termina con error y no escribe resultados"
            " parciales.",
            "",
            "## 7. Limitaciones",
            "",
            "- Los resultados son una fotografía del Catastro en la fecha de ejecución;"
            " el parcelario puede cambiar.",
            "- `areaValue` y la geometría no tienen por qué coincidir; se publican ambos"
            " valores sin corregirlos.",
            "- La suma de porcentajes puede no ser exactamente 100 % por huecos, solapes"
            " o diferencias de transformación.",
            "- No se pagina la consulta al Catastro: si la respuesta llega truncada, el"
            " comando falla en lugar de publicar datos incompletos.",
            "",
            "## 8. Reproducción",
            "",
            "```bash",
            "docker compose run --rm backend python scripts/resultados.py",
            "```",
            "",
            "El comando escribe `resultados.json` y `RESULTADOS.md` en la raíz del"
            " repositorio. Se puede cambiar el destino con `--salida` o con la variable"
            " `RESULTADOS_DIR`.",
            "",
        ]
    )

    return "\n".join(lineas)


def _numero(valor: float | None, decimales: int = DECIMALES_M2) -> str:
    """Formatea un número para el Markdown en convención española."""
    if valor is None:
        return "—"
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def escribir(analisis: AnalisisParteA, directorio: Path) -> tuple[Path, Path]:
    directorio.mkdir(parents=True, exist_ok=True)
    datos = construir_json(analisis)

    ruta_json = directorio / "resultados.json"
    ruta_md = directorio / "RESULTADOS.md"
    ruta_json.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ruta_md.write_text(construir_markdown(analisis, datos), encoding="utf-8")
    return ruta_json, ruta_md


def directorio_por_defecto() -> Path:
    configurado = os.getenv("RESULTADOS_DIR")
    if configurado:
        return Path(configurado)
    if Path("/repo").is_dir():
        return Path("/repo")
    return Path(__file__).resolve().parents[3]


def ejecutar(directorio: Path, cliente: httpx.Client | None = None) -> int:
    try:
        analisis = calcular(cliente=cliente)
    except ErrorParteA as error:
        print(f"Error de la Parte A: {error}", file=sys.stderr)
        print("No se ha escrito ningún resultado.", file=sys.stderr)
        return 1

    ruta_json, ruta_md = escribir(analisis, directorio)
    print(f"Escritos {ruta_json} y {ruta_md}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Genera resultados.json y RESULTADOS.md de la Parte A."
    )
    parser.add_argument(
        "--salida",
        type=Path,
        default=None,
        help="Directorio de salida. Por defecto, la raíz del repositorio.",
    )
    args = parser.parse_args(argv)
    return ejecutar(args.salida or directorio_por_defecto())
