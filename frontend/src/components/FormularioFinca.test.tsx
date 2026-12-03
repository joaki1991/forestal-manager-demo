import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { FormularioFinca } from "./FormularioFinca";

const WKT =
  "POLYGON ((577778.48 4455865.50, 578228.48 4455865.50, 578228.48 4456065.50, " +
  "578008.48 4456065.50, 578008.48 4456265.50, 577778.48 4456265.50, " +
  "577778.48 4455865.50))";

function montar(onCrear = vi.fn().mockResolvedValue(undefined)) {
  render(<FormularioFinca onCrear={onCrear} onCancelar={vi.fn()} />);
  return onCrear;
}

function rellenar(campos: { nombre?: string; crs?: string } = {}) {
  fireEvent.change(screen.getByLabelText(/Nombre de la finca/), {
    target: { value: campos.nombre ?? "Los Pinarejos" },
  });
  fireEvent.change(screen.getByLabelText(/Geometría/), { target: { value: WKT } });
  fireEvent.change(screen.getByLabelText(/Sistema de coordenadas/), {
    target: { value: campos.crs ?? "EPSG:23030" },
  });
}

function botonGuardar() {
  // El mismo botón cambia de etiqueta a "Analizando finca…" mientras envía.
  return screen.getByRole("button", { name: /Analiz/ });
}

describe("formulario de alta", () => {
  it("no trae ningún CRS por defecto y exige los tres campos", async () => {
    const onCrear = montar();

    expect(screen.getByLabelText(/Sistema de coordenadas/)).toHaveValue("");
    await userEvent.click(botonGuardar());

    expect(screen.getByText("Escribe un nombre para la finca.")).toBeInTheDocument();
    expect(screen.getByText("Pega la geometría en formato WKT.")).toBeInTheDocument();
    expect(screen.getByText(/El CRS es obligatorio/)).toBeInTheDocument();
    expect(onCrear).not.toHaveBeenCalled();
  });

  it("rechaza un CRS con formato incorrecto antes de llamar a la API", async () => {
    const onCrear = montar();
    rellenar({ crs: "23030" });

    await userEvent.click(botonGuardar());

    expect(screen.getByText(/Usa el formato EPSG:23030/)).toBeInTheDocument();
    expect(onCrear).not.toHaveBeenCalled();
  });

  it("envía el nombre limpio y el CRS en mayúsculas", async () => {
    const onCrear = montar();
    rellenar({ nombre: "  Los Pinarejos  ", crs: "epsg:23030" });

    await userEvent.click(botonGuardar());

    expect(onCrear).toHaveBeenCalledWith({
      nombre: "Los Pinarejos",
      geometria: WKT,
      crs: "EPSG:23030",
    });
  });

  it("muestra el error de la API y permite reintentar", async () => {
    const onCrear = vi
      .fn()
      .mockRejectedValue(new Error("La geometría no es válida: el límite se cruza."));
    render(<FormularioFinca onCrear={onCrear} onCancelar={vi.fn()} />);
    rellenar();

    await userEvent.click(botonGuardar());

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "La geometría no es válida: el límite se cruza.",
    );
    expect(botonGuardar()).not.toBeDisabled();
  });

  it("muestra el estado de carga mientras analiza", async () => {
    let terminar: () => void = () => undefined;
    const onCrear = vi.fn(
      () =>
        new Promise<void>((resolver) => {
          terminar = resolver;
        }),
    );
    render(<FormularioFinca onCrear={onCrear} onCancelar={vi.fn()} />);
    rellenar();

    await userEvent.click(botonGuardar());

    expect(await screen.findByText("Analizando finca…")).toBeInTheDocument();
    expect(botonGuardar()).toBeDisabled();

    terminar();
    await waitFor(() => expect(botonGuardar()).not.toBeDisabled());
  });

  it("rellena el ejemplo real de Los Pinarejos sin enviarlo", async () => {
    const onCrear = montar();

    await userEvent.click(screen.getByRole("button", { name: "Usar ejemplo" }));

    expect(screen.getByLabelText(/Nombre de la finca/)).toHaveValue("Los Pinarejos");
    expect(screen.getByLabelText(/Sistema de coordenadas/)).toHaveValue("EPSG:23030");
    expect(screen.getByLabelText(/Geometría/)).toHaveValue(WKT);
    expect(onCrear).not.toHaveBeenCalled();
  });
});
