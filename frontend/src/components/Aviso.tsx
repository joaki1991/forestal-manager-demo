import { useEffect } from "react";

import { Icono } from "./Icono";

export interface AvisoToast {
  tipo: "exito" | "info";
  texto: string;
}

interface Props {
  aviso: AvisoToast | null;
  onCerrar: () => void;
}

export function Aviso({ aviso, onCerrar }: Props) {
  useEffect(() => {
    if (!aviso) {
      return;
    }
    const temporizador = setTimeout(onCerrar, 5000);
    return () => clearTimeout(temporizador);
  }, [aviso, onCerrar]);

  if (!aviso) {
    return null;
  }

  return (
    <div className={`aviso aviso--${aviso.tipo}`} role="status">
      <span className="aviso__icono">
        <Icono nombre={aviso.tipo === "exito" ? "check" : "info"} tamano={19} />
      </span>
      <p>{aviso.texto}</p>
      <button type="button" className="aviso__cerrar" onClick={onCerrar} aria-label="Cerrar aviso">
        <Icono nombre="cerrar" tamano={16} />
      </button>
    </div>
  );
}
