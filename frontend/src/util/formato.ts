const HA_2 = new Intl.NumberFormat("es-ES", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const HA_4 = new Intl.NumberFormat("es-ES", {
  minimumFractionDigits: 4,
  maximumFractionDigits: 4,
});

const PORCENTAJE = new Intl.NumberFormat("es-ES", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const ENTERO = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 0 });

export function formatearHectareas(valor: number, decimales: 2 | 4 = 2): string {
  return `${(decimales === 4 ? HA_4 : HA_2).format(valor)} ha`;
}

export function formatearPorcentaje(valor: number): string {
  return `${PORCENTAJE.format(valor)} %`;
}

export function formatearEntero(valor: number): string {
  return ENTERO.format(valor);
}
