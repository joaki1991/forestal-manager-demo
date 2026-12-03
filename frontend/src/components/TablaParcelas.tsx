import type { Parcela } from "../api/tipos";
import { formatearHectareas, formatearPorcentaje } from "../util/formato";
import { Icono } from "./Icono";

interface Props {
  parcelas: Parcela[];
  refcatSeleccionada: string | null;
  onSeleccionar: (refcat: string | null) => void;
}

export function TablaParcelas({ parcelas, refcatSeleccionada, onSeleccionar }: Props) {
  return (
    <div className="tabla-envoltorio">
      <table className="tabla-parcelas">
        <caption className="solo-lectores">
          Parcelas catastrales que ocupa la finca, con la superficie dentro y los porcentajes.
        </caption>
        <thead>
          <tr>
            <th scope="col">Referencia catastral</th>
            <th scope="col" className="numerico">
              Dentro
            </th>
            <th scope="col" className="numerico">
              % de la finca
            </th>
            <th scope="col" className="numerico">
              % de la parcela
            </th>
          </tr>
        </thead>
        <tbody>
          {parcelas.map((parcela) => {
            const activa = parcela.refcat === refcatSeleccionada;
            return (
              <tr key={parcela.refcat} className={activa ? "fila--activa" : undefined}>
                <td>
                  <button
                    type="button"
                    className={`refcat${activa ? " refcat--activa" : ""}`}
                    onClick={() => onSeleccionar(activa ? null : parcela.refcat)}
                    aria-pressed={activa}
                    title={activa ? "Quitar la selección del mapa" : "Destacar en el mapa"}
                  >
                    <Icono nombre="pin" tamano={15} />
                    {parcela.refcat}
                  </button>
                </td>
                <td className="numerico">{formatearHectareas(parcela.ha_dentro, 4)}</td>
                <td className="numerico">{formatearPorcentaje(parcela.pct_finca)}</td>
                <td className="numerico">{formatearPorcentaje(parcela.pct_parcela)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
