export type EstadoCatastro = "ok" | "vacio" | "fallida";

export interface Parcela {
  refcat: string;
  ha_dentro: number;
  pct_finca: number;
  pct_parcela: number;
}

export interface ParcelaRecortada {
  refcat: string;
  geometria_wgs84: string;
}

export interface Capa {
  capa: string;
  estado: EstadoCatastro;
  motivo: string | null;
}

export interface FincaResumen {
  id: number;
  nombre: string;
  superficie_ha: number;
  estado_catastro: EstadoCatastro | null;
}

export interface FincaDetalle extends FincaResumen {
  parcelas: Parcela[];
  capas: Capa[];
  geometria_wgs84: string | null;
  parcelas_recortadas: ParcelaRecortada[];
}

export interface FincaCreate {
  nombre: string;
  geometria: string;
  crs: string;
}
