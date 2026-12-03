import { afterEach, describe, expect, it, vi } from "vitest";

import { api, ErrorApi } from "./cliente";

const fetchSimulado = vi.fn();
vi.stubGlobal("fetch", fetchSimulado);

afterEach(() => {
  fetchSimulado.mockReset();
});

describe("cliente HTTP", () => {
  it("devuelve el JSON de una respuesta correcta", async () => {
    fetchSimulado.mockResolvedValue(
      new Response(JSON.stringify([{ id: 1 }]), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );

    await expect(api.get("/fincas")).resolves.toEqual([{ id: 1 }]);
    expect(fetchSimulado).toHaveBeenCalledWith(
      "http://localhost:8000/fincas",
      expect.objectContaining({ method: "GET" }),
    );
  });

  it("convierte el detail de la API en un ErrorApi legible", async () => {
    fetchSimulado.mockResolvedValue(
      new Response(JSON.stringify({ detail: "El CRS es obligatorio." }), {
        status: 422,
        headers: { "Content-Type": "application/json" },
      }),
    );

    const error = await api.post("/fincas", {}).catch((fallo: unknown) => fallo);

    expect(error).toBeInstanceOf(ErrorApi);
    expect(error).toMatchObject({ message: "El CRS es obligatorio.", estado: 422 });
  });

  it("avisa cuando no se puede conectar con la API", async () => {
    fetchSimulado.mockRejectedValue(new TypeError("Failed to fetch"));

    await expect(api.get("/fincas")).rejects.toThrow(
      "No se pudo conectar con la API. Comprueba que el backend está en marcha.",
    );
  });

  it("usa un mensaje genérico si el error no trae detail", async () => {
    fetchSimulado.mockResolvedValue(new Response("error", { status: 500 }));

    const error = await api.get("/fincas").catch((fallo: unknown) => fallo);

    expect(error).toBeInstanceOf(ErrorApi);
    expect(error).toMatchObject({ message: "La API respondió con un error 500.", estado: 500 });
  });
});
