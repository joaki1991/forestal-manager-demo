import { useEffect, useState } from "react";

import type { FincaDetalle } from "../api/tipos";
import { formatearHectareas, formatearPorcentaje } from "../util/formato";
import { EstadoCatastro } from "./EstadoCatastro";
import { EstadoVacio } from "./EstadoVacio";
import { Icono } from "./Icono";
import { TablaParcelas } from "./TablaParcelas";
import { MapaFinca } from "../map/MapaFinca";

interface Props {
  finca: FincaDetalle | null;
  cargando: boolean;
  error: string | null;
  hayFincas: boolean;
  onReintentar: () => void;
  onNueva: () => void;
}

export function DetalleFinca({ finca, cargando, error, hayFincas, onReintentar, onNueva }: Props) {
  const [refcatSeleccionada, setRefcatSeleccionada] = useState<string | null>(null);

  useEffect(() => {
    setRefcatSeleccionada(null);
  }, [finca?.id]);

  if (cargando && !finca) {
    return <EsqueletoDetalle />;
  }

  if (error && !finca) {
    return (
      <section className="panel panel--detalle" aria-labelledby="titulo-detalle">
        <div className="panel__error" role="alert">
          <span className="panel__error-icono">
            <Icono nombre="alerta" tamano={22} />
          </span>
          <div>
            <h3>No se pudo cargar el detalle</h3>
            <p>{error}</p>
          </div>
          <button type="button" className="boton boton--secundario boton--compacto" onClick={onReintentar}>
            <Icono nombre="refrescar" tamano={16} />
            Reintentar
          </button>
        </div>
      </section>
    );
  }

  if (!finca) {
    return (
      <section className="panel panel--detalle panel--vacio" aria-labelledby="titulo-detalle">
        <h2 id="titulo-detalle" className="solo-lectores">
          Detalle de la finca
        </h2>
        <EstadoVacio
          icono={hayFincas ? "pin" : "arbol"}
          titulo={hayFincas ? "Selecciona una finca" : "Empieza con tu primera finca"}
          texto={
            hayFincas
              ? "Elige una finca del listado para ver su superficie, sus parcelas y el mapa."
              : "Da de alta una finca para cruzar su límite con el parcelario del Catastro y verlo sobre el mapa."
          }
          accion={hayFincas ? undefined : { etiqueta: "Dar de alta una finca", onClick: onNueva }}
        />
      </section>
    );
  }

  const capaCatastro = finca.capas.find((capa) => capa.capa === "catastro");
  const estado = finca.estado_catastro ?? capaCatastro?.estado ?? null;
  const seleccionada = finca.parcelas.find((parcela) => parcela.refcat === refcatSeleccionada) ?? null;

  return (
    <article className="panel panel--detalle" id="detalle-finca" aria-labelledby="titulo-detalle">
      <header className="detalle__cabecera">
        <div>
          <p className="etiqueta">Finca seleccionada</p>
          <h2 id="titulo-detalle">{finca.nombre}</h2>
        </div>
        <EstadoCatastro estado={estado} motivo={capaCatastro?.motivo} />
      </header>

      <div className="metricas">
        <div className="metrica">
          <span className="metrica__etiqueta">Superficie total</span>
          <strong className="metrica__valor">{formatearHectareas(finca.superficie_ha, 4)}</strong>
        </div>
        <div className="metrica">
          <span className="metrica__etiqueta">Parcelas encontradas</span>
          <strong className="metrica__valor">{finca.parcelas.length}</strong>
        </div>
        <div className="metrica">
          <span className="metrica__etiqueta">Consulta catastral</span>
          <strong className="metrica__valor metrica__valor--estado">
            <EstadoCatastro estado={estado} motivo={capaCatastro?.motivo} compacto />
          </strong>
        </div>
      </div>

      <MapaFinca
        geometriaFinca={finca.geometria_wgs84}
        parcelas={finca.parcelas_recortadas}
        refcatSeleccionada={refcatSeleccionada}
        onSeleccionar={setRefcatSeleccionada}
        estadoCatastro={estado}
      />

      <div className={`seleccion-parcela${seleccionada ? " seleccion-parcela--activa" : ""}`}>
        {seleccionada ? (
          <>
            <span className="seleccion-parcela__icono">
              <Icono nombre="pin" tamano={18} />
            </span>
            <div className="seleccion-parcela__datos">
              <span className="seleccion-parcela__etiqueta">Parcela seleccionada</span>
              <strong className="mono">{seleccionada.refcat}</strong>
            </div>
            <div className="seleccion-parcela__metricas">
              <span>{formatearHectareas(seleccionada.ha_dentro, 4)} dentro</span>
              <span>{formatearPorcentaje(seleccionada.pct_finca)} de la finca</span>
              <span>{formatearPorcentaje(seleccionada.pct_parcela)} de la parcela</span>
            </div>
            <button
              type="button"
              className="boton-icono"
              onClick={() => setRefcatSeleccionada(null)}
              aria-label="Quitar la selección de la parcela"
            >
              <Icono nombre="cerrar" tamano={16} />
            </button>
          </>
        ) : (
          <>
            <span className="seleccion-parcela__icono">
              <Icono nombre="info" tamano={18} />
            </span>
            <p>
              Haz clic en una parcela del mapa o en una referencia de la tabla para ver su
              superficie y sus porcentajes.
            </p>
          </>
        )}
      </div>

      {estado === "fallida" && (
        <div className="mensaje mensaje--error" role="status">
          <Icono nombre="alerta" tamano={20} />
          <div>
            <strong>No se pudo consultar el Catastro</strong>
            <p>
              {capaCatastro?.motivo ??
                "El servicio no respondió. La finca se guardó igualmente y puedes intentarlo más tarde."}
            </p>
          </div>
        </div>
      )}

      {estado === "vacio" && (
        <div className="mensaje mensaje--aviso" role="status">
          <Icono nombre="info" tamano={20} />
          <div>
            <strong>Sin parcelas en este ámbito</strong>
            <p>
              El Catastro respondió correctamente, pero no devolvió parcelas dentro de esta finca.
            </p>
          </div>
        </div>
      )}

      <section className="parcelas" aria-labelledby="titulo-parcelas">
        <div className="parcelas__cabecera">
          <div>
            <p className="etiqueta">Resultado del cruce</p>
            <h3 id="titulo-parcelas">Parcelas dentro de la finca</h3>
          </div>
          {finca.parcelas.length > 0 && (
            <span className="contador contador--grande">{finca.parcelas.length}</span>
          )}
        </div>

        {finca.parcelas.length === 0 ? (
          <p className="parcelas__vacio">
            No hay parcelas con superficie dentro de esta finca. Revisa el estado de la consulta
            catastral.
          </p>
        ) : (
          <TablaParcelas
            parcelas={finca.parcelas}
            refcatSeleccionada={refcatSeleccionada}
            onSeleccionar={setRefcatSeleccionada}
          />
        )}

        {finca.parcelas.length > 0 && (
          <p className="parcelas__nota">
            Los porcentajes se calculan con la geometría recortada. La suma de los porcentajes de
            la finca puede no ser exactamente 100 % si el parcelario tiene huecos o solapes.
          </p>
        )}
      </section>
    </article>
  );
}

function EsqueletoDetalle() {
  return (
    <section className="panel panel--detalle" aria-label="Cargando detalle de la finca">
      <div className="detalle__cabecera">
        <div>
          <span className="esqueleto esqueleto--linea esqueleto--corta" />
          <span className="esqueleto esqueleto--titulo esqueleto--titulo-grande" />
        </div>
      </div>
      <div className="metricas">
        {[0, 1, 2].map((indice) => (
          <div className="metrica" key={indice}>
            <span className="esqueleto esqueleto--linea esqueleto--corta" />
            <span className="esqueleto esqueleto--valor" />
          </div>
        ))}
      </div>
      <div className="esqueleto esqueleto--mapa" />
      <div className="esqueleto esqueleto--tabla" />
    </section>
  );
}
