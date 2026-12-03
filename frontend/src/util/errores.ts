export function mensajeDeError(error: unknown): string {
  if (error instanceof Error && error.message.trim()) {
    return error.message;
  }
  return "Ha ocurrido un error inesperado. Inténtalo de nuevo.";
}
