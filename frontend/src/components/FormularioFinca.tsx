import { useState, type FormEvent } from "react";

import type { FincaCreate } from "../api/tipos";
import { mensajeDeError } from "../util/errores";
import { Icono } from "./Icono";

const EJEMPLO_LOS_PINAREJOS: FincaCreate = {
  nombre: "Los Pinarejos",
  crs: "EPSG:23030",
  geometria:
    "POLYGON ((577778.48 4455865.50, 578228.48 4455865.50, 578228.48 4456065.50, " +
    "578008.48 4456065.50, 578008.48 4456265.50, 577778.48 4456265.50, " +
    "577778.48 4455865.50))",
};

const EJEMPLOS_CRS = ["EPSG:23030", "EPSG:25830", "EPSG:25828", "EPSG:25829", "EPSG:25831", "EPSG:4258"];

interface Errores {
  nombre?: string;
  geometria?: string;
  crs?: string;
}

interface Props {
  onCrear: (datos: FincaCreate) => Promise<void>;
  onCancelar: () => void;
}

export function FormularioFinca({ onCrear, onCancelar }: Props) {
  const [nombre, setNombre] = useState("");
  const [geometria, setGeometria] = useState("");
  const [crs, setCrs] = useState("");
  const [errores, setErrores] = useState<Errores>({});
  const [errorGeneral, setErrorGeneral] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  function validar(): boolean {
    const nuevos: Errores = {};

    if (!nombre.trim()) {
      nuevos.nombre = "Escribe un nombre para la finca.";
    }
    if (!geometria.trim()) {
      nuevos.geometria = "Pega la geometría en formato WKT.";
    } else if (!/^\s*(MULTI)?POLYGON\s*\(/i.test(geometria)) {
      nuevos.geometria = "La geometría debe empezar por POLYGON o MULTIPOLYGON.";
    }
    if (!crs.trim()) {
      nuevos.crs = "El CRS es obligatorio. Indica el código EPSG de la geometría.";
    } else if (!/^EPSG:\d{4,5}$/i.test(crs.trim())) {
      nuevos.crs = "Usa el formato EPSG:23030, por ejemplo.";
    }

    setErrores(nuevos);
    return Object.keys(nuevos).length === 0;
  }

  async function alEnviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    setErrorGeneral(null);

    if (!validar()) {
      return;
    }

    setEnviando(true);
    try {
      await onCrear({
        nombre: nombre.trim(),
        geometria: geometria.trim(),
        crs: crs.trim().toUpperCase(),
      });
    } catch (error) {
      setErrorGeneral(mensajeDeError(error));
    } finally {
      setEnviando(false);
    }
  }

  function rellenarEjemplo() {
    setNombre(EJEMPLO_LOS_PINAREJOS.nombre);
    setGeometria(EJEMPLO_LOS_PINAREJOS.geometria);
    setCrs(EJEMPLO_LOS_PINAREJOS.crs);
    setErrores({});
    setErrorGeneral(null);
  }

  return (
    <section className="panel panel--formulario" aria-labelledby="titulo-formulario">
      <header className="panel__cabecera">
        <div>
          <p className="etiqueta">Alta de finca</p>
          <h2 id="titulo-formulario">Nueva finca</h2>
        </div>
        <div className="panel__acciones">
          <button type="button" className="enlace" onClick={rellenarEjemplo}>
            Usar ejemplo
          </button>
          <button
            type="button"
            className="boton-icono"
            onClick={onCancelar}
            aria-label="Cerrar formulario"
          >
            <Icono nombre="cerrar" tamano={18} />
          </button>
        </div>
      </header>

      <form className="formulario" onSubmit={alEnviar} noValidate>
        <fieldset disabled={enviando}>
          <div className="campo">
            <label htmlFor="nombre-finca">
              Nombre de la finca <span aria-hidden="true">*</span>
            </label>
            <input
              id="nombre-finca"
              name="nombre"
              type="text"
              value={nombre}
              onChange={(evento) => setNombre(evento.target.value)}
              placeholder="Los Pinarejos"
              autoComplete="off"
              maxLength={200}
              aria-required="true"
              aria-invalid={Boolean(errores.nombre)}
              aria-describedby={errores.nombre ? "error-nombre" : undefined}
              autoFocus
            />
            {errores.nombre && (
              <p className="campo__error" id="error-nombre">
                {errores.nombre}
              </p>
            )}
          </div>

          <div className="campo">
            <label htmlFor="geometria-finca">
              Geometría (WKT) <span aria-hidden="true">*</span>
            </label>
            <textarea
              id="geometria-finca"
              name="geometria"
              value={geometria}
              onChange={(evento) => setGeometria(evento.target.value)}
              placeholder="POLYGON ((577778.48 4455865.50, ...))"
              rows={7}
              spellCheck={false}
              className="mono"
              aria-required="true"
              aria-invalid={Boolean(errores.geometria)}
              aria-describedby={errores.geometria ? "error-geometria" : "ayuda-geometria"}
            />
            {errores.geometria ? (
              <p className="campo__error" id="error-geometria">
                {errores.geometria}
              </p>
            ) : (
              <p className="campo__ayuda" id="ayuda-geometria">
                Pega el polígono tal cual. El backend valida la geometría y no la repara: si su
                límite se cruza, se rechaza.
              </p>
            )}
          </div>

          <div className="campo">
            <label htmlFor="crs-finca">
              Sistema de coordenadas (CRS) <span aria-hidden="true">*</span>
            </label>
            <input
              id="crs-finca"
              name="crs"
              type="text"
              value={crs}
              onChange={(evento) => setCrs(evento.target.value)}
              placeholder="EPSG:23030"
              list="ejemplos-crs"
              autoComplete="off"
              className="mono"
              aria-required="true"
              aria-invalid={Boolean(errores.crs)}
              aria-describedby={errores.crs ? "error-crs" : "ayuda-crs"}
            />
            <datalist id="ejemplos-crs">
              {EJEMPLOS_CRS.map((codigo) => (
                <option value={codigo} key={codigo} />
              ))}
            </datalist>
            {errores.crs ? (
              <p className="campo__error" id="error-crs">
                {errores.crs}
              </p>
            ) : (
              <p className="campo__ayuda" id="ayuda-crs">
                Obligatorio, sin valor por defecto. Ejemplos: <code>EPSG:23030</code> (ED50 / UTM
                30N), <code>EPSG:25830</code> (ETRS89 / UTM 30N) y <code>EPSG:4258</code> (ETRS89
                geográfico).
              </p>
            )}
          </div>

          {errorGeneral && (
            <div className="mensaje-error" role="alert">
              <Icono nombre="alerta" tamano={19} />
              <p>{errorGeneral}</p>
            </div>
          )}
        </fieldset>

        <div className="formulario__acciones">
          <button type="button" className="boton boton--secundario" onClick={onCancelar}>
            Cancelar
          </button>
          <button type="submit" className="boton boton--primario" disabled={enviando}>
            {enviando ? (
              <>
                <span className="girador" aria-hidden="true" />
                Analizando finca…
              </>
            ) : (
              <>
                <Icono nombre="capas" tamano={18} />
                Analizar y guardar
              </>
            )}
          </button>
        </div>
      </form>
    </section>
  );
}
