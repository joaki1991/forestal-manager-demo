declare module "@terraformer/wkt" {
  /** Convierte un WKT en una geometría GeoJSON con orden (longitud, latitud). */
  export function wktToGeoJSON(wkt: string): GeoJSON.Geometry;
}
