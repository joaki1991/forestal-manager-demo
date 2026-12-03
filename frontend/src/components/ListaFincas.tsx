import type { FincaResumen } from "../api/tipos";
import { formatearEntero, formatearHectareas } from "../util/formato";
import { EstadoCatastro } from "./EstadoCatastro";
import { EstadoVacio } from "./EstadoVacio";
import { Icono } from "./Icono";

interface Props {
  fincas: FincaResumen[];
  cargando: boolean;
  error: string | null;
  seleccionadaId: number | null;
  totalHectareas: number;
  onSeleccionar: (id: number) => void;
  onNueva: () => void;
  onReintentar: () => void;
}

export function ListaFincas({
  fincas,
  cargando,
  error,
  seleccionadaId,
  totalHectareas,
  onSeleccionar,
  onNueva,
  onReintentar,
}: Props) {
  return (
    <section className="panel panel--fincas" aria-labelledby="titulo-fincas" aria-busy={cargando}>
      <header className="panel__cabecera">
        <div>
          <p className="etiqueta">Explotaciones</p>
          <h2 id="titulo-fincas">
            Fincas
            {!cargando && fincas.length > 0 && <span className="contador">{fincas.length}</span>}
          </h2>
        </div>
        <button type="button" className="boton boton--primario boton--compacto" onClick={onNueva}>
          <Icono nombre="mas" tamano={17} />
          Nueva
        </button>
      </header>

      {!cargando && fincas.length > 0 && (
        <div className="panel__resumen">
          <span>
            <strong>{formatearEntero(fincas.length)}</strong> fincas registradas
          </span>
          <span className="panel__resumen-separador" aria-hidden="true" />
          <span>
            <strong>{formatearHectareas(totalHectareas)}</strong> en total
          </span>
        </div>
      )}

      {!cargando && error && fincas.length > 0 && (
        <div className="panel__aviso-error" role="alert">
          <Icono nombre="alerta" tamano={15} />
          <span>No se pudo actualizar el listado: {error}</span>
          <button type="button" className="boton boton--secundario boton--compacto" onClick={onReintentar}>
            Reintentar
          </button>
        </div>
      )}

      {cargando && fincas.length === 0 && (
        <div className="lista-fincas" aria-label="Cargando fincas">
          {[0, 1, 2].map((indice) => (
            <div className="finca-item finca-item--esqueleto" key={indice}>
              <span className="esqueleto esqueleto--icono" />
              <span className="finca-item__texto">
                <span className="esqueleto esqueleto--titulo" />
                <span className="esqueleto esqueleto--linea" />
              </span>
            </div>
          ))}
        </div>
      )}

      {!cargando && error && fincas.length === 0 && (
        <div className="panel__error" role="alert">
          <span className="panel__error-icono">
            <Icono nombre="alerta" tamano={22} />
          </span>
          <div>
            <h3>No se pudo cargar el listado</h3>
            <p>{error}</p>
          </div>
          <button type="button" className="boton boton--secundario boton--compacto" onClick={onReintentar}>
            <Icono nombre="refrescar" tamano={16} />
            Reintentar
          </button>
        </div>
      )}

      {!cargando && !error && fincas.length === 0 && (
        <EstadoVacio
          titulo="Todavía no hay fincas"
          texto="Da de alta la primera para analizar su superficie y cruzar el límite con el parcelario del Catastro."
          accion={{ etiqueta: "Dar de alta una finca", onClick: onNueva }}
        />
      )}

      {fincas.length > 0 && (
        <ul className="lista-fincas">
          {fincas.map((finca) => {
            const activa = finca.id === seleccionadaId;
            return (
              <li key={finca.id}>
                <button
                  type="button"
                  className={`finca-item${activa ? " finca-item--activa" : ""}`}
                  onClick={() => onSeleccionar(finca.id)}
                  aria-current={activa ? "true" : undefined}
                >
                  <span className="finca-item__icono">
                    <Icono nombre="arbol" tamano={20} />
                  </span>
                  <span className="finca-item__texto">
                    <span className="finca-item__nombre">{finca.nombre}</span>
                    <span className="finca-item__meta">
                      {formatearHectareas(finca.superficie_ha)}
                    </span>
                  </span>
                  <span className="finca-item__derecha">
                    <EstadoCatastro estado={finca.estado_catastro} compacto />
                    <Icono nombre="flecha" tamano={17} className="finca-item__flecha" />
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
