import { Icono, type NombreIcono } from "./Icono";

interface Props {
  titulo: string;
  texto: string;
  icono?: NombreIcono;
  accion?: {
    etiqueta: string;
    onClick: () => void;
  };
  compacto?: boolean;
}

export function EstadoVacio({ titulo, texto, icono = "arbol", accion, compacto = false }: Props) {
  return (
    <div className={`vacio${compacto ? " vacio--compacto" : ""}`}>
      <span className="vacio__icono">
        <Icono nombre={icono} tamano={compacto ? 26 : 34} />
      </span>
      <h3>{titulo}</h3>
      <p>{texto}</p>
      {accion && (
        <button type="button" className="boton boton--secundario" onClick={accion.onClick}>
          {accion.etiqueta}
        </button>
      )}
    </div>
  );
}
