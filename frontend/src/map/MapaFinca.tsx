import { wktToGeoJSON } from "@terraformer/wkt";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect, useRef, useState } from "react";

import type { EstadoCatastro, ParcelaRecortada } from "../api/tipos";
import { Icono } from "../components/Icono";

// CARTO exige clave de API para sus teselas, así que se usa el mapa estándar
// de OpenStreetMap, que no la necesita y permite este uso de demostración.
const URL_TESELAS = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const ATRIBUCION =
  '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

const COLORES_PARCELAS = [
  "#3f7d5a",
  "#6b8e4e",
  "#2f7f7a",
  "#8a9a3b",
  "#a9772f",
  "#4d7c8a",
  "#7d6b4f",
  "#5b8c5a",
];

interface Props {
  geometriaFinca: string | null;
  parcelas: ParcelaRecortada[];
  refcatSeleccionada: string | null;
  onSeleccionar: (refcat: string | null) => void;
  estadoCatastro: EstadoCatastro | null;
}

function aGeoJson(wkt: string | null): GeoJSON.Geometry | null {
  if (!wkt) {
    return null;
  }
  try {
    return wktToGeoJSON(wkt);
  } catch {
    return null;
  }
}

function estiloParcela(color: string, activa: boolean): L.PathOptions {
  return {
    color: activa ? "#7a4a12" : color,
    weight: activa ? 3 : 1.4,
    opacity: 1,
    fillColor: color,
    fillOpacity: activa ? 0.6 : 0.36,
  };
}

export function MapaFinca(props: Props) {
  if (!props.geometriaFinca && props.parcelas.length === 0) {
    return (
      <div className="mapa-vacio" role="status">
        <span className="mapa-vacio__icono">
          <Icono nombre="mapa" tamano={34} />
        </span>
        <h3>Sin geometrías para mostrar</h3>
        <p>Esta finca no tiene límite ni parcelas recortadas disponibles en el mapa.</p>
      </div>
    );
  }

  return <MapaLienzo {...props} />;
}

function MapaLienzo({
  geometriaFinca,
  parcelas,
  refcatSeleccionada,
  onSeleccionar,
  estadoCatastro,
}: Props) {
  const contenedor = useRef<HTMLDivElement | null>(null);
  const mapa = useRef<L.Map | null>(null);
  const capaFinca = useRef<L.GeoJSON | null>(null);
  const capasParcelas = useRef(new Map<string, { capa: L.GeoJSON; color: string }>());
  const seleccionar = useRef(onSeleccionar);
  const refcatActual = useRef(refcatSeleccionada);
  const [errorGeometria, setErrorGeometria] = useState<string | null>(null);

  useEffect(() => {
    seleccionar.current = onSeleccionar;
  }, [onSeleccionar]);

  useEffect(() => {
    refcatActual.current = refcatSeleccionada;
  }, [refcatSeleccionada]);

  useEffect(() => {
    const nodo = contenedor.current;
    if (!nodo) {
      return;
    }

    const instancia = L.map(nodo, {
      zoomControl: true,
      attributionControl: true,
      scrollWheelZoom: true,
    });
    L.tileLayer(URL_TESELAS, {
      attribution: ATRIBUCION,
      maxZoom: 19,
    }).addTo(instancia);
    instancia.setView([40.4168, -3.7038], 5);
    mapa.current = instancia;

    const observador = new ResizeObserver(() => instancia.invalidateSize());
    observador.observe(nodo);

    return () => {
      observador.disconnect();
      instancia.remove();
      mapa.current = null;
      capaFinca.current = null;
      capasParcelas.current.clear();
    };
  }, []);

  useEffect(() => {
    const instancia = mapa.current;
    if (!instancia) {
      return;
    }

    capaFinca.current?.remove();
    capaFinca.current = null;
    capasParcelas.current.forEach(({ capa }) => capa.remove());
    capasParcelas.current.clear();
    setErrorGeometria(null);

    const paraAjustar: L.Layer[] = [];
    let fallo = false;

    const geoFinca = aGeoJson(geometriaFinca);
    if (geometriaFinca && !geoFinca) {
      fallo = true;
    }
    if (geoFinca) {
      const capa = L.geoJSON(geoFinca, {
        style: {
          color: "#123b2b",
          weight: 2.5,
          opacity: 0.95,
          fillColor: "#3f8a66",
          fillOpacity: 0.08,
          dashArray: "7 6",
        },
        interactive: false,
      }).addTo(instancia);
      capaFinca.current = capa;
      paraAjustar.push(capa);
    }

    parcelas.forEach((parcela, indice) => {
      const geo = aGeoJson(parcela.geometria_wgs84);
      if (!geo) {
        fallo = true;
        return;
      }
      const color = COLORES_PARCELAS[indice % COLORES_PARCELAS.length];
      const capa = L.geoJSON(geo, { style: estiloParcela(color, false) }).addTo(instancia);
      capa.on("click", () => {
        seleccionar.current(
          parcela.refcat === refcatActual.current ? null : parcela.refcat,
        );
      });
      capa.bindTooltip(parcela.refcat, {
        sticky: true,
        direction: "top",
        className: "tooltip-parcela",
      });
      capasParcelas.current.set(parcela.refcat, { capa, color });
      paraAjustar.push(capa);
    });

    if (fallo) {
      setErrorGeometria("No se pudo interpretar alguna geometría del mapa.");
    }

    if (paraAjustar.length > 0) {
      const limites = L.featureGroup(paraAjustar).getBounds();
      if (limites.isValid()) {
        instancia.fitBounds(limites, { padding: [30, 30], maxZoom: 17 });
      }
    }
    // La selección se aplica en el efecto siguiente sin reencuadrar el mapa.
  }, [geometriaFinca, parcelas]);

  useEffect(() => {
    capasParcelas.current.forEach(({ capa, color }, refcat) => {
      capa.setStyle(estiloParcela(color, refcat === refcatSeleccionada));
      if (refcat === refcatSeleccionada) {
        capa.bringToFront();
      }
    });
  }, [refcatSeleccionada]);

  return (
    <div className="mapa-marco">
      <div
        ref={contenedor}
        className="mapa"
        role="application"
        aria-label="Mapa de la finca con sus parcelas catastrales recortadas"
      />

      <div className="mapa-leyenda" aria-hidden="true">
        <span className="leyenda__titulo">Leyenda</span>
        <span className="leyenda__fila">
          <i className="muestra muestra--finca" /> Límite de la finca
        </span>
        <span className="leyenda__fila">
          <i className="muestra muestra--parcela" /> Parcela catastral
        </span>
        <span className="leyenda__fila">
          <i className="muestra muestra--seleccionada" /> Parcela seleccionada
        </span>
      </div>

      {estadoCatastro === "fallida" && (
        <div className="mapa-aviso" role="status">
          <Icono nombre="alerta" tamano={16} />
          Catastro no disponible: solo se muestra el límite de la finca.
        </div>
      )}

      {errorGeometria && (
        <div className="mapa-aviso mapa-aviso--error" role="alert">
          <Icono nombre="alerta" tamano={16} />
          {errorGeometria}
        </div>
      )}
    </div>
  );
}
