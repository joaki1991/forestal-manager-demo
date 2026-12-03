import type { EstadoCatastro as Estado } from "../api/tipos";

const ETIQUETAS: Record<Estado, string> = {
  ok: "Catastro OK",
  vacio: "Sin parcelas",
  fallida: "Catastro no disponible",
};

const ETIQUETAS_CORTAS: Record<Estado, string> = {
  ok: "OK",
  vacio: "Vacío",
  fallida: "Fallida",
};

const DESCRIPCIONES: Record<Estado, string> = {
  ok: "El Catastro devolvió las parcelas de la finca.",
  vacio: "El Catastro no devolvió parcelas en el ámbito de la finca.",
  fallida: "No se pudo consultar el Catastro; la finca se guardó igualmente.",
};

interface Props {
  estado: Estado | null;
  motivo?: string | null;
  compacto?: boolean;
}

export function EstadoCatastro({ estado, motivo, compacto = false }: Props) {
  if (estado === null) {
    return (
      <span
        className="estado estado--desconocido"
        title="No hay información de la capa del Catastro."
      >
        Sin estado
      </span>
    );
  }

  return (
    <span
      className={`estado estado--${estado}${compacto ? " estado--compacto" : ""}`}
      title={motivo ?? DESCRIPCIONES[estado]}
    >
      {compacto ? ETIQUETAS_CORTAS[estado] : ETIQUETAS[estado]}
    </span>
  );
}
