import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import App from "./App";
import * as api from "./api/fincas";
import type { FincaDetalle, FincaResumen } from "./api/tipos";

vi.mock("./api/fincas");
vi.mock("./map/MapaFinca", () => ({
  MapaFinca: () => <div data-testid="mapa" />,
}));

const resumen: FincaResumen = {
  id: 1,
  nombre: "Los Pinarejos",
  superficie_ha: 13.6,
  estado_catastro: "ok",
};

const detalle: FincaDetalle = {
  ...resumen,
  parcelas: [
    {
      refcat: "16255A50900025",
      ha_dentro: 0.3671,
      pct_finca: 2.6991,
      pct_parcela: 13.5148,
    },
    {
      refcat: "16255A50900026",
      ha_dentro: 1.0908,
      pct_finca: 8.0207,
      pct_parcela: 52.0611,
    },
  ],
  capas: [{ capa: "catastro", estado: "ok", motivo: null }],
  geometria_wgs84: "POLYGON ((0 0, 1 0, 1 1, 0 0))",
  parcelas_recortadas: [
    { refcat: "16255A50900025", geometria_wgs84: "POLYGON ((0 0, 1 0, 1 1, 0 0))" },
  ],
};

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(api.listarFincas).mockResolvedValue([resumen]);
  vi.mocked(api.obtenerFinca).mockResolvedValue(detalle);
  vi.mocked(api.crearFinca).mockResolvedValue(detalle);
});

describe("panel principal", () => {
  it("muestra el listado y el detalle de la finca seleccionada", async () => {
    render(<App />);

    expect(await screen.findByRole("button", { name: /Los Pinarejos/ })).toBeInTheDocument();
    expect(await screen.findByRole("heading", { name: "Los Pinarejos" })).toBeInTheDocument();
    expect(screen.getByTestId("mapa")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "16255A50900025" })).toBeInTheDocument();
    const metricaParcelas = screen.getByText("Parcelas encontradas").closest(".metrica");
    expect(metricaParcelas).not.toBeNull();
    expect(within(metricaParcelas as HTMLElement).getByText("2")).toBeInTheDocument();
    expect(screen.getAllByText("13,6000 ha").length).toBeGreaterThan(0);
    expect(screen.getByText("Catastro OK")).toBeInTheDocument();
  });

  it("selecciona una parcela desde la tabla y muestra su información", async () => {
    render(<App />);
    await screen.findByRole("heading", { name: "Los Pinarejos" });

    await userEvent.click(screen.getByRole("button", { name: "16255A50900025" }));

    expect(screen.getByText("Parcela seleccionada")).toBeInTheDocument();
    expect(screen.getByText("0,3671 ha dentro")).toBeInTheDocument();
    expect(screen.getByText("2,70 % de la finca")).toBeInTheDocument();
    expect(screen.getByText("13,51 % de la parcela")).toBeInTheDocument();
  });

  it("muestra un estado vacío agradable cuando no hay fincas", async () => {
    vi.mocked(api.listarFincas).mockResolvedValue([]);

    render(<App />);

    expect(await screen.findByText("Todavía no hay fincas")).toBeInTheDocument();
    expect(screen.getByText("Empieza con tu primera finca")).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: /Dar de alta una finca/ }).length).toBeGreaterThan(0);
  });

  it("explica el error cuando no se puede cargar el listado", async () => {
    vi.mocked(api.listarFincas).mockRejectedValue(
      new Error("No se pudo conectar con la API. Comprueba que el backend está en marcha."),
    );

    render(<App />);

    expect(await screen.findByText("No se pudo cargar el listado")).toBeInTheDocument();
    expect(screen.getAllByText(/No se pudo conectar con la API/).length).toBeGreaterThan(0);
    expect(screen.getByRole("button", { name: /Reintentar/ })).toBeInTheDocument();
  });
});

describe("alta desde el panel", () => {
  it("guarda una finca, actualiza el listado y confirma el resultado", async () => {
    const creada: FincaDetalle = { ...detalle, id: 2 };
    const creadaResumen: FincaResumen = { ...resumen, id: 2 };
    vi.mocked(api.crearFinca).mockResolvedValue(creada);
    vi.mocked(api.obtenerFinca).mockResolvedValue(creada);
    vi.mocked(api.listarFincas)
      .mockResolvedValueOnce([resumen])
      .mockResolvedValue([resumen, creadaResumen]);

    render(<App />);
    await screen.findByRole("button", { name: /Los Pinarejos/ });

    await userEvent.click(screen.getByRole("button", { name: "Nueva" }));
    expect(screen.getByRole("heading", { name: "Nueva finca" })).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Usar ejemplo" }));
    await userEvent.click(screen.getByRole("button", { name: /Analizar y guardar/ }));

    expect(await screen.findByText("Finca guardada y analizada correctamente.")).toBeInTheDocument();
    expect(api.crearFinca).toHaveBeenCalledWith({
      nombre: "Los Pinarejos",
      geometria: expect.stringContaining("POLYGON"),
      crs: "EPSG:23030",
    });
    expect(screen.queryByRole("heading", { name: "Nueva finca" })).not.toBeInTheDocument();
  });

  it("avisa cuando la finca se guarda pero el Catastro no responde", async () => {
    const creada: FincaDetalle = {
      ...detalle,
      id: 2,
      estado_catastro: "fallida",
      capas: [
        {
          capa: "catastro",
          estado: "fallida",
          motivo: "No se pudo conectar con el Catastro.",
        },
      ],
      parcelas: [],
      parcelas_recortadas: [],
    };
    vi.mocked(api.crearFinca).mockResolvedValue(creada);
    vi.mocked(api.obtenerFinca).mockResolvedValue(creada);
    vi.mocked(api.listarFincas)
      .mockResolvedValueOnce([resumen])
      .mockResolvedValue([resumen, { ...resumen, id: 2, estado_catastro: "fallida" }]);

    render(<App />);
    await screen.findByRole("button", { name: /Los Pinarejos/ });

    await userEvent.click(screen.getByRole("button", { name: "Nueva" }));
    await userEvent.click(screen.getByRole("button", { name: "Usar ejemplo" }));
    await userEvent.click(screen.getByRole("button", { name: /Analizar y guardar/ }));

    expect(
      await screen.findByText(
        "Finca guardada. El Catastro no respondió, pero puedes revisar su detalle.",
      ),
    ).toBeInTheDocument();
  });
});
