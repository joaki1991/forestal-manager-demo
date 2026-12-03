const URL_API = (import.meta.env.VITE_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

const TIEMPO_MAXIMO_MS = 30_000;

export class ErrorApi extends Error {
  readonly estado: number;

  constructor(mensaje: string, estado: number) {
    super(mensaje);
    this.name = "ErrorApi";
    this.estado = estado;
  }
}

async function peticion<T>(ruta: string, metodo: "GET" | "POST", cuerpo?: unknown): Promise<T> {
  const control = new AbortController();
  const temporizador = setTimeout(() => control.abort(), TIEMPO_MAXIMO_MS);

  try {
    let respuesta: Response;
    try {
      respuesta = await fetch(`${URL_API}${ruta}`, {
        method: metodo,
        signal: control.signal,
        headers: cuerpo === undefined ? undefined : { "Content-Type": "application/json" },
        body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
      });
    } catch {
      throw new ErrorApi(
        "No se pudo conectar con la API. Comprueba que el backend está en marcha.",
        0,
      );
    }

    if (!respuesta.ok) {
      throw new ErrorApi(await _mensajeDeError(respuesta), respuesta.status);
    }

    return (await respuesta.json()) as T;
  } finally {
    clearTimeout(temporizador);
  }
}

async function _mensajeDeError(respuesta: Response): Promise<string> {
  try {
    const cuerpo = (await respuesta.json()) as { detail?: unknown };
    if (typeof cuerpo.detail === "string" && cuerpo.detail.trim()) {
      return cuerpo.detail;
    }
  } catch {
    // La respuesta no era JSON: se usa el mensaje genérico.
  }
  return `La API respondió con un error ${respuesta.status}.`;
}

export const api = {
  get: <T>(ruta: string): Promise<T> => peticion<T>(ruta, "GET"),
  post: <T>(ruta: string, cuerpo: unknown): Promise<T> => peticion<T>(ruta, "POST", cuerpo),
};
