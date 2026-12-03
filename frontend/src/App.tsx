import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { crearFinca, listarFincas, obtenerFinca } from "./api/fincas";
import type { FincaCreate, FincaDetalle, FincaResumen } from "./api/tipos";
import { Aviso, type AvisoToast } from "./components/Aviso";
import { DetalleFinca } from "./components/DetalleFinca";
import { FormularioFinca } from "./components/FormularioFinca";
import { Icono } from "./components/Icono";
import { ListaFincas } from "./components/ListaFincas";
import { mensajeDeError } from "./util/errores";
import { formatearEntero, formatearHectareas } from "./util/formato";

function resumenDe(finca: FincaDetalle): FincaResumen {
  return {
    id: finca.id,
    nombre: finca.nombre,
    superficie_ha: finca.superficie_ha,
    estado_catastro: finca.estado_catastro,
  };
}

export default function App() {
  const [fincas, setFincas] = useState<FincaResumen[]>([]);
  const [cargandoLista, setCargandoLista] = useState(true);
  const [errorLista, setErrorLista] = useState<string | null>(null);
  const [seleccionadaId, setSeleccionadaId] = useState<number | null>(null);
  const [detalle, setDetalle] = useState<FincaDetalle | null>(null);
  const [cargandoDetalle, setCargandoDetalle] = useState(false);
  const [errorDetalle, setErrorDetalle] = useState<string | null>(null);
  const [mostrandoFormulario, setMostrandoFormulario] = useState(false);
  const [aviso, setAviso] = useState<AvisoToast | null>(null);
  const peticionDetalle = useRef(0);

  const cargarLista = useCallback(async (idPreferido?: number) => {
    setCargandoLista(true);
    setErrorLista(null);
    try {
      const datos = await listarFincas();
      setFincas(datos);
      setSeleccionadaId((actual) => {
        if (idPreferido !== undefined) {
          return idPreferido;
        }
        if (actual !== null && datos.some((finca) => finca.id === actual)) {
          return actual;
        }
        return datos[0]?.id ?? null;
      });
    } catch (error) {
      setErrorLista(mensajeDeError(error));
    } finally {
      setCargandoLista(false);
    }
  }, []);

  useEffect(() => {
    void cargarLista();
  }, [cargarLista]);

  const cargarDetalle = useCallback(async (id: number) => {
    const numero = ++peticionDetalle.current;
    setCargandoDetalle(true);
    setErrorDetalle(null);
    try {
      const datos = await obtenerFinca(id);
      if (numero === peticionDetalle.current) {
        setDetalle(datos);
      }
    } catch (error) {
      if (numero === peticionDetalle.current) {
        setDetalle(null);
        setErrorDetalle(mensajeDeError(error));
      }
    } finally {
      if (numero === peticionDetalle.current) {
        setCargandoDetalle(false);
      }
    }
  }, []);

  useEffect(() => {
    if (seleccionadaId === null) {
      peticionDetalle.current += 1;
      setDetalle(null);
      setErrorDetalle(null);
      setCargandoDetalle(false);
      return;
    }
    setDetalle(null);
    void cargarDetalle(seleccionadaId);
  }, [seleccionadaId, cargarDetalle]);

  const seleccionarFinca = useCallback((id: number) => {
    setSeleccionadaId(id);
    if (
      typeof window.matchMedia === "function" &&
      window.matchMedia("(max-width: 1024px)").matches
    ) {
      requestAnimationFrame(() => {
        document.getElementById("detalle-finca")?.scrollIntoView({
          behavior: "smooth",
          block: "start",
        });
      });
    }
  }, []);

  const alCrear = useCallback(
    async (datos: FincaCreate) => {
      const creada = await crearFinca(datos);
      setMostrandoFormulario(false);
      setFincas((anteriores) => [
        ...anteriores.filter((finca) => finca.id !== creada.id),
        resumenDe(creada),
      ]);
      setSeleccionadaId(creada.id);
      setAviso({
        tipo: "exito",
        texto:
          creada.estado_catastro === "fallida"
            ? "Finca guardada. El Catastro no respondió, pero puedes revisar su detalle."
            : "Finca guardada y analizada correctamente.",
      });
      await cargarLista(creada.id);
    },
    [cargarLista],
  );

  const cerrarAviso = useCallback(() => setAviso(null), []);

  const totalHectareas = useMemo(
    () => fincas.reduce((total, finca) => total + finca.superficie_ha, 0),
    [fincas],
  );

  return (
    <div className="aplicacion">
      <header className="cabecera">
        <div className="cabecera__contenido">
          <div className="marca">
            <span className="marca__simbolo">
              <Icono nombre="arbol" tamano={23} />
            </span>
            <div>
              <p className="marca__nombre">Forestal Manager</p>
              <p className="marca__subtitulo">Fincas y parcelas del Catastro</p>
            </div>
          </div>
          <span className="cabecera__chip">Datos catastrales · EPSG:4258</span>
        </div>
      </header>

      <main className="contenedor">
        <section className="portada" aria-labelledby="titulo-portada">
          <div className="portada__texto">
            <p className="etiqueta">Gestión geoespacial</p>
            <h1 id="titulo-portada">La finca, sus parcelas y el Catastro en una sola vista.</h1>
            <p>
              Da de alta un límite en WKT, calcula su superficie y descubre qué referencias
              catastrales quedan dentro.
            </p>
          </div>
          <div className="portada__resumen" aria-label="Resumen de fincas">
            <div>
              <span>Fincas</span>
              <strong>{formatearEntero(fincas.length)}</strong>
            </div>
            <div>
              <span>Superficie total</span>
              <strong>{formatearHectareas(totalHectareas, 2)}</strong>
            </div>
          </div>
        </section>

        <div className="rejilla">
          <div className="columna-lista">
            {mostrandoFormulario && (
              <FormularioFinca onCrear={alCrear} onCancelar={() => setMostrandoFormulario(false)} />
            )}
            <ListaFincas
              fincas={fincas}
              cargando={cargandoLista}
              error={errorLista}
              seleccionadaId={seleccionadaId}
              totalHectareas={totalHectareas}
              onSeleccionar={seleccionarFinca}
              onNueva={() => setMostrandoFormulario(true)}
              onReintentar={() => void cargarLista()}
            />
          </div>

          <div className="columna-detalle">
            <DetalleFinca
              finca={detalle}
              cargando={cargandoDetalle}
              error={errorDetalle}
              hayFincas={fincas.length > 0}
              onReintentar={() => {
                if (seleccionadaId !== null) {
                  void cargarDetalle(seleccionadaId);
                }
              }}
              onNueva={() => setMostrandoFormulario(true)}
            />
          </div>
        </div>
      </main>

      <footer className="pie">
        <p>Forestal Manager · Demo técnica con datos reales del Catastro</p>
        <p>Superficies y porcentajes calculados en el backend con Shapely y PyProj.</p>
      </footer>

      <Aviso aviso={aviso} onCerrar={cerrarAviso} />
    </div>
  );
}
