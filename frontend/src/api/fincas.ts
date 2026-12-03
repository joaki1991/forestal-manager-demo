import { api } from "./cliente";
import type { FincaCreate, FincaDetalle, FincaResumen } from "./tipos";

export function listarFincas(): Promise<FincaResumen[]> {
  return api.get<FincaResumen[]>("/fincas");
}

export function obtenerFinca(id: number): Promise<FincaDetalle> {
  return api.get<FincaDetalle>(`/fincas/${id}`);
}

export function crearFinca(datos: FincaCreate): Promise<FincaDetalle> {
  return api.post<FincaDetalle>("/fincas", datos);
}
