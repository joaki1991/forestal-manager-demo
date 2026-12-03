import type { ReactNode } from "react";

export type NombreIcono =
  | "arbol"
  | "mas"
  | "flecha"
  | "mapa"
  | "capas"
  | "alerta"
  | "check"
  | "cerrar"
  | "refrescar"
  | "pin"
  | "tabla"
  | "info";

const TRAZOS: Record<NombreIcono, ReactNode> = {
  arbol: (
    <>
      <path d="M12 21v-6" />
      <path d="M12 15c-3.3 0-6-2.4-6-5.4 0-1.4.6-2.7 1.6-3.7C8.5 4.3 10.1 3 12 3s3.5 1.3 4.4 2.9c1 1 1.6 2.3 1.6 3.7 0 3-2.7 5.4-6 5.4Z" />
      <path d="M9.5 9.5c0-1.4 1.1-2.5 2.5-2.5s2.5 1.1 2.5 2.5" />
    </>
  ),
  mas: (
    <>
      <path d="M12 5v14" />
      <path d="M5 12h14" />
    </>
  ),
  flecha: <path d="m9 6 6 6-6 6" />,
  mapa: (
    <>
      <path d="m9 18-6 3V6l6-3 6 3 6-3v15l-6 3-6-3Z" />
      <path d="M9 3v15" />
      <path d="M15 6v15" />
    </>
  ),
  capas: (
    <>
      <path d="m12 3 9 4.5-9 4.5-9-4.5L12 3Z" />
      <path d="m3 12 9 4.5 9-4.5" />
      <path d="m3 16.5 9 4.5 9-4.5" />
    </>
  ),
  alerta: (
    <>
      <path d="M12 3 2.5 20h19L12 3Z" />
      <path d="M12 9v4" />
      <path d="M12 17h.01" />
    </>
  ),
  check: (
    <>
      <path d="M20 11.1V12a8 8 0 1 1-4.7-7.3" />
      <path d="m9 11 3 3L21 5" />
    </>
  ),
  cerrar: (
    <>
      <path d="m6 6 12 12" />
      <path d="m18 6-12 12" />
    </>
  ),
  refrescar: (
    <>
      <path d="M20 11a8 8 0 0 0-14.9-3M4 4v4h4" />
      <path d="M4 13a8 8 0 0 0 14.9 3M20 20v-4h-4" />
    </>
  ),
  pin: (
    <>
      <path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0Z" />
      <circle cx="12" cy="10" r="2.5" />
    </>
  ),
  tabla: (
    <>
      <rect x="3" y="4" width="18" height="16" rx="2" />
      <path d="M3 9h18" />
      <path d="M9 9v11" />
    </>
  ),
  info: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 11v5" />
      <path d="M12 8h.01" />
    </>
  ),
};

interface Props {
  nombre: NombreIcono;
  tamano?: number;
  className?: string;
}

export function Icono({ nombre, tamano = 20, className }: Props) {
  return (
    <svg
      className={className}
      width={tamano}
      height={tamano}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {TRAZOS[nombre]}
    </svg>
  );
}
